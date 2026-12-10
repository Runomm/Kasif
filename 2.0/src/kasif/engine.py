"""Derinlik motorunun arayüzü (docs/bilesenler/MOTOR.md).

Motor, aynı uçuşun art arda anahtar karelerinden oluşan bir pencereyi alır. Her kare için derinliği, derinliğin
güvenini, kameranın iç parametrelerini ve pozunu verir. Pozlar pencerenin ilk karesinin kamerasına göredir: ilk karenin
pozu birim matristir.

Nested bu arayüzün bir gerçeklemesidir (kasif.nested); başka bir model de aynı arayüzle takılabilir (KALITE.md,
esneklik). Testler gerçek model yerine sahte motoru kullanır (kasif.fake_engine)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
import numpy.typing as npt

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]
Floats32 = npt.NDArray[np.float32]

WIDTH = 504  # işlenen genişlik: DA3'ün varsayılanı
PATCH = 14  # ViT yaması: işlenen boy 14'ün katı olmalı


@dataclass(frozen=True)
class Window:
    """Motora verilen pencere."""

    images: list[Image]  # RGB, (yükseklik, genişlik, 3); hepsi aynı boyda
    ids: list[int]  # karelerin kimliği (kayıttaki sırası gibi); motor geri verir, sahte motor sahneyi buradan bulur
    intrinsics: Floats | None = None  # 3×3, görüntünün kendi boyunda piksel; verilmezse motor kendisi bulur

    def __post_init__(self) -> None:
        if not self.images:
            raise ValueError("pencere boş")
        if len(self.ids) != len(self.images):
            raise ValueError(f"{len(self.images)} kareye {len(self.ids)} kimlik verildi")
        shape = self.images[0].shape
        if len(shape) != 3 or shape[2] != 3:
            raise ValueError(f"kare RGB (yükseklik, genişlik, 3) olmalı, gelen: {shape}")
        for image in self.images:
            if image.shape != shape or image.dtype != np.uint8:
                raise ValueError("kareler aynı boyda ve uint8 olmalı")
        if self.intrinsics is not None and self.intrinsics.shape != (3, 3):
            raise ValueError(f"kamera bilgisi 3×3 olmalı, gelen: {self.intrinsics.shape}")


@dataclass(frozen=True)
class Result:
    """Motorun pencere için verdiği sonuç. Görüntü dizileri işlenen boydadır (size)."""

    ids: list[int]
    depth: Floats32  # (N, h, w), metre; kameradan yüzeye, optik eksen boyunca
    confidence: Floats32  # (N, h, w); büyüdükçe daha güvenilir (birimsiz, yalnız karşılaştırmak için)
    intrinsics: Floats  # (N, 3, 3), işlenen boyda piksel
    poses: Floats  # (N, 4, 4): kameradan pencere koordinatına (ilk karenin kamerası), metre
    size: tuple[int, int]  # işlenen boy: (genişlik, yükseklik)
    scale: float  # motorun metrik ölçek çarpanı (bilgi için; sahte motorda 1)
    seconds: float  # pencerenin hesap süresi, ön ve son işleme dahil
    peak_gb: float  # pencere sırasında ayrılan en yüksek ekran kartı belleği
    fingerprints: Floats32 | None = None  # (N, D): karelerin parmak izi, birim uzunlukta (yer tanıma; kasif.loop)


class Engine(Protocol):
    """Derinlik motoru."""

    def run(self, window: Window) -> Result:
        """Bir pencereyi işler."""
        ...

    def close(self) -> None:
        """Kaynakları bırakır (ör. ekran kartı belleği)."""
        ...


def processed_size(width: int, height: int, target: int = WIDTH) -> tuple[int, int]:
    """İşlenen boy (genişlik, yükseklik): genişlik target; yükseklik en-boy oranını koruyan, 14'ün en yakın katı."""
    rows = max(PATCH, round(height * target / width / PATCH) * PATCH)
    return target, rows


def scale_intrinsics(intrinsics: Floats, source: tuple[int, int], target: tuple[int, int]) -> Floats:
    """Görüntünün kendi boyundaki 3×3 kamera bilgisini işlenen boya çevirir; boylar (genişlik, yükseklik)."""
    sx, sy = target[0] / source[0], target[1] / source[1]
    scaled: Floats = np.diag([sx, sy, 1.0]) @ intrinsics
    return scaled


def relative(poses: Floats) -> Floats:
    """Kameradan dünyaya pozları (N, 4, 4) ilk karenin kamerasına göre yazar: P0⁻¹ · Pi."""
    first = np.linalg.inv(poses[0])
    out: Floats = np.einsum("ij,njk->nik", first, poses)
    return out
