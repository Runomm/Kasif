"""Simülasyonda uçtan uca koşu (Faz 7b; docs/bilesenler/SIMULASYON.md, "Koşu").

Sanal köprü, yer istasyonu (canlı hat), emniyet bekçisi ve otopilot aynı süreçte çalışır; istasyon sanal köprüye gerçek
köprüye bağlanır gibi bağlanır. Algı iki kiptedir: ideal (kasif.sim.truth: gerçek derinlik ve konum; ekran kartı
gerekmez) ya da gerçekçi (verilen motor, ör. Nested'in ekran kartı süreci). Koşunun sonunda haritanın her noktasının
sahnenin gerçek yüzeyine uzaklığı ölçülür ve her anahtar karenin hatası koşullarıyla kaydedilir (kasif.sim.analysis).
Ölçüler yalnız fikir verir (AGENTS, "Simülasyon"); günlükler analiz içindir.

Benzetme: uçuş simülatöründe tam bir görev: pilot (otopilot), kule (istasyon) ve emniyet görevlisi gerçek; uçak ve hava
sanal."""

from __future__ import annotations

import logging
import math
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from kasif import calibration, live, planner
from kasif.autopilot import FULL, HEADINGS, TURN_DPS, Autopilot
from kasif.engine import Engine
from kasif.mapping import UNKNOWN
from kasif.replay import NED_TO_UP
from kasif.safety import Watch
from kasif.session import Session, assemble, bridge_clock
from kasif.sim import analysis
from kasif.sim.bridge import CAMERA, SimBridge
from kasif.sim.drone import TAKEOFF_M, Floats
from kasif.sim.rooms import Site
from kasif.sim.scene import MeshScene
from kasif.sim.truth import TruthEngine
from kasif.sim.visual import Recorder
from kasif.source import Frame
from kasif.station import Runner, Station
from kasif.sweep import DONE

log = logging.getLogger(__name__)

CONNECT_S = 10.0
SWEEP_S = 15.0  # kalkıştan sonraki fark taraması (kasif.sweep) en geç bu sürede biter
COVERAGE_S = 15.0  # kapsama eğrisinin aralığı: bilinen alan bu kadar saniyede bir ölçülür


@dataclass(frozen=True)
class Report:
    """Koşunun özeti."""

    result: str | None  # otopilotun sonucu: "bitti" ya da bırakma nedeni
    views: int  # tamamlanan bakış
    seconds: float  # otopilotun süresi
    keyframes: int
    mapped: int
    segments: int  # zincirin parçası: 1 ise zincir hiç kopmadı
    loops: int
    rejected: dict[str, int]  # seçicinin reddettikleri
    weak: int
    engine_errors: int
    relinks: int  # zincir koptuğu için yapılan geri bakış
    collisions: int
    stops: int  # emniyetin dur komutu
    error_cm: tuple[float, float, float] | None  # haritanın gerçek yüzeye uzaklığı: ortanca, %75, %90
    points: int  # haritanın yüzey noktası
    places: int = 0  # taranan durak
    path_m: float = 0.0  # dronun gerçek yolu
    area_m2: float | None = None  # uçuş yüksekliğinde bilinen alan (boş ya da dolu)
    coverage: tuple[tuple[float, float], ...] = ()  # kapsama eğrisi: (otopilotun başından saniye, bilinen alan m²)

    def lines(self) -> list[str]:
        """Türkçe özet satırları."""
        error = "ölçülmedi"
        if self.error_cm is not None:
            error = "ortanca {:.1f}, %75 {:.1f}, %90 {:.1f} cm".format(*self.error_cm)
        return [
            f"otopilot: {self.result}; {self.views} bakış, {self.seconds:.0f} s",
            f"anahtar kare {self.keyframes}, haritada {self.mapped}, zayıf {self.weak}, "
            f"motor hatası {self.engine_errors}",
            f"zincir: {self.segments} parça, {self.loops} döngü, {self.relinks} geri bakış",
            f"reddedilen: {self.rejected or 'yok'}",
            f"emniyet: {self.stops} dur komutu, {self.collisions} çarpışma",
            f"haritanın gerçek yüzeye uzaklığı: {error} ({self.points} nokta)",
            f"keşif: {self.places} durak, {self.path_m:.1f} m yol, "
            f"bilinen alan {'ölçülmedi' if self.area_m2 is None else f'{self.area_m2:.1f} m²'}",
            "kapsama (s: m²): " + (", ".join(f"{t:.0f}: {a:.0f}" for t, a in self.coverage[::4]) or "yok"),
        ]


