"""Karartma: veri setlerinin karelerini bilerek karartır (docs/bilesenler/VERI_TESTI.md, "Karanlık ve az ışık").
Uçuşta çıkabilecek az ışığın Nested'i nereden bozduğunu uçmadan ölçmek için (sahibinin isteği, 2026-12-05).

Benzetme: odadaki lambayı kısmak. Işık doğrusal uzayda kısılır: kare sRGB'den doğrusal ışığa çevrilir, çarpılır, geri
çevrilir. Kameranın ve gözün eğrisi doğrusal değil; sRGB değerini yarıya indirmek ışığı yarıya indirmek değildir.

İki kip:
- karanlik: kamera pozlamayı değiştirmez; kare kararır.
- kazanc: kamera kazancı (ISO) artırıp parlaklığı geri getirir, Mini 3'ün kendi pozlaması gibi. Kare kararmaz ama
  karıncalanır: ışık azalınca sensöre düşen foton azalır, fotonun kendi rastgeleliği (Poisson) ve okuma gürültüsü öne
  çıkar; kazanç ikisini de büyütür. Yalnız aradaki fark eklenir: özgün karede olağan ışığın gürültüsü zaten var.
  Sensörün sayıları yaklaşık (FULL_WELL, READ_NOISE); video sıkıştırması ve renk süzgeci taklit edilmez."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from kasif.engine import Floats, Floats32, Image
from kasif.quality import Source

FACTORS = (1.0, 0.5, 0.25, 0.12, 0.06, 0.03)  # doğrusal ışıkta kat (sahibinin listesi; DURUM, "Sıradaki işler" 3)
MODES = ("karanlik", "kazanc")
FULL_WELL = 4000.0  # olağan ışıkta tam beyazın elektronu (yaklaşık; küçük sensör, video kipi)
READ_NOISE = 3.0  # okuma gürültüsü, elektron (yaklaşık)

Linear = npt.NDArray[np.float64]


def to_linear(image: Image) -> Linear:
    """sRGB (0–255) → doğrusal ışık (0–1), sRGB'nin kendi eğrisiyle."""
    value = image.astype(np.float64) / 255.0
    linear: Linear = np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)
    return linear


def to_srgb(linear: Linear) -> Image:
    """Doğrusal ışık → sRGB (0–255); 0–1 dışı kırpılır."""
    value = np.clip(linear, 0.0, 1.0)
    encoded = np.where(value <= 0.0031308, value * 12.92, 1.055 * value ** (1 / 2.4) - 0.055)
    return np.round(encoded * 255.0).astype(np.uint8)


def darken(image: Image, factor: float, mode: str, rng: np.random.Generator) -> Image:
    """Işığı factor katına indirir (0 < factor ≤ 1); factor 1'de kare değişmez."""
    if not 0 < factor <= 1:
        raise ValueError(f"kat 0 ile 1 arasında olmalı, gelen: {factor}")
    if mode not in MODES:
        raise ValueError(f"kip {MODES} içinden olmalı, gelen: {mode!r}")
    linear = to_linear(image)
    if mode == "karanlik":
        return to_srgb(linear * factor)
    # Kazançtan sonra (doğrusal ışık birimiyle) gürültünün varyansı: L / (W·k) + (r / (W·k))²; özgün karede k = 1'deki
    # kadarı zaten var, yalnız fark eklenir (Gauss yaklaşımı)
    extra = linear / FULL_WELL * (1 / factor - 1) + (READ_NOISE / FULL_WELL) ** 2 * (1 / factor**2 - 1)
    return to_srgb(linear + rng.standard_normal(linear.shape) * np.sqrt(extra))


@dataclass(frozen=True)
class Darkened:
    """Bir kaynağın (kasif.quality.Source) kareleri karartılmış hâli; gerçek değer ve telemetri aynı. Her karenin
    gürültüsü kendi tohumundan: aynı kare her okunuşta aynı."""

    inner: Source
    factor: float
    mode: str
    seed: int = 0

    def __len__(self) -> int:
        return len(self.inner)

    def image(self, index: int) -> Image:
        rng = np.random.default_rng([self.seed, index])
        return darken(self.inner.image(index), self.factor, self.mode, rng)

    def pose(self, index: int) -> Floats | None:
        return self.inner.pose(index)

    def depth_image(self, index: int) -> Floats32 | None:
        return self.inner.depth_image(index)

    def attitude(self, index: int) -> Floats | None:
        return self.inner.attitude(index)

    def height(self, index: int) -> float | None:
        return self.inner.height(index)

    def speed(self, index: int) -> float | None:
        return self.inner.speed(index)
