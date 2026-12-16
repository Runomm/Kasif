"""Sade arayüz (Faz 6d; docs/bilesenler/ARAYUZ.md): yer istasyonunun penceresi ve komut satırı.

Tek bakışta dört şey: kamera görüntüsü, üstten harita, emniyet şeridi (düzey ve gerekçeler) ile pilot öğütleri, durum
satırları. Benzetme: arabanın gösterge paneli: hız, yakıt, uyarı ışıkları; ayrıntı yok, okunması kolay.

Pencere Tkinter'dır (Türkçe yazı için; çekim penceresiyle aynı); görüntü ve harita OpenCV'yle çizilir. 100 ms'de bir
yenilenir. Emniyet denetçisi pencerede değil, hattın kendi iş parçacığında çalışır (kasif.safety.Watch): pencere donsa
ya da kapansa da emniyet sürer.

python scripts/istasyon.py 20261031_000429_514          # kayıt gerçek hızda, pencereyle (drone'suz deneme)
python scripts/istasyon.py 20261031_000429_514 --olc    # ölçüm: pencere yok, izleme günlüğü ve özet
python scripts/istasyon.py --canli 192.168.43.1         # canlı: köprüye bağlanır (--kaydet: uçuşu kaydeder)"""

from __future__ import annotations

import argparse
import base64
import contextlib
import itertools
import json
import logging
import math
import sys
import tkinter as tk
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import numpy.typing as npt

from kasif import calibration, config, live, protocol, recording, station
from kasif.advisor import Advice
from kasif.autopilot import CURIOUS, FULL, Autopilot, Link
from kasif.safety import Verdict, Watch
from kasif.source import RecordingSource
from kasif.sweep import Sweep

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]

PREVIEW = (768, 432)  # görüntü, piksel
MAP_SIZE = (432, 432)  # üstten harita, piksel
MAP_SPAN_M = 6.0  # haritanın merkezden kenara gösterdiği uzaklık
LAYER_M = 0.5  # drone'un yüksekliğinin bu kadar altı ve üstündeki engeller parlak çizilir (o katmanda çarpılır)
REFRESH_MS = 100
CONNECT_S = 120.0  # canlı kipte köprünün bağlanması için beklenen süre: kamera bilgisi hello'dan gelir
PILOT_MINUTES = 5.0  # pencerede keşfin varsayılan süresi
PILOT_RANGE = (0.5, 30.0)  # keşfin süresi bu aralıkta, dakika (30 dk'lık uçuş bile uç bir senaryo: sahibinin sözü)
LEVEL_COLORS = {"tamam": "#2e7d32", "uyarı": "#f9a825", "yavaşla": "#ef6c00", "dur": "#c62828"}  # şeridin rengi