@dataclass
class Sim:
    """Kurulu bir simülasyon: sanal köprü, canlı kaynak, istasyon ve emniyet bekçisi (session kurar)."""

    scene: MeshScene
    bridge: SimBridge
    source: live.LiveSource
    station: Station
    runner: Runner
    watch: Watch
    folder: Path | None
    times: dict[int, int]  # paket numarası → köprü zamanı (ms)
    known: float | None = None  # son ölçülen alan (area)

    def journal(self, name: str) -> Path | None:
        return None if self.folder is None else self.folder / name

    def offset(self) -> Floats | None:
        """İstasyonun dünyasından sahneye kayma (eksenler ikisinde de KDA): ilk anahtar karenin gerçek yeri eksi poz
        grafiğindeki yeri (kasif.sim.analysis gibi). Başlangıç yeri değil: drone ilk kareye dek birkaç cm kayabilir."""
        poses = {} if self.station.loops is None else self.station.loops.poses
        for placement in self.station.placements:
            stamp = self.times.get(placement.id)
            if placement.id in poses and stamp in self.bridge.truth:
                offset: Floats = self.bridge.truth[stamp][:3, 3] - poses[placement.id][:3, 3]
                return offset
        return None

    def area(self) -> float | None:
        """Uçuş yüksekliğinde bilinen alan (planlayıcının kesitinde boş ya da dolu hücreler), m². Kalkarken, inerken ve
        yerdeyken son ölçüm."""
        status, drone = self.station.status(), self.bridge.drone
        if status.position is not None and drone.flying and drone.climb_to is None:
            grid = planner.survey(self.station.lattice, self.station.clearance, status.position)
            self.known = float((grid.state != UNKNOWN).sum()) * grid.cell**2
        return self.known

    def samples(self) -> list[analysis.Sample]:
        """Her anahtar karenin koşulları ve hataları (kasif.sim.analysis); hat durduktan sonra (runner.stop)."""
        station = self.station
        poses = {} if station.loops is None else station.loops.poses
        truth = dict(self.bridge.truth)  # köprü yayına devam ediyor: anlık kopya
        return analysis.collect(station.placements, poses, truth, self.times, self.scene, CAMERA)

    def report(
        self, pilot: Autopilot, seconds: float, path_m: float = 0.0, coverage: tuple[tuple[float, float], ...] = ()
    ) -> Report:
        """Koşunun özeti; haritanın her yüzey noktasının sahnenin gerçek yüzeyine uzaklığıyla ve uçuş yüksekliğinde
        bilinen alanla."""
        status = self.station.status()
        points = self.station.atlas.points()
        offset = self.offset()
        error = None
        if len(points) and offset is not None:
            gap = 100.0 * self.scene.distance(points + offset)
            error = (float(np.median(gap)), float(np.percentile(gap, 75)), float(np.percentile(gap, 90)))
        return Report(
            result=pilot.result,
            views=pilot.views_done,
            seconds=seconds,
            keyframes=status.keyframes,
            mapped=status.mapped,
            segments=status.segments,
            loops=status.loops,
            rejected=status.rejected,
            weak=status.weak,
            engine_errors=status.engine_errors,
            relinks=pilot.relinks,
            collisions=self.bridge.collisions,
            stops=self.watch.stops,
            error_cm=error,
            points=len(points),
            places=pilot.stops,
            path_m=path_m,
            area_m2=self.area(),
            coverage=coverage,
        )


