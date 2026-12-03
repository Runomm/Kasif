"""kasif.calibration: tahta, bilinen bir kameranın gözünden çizilir (odak uzaklığı, merkez noktası ve bozulma bilinir);
araç onları geri bulmalı. Çizim her pikselin ışınını tahta düzlemiyle kesiştirir; gerçek bir kamera da böyle görür."""

import itertools
import json
import re
from collections import Counter
from dataclasses import replace
from pathlib import Path

import av
import cv2
import numpy as np
import numpy.typing as npt
import pytest

from kasif import calibration, config, measure, recording
from kasif.decoder import DecodeError, Decoder

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]

SIZE = (960, 540)  # gerçek akışın (1280 × 720) dörtte üçü: test kısa sürsün
MATRIX = np.array([[690.0, 0.0, 483.0], [0.0, 688.0, 266.0], [0.0, 0.0, 1.0]])
DISTORTION = np.array([-0.14, 0.09, 0.0008, -0.0012, -0.03])  # fıçı bozulması: görüntü kenarlara doğru sıkışır
SUPER = 2  # her piksel 2 × 2 alt örnekle çizilir: kenarlar gerçek kameradaki gibi yumuşak
PER_MM = 8.0  # tahta dokusunda mm başına piksel
PAPER_MM = 15.0  # tahtanın çevresindeki beyaz kâğıt
ROOM = 110  # kâğıdın dışı: gri oda
CRITERIA = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-12)  # bozulmayı tersine çevirirken
# Tahtanın duruşları: ortasının görüntüdeki yeri (genişlik ve yükseklik payı), x ve y ekseninde eğim (°), kendi
# düzleminde dönme (°), kameraya uzaklık (mm)
POSES = [
    (0.5, 0.5, 0, 0, 0, 450),
    (0.2, 0.25, 20, -20, 10, 420),
    (0.8, 0.25, 20, 20, -10, 420),
    (0.2, 0.75, -20, -20, 80, 430),
    (0.8, 0.75, -20, 20, 100, 430),
    (0.5, 0.25, 30, 0, 90, 480),
    (0.5, 0.75, -30, 0, 90, 480),
    (0.2, 0.5, 0, -30, 0, 460),
    (0.8, 0.5, 0, 30, 0, 460),
    (0.35, 0.4, 15, 25, 45, 500),
    (0.65, 0.6, -15, -25, -45, 500),
    (0.5, 0.5, 35, 20, 180, 520),
    (0.3, 0.6, -25, 15, 135, 440),
    (0.7, 0.4, 25, -15, -135, 440),
    (0.5, 0.5, -10, -35, 270, 470),
]


