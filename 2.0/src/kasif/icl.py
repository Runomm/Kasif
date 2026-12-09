"""ICL-NUIM veri seti, oturma odası: bilgisayarla çizilmiş bir odanın kareleri, kusursuz derinliği ve gerçek yolu
(docs/bilesenler/VERI_TESTI.md). Haritanın doğruluğu için: derinlik gürültüsüz, gerçek yüzey bilinen.

Biçim (TUM'a yakın, "frei_png"; "A Benchmark for RGB-D Visual Odometry, 3D Reconstruction and SLAM", 2014):
- associations.txt: "k depth/k.png k rgb/k.png" satırları, k kare numarası; 640 × 480, 30 kare/s.
- Derinlik PNG, metrede 5000 (TUM'daki gibi).
- Gerçek yol livingRoomN.gt.freiburg: "k x y z qx qy qz qw"; k. satır k. karenin (k ≥ 1; 0. karenin yeri yok).
- Kamera: odak 481,2 ve 480, merkez 319,5 ve 239,5; bozulma yok.

Tuzak: veri setinin kendi kuralında y ekseni ters (belgesinde odağın biri eksi). Görüntüler olağan sırada saklandığı
için pozlar y ekseni çevrilerek (S · P · S, S = diag(1, −1, 1)) olağan kurala geçirilir. Doğrulama (2026-12-08): iki
karenin gerçek derinliği gerçek pozlarla birbirine izdüşünce ortanca fark 0,03–0,13 cm; çevrilmeden 39 cm'ye, satırlar
bir kare kaydırılınca 2,5 cm'ye kadar çıkıyor."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from kasif import euroc, tum
from kasif.engine import Floats

RATE = 30.0  # kare/s
INTRINSICS = ((481.2, 0.0, 319.5), (0.0, 480.0, 239.5), (0.0, 0.0, 1.0))
FLIP = np.diag([1.0, -1.0, 1.0])


def load(folder: Path) -> tum.Sequence:
    """Dizinin klasörünü (associations.txt ve *.gt.freiburg) okur."""
    rows = [line.split() for line in (folder / "associations.txt").read_text(encoding="utf-8").splitlines() if line]
    depth = [(int(k) / RATE, name) for k, name, _, _ in rows]
    rgb = [(int(k) / RATE, name) for _, _, k, name in rows]
    truth = np.array([_flipped(row) for row in np.loadtxt(next(folder.glob("*.gt.freiburg")), ndmin=2)])
    return tum.Sequence(folder, rgb, depth, truth, np.array(INTRINSICS))


def _flipped(row: Floats) -> list[float]:
    """Gerçek yolun bir satırı (k, x, y, z, qx, qy, qz, qw), y ekseni çevrilmiş, TUM biçiminde (zaman s, ...)."""
    rotation = FLIP @ tum.quaternion_matrix(row[4:8]) @ FLIP
    w, x, y, z = euroc.quaternion(rotation)
    return [row[0] / RATE, *(FLIP @ row[1:4]), x, y, z, w]
