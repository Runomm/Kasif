"""Programla üretilen doğal dokular (docs/SIM_ISTASYONU.md, "Odalar"): indirme yok, her çalıştırmada aynı (tohumlu).

Ahşap parke, sıvalı duvar, halı, kumaş, ahşap mobilya, fayans, kitaplık sırtları ve tablo. Her doku kenarları uyuşan
(tekrar eden) bir karodur; sahnede dünyaya göre ölçeklenir (kasif.sim.homes: dokunun dünyadaki boyu, ör. parkenin
karosu 1,2 m). Kutu odadaki gibi yüzeye gerilmez: 9 m'lik duvarda da tahtalar ve sıvanın lekeleri gerçek boyundadır.

Benzetme: duvar kâğıdı; rulo aynı deseni tekrar eder, desenin boyu odanın boyuna göre değişmez.

Dokular RGB (sahne RGB çizer), 0–255."""

from __future__ import annotations

import itertools

import numpy as np
import numpy.typing as npt

Image = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]
Color = tuple[int, int, int]


def noise(rng: np.random.Generator, size: int, scale: int) -> Floats:
    """Yumuşak, kenarları uyuşan gürültü (size × size, ortalama 0, sapma ~1): scale pikselde bir rastgele değer, araları
    kosinüsle yumuşatılır. Küçük scale ince, büyük scale iri leke."""
    cells = max(1, size // scale)
    grid = rng.normal(0.0, 1.0, (cells, cells))
    position = np.arange(size) * cells / size
    low = np.floor(position).astype(np.int64)
    share = (1.0 - np.cos(np.pi * (position - low))) / 2.0
    high = (low + 1) % cells  # kenarlar uyuşur: son hücre ilkine bağlanır
    rows = grid[low] * (1.0 - share)[:, None] + grid[high] * share[:, None]
    out: Floats = rows[:, low] * (1.0 - share)[None, :] + rows[:, high] * share[None, :]
    return out / max(float(out.std()), 1e-6)


def _finish(rgb: Floats) -> Image:
    return np.clip(np.round(rgb), 0, 255).astype(np.uint8)


def plaster(rng: np.random.Generator, tint: Color = (226, 220, 208), size: int = 256) -> Image:
    """Sıvalı, boyalı duvar: açık renk, iri ve soluk lekeler, ince pürüz (gerçek duvar gibi az doku)."""
    shade = 9.0 * noise(rng, size, 64) + 5.0 * noise(rng, size, 16) + 3.0 * rng.normal(0.0, 1.0, (size, size))
    return _finish(np.array(tint, np.float64) + shade[..., None])


def parquet(rng: np.random.Generator, base: Color = (156, 108, 66), size: int = 512, rows: int = 8) -> Image:
    """Ahşap parke: rows sıra tahta; her tahtanın boyu, rengi ve damarı farklı; aralarında koyu derz."""
    height = size // rows
    out = np.zeros((size, size, 3))
    y = np.arange(height)[:, None]
    for row in range(rows):
        band = np.zeros((height, size, 3))
        cuts = [0]
        while cuts[-1] < size:
            cuts.append(min(size, cuts[-1] + int(rng.uniform(0.3, 0.75) * size)))
        for start, end in itertools.pairwise(cuts):
            tone = np.array(base, np.float64) * rng.uniform(0.82, 1.15) + rng.normal(0.0, 6.0, 3)
            x = np.arange(end - start)[None, :]
            wave = 0.25 * noise(rng, 64, 16)[0, :] if end - start > 0 else np.zeros(1)
            bend = np.interp(np.linspace(0, 63, end - start), np.arange(64), wave)[None, :]
            grain = np.sin(2.0 * np.pi * (y / rng.uniform(3.0, 6.0) + bend * 3.0 + x * 0.002))
            band[:, start:end] = tone + (14.0 * grain)[..., None]
            band[:, max(start - 1, 0) : start + 1] *= 0.55  # uç derzi
        band[:1] *= 0.5  # uzun derz
        band[-1:] *= 0.5
        out[row * height : (row + 1) * height] = np.roll(band, int(rng.integers(size)), axis=1)
    out += 4.0 * rng.normal(0.0, 1.0, (size, size))[..., None]
    return _finish(out)


def carpet(rng: np.random.Generator, base: Color = (122, 52, 48), size: int = 256) -> Image:
    """Halı: sık dokuma (ince yüksek gürültü), iri desen ve kenara yakın bir şerit."""
    weave = 10.0 * rng.normal(0.0, 1.0, (size, size)) + 18.0 * noise(rng, size, 32)
    y, x = np.mgrid[0:size, 0:size]
    motif = 22.0 * (np.sin(2.0 * np.pi * x / 64.0) * np.sin(2.0 * np.pi * y / 64.0) > 0.35)
    stripe = 30.0 * ((np.minimum(y, size - 1 - y) % 64) < 6)
    return _finish(np.array(base, np.float64) + (weave + motif - stripe)[..., None])


def fabric(rng: np.random.Generator, base: Color = (84, 98, 118), size: int = 256) -> Image:
    """Kumaş (koltuk, yatak): çapraz dokuma ve yumuşak kırışıklar."""
    y, x = np.mgrid[0:size, 0:size]
    weave = 7.0 * np.sign(np.sin(np.pi * x / 2.0) * np.sin(np.pi * y / 2.0))
    folds = 16.0 * noise(rng, size, 64) + 6.0 * rng.normal(0.0, 1.0, (size, size))
    return _finish(np.array(base, np.float64) + (weave + folds)[..., None])


def wood(rng: np.random.Generator, base: Color = (120, 80, 48), size: int = 256) -> Image:
    """Ahşap mobilya: uzun damarlar, düğüm benzeri koyu lekeler."""
    y = np.mgrid[0:size, 0:size][0]
    bend = 6.0 * noise(rng, size, 64)
    grain = 18.0 * np.sin(2.0 * np.pi * (y + bend) / rng.uniform(9.0, 14.0))
    knots = -25.0 * np.clip(noise(rng, size, 48) - 1.6, 0.0, None)
    return _finish(np.array(base, np.float64) + (grain + knots + 4.0 * rng.normal(0.0, 1.0, (size, size)))[..., None])


def tiles(rng: np.random.Generator, base: Color = (214, 210, 200), size: int = 256, count: int = 4) -> Image:
    """Fayans: count × count karo, her biri biraz farklı tonda, aralarında koyu derz."""
    step = size // count
    out = np.zeros((size, size, 3))
    for row in range(count):
        for column in range(count):
            tone = np.array(base, np.float64) + rng.normal(0.0, 7.0) + rng.normal(0.0, 3.0, 3)
            out[row * step : (row + 1) * step, column * step : (column + 1) * step] = tone
    out += (5.0 * noise(rng, size, 32))[..., None]
    grout = np.zeros((size, size), bool)
    grout[np.arange(size) % step < 3, :] = True
    grout[:, np.arange(size) % step < 3] = True
    out[grout] = np.array([120.0, 116.0, 108.0])
    return _finish(out)


def books(rng: np.random.Generator, size: int = 256, shelves: int = 4) -> Image:
    """Kitaplık: rafların arasında farklı renk ve kalınlıkta kitap sırtları (zincirin tutunacağı çok kenar)."""
    out = np.full((size, size, 3), 70.0)
    height = size // shelves
    palette = np.array([[150, 40, 40], [40, 80, 140], [200, 170, 60], [60, 120, 70], [230, 225, 210], [90, 60, 120]])
    for shelf in range(shelves):
        x = 0
        top = shelf * height + 6
        while x < size:
            width = int(rng.integers(6, 18))
            color = palette[int(rng.integers(len(palette)))] * rng.uniform(0.7, 1.1)
            lift = int(rng.integers(0, height // 4))
            out[top + lift : (shelf + 1) * height - 4, x : x + width - 1] = color
            x += width
        out[(shelf + 1) * height - 4 : (shelf + 1) * height] = (110, 80, 50)  # raf tahtası
    return _finish(out)


def painting(rng: np.random.Generator, size: int = 256) -> Image:
    """Duvardaki tablo: soyut, renkli lekeler ve koyu çerçeve."""
    hue = rng.uniform(0.0, 1.0, 3)
    layers = [noise(rng, size, scale) for scale in (64, 32, 16)]
    rgb = 128.0 + 60.0 * np.stack(
        [layers[0] * np.cos(6.28 * hue[k]) + layers[1] * np.sin(6.28 * hue[k]) + 0.5 * layers[2] for k in range(3)],
        axis=-1,
    )
    rgb[:12], rgb[-12:], rgb[:, :12], rgb[:, -12:] = 40.0, 40.0, 40.0, 40.0
    return _finish(rgb)
