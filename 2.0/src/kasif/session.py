"""Uçuş oturumu (docs/SIM_ISTASYONU.md, "Modüller"): bir kaynağa bağlı hat, emniyet bekçisi, otopilot ve klavye.

Pencere (kasif.panel) bağlantıdan önce açılır; oturum sonra kurulur: gerçek köprüye (USB ya da Wi-Fi), simülasyona
(kasif.sim.run.station_session) ya da bir kayda. Kapanınca her şey durur: klavye ve otopilot bırakır (sanal çubuk
kapanır, kumanda yönetir), bekçi, kaynak ve hat durur, kayıt kapanır.

Console oturumların kurallarını tutar: Nested arka planda bir kez yüklenir; sim kipi tek yönlüdür (açılınca kapanmaz,
gerçek köprüye bağlanılamaz); gerçek köprüye bağlanılınca ya da bağlanılırken sim açılamaz (sahibinin kuralı:
"uçuş sırasında sim moduna geçmek kesinlikle yasak"; Claude'un önerisiyle daha sıkı).

Benzetme: arabanın kontağı. Pano (pencere) hep orada; kontak açılınca motor, göstergeler ve direksiyon birlikte çalışır,
kapanınca hepsi birlikte durur."""

from __future__ import annotations

import ctypes
import functools
import itertools
import logging
import os
import shutil
import socket
import struct
import subprocess
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import numpy.typing as npt

from kasif import calibration, config, live, protocol, recording
from kasif.autopilot import BRAVE, CURIOUS, FULL, Autopilot, Memory
from kasif.engine import Engine
from kasif.manual import Manual
from kasif.recorder import Recorder
from kasif.safety import Watch
from kasif.source import Frame, RecordingSource
from kasif.station import Pace, RecordedTelemetry, Runner, Settings, Station
from kasif.sweep import Sweep

if TYPE_CHECKING:
    from kasif.sim.rooms import Site
    from kasif.sim.run import Sim

Floats = npt.NDArray[np.float64]

CONNECT_S = 120.0  # gerçek köprünün bağlanması için beklenen süre: kamera bilgisi hello'dan gelir
ADB_S = 10.0  # adb forward'ın süresi
WAIT_STEP_S = 0.5  # bağlanmayı beklerken pencerenin kapanıp kapanmadığına bu aralıkla bakılır
TAKEOFF_TEXT = "Drone yerdeyse kendisi kalkar, bitince iner; havadayken başlattıysan inişi sen yaparsın."
PILOT_MINUTES = 5.0  # pencerede keşfin varsayılan süresi
PILOT_RANGE = (0.5, 30.0)  # keşfin süresi bu aralıkta, dakika (30 dk'lık uçuş bile uç bir senaryo: sahibinin sözü)
# Pencerede seçilen kipler ve her birinin ne yaptığı (sahibinin isteği, 2026-12-20: "mod seçimlerimizi daha net ve
# anlaşılır hale getirmeliyiz"). Keşfin 360 kipi pencerede yok: curious aynı işi daha kısa sürede yapıyor; koşularda var
MODES = {
    FULL: ("Yerinde tarama", "Bir yere gitmez: olduğu yerde dört bir yana bakar (~1,5 dk). Süre kullanılmaz."),
    CURIOUS: (
        "Curious (ayrıntılı)",
        "Önce çevresine bakar, sonra haritada eksik kalan her yeri tamamlar. Zeminle tavanın ortasında uçar, yandan "
        "engele 0,8 m'den fazla yaklaşmaz. Süre dolarken başladığı yere döner.",
    ),
    BRAVE: (
        "Brave (uzağa)",
        "Önce çevresine bakar, sonra en uzağa götüren açıklığa ya da hiç girmediği yere gider; eksikleri tamamlamaz. "
        "1 m'lik geçitten geçer (engele 0,35 m'ye dek): kumanda elinde olsun. Süre dolarken başladığı yere döner.",
    ),
}

log = logging.getLogger(__name__)


