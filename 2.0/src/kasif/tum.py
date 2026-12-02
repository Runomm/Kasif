"""TUM RGB-D veri seti: renkli kare, derinlik ve hareket yakalamayla ölçülmüş konum (docs/bilesenler/KALITE_TESTI.md).

Dosya biçimi (cvg.cit.tum.de, "file formats"):
- rgb.txt, depth.txt: "zaman dosya" satırları; # ile başlayan satır açıklamadır.
- groundtruth.txt: "zaman tx ty tz qx qy qz qw" (100 Hz); kameranın dünyadaki yeri ve yönü, yani kameradan dünyaya.
- Derinlik 16 bitlik PNG: değer / 5000 = metre, 0 = ölçüm yok. Derinlik renkli kareyle hizalanmış olarak veriliyor.

Freiburg 1 dizilerinin kamerası 640 × 480: fx 517,3, fy 516,5, cx 318,6, cy 255,3. Merceğin bozulması küçük ve yok
sayılır; bu, kamera bilgisi verilen denemede küçük bir hata payı bırakır."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from kasif.engine import Floats, Floats32, Image

FR1_INTRINSICS = np.array([[517.3, 0.0, 318.6], [0.0, 516.5, 255.3], [0.0, 0.0, 1.0]])
DEPTH_SCALE = 5000.0  # PNG değeri / 5000 = metre
DEPTH_MATCH_S = 0.02  # renkli kareye en yakın derinlik bundan uzaksa o karenin derinliği yok sayılır
TRUTH_GAP_S = 0.05  # gerçek konumda bundan uzun boşluk varsa arası kestirilmez


@dataclass(frozen=True)
class Sequence:
    """Bir TUM dizisi. Kareler zaman sırasında; index rgb listesindeki sıradır."""

    folder: Path
    rgb: list[tuple[float, str]]
    depth: list[tuple[float, str]]
    truth: Floats  # (M, 8): zaman, tx, ty, tz, qx, qy, qz, qw

    def time(self, index: int) -> float:
        return self.rgb[index][0]

    def image(self, index: int) -> Image:
        """index'inci renkli kare, RGB."""
        bgr = cv2.imread(str(self.folder / self.rgb[index][1]), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError(f"okunamadı: {self.rgb[index][1]}")
        return np.asarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), dtype=np.uint8)

    def depth_image(self, index: int) -> Floats32 | None:
        """index'inci renkli kareye en yakın derinlik, metre (0: ölçüm yok); yeterince yakını yoksa None."""
        times = np.array([t for t, _ in self.depth])
        nearest = int(np.argmin(np.abs(times - self.time(index))))
        if abs(times[nearest] - self.time(index)) > DEPTH_MATCH_S:
            return None
        raw = cv2.imread(str(self.folder / self.depth[nearest][1]), cv2.IMREAD_UNCHANGED)
        if raw is None:
            raise ValueError(f"okunamadı: {self.depth[nearest][1]}")
        depth: Floats32 = (raw.astype(np.float32) / DEPTH_SCALE).astype(np.float32)
        return depth

    def pose(self, index: int) -> Floats | None:
        """index'inci karenin anındaki gerçek poz (4 × 4, kameradan dünyaya): iki ölçüm arası doğrusal (yer) ve küresel
        (yön) kestirimle. Kare ölçümlerin dışında kalıyorsa ya da arada uzun boşluk varsa None."""
        return pose_at(self.truth, self.time(index))


def load(folder: Path) -> Sequence:
    """Bir dizinin klasörünü okur (arşiv önceden açılmış olmalı)."""
    truth = np.array([[float(v) for v in line.split()] for line in _lines(folder / "groundtruth.txt")])
    if truth.ndim != 2 or truth.shape[1] != 8:
        raise ValueError(f"{folder.name}: groundtruth.txt 8 sütunlu olmalı")
    return Sequence(folder, _pairs(folder / "rgb.txt"), _pairs(folder / "depth.txt"), truth)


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
