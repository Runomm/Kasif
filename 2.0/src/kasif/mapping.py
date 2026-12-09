"""Harita, Faz 4a: tek parça TSDF (karar 0005; docs/bilesenler/HARITA.md).

Benzetme: uzay küçük küplere bölünür (VOXEL_M). Her küp "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı"
diye bir sayı tutar. Her kare derinliğiyle oy verir: kameradan bakınca yüzeyin önündeki küpler artı, arkasındakiler
eksi oy alır. Birçok karenin oyu ortalanınca Nested'in tek tek ölçümlerindeki gürültü süzülür; yüzey, sayının artıdan
eksiye döndüğü yerdir. Yalnız yüzeyin yakınındaki küpler tutulur (kesme payı, TRUNCATION_VOXELS). Küpler 8 × 8 × 8'lik
bloklar hâlinde, yalnız görülen yerde açılır (seyrek bloklar): boş uzay için bellek harcanmaz.

Kütüphane: Open3D'nin VoxelBlockGrid'i, işlemcide (karar 0013): ekran kartı Nested'e kalır; kare başına ~2 ms.

Zincirden harita (Map.add): yerleştirilen her şüphesiz kare, ilk parçanın koordinatındaki yeriyle (joined) işlenir.
Şüpheli kare çizilmez (karar 0011); köprüsüz parçanın karesi yerini bilmediği için girmez. Parçanın ilk karesinin
penceresi yok: derinliği, çapa olarak girdiği ilk pencereden alınır.

Doğruluk (compare): haritanın yüzeyi gerçeğinkiyle iki yönde karşılaştırılır. Doğruluk: haritanın noktaları gerçeğe ne
kadar yakın (yanlış duvar var mı). Tamlık: gerçeğin noktaları haritaya ne kadar yakın (görülen yer haritada var mı).
Gerçek yüzey (reference): gerçek derinlikle (Kinect, lazer taraması, sentetik derinlik) ve gerçek yerlerle kurulan
haritadır; yalnız kameraların gördüğü yeri içerir."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import open3d as o3d

from kasif.chain import Placement
from kasif.engine import Floats, Floats32, Image

VOXEL_M = 0.04  # küpün kenarı
TRUNCATION_VOXELS = 4.0  # kesme payı: yüzeyin iki yanında bu kadar küp
MAX_DEPTH_M = 6.0  # bundan uzak derinlik haritaya girmez: Nested'in derinliği uzakta kaba
MIN_SEEN = 1  # yüzey çıkarılırken küpü en az bu kadar kare görmüş olmalı
NEAR_M = 0.05  # karşılaştırmada "yakın" sayılan uzaklık (kesinlik, tamlık oranı)
BLOCK = 8  # bloğun bir kenarındaki küp
BLOCKS = 20_000  # başlangıçta ayrılan blok yeri (gerekince büyür)
GRAY = 0.5  # renksiz karede küplerin rengi
CPU = o3d.core.Device("CPU:0")


class Map:
    """Tek parça TSDF haritası."""

    def __init__(
        self, voxel: float = VOXEL_M, truncation: float = TRUNCATION_VOXELS, max_depth: float = MAX_DEPTH_M
    ) -> None:
        self.voxel, self.truncation, self.max_depth = voxel, truncation, max_depth
        self._grid = o3d.t.geometry.VoxelBlockGrid(
            attr_names=("tsdf", "weight", "color"),
            attr_dtypes=(o3d.core.float32, o3d.core.float32, o3d.core.float32),
            attr_channels=((1), (1), (3)),
            voxel_size=voxel,
            block_resolution=BLOCK,
            block_count=BLOCKS,
            device=CPU,
        )
        self._waiting: dict[int, tuple[Floats, Image | None]] = {}  # parçanın ilk kareleri: kimlik → (yer, renk)
        self.frames = 0  # haritaya işlenen kare

    def integrate(self, depth: Floats32, intrinsics: Floats, pose: Floats, image: Image | None = None) -> None:
        """Bir karenin derinliğini haritaya işler. depth: (h, w), m, optik eksen boyunca; geçersiz yerde 0 ya da nan.
        intrinsics: 3 × 3, derinliğin boyunda. pose: kameradan haritaya. image: aynı karenin RGB'si (boyu farklıysa
        derinliğin boyuna küçültülür); yoksa gri."""
        h, w = depth.shape
        usable = np.isfinite(depth) & (depth > 0) & (depth <= self.max_depth)
        if not usable.any():
            return  # haritaya girecek piksel yok
        clean = np.where(usable, depth, 0).astype(np.float32)
        if image is None:
            color = np.full((h, w, 3), GRAY, np.float32)
        else:
            color = (cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA) / 255).astype(np.float32)
        depth_image = o3d.t.geometry.Image(o3d.core.Tensor(clean))
        color_image = o3d.t.geometry.Image(o3d.core.Tensor(np.ascontiguousarray(color)))
        k = o3d.core.Tensor(intrinsics, o3d.core.float64)
        extrinsic = o3d.core.Tensor(np.linalg.inv(pose), o3d.core.float64)  # haritadan kameraya
        blocks = self._grid.compute_unique_block_coordinates(
            depth_image, k, extrinsic, 1.0, self.max_depth, self.truncation
        )
        self._grid.integrate(blocks, depth_image, color_image, k, k, extrinsic, 1.0, self.max_depth, self.truncation)
        self.frames += 1

    def add(self, placement: Placement, image: Image | None = None) -> bool:
        """Zincirin yerleştirdiği kareyi haritaya işler; işlendiyse True. image: karenin RGB'si (renkli harita için)."""
        if placement.verdict == "şüpheli" or placement.joined is None:
            return False
        result = placement.result
        if result is None:  # parçanın ilk karesi: çapa olduğu ilk pencereyi bekler
            self._waiting[placement.id] = (placement.joined, image)
            return False
        for k, frame in enumerate(result.ids[:-1]):
            if frame in self._waiting:
                pose, picture = self._waiting.pop(frame)
                self.integrate(result.depth[k], result.intrinsics[k], pose, picture)
        self.integrate(result.depth[-1], result.intrinsics[-1], placement.joined, image)
        return True

    def mesh(self, seen: int = MIN_SEEN) -> o3d.geometry.TriangleMesh:
        """Haritanın yüzeyi, üçgen ağı olarak: en az seen karenin gördüğü küplerden (Open3D eşiği aşanı alır)."""
        if self.blocks == 0:
            return o3d.geometry.TriangleMesh()  # boş haritada Open3D hata verir
        grid = self._grid.extract_triangle_mesh(weight_threshold=seen - 0.5)
        mesh: o3d.geometry.TriangleMesh = grid.to_legacy()
        return mesh

    def points(self, seen: int = MIN_SEEN) -> Floats:
        """Yüzeyin noktaları (ağın köşeleri: küplerin kenarlarında işaretin döndüğü yerler), (N, 3)."""
        points: Floats = np.asarray(self.mesh(seen).vertices, dtype=np.float64)
        return points

    @property
    def blocks(self) -> int:
        """Açılmış blok sayısı (bellek: blok başına 8³ küp × 5 sayı × 4 bayt ≈ 10 KB)."""
        return int(self._grid.hashmap().size())


