"""Sade arayüz (Faz 6d; docs/bilesenler/ARAYUZ.md; sim kipi ve klavye: docs/SIM_ISTASYONU.md): yer istasyonunun
penceresi ve komut satırı.

Tek bakışta: kamera görüntüsü, üstten harita, emniyet şeridi (düzey ve gerekçeler) ile pilot öğütleri, durum satırları;
altında otopilotun ve klavyenin satırları. Benzetme: arabanın gösterge paneli: hız, yakıt, uyarı ışıkları; ayrıntı yok,
okunması kolay.

Pencere bağlantıdan önce açılır; Nested arka planda yüklenir (kasif.session.Console). Sol üstte sim kipi (açılınca
kapanmaz), yanında gerçek köprünün bağlantısı (Wi-Fi; kumandasız denemede USB). Pencere Tkinter'dır (Türkçe yazı
için). Kamera görüntüsü kendi döngüsünde akar: yeni kare gelince Windows'un doğrudan çizimiyle basılır (Picture). Üstten
harita ve yazılar 200 ms'de bir yenilenir. Emniyet denetçisi hattın kendi iş parçacığında
çalışır (kasif.safety.Watch): pencere donsa ya da kapansa da emniyet sürer. Klavyenin çubuğunu da kendi iş parçacığı
yollar (kasif.manual); pencere donarsa tuşlar bırakılmış sayılır.

python scripts/istasyon.py                              # pencere: sim kipi ya da köprüye bağlan (Wi-Fi, USB)
python scripts/istasyon.py --canli 192.168.43.1         # açılınca köprüye bağlanır (--kaydet: uçuşu kaydeder)
python scripts/istasyon.py 20261031_000429_514          # kayıt gerçek hızda, pencereyle (drone'suz deneme)
python scripts/istasyon.py 20261031_000429_514 --olc    # ölçüm: pencere yok, izleme günlüğü ve özet"""

from __future__ import annotations

import argparse
import base64
import contextlib
import ctypes
import functools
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
from tkinter import messagebox
from typing import Any

import cv2
import numpy as np
import numpy.typing as npt

from kasif import config, recording, station
from kasif.advisor import Advice
from kasif.autopilot import FULL
from kasif.engine import Engine
from kasif.manual import GIMBAL_STEP_DEG, MOVES, Manual, key_name
from kasif.safety import Verdict
from kasif.session import MODES, PILOT_MINUTES, PILOT_RANGE, TAKEOFF_TEXT, Console, Pilot, Session, gateway
from kasif.source import Frame

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]

PREVIEW = (768, 432)  # görüntü, piksel
MAP_SIZE = (432, 432)  # üstten harita, piksel
MAP_SPAN_M = 6.0  # haritanın merkezden kenara gösterdiği uzaklık
LAYER_M = 0.5  # drone'un yüksekliğinin bu kadar altı ve üstündeki engeller parlak çizilir (o katmanda çarpılır)
REFRESH_MS = 200  # üstten harita ve yazılar
VIDEO_MS = 15  # yeni kamera karesi bu aralıkla yoklanır (kare 33 ms'de bir gelir)
PLAN_SIZE = (560, 560)  # oda seçiminde planın en büyük boyu, piksel
DRAG_PX = 10  # planda bundan uzun sürükleme drone'un burnunu çevirir
WIFI_IP = "192.168.43.1"  # ağ yokken adres alanında duran örnek; ağ gelince kapısı (telefon) yazılır
MAP3D_SIZE = (960, 540)  # 3B harita penceresinin boyu, piksel
MAP3D_MS = 30  # 3B pencere yeni resme bu aralıkla bakar (çizim ayrı süreçte; yeni resim yoksa iş yok)
LEVEL_COLORS = {"tamam": "#2e7d32", "uyarı": "#f9a825", "yavaşla": "#ef6c00", "dur": "#c62828"}  # şeridin rengi
IDLE_COLOR = "#546e7a"  # bağlı değilken şeridin rengi
SIM_COLOR = "#6a1b9a"  # sim kipinin rengi (mor): bağlantı satırı ve görüntünün etiketi
GO_COLOR, STOP_COLOR = "#2e7d32", "#ef6c00"  # haritalamanın düğmesi: başla yeşil, durdur turuncu
TITLE = "Kâşif · yer istasyonu"
KEYS_HELP = (
    "Klavye (kumanda Mod 2): ↑/↓ ileri-geri · ←/→ yana · W/S yüksel-alçal · A/D dön · R/F gimbal · T kalkış · "
    "L iniş · U GPS'siz kalkış · Boşluk DUR (otopilot ve klavye bırakır)"
)
WEAK_LINK = "→ Telefonla bağlantı zayıf: dizüstünü telefona yaklaştır. Telefonun ağı 5 GHz bandında olsun."
LEFT_LINK = "→ Dizüstü telefonun ağından çıktı (Windows başka bir ağa geçmiş olabilir): Wi-Fi'dan telefonu yeniden seç."
LEFT_MS = 1500.0  # telemetri bu kadar gelmiyorsa dizüstünün ağına bakılır
RENEW_QUESTION = (
    "Şimdiki harita bırakılıp buradan yeni bir harita başlatılsın mı?\n\nUçuşun kaydı sürer; eski harita kaydın "
    "klasöründe kalır (harita_1.npz, harita_2.npz…)."
)
LAUNCH_QUESTION = (
    "Drone yerde: otopilot önce kalkacak (DJI yaklaşık 1 m'ye çıkarır), sonra çevresini tarayacak.\n\nÜstü ve çevresi "
    "açık mı, kumanda elinde mi?"
)
UNLOCK_QUESTION = (
    "GPS'siz kalkışa izin verilsin mi?\n\nGPS zayıfken DJI kalkışı kilitler. İzin verirsen drone yerini yalnız aşağı "
    "bakan kamerasıyla tutar: ışık ve desenli bir zemin gerekir, kumanda elinde olsun."
)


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


