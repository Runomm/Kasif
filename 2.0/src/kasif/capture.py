"""Çekim penceresi (docs/bilesenler/CEKIM.md): köprüye bağlanır; gimbali düğmelerle çevirir, kaydı başlatıp bitirir.

Önizlemede kalibrasyon tahtası aranır. Kayıt sürerken kalibrasyon aracının ölçütüyle (en az 15 köşe, 100 ms'de en çok
1,5 px kayma) hangi bölgede ve hangi eğiklikte duran görünüm toplandığı gösterilir. Drone'un kalibrasyon dosyası varsa
kameranın tahtaya göre yeri de gösterilir (kalkış tahtası denemeleri). Ekrandaki sayılar yalnız yol gösterir; asıl
ölçüm kayıttan yapılır. Kayıt, kaydet.py'ninkiyle aynı biçimde yazılır (kasif.recorder).

Komut satırı: python scripts/cekim.py <telefonun IP'si>."""

from __future__ import annotations

import argparse
import base64
import contextlib
import functools
import logging
import threading
import time
import tkinter as tk
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import numpy.typing as npt

from kasif import calibration, config, protocol
from kasif.live import LiveSource
from kasif.recorder import Recorder
from kasif.source import Frame

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]

PITCHES = (
    (20.0, "Gimbal +20°  (yukarı, en çok)"),  # köprü yukarıyı +20°'de sınırlar (DroneLink.kt)
    (0.0, "Gimbal 0°  (düz)"),
    (-45.0, "Gimbal −45°  (aşağı)"),
    (-90.0, "Gimbal −90°  (tam aşağı)"),
)
PREVIEW = (768, 432)  # önizleme, piksel
CHECK_MS = 100.0  # tahta 100 ms arayla aranır; kalibrasyon aracı da duruşu 100 ms arayla karşılaştırır
ENOUGH = 5  # bir bölge ya da eğiklik bu kadar duran bakışla (~0,5 s) tamam sayılır
SMOOTH = 8  # ekrandaki yer, son 8 bakışın (~0,8 s) ortalaması
TILTS = {(-1, 0): "sol kenar", (1, 0): "sağ kenar", (0, -1): "üst kenar", (0, 1): "alt kenar"}  # geride kalan kenar
FONT = cv2.FontFace("sans")
HELP = """Gimbal düğmeleri kamerayı o açıya çevirir; köprü hareketi ~1 s'de yapar, yukarıda +20°'de durur.
"Kaydı başlat" ile "Kaydı bitir" arası kayda girer; kayıt bir I-kareyle başlar.
"Konumu sıfırla": o anki yer sıfır alınır, sonraki kayma gösterilir.

Önizleme: 3 × 3 ızgara. Kayıt sürerken tahta bir bölgede ~0,5 s durursa bölge yeşile döner;
sayı, o bölgedeki duran bakış. Köşeler yeşilse tahta duruyor, sarıysa kıpırdıyor.
Eğik: tahtanın hangi kenarı kameradan daha uzakta kalmış. Kalibrasyon için dört yön de gerekir.
Konum: kameranın tahtaya göre yeri (X sağa, Y aşağı, tahtaya dik uzaklık); drone'un kalibrasyon dosyası gerekir.
Yükseklik: ToF aşağıdaki ilk yüzeye (DJI kullanmıyorsa yok), barometre kalkış noktasına göre.
Konumlama: DJI'ın uçuş kipi (Tripod = Cine), uydu sayısı, GPS sinyali (0–5). Güçlü GPS'te drone konumu GPS'le
tutar; OPTI (görüntüyle tutma) yalnız GPS zayıfken.
Sayılar yol göstermek için; asıl ölçüm kayıttan yapılır.

Çekim adımları: docs/bilesenler/KALIBRASYON.md ("Nasıl yapılır") ve CEKIM.md."""


def height_line(sample: protocol.Telemetry | None) -> str:
    """Yükseklik satırı: ToF (aşağıdaki ilk yüzeye; DJI ToF'u kullanmıyorsa köprü boş yollar) ve barometrik
    yükseklik (kalkış noktasına göre). Uçuşta yüksekliği ayarlamak için (sahibinin isteği, 2026-12-04)."""
    if sample is None:
        return "Yükseklik: telemetri yok"
    return f"Yükseklik: ToF {_metres(sample.tof)} · barometre {_metres(sample.altitude)} (kalkışa göre)"


