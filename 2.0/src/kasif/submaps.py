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
  saklanır; parça ağ istendiğinde bir kez kurulur. Sık döngüde her döngüde yeniden kurmak EuRoC'ta
  diziyi iki kat yavaşlatıyordu.
- Uçuşun soruları (durum, engel, uzaklık) parçalardan değil, aynı karelerin oylarını tutan doluluk haritasından
  yanıtlanır (kasif.occupancy): parçaların kıyısını ve ağaçlarını her karede yeniden hesaplamak 0,8–2 s sürüyordu
  (2026-12-19).
- Ağ, yüzey noktaları ve sarı alan "birleşik haritadan": bütün kareler güncel yerleriyle ve ölçek çarpanlarıyla
  (kasif.scale_graph; doluluk haritasında) yeniden işlenir. Kareler bunun için saklanır (derinlik 16 bit); sonuç,
  harita değişene kadar önbellekte.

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
from kasif.mapping import MAX_DEPTH_M, MIN_SEEN, TRUNCATION_VOXELS, VOXEL_M, Map
from kasif.occupancy import Occupancy, View

SUBMAP_KEYS = 10  # parça en çok bu kadar kare (karar 0005: birkaç metrelik yol; 0,3 m ya da 15°'de bir anahtar kare)
SPAN_M = 1.0  # katı uydurmada yerin yönle tartılması: 1 m'lik yer farkı ~1 rad'lık yön farkı kadar sayılır
RIGID_M, RIGID_DEG = (
    0.03,
    1.0,
)  # katı uydurmadan sonra üyenin yeni yerinden en çok bu kadar farkı: yoksa yeniden kurulur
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
        self._fused: Map | None = None  # birleşik harita (önbellek)
        self._space = Occupancy()  # uçuşun doluluk haritası: aynı kareler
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
        self._space.move(poses)
        self._fused = None

    def _refresh(self) -> None:
        """Eskimiş parçaları saklanan karelerinden yeni yerleriyle yeniden işler."""
        for index, submap in enumerate(self.submaps):
            if submap.pending is None:
                continue
            fresh = Map(self.voxel, self.truncation, self.max_depth, SUBMAP_BLOCKS)
            members = {}
            for frame in (f for f in self._frames if f.submap == index):
                local = np.linalg.inv(submap.base) @ submap.pending[frame.id]
                fresh.integrate(self._scaled(frame), frame.intrinsics, local, frame.color, frame.weak)
                members[frame.id] = local
            submap.map, submap.members, submap.pending = fresh, members, None
            self.rebuilt += 1
            self._fused = None

    @property
    def stale(self) -> bool:
        """Oyları yeni yerine taşınmayı bekleyen kare var mı."""
        return self._space.stale

    def tidy(self, limit: int | None = None) -> bool:
        """Döngüden sonra yeri düzelen karelerin oylarını doluluk haritasında taşır (en çok limit kare; canlıda sıra
        boşken parça parça). Kalan varsa True."""
        return self._space.tidy(limit)

    def view(self) -> View:
        """Doluluk haritasının şimdiki değişmez hâli (canlıda okuyanlar kilit beklemeden buna sorar)."""
        return self._space.view()

    def state(self, points: Floats) -> npt.NDArray[np.int8]:
        """Noktaların (N, 3; dünyada) durumu (kasif.occupancy.View.state)."""
        self.tidy()
        return self.view().state(points)

    def obstacles(self) -> Floats:
        """Dolu kutuların merkezleri (N, 3; dünyada)."""
        self.tidy()
        return self.view().obstacles()

    def clearance(self, points: Floats, shore: bool = True, band: float | None = None) -> Floats:
        """Noktaların en yakın engele uzaklığı, m (kasif.occupancy.View.clearance)."""
        self.tidy()
        return self.view().clearance(points, shore, band)

    def fused(self) -> Map:
        """Birleşik harita: bütün kareler güncel yerleriyle tek bir TSDF'e yeniden işlenir (ağ, yüzey ve sarı alan
        için). Harita değişene kadar saklanır."""
        self._refresh()
        if self._fused is None:
            whole = Map(self.voxel, self.truncation, self.max_depth)
            for frame in self._frames:
                submap = self.submaps[frame.submap]
                pose = submap.base @ submap.members[frame.id]
                whole.integrate(self._scaled(frame), frame.intrinsics, pose, frame.color, frame.weak)
            self._fused = whole
        return self._fused

    def _scaled(self, frame: _Frame) -> Floats32:
        """Saklanan derinlik, karenin güncel ölçek çarpanıyla."""
        return frame.depth.astype(np.float32) * np.float32(self._space.factor(frame.id))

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
        self._space.add(frame, depth, intrinsics, pose)
        scaled = depth * np.float32(self._space.factor(frame))
        current.map.integrate(scaled, intrinsics, local, image, weak)
        current.members[frame] = local
        color: Image | None = None
        if image is not None:
            color = cv2.resize(image, depth.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.uint8)
        stored = np.where(np.isfinite(depth), depth, 0).astype(np.float16)
        self._frames.append(_Frame(frame, len(self.submaps) - 1, stored, intrinsics, color, weak))
        self._fused = None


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