def preview(frame: Frame, size: tuple[int, int] = PREVIEW) -> Image:
    """Kameranın karesi, pencerenin boyunda (BGR): küçültme ve renk çözücünün kendi çevirisinde, tek adımda."""
    assert frame.image is not None  # istasyon yalnız kullanılabilir kareyi gösterir
    return np.asarray(frame.image.to_ndarray(format="bgr24", width=size[0], height=size[1]), dtype=np.uint8)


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
    map: Image


def sim_tag(image: Image) -> Image:
    """Görüntünün sol üstüne mor "SİMÜLASYON" etiketi: sahibi gerçek uçuşla karıştırmasın."""
    from kasif.visual import text

    out = image.copy()
    cv2.rectangle(out, (0, 0), (172, 34), (154, 27, 106), -1)  # SIM_COLOR (BGR)
    text(out, "SİMÜLASYON", (12, 25), (255, 255, 255), 20)
    return out


class Dashboard:
    """Pencerenin içeriğini hazırlar (Tk'den bağımsız; testler doğrudan çağırır)."""

    def __init__(self, console: Console) -> None:
        self.console = console
        self._frame: Frame | None = None  # en son gösterilen kare

    def view(self) -> View:
        session = self.console.session
        if session is None:
            return self._idle()
        latest = session.watch.latest or session.watch.check()
        status, verdict, advice = latest
        points, path = session.station.overview()
        drawn = overview(points, path, status.position, status.heading_deg, status.revisit)
        lines = status_lines(status, session.watch.advisor.turn_dps)
        if session.manual is not None:
            lines.insert(0, session.manual.summary())
        if session.pilot is not None:
            lines.insert(0, session.pilot.summary())
        if session.card is not None:
            lines.insert(0, session.card())  # simde karne
        text = notes(verdict, advice)
        link = session.link
        if link is not None and status.telemetry_age_ms > LEFT_MS and link.host not in ("127.0.0.1", gateway()):
            text = f"{text}\n{LEFT_LINK}".lstrip()
        elif link is not None and link.clock.weak:
            text = f"{text}\n{WEAK_LINK}".lstrip()
        return View(banner(verdict), text, lines, drawn)

    def picture(self) -> Image | None:
        """Kameranın yeni karesi (pencerenin boyunda, BGR); son çağrıdan beri yeni kare yoksa None."""
        session = self.console.session
        frame = None if session is None else session.station.preview()
        if frame is None or frame is self._frame:
            return None
        self._frame = frame
        shown = preview(frame)
        return sim_tag(shown) if session is not None and session.sim is not None else shown

    def _idle(self) -> View:
        console = self.console
        text = console.busy or console.said or "Bağlı değil: sol üstten sim kipini seç ya da köprüye bağlan."
        empty = np.zeros((0, 3))
        return View(("BAĞLI DEĞİL", IDLE_COLOR), text, [console.engine_state], overview(empty, empty, None, None))


@dataclass(frozen=True)
class RoomChooser:
    """Oda seçimi penceresi: kartlar (oda anahtarıyla), ileti, "Başla" ve planın tıklama ve sürükleme işleyicileri
    (planın pikseli; testler doğrudan çağırır: gizli pencereye fare olayı gitmiyor)."""

    window: tk.Toplevel
    cards: dict[str, tk.Button]
    info: tk.Label
    begin: tk.Button
    click: Callable[[int, int], None]
    drag: Callable[[int, int], None]


@dataclass(frozen=True)
class Keys:
    """Klavyenin pencere işleyicileri: tuş basıldı, bırakıldı, pencerenin odağı gitti."""

    press: Callable[[Any], str | None]
    release: Callable[[Any], None]
    forget: Callable[[Any], None]

    def bind(self, window: tk.Tk | tk.Toplevel) -> None:
        """Tuşları pencereye bağlar. Tk bir pencerenin tuşlarını ötekine iletmez: 3B harita öndeyken de uçurmak ve
        Boşluk'un DUR olması için o pencere de bağlanır."""
        window.bind("<KeyPress>", self.press)
        window.bind("<KeyRelease>", self.release)
        window.bind("<FocusOut>", self.forget)


