"""Sahne (docs/bilesenler/SIMULASYON.md): dronun kamerasından görüntü ve derinlik; ToF ve çarpışma için ışın sorguları.

Dünya kuzey-doğu-aşağı (KDA). Sahne dosyaları y yukarı tutulur (OBJ, ICL-NUIM): kuzey = −z, doğu = x, aşağı = −y
(TO_NED).

Çizim ışın izlemeyle, işlemcide (Open3D RaycastingScene): her piksel için kameradan bir ışın atılır; çarptığı üçgenin
doku koordinatından renk okunur (en yakın doku pikseli). Derinlik ışının boyundan gelir, tam doğrudur. Işık dokulara
pişmiş sayılır (ICL-NUIM'deki gibi), gölgelendirme yok. Open3D'nin ekran kartı çizicisi (Filament) bu bilgisayarda
çizimlerin yaklaşık yarısında tamamen siyah kare döndürdü (2026-12-14); ışın izleme kararlı ve testlerde de çalışır.
Bütün dokular tek bir dizide (atlas) durur: renk tek bir dizi okumasıyla bulunur."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np
import numpy.typing as npt
import open3d as o3d

Floats = npt.NDArray[np.float64]
Floats32 = npt.NDArray[np.float32]
Image = npt.NDArray[np.uint8]
Ints = npt.NDArray[np.int64]

TO_NED = np.array([[0.0, 0.0, -1.0], [1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])  # sahne (y yukarı) → KDA
DOWN = TO_NED.T @ np.array([0.0, 0.0, 1.0])  # KDA'nın aşağısı, sahnede
GRAY = 128  # dokusu olmayan yüzeyin rengi
EXPOSURE = 115.0  # dış mekânda karenin ortalama parlaklığı buna getirilir (0–255)
GROUND_M, GROUND_TILE_M = 2000.0, 2.0  # dış mekânda taramanın bittiği yerden ufka süren zemin ve deseninin boyu
SKY = np.array([205, 228, 248], np.uint8)  # odanın dışı, ufkun üstü: ICL-NUIM'in pencerelerindeki açık mavi gök
BRICK, MORTAR = np.array([150, 72, 56], np.uint8), np.array([200, 192, 182], np.uint8)  # ufkun altı: tuğla duvar
BRICK_ROWS, BRICK_COLUMNS = 40.0, 20.0  # radyan başına tuğla sırası (yükseliş) ve tuğla (yön)


class View(Protocol):
    """Sanal köprünün sahneden istedikleri (testlerde sahte bir sahne de verilebilir)."""

    def view(self, pose: Floats, intrinsics: Floats, size: tuple[int, int]) -> tuple[Image, Floats32]:
        """Kameranın gördüğü: RGB ve derinlik (optik eksen boyunca, m; görülmeyen yerde 0). pose: kameradan dünyaya
        (KDA), kamera eksenleri OpenCV'deki gibi (x sağ, y aşağı, z ileri)."""
        ...

    def below(self, position: Floats) -> float | None:
        """Noktanın altındaki ilk yüzeye uzaklık, m; yüzey yoksa None."""
        ...

    def clearance(self, position: Floats) -> float:
        """Noktanın en yakın yüzeye uzaklığı, m (çarpışma denetimi)."""
        ...