class Scorecard:
    """Simde karne (docs/SIM_ISTASYONU.md, "Simde karne"): oyundaki gibi bir geri bildirim, pilot neyi iyi yaptığını
    görsün. Süre, drone'un gerçek yolu, uçuş yüksekliğinde bilinen alan, haritanın engel hücrelerinin (8 cm) gerçek
    yüzeye uzaklığı (ortanca, %90), sahte engel payı (gerçek yüzeye FAKE_M'den uzak hücre), çarpışma ve zincir kopması.
    Kendi iş parçacığında: yol PERIOD_S'de bir, öteki ölçüler EVERY_S'de bir (alan ve uzaklık ağır). Ölçüler simindir,
    yalnız fikir verir (AGENTS, "Simülasyon")."""

    PERIOD_S = 0.5
    EVERY_S = 5.0
    FAKE_M = 0.2  # gerçek yüzeye bundan uzak engel hücresi sahte sayılır (6f'nin ölçüsü)

    def __init__(self, sim: Sim) -> None:
        self.sim = sim
        self.text = "Karne: hesaplanıyor…"
        self._began = time.monotonic()
        self._path_m = 0.0
        self._halt = threading.Event()
        self._thread = threading.Thread(target=self._run, name="kasif-karne", daemon=True)

    def start(self) -> Scorecard:
        self._thread.start()
        return self

    def close(self) -> None:
        self._halt.set()
        if self._thread.is_alive():
            self._thread.join(timeout=10.0)

    def line(self) -> str:
        return self.text

    def _run(self) -> None:
        last = self.sim.bridge.drone.position.copy()
        measured = -math.inf
        while not self._halt.wait(self.PERIOD_S):
            now = self.sim.bridge.drone.position.copy()
            self._path_m += float(np.linalg.norm(now - last))
            last = now
            if time.monotonic() - measured >= self.EVERY_S:
                measured = time.monotonic()
                try:
                    self.text = self._measure()
                except Exception:  # karne uçuşu durdurmaz
                    log.exception("karne hesaplanamadı")

    def _measure(self) -> str:
        sim = self.sim
        status = sim.station.status()
        minutes, seconds = divmod(int(time.monotonic() - self._began), 60)
        area = sim.area()
        parts = [
            f"süre {minutes}:{seconds:02d}",
            f"yol {_tr(self._path_m)} m",
            f"alan {_tr(area) if area is not None else '—'} m²",
        ]
        points, _ = sim.station.overview()
        offset = sim.offset()
        if len(points) and offset is not None:
            gap = sim.scene.distance(points @ NED_TO_UP + offset)  # istasyonun (doğu, kuzey, yukarı) hücreleri sahnede
            parts.append(
                f"hücrelerin yüzeye uzaklığı {_tr(100 * float(np.median(gap)), 0)}/"
                f"{_tr(100 * float(np.percentile(gap, 90)), 0)} cm (ortanca/%90)"
            )
            parts.append(f"sahte engel %{_tr(100 * float((gap > self.FAKE_M).mean()), 0)}")
        parts.append(f"çarpışma {sim.bridge.collisions}")
        parts.append(f"zincir kopması {max(0, status.segments - 1)}")
        return "Karne: " + " · ".join(parts)


def _tr(value: float, digits: int = 1) -> str:
    """Türkçe ondalık."""
    return f"{value:.{digits}f}".replace(".", ",")