@dataclass(frozen=True)
class Controls:
    """Pencerenin göstergeleri ve düğmeleri (testler okur ve basar)."""

    preview: tk.Label
    map: tk.Label
    banner: tk.Label
    notes: tk.Label
    status: tk.Label
    sim: tk.Checkbutton  # sol üstte sim kipi
    connect: tk.Button
    message: tk.Label  # bağlantı satırının iletisi
    mapping: tk.Button  # haritalamaya başla / durdur
    renew: tk.Button  # yeni harita
    start: tk.Button  # otopilotu seçili kiple başlat
    release: tk.Button
    said: tk.Label  # otopilotun ve klavyenin iletisi
    keys: Keys  # klavyenin işleyicileri (testler olay vererek çağırır)


class _BitmapHeader(ctypes.Structure):
    """Windows'un BITMAPINFOHEADER'ı."""

    _fields_ = (
        ("size", ctypes.c_uint32),
        ("width", ctypes.c_int32),
        ("height", ctypes.c_int32),
        ("planes", ctypes.c_uint16),
        ("bits", ctypes.c_uint16),
        ("rest", ctypes.c_uint32 * 6),  # sıkıştırma yok, öteki alanlar 0
    )


class Picture:
    """Pencerede bir resim alanı: Windows'un kendi çizimiyle (GDI) doğrudan boyanır. PNG'ye çevirip Tk'ye vermek 768 ×
    432 görüntüde 61 ms sürüyordu, bu 0,6 ms (2026-12-19)."""

    def __init__(self, widget: tk.Misc) -> None:
        self.widget = widget
        self.image: Image | None = None

    def show(self, image: Image) -> None:
        """image: BGR, genişliği 4'ün katı (Windows satırları 4 baytta hizalı ister)."""
        self.image = np.ascontiguousarray(image)
        self.paint()

    def paint(self) -> None:
        """Son resmi (yeniden) boyar: pencerenin üstü açılınca Tk alanı boş çizer."""
        windll = getattr(ctypes, "windll", None)  # yalnız Windows'ta var
        if self.image is None or windll is None:
            return
        height, width = self.image.shape[:2]
        header = _BitmapHeader(ctypes.sizeof(_BitmapHeader), width, -height, 1, 24)  # eksi: ilk satır üstte
        window = self.widget.winfo_id()
        context = windll.user32.GetDC(window)
        pixels = self.image.ctypes.data_as(ctypes.c_void_p)
        box = (0, 0, width, height)
        windll.gdi32.StretchDIBits(context, *box, *box, pixels, ctypes.byref(header), 0, 0x00CC0020)  # SRCCOPY
        windll.user32.ReleaseDC(window, context)


def _photo(image: Image) -> tk.PhotoImage:
    ok, png = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("görüntü PNG'ye çevrilemedi")
    return tk.PhotoImage(data=base64.b64encode(png.tobytes()))


def _confirm(root: tk.Misc, title: str, question: str) -> bool:
    """Varsayılanı "Hayır" olan onay penceresi."""
    return bool(messagebox.askyesno(title, question, default="no", parent=root))


def build(
    root: tk.Tk | tk.Toplevel, dashboard: Dashboard, confirm: Callable[[tk.Misc, str, str], bool] = _confirm
) -> Controls:
    """Pencereyi kurar: üstte bağlantı satırı (sol başta sim kipi), görüntü ve harita, emniyet şeridi, öğütler, durum
    satırları, uçuşun satırı ve klavyenin yardımı. confirm: onay penceresi (kalkış, iniş, yeni
    harita)."""
    console = dashboard.console
    root.title(TITLE)
    sim, connect, message, refresh_bar = _connection_bar(root, console)
    top = tk.Frame(root)
    top.pack(padx=10, pady=(8, 0), anchor="w")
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
    lines.pack(fill="x", padx=10, pady=(4, 6))
    mapping, renew, start, release, said = _pilot_rows(root, console, confirm, lambda: keys)
    tk.Label(root, text=KEYS_HELP, anchor="w", fg="#455a64", font=("Segoe UI", 9)).pack(fill="x", padx=10, pady=(0, 8))
    keys = _bind_keys(root, console, said, confirm)
    for widget in (shown, drawn, strip, text, lines):  # görüntüye tıklayınca yazı alanından çıkılır: tuşlar uçurur
        widget.bind("<Button-1>", lambda event: root.focus_set())

    film, plan = Picture(shown), Picture(drawn)

    def play() -> None:
        if not root.winfo_exists():  # pencere kapandı
            return
        image = dashboard.picture()
        if image is not None:
            film.show(image)
        session = console.session
        if session is not None and session.manual is not None:
            session.manual.beat()  # pencere yaşıyor: basılı tuşlar geçerli
        root.after(VIDEO_MS, play)

    def tick() -> None:
        if not root.winfo_exists():
            return
        view = dashboard.view()
        plan.show(view.map)
        film.paint()
        strip.config(text=view.banner[0], bg=view.banner[1])
        text.config(text=view.notes)
        lines.config(text="\n".join(view.lines))
        refresh_bar()
        session = console.session
        on = session is not None and session.station.mapping_on
        mapping.config(text="Haritalamayı durdur" if on else "Haritalamaya başla", bg=STOP_COLOR if on else GO_COLOR)
        root.title(TITLE if session is None else f"{TITLE} · {session.title}")
        root.after(REFRESH_MS, tick)

    tick()
    play()
    return Controls(shown, drawn, strip, text, lines, sim, connect, message, mapping, renew, start, release, said, keys)


