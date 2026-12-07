"""TUM biçimindeki veri setleri: renkli kare, derinlik ve hareket yakalamayla ölçülmüş konum
(docs/bilesenler/KALITE_TESTI.md). TUM RGB-D ve ETH3D SLAM aynı biçimi kullanır (docs/bilesenler/VERI_TESTI.md).

Dosya biçimi (cvg.cit.tum.de, "file formats"; eth3d.net, "SLAM documentation"):
- rgb.txt, depth.txt: "zaman dosya" satırları; # ile başlayan satır açıklamadır. ETH3D'nin tek kameralı (mono)
  indirmesinde derinlik yok.
- groundtruth.txt: "zaman tx ty tz qx qy qz qw"; kameranın dünyadaki yeri ve yönü, yani kameradan dünyaya.
- Derinlik 16 bitlik PNG: değer / 5000 = metre, 0 = ölçüm yok. Derinlik renkli kareyle hizalanmış olarak veriliyor.
- calibration.txt (yalnız ETH3D): "fx fy cx cy"; görüntülerin bozulması giderilmiş.

TUM RGB-D'nin kamerası Freiburg numarasıyla bilinir (aşağıdaki tablo). Freiburg 1 ve 2'nin merceğinde bozulma var;
load(undistort=True) kareyi ve derinliği aynı haritayla düzeltir (veri testi böyle okur). Nested düzeltilmiş karelerde
daha iyi: fr1 360'ta derinlik hatası %9,1'den %6,8'e (2026-12-05; MOTOR.md, "Kamera bilgisi verilirse"). Kalite testi
Faz 2'yle karşılaştırılabilsin diye düzeltmesiz okur. Freiburg 3'ün ve ETH3D'nin görüntülerinin bozulması giderilmiş."""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from kasif.engine import Floats, Floats32, Image

INTRINSICS = {  # TUM RGB-D'nin renkli kamerası, Freiburg numarasına göre: fx, fy, cx, cy (640 × 480)
    1: (517.3, 516.5, 318.6, 255.3),
    2: (520.9, 521.0, 325.1, 249.7),
    3: (535.4, 539.2, 320.1, 247.6),
}
DISTORTION = {  # TUM'un sitesi ("File Formats"): renkli kameranın bozulması (k1, k2, p1, p2, k3); fr3'ünkü sıfır
    1: (0.2624, -0.9531, -0.0054, 0.0026, 1.1633),
    2: (0.2312, -0.7849, -0.0033, -0.0001, 0.9172),
}
SIZE = (640, 480)  # INTRINSICS'in görüntü boyu
DEPTH_SCALE = 5000.0  # PNG değeri / 5000 = metre
DEPTH_MATCH_S = 0.02  # renkli kareye en yakın derinlik bundan uzaksa o karenin derinliği yok sayılır
TRUTH_GAP_S = 0.05  # gerçek konumda bundan uzun boşluk varsa arası kestirilmez


@dataclass(frozen=True)
class Sequence:
    """TUM biçiminde bir dizi. Kareler zaman sırasında; index rgb listesindeki sıradır."""

    folder: Path
    rgb: list[tuple[float, str]]
    depth: list[tuple[float, str]]  # derinlik yoksa boş
    truth: Floats  # (M, 8): zaman, tx, ty, tz, qx, qy, qz, qw
    intrinsics: Floats | None = None  # kamera matrisi (3 × 3); bilinmiyorsa None, Nested kendisi bulur
    maps: tuple[Floats32, Floats32] | None = None  # bozulmayı gidermenin haritası (cv2.remap); None: kare olduğu gibi

    def time(self, index: int) -> float:
        return self.rgb[index][0]

    def image(self, index: int) -> Image:
        """index'inci renkli kare, RGB (maps varsa bozulması giderilmiş)."""
        bgr = cv2.imread(str(self.folder / self.rgb[index][1]), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"okunamadı: {self.rgb[index][1]}")
        if self.maps is not None:
            bgr = cv2.remap(bgr, *self.maps, cv2.INTER_LINEAR)
        return np.asarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), dtype=np.uint8)

    def depth_image(self, index: int) -> Floats32 | None:
        """index'inci renkli kareye en yakın derinlik, metre (0: ölçüm yok); derinlik ya da yakını yoksa None."""
        if not self.depth:
            return None
        times = np.array([t for t, _ in self.depth])
        nearest = int(np.argmin(np.abs(times - self.time(index))))
        if abs(times[nearest] - self.time(index)) > DEPTH_MATCH_S:
            return None
        raw = cv2.imread(str(self.folder / self.depth[nearest][1]), cv2.IMREAD_UNCHANGED)
        if raw is None:
            raise ValueError(f"okunamadı: {self.depth[nearest][1]}")
        depth: Floats32 = (raw.astype(np.float32) / DEPTH_SCALE).astype(np.float32)
        if self.maps is not None:  # en yakın komşu: ölçülmüş ve ölçülmemiş (0) değerler karışmasın
            depth = np.asarray(cv2.remap(depth, *self.maps, cv2.INTER_NEAREST), dtype=np.float32)
        return depth

    def pose(self, index: int) -> Floats | None:
        """index'inci karenin anındaki gerçek poz (4 × 4, kameradan dünyaya): iki ölçüm arası doğrusal (yer) ve küresel
        (yön) kestirimle. Kare ölçümlerin dışında kalıyorsa ya da arada uzun boşluk varsa None."""
        return pose_at(self.truth, self.time(index))