class Camera:
    """Bilinen kamera. Her alt örneğin ışını bir kez hesaplanır; çizimde yalnız tahta düzlemiyle kesiştirilir."""

    def __init__(self) -> None:
        fine = MATRIX.copy()
        fine[:2] *= SUPER
        fine[:2, 2] += (SUPER - 1) / 2  # alt örneklerin ortalaması kaba pikselin ortasına düşer
        u, v = np.meshgrid(np.arange(SIZE[0] * SUPER, dtype=np.float64), np.arange(SIZE[1] * SUPER, dtype=np.float64))
        pixels = np.stack([u.ravel(), v.ravel()], axis=1).reshape(-1, 1, 2)
        rays = cv2.undistortPoints(pixels, fine, DISTORTION, criteria=CRITERIA).reshape(-1, 2)
        self.rays = np.column_stack([rays, np.ones(len(rays))])  # bozulmasız, z = 1
        self.margin = round(PAPER_MM * PER_MM)
        size = tuple(round(n * calibration.SQUARE_MM * PER_MM) for n in calibration.SQUARES)
        board = calibration.board().generateImage(size, marginSize=0, borderBits=1)
        self.paper = cv2.copyMakeBorder(board, *[self.margin] * 4, cv2.BORDER_CONSTANT, value=255)

    @staticmethod
    def pose(x: float, y: float, tilt_x: float, tilt_y: float, spin: float, distance: float) -> tuple[Floats, Floats]:
        """Tahtanın kameraya göre dönmesi (3 × 3) ve yeri (mm): ortası görüntüde (x, y) payında, distance uzakta."""
        rotation = np.eye(3)
        for axis, angle in enumerate((tilt_x, tilt_y, spin)):
            vector = np.zeros(3)
            vector[axis] = np.radians(angle)
            rotation = rotation @ cv2.Rodrigues(vector)[0]
        center = np.array([*calibration.SQUARES, 0]) * calibration.SQUARE_MM / 2
        target = distance * np.linalg.inv(MATRIX) @ np.array([x * SIZE[0], y * SIZE[1], 1.0])
        return rotation, target - rotation @ center

    def render(self, rotation: Floats, translation: Floats) -> Image:
        """Tahta noktası (a, b, 0) kamerada R·(a, b, 0) + t'dedir: ışın ile tahta arasında bir homografi. Her ışının
        tahtada düştüğü nokta bulunur, kâğıdın oradaki rengi alınır."""
        plane = np.column_stack([rotation[:, 0], rotation[:, 1], translation])
        hits = self.rays @ np.linalg.inv(plane).T  # (a, b, 1) / derinlik
        front = hits[:, 2] > 0  # kameranın arkasındaki kesişim görünmez
        with np.errstate(divide="ignore", invalid="ignore"):
            a = np.where(front, hits[:, 0] / hits[:, 2] * PER_MM - 0.5 + self.margin, -1.0)
            b = np.where(front, hits[:, 1] / hits[:, 2] * PER_MM - 0.5 + self.margin, -1.0)
        shape = (SIZE[1] * SUPER, SIZE[0] * SUPER)
        fine = cv2.remap(
            self.paper,
            a.reshape(shape).astype(np.float32),
            b.reshape(shape).astype(np.float32),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=ROOM,
        )
        return cv2.GaussianBlur(cv2.resize(fine, SIZE, interpolation=cv2.INTER_AREA), (0, 0), 0.6)  # mercek bulanıklığı


@pytest.fixture(scope="module")
def images() -> list[Image]:
    camera = Camera()
    return [camera.render(*camera.pose(*spec)) for spec in POSES]


def rgb(image: Image) -> Image:
    return np.repeat(image[:, :, None], 3, axis=2)


def test_board_drawing_matches_opencv() -> None:
    """Baskıdaki çizim OpenCV'nin tahtasıyla aynı: kareler ve işaretlerin bitleri yerinde (kenarlarda en çok 2 piksel,
    0,25 mm fark; OpenCV kenarları piksele yuvarlar). Köşeler de tasarlanan mm'de bulunur: %100 basılınca kare 30 mm."""
    size = (round(180 * PER_MM), round(270 * PER_MM))
    drawing = np.full(size[::-1], 255, np.uint8)
    for left, top, right, bottom in calibration.board_rectangles():
        drawing[round(top * PER_MM) : round(bottom * PER_MM), round(left * PER_MM) : round(right * PER_MM)] = 0
    drawn = (drawing == 0).astype(np.uint8)
    black = (calibration.board().generateImage(size, marginSize=0, borderBits=1) == 0).astype(np.uint8)
    near = np.ones((5, 5), np.uint8)
    assert not np.any(cv2.erode(drawn, near) > black)  # çizimin içi OpenCV'de de siyah
    assert not np.any(black > cv2.dilate(drawn, near))  # OpenCV'nin siyahı çizimin dışına taşmıyor
    corners, ids = calibration.detect(drawing, cv2.aruco.CharucoDetector(calibration.board()))
    assert len(ids) == 40
    expected = calibration.board_points(ids)[:, :2] * PER_MM - 0.5
    assert np.abs(corners[:, 0] - expected).max() < 0.5