def _button(root: tk.Misc, parent: tk.Misc, text: str, command: Callable[[], None], **options: Any) -> tk.Button:
    """Odak almayan düğme: Boşluk (DUR) hiçbir düğmeye basmasın; basınca odak pencereye döner (tuşlar uçursun)."""

    def pressed() -> None:
        root.focus_set()
        command()

    return tk.Button(parent, text=text, command=pressed, takefocus=0, **options)


def _connection_bar(
    root: tk.Tk | tk.Toplevel, console: Console
) -> tuple[tk.Checkbutton, tk.Button, tk.Label, Callable[[], None]]:
    """Sol üstte sim kipi; yanında gerçek köprü: Wi-Fi (telefonun adresi) ya da USB, kaydet, bağlan; sonda ileti. Adres
    alanı bilgisayarın ağının kapısını izler: telefonun hotspot'una bağlanınca telefonun adresi kendiliğinden gelir
    (elle yazılana dokunulmaz). USB yalnız kumandasız deneme için: uçarken telefonun USB ucunu kumanda kullanır. Sim
    kipinde gerçek köprünün düğmeleri kapanır, "Odayı değiştir" gelir. Gerçek köprüye bağlanılınca sim kipi kapanır."""
    row = tk.Frame(root)
    row.pack(fill="x", padx=10, pady=(8, 0))
    data = console.paths.recordings.parent
    on = tk.BooleanVar(value=False)

    def toggle() -> None:
        root.focus_set()
        if console.sim_on:  # kilitli: açıldıktan sonra kapanmaz (yenileme yeniden işaretler)
            on.set(True)
            return
        on.set(False)  # oda seçilip başlatılınca işaretlenir
        reason = console.sim_refusal()
        if reason is not None:
            console.said = reason
            return
        choose_room(root, console, data)

    sim = tk.Checkbutton(row, text="Sim modu", variable=on, command=toggle, takefocus=0, font=("Segoe UI", 10, "bold"))
    sim.pack(side="left")
    room = tk.Label(row, text="", fg="white", bg=SIM_COLOR, padx=8)

    def change_room() -> None:
        choose_room(root, console, data)

    change = _button(root, row, "Odayı değiştir", change_room)
    real = tk.Frame(row)
    real.pack(side="left", padx=(14, 0))
    way = tk.StringVar(value="wifi")
    wifi = tk.Radiobutton(real, text="Wi-Fi", variable=way, value="wifi", takefocus=0)
    address = tk.Entry(real, width=15)
    address.insert(0, WIFI_IP)
    offered = WIFI_IP  # alana kendiliğinden yazılan son adres
    usb = tk.Radiobutton(real, text="USB (kumandasız)", variable=way, value="usb", takefocus=0)
    keep = tk.BooleanVar(value=True)
    record = tk.Checkbutton(real, text="Kaydet", variable=keep, takefocus=0)

    def link() -> None:
        if console.connecting:
            console.cancel()
            return
        host = None if way.get() == "usb" else address.get().strip()
        console.said = console.connect(host, keep.get()) if host != "" else "Wi-Fi için telefonun IP'sini yaz."

    connect = _button(root, real, "Bağlan", link)
    for widget in (wifi, address, usb, record, connect):
        widget.pack(side="left", padx=(0, 4))
    message = tk.Label(row, anchor="w", fg="#37474f", width=1)  # kalan yere yayılır; uzun ileti pencereyi büyütmez
    message.pack(side="left", padx=(10, 0), fill="x", expand=True)

    def refresh() -> None:
        nonlocal offered
        session = console.session
        if console.sim_on:
            on.set(True)
            sim.config(state="disabled")
            room.config(text=session.title if session is not None else "SİMÜLASYON: kuruluyor…")
            if not room.winfo_ismapped():
                real.pack_forget()
                room.pack(side="left", padx=(10, 0), before=message)
                change.pack(side="left", padx=(6, 0), before=message)
            change.config(state="disabled" if console.working else "normal")
        else:
            sim.config(state="disabled" if console.real_used or console.working else "normal")
            idle = not (console.working or session is not None)
            for widget in (wifi, address, usb, record):
                widget.config(state="normal" if idle else "disabled")
            waiting = console.connecting
            connect.config(text="Vazgeç" if waiting else "Bağlan", state="normal" if idle or waiting else "disabled")
            found = gateway() if idle and address.get() == offered else None
            if found is not None and found != offered:
                address.delete(0, "end")
                address.insert(0, found)
                offered = found
        message.config(text=console.busy or console.said)

    return sim, connect, message, refresh