def positioning_line(sample: protocol.Telemetry | None) -> str:
    """Konumlama satırı: DJI'ın uçuş kipi (köprü DJI'ın yazısını yollar; Cine kipi "Tripod"), uydu sayısı ve GPS
    sinyal seviyesi. Güçlü GPS'te DJI konumu GPS'le tutar, OPTI (görüntüyle tutma) yalnız GPS zayıfken: dışarıdaki
    ölçümün hangi kipte yapıldığı görünsün (sahibinin sorusu, 2026-12-04)."""
    if sample is None:
        return "Konumlama: telemetri yok"
    mode, sats, level = (sample.raw.get(key) for key in ("mode", "sats", "gps_level"))
    shown = ["?" if value is None else str(value) for value in (mode, sats, level)]
    return f"Konumlama: kip {shown[0]} · {shown[1]} uydu · GPS sinyali {shown[2]}"


def _metres(value: float | None) -> str:
    return "yok" if value is None else f"{value:.1f} m".replace(".", ",")


class RecordingSwitch:
    """Canlı kaynağa kayıt cihazı yerine verilen anahtar: kayıt açıkken her şeyi o kayda iletir, kapalıyken atar.
    Bağlantı tek kalır; gimbal kayıt dışında da yönetilir. Kayıt I-kareyle başlar, çünkü önceki kareler çözülemez.
    Köprünün hello'su her yeni kayda yazılır: kalibrasyon aracı drone'un adını oradan okur."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.recorder: Recorder | None = None
        self.hello: dict[str, Any] | None = None
        self._hello_t = 0.0
        self._keyframe = False  # kayıt I-kare bekliyor

    def start(self, root: Path, meta: dict[str, Any]) -> Recorder:
        with self._lock:
            rec = Recorder(root, meta)
            if self.hello is not None:
                rec.message(self.hello, self._hello_t)
            self.recorder, self._keyframe = rec, True
            return rec

    def stop(self) -> Recorder | None:
        with self._lock:
            rec, self.recorder = self.recorder, None
        if rec is not None:
            rec.close()
        return rec

    def message(self, message: dict[str, Any], t_pc: float) -> None:
        with self._lock:
            if message.get("type") == "hello":
                self.hello, self._hello_t = message, t_pc
            if self.recorder is not None:
                self.recorder.message(message, t_pc)

    def clock(self, sample: protocol.ClockSample) -> None:
        with self._lock:
            if self.recorder is not None:
                self.recorder.clock(sample)

    def packet(self, header: protocol.VideoHeader, payload: bytes, t_pc: float) -> None:
        with self._lock:
            if self.recorder is None or (self._keyframe and not header.keyframe):
                return
            self._keyframe = False
            self.recorder.packet(header, payload, t_pc)

    def sent(self, line: bytes, t_pc: float) -> None:
        with self._lock:
            if self.recorder is not None:
                self.recorder.sent(line, t_pc)


@dataclass(frozen=True)
class Look:
    """Bir bakış: tahtanın köşeleri ve numaraları, duruyor mu, kameranın tahtaya göre yeri (kalibrasyon varsa)."""

    corners: npt.NDArray[np.float32]
    ids: npt.NDArray[np.int32]
    still: bool
    place: calibration.Place | None


class BoardWatch:
    """Tahta denetimi: her bakışta tahtayı arar ve 100 ms önceki bakışla karşılaştırıp duruyor mu der. Sayım açıkken
    duran bakışları bölgeye (3 × 3) ve eğikliğe göre sayar."""

    def __init__(self) -> None:
        self._detector = cv2.aruco.CharucoDetector(calibration.board())
        self._previous: dict[int, npt.NDArray[np.float32]] = {}
        self._previous_t: float | None = None
        self.camera: tuple[Floats, Floats] | None = None  # kalibrasyon: kamera matrisi ve bozulma
        self.cells = np.zeros((3, 3), np.int64)  # satır, sütun
        self.tilts = dict.fromkeys(TILTS, 0)
        self.still = 0

    def due(self, t: float) -> bool:
        """t (ms) anındaki kareye bakma sırası geldi mi: bir önceki bakıştan CHECK_MS geçti."""
        return self._previous_t is None or t - self._previous_t >= CHECK_MS

    def look(self, gray: Image, t: float, counting: bool) -> Look:
        corners, ids = calibration.detect(gray, self._detector)
        current = {int(i): c for i, c in zip(ids[:, 0], corners[:, 0], strict=True)}
        still = False
        if self._previous_t is not None and t - self._previous_t <= 2.5 * CHECK_MS:  # arada kare kaybolmadıysa
            common = current.keys() & self._previous.keys()
            if len(common) >= calibration.MIN_CORNERS:
                moved = max(float(np.linalg.norm(current[i] - self._previous[i])) for i in common)
                still = moved <= calibration.STILL_PX
        if still and counting:
            x, y = corners[:, 0].mean(axis=0)
            height, width = gray.shape[:2]
            self.cells[min(int(y / height * 3), 2), min(int(x / width * 3), 2)] += 1
            lean = calibration.tilt(calibration.View(0, corners, ids))
            for key in TILTS:
                if (key[0] and lean[0] == key[0]) or (key[1] and lean[1] == key[1]):
                    self.tilts[key] += 1
            self.still += 1
        self._previous, self._previous_t = current, t
        place = None if self.camera is None else calibration.place(corners, ids, *self.camera)
        return Look(corners, ids, still, place)

    def reset(self) -> None:
        self.cells[:] = 0
        self.tilts = dict.fromkeys(TILTS, 0)
        self.still = 0


class Capture:
    """Köprü bağlantısı, kayıt anahtarı ve tahta denetimi; pencereden bağımsız. İki iş parçacığı: biri kareleri okur
    (okunmayan kareler bellekte birikir), öbürü en son kareyle tahtaya bakar."""

    def __init__(self, host: str, port: int, key: bytes, root: Path) -> None:
        self.host, self.port, self.root = host, port, root
        self.switch = RecordingSwitch()
        self.source = LiveSource(host, port, key=key, recorder=self.switch)
        self.watch = BoardWatch()
        self.latest: Frame | None = None
        self.view: tuple[Image, Look] | None = None  # en son bakılan kare (RGB) ve bakış
        self.places: deque[calibration.Place] = deque(maxlen=SMOOTH)
        self.zero: Floats | None = None  # "Konumu sıfırla" anındaki yer (x, y, uzaklık; mm)
        self.calibration_file: Path | None = None
        self.started: float | None = None
        self.last_command: tuple[float, int | None] | None = None
        self.finished: str | None = None  # son biten kaydın özeti
        self._camera_known = False  # kalibrasyon dosyası bir kez aranır (drone'un adı ve görüntü boyu belliyken)
        self._closing = threading.Event()
        self._threads = [threading.Thread(target=target, daemon=True) for target in (self._drain, self._check)]
        for thread in self._threads:
            thread.start()

    def _drain(self) -> None:
        for frame in self.source:
            if frame.usable and frame.image is not None:
                self.latest = frame

    def _check(self) -> None:
        while not self._closing.is_set():
            frame = self.latest
            if frame is None or not self.watch.due(frame.t):
                time.sleep(0.01)
                continue
            rgb = frame.rgb()
            if not self._camera_known and self.switch.hello is not None:
                self._find_camera((rgb.shape[1], rgb.shape[0]))
            gray = np.asarray(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), np.uint8)
            look = self.watch.look(gray, frame.t, self.started is not None)
            if look.place is None:
                self.places.clear()
            else:
                self.places.append(look.place)
            self.view = (rgb, look)

    def _find_camera(self, size: tuple[int, int]) -> None:
        assert self.switch.hello is not None
        path = calibration.find(self.switch.hello.get("drone_id"), size)
        if path is not None:
            self.watch.camera, self.calibration_file = calibration.load(path), path
        self._camera_known = True

    def gimbal(self, pitch: float) -> None:
        self.last_command = (pitch, self.source.command("gimbal", {"pitch": pitch}))

    def start(self) -> Path:
        self.watch.reset()
        self.finished = None
        rec = self.switch.start(self.root, {"host": self.host, "port": self.port})
        self.started = time.monotonic()
        return rec.path

    def stop(self) -> None:
        rec = self.switch.stop()
        if rec is not None and self.started is not None:
            seconds = time.monotonic() - self.started
            self.finished = (
                f"Kayıt bitti: {rec.path.name} · {seconds:.0f} s · {rec.counts['packets']} kare · "
                f"{self.watch.still} duran bakış" + (f" · HATA: {rec.error}" if rec.error else "")
            )
        self.started = None

    def reset_zero(self) -> None:
        mean = self._mean_place()
        self.zero = None if mean is None else mean[:3]

    def close(self) -> None:
        self.stop()
        self._closing.set()
        self.source.close()

    def _mean_place(self) -> Floats | None:
        places = list(self.places)
        if not places:
            return None
        rows = [(p.x_mm, p.y_mm, p.distance_mm, p.angle_deg, p.error_px) for p in places]
        mean: Floats = np.mean(np.array(rows, np.float64), axis=0)
        return mean

    def status(self) -> list[str]:
        """Pencerenin durum satırları."""
        lines = []
        if self.source.wait_connected(0):
            lines.append(f"Köprü: bağlı ({self.host})")
        else:
            lines.append(f"Köprü: bağlanıyor ({self.host})… Telefonda köprü açık, dizüstü telefonun ağında mı?")
        lines.append(self._gimbal_line())
        lines.append(height_line(self.source.last_telemetry))
        lines.append(positioning_line(self.source.last_telemetry))
        rec = self.switch.recorder
        if rec is not None and self.started is not None:
            seconds = int(time.monotonic() - self.started)
            state = f"KAYIT · {seconds // 60:02d}:{seconds % 60:02d} · {rec.counts['packets']} kare · {rec.path.name}"
            lines.append(state + (f" · KAYIT DURDU: {rec.error}" if rec.error else ""))
        else:
            lines.append(self.finished or "Kayıt: yok")
        view = self.view
        if view is None:
            lines.append("Tahta: görüntü bekleniyor")
        elif len(view[1].ids) == 0:
            lines.append("Tahta: görünmüyor")
        else:
            lines.append(f"Tahta: {len(view[1].ids)} köşe · " + ("duruyor ✓" if view[1].still else "kıpırdıyor"))
        if self.started is not None:
            parts = [f"{name} {'✓' if self.watch.tilts[key] >= ENOUGH else '–'}" for key, name in TILTS.items()]
            lines.append("Eğik (geride kalan): " + " · ".join(parts) + f" · duran bakış {self.watch.still}")
        lines.append(self._place_line())
        return lines

    def _gimbal_line(self) -> str:
        sample = self.source.last_telemetry
        pitch = None if sample is None or sample.gimbal is None else sample.gimbal[1]
        line = "Gimbal: " + ("bilinmiyor" if pitch is None else f"{pitch:+.0f}°")
        if self.last_command is None:
            return line
        target, number = self.last_command
        ack = None if number is None else self.source.acks.get(number)
        if number is None:
            answer = "yollanamadı (köprü bağlı değil)"
        elif ack is None:
            answer = "yanıt bekleniyor"
        else:
            answer = "kabul edildi" if ack.get("ok") else f"reddedildi: {ack.get('err')}"
        return line + f" · son komut {target:+.0f}°: {answer}"

    def _place_line(self) -> str:
        if self.watch.camera is None:
            known = "aranmadı" if not self._camera_known else "yok"
            return f"Konum: kalibrasyon dosyası {known}; kameranın tahtaya göre yeri gösterilmiyor"
        mean = self._mean_place()
        if mean is None:
            return f"Konum: ölçülemiyor (tahtanın en az {calibration.PLACE_CORNERS} köşesi görünmeli)"
        x, y, distance = (float(v) / 10 for v in mean[:3])  # cm
        angle, error = float(mean[3]), float(mean[4])
        line = f"Konum: X {x:+.1f} · Y {y:+.1f} · uzaklık {distance:.1f} cm · açı {angle:.0f}° · hata {error:.2f} px"
        if self.zero is not None:
            dx, dy, dd = (mean[:3] - self.zero) / 10
            line += f"\nSıfıra göre: ΔX {dx:+.1f} · ΔY {dy:+.1f} · Δuzaklık {dd:+.1f} cm"
        return line.replace(".", ",")

    def picture(self) -> Image | None:
        """Önizleme (BGR): ızgara, kayıtta tamamlanan bölgeler yeşil, köşeler (yeşil: duruyor, sarı: kıpırdıyor)."""
        view = self.view
        if view is None:
            return None
        rgb, look = view
        width, height = PREVIEW
        image = np.asarray(cv2.resize(rgb, PREVIEW, interpolation=cv2.INTER_AREA)[:, :, ::-1], np.uint8).copy()
        counting = self.started is not None
        for row in range(3):
            for column in range(3):
                x0, y0 = column * width // 3, row * height // 3
                x1, y1 = (column + 1) * width // 3, (row + 1) * height // 3
                count = int(self.watch.cells[row, column])
                if counting and count >= ENOUGH:
                    tint = image[y0:y1, x0:x1].astype(np.float32)
                    image[y0:y1, x0:x1] = (0.7 * tint + 0.3 * np.array([60, 200, 60])).astype(np.uint8)
                if counting:
                    cv2.rectangle(image, (x0 + 3, y0 + 3), (x0 + 46, y0 + 30), (30, 30, 30), -1)
                    cv2.putText(image, str(count), (x0 + 8, y0 + 24), (255, 255, 255), FONT, 18, 600)
        for k in (1, 2):
            cv2.line(image, (k * width // 3, 0), (k * width // 3, height), (255, 255, 255), 1, cv2.LINE_AA)
            cv2.line(image, (0, k * height // 3), (width, k * height // 3), (255, 255, 255), 1, cv2.LINE_AA)
        color = (60, 220, 60) if look.still else (0, 200, 255)
        scale = np.array([width / rgb.shape[1], height / rgb.shape[0]])
        for x, y in look.corners[:, 0] * scale:
            cv2.circle(image, (int(x), int(y)), 3, color, -1, cv2.LINE_AA)
        return image


@dataclass(frozen=True)
class Controls:
    """Pencerenin düğmeleri ve göstergeleri (testler düğmelere kendisi basar)."""

    gimbal: list[tk.Button]
    start: tk.Button
    stop: tk.Button
    zero: tk.Button
    preview: tk.Label
    status: tk.Label


def build(root: tk.Tk, capture: Capture) -> Controls:
    """Pencereyi kurar: solda önizleme ve durum satırları; sağda düğmeler ve yardım. Her 100 ms'de yenilenir."""
    root.title("Kâşif · çekim")
    left, right = tk.Frame(root), tk.Frame(root)
    left.pack(side="left", padx=10, pady=10, anchor="n")
    right.pack(side="left", padx=10, pady=10, fill="y")
    images: dict[str, tk.PhotoImage] = {"preview": tk.PhotoImage(width=PREVIEW[0], height=PREVIEW[1])}
    preview = tk.Label(left, bg="#202020", image=images["preview"])
    preview.pack()
    status = tk.Label(left, justify="left", anchor="w", font=("Segoe UI", 11), wraplength=PREVIEW[0])
    status.pack(fill="x", pady=(8, 0))
    big = ("Segoe UI", 14, "bold")
    gimbal = [
        tk.Button(right, text=label, font=big, width=20, command=functools.partial(capture.gimbal, pitch))
        for pitch, label in PITCHES
    ]
    for button in gimbal:
        button.pack(pady=3)
    tk.Frame(right, height=12).pack()
    start = tk.Button(right, text="●  Kaydı başlat", font=big, width=20, bg="#2e7d32", fg="white")
    stop = tk.Button(right, text="■  Kaydı bitir", font=big, width=20, bg="#c62828", fg="white", state="disabled")
    zero = tk.Button(right, text="Konumu sıfırla", font=big, width=20, command=capture.reset_zero)
    for button in (start, stop):
        button.pack(pady=3)
    tk.Frame(right, height=12).pack()
    zero.pack(pady=3)

    def on_start() -> None:
        capture.start()
        start.config(state="disabled")
        stop.config(state="normal")

    def on_stop() -> None:
        capture.stop()
        start.config(state="normal")
        stop.config(state="disabled")

    start.config(command=on_start)
    stop.config(command=on_stop)
    guide = tk.Text(right, width=56, height=18, wrap="word", font=("Segoe UI", 10), relief="flat", bg="#f4f4f4")
    guide.insert("1.0", HELP)
    guide.config(state="disabled")
    guide.pack(pady=(12, 0), fill="both", expand=True)

    def tick() -> None:
        image = capture.picture()
        if image is not None:
            ok, png = cv2.imencode(".png", image)
            if ok:
                images["preview"] = tk.PhotoImage(data=base64.b64encode(png.tobytes()))
                preview.config(image=images["preview"])
        status.config(text="\n".join(capture.status()))
        root.after(100, tick)

    tick()
    return Controls(gimbal, start, stop, zero, preview, status)