def displacement(matrix: Floats, distortion: Floats, normal: Floats) -> Floats:
    """Bozulmanın bozulmasız noktaları (z = 1) görüntüde kaydırdığı kadar, piksel."""
    points = np.column_stack([normal, np.ones(len(normal))])
    bent, _ = cv2.projectPoints(points, np.zeros(3), np.zeros(3), matrix, distortion)
    straight, _ = cv2.projectPoints(points, np.zeros(3), np.zeros(3), matrix, np.zeros(5))
    return (bent - straight).reshape(-1, 2)


def field_of_view(matrix: Floats, distortion: Floats) -> float:
    """Yatay görüş açısı ileri izdüşümle: merkez satırındaki ışınlardan görüntünün sol ve sağ kenarına düşenlerin
    arasındaki açı (°)."""
    slopes = np.linspace(-1.0, 1.0, 2001)
    rays = np.column_stack([slopes, np.zeros_like(slopes), np.ones_like(slopes)])
    u = cv2.projectPoints(rays, np.zeros(3), np.zeros(3), matrix, distortion)[0][:, 0, 0]
    left, right = np.interp([0.0, float(SIZE[0])], u, slopes)
    return float(np.degrees(np.arctan(right) - np.arctan(left)))


def test_recovers_a_known_camera(images: list[Image]) -> None:
    """15 görünümden kalibrasyon: odak uzaklığı ve merkez, bildirilen belirsizlik içinde; bozulmanın kaydırması
    görüntünün her yerinde 1 pikselden az farklı; ayrılan görünümlerde de hata küçük. Görüş açısı bozulmayla bulunur:
    bilinen kamerada ileri izdüşümle bulunanla aynı."""
    detector = cv2.aruco.CharucoDetector(calibration.board())
    found = [calibration.View(number, *calibration.detect(image, detector)) for number, image in enumerate(images)]
    assert all(len(view.ids) >= calibration.MIN_CORNERS for view in found)
    result = calibration.calibrate(calibration.select(found, SIZE), SIZE)
    estimated = result.matrix[[0, 1, 0, 1], [0, 1, 2, 2]]  # fx, fy, cx, cy
    truth = MATRIX[[0, 1, 0, 1], [0, 1, 2, 2]]
    assert np.all(np.abs(estimated - truth) < 4 * result.deviations[:4])
    assert np.all(np.abs(estimated[:2] / truth[:2] - 1) < 0.005)
    assert np.all(np.abs(estimated[2:] - truth[2:]) < 5)
    u, v = np.meshgrid(np.linspace(0, SIZE[0] - 1, 17), np.linspace(0, SIZE[1] - 1, 9))
    pixels = np.stack([u.ravel(), v.ravel()], axis=1).reshape(-1, 1, 2)
    normal = cv2.undistortPoints(pixels, MATRIX, DISTORTION, criteria=CRITERIA).reshape(-1, 2)
    difference = displacement(result.matrix, result.distortion, normal) - displacement(MATRIX, DISTORTION, normal)
    assert np.abs(difference).max() < 1.0
    assert result.rms_px < 0.3
    assert result.holdout_px is not None
    assert result.holdout_px < 0.3
    assert result.coverage > 0.9
    known = replace(result, matrix=MATRIX, distortion=DISTORTION)
    assert abs(known.horizontal_fov_deg - field_of_view(MATRIX, DISTORTION)) < 0.01  # bozulmasız formül 3,0° az derdi
    assert abs(result.horizontal_fov_deg - known.horizontal_fov_deg) < 0.3