class MeshScene:
    """Üçgen ağından sahne. vertices: (n, 3) sahnenin koordinatında; triangles: (m, 3); uvs: (m, 3, 2) üçgenlerin köşe
    doku koordinatları; materials: (m,) üçgenin malzemesi; textures: malzemenin dokusu (h, w, 3), yoksa None."""

    def __init__(
        self,
        vertices: Floats,
        triangles: Ints,
        uvs: Floats,
        materials: Ints,
        textures: list[Image | None],
        outdoor: bool = False,
    ) -> None:
        corners = np.asarray(vertices, np.float64) @ TO_NED.T
        self.bounds = (corners.min(axis=0), corners.max(axis=0))  # sahnenin köşeleri, KDA (görselleştirme)
        self.corners, self.triangles = corners, np.asarray(triangles, np.int64)  # ağ, KDA (üç boyutlu çizim)
        mesh = o3d.t.geometry.TriangleMesh()
        mesh.vertex.positions = o3d.core.Tensor(np.asarray(vertices, np.float32))
        mesh.triangle.indices = o3d.core.Tensor(np.asarray(triangles, np.int32))
        self._rays = o3d.t.geometry.RaycastingScene()
        self._rays.add_triangles(mesh)
        self._uvs = np.asarray(uvs, np.float32)
        self._materials = np.asarray(materials, np.int64)
        blank = np.full((1, 1, 3), GRAY, np.uint8)
        pieces = [blank if t is None else np.ascontiguousarray(t[..., :3]) for t in textures]
        self._widths = np.array([p.shape[1] for p in pieces], np.int64)
        self._heights = np.array([p.shape[0] for p in pieces], np.int64)
        self._offsets = np.concatenate([[0], np.cumsum(self._widths * self._heights)[:-1]]).astype(np.int64)
        self._atlas = np.concatenate([p.reshape(-1, 3) for p in pieces])
        self._outdoor = outdoor  # sahnenin dışı hep gök; doku yumuşak okunur (pikseli 3–10 cm: kareli durmasın)
        self._camera: tuple[bytes, tuple[int, int], Floats] | None = None  # (kamera, boy, piksellerin ışınları)

    @classmethod
    def load(
        cls,
        path: Path,
        z_up: bool = False,
        scale: float = 1.0,
        ground: tuple[int, int, int] | None = None,
        below: float = 0.0,
    ) -> MeshScene:
        """OBJ (MTL ve PNG dokularıyla) ya da glTF (GLB). z_up: dosyanın yukarısı y değil z (Habitat'ın taramaları).
        scale: dosyanın biriminden metreye (metre değilse). ground (RGB): dış mekân; taramanın en alçak yerinin below
        metre üstünden ufka dek düz zemin (taramanın bittiği yerde uçurum görünmesin), dokular yumuşak okunur."""
        model = o3d.io.read_triangle_model(str(path))
        parts = [(info.mesh, info.material_idx) for info in model.meshes]
        textures = []
        for material in model.materials:
            image = material.albedo_img
            pixels = None if image is None else np.asarray(image)
            textures.append(pixels if pixels is not None and pixels.ndim == 3 and pixels.size else None)
        vertices, triangles, uvs, materials = _merge(parts)
        if z_up:
            vertices = vertices[:, [0, 2, 1]] * np.array([1.0, 1.0, -1.0])  # (x, y, z) → (x, z, −y)
        vertices = vertices * scale
        if ground is None:
            return cls(vertices, triangles, uvs, materials, textures)
        middle, first = (vertices.min(axis=0) + vertices.max(axis=0)) / 2.0, len(vertices)
        corners = np.array([[-1.0, 0.0, -1.0], [-1.0, 0.0, 1.0], [1.0, 0.0, 1.0], [1.0, 0.0, -1.0]]) * GROUND_M
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        plane = corners + np.array([middle[0], vertices[:, 1].min() + below, middle[2]])
        paint = (0.7 * np.array(ground) + 0.3 * _pattern(np.random.default_rng(0), ground)).astype(np.uint8)
        out = cls(
            np.vstack([vertices, plane]),
            np.vstack([triangles, faces + first]),
            np.concatenate([uvs, corners[faces][:, :, [0, 2]] / GROUND_TILE_M]),
            np.append(materials, [len(textures)] * 2),
            [*textures, paint],
            outdoor=True,
        )
        low, high = (edge(vertices @ TO_NED.T, axis=0) for edge in (np.min, np.max))
        out.bounds = low, high  # plan yalnız taranan yeri çizsin
        return out

    @classmethod
    def box(
        cls,
        width: float = 4.0,
        depth: float = 5.0,
        height: float = 2.6,
        boxes: tuple[tuple[float, float, float, float, float], ...] = (),
        seed: int = 0,
    ) -> MeshScene:
        """Kutu oda, yalnız testlerin düzeneği: boyu kesin bilindiği için uzaklık, çarpma ve kalkış denetimi santimine
        kadar sınanır. Haritalamayı ölçmez: Nested boyalı düz duvarı yanlış uzaklıkta görür (istasyonda yok; sahibinin
        kararı, 2026-12-18). Zemin y = 0'da, ortası x = z = 0'da; yüzeyler rastgele desenli. boxes: içindeki kutular,
        her biri (x, z, genişlik, derinlik, yükseklik), sahnenin koordinatında."""
        room = o3d.geometry.TriangleMesh.create_box(width, height, depth, create_uv_map=True)
        room.translate((-width / 2, 0.0, -depth / 2))
        parts = [(room, 0)]
        for x, z, w, d, h in boxes:
            item = o3d.geometry.TriangleMesh.create_box(w, h, d, create_uv_map=True)
            item.translate((x - w / 2, 0.0, z - d / 2))
            parts.append((item, 1))
        rng = np.random.default_rng(seed)
        textures: list[Image | None] = [_pattern(rng, (200, 170, 140)), _pattern(rng, (90, 120, 160))]
        return cls(*_merge(parts), textures)

    def view(self, pose: Floats, intrinsics: Floats, size: tuple[int, int]) -> tuple[Image, Floats32]:
        rays = self._pixel_rays(intrinsics, size)
        rotation = TO_NED.T @ pose[:3, :3]  # kameradan sahneye
        origin = (TO_NED.T @ pose[:3, 3]).astype(np.float32)
        directions = (rays @ rotation.T).astype(np.float32)
        casting = np.concatenate([np.broadcast_to(origin, directions.shape), directions], axis=1)
        hit = self._rays.cast_rays(o3d.core.Tensor(np.ascontiguousarray(casting)))
        t = hit["t_hit"].numpy()
        seen = np.isfinite(t)
        color = np.zeros((len(t), 3), np.uint8)
        primitive = hit["primitive_ids"].numpy()[seen].astype(np.int64)
        weights = hit["primitive_uvs"].numpy()[seen]
        corners = self._uvs[primitive]
        uv = (1.0 - weights[:, :1] - weights[:, 1:]) * corners[:, 0] + weights[:, :1] * corners[:, 1]
        uv += weights[:, 1:] * corners[:, 2]
        material = self._materials[primitive]
        w, h = self._widths[material], self._heights[material]
        across, down = np.mod(uv[:, 0], 1.0) * w, (1.0 - np.mod(uv[:, 1], 1.0)) * h  # OBJ'de doku altta başlar
        if self._outdoor:
            color[seen] = self._blend(across - 0.5, down - 0.5, w, h, self._offsets[material])
        else:
            x, y = np.minimum(across.astype(np.int64), w - 1), np.minimum(down.astype(np.int64), h - 1)
            color[seen] = self._atlas[self._offsets[material] + y * w + x]
        color[~seen] = SKY if self._outdoor else _outside(directions[~seen])
        if self._outdoor:  # kameranın pozlaması: gölgedeki ev karanlık kare sayılmasın
            gain = min(2.5, max(0.7, EXPOSURE / max(float(color.mean()), 1.0)))
            color = np.clip(color * gain, 0, 255).astype(np.uint8)
        depth = np.where(seen, t, 0.0).astype(np.float32)  # ışının kamerada z bileşeni 1: boyu derinliktir
        return color.reshape(size[1], size[0], 3), depth.reshape(size[1], size[0])

    def _blend(self, x: Floats, y: Floats, w: Ints, h: Ints, offset: Ints) -> Floats:
        """Dokunun (x, y) pikselindeki rengi: dört komşu pikselin uzaklıkla ağırlıklı ortalaması."""
        left, top = np.floor(x), np.floor(y)
        share_x, share_y = (x - left)[:, None], (y - top)[:, None]
        out = np.zeros((len(x), 3))
        for dx, wx in ((0, 1.0 - share_x), (1, share_x)):
            for dy, wy in ((0, 1.0 - share_y), (1, share_y)):
                column, row = (np.clip(a, 0, b - 1).astype(np.int64) for a, b in ((left + dx, w), (top + dy, h)))
                out += wx * wy * self._atlas[offset + row * w + column]
        return out

    def below(self, position: Floats) -> float | None:
        origin = TO_NED.T @ np.asarray(position, np.float64)
        rays = o3d.core.Tensor(np.concatenate([origin, DOWN])[None, :].astype(np.float32))
        hit = float(self._rays.cast_rays(rays)["t_hit"].numpy()[0])
        return hit if np.isfinite(hit) else None

    def clearance(self, position: Floats) -> float:
        return float(self.distance(np.asarray(position, np.float64)[None, :])[0])

    def cast(self, origins: Floats, directions: Floats) -> Floats:
        """Işınların ilk yüzeye uzaklığı, m (çarpmayanınki sonsuz). origins ve directions KDA, (n, 3); yönler birim
        (odaların planı ve kalkış noktasının denetimi, kasif.sim.rooms)."""
        inside = np.concatenate(
            [np.asarray(origins, np.float64) @ TO_NED, np.asarray(directions, np.float64) @ TO_NED], axis=1
        )  # KDA → sahne (TO_NED dikgen)
        hit = self._rays.cast_rays(o3d.core.Tensor(np.ascontiguousarray(inside, np.float32)))
        return np.asarray(hit["t_hit"].numpy(), np.float64)

    def distance(self, points: Floats) -> Floats:
        """Noktaların (KDA, (n, 3)) en yakın yüzeye uzaklığı, m (çarpışma ve haritanın doğruluğu)."""
        inside = (np.asarray(points, np.float64) @ TO_NED).astype(np.float32)  # KDA → sahne (TO_NED dikgen)
        return np.asarray(self._rays.compute_distance(o3d.core.Tensor(inside)).numpy(), np.float64)

    def _pixel_rays(self, intrinsics: Floats, size: tuple[int, int]) -> Floats:
        """Piksellerin kameradaki ışınları (z = 1), kamera ve boy değişmedikçe bir kez hesaplanır."""
        key = np.asarray(intrinsics, np.float64).tobytes()
        if self._camera is None or self._camera[0] != key or self._camera[1] != size:
            u, v = np.meshgrid(np.arange(size[0]) + 0.5, np.arange(size[1]) + 0.5)
            x = (u - intrinsics[0, 2]) / intrinsics[0, 0]
            y = (v - intrinsics[1, 2]) / intrinsics[1, 1]
            self._camera = (key, size, np.stack([x, y, np.ones_like(x)], axis=-1).reshape(-1, 3))
        return self._camera[2]


