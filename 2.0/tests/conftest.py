"""Bütün testlerin ortak parçaları: PyAV'ın kodlayıcısıyla üretilen sentetik H.264 akışı ve onu taşıyan sentetik kayıt.

Sentetik akış drone'unkine benzer: B-kare yok, her kare bir öncekine dayanır, I-kareler düzenli aralıkla gelir.
- encode: her kare düz bir renk; değeri karenin sırasını söyler (value), böylece çözülen karenin hangi kareden çıktığı
  ve bozulup bozulmadığı içeriğinden anlaşılır.
- texture: dokulu bir sahne, her karede verilen kadar kaydırılmış; kameranın dönüşünü taklit eder.
- BoardCamera: yeri bilinen bozulmasız bir kamera; kalibrasyon tahtasını çizer (çekim penceresinin testleri)."""

import json
import re
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

import av
import cv2
import numpy as np
import numpy.typing as npt
import pytest

from kasif import calibration

Encode = Callable[..., list[bytes]]
MakeRecording = Callable[..., Path]
Image = npt.NDArray[np.uint8]

FRAME_MS = 1000 / 30
LEAD_MS = 500.0  # telemetri ilk kareden bu kadar önce başlar, gerçek kayıtlardaki gibi


def value(index: int) -> int:
    """index'inci karenin renk değeri."""
    return 10 + (index * 7) % 230


def encode_images(
    images: list[Image],
    gop: int = 12,
    pix_fmt: str = "yuv420p",
    params: str = "",
    options: dict[str, str] | None = None,
    b_frames: int = 0,
) -> list[bytes]:
    """RGB görüntüleri libx264 ile kodlar; paketleri çözme sırasıyla verir. Her gop karede bir I-kare."""
    context = av.CodecContext.create("libx264", "w")
    assert isinstance(context, av.VideoCodecContext)
    context.height, context.width = images[0].shape[:2]
    context.pix_fmt = pix_fmt
    context.time_base = Fraction(1, 30)
    context.gop_size = gop
    context.max_b_frames = b_frames
    # scenecut=0: I-kare yalnız gop aralığında gelsin; renk değişimi sahne değişimi sanılmasın
    x264 = ":".join(item for item in ("scenecut=0", params) if item)
    context.options = {"preset": "ultrafast", "tune": "zerolatency", "x264-params": x264, **(options or {})}
    packets: list[av.Packet] = []
    for index, image in enumerate(images):
        frame = av.VideoFrame.from_ndarray(image, format="rgb24")
        frame.pts = index
        packets += context.encode(frame)
    packets += context.encode(None)
    return [bytes(packet) for packet in packets]


def encode(count: int, **options: object) -> list[bytes]:
    """count düz renkli kareyi (64×48) kodlar; seçenekler encode_images'inkiler."""
    return encode_images([np.full((48, 64, 3), value(index), np.uint8) for index in range(count)], **options)


def texture(
    offsets: list[tuple[float, float]],
    size: tuple[int, int] = (320, 180),
    margin: int = 100,
    turns: list[float] | None = None,
) -> list[Image]:
    """Dokulu bir sahnenin kareleri; her kare (dx, dy) piksel kaydırılmış (artı: sağa ve aşağı) ve turns verilirse
    karenin ortası çevresinde o kadar derece döndürülmüş (artı: ekranda saat yönünün tersine). Doku rastgele ve hafif
    bulanık: faz ilişkisi kaymayı, köşe izleme dönmeyi ölçebilsin; sıkıştırma onları silmesin."""
    width, height = size
    noise = np.random.default_rng(0).integers(0, 256, (height + 2 * margin, width + 2 * margin), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 2.0), None, 0, 255, cv2.NORM_MINMAX)
    center = (margin + width / 2, margin + height / 2)
    frames = []
    for (dx, dy), turn in zip(offsets, turns or [0.0] * len(offsets), strict=True):
        warp = cv2.getRotationMatrix2D(center, turn, 1.0)
        warp[:, 2] += (dx, dy)
        moved = cv2.warpAffine(scene, warp, scene.shape[::-1], borderMode=cv2.BORDER_REFLECT)
        crop = moved[margin : margin + height, margin : margin + width]
        frames.append(np.repeat(crop[:, :, None], 3, axis=2))
    return frames