def _pilot(console: Console) -> Pilot | None:
    session = console.session
    return None if session is None else session.pilot


def _pilot_rows(
    root: tk.Tk | tk.Toplevel,
    console: Console,
    confirm: Callable[[tk.Misc, str, str], bool],
    keys: Callable[[], Keys],
) -> tuple[tk.Button, tk.Button, tk.Button, tk.Button, tk.Label]:
    """Uçuşun satırları. Harita: "Haritalamaya başla / durdur" (sahibinin isteği, 2026-12-18: haritalamak istediği yere
    gidince başlatır, istediğinde durdurur), "Yeni harita" (eskisini bırakıp buradan baştan), "3B harita", ileti.
    Otopilot: kip (kasif.session.MODES), süre, "Başlat" (drone yerdeyse kalkacağını söyleyip onay sorar), "Bırak" ve
    altında seçili kipin ne yapacağı. keys: klavyenin
    işleyicileri (3B harita penceresine de bağlanır; satırdan sonra kurulur)."""
    row, flight = tk.Frame(root), tk.Frame(root)
    row.pack(fill="x", padx=10, pady=(0, 4))
    flight.pack(fill="x", padx=10)
    said = tk.Label(row, anchor="w")
    does = tk.Label(root, anchor="w", justify="left", fg="#37474f", wraplength=PREVIEW[0] + MAP_SIZE[0])
    does.pack(fill="x", padx=10, pady=(0, 4))
    mode = tk.StringVar(value=FULL)
    minutes = tk.StringVar(value=f"{PILOT_MINUTES:g}")

    def tell(action: Callable[[Pilot], str]) -> None:
        pilot = _pilot(console)
        said.config(text="Otopilot yalnız canlıda ve simde." if pilot is None else action(pilot))

    def launch() -> None:
        try:
            amount = float(minutes.get().replace(",", "."))
        except ValueError:
            said.config(text="Süreyi sayı olarak yaz.")
            return
        sample = None if console.session is None else console.session.station.status().telemetry
        if sample is None or sample.flying is not False or confirm(root, "Otopilot", LAUNCH_QUESTION):
            tell(lambda pilot: pilot.launch(mode.get(), amount))

    def describe() -> None:
        does.config(text=f"{MODES[mode.get()][0]}: {MODES[mode.get()][1]} {TAKEOFF_TEXT}")

    def toggle() -> None:
        session = console.session
        if session is None:
            said.config(text="Önce köprüye bağlan ya da sim kipini aç.")
            return
        on = not session.station.mapping_on
        session.station.set_mapping(on)
        said.config(text="Haritalama başladı." if on else "Haritalama durdu: harita olduğu gibi kalır.")

    def start_over() -> None:
        session = console.session
        if session is None:
            said.config(text="Önce köprüye bağlan ya da sim kipini aç.")
        elif session.pilot is not None and session.pilot.flying:
            said.config(text="Önce otopilotu bırak: yolu şimdiki haritaya göre.")
        elif not len(session.station.overview()[0]) or confirm(root, "Yeni harita", RENEW_QUESTION):
            session.renew()
            said.config(text="Yeni harita buradan başlıyor.")

    mapping = _button(root, row, "Haritalamaya başla", toggle, bg=GO_COLOR, fg="white", width=18)
    mapping.pack(side="left", padx=(0, 4))
    renew = _button(root, row, "Yeni harita", start_over)
    renew.pack(side="left", padx=(0, 12))
    tk.Label(flight, text="Otopilot:").pack(side="left")
    for value, (name, _) in MODES.items():
        tk.Radiobutton(flight, text=name, variable=mode, value=value, takefocus=0, command=describe).pack(side="left")
    tk.Label(flight, text="süre").pack(side="left", padx=(8, 2))
    tk.Spinbox(flight, from_=PILOT_RANGE[0], to=PILOT_RANGE[1], width=4, textvariable=minutes).pack(side="left")
    tk.Label(flight, text="dk").pack(side="left", padx=(2, 8))
    start = _button(root, flight, "Başlat", launch, bg=GO_COLOR, fg="white", width=10)
    start.pack(side="left", padx=(0, 4))
    release = _button(root, flight, "Bırak", lambda: tell(Pilot.stop), bg="#c62828", fg="white")
    release.pack(side="left")
    describe()
    shown: dict[str, Map3DWindow] = {}

    def open_map() -> None:  # tek pencere: açıksa öne gelir
        window = shown.get("map")
        if window is not None and window.window.winfo_exists():
            window.window.lift()
        else:
            shown["map"] = Map3DWindow(root, console, keys=keys())

    _button(root, row, "3B harita", open_map).pack(side="left", padx=(0, 8))
    said.pack(side="left")
    return mapping, renew, start, release, said