class Pilot:
    """Pencereden otopilot (yalnız canlıda ve simde; [OTOPILOT](docs/bilesenler/OTOPILOT.md)): seçilen kiple (MODES)
    başlar, bırakır, durumunu söyler; drone yerdeyse otopilot kendisi kalkar. Uçuş kararı pilotundur (AGENTS, "Uçuş"):
    düğmeye o basar; kumandanın çubuğuna ya da klavyenin bir uçuş tuşuna dokununca ya da "Bırak"a basınca otopilot
    bırakır."""

    def __init__(self, line: Station, watch: Watch, link: live.LiveSource, journal: Path | None = None) -> None:
        self.station, self.watch, self.link, self.journal = line, watch, link, journal
        self.current: Autopilot | None = None
        self._memory: tuple[object, Memory] = (None, Memory())  # keşfin hafızası; hangi haritanın ve kipin

    @property
    def flying(self) -> bool:
        return self.current is not None and not self.current.done.is_set()

    def launch(self, mode: str, minutes: float) -> str:
        """Seçilen kiple (MODES) başlatır; sonucu bir cümleyle söyler. Yerinde taramada süre kullanılmaz."""
        low, high = PILOT_RANGE
        if mode == FULL:
            return self._launch(None, FULL) or "Yerinde tarama başladı."
        if not low <= minutes <= high:
            return f"Süre {low:g}–{high:g} dakika olmalı."
        return self._launch(minutes * 60.0, mode) or f"Keşif başladı: {MODES[mode][0]}, {minutes:g} dakika."

    def _launch(self, duration_s: float | None, mode: str) -> str | None:
        if self.flying:
            return "Otopilot zaten uçuyor."
        self.station.set_mapping(True)  # otopilot haritalamak için uçar
        number, (last, memory) = (self.station.status().restarts, mode), self._memory
        if number != last:  # yeni harita: eski hücrelerin ve yerlerin anlamı kalmadı; yeni kip: yeniden baksın
            memory = Memory()
        elif self.current is None or not self.current.cut:  # yalnız bağlantının kestiği keşif eski başlangıcına döner
            memory.home, memory.launched = None, False
        self._memory = (number, memory)
        self.current = Autopilot(
            self.station, self.watch, self.link, duration_s=duration_s, mode=mode, journal=self.journal, memory=memory
        ).start()
        return None

    def stop(self) -> str:
        """Otopilotu bırakır (çubuk sıfır, sanal çubuk kapalı)."""
        if not self.flying or self.current is None:
            return "Otopilot uçmuyor."
        self.current.stop()
        return "Otopilot bırakıldı."

    def summary(self) -> str:
        if self.current is None:
            return "Otopilot: kapalı"
        return f"Otopilot: {self.current.state if self.flying else self.current.result}"


@dataclass
class Session:
    """Kurulu bir oturum. close her şeyi durdurur."""

    station: Station
    runner: Runner
    watch: Watch
    link: live.LiveSource | None = None
    pilot: Pilot | None = None
    manual: Manual | None = None
    folder: Path | None = None  # günlüklerin klasörü
    title: str = ""
    recorder: Recorder | None = None
    sweep: Sweep | None = None  # kalkıştan sonraki fark taraması (köprü varsa)
    sim: Sim | None = None  # simde: sahne, sanal köprü, gerçek değerler (kasif.sim.run.Sim)
    card: Callable[[], str] | None = None  # simde karnenin satırı (kasif.sim.run.Scorecard)
    closers: list[Callable[[], None]] = field(default_factory=list)  # kapanışın sonunda, sırayla

    def renew(self) -> None:
        """Yeni harita (pencerenin düğmesi): eskisi silinmez, günlüklerin klasörüne yazılır (harita_1.npz, …)."""
        if self.folder is not None:
            keep_map(self.station, self.folder, f"harita_{self.station.status().restarts + 1}.npz")
        self.station.renew()
        self.station.set_mapping(True)

    def close(self) -> None:
        if self.manual is not None:
            self.manual.close()
        if self.pilot is not None:
            self.pilot.stop()
        self.watch.stop()
        if self.link is not None:
            self.link.close()  # okuyan taraf gelmiş kareleri bitirince durur; hat ardından kapanır
        self.runner.stop()
        for close in self.closers:
            try:
                close()
            except Exception:  # biri kalırsa ötekiler yine kapansın
                log.exception("oturumun kapanışında hata")
        if self.recorder is not None:
            self.recorder.close()