def compare(points: Floats, reference: Floats, near: float = NEAR_M) -> dict[str, float]:
    """Haritanın yüzeyini (points) gerçeğinkiyle (reference) karşılaştırır; ikisi aynı koordinatta, m. Sonuç:
    doğruluk (haritanın noktalarının gerçeğe uzaklığı; ortalama ve ortanca), kesinlik (near'den yakın olanların payı),
    tamlık (gerçeğin noktalarının haritaya uzaklığı), tamlık oranı ve F (kesinlik ile tamlık oranının harmonik
    ortalaması). Noktalardan biri boşsa ölçüler nan."""
    if len(points) == 0 or len(reference) == 0:
        nan = float("nan")
        return dict.fromkeys(("accuracy_m", "accuracy_median_m", "precision", "completion_m", "recall", "f"), nan)
    ours, truth = _cloud(points), _cloud(reference)
    to_truth = np.asarray(ours.compute_point_cloud_distance(truth))
    to_ours = np.asarray(truth.compute_point_cloud_distance(ours))
    precision, recall = float(np.mean(to_truth < near)), float(np.mean(to_ours < near))
    return {
        "accuracy_m": float(np.mean(to_truth)),
        "accuracy_median_m": float(np.median(to_truth)),
        "precision": precision,
        "completion_m": float(np.mean(to_ours)),
        "recall": recall,
        "f": 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0,
    }


def transformed(points: Floats, transform: Floats) -> Floats:
    """Noktalar (N, 3), 4 × 4'lük bir dönüşümle (ölçekli de olabilir: Umeyama'nın Sim3'ü)."""
    out: Floats = points @ transform[:3, :3].T + transform[:3, 3]
    return out


def scan_depth(points: Floats, intrinsics: Floats, pose: Floats, size: tuple[int, int]) -> Floats32:
    """Bir nokta bulutunun (dünyada) kameradan görünen derinliği: her piksele düşen en yakın nokta; nokta düşmeyen
    piksel 0. Lazer taramasından gerçek derinlik üretmek için (EuRoC). size: (genişlik, yükseklik); intrinsics o boyda;
    pose: kameradan dünyaya."""
    width, height = size
    camera = transformed(points, np.linalg.inv(pose))
    camera = camera[camera[:, 2] > 0.05]
    u = np.floor(camera[:, 0] / camera[:, 2] * intrinsics[0, 0] + intrinsics[0, 2]).astype(np.int64)
    v = np.floor(camera[:, 1] / camera[:, 2] * intrinsics[1, 1] + intrinsics[1, 2]).astype(np.int64)
    inside = (u >= 0) & (u < width) & (v >= 0) & (v < height)
    depth = np.full(width * height, np.inf)
    np.minimum.at(depth, v[inside] * width + u[inside], camera[inside, 2])
    out: Floats32 = np.where(np.isfinite(depth), depth, 0).reshape(height, width).astype(np.float32)
    return out


def moved(mesh: o3d.geometry.TriangleMesh, transform: Floats) -> o3d.geometry.TriangleMesh:
    """Ağın kopyası, köşeleri 4 × 4'lük (ölçekli olabilir) dönüşümle taşınmış."""
    copy = o3d.geometry.TriangleMesh(mesh)
    copy.vertices = o3d.utility.Vector3dVector(transformed(np.asarray(mesh.vertices), transform))
    return copy


def save(mesh: o3d.geometry.TriangleMesh, path: Path) -> None:
    """Ağı PLY olarak yazar (görüntüleyiciyle açmak için). Kendi kayıtlarımızın haritası depoya girmez (gizlilik)."""
    o3d.io.write_triangle_mesh(str(path), mesh)


def save_points(points: Floats, path: Path) -> None:
    """Nokta bulutunu PLY olarak yazar."""
    o3d.io.write_point_cloud(str(path), _cloud(points))


def _cloud(points: Floats) -> o3d.geometry.PointCloud:
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points, dtype=np.float64)))