def overview(
    points: Floats,
    path: Floats,
    position: tuple[float, float, float] | None,
    heading_deg: float | None,
    revisit: tuple[float, ...] = (),
    size: tuple[int, int] = MAP_SIZE,
    span_m: float = MAP_SPAN_M,
) -> Image:
    """Üstten harita: kuzey yukarıda, drone ortada. Engeller drone'un katmanındaysa (±0,5 m) açık, değilse koyu gri;
    yol camgöbeği; yeniden bakılacak yönler sarı ışınlar; drone yeşil üçgen (burnu baktığı yöne). Köşede 1 m'lik
    ölçek."""
    width, height = size
    image = np.full((height, width, 3), 28, dtype=np.uint8)
    scale = min(width, height) / (2.0 * span_m)  # piksel / m
    if position is not None:
        center = np.array(position[:2])
    elif len(path):
        center = path[-1, :2]
    else:
        center = np.zeros(2)

    def pixels(xy: Floats) -> npt.NDArray[np.int32]:
        u = width / 2 + (xy[:, 0] - center[0]) * scale
        v = height / 2 - (xy[:, 1] - center[1]) * scale
        return np.stack([u, v], axis=1).round().astype(np.int32)

    for metre in range(-int(span_m), int(span_m) + 1):  # 1 m'lik ızgara
        x = int(width / 2 + (metre - center[0] % 1.0) * scale)
        y = int(height / 2 + (metre + center[1] % 1.0) * scale)
        cv2.line(image, (x, 0), (x, height), (44, 44, 44), 1)
        cv2.line(image, (0, y), (width, y), (44, 44, 44), 1)
    if len(points):
        at = pixels(points)
        inside = (at[:, 0] >= 0) & (at[:, 0] < width) & (at[:, 1] >= 0) & (at[:, 1] < height)
        level = position[2] if position is not None else float(np.median(points[:, 2]))
        layer = np.abs(points[:, 2] - level) <= LAYER_M
        image[at[inside & ~layer, 1], at[inside & ~layer, 0]] = (90, 90, 90)
        image[at[inside & layer, 1], at[inside & layer, 0]] = (235, 235, 235)
    if len(path) >= 2:
        cv2.polylines(image, [pixels(path).reshape(-1, 1, 2)], False, (210, 200, 0), 1, cv2.LINE_AA)
    middle = (width // 2, height // 2) if position is not None else None
    if middle is not None:
        for where in revisit:
            tip = _toward(middle, where, 1.5 * scale)
            cv2.line(image, middle, tip, (0, 215, 255), 2, cv2.LINE_AA)
        if heading_deg is not None:
            nose = _toward(middle, heading_deg, 14.0)
            left = _toward(middle, heading_deg + 140.0, 9.0)
            right = _toward(middle, heading_deg - 140.0, 9.0)
            cv2.fillPoly(image, [np.array([nose, left, right], dtype=np.int32)], (60, 200, 60), cv2.LINE_AA)
        else:
            cv2.circle(image, middle, 6, (60, 200, 60), -1, cv2.LINE_AA)
    bar = round(scale)  # 1 m
    cv2.line(image, (12, height - 14), (12 + bar, height - 14), (200, 200, 200), 2)
    cv2.putText(image, "1 m", (16 + bar, height - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.putText(image, "N", (width - 22, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)
    return image


def _toward(start: tuple[int, int], heading_deg: float, length: float) -> tuple[int, int]:
    """Pusula açısı yönünde (kuzey yukarı, doğu sağ) length piksel ötedeki nokta."""
    angle = math.radians(heading_deg)
    return round(start[0] + math.sin(angle) * length), round(start[1] - math.cos(angle) * length)


def preview(frame: Any, size: tuple[int, int] = PREVIEW) -> Image | None:
    """Kameranın son karesi, pencerenin boyunda (BGR)."""
    if frame is None:
        return None
    rgb = frame.rgb()
    out: Image = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), size, interpolation=cv2.INTER_AREA)
    return out


def _n(value: float | None, digits: int = 1, unit: str = "") -> str:
    """Türkçe ondalık (virgül); bilinmiyorsa uzun çizgi."""
    if value is None or not math.isfinite(value):
        return "—"
    return f"{value:.{digits}f}".replace(".", ",") + unit


def status_lines(status: station.Status, turn_dps: float = math.nan) -> list[str]:
    """Durum satırları: bağlantı, yükseklik, harita, konum, seçici."""
    sample = status.telemetry
    tof = None if sample is None else sample.tof
    altitude = None if sample is None else sample.altitude
    battery = None if sample is None else sample.battery
    speed = None if sample is None or sample.velocity is None else float(np.linalg.norm(sample.velocity))
    chain, loop, drawn = (_n(part / 1000.0) for part in status.parts_ms)
    rejected = ", ".join(f"{why} {count}" for why, count in sorted(status.rejected.items())) or "yok"
    return [
        f"Bağlantı: telemetri {_n(status.telemetry_age_ms / 1000.0, 1, ' s')} · görüntü "
        f"{_n(status.frame_age_ms / 1000.0, 1, ' s')} · batarya {_n(battery, 0, '%')}",
        f"Yükseklik: ToF {_n(tof, 2, ' m')} · barometre {_n(altitude, 1, ' m')} · hız {_n(speed, 1, ' m/s')} · "
        f"dönüş {_n(turn_dps, 0, '°/s')}",
        f"Harita: {status.mapped}/{status.keyframes} anahtar kare · sırada {status.queue} · işlenme "
        f"{_n(status.work_ms / 1000.0, 1, ' s')} (zincir {chain}, döngü {loop}, harita {drawn}) · bekleyiş "
        f"{_n(status.wait_ms / 1000.0, 1, ' s')}",
        f"Konum: {status.segments} parça · {status.loops} döngü · son bilinen {_n(status.lost_ms / 1000.0, 1, ' s')} "
        f"önce · ölçek {_n(status.scale, 2)} · son hüküm {status.verdict or '—'}",
        f"Seçicinin reddettikleri: {rejected} · zayıf {status.weak} · motor hatası {status.engine_errors}",
    ]


def banner(verdict: Verdict) -> tuple[str, str]:
    """Emniyet şeridinin yazısı ve rengi: düzey ve en ağır gerekçe."""
    if not verdict.findings:
        return "TAMAM", LEVEL_COLORS["tamam"]
    return f"{verdict.level.upper()}: {verdict.findings[0].text}", LEVEL_COLORS[verdict.level]


def notes(verdict: Verdict, advice: list[Advice]) -> str:
    """Şeridin altındaki satırlar: öteki gerekçeler ve pilot öğütleri."""
    rest = [f"• {finding.text}" for finding in verdict.findings[1:]]
    tips = [f"→ {tip.text}" for tip in advice]
    return "\n".join(rest + tips)


@dataclass(frozen=True)
class View:
    """Pencerenin bir anlık içeriği."""

    banner: tuple[str, str]
    notes: str
    lines: list[str]
    preview: Image | None
    map: Image


class Pilot:
    """Pencereden otopilot (yalnız canlıda; [OTOPILOT](docs/bilesenler/OTOPILOT.md)): kip ve süreyle keşfi başlatır,
    bırakır, durumunu söyler. Uçuş kararı pilotundur (AGENTS, "Uçuş"): düğmeye o basar; kumandanın çubuğuna dokununca
    ya da "Bırak"a basınca otopilot bırakır, kumanda drone'u yeniden yönetir."""

    def __init__(self, line: station.Station, watch: Watch, link: Link | None, journal: Path | None = None) -> None:
        self.station, self.watch, self.link, self.journal = line, watch, link, journal
        self.current: Autopilot | None = None

    @property
    def flying(self) -> bool:
        return self.current is not None and not self.current.done.is_set()

    def start(self, mode: str, minutes: float) -> str:
        """Keşfi başlatır; sonucu bir cümleyle söyler."""
        if self.link is None:
            return "Otopilot yalnız canlıda."
        if self.flying:
            return "Otopilot zaten uçuyor."
        low, high = PILOT_RANGE
        if not low <= minutes <= high:
            return f"Süre {low:g}–{high:g} dakika olmalı."
        self.current = Autopilot(
            self.station, self.watch, self.link, duration_s=minutes * 60.0, mode=mode, journal=self.journal
        ).start()
        return f"Keşif başladı: {mode} kipi, {minutes:g} dakika."

    def stop(self) -> str:
        """Otopilotu bırakır (çubuk sıfır, sanal çubuk kapalı)."""
        if not self.flying or self.current is None:
            return "Otopilot uçmuyor."
        self.current.stop()
        return "Otopilot bırakıldı: kumanda yönetiyor."

    def summary(self) -> str:
        if self.current is None:
            return "Otopilot: kapalı"
        return f"Otopilot: {self.current.state if self.flying else self.current.result}"


class Dashboard:
    """Pencerenin içeriğini hazırlar (Tk'den bağımsız; testler doğrudan çağırır)."""

    def __init__(self, line: station.Station, watch: Watch, pilot: Pilot | None = None) -> None:
        self.station = line
        self.watch = watch
        self.pilot = pilot

    def view(self) -> View:
        latest = self.watch.latest or self.watch.check()
        status, verdict, advice = latest
        points, path = self.station.overview()
        drawn = overview(points, path, status.position, status.heading_deg, status.revisit)
        return View(
            banner=banner(verdict),
            notes=notes(verdict, advice),
            lines=([self.pilot.summary()] if self.pilot is not None else [])
            + status_lines(status, self.watch.advisor.turn_dps),
            preview=preview(self.station.preview()),
            map=drawn,
        )


@dataclass(frozen=True)
class Controls:
    """Pencerenin göstergeleri (testler okur)."""

    preview: tk.Label
    map: tk.Label
    banner: tk.Label
    notes: tk.Label
    status: tk.Label
    start: tk.Button | None = None  # otopilot düğmeleri ve iletisi (yalnız canlıda)
    release: tk.Button | None = None
    said: tk.Label | None = None


def _photo(image: Image) -> tk.PhotoImage:
    ok, png = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("görüntü PNG'ye çevrilemedi")
    return tk.PhotoImage(data=base64.b64encode(png.tobytes()))


def build(root: tk.Tk, dashboard: Dashboard) -> Controls:
    """Pencereyi kurar: üstte görüntü ve harita, altında emniyet şeridi, öğütler ve durum satırları; 100 ms'de
    yenilenir."""
    root.title("Kâşif · yer istasyonu")
    top = tk.Frame(root)
    top.pack(padx=10, pady=(10, 0), anchor="w")
    images: dict[str, tk.PhotoImage] = {
        "preview": tk.PhotoImage(width=PREVIEW[0], height=PREVIEW[1]),
        "map": tk.PhotoImage(width=MAP_SIZE[0], height=MAP_SIZE[1]),
    }
    shown = tk.Label(top, bg="#202020", image=images["preview"])
    shown.pack(side="left")
    drawn = tk.Label(top, bg="#202020", image=images["map"])
    drawn.pack(side="left", padx=(8, 0))
    strip = tk.Label(root, font=("Segoe UI", 15, "bold"), fg="white", anchor="w", padx=10, pady=4)
    strip.pack(fill="x", padx=10, pady=(8, 0))
    text = tk.Label(root, justify="left", anchor="w", font=("Segoe UI", 11), wraplength=PREVIEW[0] + MAP_SIZE[0])
    text.pack(fill="x", padx=10)
    lines = tk.Label(root, justify="left", anchor="w", font=("Segoe UI", 10))
    lines.pack(fill="x", padx=10, pady=(4, 10))
    buttons = _pilot_row(root, dashboard.pilot) if dashboard.pilot is not None else (None, None, None)

    def tick() -> None:
        view = dashboard.view()
        if view.preview is not None:
            images["preview"] = _photo(view.preview)
            shown.config(image=images["preview"])
        images["map"] = _photo(view.map)
        drawn.config(image=images["map"])
        strip.config(text=view.banner[0], bg=view.banner[1])
        text.config(text=view.notes)
        lines.config(text="\n".join(view.lines))
        root.after(REFRESH_MS, tick)

    tick()
    return Controls(shown, drawn, strip, text, lines, *buttons)


def _pilot_row(root: tk.Tk, pilot: Pilot) -> tuple[tk.Button, tk.Button, tk.Label]:
    """Otopilotun satırı: kip, süre (dakika), "Keşfi başlat", "Bırak" ve ileti."""
    row = tk.Frame(root)
    row.pack(fill="x", padx=10, pady=(0, 10))
    mode = tk.StringVar(value=FULL)
    for value in (FULL, CURIOUS):
        tk.Radiobutton(row, text=value, variable=mode, value=value).pack(side="left")
    minutes = tk.StringVar(value=f"{PILOT_MINUTES:g}")
    tk.Spinbox(row, from_=PILOT_RANGE[0], to=PILOT_RANGE[1], width=4, textvariable=minutes).pack(side="left")
    tk.Label(row, text="dk").pack(side="left", padx=(2, 8))
    said = tk.Label(row, anchor="w")

    def begin() -> None:
        try:
            amount = float(minutes.get().replace(",", "."))
        except ValueError:
            said.config(text="Süreyi sayı olarak yaz.")
            return
        said.config(text=pilot.start(mode.get(), amount))

    start = tk.Button(row, text="Keşfi başlat", command=begin)
    start.pack(side="left")
    release = tk.Button(row, text="Bırak", command=lambda: said.config(text=pilot.stop()), bg="#c62828", fg="white")
    release.pack(side="left", padx=8)
    said.pack(side="left")
    return start, release, said


def window(dashboard: Dashboard, on_close: Callable[[], None], root_factory: Callable[[], Any] = tk.Tk) -> None:
    """Pencereyi açar; kapatılana kadar sürer."""
    import ctypes

    windll = getattr(ctypes, "windll", None)  # yalnız Windows'ta var
    if windll is not None:
        with contextlib.suppress(AttributeError, OSError):
            windll.shcore.SetProcessDpiAwareness(1)  # yazılar bulanık değil keskin
    root = root_factory()
    build(root, dashboard)

    def close() -> None:
        on_close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


def main(argv: list[str] | None = None) -> int:
    """scripts/istasyon.py'nin komut satırı: kayıt gerçek hızda (pencereli ya da ölçüm) ya da canlı köprü."""
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="scripts/istasyon.py", description="Yer istasyonu: canlı hat ve arayüz")
    parser.add_argument("kayit", nargs="?", help="kaydın adı (data/kayitlar altındaki klasör)")
    parser.add_argument("--canli", metavar="IP", help="köprünün (telefonun) IP adresi: canlı")
    parser.add_argument("--hiz", type=float, default=1.0, help="kaydın oynatma hızı (1: gerçek hız)")
    parser.add_argument("--olc", action="store_true", help="ölçüm: pencere yok; izleme günlüğü ve özet")
    parser.add_argument("--kaydet", action="store_true", help="canlıda köprüden geleni kaydet (data/kayitlar)")
    parser.add_argument("--ozet", action="store_true", help="canlı uçuştan sonra kaydın günlüklerinin özeti")
    parser.add_argument("--tekrar", type=int, default=1, help="ölçümde kayıt art arda kaç kez oynatılır (uzun oynatma)")
    parser.add_argument(
        "--gorsel", action="store_true", help="--olc'ta haritalama sürecini kaydet ve çiz (kasif.visual; renkli harita)"
    )
    args = parser.parse_args(argv)
    if (args.kayit is None) == (args.canli is None):
        parser.error("bir kayıt adı ya da --canli IP gerekli (ikisi birden değil)")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.ozet:
        if args.kayit is None:
            parser.error("--ozet yalnız kayıtla")
        print(json.dumps(review(config.load().recordings / args.kayit), ensure_ascii=False, indent=1))
        return 0
    if args.olc:
        if args.kayit is None:
            parser.error("--olc yalnız kayıtla")
        watch = None
        if args.gorsel:  # kendi kayıtlarımız: çıktı depo dışında (data/analiz/istasyon/gorsel/<kayıt>)
            from kasif import visual

            watch = visual.DataRecorder(config.load().recordings.parent / "analiz" / "istasyon" / "gorsel")
        summary, journal = station.measure(args.kayit, args.hiz, repeat=args.tekrar, watch=watch)
        print(json.dumps(asdict(summary), ensure_ascii=False, indent=1))
        print(f"günlük: {journal}")
        if watch is not None:
            folder = watch.folder / args.kayit
            print(f"{visual.render_data(folder, folder / 'kareler', args.kayit)} kare: {folder / 'kareler'}")
        return 0
    return run(args.kayit, args.canli, args.hiz, args.kaydet)


def review(folder: Path) -> dict[str, Any]:
    """Canlı uçuştan sonra kaydın özeti (docs/UCUS_PLANI.md): hattın günlüğünden gecikme, sıra, anahtar karelerin
    kararları ve zincirin tutmayan denetimleri; emniyetin günlüğünden düzeylerde ve bulgularda geçen süre (s) ve
    yollanan dur komutu; telemetride çubukların ve DJI'ın konum kaynağının payı. Günlüğü olmayan kayıtta (eski kayıt ya
    da --kaydet'siz uçuş) yalnız telemetri."""
    out: dict[str, Any] = {}
    end: float | None = None
    path = folder / "izleme.jsonl"
    if path.is_file():
        rows = _rows(path)
        if rows:
            end = rows[-1]["t"]
            out["hat"] = asdict(station.summarize(path))
            mapped = [after for before, after in itertools.pairwise(rows) if after["mapped"] > before["mapped"]]
            out["kararlar"] = dict(Counter(row["verdict"] for row in mapped))  # yaklaşık: satır 0,5 s'de bir
            out["denetim"] = dict(Counter(problem for row in mapped for problem in row["problems"]))
    path = folder / "emniyet.jsonl"
    if path.is_file():
        rows = _rows(path)
        levels: Counter[str] = Counter()
        findings: Counter[str] = Counter()
        for row, following in itertools.zip_longest(rows, rows[1:]):
            stop = following["t"] if following is not None else (end if end is not None else row["t"])
            seconds = max(0.0, (stop - row["t"]) / 1000)
            levels[row["level"]] += seconds
            for level, code, _ in row["findings"]:
                findings[f"{level}: {code}"] += seconds
        out["emniyet_s"] = {level: round(seconds, 1) for level, seconds in levels.items()}
        out["bulgu_s"] = {name: round(seconds, 1) for name, seconds in findings.most_common()}
        out["dur_komutu"] = rows[-1]["stops"] if rows else 0
    telemetry = recording.load(folder).telemetry
    out["telemetri"] = {
        "örnek": len(telemetry),
        "çubuklu": sum(sample.sticks is not None for sample in telemetry),
        "konum_kaynağı": dict(Counter(s.positioning for s in telemetry if s.positioning is not None)),
    }
    return out


def _rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(name: str | None, host: str | None, speed: float, keep: bool, open_window: Callable[..., None] = window) -> int:
    """Kayıttan (gerçek hızda) ya da canlı köprüden hattı kurar, emniyet bekçisini başlatır, pencereyi açar."""
    from kasif.engine_process import EngineProcess, NestedSpec  # ekran kartı süreci yalnız burada açılır
    from kasif.recorder import Recorder
    from kasif.replay import recorded_camera

    paths = config.load()
    engine = EngineProcess(NestedSpec(paths.models))
    engine.start()
    source: live.LiveSource | None = None
    recorder: Recorder | None = None
    try:
        if host is not None:
            try:
                key = config.bridge_key()
            except ValueError as error:
                print(f"bağlanılmadı: {error}")
                return 1
            if keep:
                recorder = Recorder(paths.recordings, {"host": host})
            source = live.LiveSource(host, protocol.CONTROL_PORT, key=key, recorder=recorder)
            clock = source.clock

            def now() -> float:
                offset = clock.offset_ms
                return live.now_ms() + (offset if offset is not None else 0.0)

            bridge = source

            def telemetry() -> protocol.Telemetry | None:
                return bridge.last_telemetry

            print(f"köprü bekleniyor: {host}")
            if not source.wait_connected(CONNECT_S):
                print(f"köprüye {CONNECT_S:.0f} s'de bağlanılamadı")
                return 1
            camera, found = calibration.for_hello(source.hello)
            print(f"kalibrasyon: {found.name}" if found else "kalibrasyon yok: Nested kamerayı kendisi kestirir")
            line = station.Station(engine, now, telemetry, camera)
            frames: Any = source
            command = source.command
        else:
            assert name is not None
            rec = recording.load(paths.recordings / name)
            camera, _ = recorded_camera(rec)
            pace = station.Pace(speed)
            line = station.Station(engine, pace.now, station.RecordedTelemetry(rec, pace.now), camera)
            frames = pace.frames(RecordingSource(rec))
            command = None
        folder = None if recorder is None else recorder.path  # kayıtla birlikte durum ve karar günlükleri
        runner = station.Runner(line, frames, None if folder is None else folder / "izleme.jsonl").start()
        helpers = [] if source is None else [Sweep(source.command, lambda: source.lag if source else None)]
        journal = None if folder is None else folder / "emniyet.jsonl"
        watch = Watch(line, command=command, helpers=helpers, journal=journal).start()
        flights = None if folder is None else folder / "otopilot.jsonl"
        pilot = None if source is None else Pilot(line, watch, source, flights)

        def close() -> None:
            if pilot is not None:
                pilot.stop()
            watch.stop()
            if source is not None:
                source.close()  # okuyan taraf gelmiş kareleri bitirince durur; hat ardından kapanır
            runner.stop()

        open_window(Dashboard(line, watch, pilot), close)
    finally:
        if source is not None:
            source.close()
        if recorder is not None:
            recorder.close()
        engine.close()
    return 0