def assemble(
    engine: Engine,
    frames: Iterable[Frame],
    now: Callable[[], float],
    telemetry: Callable[[], protocol.Telemetry | None],
    camera: Floats | None,
    *,
    link: live.LiveSource | None = None,
    folder: Path | None = None,
    controls: bool = True,
) -> Session:
    """Hattı, bekçiyi (köprü varsa fark taramasıyla) ve köprü varsa otopilotu ve klavyeyi kurar. folder: günlükler
    (izleme, emniyet, otopilot, elle); controls: otopilot ve klavye (koşular kendi otopilotunu kurar)."""

    def journal(name: str) -> Path | None:
        return None if folder is None else folder / name

    flight = link is not None and controls  # canlı uçuş (gerçek ya da sim): pilot haritalamayı kendisi başlatır
    line = Station(engine, now, telemetry, camera, settings=Settings(mapping=not flight, airborne=flight))
    runner = Runner(line, frames, journal("izleme.jsonl")).start()
    sweep = None if link is None else Sweep(link.command, lambda: link.lag)
    command = None if link is None else link.command
    helpers = [] if sweep is None else [sweep]
    watch = Watch(line, command=command, helpers=helpers, journal=journal("emniyet.jsonl")).start()
    session = Session(line, runner, watch, link, folder=folder, sweep=sweep)
    if link is not None and controls:
        session.pilot = Pilot(line, watch, link, journal("otopilot.jsonl"))
        session.manual = Manual(link, session.pilot, now, journal("elle.jsonl")).start()
    return session


def bridge_clock(source: live.LiveSource) -> Callable[[], float]:
    """Köprünün saatinde şimdi (ms): saat farkı öğrenilene dek yerel saat."""
    clock = source.clock

    def now() -> float:
        offset = clock.offset_ms
        return live.now_ms() + (offset if offset is not None else 0.0)

    return now


def connect(
    engine: Engine,
    host: str,
    key: bytes,
    recordings: Path | None,
    wait_s: float = CONNECT_S,
    cancelled: Callable[[], bool] = lambda: False,
    tell: Callable[[str | None], None] = lambda trouble: None,
    port: int = protocol.CONTROL_PORT,
) -> Session:
    """Gerçek köprüye bağlanır (host: telefonun adresi; USB'de 127.0.0.1). recordings verilirse köprüden gelen
    kaydedilir; günlükler kaydın klasörüne. Beklerken bağlanamamanın son nedenini tell'e söyler (pencere gösterir).
    Bağlanılamazsa (ya da cancelled) ConnectionError."""
    recorder = None if recordings is None else Recorder(recordings, {"host": host})
    source = live.LiveSource(host, port, key=key, recorder=recorder)
    deadline = time.monotonic() + wait_s
    while not source.wait_connected(WAIT_STEP_S) and time.monotonic() < deadline and not cancelled():
        tell(source.trouble)
    if not source.wait_connected(0.0):
        given_up, trouble = cancelled(), source.trouble
        source.close()
        if recorder is not None:
            recorder.close()
            if not any(recorder.counts.values()):  # boş kayıt kalmasın
                shutil.rmtree(recorder.path, ignore_errors=True)
        problem = "bağlanmaktan vazgeçildi" if given_up else f"köprüye {wait_s:.0f} s'de bağlanılamadı ({host})"
        raise ConnectionError(problem if trouble is None else f"{problem}; {trouble}")
    camera, found = calibration.for_hello(source.hello)
    log.info("kalibrasyon: %s", found.name if found else "yok (Nested kamerayı kendisi kestirir)")
    now = bridge_clock(source)
    folder = None if recorder is None else recorder.path
    session = assemble(engine, source, now, lambda: source.last_telemetry, camera, link=source, folder=folder)
    session.recorder = recorder
    if folder is not None:
        session.closers.append(functools.partial(keep_map, session.station, folder))
    session.title = "canlı: USB" if host == "127.0.0.1" else f"canlı: {host}"
    return session


def keep_map(line: Station, folder: Path, name: str = "harita.npz") -> None:
    """Uçuşun haritası, pilotun gördüğü son hâliyle (engel küpleri ve yol; doğu, kuzey, yukarı, m). Kayıttan oynatma
    bunu birebir vermez: canlıda hangi karenin yetiştiği gecikmeye bağlıdır."""
    cubes, path = line.overview()
    if len(path):
        np.savez_compressed(folder / name, engeller=cubes, yol=path)


def replay(engine: Engine, folder: Path, speed: float) -> Session:
    """Kayıt gerçek hızda (ya da speed katı): drone'suz deneme. Köprü yok: otopilot ve klavye yok."""
    from kasif.replay import recorded_camera

    rec = recording.load(folder)
    camera, _ = recorded_camera(rec)
    pace = Pace(speed)
    frames = pace.frames(RecordingSource(rec))
    session = assemble(engine, frames, pace.now, RecordedTelemetry(rec, pace.now), camera)
    session.title = f"kayıt: {folder.name}"
    return session


def fresh(parent: Path, name: str) -> Path:
    """Yeni ve boş bir klasör: adı alınmışsa sonuna sayı eklenir (art arda iki oturum aynı klasöre düşmesin; açmak
    dosya sisteminde tek adım, yarışsız)."""
    parent.mkdir(parents=True, exist_ok=True)
    for count in itertools.count(1):
        folder = parent / (name if count == 1 else f"{name}_{count}")
        try:
            folder.mkdir()
        except FileExistsError:
            continue
        return folder
    raise AssertionError("sayaç bitmez")


