"""Doğal dokulu sahneler (docs/SIM_ISTASYONU.md, "Odalar"): çok odalı ev ve eşyalı büyük oda.

Sahneler kutulardan kurulur (zemin, tavan, duvar, bölme, eşya). Her yüzün doku koordinatı dünyadaki boyundandır
(kasif.sim.textures; ör. parkenin karosu 1,2 m): doku yüzeye gerilmez, komşu kutularda kesintisiz sürer. Tablo ve
kitaplığın ön yüzü gibi tek parça dokular yüzüne bir kez oturur. Eşyalar dolu kutudur (masanın altı da dolu): drone
için engel olarak yeterli.

Kapılar ve koridor 2 m: otopilot duvardan 0,8 m uzak durur (kasif.planner), daha dar geçitten geçemez.

Sahnenin koordinatı y yukarı, x doğu, z güney (kasif.sim.scene; kuzey = −z). Benzetme: maket ev; kartondan kutular,
üstüne gerçek boyda basılmış kâğıtlar."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import numpy.typing as npt

from kasif.sim import textures
from kasif.sim.scene import MeshScene

Floats = npt.NDArray[np.float64]
Image = npt.NDArray[np.uint8]
Box = tuple[float, float, float, float, float, float]  # x0, y0, z0, x1, y1, z1 (sahnede, m)

WALL_M = 0.12  # iç duvarın kalınlığı
SHELL_M = 0.2  # dış duvarın, zeminin ve tavanın kalınlığı (dışa doğru)
DOOR_M = 2.0  # kapının genişliği
FLAT_M = 0.01  # halı ve fayansın kalınlığı (zemindeki kaplama)
PICTURE_M = 0.02  # tablonun kalınlığı
FACES = (  # yüz: (dik eksen, işaret, doku koordinatının ekseni u ve v)
    (0, -1.0, 2, 1),
    (0, 1.0, 2, 1),
    (1, -1.0, 0, 2),
    (1, 1.0, 0, 2),
    (2, -1.0, 0, 1),
    (2, 1.0, 0, 1),
)


class Builder:
    """Kutuları tek ağda toplar: köşeler, üçgenler, üçgenlerin doku koordinatları ve malzemeleri; dokular adlarıyla."""

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)
        self._vertices: list[Floats] = []
        self._triangles: list[npt.NDArray[np.int64]] = []
        self._uvs: list[Floats] = []
        self._materials: list[int] = []
        self._textures: list[Image] = []
        self._tiles: list[tuple[float, float]] = []
        self._names: dict[str, int] = {}

    def material(self, name: str, make: Callable[[np.random.Generator], Image], tile_m: float) -> int:
        """Bir doku (adıyla bir kez üretilir) ve karosunun dünyadaki boyu."""
        if name not in self._names:
            self._names[name] = len(self._textures)
            self._textures.append(make(self.rng))
            self._tiles.append((tile_m, tile_m))
        return self._names[name]

    def box(self, bounds: Box, material: int, fit: bool = False) -> None:
        """Eksene hizalı kutu, altı yüzüyle. fit: doku her yüze bir kez oturur (tablo, kitaplık); yoksa dünyaya göre."""
        low, high = np.array(bounds[:3], np.float64), np.array(bounds[3:], np.float64)
        tile = self._tiles[material]
        for axis, sign, u, v in FACES:
            corner = np.where(np.arange(3) == axis, high if sign > 0 else low, low)
            quad = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                point = corner.copy()
                point[u] = high[u] if du else low[u]
                point[v] = high[v] if dv else low[v]
                quad.append(point)
            points = np.array(quad)
            if fit:
                span = np.maximum(high - low, 1e-6)
                uv = np.stack([(points[:, u] - low[u]) / span[u], (points[:, v] - low[v]) / span[v]], axis=1)
            else:
                uv = np.stack([points[:, u] / tile[0], points[:, v] / tile[1]], axis=1)
            start = sum(len(vertices) for vertices in self._vertices)
            self._vertices.append(points)
            self._triangles.append(np.array([[start, start + 1, start + 2], [start, start + 2, start + 3]]))
            self._uvs.append(np.stack([uv[[0, 1, 2]], uv[[0, 2, 3]]]))
            self._materials += [material, material]

    def wall(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        height: float,
        material: int,
        doors: tuple[tuple[float, float], ...] = (),
    ) -> None:
        """Yerden tavana duvar (x0..x1, z0..z1); doors: duvar boyunca kapıların (başlangıç, bitiş), m. Kapının üstü
        de açık (geçit): drone için kapı boşluğu yeterli."""
        along = 0 if x1 - x0 >= z1 - z0 else 2
        start, end = (x0, x1) if along == 0 else (z0, z1)
        edges = [start]
        for gap_start, gap_end in sorted(doors):
            edges += [gap_start, gap_end]
        edges.append(end)
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            if b - a <= 1e-6:
                continue
            if along == 0:
                self.box((a, 0.0, z0, b, height, z1), material)
            else:
                self.box((x0, 0.0, a, x1, height, b), material)

    def scene(self) -> MeshScene:
        return MeshScene(
            np.concatenate(self._vertices),
            np.concatenate(self._triangles),
            np.concatenate(self._uvs),
            np.array(self._materials, np.int64),
            list(self._textures),
        )


def _shell(build: Builder, width: float, depth: float, height: float, floor: int, wall: int, ceiling: int) -> None:
    """Odanın kabuğu: zemin, tavan ve dört dış duvar (iç yüzleri x ∈ ±width/2, z ∈ ±depth/2, y ∈ 0..height)."""
    x, z, s = width / 2, depth / 2, SHELL_M
    build.box((-x - s, -s, -z - s, x + s, 0.0, z + s), floor)
    build.box((-x - s, height, -z - s, x + s, height + s, z + s), ceiling)
    build.wall(-x - s, -z - s, x + s, -z, height, wall)  # kuzey
    build.wall(-x - s, z, x + s, z + s, height, wall)  # güney
    build.wall(-x - s, -z, -x, z, height, wall)  # batı
    build.wall(x, -z, x + s, z, height, wall)  # doğu


def house(seed: int = 3) -> MeshScene:
    """Doğal dokulu ev: 10 × 8 m, tavan 2,7 m. Ortada doğu-batı boyunca 2 m'lik koridor; kuzeyde yatak ve çalışma
    odası, güneyde salon ve mutfak (her biri 5 × 3 m), koridora 2 m'lik kapılarla açılır."""
    build = Builder(seed)
    height = 2.7
    parquet = build.material("parke", textures.parquet, 1.2)
    plaster = build.material("sıva", textures.plaster, 1.0)
    warm = build.material("sıva sıcak", lambda rng: textures.plaster(rng, (232, 214, 190)), 1.0)
    cool = build.material("sıva soğuk", lambda rng: textures.plaster(rng, (204, 214, 222)), 1.0)
    ceiling = build.material("tavan", lambda rng: textures.plaster(rng, (240, 238, 232)), 1.0)
    _shell(build, 10.0, 8.0, height, parquet, plaster, ceiling)
    half = WALL_M / 2
    north_doors, south_doors = ((-3.5, -1.5), (1.5, 3.5)), ((-3.5, -1.5), (1.5, 3.5))
    build.wall(-5.0, -1.0 - half, 5.0, -1.0 + half, height, warm, north_doors)  # koridorun kuzey duvarı
    build.wall(-5.0, 1.0 - half, 5.0, 1.0 + half, height, cool, south_doors)  # koridorun güney duvarı
    build.wall(-half, -4.0, half, -1.0 - half, height, warm)  # kuzey odaları arası
    build.wall(-half, 1.0 + half, half, 4.0, height, cool)  # güney odaları arası
    wood = build.material("ahşap", textures.wood, 0.8)
    dark = build.material("koyu ahşap", lambda rng: textures.wood(rng, (78, 52, 34)), 0.8)
    cloth = build.material("kumaş", textures.fabric, 0.4)
    green = build.material("yeşil kumaş", lambda rng: textures.fabric(rng, (70, 110, 78)), 0.4)
    rug = build.material("halı", textures.carpet, 0.8)
    tile = build.material("fayans", textures.tiles, 1.2)
    white = build.material("beyaz", lambda rng: textures.plaster(rng, (236, 236, 232)), 0.5)
    shelf = build.material("kitaplık", textures.books, 1.0)
    pictures = [build.material(f"tablo {k}", textures.painting, 1.0) for k in range(4)]
    # yatak odası (kuzeybatı)
    build.box((-4.6, 0.0, -3.95, -3.0, 0.55, -1.95), cloth)  # yatak
    build.box((-2.95, 0.0, -3.95, -2.5, 0.5, -3.55), dark)  # komodin
    build.box((-0.66, 0.0, -3.9, -0.06, 2.1, -2.1), wood)  # dolap
    build.box((-4.3, 1.2, -4.0, -3.3, 1.9, -4.0 + PICTURE_M), pictures[0], fit=True)
    # çalışma odası (kuzeydoğu)
    build.box((2.5, 0.0, -3.95, 3.9, 0.75, -3.25), dark)  # masa
    build.box((2.95, 0.0, -3.1, 3.45, 0.9, -2.6), green)  # sandalye
    build.box((4.6, 0.0, -3.6, 4.95, 1.9, -2.6), shelf, fit=True)  # kitaplık
    build.box((half, 1.1, -3.2, half + PICTURE_M, 1.8, -2.2), pictures[1], fit=True)
    # salon (güneybatı)
    build.box((-4.0, 0.0, 1.7, -1.6, FLAT_M, 3.3), rug)  # halı
    build.box((-4.0, 0.0, 3.05, -1.8, 0.85, 3.95), green)  # kanepe
    build.box((-3.4, 0.0, 2.0, -2.4, 0.45, 2.6), wood)  # sehpa
    build.box((-4.95, 0.0, 1.6, -4.5, 0.55, 3.2), dark)  # televizyon dolabı
    build.box((-3.0, 1.2, 4.0 - PICTURE_M, -2.0, 1.9, 4.0), pictures[2], fit=True)
    # mutfak (güneydoğu)
    build.box((half, 0.0, 1.0 + half, 4.95, FLAT_M, 3.95), tile)  # fayans
    build.box((1.5, 0.0, 3.35, 4.5, 0.9, 3.95), wood)  # tezgâh
    build.box((1.8, 0.0, 1.8, 3.0, 0.75, 2.6), dark)  # masa
    build.box((4.25, 0.0, 1.6, 4.95, 1.8, 2.3), white)  # buzdolabı
    # koridor
    build.box((-0.6, 1.2, -1.0 + half, 0.6, 1.8, -1.0 + half + PICTURE_M), pictures[3], fit=True)
    return build.scene()


