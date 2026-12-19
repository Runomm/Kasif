"""Harita, Faz 4: tek parça TSDF (4a), boş ve bilinmeyen alan (4b), engel mesafesi (4c) (karar 0005;
docs/bilesenler/HARITA.md).

Benzetme: uzay küçük küplere bölünür (VOXEL_M). Her küp "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı"
diye bir sayı tutar. Her kare derinliğiyle oy verir: kameradan bakınca yüzeyin önündeki küpler artı, arkasındakiler
eksi oy alır. Birçok karenin oyu ortalanınca Nested'in tek tek ölçümlerindeki gürültü süzülür; yüzey, sayının artıdan
eksiye döndüğü yerdir. Yalnız yüzeyin yakınındaki küpler tutulur (kesme payı, TRUNCATION_VOXELS). Küpler 8 × 8 × 8'lik
bloklar hâlinde, yalnız görülen yerde açılır (seyrek bloklar): boş uzay için bellek harcanmaz.

Kütüphane: Open3D'nin VoxelBlockGrid'i, işlemcide (karar 0013): ekran kartı Nested'e kalır; kare başına yalnız yüzeyle
~2 ms, boşlukla (4b) ~50 ms.

Zincirden harita (Map.add): yerleştirilen her şüphesiz kare, ilk parçanın koordinatındaki yeriyle (joined) işlenir.
Şüpheli kare çizilmez (karar 0011); köprüsüz parçanın karesi yerini bilmediği için girmez. Parçanın ilk karesinin
penceresi yok: derinliği, çapa olarak girdiği ilk pencereden alınır.

Doğruluk (compare): haritanın yüzeyi gerçeğinkiyle iki yönde karşılaştırılır. Doğruluk: haritanın noktaları gerçeğe ne
kadar yakın (yanlış duvar var mı). Tamlık: gerçeğin noktaları haritaya ne kadar yakın (görülen yer haritada var mı).
Gerçek yüzey (reference): gerçek derinlikle (Kinect, lazer taraması, sentetik derinlik) ve gerçek yerlerle kurulan
haritadır; yalnız kameraların gördüğü yeri içerir.

Boş ve bilinmeyen (4b; state): her karenin ışınları boyunca da blok açılır, kameradan yüzeye kadar geçilen küpler boş
oy alır. Benzetme: el feneriyle karanlık bir odaya bakmak; ışığın değdiği yere kadar boş, değdiği yer duvar, ışığın hiç
gitmediği yer bilinmiyor. Küp üç durumdan birindedir: bilinmiyor (hiç görülmedi), boş (yüzeyden en az kesme payı kadar
önde görüldü), dolu (yüzeyin dibinde ya da arkasında). Uçuş için bilinmeyen boş sayılmaz. Sarı alan (weak_points):
yalnız zayıf karelerin gördüğü yüzey; yeniden çekilmeli (karar 0011).

Engel mesafesi (4c; clearance, safe): boş bir noktanın en yakın engele uzaklığı (ESDF'in sorgusu). Engel: dolu küp ve
bilinen bölgenin kıyısı (bilinmeyene komşu boş küp: arkası görülmedi, orada engel olabilir). Güvenlik sorgusu: nokta
boş ve en yakın engel en az r uzakta mı."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import cv2
import numpy as np
import numpy.typing as npt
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
FREE_TSDF = 0.99  # TSDF'i bundan büyük görülmüş küp boştur (yüzeyden en az kesme payı kadar önde)
SOLID_TSDF = 0.5  # karşılaştırmada gerçeğin dolusu: yüzeyin en çok yarım kesme payı (8 cm) önü ve arkası
RAY_STRIDE = 8  # boşluk için her bu kadar pikselden bir ışın (4 cm'lik küpte 6 m'de ışınlar arası ~13 cm, blok 32 cm)
UNKNOWN, FREE, OCCUPIED = 0, 1, 2  # küpün durumu
SIDES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])  # altı komşu
CPU = o3d.core.Device("CPU:0")


class Map:
    """Tek parça TSDF haritası."""

    def __init__(
        self,
        voxel: float = VOXEL_M,
        truncation: float = TRUNCATION_VOXELS,
        max_depth: float = MAX_DEPTH_M,
        blocks: int = BLOCKS,
    ) -> None:
        """blocks: başlangıçta ayrılan blok yeri (blok başına ~10 KB; dolunca Open3D büyütür)."""
        self.voxel, self.truncation, self.max_depth = voxel, truncation, max_depth
        self._grid = o3d.t.geometry.VoxelBlockGrid(
            attr_names=("tsdf", "weight", "color"),
            attr_dtypes=(o3d.core.float32, o3d.core.float32, o3d.core.float32),
            attr_channels=((1), (1), (3)),
            voxel_size=voxel,
            block_resolution=BLOCK,
            block_count=blocks,
            device=CPU,
        )
        self._waiting: dict[int, tuple[Floats, Image | None, bool]] = {}  # parçanın ilk kareleri: (yer, renk, zayıf)
        self._weak: list[tuple[Floats32, Floats, Floats]] = []  # zayıf karelerin derinliği, kamerası, yeri (sarı alan)
        self._cache: tuple[npt.NDArray[np.int64], Floats32, Floats32] | None = None  # _voxels'in sonucu
        self._trees: dict[bool, o3d.geometry.KDTreeFlann | None] = {}  # engellerin arama ağacı (kıyılı, kıyısız)
        self._edges: tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]] | None = None  # edges'in sonucu
        self.frames = 0  # haritaya işlenen kare

    def integrate(
        self, depth: Floats32, intrinsics: Floats, pose: Floats, image: Image | None = None, weak: bool = False
    ) -> None:
        """Bir karenin derinliğini haritaya işler. depth: (h, w), m, optik eksen boyunca; geçersiz yerde 0 ya da nan.
        intrinsics: 3 × 3, derinliğin boyunda. pose: kameradan haritaya. image: aynı karenin RGB'si (boyu farklıysa
        derinliğin boyuna küçültülür); yoksa gri. weak: zayıf kare (gördüğü yer sarı işaretlenebilsin diye ayrıca
        saklanır). Yüzeyin çevresine ek olarak ışınlar boyunca da blok açılır: aradaki küpler boş oyu alır."""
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
        surface = self._grid.compute_unique_block_coordinates(
            depth_image, k, extrinsic, 1.0, self.max_depth, self.truncation
        )
        rays = o3d.t.geometry.PointCloud(o3d.core.Tensor(_ray_points(clean, intrinsics, pose, self.voxel * BLOCK)))
        free = self._grid.compute_unique_block_coordinates(rays, float(BLOCK))
        both = np.unique(np.vstack([surface.numpy(), free.numpy()]), axis=0)
        blocks = o3d.core.Tensor(both.astype(np.int32))
        self._grid.integrate(blocks, depth_image, color_image, k, k, extrinsic, 1.0, self.max_depth, self.truncation)
        if weak:
            self._weak.append((clean, intrinsics, pose))
        self._cache, self._trees, self._edges = None, {}, None
        self.frames += 1

    def add(self, placement: Placement, image: Image | None = None, weak: bool = False, draw: bool = True) -> bool:
        """Zincirin yerleştirdiği kareyi haritaya işler; işlendiyse True. image: karenin RGB'si (renkli harita için);
        weak: zayıf kare (kare seçici); draw: kare kendisi çizilsin mi (köprü karesi çizilmez, ama penceresinde bekleyen
        parçanın ilk karesi çizilir; kasif.replay)."""
        if placement.verdict == "şüpheli" or placement.joined is None:
            return False
        result = placement.result
        if result is None:  # parçanın ilk karesi: çapa olduğu ilk pencereyi bekler
            self._waiting[placement.id] = (placement.joined, image, weak)
            return False
        for k, frame in enumerate(result.ids[:-1]):
            if frame in self._waiting:
                pose, picture, faint = self._waiting.pop(frame)
                self.integrate(result.depth[k], result.intrinsics[k], pose, picture, faint)
        if not draw:
            return False
        self.integrate(result.depth[-1], result.intrinsics[-1], placement.joined, image, weak)
        return True

    def state(self, points: Floats) -> npt.NDArray[np.int8]:
        """Noktaların (N, 3; haritanın koordinatında, m) bulunduğu küpün durumu: UNKNOWN, FREE ya da OCCUPIED."""
        keys, tsdf, weight = self._voxels()
        found, index = _find(keys, _key(np.round(points / self.voxel).astype(np.int64)))
        out = np.full(len(points), UNKNOWN, np.int8)
        seen = found & (weight[index] > 0)
        out[seen & (tsdf[index] >= FREE_TSDF)] = FREE
        out[seen & (tsdf[index] < FREE_TSDF)] = OCCUPIED
        return out

    def obstacles(self, shore: bool = True) -> Floats:
        """Engellerin küp merkezleri (N, 3): dolu küpler ve shore ise bilinen bölgenin kıyısı (altı komşusundan biri
        bilinmeyen olan boş küp: arkası görülmedi, orada engel olabilir)."""
        keys, tsdf, weight = self._voxels()
        occupied = _cells(keys[(weight > 0) & (tsdf < FREE_TSDF)])
        if not shore:
            walls: Floats = occupied.astype(np.float64) * self.voxel
            return walls
        cells, _ = self.edges()
        out: Floats = np.vstack([occupied, _cells(np.unique(_key(cells)))]).astype(np.float64) * self.voxel
        return out

    def edges(self) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
        """Kıyının adayları: komşusu bu haritada bilinmeyen boş küpler. Sonuç: (boş küp, bilinmeyen komşusu) çiftleri,
        tamsayı küp konumu, (M, 3) ve (M, 3); bir küp her bilinmeyen komşusu için bir kez. Alt haritalı haritada
        (kasif.submaps) komşu öbür alt haritalarda da bilinmiyorsa kıyıdır. Harita değişene kadar önbellekte (alt
        haritalı haritada kapalı parçalarınki hiç değişmez); dönen diziler değiştirilmemeli."""
        if self._edges is None:
            keys, tsdf, weight = self._voxels()
            cells = _cells(keys[(weight > 0) & (tsdf >= FREE_TSDF)])
            inner, outer = [], []
            for side in SIDES:
                found, index = _find(keys, _key(cells + side))
                unknown = ~(found & (weight[index] > 0))
                inner.append(cells[unknown])
                outer.append(cells[unknown] + side)
            self._edges = np.vstack(inner), np.vstack(outer)
        return self._edges

    def clearance(self, points: Floats, shore: bool = True) -> Floats:
        """Noktaların en yakın engele uzaklığı, m (engel: obstacles; shore: bilinen bölgenin kıyısı da engel). Boş
        olmayan (dolu ya da bilinmeyen) noktada 0. Engel yoksa sonsuz. Engellerin arama ağacı ilk sorguda kurulur,
        harita değişene kadar saklanır."""
        out = np.zeros(len(points))
        free = self.state(points) == FREE
        if shore not in self._trees:
            walls = self.obstacles(shore)
            self._trees[shore] = o3d.geometry.KDTreeFlann(_cloud(walls)) if len(walls) else None
        tree = self._trees[shore]
        if free.any():
            if tree is None:
                out[free] = np.inf
            else:
                out[free] = [np.sqrt(tree.search_knn_vector_3d(point, 1)[2][0]) for point in points[free]]
        return out

    def safe(self, position: Floats, radius: float) -> bool:
        """Güvenlik sorgusu: position (3,) boş ve en yakın engel en az radius (m) uzakta mı."""
        return bool(self.clearance(np.asarray(position, dtype=np.float64).reshape(1, 3))[0] >= radius)

    def weak_points(self, seen: int = MIN_SEEN) -> Floats:
        """Sarı alan: yalnız zayıf karelerin gördüğü yüzeyin noktaları (N, 3). Zayıf kareler ayrı bir haritaya işlenir;
        yüzey noktası, ana haritadaki küpün bütün oyları zayıf karelerden geliyorsa sarıdır."""
        if not self._weak:
            return np.zeros((0, 3))
        faint = Map(self.voxel, self.truncation, self.max_depth)
        for depth, intrinsics, pose in self._weak:
            faint.integrate(depth, intrinsics, pose)
        points = faint.points(seen)
        cells = _key(np.round(points / self.voxel).astype(np.int64))
        keys, _, weight = self._voxels()
        weak_keys, _, weak_weight = faint._voxels()
        found, index = _find(keys, cells)
        weak_found, weak_index = _find(weak_keys, cells)
        own = np.where(found, weight[index], 0.0)
        borrowed = np.where(weak_found, weak_weight[weak_index], 0.0)
        out: Floats = points[own - borrowed < 0.5]
        return out

    def _voxels(self) -> tuple[npt.NDArray[np.int64], Floats32, Floats32]:
        """Açılmış bütün küpler, anahtara göre sıralı: anahtar (tamsayı konumdan), TSDF, ağırlık. Önbellekte tutulur;
        her işlemede yenilenir."""
        if self._cache is None:
            if self.blocks == 0:
                empty: Floats32 = np.zeros(0, np.float32)
                return np.zeros(0, np.int64), empty, empty
            coords, index = self._grid.voxel_coordinates_and_flattened_indices()
            flat = index.numpy()
            keys = _key(np.round(coords.numpy() / self.voxel).astype(np.int64))
            tsdf = self._grid.attribute("tsdf").reshape((-1,)).numpy()[flat]
            weight = self._grid.attribute("weight").reshape((-1,)).numpy()[flat]
            order = np.argsort(keys)
            self._cache = keys[order], tsdf[order].astype(np.float32), weight[order].astype(np.float32)
        return self._cache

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


class Space(Protocol):
    """Durumu ve engel mesafesi sorulabilen harita: tek parça (Map) ya da alt haritalı (kasif.submaps.Atlas; uzaklığı
    kasif.occupancy.REACH_M'ye kadar)."""

    def state(self, points: Floats) -> npt.NDArray[np.int8]: ...

    def clearance(self, points: Floats, shore: bool = True) -> Floats: ...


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


def compare_space(ours: Space, truth: Map, to_ours: Floats, samples: int = 200_000) -> dict[str, float]:
    """Boş ve dolu alanın karşılaştırılması (4b). Gerçek haritanın durumu bilinen küplerinden (en çok samples tanesi,
    eşit aralıkla) merkezleri haritanın koordinatına çevrilir (to_ours: 4 × 4, gerçekten haritaya; ölçekli olabilir) ve
    haritada sorulur. Yüzeyin hemen önü (SOLID_TSDF ile FREE_TSDF arası, 8–16 cm) hava ama duvarın dibidir: iki
    cevap da doğru sayılır. Sonuç: yanlış boş (gerçekte dolu küplerin haritada boş görünen payı: drone'u çarptıracak
    hata), boşun kesinliği (haritanın boş dediklerinin gerçekte boş olanı), boşun tamlığı (gerçek boşun haritada boş
    görünen payı) ve bilinmeyen (gerçeği bilinen küplerin haritada bilinmeyen payı)."""
    keys, tsdf, weight = truth._voxels()
    known = np.flatnonzero(weight > 0)
    known = known[np.linspace(0, len(known) - 1, min(samples, len(known))).astype(int)] if len(known) else known
    value = tsdf[known]
    real = np.select([value >= FREE_TSDF, value < SOLID_TSDF], [FREE, OCCUPIED], UNKNOWN)
    seen = ours.state(transformed(_cells(keys[known]).astype(np.float64) * truth.voxel, to_ours))
    nan = float("nan")

    def share(mask: npt.NDArray[np.bool_], within: npt.NDArray[np.bool_]) -> float:
        return float(np.mean(mask[within])) if within.any() else nan

    return {
        "false_free": share(seen == FREE, real == OCCUPIED),
        "free_precision": share(real == FREE, (seen == FREE) & (real != UNKNOWN)),
        "free_recall": share(seen == FREE, real == FREE),
        "unknown": share(seen == UNKNOWN, np.ones(len(real), bool)),
    }


def compare_clearance(
    ours: Space, truth: Map, to_ours: Floats, radii: tuple[float, ...] = (0.3, 0.5), samples: int = 20_000
) -> dict[str, float]:
    """Engel mesafesinin karşılaştırılması (4c). Gerçek haritanın boş küplerinden samples tanesinde iki harita sorulur
    (haritanınki to_ours'un ölçeğiyle metreye çevrilir). Engel burada yalnız dolu küplerdir: kıyı, iki haritanın gördüğü
    alanın farkını ölçerdi (ör. Kinect'in derinliğindeki delikler), engelin yerindeki hatayı değil. Sonuç: ikisinin de
    boş dediği noktalarda uzaklık hatasının ortancası; her r için yanlış güven (harita "en yakın engel en az r" derken
    gerçekte r − 10 cm'den yakın olanların payı: tehlikeli) ve güvenli boşluğun tamlığı (gerçekte en az r uzak
    noktaların haritada da öyle görünen payı)."""
    keys, tsdf, weight = truth._voxels()
    free = np.flatnonzero((weight > 0) & (tsdf >= FREE_TSDF))
    free = free[np.linspace(0, len(free) - 1, min(samples, len(free))).astype(int)] if len(free) else free
    points = _cells(keys[free]).astype(np.float64) * truth.voxel
    real = truth.clearance(points, shore=False)
    factor = float(np.cbrt(abs(np.linalg.det(to_ours[:3, :3]))))  # gerçekten haritaya ölçek
    seen = ours.clearance(transformed(points, to_ours), shore=False) / factor
    both = (real > 0) & (seen > 0) & np.isfinite(real) & np.isfinite(seen)
    out = {"clearance_error_m": float(np.median(np.abs(seen[both] - real[both]))) if both.any() else float("nan")}
    for r in radii:
        trusted, wide = seen >= r, real >= r
        out[f"false_trust_{r:g}"] = float(np.mean(real[trusted] < r - 0.1)) if trusted.any() else float("nan")
        out[f"safe_recall_{r:g}"] = float(np.mean(trusted[wide])) if wide.any() else float("nan")
    return out


def _ray_points(depth: Floats32, intrinsics: Floats, pose: Floats, step: float) -> Floats32:
    """Her RAY_STRIDE pikselden bir ışın boyunca, kameradan yüzeye kadar step aralıklı noktalar (haritada)."""
    v, u = np.mgrid[0 : depth.shape[0] : RAY_STRIDE, 0 : depth.shape[1] : RAY_STRIDE]
    z = depth[v, u].astype(np.float64)
    keep = z > 0
    u, v, z = u[keep], v[keep], z[keep]
    if z.size == 0:
        return np.zeros((0, 3), np.float32)
    steps = np.arange(0.0, float(z.max()) + step, step)
    zs = np.minimum(steps[None, :], z[:, None])  # (ışın, adım): yüzeye kadar
    x = (u[:, None] - intrinsics[0, 2]) / intrinsics[0, 0] * zs
    y = (v[:, None] - intrinsics[1, 2]) / intrinsics[1, 1] * zs
    camera = np.stack([x, y, zs], axis=-1).reshape(-1, 3)
    out: Floats32 = transformed(camera, pose).astype(np.float32)
    return out


def _key(cells: npt.NDArray[np.int64]) -> npt.NDArray[np.int64]:
    """Tamsayı küp konumundan (N, 3) tek sayı anahtar (her eksen ±2²⁰ içinde)."""
    shifted = cells + (1 << 20)
    key: npt.NDArray[np.int64] = (shifted[:, 0] << 42) | (shifted[:, 1] << 21) | shifted[:, 2]
    return key


def _cells(keys: npt.NDArray[np.int64]) -> npt.NDArray[np.int64]:
    """_key'in tersi."""
    mask = (1 << 21) - 1
    cells: npt.NDArray[np.int64] = np.stack([keys >> 42, (keys >> 21) & mask, keys & mask], axis=1) - (1 << 20)
    return cells


def _find(
    keys: npt.NDArray[np.int64], query: npt.NDArray[np.int64]
) -> tuple[npt.NDArray[np.bool_], npt.NDArray[np.intp]]:
    """Sıralı anahtarlarda arama: bulundu mu ve yeri (bulunmayanda 0)."""
    if len(keys) == 0:
        return np.zeros(len(query), bool), np.zeros(len(query), np.intp)
    index = np.clip(np.searchsorted(keys, query), 0, len(keys) - 1)
    found = keys[index] == query
    return found, np.where(found, index, 0)


def _cloud(points: Floats) -> o3d.geometry.PointCloud:
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points, dtype=np.float64)))