def gateway() -> str | None:
    """Bilgisayarın ağının kapısı (varsayılan ağ geçidi). Bilgisayar telefonun hotspot'undayken kapı telefonun
    kendisidir: köprünün adresi olarak önerilir, çünkü hotspot'un adresi günden güne değişiyor. Yalnız işletim
    sisteminin yönlendirme tablosuna bakılır, ağa bir şey yollanmaz. Ağ yoksa None."""
    windll = getattr(ctypes, "windll", None)  # yalnız Windows'ta var
    if windll is None:
        return None
    row = (ctypes.c_uint32 * 14)()  # MIB_IPFORWARDROW; [3] sonraki durak
    (outside,) = struct.unpack("=L", socket.inet_aton("192.0.2.1"))  # belgelere ayrılmış adres: varsayılan yola düşer
    if windll.iphlpapi.GetBestRoute(outside, 0, ctypes.byref(row)) != 0:
        return None
    return socket.inet_ntoa(struct.pack("=L", row[3]))


def adb() -> Path | None:
    """Android'in adb aracı: PATH'te ya da Android SDK'nın yerinde."""
    found = shutil.which("adb")
    if found:
        return Path(found)
    default = Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe"
    return default if default.exists() else None


def forward_usb(tool: Path) -> str | None:
    """USB'den köprüye: PC'nin 9000 ve 9001'i telefonunkine yönlenir (adb forward). Sorun varsa iletisi. Yalnız
    kumandasız deneme için: uçarken telefonun tek USB ucunu kumanda (RC-N1) kullanır (KOPRU, "Bağlantı yolları")."""
    for port in (protocol.CONTROL_PORT, protocol.VIDEO_PORT):
        try:
            done = subprocess.run(
                [str(tool), "forward", f"tcp:{port}", f"tcp:{port}"],
                capture_output=True,
                text=True,
                timeout=ADB_S,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"adb çalışmadı: {error}"
        if done.returncode != 0:
            return (done.stderr or done.stdout).strip() or "adb forward olmadı"
    return None


class Console:
    """Pencerenin arkasındaki iş (Tk'den bağımsız; testler doğrudan çağırır): motor, oturum ve bağlantı kuralları.
    Motor açılışta arka planda bir kez yüklenir; bağlanma ve oda değişimi de arka planda (job). Pencere busy, said ve
    engine_state'i gösterir."""

    def __init__(self, engine: Engine, paths: config.Paths, *, start: Callable[[], None] | None = None) -> None:
        """engine: henüz başlamamış motor; start: onu başlatan (ör. EngineProcess.start; arka planda çağrılır)."""
        self.engine, self.paths = engine, paths
        self.session: Session | None = None
        self.sim_on = False  # sim kipi: açılınca kapanmaz
        self.real_used = False  # gerçek köprüye bağlanıldı ya da bağlanılıyor: sim açılamaz
        self.busy: str | None = None  # arka plandaki iş
        self.said = ""  # son ileti
        self.engine_error: str | None = None
        self._ready = threading.Event()
        self._closed = threading.Event()
        self._cancelled = threading.Event()  # pilot bağlanmaktan vazgeçti
        self._lock = threading.Lock()
        self._job: threading.Thread | None = None
        threading.Thread(target=self._load, args=(start,), name="kasif-motor-yukle", daemon=True).start()

    @property
    def working(self) -> bool:
        return self._job is not None and self._job.is_alive()

    @property
    def connecting(self) -> bool:
        """Gerçek köprü bekleniyor: cancel ile vazgeçilebilir."""
        return self.working and self.real_used

    def cancel(self) -> None:
        """Süren bağlanmadan vazgeçer (ör. adres yanlış): pencere yeni adres alabilsin."""
        self._cancelled.set()

    @property
    def engine_state(self) -> str:
        if not self._ready.is_set():
            return "Nested yükleniyor…"
        return "Nested hazır" if self.engine_error is None else f"Nested yüklenemedi: {self.engine_error}"

    def sim_refusal(self) -> str | None:
        """Sim neden açılamaz (açılabilirse None)."""
        if self.real_used:
            return "Gerçek köprüye bağlanıldı: sim için istasyonu yeniden başlat."
        if self.working:
            return f"Önce şu iş bitsin: {self.busy}"
        return None

    def start_sim(self, site: Site, north: float, east: float, yaw_deg: float) -> str:
        """Sim kipini açar (ya da odayı değiştirir): drone odanın seçilen noktasında yerde."""
        reason = self.sim_refusal()
        if reason is not None:
            return reason
        self.sim_on = True
        moment = datetime.now()  # kayıtların adı gibi, milisaniyesiyle
        name = f"{moment:%Y%m%d_%H%M%S}_{moment.microsecond // 1000:03d}_{site.room.key}"
        folder = fresh(self.paths.recordings.parent / "simulasyon" / "istasyon", name)

        def build() -> Session:
            from kasif.sim.run import station_session  # simin modülleri yalnız sim kipinde

            return station_session(self.engine, site, north, east, yaw_deg, folder)

        self._run(f"simülasyon kuruluyor: {site.room.name}", build)
        return f"Simülasyon: {site.room.name}."

    def connect(self, host: str | None, record: bool) -> str:
        """Gerçek köprüye bağlanır; host None ise USB (adb forward, 127.0.0.1)."""
        if self.sim_on:
            return "Sim kipinde gerçek köprüye bağlanılamaz: istasyonu yeniden başlat."
        if self.working or self.session is not None:
            return "Zaten bağlı ya da bağlanılıyor."
        try:
            key = config.bridge_key()
        except ValueError as error:
            return f"Bağlanılmadı: {error}"
        self.real_used = True
        self._cancelled.clear()
        waiting = f"köprü bekleniyor: {'USB' if host is None else host} (en çok {CONNECT_S:.0f} s)"

        def tell(trouble: str | None) -> None:
            self.busy = waiting if trouble is None else f"{waiting}; {trouble}"

        def build() -> Session:
            address = host
            if address is None:
                tool = adb()
                if tool is None:
                    raise ConnectionError("adb bulunamadı (Android SDK'nın platform-tools'u)")
                problem = forward_usb(tool)
                if problem is not None:
                    raise ConnectionError(f"USB: {problem}")
                address = "127.0.0.1"
            recordings = self.paths.recordings if record else None
            return connect(self.engine, address, key, recordings, cancelled=self._given_up, tell=tell)

        self._run(waiting, build)
        return "Bağlanılıyor…"

    def play(self, name: str, speed: float) -> str:
        """Kayıt gerçek hızda (drone'suz deneme)."""
        self._run(f"kayıt açılıyor: {name}", lambda: replay(self.engine, self.paths.recordings / name, speed))
        return f"Kayıt: {name}."

    def close(self) -> None:
        """Oturumu ve motoru kapatır (pencere kapanınca). Motor yüklenirken kapanırsa yüklenme kesilir."""
        self._closed.set()
        if not self._ready.is_set():
            self.engine.close()  # yüklenmeyi keser: bekleyen iş hemen biter
        if self._job is not None:
            self._job.join(timeout=30.0)
        with self._lock:
            session, self.session = self.session, None
        if session is not None:
            session.close()
        self.engine.close()

    def _given_up(self) -> bool:
        return self._closed.is_set() or self._cancelled.is_set()

    def _run(self, busy: str, build: Callable[[], Session]) -> None:
        """Arka planda: önceki oturum kapanır, motor beklenir, yenisi kurulur."""

        def job() -> None:
            try:
                with self._lock:
                    old, self.session = self.session, None
                if old is not None:
                    self.busy = "önceki oturum kapanıyor"
                    old.close()
                if not self._ready.is_set():
                    self.busy = f"Nested yükleniyor… (sonra: {busy})"
                    self._ready.wait()
                if self._closed.is_set():
                    return
                if self.engine_error is not None:
                    raise RuntimeError(f"Nested yüklenemedi: {self.engine_error}")
                self.busy = busy
                session = build()
                if self._closed.is_set():
                    session.close()
                    return
                self.said = session.title  # oturumdan önce: oturumu gören ileti de görsün
                with self._lock:
                    self.session = session
            except Exception as error:  # bağlanamadı ya da kurulamadı: pencere söyler
                log.exception("oturum kurulamadı")
                self.said = f"Olmadı: {error}"
                if not self.sim_on:
                    self.real_used = False  # gerçek drone'a hiç bağlanılmadı: sim yine seçilebilir
            finally:
                self.busy = None

        self.busy = busy
        self._job = threading.Thread(target=job, name="kasif-oturum", daemon=True)
        self._job.start()

    def _load(self, start: Callable[[], None] | None) -> None:
        try:
            if start is not None:
                start()
        except Exception as error:
            log.exception("motor başlatılamadı")
            self.engine_error = str(error) or type(error).__name__
        finally:
            self._ready.set()