def window(capture: Capture) -> None:
    """Pencereyi açar; kapatılana kadar sürer. Kapatılınca kayıt varsa biter."""
    import ctypes

    windll = getattr(ctypes, "windll", None)  # yalnız Windows'ta var
    if windll is not None:
        with contextlib.suppress(AttributeError, OSError):
            windll.shcore.SetProcessDpiAwareness(1)  # yazılar bulanık değil keskin
    root = tk.Tk()
    build(root, capture)

    def on_close() -> None:
        capture.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


def main(argv: list[str] | None = None) -> int:
    """Köprüye bağlanır ve çekim penceresini açar; kayıtlar paths.recordings altına yazılır."""
    parser = argparse.ArgumentParser(
        prog="scripts/cekim.py", description="Çekim penceresi: gimbal düğmeleri, kayıt ve tahta denetimi."
    )
    parser.add_argument("host", help="köprünün, yani telefonun IP adresi")
    parser.add_argument("--port", type=int, default=protocol.CONTROL_PORT, help="kontrol bağlantı noktası")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        key = config.bridge_key()
    except ValueError as error:  # anahtar yok ya da bozuk: pencere açılmaz
        print(f"pencere açılmadı: {error}")
        return 1
    capture = Capture(args.host, args.port, key, config.load().recordings)
    try:
        window(capture)
    finally:
        capture.close()
    return 0