def fake_view(
    index: int, x: float, y: float, lean: tuple[float, float] = (0.0, 0.0), count: int = 40
) -> calibration.View:
    """Tahtanın ilk count köşesi, ortası (x, y)'de. lean: tahtanın bir ucunun ötekinden ne kadar uzak olduğu (pay), iki
    eksende; homografinin son satırı onu verir."""
    ids = np.arange(count, dtype=np.int32).reshape(-1, 1)
    points = calibration.board_points(ids)[:, :2].astype(np.float64)
    span = np.array(calibration.SQUARES) * calibration.SQUARE_MM
    homography = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [lean[0] / span[0], lean[1] / span[1], 1.0]])
    corners = cv2.perspectiveTransform(points.reshape(-1, 1, 2), homography)
    corners += np.array([x, y]) - corners[:, 0].mean(axis=0)
    return calibration.View(index, corners.astype(np.float32), ids)


def test_select_takes_up_to_five_spaced_views_per_region_and_tilt() -> None:
    """9 bölge × 9 eğim = 81 grup, her grupta 1 s arayla 6 görünüm: gruptan en çok 5 alınır, toplam en çok 120;
    bölgeler sırayla dolaşıldığı için her bölgeden 13 ya da 14."""
    cells = [(x, y) for x in (160, 480, 800) for y in (90, 270, 450)]
    leans = [(a, b) for a in (-0.2, 0.0, 0.2) for b in (-0.2, 0.0, 0.2)]
    groups = list(itertools.product(cells, leans))
    candidates = [
        fake_view(1000 * group + calibration.SPACING * n, x, y, lean)
        for group, ((x, y), lean) in enumerate(groups)
        for n in range(6)
    ]
    chosen = calibration.select(candidates, SIZE)
    assert len(chosen) == calibration.MAX_VIEWS
    centers = [view.corners[:, 0].mean(axis=0) for view in chosen]
    regions = Counter((int(x // 320), int(y // 180)) for x, y in centers)
    assert sorted(regions.values()) == [13] * 6 + [14] * 3
    assert max(Counter(view.index // 1000 for view in chosen).values()) == calibration.PER_GROUP


def test_select_prefers_more_corners_and_skips_copies_of_a_pose() -> None:
    """Aynı gruptaki görünümlerden önce en çok köşeliler alınır; aynı kayıtta 1 s'den yakın olan aynı duruşun kopyası
    sayılır. Başka kayıttaki aynı numaralı görünüm kopya değildir. Köşeleri bir doğru üstünde olan görünümde eğiklik
    bulunamaz; görünüm düz sayılır."""
    few = fake_view(1, 480, 270, count=20)
    many = fake_view(2, 485, 265, count=30)
    tilted = fake_view(3, 480, 270, (0.2, 0.0))
    assert [view.index for view in calibration.select([few, many, tilted], SIZE)] == [2, 3]
    later = fake_view(2 + calibration.SPACING, 480, 270, count=20)
    other = replace(fake_view(2, 480, 270, count=20), recording="öbür kayıt")
    chosen = calibration.select([few, many, later, other], SIZE)
    assert [(view.recording, view.index) for view in chosen] == [("", 2), ("", 32), ("öbür kayıt", 2)]
    line = fake_view(4, 480, 270, count=5)  # yalnız ilk sıra: köşeler bir doğru üstünde, eğiklik bulunamaz
    assert [view.index for view in calibration.select([line], SIZE)] == [4]


def test_views_are_still_frames(tmp_path: Path, images, encode_frames, recording_maker, monkeypatch) -> None:
    """Tahta 9 kare durur, 9 kare kayar (karede 4 px), başka bir duruşta 9 kare durur. Her 3. kareye bakılır; ortak
    köşeler bir önceki bakılan karedekinden en çok 1,5 px kaymışsa görünüm sayılır: 3, 6, 21 ve 24. kareler. 5. paket
    çözülemezse 6. kare bozuk olabilir, görünüm sayılmaz. Videosuz kayıtta görünüm yok."""
    still, other = images[0], images[9]
    shifts = [np.float32([[1, 0, 4 * step], [0, 1, 0]]) for step in range(1, 10)]
    sliding = [cv2.warpAffine(still, shift, SIZE, borderValue=ROOM) for shift in shifts]
    frames = [rgb(frame) for frame in [still] * 9 + sliding + [other] * 9]
    rec = recording.load(recording_maker(tmp_path / "kayit", encode_frames(frames), size=SIZE))
    assert [view.index for view in calibration.views(rec)] == [3, 6, 21, 24]

    class OneBadFrame(Decoder):
        def decode(self, index: int, payload: bytes) -> list[av.VideoFrame]:
            if index == 5:
                raise DecodeError("paket 5 çözülemedi")
            return super().decode(index, payload)

    monkeypatch.setattr(measure, "Decoder", OneBadFrame)
    assert [view.index for view in calibration.views(rec)] == [3, 21, 24]
    (tmp_path / "videosuz").mkdir()
    assert calibration.views(recording.load(tmp_path / "videosuz")) == []


def test_command_line(tmp_path: Path, images, encode_frames, recording_maker, monkeypatch, capsys) -> None:
    """Her duruş 6 kare sürer; her birinden bir görünüm çıkar. Özet ekrana, --yaz ile kalibrasyon dosyasına (adı
    köprünün hello'sundaki drone adından); tahtasız ya da videosuz kayıtta kalibrasyon yok."""
    root = tmp_path / "kayitlar"
    held = [rgb(image) for image in images for _ in range(6)]
    folder = recording_maker(root / "tahta", encode_frames(held), size=SIZE)
    hello = {"type": "hello", "role": "bridge", "drone_id": "mini3-01", "t_pc": 0.0}
    (folder / "events.jsonl").write_text(json.dumps(hello) + "\n", encoding="utf-8")
    empty = [rgb(np.full((SIZE[1], SIZE[0]), ROOM, np.uint8))] * 30
    recording_maker(root / "tahtasiz", encode_frames(empty), size=SIZE)
    (root / "videosuz").mkdir()
    monkeypatch.setattr(config, "load", lambda: config.Paths(tmp_path / "modeller", root))
    monkeypatch.setattr(calibration, "FOLDER", tmp_path / "kalibrasyon")
    assert calibration.main(["tahta"]) == 0
    out = capsys.readouterr().out
    assert "| Görüntü | 960 × 540 px |" in out
    assert "(15 uygun kareden seçildi)" in out
    assert re.search(r"\| fx / fy \| 6(89|90|91),\d ± \d,\d / ", out)
    assert not (tmp_path / "kalibrasyon").exists()  # --yaz olmadan dosya yazılmaz
    assert calibration.main(["tahta", "--yaz"]) == 0
    assert "yazıldı:" in capsys.readouterr().out
    saved = json.loads((tmp_path / "kalibrasyon" / "mini3-01_960x540.json").read_text(encoding="utf-8"))
    assert (saved["drone"], saved["recording"], saved["size"]) == ("mini3-01", "tahta", [960, 540])
    assert saved["fx"] == pytest.approx(690.0, rel=0.01)
    assert saved["cy"] == pytest.approx(266.0, abs=5.0)
    assert calibration.main(["tahtasiz"]) == 1
    assert "tahta yeterince görünmedi: 0 uygun kare, 0 görünüm (en az 10)" in capsys.readouterr().out
    assert calibration.main(["videosuz"]) == 1
    assert "videosuz: kayıtta video yok" in capsys.readouterr().out
    recording_maker(root / "tahta2", encode_frames(held), size=SIZE)  # iki kayıt birlikte
    assert calibration.main(["tahta", "tahta2"]) == 0
    out = capsys.readouterr().out
    assert "| Kayıt | tahta, tahta2 |" in out
    assert "(30 uygun kareden seçildi)" in out
    recording_maker(root / "kucuk", encode_frames(held), size=(480, 270))  # başka boy: birlikte kullanılamaz
    assert calibration.main(["tahta", "kucuk"]) == 1
    assert "görüntü boyları farklı" in capsys.readouterr().out