def _bind_keys(
    root: tk.Tk | tk.Toplevel, console: Console, said: tk.Label, confirm: Callable[[tk.Misc, str, str], bool]
) -> Keys:
    """Klavyeyle uçuş (kasif.manual). Yazı alanındayken (IP, süre) uçuş tuşları yazıya gider; Boşluk her yerde DUR.
    Tuş basılı tutulunca Windows'un yolladığı tekrarlar yeni basış sayılmaz: eylemi (gimbal, kalkış, iniş) yinelemez,
    kumanda devraldıktan sonra basılı kalmış bir tuş drone'u geri almaz. Boşluk her gelişinde DUR'dur. Pencerenin odağı
    gidince basılı tuşlar unutulur."""
    down: set[str] = set()

    def manual() -> Manual | None:
        session: Session | None = console.session
        return None if session is None else session.manual

    def press(event: tk.Event) -> str | None:
        key = key_name(event.keysym)
        hand = manual()
        if key == "space":  # DUR
            if hand is not None:
                said.config(text=hand.stop())
            elif (pilot := _pilot(console)) is not None:
                said.config(text=pilot.stop())
            return "break"
        if _typing(root):
            if key == "Escape":
                root.focus_set()
            return None
        repeat = key in down
        down.add(key)
        if hand is None:
            return None
        if key in MOVES:
            if not repeat:
                hand.press(key)
        elif key in ("r", "f"):
            if not repeat:
                hand.gimbal(GIMBAL_STEP_DEG if key == "r" else -GIMBAL_STEP_DEG)
        elif key == "t":
            if not repeat and confirm(root, "Kalkış", "Kalkış yapılsın mı?"):
                hand.takeoff()
        elif key == "l":
            if not repeat and confirm(root, "İniş", "İniş yapılsın mı?"):
                hand.land()
        elif key == "u":
            if not repeat and confirm(root, "GPS'siz kalkış", UNLOCK_QUESTION):
                hand.unlock()
        else:
            return None
        return "break"

    def release(event: tk.Event) -> None:
        key = key_name(event.keysym)
        down.discard(key)
        hand = manual()
        if hand is not None:
            hand.release(key)

    def forget(event: tk.Event) -> None:
        down.clear()
        hand = manual()
        if hand is not None:
            hand.clear()

    keys = Keys(press, release, forget)
    keys.bind(root)
    return keys


class Map3DWindow:
    """3B harita penceresi (kasif.view3d.Live; sahibinin isteği): istasyonun haritası küpler, yolu ve kameranın konisi;
    simde odanın gerçek modeli ve drone'un gerçek yeri. Sol tuşla sürükleyince döner, sağ tuşla kayar, tekerlekle
    yakınlaşır, çift tıklayınca başa döner. Oturum değişince (oda değişimi) yenisinin haritasına geçer. Kapalıyken hiç
    çizilmez."""

    def __init__(
        self,
        root: tk.Tk | tk.Toplevel,
        console: Console,
        size: tuple[int, int] = MAP3D_SIZE,
        live: Callable[[Session, tuple[int, int]], Any] | None = None,
        keys: Keys | None = None,
    ) -> None:
        """live: canlı çizici kurucusu (testlerde sahte; varsayılanı kasif.view3d.Live); keys: klavyenin işleyicileri,
        bu pencere öndeyken de uçursun ve Boşluk DUR olsun."""
        self.console, self._size, self._live_factory = console, size, live
        self.window = tk.Toplevel(root)
        self.window.title(f"{TITLE} · 3B harita")
        self.label = tk.Label(self.window, bg="white", text="3B harita hazırlanıyor…", width=60, height=10)
        self.label.pack()
        tk.Label(
            self.window,
            text="Sol tuş: döndür · sağ tuş: kaydır · tekerlek: yakınlaş · çift tık: başa dön",
            fg="#546e7a",
        ).pack(fill="x")
        self.live: Any = None
        self._session: Session | None = None
        self._picture = Picture(self.label)
        self._blank = tk.PhotoImage(width=size[0], height=size[1])  # alanın boyu; üstüne resim boyanır
        self._anchor: tuple[int, int] | None = None
        self.label.bind("<ButtonPress-1>", lambda event: self.press(event.x, event.y))
        self.label.bind("<B1-Motion>", lambda event: self.motion(event.x, event.y))
        self.label.bind("<ButtonPress-3>", lambda event: self.press(event.x, event.y))
        self.label.bind("<B3-Motion>", lambda event: self.motion(event.x, event.y, pan=True))
        self.label.bind("<MouseWheel>", lambda event: self.wheel(event.delta))
        self.label.bind("<Double-Button-1>", lambda event: self.reset())
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        if keys is not None:
            keys.bind(self.window)
        self.tick()

    def press(self, x: int, y: int) -> None:
        self._anchor = (x, y)

    def motion(self, x: int, y: int, pan: bool = False) -> None:
        if self.live is not None and self._anchor is not None:
            move = self.live.pan if pan else self.live.rotate
            move(x - self._anchor[0], y - self._anchor[1])
        self._anchor = (x, y)

    def wheel(self, delta: int) -> None:
        if self.live is not None:
            self.live.zoom(delta / 120.0)  # Windows'ta tekerleğin bir adımı 120

    def reset(self) -> None:
        if self.live is not None:
            self.live.reset()

    def tick(self) -> None:
        if not self.window.winfo_exists():
            return
        session = self.console.session
        if session is not self._session:  # oda değişti, bağlanıldı ya da oturum kapandı
            if self.live is not None:
                self.live.close()
            self.live, self._session, self._picture.image = None, session, None
            if session is not None:
                if self._live_factory is None:
                    from kasif.view3d import Live  # Open3D'nin çizicisi yalnız pencere açılınca

                    self.live = Live(session, self._size).start()
                else:
                    self.live = self._live_factory(session, self._size).start()
        if self.live is None:
            self.label.config(text="Bağlı değil: harita yok.", image="", width=60, height=10)  # yazıda boy harfle
        elif self.live.error is not None:
            self.label.config(text=self.live.error, image="", width=60, height=10)
        elif self.live.image is not None:
            if self._picture.image is None:
                self.label.config(image=self._blank, text="", width=self._size[0], height=self._size[1])
                self.window.update_idletasks()  # boş alan önce çizilsin, resmin üstüne gelmesin
            self._picture.show(self.live.image)
        self.window.after(MAP3D_MS, self.tick)

    def close(self) -> None:
        if self.live is not None:
            self.live.close()
            self.live = None
        self.window.destroy()