def big_room(seed: int = 5) -> MeshScene:
    """Eşyalı büyük oda: 7 × 9 m (doğu × kuzey), tavan 3,3 m; sahibinin odasının yalnız boyu (gizlilik: yerleşim ve
    eşyalar uydurma). Ortada uçuşa açık bir alan; kenarlarda yatak, dolap, masa, kitaplık, kanepe, yemek masası."""
    build = Builder(seed)
    height = 3.3
    parquet = build.material("parke", lambda rng: textures.parquet(rng, (168, 124, 80)), 1.2)
    plaster = build.material("sıva", lambda rng: textures.plaster(rng, (222, 216, 200)), 1.0)
    ceiling = build.material("tavan", lambda rng: textures.plaster(rng, (240, 238, 232)), 1.0)
    _shell(build, 7.0, 9.0, height, parquet, plaster, ceiling)
    wood = build.material("ahşap", textures.wood, 0.8)
    dark = build.material("koyu ahşap", lambda rng: textures.wood(rng, (78, 52, 34)), 0.8)
    cloth = build.material("kumaş", textures.fabric, 0.4)
    beige = build.material("bej kumaş", lambda rng: textures.fabric(rng, (176, 160, 130)), 0.4)
    rug = build.material("halı", lambda rng: textures.carpet(rng, (60, 70, 110)), 0.8)
    shelf = build.material("kitaplık", textures.books, 1.0)
    leaf = build.material("bitki", lambda rng: textures.fabric(rng, (60, 120, 60)), 0.3)
    pictures = [build.material(f"tablo {k}", textures.painting, 1.0) for k in range(3)]
    build.box((-3.4, 0.0, -4.45, -1.8, 0.55, -2.45), cloth)  # yatak
    build.box((-1.75, 0.0, -4.45, -1.3, 0.5, -4.05), dark)  # komodin
    build.box((-3.45, 0.0, -1.6, -2.85, 2.2, 0.4), wood)  # dolap
    build.box((2.75, 0.0, -3.5, 3.45, 0.75, -1.9), dark)  # çalışma masası
    build.box((2.1, 0.0, -2.95, 2.6, 0.9, -2.45), beige)  # sandalye
    build.box((3.1, 0.0, -1.2, 3.45, 2.0, 0.0), shelf, fit=True)  # kitaplık
    build.box((-1.6, 0.0, 1.8, 1.6, 0.01, 3.4), rug)  # halı
    build.box((-1.2, 0.0, 3.55, 1.2, 0.85, 4.45), beige)  # kanepe
    build.box((-0.6, 0.0, 2.3, 0.6, 0.45, 2.9), wood)  # sehpa
    build.box((-3.1, 0.0, 1.6, -1.5, 0.75, 2.5), wood)  # yemek masası
    for z0, z1 in ((1.05, 1.5), (2.6, 3.05)):
        build.box((-2.6, 0.0, z0, -2.1, 0.9, z1), dark)  # sandalyeler
    build.box((2.2, 0.0, 3.95, 3.2, 1.0, 4.45), dark)  # dolap
    build.box((1.5, 0.0, 3.9, 1.8, 1.7, 4.2), beige)  # lambader
    build.box((2.9, 0.0, -4.4, 3.4, 1.2, -3.9), leaf)  # bitki
    build.box((-2.9, 1.3, -4.5, -1.9, 2.1, -4.5 + 0.02), pictures[0], fit=True)
    build.box((3.5 - 0.02, 1.3, 1.0, 3.5, 2.1, 2.2), pictures[1], fit=True)
    build.box((-0.5, 1.4, 4.5 - 0.02, 0.5, 2.1, 4.5), pictures[2], fit=True)
    return build.scene()
