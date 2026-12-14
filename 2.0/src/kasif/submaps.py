"""Alt haritalı harita, Faz 5a (karar 0005; docs/bilesenler/ALT_HARITA.md).

Benzetme: yapboz. Harita tek parça değil, parçalardan (alt haritalar) oluşur. Her parça birkaç anahtar karenin
gördüğü yerin TSDF'idir (kasif.mapping.Map) ve dünyada bir "taban" pozu vardır. Kare, parçasına tabana göre işlenir.
Döngü kapama (Faz 5b) karelerin yerini düzeltince parçalar yeni yerlerine kaydırılır; parçanın içi bozulmaz, yeniden
işlenmez. Tek parça haritada bu, bütün karelerin baştan işlenmesi demekti.

- Yeni parça: parça SUBMAP_KEYS kareyi doldurunca, zincir yeni bir parça başlatınca (yeri telemetriyle bağlı, kaba) ve
  döngü kapanınca (move): düzeltmeden önceki ve sonraki kareler aynı parçaya karışmasın.
- Kaydırma (move): parçanın yeni tabanı, üye karelerin yeni pozlarına en iyi oturan katı dönüşümle bulunur (yön ve yer
  birlikte; tek kareye değil bütün üyelere göre). Düzeltme parçanın içinde katı değilse (bir üye katı tahminden
  RIGID_M ya da RIGID_DEG'den çok ayrılıyor: büyük kaymanın düzeltmesi parçanın boyunca değişiyor) parça, saklanan
  karelerinden yeni yerleriyle yeniden işlenir (parça başına ~0,5 s). EuRoC V2_03'te katı kaydırmayla yol düzelirken
  harita bozuluyordu (2026-12-10). Yeniden kurma tembeldir: parça "eskidi" diye işaretlenir, üyelerinin yeni yerleri
  saklanır; parça ilk sorguda (durum, engel, ağ) bir kez kurulur. Sık döngüde her döngüde yeniden kurmak EuRoC'ta
  diziyi iki kat yavaşlatıyordu.
- Sorgular bütün parçalardan. Durum: nokta her parçanın koordinatına çevrilip sorulur; biri dolu derse dolu, değilse
  biri boş derse boş, yoksa bilinmiyor (temkinli: kaymış bir parçanın duvarı engel kalır). Engel: parçaların dolu
  küpleri ve bilinen bölgenin kıyısı; kıyı birleşik durumda aranır (parçanın kıyısı öbür parçanın gördüğü yerdeyse
  engel değildir).
- Ağ, yüzey noktaları ve sarı alan "birleşik haritadan": bütün kareler güncel yerleriyle yeniden işlenir. Kareler
  bunun için saklanır (derinlik 16 bit); sonuç, harita değişene kadar önbellekte.

Zincirden harita (add): tek parça haritadaki gibi (Map.add). Şüpheli ve atlanan kare çizilmez; poses'ta olmayan kare
(yeri bilinmeyen: poz grafiğine bağlı değil) girmez. Parçanın ilk karesinin derinliği çapa olduğu ilk pencereden."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import cv2
import numpy as np
import numpy.typing as npt
import open3d as o3d

from kasif.chain import Placement, nearest_rotation
from kasif.engine import Floats, Floats32, Image
from kasif.mapping import (
    FREE,
    MAX_DEPTH_M,
    MIN_SEEN,
    TRUNCATION_VOXELS,
    UNKNOWN,
    VOXEL_M,
    Map,
    transformed,
)

SUBMAP_KEYS = 10  # parça en çok bu kadar kare (karar 0005: birkaç metrelik yol; 0,3 m ya da 15°'de bir anahtar kare)
SPAN_M = 1.0  # katı uydurmada yerin yönle tartılması: 1 m'lik yer farkı ~1 rad'lık yön farkı kadar sayılır
RIGID_M, RIGID_DEG = (
    0.03,
    1.0,
)  # katı uydurmadan sonra üyenin yeni yerinden en çok bu kadar farkı: yoksa yeniden kurulur
BAND_REACH_M = 1.0  # bantlı kıyı sorgusu bu yarıçapta arar: emniyetin eşikleri (0,25 ve 0,5 m) içinde kalır
SUBMAP_BLOCKS = 1_000  # parçanın başlangıçta ayırdığı blok yeri (~10 MB; gerekince büyür). Tek parça haritanınki
# (20 000, ~200 MB) her parçaya ayrılınca EuRoC'ta bellek 15 GB'ı aştı (2026-12-10)


@dataclass
class Submap:
    """Bir parça: dünyadaki taban pozu (parçadan dünyaya), TSDF'i ve üye karelerin parçadaki pozları."""

    base: Floats
    map: Map
    segment: int  # zincirin parçası: zincir yeni parça başlatınca alt harita da yenilenir
    members: dict[int, Floats] = field(default_factory=dict)  # kare → kameradan parçaya
    closed: bool = False  # kapandı: yeni kare almaz
    pending: dict[int, Floats] | None = None  # eskidi: üyelerin dünyadaki yeni yerleri (ilk sorguda yeniden kurulur)
    version: int = 0  # TSDF'i her değiştiğinde artar (kare işlendi, yeniden kuruldu): sorguların önbelleği buna bakar