def _typing(root: tk.Tk | tk.Toplevel) -> bool:
    """Odak bir yazı alanında mı (IP, süre)? Tk odağı bir açılır listedeyken KeyError verebilir: yazı sayılmaz."""
    try:
        return isinstance(root.focus_get(), tk.Entry | tk.Spinbox)
    except KeyError:
        return False


def choose_room(root: tk.Tk | tk.Toplevel, console: Console, data: Path) -> RoomChooser:
    """Oda seçimi (oyunda bölüm seçer gibi): solda odalar, sağda seçilenin planı. Planda tıklanan yer kalkış noktası,
    sürüklenen yön drone'un burnu; nokta denetlenir (kasif.sim.rooms.Site.check), uygunsa "Başla" açılır."""
    from kasif.sim import rooms

    dialog = tk.Toplevel(root)
    dialog.title("Simülasyon: oda ve kalkış noktası")
    dialog.transient(root)
    left = tk.Frame(dialog)
    left.pack(side="left", fill="y", padx=10, pady=10)
    right = tk.Frame(dialog)
    right.pack(side="left", padx=(0, 10), pady=10)
    canvas = tk.Canvas(right, width=PLAN_SIZE[0], height=PLAN_SIZE[1], bg="#303030", highlightthickness=0)
    canvas.pack()
    info = tk.Label(right, anchor="w", justify="left", wraplength=PLAN_SIZE[0], text="Soldan bir oda seç.")
    info.pack(fill="x", pady=(6, 0))
    buttons = tk.Frame(right)
    buttons.pack(fill="x", pady=(6, 0))
    state: dict[str, Any] = {"site": None, "plan": None, "point": None, "yaw": 0.0, "photo": None, "anchor": None}

    def redraw() -> None:
        site, plan, point = state["site"], state["plan"], state["point"]
        if site is None or plan is None or point is None:
            return
        reason = site.check(*point)
        state["photo"] = _photo(rooms.mark(plan, point[0], point[1], state["yaw"], reason is None))
        canvas.delete("all")
        canvas.config(width=plan.image.shape[1], height=plan.image.shape[0])
        canvas.create_image(0, 0, anchor="nw", image=state["photo"])
        place = f"kuzey {point[0]:.1f} m, doğu {point[1]:.1f} m; burun {state['yaw'] % 360:.0f}°".replace(".", ",")
        info.config(
            text=(reason or f"Kalkış: {place}. Başka bir yere tıklayabilir, sürükleyerek burnu çevirebilirsin."),
            fg="#c62828" if reason else "#2e7d32",
        )
        begin.config(state="disabled" if reason else "normal")

    def pick(room: rooms.Room) -> None:
        info.config(text=f"{room.name} hazırlanıyor…", fg="#37474f")
        dialog.update_idletasks()
        try:
            site = rooms.Site.open(room, data)
        except (ValueError, OSError) as error:
            info.config(text=f"Kurulamadı: {error}", fg="#c62828")
            return
        north, east, _ = room.start
        state.update(site=site, plan=site.plan(PLAN_SIZE), point=(north, east), yaw=room.yaw_deg)
        redraw()

    def click(x: int, y: int) -> None:
        if state["plan"] is not None:
            state["point"] = state["plan"].world(x, y)
            state["anchor"] = (x, y)
            redraw()

    def drag(x: int, y: int) -> None:
        anchor = state["anchor"]
        if anchor is None or math.hypot(x - anchor[0], y - anchor[1]) < DRAG_PX:
            return
        state["yaw"] = math.degrees(math.atan2(x - anchor[0], anchor[1] - y))  # kuzey yukarı, doğu sağ
        redraw()

    def start() -> None:
        site, point = state["site"], state["point"]
        if site is None or point is None or site.check(*point) is not None:
            return
        console.said = console.start_sim(site, point[0], point[1], state["yaw"] % 360.0)
        dialog.destroy()
        root.focus_set()

    cards: dict[str, tk.Button] = {}
    for room in rooms.ROOMS:
        missing = room.missing(data)
        card = cards[room.key] = tk.Button(
            left,
            text=f"{room.name}\n{room.size}",
            justify="left",
            anchor="w",
            width=36,
            takefocus=0,
            state="disabled" if missing else "normal",
            command=functools.partial(pick, room),
        )
        card.pack(fill="x", pady=(0, 2))
        tk.Label(left, text=missing or room.purpose, anchor="w", justify="left", wraplength=300, fg="#546e7a").pack(
            fill="x", pady=(0, 8)
        )
    canvas.bind("<Button-1>", lambda event: click(event.x, event.y))
    canvas.bind("<B1-Motion>", lambda event: drag(event.x, event.y))
    begin = tk.Button(buttons, text="Başla", state="disabled", command=start, takefocus=0, width=12)
    begin.pack(side="right")
    tk.Button(buttons, text="Vazgeç", command=dialog.destroy, takefocus=0, width=12).pack(side="right", padx=6)

    def hold() -> None:  # oda seçilirken ana pencere beklesin (ikinci bir seçim penceresi açılmasın)
        with contextlib.suppress(tk.TclError):  # pencere görünmüyorsa (ör. testte) tutmadan geçer
            dialog.grab_set()

    dialog.after(100, hold)
    return RoomChooser(dialog, cards, info, begin, click, drag)