@contextmanager
def session(
    scene: MeshScene,
    start: Floats,
    engine: Engine | None = None,
    *,
    folder: Path | None = None,
    fps: int = 10,
    lag_ms: float = 120.0,
    gps: bool = False,
    grounded: bool = False,
) -> Iterator[Sim]:
    """Başlangıç yerinde (KDA, havada) sanal köprü, istasyon ve bekçi kurulur; kalkıştan sonraki fark taraması
    beklenir. grounded: drone yerde durur, otopilot kendisi kalkar; haritalama canlıdaki gibi kalkış bitince başlar.
    engine None ise ideal algı. folder: günlüklerin klasörü (gerçek değerler, izleme, emniyet)."""
    start = np.asarray(start, np.float64)
    log = None if folder is None else folder / "gercek.jsonl"
    with SimBridge(scene, start, flying=not grounded, fps=fps, lag_ms=lag_ms, log=log, gps=gps) as bridge:
        source, camera, times = _connect(bridge)
        if engine is None:
            engine = TruthEngine(scene, lambda index: bridge.truth[times[index]], CAMERA, outdoor=gps)
        now = bridge_clock(source)
        line = assemble(
            engine,
            _timed(source, times),
            now,
            lambda: source.last_telemetry,
            camera,
            link=source,
            folder=folder,
            controls=grounded,
        )
        try:
            sweep = line.sweep
            if grounded:
                line.station.set_mapping(True)
                _wait(lambda: line.station.status().frames > 0, SWEEP_S)
            else:
                _wait(lambda: sweep is not None and sweep.state == DONE, SWEEP_S)
            _wait(lambda: line.station.status().queue == 0, 60.0)
            yield Sim(scene, bridge, source, line.station, line.runner, line.watch, folder, times)
        finally:
            line.close()


def station_session(
    engine: Engine | None, site: Site, north: float, east: float, yaw_deg: float, folder: Path
) -> Session:
    """İstasyonun sim kipi (docs/SIM_ISTASYONU.md): drone odanın seçilen noktasında yerde, motorları kapalı; sanal
    köprü aynı süreçte, işletim sisteminin verdiği boş kapılarda (USB'nin adb forward'ıyla çakışmaz). Oturumun kaynağı
    ona gerçek köprüye bağlanır gibi bağlanır. engine None ise ideal algı (testler). Günlükler folder'da; oturum
    kapanınca anahtar karelerin hataları (kareler.csv) yazılır ve sanal köprü kapanır."""
    folder.mkdir(parents=True, exist_ok=True)
    place, log = site.parked(north, east), folder / "gercek.jsonl"
    bridge = SimBridge(site.scene, place, yaw_deg=yaw_deg, flying=False, log=log, gps=site.room.outdoor)
    try:
        source, camera, times = _connect(bridge)
    except Exception:
        bridge.close()
        raise
    if engine is None:
        engine = TruthEngine(site.scene, lambda index: bridge.truth[times[index]], CAMERA, outdoor=site.room.outdoor)
    now = bridge_clock(source)
    line = assemble(
        engine, _timed(source, times), now, lambda: source.last_telemetry, camera, link=source, folder=folder
    )
    sim = Sim(site.scene, bridge, source, line.station, line.runner, line.watch, folder, times)

    def finish() -> None:
        try:
            analysis.write(sim.samples(), folder / "kareler.csv")  # hat durdu (Session.close): kareler yarışsız okunur
        finally:
            bridge.close()

    card = Scorecard(sim).start()
    line.sim, line.title, line.card = sim, f"SİMÜLASYON: {site.room.name}", card.line
    line.closers.extend([card.close, finish])
    return line


def _connect(bridge: SimBridge) -> tuple[live.LiveSource, Floats | None, dict[int, int]]:
    """Sanal köprüye bağlanır: kaynak, kamera (hello'dan) ve paketlerin köprüdeki anı (gerçek değerler için)."""
    source = live.LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
    if not source.wait_connected(CONNECT_S):
        source.close()
        raise RuntimeError("sanal köprüye bağlanılamadı")
    camera, _ = calibration.for_hello(source.hello)
    return source, camera, {}