@dataclass
class _Shore:
    """Bir parçanın kıyısı, artımlı: komşusu bu parçada bilinmeyen boş küplerden (Map.edges) komşusu hâlâ hiçbir
    parçada bilinmeyenler. Bilgi yalnız artar (işleme küpün ağırlığını düşürmez): öbür bir parça değişince yalnız kalan
    çiftler o parçaya sorulur. Parçaların yeri değişince (dönem) ya da bu parça değişince baştan hesaplanır."""

    epoch: int
    seen: dict[int, int]  # parça → hangi sürümüne karşı denetlendi
    inner: npt.NDArray[np.int64]  # (M, 3) boş küp, parçanın tamsayı konumu
    outer: npt.NDArray[np.int64]  # (M, 3) onun bilinmeyen komşusu
    points: Floats | None = None  # kıyının küpleri dünyada (tekil); ilk istendiğinde hesaplanır


@dataclass(frozen=True)
class _Frame:
    """Birleşik harita için saklanan kare."""

    id: int
    submap: int
    depth: npt.NDArray[np.float16]
    intrinsics: Floats
    color: Image | None  # derinliğin boyunda
    weak: bool


class Atlas:
    """Alt haritalı harita. voxel, truncation, max_depth: her parçanın TSDF ayarları (kasif.mapping); keys: parça başına
    en çok kare."""

    def __init__(
        self,
        voxel: float = VOXEL_M,
        truncation: float = TRUNCATION_VOXELS,
        max_depth: float = MAX_DEPTH_M,
        keys: int = SUBMAP_KEYS,
    ) -> None:
        self.voxel, self.truncation, self.max_depth, self.keys = voxel, truncation, max_depth, keys
        self.submaps: list[Submap] = []
        self._frames: list[_Frame] = []
        self._waiting: dict[int, tuple[Image | None, bool, int]] = {}  # parçanın ilk kareleri: (renk, zayıf, parça)
        self._epoch = 0  # parçaların yeri ya da biri yeniden kurulunca artar: kıyı baştan hesaplanır
        self._shores: dict[int, _Shore] = {}  # parça → kıyısı (artımlı)
        self._walls: dict[int, tuple[int, Floats, o3d.geometry.KDTreeFlann | None]] = {}  # parça → (sürüm, dolu
        # küpler parçanın koordinatında, arama ağacı)
        self._shore_tree: tuple[tuple[int, ...], o3d.geometry.KDTreeFlann | None, Floats] | None = None  # sürümler,
        # ağaç, kıyının noktaları
        self._fused: Map | None = None  # birleşik harita (önbellek)
        self.rebuilt = 0  # yeniden kurulan parça sayısı (move)

    def add(
        self,
        placement: Placement,
        poses: Mapping[int, Floats],
        image: Image | None = None,
        weak: bool = False,
        draw: bool = True,
    ) -> bool:
        """Zincirin yerleştirdiği kareyi haritaya işler; işlendiyse True. poses: karelerin dünyadaki güncel pozu
        (kameradan dünyaya; poz grafiğinden). image, weak, draw: Map.add'deki gibi."""
        if placement.verdict in ("şüpheli", "atlandı") or placement.id not in poses:
            return False
        result = placement.result
        if result is None:  # parçanın ilk karesi: çapa olduğu ilk pencereyi bekler
            self._waiting[placement.id] = (image, weak, placement.segment)
            return False
        for k, frame in enumerate(result.ids[:-1]):
            if frame in self._waiting and frame in poses:
                picture, faint, segment = self._waiting.pop(frame)
                self._integrate(frame, segment, result.depth[k], result.intrinsics[k], poses[frame], picture, faint)
        if not draw:
            return False
        depth, intrinsics = result.depth[-1], result.intrinsics[-1]
        self._integrate(placement.id, placement.segment, depth, intrinsics, poses[placement.id], image, weak)
        return True

    def move(self, poses: Mapping[int, Floats]) -> None:
        """Döngü kapamadan sonra: her parça, üye karelerinin yeni pozlarına katı olarak oturtulur; düzeltme parçanın
        içinde katı değilse parça "eskidi" diye işaretlenir (ilk sorguda yeniden kurulur). Açık parça da kapanır."""
        for submap in self.submaps:
            submap.closed = True
            if submap.pending is not None:  # zaten eskimiş: yalnız yeni yerler saklanır
                submap.pending.update({i: poses[i] for i in submap.pending if i in poses})
                continue
            pairs = [(submap.base @ local, poses[i]) for i, local in submap.members.items() if i in poses]
            if not pairs:
                continue
            fit = rigid_fit([old for old, _ in pairs], [new for _, new in pairs])
            if not all(_close(fit @ old, new) for old, new in pairs):
                submap.pending = {i: poses.get(i, fit @ submap.base @ local) for i, local in submap.members.items()}
            submap.base = fit @ submap.base
        self._epoch += 1
        self._changed()

    def _refresh(self) -> None:
        """Eskimiş parçaları saklanan karelerinden yeni yerleriyle yeniden işler."""
        for index, submap in enumerate(self.submaps):
            if submap.pending is None:
                continue
            fresh = Map(self.voxel, self.truncation, self.max_depth, SUBMAP_BLOCKS)
            members = {}
            for frame in (f for f in self._frames if f.submap == index):
                local = np.linalg.inv(submap.base) @ submap.pending[frame.id]
                fresh.integrate(frame.depth.astype(np.float32), frame.intrinsics, local, frame.color, frame.weak)
                members[frame.id] = local
            submap.map, submap.members, submap.pending = fresh, members, None
            submap.version += 1
            self.rebuilt += 1
            self._epoch += 1  # parçanın bildiği yer azalmış olabilir: artımlı kıyının varsayımı bozulur
            self._changed()

    def state(self, points: Floats) -> npt.NDArray[np.int8]:
        """Noktaların (N, 3; dünyada) durumu: biri dolu derse dolu, değilse biri boş derse boş, yoksa bilinmiyor
        (UNKNOWN < FREE < OCCUPIED: en büyüğü)."""
        self._refresh()
        out = np.full(len(points), UNKNOWN, np.int8)
        for submap in self.submaps:
            out = np.maximum(out, submap.map.state(transformed(points, np.linalg.inv(submap.base))))
        return out

    def obstacles(self, shore: bool = True) -> Floats:
        """Engellerin küp merkezleri (N, 3; dünyada): parçaların dolu küpleri ve shore ise bilinen bölgenin kıyısı
        (komşusu hiçbir parçada görülmemiş boş küp)."""
        self._refresh()
        found: list[Floats] = [np.zeros((0, 3))]
        for index, submap in enumerate(self.submaps):
            found.append(transformed(self._wall(index)[0], submap.base))
        if shore:
            found.append(self._shore_points())
        out: Floats = np.vstack(found)
        return out

    def clearance(self, points: Floats, shore: bool = True, band: float | None = None) -> Floats:
        """Noktaların en yakın engele uzaklığı, m (Map.clearance gibi: boş olmayan noktada 0, engel yoksa sonsuz).
        band verilirse kıyı yalnız noktanın yüksekliğinin ±band içinde sayılır (en çok BAND_REACH_M'ye kadar aranır;
        dolu küpler her yönde). Emniyetin yol denetimi için: düz uçan drone yalnız kendi yüksekliğindekine çarpar.
        Dolu küplerin arama ağacı parça başına, parçanın koordinatında tutulur (parça değişmedikçe yeniden kurulmaz);
        kıyınınki bütün harita için, harita değişince. Emniyet bekçisi bunu saniyede 10 kez sorar: önbelleksiz hâli
        harita her değiştiğinde parça sayısıyla büyüyerek saniyeler sürüyordu (26 parçada 4,6 s; 2026-12-12)."""
        self._refresh()
        out = np.zeros(len(points))
        free = self.state(points) == FREE
        if not free.any():
            return out
        query = np.asarray(points, dtype=np.float64)[free]
        best = np.full(len(query), np.inf)
        for index, submap in enumerate(self.submaps):
            tree = self._wall(index)[1]
            if tree is not None:
                best = np.minimum(best, _nearest(tree, transformed(query, np.linalg.inv(submap.base))))
        if shore:
            versions = (self._epoch, *(s.version for s in self.submaps))
            if self._shore_tree is None or self._shore_tree[0] != versions:
                cells = self._shore_points()
                tree = o3d.geometry.KDTreeFlann(_cloud(cells)) if len(cells) else None
                self._shore_tree = (versions, tree, cells)
            _, tree, cells = self._shore_tree
            if tree is not None:
                near = _nearest(tree, query) if band is None else _nearest_in_band(tree, cells, query, band)
                best = np.minimum(best, near)
        out[free] = best
        return out

    def safe(self, position: Floats, radius: float) -> bool:
        """Güvenlik sorgusu: position (3,) boş ve en yakın engel en az radius (m) uzakta mı."""
        return bool(self.clearance(np.asarray(position, dtype=np.float64).reshape(1, 3))[0] >= radius)

    def fused(self) -> Map:
        """Birleşik harita: bütün kareler güncel yerleriyle tek bir TSDF'e yeniden işlenir (ağ, yüzey ve sarı alan
        için). Harita değişene kadar saklanır."""
        self._refresh()
        if self._fused is None:
            whole = Map(self.voxel, self.truncation, self.max_depth)
            for frame in self._frames:
                submap = self.submaps[frame.submap]
                pose = submap.base @ submap.members[frame.id]
                depth = frame.depth.astype(np.float32)
                whole.integrate(depth, frame.intrinsics, pose, frame.color, frame.weak)
            self._fused = whole
        return self._fused

    def mesh(self, seen: int = MIN_SEEN) -> o3d.geometry.TriangleMesh:
        """Haritanın yüzeyi, üçgen ağı olarak (birleşik haritadan)."""
        return self.fused().mesh(seen)

    def points(self, seen: int = MIN_SEEN) -> Floats:
        """Yüzeyin noktaları (birleşik haritadan), (N, 3)."""
        return self.fused().points(seen)

    def weak_points(self, seen: int = MIN_SEEN) -> Floats:
        """Sarı alan: yalnız zayıf karelerin gördüğü yüzey (birleşik haritadan), (N, 3)."""
        return self.fused().weak_points(seen)

    @property
    def frames(self) -> int:
        """Haritaya işlenen kare."""
        return len(self._frames)

    @property
    def blocks(self) -> int:
        """Parçaların açılmış blok sayısı toplamı (bellek: blok başına ~10 KB)."""
        self._refresh()
        return sum(submap.map.blocks for submap in self.submaps)

    def _integrate(
        self,
        frame: int,
        segment: int,
        depth: Floats32,
        intrinsics: Floats,
        pose: Floats,
        image: Image | None,
        weak: bool,
    ) -> None:
        current = self.submaps[-1] if self.submaps else None
        if current is None or current.closed or current.segment != segment or len(current.members) >= self.keys:
            fresh = Map(self.voxel, self.truncation, self.max_depth, SUBMAP_BLOCKS)
            current = Submap(pose.copy(), fresh, segment)
            self.submaps.append(current)
        local = np.linalg.inv(current.base) @ pose
        current.map.integrate(depth, intrinsics, local, image, weak)
        current.version += 1
        current.members[frame] = local
        color: Image | None = None
        if image is not None:
            color = cv2.resize(image, depth.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.uint8)
        stored = np.where(np.isfinite(depth), depth, 0).astype(np.float16)
        self._frames.append(_Frame(frame, len(self.submaps) - 1, stored, intrinsics, color, weak))
        self._changed()

    def _changed(self) -> None:
        self._fused = None

    def _wall(self, index: int) -> tuple[Floats, o3d.geometry.KDTreeFlann | None]:
        """Parçanın dolu küpleri (kendi koordinatında, m) ve arama ağacı; parça değişince yenilenir."""
        submap = self.submaps[index]
        cached = self._walls.get(index)
        if cached is None or cached[0] != submap.version:
            walls = submap.map.obstacles(shore=False)
            cached = (submap.version, walls, o3d.geometry.KDTreeFlann(_cloud(walls)) if len(walls) else None)
            self._walls[index] = cached
        return cached[1], cached[2]

    def _shore_points(self) -> Floats:
        """Bütün parçaların kıyısı (N, 3; dünyada)."""
        found: list[Floats] = [np.zeros((0, 3))]
        for index, submap in enumerate(self.submaps):
            shore = self._shore(index)
            if shore.points is None:  # parçanın yeri değişince kıyı zaten baştan kurulur (dönem)
                cells = np.unique(shore.inner, axis=0)
                shore.points = transformed(cells.astype(np.float64) * self.voxel, submap.base)
            found.append(shore.points)
        out: Floats = np.vstack(found)
        return out

    def _shore(self, index: int) -> _Shore:
        """Parçanın kıyısını günceller (_Shore): baştan ya da yalnız değişen parçalara karşı."""
        submap = self.submaps[index]
        versions = {j: s.version for j, s in enumerate(self.submaps)}
        cached = self._shores.get(index)
        if cached is None or cached.epoch != self._epoch or cached.seen.get(index) != submap.version:
            inner, outer = submap.map.edges()
            cached = _Shore(self._epoch, {}, inner, outer)
            check = list(versions)
        else:
            check = [j for j, version in versions.items() if cached.seen.get(j) != version]
        if check:
            keep = np.ones(len(cached.outer), bool)
            world = transformed(cached.outer.astype(np.float64) * self.voxel, submap.base)
            for j in check:
                rows = np.flatnonzero(keep)
                if not len(rows):
                    break
                other = self.submaps[j]
                state = other.map.state(transformed(world[rows], np.linalg.inv(other.base)))
                keep[rows[state != UNKNOWN]] = False
            if keep.all() and cached.seen:  # hiçbir çift düşmedi: kıyı aynı, yalnız denetlenen sürümler güncellenir
                cached.seen = versions
            else:
                cached = _Shore(self._epoch, versions, cached.inner[keep], cached.outer[keep])
            self._shores[index] = cached
        return cached