def window(dashboard: Dashboard, on_close: Callable[[], None], root_factory: Callable[[], Any] = tk.Tk) -> None:
    """Pencereyi açar; kapatılana kadar sürer."""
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
    """scripts/istasyon.py'nin komut satırı: pencere (bağlantısız, köprüye bağlanarak ya da kayıtla) ya da kayıttan
    ölçüm ve özet."""
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="scripts/istasyon.py", description="Yer istasyonu: canlı hat ve arayüz")
    parser.add_argument("kayit", nargs="?", help="kaydın adı (data/kayitlar altındaki klasör)")
    parser.add_argument("--canli", metavar="IP", help="açılınca köprüye (telefona) bağlan; USB'de 127.0.0.1")
    parser.add_argument("--hiz", type=float, default=1.0, help="kaydın oynatma hızı (1: gerçek hız)")
    parser.add_argument("--olc", action="store_true", help="ölçüm: pencere yok; izleme günlüğü ve özet")
    parser.add_argument("--kaydet", action="store_true", help="--canli'de köprüden geleni kaydet (data/kayitlar)")
    parser.add_argument("--ozet", action="store_true", help="canlı uçuştan sonra kaydın günlüklerinin özeti")
    parser.add_argument("--tekrar", type=int, default=1, help="ölçümde kayıt art arda kaç kez oynatılır (uzun oynatma)")
    parser.add_argument(
        "--gorsel", action="store_true", help="--olc'ta haritalama sürecini kaydet ve çiz (kasif.visual; renkli harita)"
    )
    args = parser.parse_args(argv)
    if args.kayit is not None and args.canli is not None:
        parser.error("bir kayıt adı ya da --canli IP (ikisi birden değil)")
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


def run(
    name: str | None,
    host: str | None,
    speed: float,
    keep: bool,
    open_window: Callable[..., None] = window,
    engine: Engine | None = None,
) -> int:
    """Pencereyi açar; Nested arka planda yüklenir. name verilirse kayıt gerçek hızda (speed katı), host verilirse
    köprüye bağlanılır (keep: kaydet); ikisi de yoksa pencereden seçilir (sim kipi ya da köprü). engine: testlerde
    sahte motor (başlamış sayılır)."""
    paths = config.load()
    start = None
    if engine is None:
        from kasif.engine_process import EngineProcess, NestedSpec  # ekran kartı süreci yalnız burada açılır

        process = EngineProcess(NestedSpec(paths.models))
        engine, start = process, process.start
    console = Console(engine, paths, start=start)
    if name is not None:
        console.said = console.play(name, speed)
    elif host is not None:
        console.said = console.connect(host, keep)
    open_window(Dashboard(console), console.close)
    return 0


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