def gimbal_sweep(t: float) -> float:
    """Gimbal taraması (t: ms): 1 s −40°'de durur, 1,5 s'de −10°'ye çıkar (20°/s), 1 s durur, 1,5 s'de iner…"""
    phase = t % 5000
    if phase < 1000:
        return -40.0
    if phase < 2500:
        return -40.0 + 20.0 * (phase - 1000) / 1000
    if phase < 3500:
        return -10.0
    return -10.0 - 20.0 * (phase - 3500) / 1000


@pytest.fixture(scope="session")
def sweep() -> Callable[[float], float]:
    return gimbal_sweep


@pytest.fixture(scope="session")
def encode_h264() -> Encode:
    return encode


@pytest.fixture(scope="session")
def encode_frames() -> Callable[..., list[bytes]]:
    return encode_images


@pytest.fixture(scope="session")
def texture_frames() -> Callable[..., list[Image]]:
    return texture


@pytest.fixture(scope="session")
def frame_value() -> Callable[[int], int]:
    return value


def make_recording(
    folder: Path,
    packets: list[bytes],
    t0: float = 1_700_000_000_000.0,
    telemetry_ms: float = 100.0,
    yaw: Callable[[float], float] = lambda t: 0.0,
    pitch: Callable[[float], float] = lambda t: -30.0,
    flying: bool | Callable[[float], bool] = True,
    size: tuple[int, int] = (64, 48),
    stale_ms: float = 0.0,
    stamped: bool = False,
) -> Path:
    """Paketleri bir kayıt klasörüne yazar: kareler t0'dan başlayarak 30 kare/s; telemetri 0,5 s önce başlar ve
    telemetry_ms'de bir gelir. Gövde ve gimbal yaw açısı yaw(t), gimbal pitch açısı pitch(t); t kayıt başından ms.
    flying: drone havada mı (telemetrinin flying alanı); sabit ya da flying(t).
    stale_ms: telemetrideki değer mesajdan bu kadar önce gelmiş (bayat). stamped: köprü değerin geldiği anı da yollar
    (att_t, gimbal_t; KOPRU.md, K1).
    Pakette IDR birimi varsa I-kare işaretlenir."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "meta.json").write_text(json.dumps({"host": "127.0.0.1"}), encoding="utf-8")
    duration = len(packets) * FRAME_MS
    lines = []
    for step in range(int((duration + LEAD_MS) // telemetry_ms) + 2):
        t = step * telemetry_ms - LEAD_MS
        up = flying(t) if callable(flying) else flying
        arrived = t - stale_ms
        angles = {"att": [0.0, 0.0, yaw(arrived)], "gimbal": [0.0, pitch(arrived), yaw(arrived)], "flying": up}
        if stamped:
            angles |= {"att_t": t0 + arrived, "gimbal_t": t0 + arrived}
        message = {"type": "telem", "t": t0 + t, **angles}
        lines.append(json.dumps({**message, "t_pc": t0 + t + 5}) + "\n")
    (folder / "telemetry.jsonl").write_text("".join(lines), encoding="utf-8")
    rows = ["packet,t_bridge,pts,t_pc,keyframe,bytes,width,height\n"]
    for index, payload in enumerate(packets):
        t = t0 + round(index * FRAME_MS)
        keyframe = int(any(payload[m.end()] & 0x1F == 5 for m in re.finditer(rb"\x00\x00\x01", payload)))
        rows.append(f"{index},{t},{t},{t + 8},{keyframe},{len(payload)},{size[0]},{size[1]}\n")
    (folder / "frames.csv").write_text("".join(rows), encoding="utf-8")
    (folder / "video.h264").write_bytes(b"".join(packets))
    return folder


@pytest.fixture(scope="session")
def recording_maker() -> MakeRecording:
    return make_recording


TUM_YAW_DEG_S = 100.0  # yapay TUM dizisinde kamera z çevresinde bu hızla döner ve 1 m/s'yle x boyunca gider


def quaternion_z(degrees: float) -> list[float]:
    """z çevresinde dönüşün dördeyi (qx, qy, qz, qw)."""
    half = np.radians(degrees) / 2
    return [0.0, 0.0, float(np.sin(half)), float(np.cos(half))]


def make_tum_sequence(
    folder: Path,
    frames: int = 5,
    gap_after: float | None = None,
    depth: bool = True,
    calibration: tuple[float, float, float, float] | None = None,
    size: tuple[int, int] = (8, 6),
) -> Path:
    """Yapay bir TUM dizisi (kasif.tum): 10 Hz renkli kare (mavi), yanında 5 ms sonra derinlik (k. karede k + 1 metre;
    son karede derinlik yok) ve 100 Hz gerçek konum. gap_after verilirse o andan sonra gerçek konumda 0,2 s boşluk.
    ETH3D'nin tek kameralı indirmesi gibisi için: depth=False (derinlik yok), calibration (fx, fy, cx, cy). size:
    karelerin boyu (genişlik, yükseklik)."""
    (folder / "rgb").mkdir(parents=True)
    rgb, depths = ["# color images", "# timestamp filename"], ["# depth maps"]
    if depth:
        (folder / "depth").mkdir()
    for k in range(frames):
        t = 100.0 + 0.1 * k
        blue = np.zeros((size[1], size[0], 3), np.uint8)
        blue[..., 0] = 255  # OpenCV BGR: mavi
        cv2.imwrite(str(folder / "rgb" / f"{t:.6f}.png"), blue)
        rgb.append(f"{t:.6f} rgb/{t:.6f}.png")
        if depth and k < frames - 1:
            cv2.imwrite(str(folder / "depth" / f"{t:.6f}.png"), np.full((size[1], size[0]), 5000 * (k + 1), np.uint16))
            depths.append(f"{t + 0.005:.6f} depth/{t:.6f}.png")
    truth = ["# ground truth trajectory"]
    for t in np.arange(99.95, 100.0 + 0.1 * frames + 0.05, 0.01):
        if gap_after is not None and gap_after < t < gap_after + 0.2:
            continue
        x = t - 100.0
        truth.append(" ".join(f"{v:.6f}" for v in [t, x, 0.0, 0.0, *quaternion_z(TUM_YAW_DEG_S * x)]))
    (folder / "rgb.txt").write_text("\n".join(rgb) + "\n", encoding="utf-8")
    if depth:
        (folder / "depth.txt").write_text("\n".join(depths) + "\n", encoding="utf-8")
    if calibration is not None:
        (folder / "calibration.txt").write_text(" ".join(str(v) for v in calibration) + "\n", encoding="utf-8")
    (folder / "groundtruth.txt").write_text("\n".join(truth) + "\n", encoding="utf-8")
    return folder


@pytest.fixture(scope="session")
def tum_maker() -> Callable[..., Path]:
    return make_tum_sequence


@pytest.fixture(scope="session")
def quaternion() -> Callable[[float], list[float]]:
    return quaternion_z


Floats = npt.NDArray[np.float64]


class BoardCamera:
    """Yeri bilinen bozulmasız bir kamera ve önündeki kalibrasyon tahtası. Tahta noktası (a, b, 0) mm kamerada
    R·(a, b, 0) + t'dedir; kâğıdın pikselinden görüntüye bir homografi. Her piksel 3 × 3 alt örnekle çizilip ortalanır:
    kenarlar gerçek kameradaki gibi yumuşak, merdiven olmaz."""

    size = (640, 360)
    matrix = np.array([[500.0, 0.0, 320.0], [0.0, 500.0, 180.0], [0.0, 0.0, 1.0]])
    per_mm = 4.0  # kâğıtta mm başına piksel
    margin = 40  # tahtanın çevresindeki beyaz kâğıt, piksel
    fine = 3  # alt örnek
    middle = np.array([*calibration.SQUARES, 0.0]) * calibration.SQUARE_MM / 2  # tahtanın ortası, mm

    def __init__(self) -> None:
        width, height = (round(n * calibration.SQUARE_MM * self.per_mm) for n in calibration.SQUARES)
        board = calibration.board().generateImage((width, height), marginSize=0, borderBits=1)
        self.paper = cv2.copyMakeBorder(board, *[self.margin] * 4, cv2.BORDER_CONSTANT, value=255)

    def facing(self, x: float, y: float, distance: float) -> tuple[Floats, Floats]:
        """Kamera tahtaya dik bakıyor: tahtanın ortasından sağa x, aşağı y, distance önde (mm)."""
        return np.eye(3), -(self.middle + np.array([x, y, -distance]))

    def turned(self, degrees: float, distance: float) -> tuple[Floats, Floats]:
        """Tahta ortası çevresinde dikey eksende döndürülmüş; artı açıda sağ kenarı kameradan uzaklaşır."""
        rotation = cv2.Rodrigues(np.array([0.0, -np.radians(degrees), 0.0]))[0]
        return rotation, np.array([0.0, 0.0, distance]) - rotation @ self.middle

    def render(self, rotation: Floats, translation: Floats) -> Image:
        """Gri görüntü. Kâğıdın pikseli bir kareyi kaplar; ortası (u + 0,5) / per_mm mm'de."""
        shift = (0.5 - self.margin) / self.per_mm
        to_mm = np.array([[1 / self.per_mm, 0.0, shift], [0.0, 1 / self.per_mm, shift], [0.0, 0.0, 1.0]])
        fine = self.matrix.copy()
        fine[:2] *= self.fine
        fine[:2, 2] += (self.fine - 1) / 2  # alt örneklerin ortalaması kaba pikselin ortasına düşer
        homography = fine @ np.column_stack([rotation[:, 0], rotation[:, 1], translation]) @ to_mm
        big = cv2.warpPerspective(
            self.paper, homography, (self.size[0] * self.fine, self.size[1] * self.fine), borderValue=110
        )
        return np.asarray(cv2.resize(big, self.size, interpolation=cv2.INTER_AREA), np.uint8)