def _outside(directions: Floats) -> Image:
    """Odanın dışı (ışın hiçbir yüzeye çarpmadı; derinlik yok): ICL-NUIM'in görüntülerindeki gibi ufkun üstünde açık
    mavi gök, altında tuğla duvar. Dışarısı siyah çizilirken pencereye bakan bakışlarda zincir koptu (2026-12-14)."""
    unit = directions / np.linalg.norm(directions, axis=1, keepdims=True)
    rise = np.arcsin(np.clip(unit[:, 1], -1.0, 1.0))  # sahnede y yukarı
    row = rise * BRICK_ROWS
    column = np.arctan2(unit[:, 0], -unit[:, 2]) * BRICK_COLUMNS + 0.5 * (np.floor(row) % 2)  # sıralar şaşırtmalı
    mortar = (row % 1.0 < 0.15) | (column % 1.0 < 0.08)
    out = np.where(mortar[:, None], MORTAR, BRICK)
    out[rise > 0.0] = SKY
    return out.astype(np.uint8)


def _merge(parts: list[tuple[o3d.geometry.TriangleMesh, int]]) -> tuple[Floats, Ints, Floats, Ints]:
    """Parçaları tek ağda birleştirir: köşeler, üçgenler, üçgenlerin doku koordinatları ve malzemeleri."""
    vertices, triangles, uvs, materials, offset = [], [], [], [], 0
    for mesh, material in parts:
        points, faces = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
        vertices.append(points)
        triangles.append(faces + offset)
        offset += len(points)
        corners = np.asarray(mesh.triangle_uvs)
        uvs.append(corners.reshape(-1, 3, 2) if len(corners) == 3 * len(faces) else np.zeros((len(faces), 3, 2)))
        materials.append(np.full(len(faces), material, np.int64))
    return np.concatenate(vertices), np.concatenate(triangles), np.concatenate(uvs), np.concatenate(materials)


def _pattern(rng: np.random.Generator, base: tuple[int, int, int], size: int = 256) -> Image:
    """Rastgele lekeli desen: düz renk Nested'e ve kare seçiciye tutunacak bir şey vermez."""
    blocks = rng.normal(0.0, 30.0, (size // 16, size // 16, 1))
    fine = rng.normal(0.0, 12.0, (size, size, 1))
    shade = np.kron(blocks, np.ones((16, 16, 1))) + fine
    return np.clip(np.array(base, np.float64) + shade, 0, 255).astype(np.uint8)