def load(folder: Path, undistort: bool = False) -> Sequence:
    """Bir dizinin klasörünü okur (arşiv önceden açılmış olmalı). undistort: Freiburg 1 ve 2'nin kareleri ve derinliği
    bozulması giderilerek okunur; kamera yeni kameradır. Öteki dizilerde (fr3, ETH3D) etkisiz."""
    truth = np.array([[float(v) for v in line.split()] for line in _lines(folder / "groundtruth.txt")])
    if truth.ndim != 2 or truth.shape[1] != 8:
        raise ValueError(f"{folder.name}: groundtruth.txt 8 sütunlu olmalı")
    depth = _pairs(folder / "depth.txt") if (folder / "depth.txt").exists() else []
    sequence = Sequence(folder, _pairs(folder / "rgb.txt"), depth, truth, intrinsics(folder))
    number = _freiburg(folder)
    if undistort and number is not None and number in DISTORTION and not (folder / "calibration.txt").exists():
        return undistorted(sequence, DISTORTION[number])
    return sequence


def undistorted(sequence: Sequence, distortion: tuple[float, ...], size: tuple[int, int] = SIZE) -> Sequence:
    """Bozulması giderilmiş dizi. Yeni kamera görüntüyü kırpar (cv2.getOptimalNewCameraMatrix, alpha 0): kenarda
    boşluk kalmaz, boy aynı. Yeni kameranın pikselleri kare: OpenCV'nin seçtiği iki odaktan büyüğü ikisine de verilir
    (EuRoC'un güçlü fıçı bozulmasında OpenCV yatayda 356, dikeyde 418 px seçiyor; Nested kare pikselle eğitilmiş).
    Büyük odak görüşü biraz daraltır, her piksel geçerli kalır. Kamera görüntünün gerçek boyuna ölçeklenir; size,
    kameranın bilindiği boy (genişlik, yükseklik; TUM'un INTRINSICS'i 640 × 480 içindir)."""
    assert sequence.intrinsics is not None
    height, width = sequence.image(0).shape[:2]
    matrix = np.diag([width / size[0], height / size[1], 1.0]) @ sequence.intrinsics
    coefficients = np.asarray(distortion, np.float64)
    new, _ = cv2.getOptimalNewCameraMatrix(matrix, coefficients, (width, height), 0)
    new[0, 0] = new[1, 1] = max(new[0, 0], new[1, 1])
    first, second = cv2.initUndistortRectifyMap(matrix, coefficients, np.eye(3), new, (width, height), cv2.CV_32FC1)
    maps = (np.asarray(first, np.float32), np.asarray(second, np.float32))
    return dataclasses.replace(sequence, intrinsics=np.asarray(new, np.float64), maps=maps)


def intrinsics(folder: Path) -> Floats | None:
    """Kamera matrisi: calibration.txt'ten (ETH3D) ya da klasörün adındaki Freiburg numarasından (TUM RGB-D, ör.
    rgbd_dataset_freiburg2_desk); ikisi de yoksa None."""
    calibration = folder / "calibration.txt"
    if calibration.exists():
        lines = _lines(calibration)
        values = [float(v) for v in lines[0].split()] if lines else []
        if len(values) != 4:
            raise ValueError(f"{folder.name}: calibration.txt dört sayı olmalı (fx fy cx cy)")
        fx, fy, cx, cy = values
    else:
        number = _freiburg(folder)
        if number is None or number not in INTRINSICS:
            return None
        fx, fy, cx, cy = INTRINSICS[number]
    return np.array([[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]])


def _freiburg(folder: Path) -> int | None:
    """Klasörün adındaki Freiburg numarası (TUM RGB-D, ör. rgbd_dataset_freiburg2_desk); yoksa None."""
    found = re.search(r"freiburg(\d)", folder.name)
    return int(found.group(1)) if found is not None else None


def pose_at(truth: Floats, t: float) -> Floats | None:
    """Gerçek konum tablosundan (zaman, tx, ty, tz, qx, qy, qz, qw) t anının pozu; dışarıda ya da boşlukta None."""
    times = truth[:, 0]
    after = int(np.searchsorted(times, t))
    if after == 0 or after >= len(times):
        return None
    before = after - 1
    span = times[after] - times[before]
    if span > TRUTH_GAP_S:
        return None
    ratio = (t - times[before]) / span if span > 0 else 0.0
    position = (1 - ratio) * truth[before, 1:4] + ratio * truth[after, 1:4]
    pose = np.eye(4)
    pose[:3, :3] = quaternion_matrix(slerp(truth[before, 4:8], truth[after, 4:8], ratio))
    pose[:3, 3] = position
    return pose


def quaternion_matrix(q: Floats) -> Floats:
    """(qx, qy, qz, qw) birim dördeyinin dönme matrisi."""
    x, y, z, w = q / np.linalg.norm(q)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def slerp(a: Floats, b: Floats, ratio: float) -> Floats:
    """İki dördeyin arasında küresel doğrusal kestirim; kısa yol seçilir."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    dot = float(np.dot(a, b))
    if dot < 0:
        b, dot = -b, -dot
    if dot > 0.9995:  # neredeyse aynı yön: doğrusal kestirim yeter, bölmede sıfıra yaklaşılmasın
        mixed: Floats = (1 - ratio) * a + ratio * b
        return mixed / np.linalg.norm(mixed)
    theta = np.arccos(dot)
    out: Floats = (np.sin((1 - ratio) * theta) * a + np.sin(ratio * theta) * b) / np.sin(theta)
    return out


def _lines(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def _pairs(path: Path) -> list[tuple[float, str]]:
    pairs = []
    for line in _lines(path):
        stamp, name = line.split()[:2]
        pairs.append((float(stamp), name))
    return pairs