def fly(
    scene: MeshScene,
    start: Floats,
    engine: Engine | None = None,
    *,
    duration_s: float | None = None,
    mode: str = FULL,
    headings: int = HEADINGS,
    folder: Path | None = None,
    fps: int = 10,
    lag_ms: float = 120.0,
    timeout_s: float = 900.0,
    turn_dps: float = TURN_DPS,
    visual: bool = False,
    gps: bool = False,
    grounded: bool = False,
) -> Report:
    """Otopilotla uçuş (session'ın ayarları): duration_s verilirse keşif (mode: 360, curious ya da brave), verilmezse
    başlangıçta bir 360 tarama. Günlüklere otopilotunki ve anahtar karelerin kaydı (kareler.csv) eklenir; dronun
    gerçek yolu 0,5 s'de bir ölçülür. visual: görselleştirmenin kaydı (folder/kayit; kasif.sim.visual)."""
    with session(scene, start, engine, folder=folder, fps=fps, lag_ms=lag_ms, gps=gps, grounded=grounded) as sim:
        began = time.monotonic()
        pilot = Autopilot(
            sim.station,
            sim.watch,
            sim.source,
            headings=headings,
            duration_s=duration_s,
            mode=mode,
            journal=sim.journal("otopilot.jsonl"),
            turn_dps=turn_dps,
        ).start()
        path_m, last = 0.0, sim.bridge.drone.position.copy()
        coverage: list[tuple[float, float]] = []
        recorder = None
        if visual and folder is not None:
            record = folder / "kayit"
            recorder = Recorder(
                record, sim.station, scene, CAMERA, sim.bridge.truth, lambda: _describe(sim, pilot), began
            )
        while not pilot.done.wait(0.5):
            if recorder is not None:
                recorder.capture(time.monotonic())
            now = sim.bridge.drone.position.copy()
            path_m, last = path_m + float(np.linalg.norm(now - last)), now
            elapsed = time.monotonic() - began
            if elapsed >= len(coverage) * COVERAGE_S and (area := sim.area()) is not None:
                coverage.append((elapsed, area))
            if elapsed > timeout_s:
                pilot.stop()
                break
        now = sim.bridge.drone.position.copy()
        path_m += float(np.linalg.norm(now - last))
        seconds = time.monotonic() - began
        report = sim.report(pilot, seconds, path_m, tuple(coverage))
        if recorder is not None:
            recorder.finish(sim.offset(), float(start[2]) - (TAKEOFF_M if grounded else 0.0))
        if folder is not None:
            sim.runner.stop()  # harita durur; kareler yarışsız okunur
            analysis.write(sim.samples(), folder / "kareler.csv")
        return report


def _describe(sim: Sim, pilot: Autopilot) -> tuple[str, ...]:
    """Görselleştirmenin durum satırları: otopilot, emniyet, zincir."""
    status = sim.station.status()
    latest = sim.watch.latest
    safety = "bilinmiyor"
    if latest is not None:
        verdict = latest[1]
        codes = ", ".join(sorted({f.code for f in verdict.findings if f.level != "tamam"}))
        safety = verdict.level + (f" ({codes})" if codes else "")
    return (f"otopilot: {pilot.state}", f"emniyet: {safety}", f"zincir: {status.segments} parça, {status.loops} döngü")


def scan(scene: MeshScene, start: Floats, engine: Engine | None = None, **settings: Any) -> Report:
    """Başlangıç yerinde bir 360 tarama (fly'ın ayarları)."""
    return fly(scene, start, engine, **settings)


def _timed(frames: Iterable[Frame], times: dict[int, int]) -> Iterator[Frame]:
    """Kaynağın kareleri olduğu gibi geçer; her karenin paket numarası ve köprü zamanı not edilir (ideal algı ve
    analiz gerçek pozu bununla bulur)."""
    for frame in frames:
        times[frame.index] = round(frame.t)
        yield frame


def _wait(condition: Callable[[], bool], timeout_s: float) -> bool:
    end = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > end:
            return False
        time.sleep(0.05)
    return True