@pytest.fixture(scope="session")
def board_camera() -> BoardCamera:
    return BoardCamera()


# Simülasyon testlerinin düzeneği: boyu kesin bilinen iki oda. İstasyonun oda listesinde yoklar (sahibinin kararı,
# 2026-12-18): uzaklığı, çarpmayı, kalkış denetimini sınarlar, haritalamayı ölçmezler.


@pytest.fixture(scope="session")
def box_room() -> Any:
    """Boş kutu oda: 4 × 5 m, tavan 2,6 m."""
    from kasif.sim import rooms  # Open3D yavaş yüklenir: yalnız isteyen testte
    from kasif.sim.scene import MeshScene

    return rooms.Room("kutu", "Kutu oda", "", "", (0.0, 0.0, -1.2), lambda data: MeshScene.box())


@pytest.fixture(scope="session")
def two_rooms() -> Any:
    """İki oda: 5 × 9 m, ortasında bölme duvarı ve 2,2 m'lik bir geçiş; güneydekinde masa (0,75 m), kuzeydekinde dolap
    (1,8 m)."""
    from kasif.sim import rooms
    from kasif.sim.scene import MeshScene

    partition = ((-1.8, 0.0, 1.4, 0.15, 2.6), (1.8, 0.0, 1.4, 0.15, 2.6))  # x = doğu, z = −kuzey
    furniture = ((1.2, 2.5, 0.8, 0.8, 0.75), (-1.4, -3.0, 1.0, 0.6, 1.8))
    scene = lambda data: MeshScene.box(5.0, 9.0, 2.6, boxes=partition + furniture)  # noqa: E731
    return rooms.Room("iki_oda", "İki oda", "", "", (-2.5, -1.0, -1.2), scene)