def _nearest(tree: o3d.geometry.KDTreeFlann, points: Floats) -> Floats:
    """Her noktanın ağaçtaki en yakın noktaya uzaklığı, m."""
    return np.array([math.sqrt(tree.search_knn_vector_3d(point, 1)[2][0]) for point in points])


def _nearest_in_band(tree: o3d.geometry.KDTreeFlann, cells: Floats, points: Floats, band: float) -> Floats:
    """Her noktanın, yüksekliği kendisininkinin ±band içinde olan en yakın ağaç noktasına uzaklığı, m (KDA: yükseklik
    z ekseninde). BAND_REACH_M'den uzaktakiler aranmaz: sonsuz."""
    out = np.full(len(points), np.inf)
    for k, point in enumerate(points):
        count, found, squared = tree.search_radius_vector_3d(point, BAND_REACH_M)
        if count:
            index = np.asarray(found)
            inside = np.abs(cells[index, 2] - point[2]) <= band
            if inside.any():
                out[k] = math.sqrt(float(np.asarray(squared)[inside].min()))
    return out


def _cloud(points: Floats) -> o3d.geometry.PointCloud:
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points, dtype=np.float64)))


def _close(a: Floats, b: Floats) -> bool:
    """İki poz RIGID_M ve RIGID_DEG içinde mi."""
    turn = math.degrees(math.acos(float(np.clip((np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2, -1.0, 1.0))))
    return bool(np.linalg.norm(a[:3, 3] - b[:3, 3]) <= RIGID_M and turn <= RIGID_DEG)


def rigid_fit(old: Sequence[Floats], new: Sequence[Floats], span: float = SPAN_M) -> Floats:
    """Pozları (4 × 4, kameradan dünyaya) en iyi taşıyan katı dönüşüm C (dünyadan dünyaya): C · old_i ≈ new_i. Yön,
    yönlerin ve (span ile tartılmış) yerlerin çapraz toplamına en yakın dönme (tek kare ya da bir doğru üstündeki
    kareler için de belirli); yer, ağırlık merkezlerinden."""
    before = np.stack([pose[:3, 3] for pose in old])
    after = np.stack([pose[:3, 3] for pose in new])
    center_before, center_after = before.mean(axis=0), after.mean(axis=0)
    cross = sum((b[:3, :3] @ a[:3, :3].T for a, b in zip(old, new, strict=True)), np.zeros((3, 3)))
    cross = cross + (after - center_after).T @ (before - center_before) / span**2
    out = np.eye(4)
    out[:3, :3] = nearest_rotation(cross)
    out[:3, 3] = center_after - out[:3, :3] @ center_before
    return out
