"""Uçuşun doluluk haritası: emniyetin, planlayıcının ve pencerenin baktığı harita (docs/bilesenler/DOLULUK.md).

Benzetme: uzay küçük kutulara bölünür, her kutuda iki sayaç vardır: "burada yüzey gördüm" ve "buradan ışık geçti".
Her anahtar kare gördüğü kutulara oy verir. Kutunun durumu oyların payından çıkar: hiç oy yoksa bilinmiyor; "yüzey"
oylarının payı OCCUPIED_SHARE'i geçiyorsa dolu; yoksa boş. Böylece uzaktan yanlış dolu çizilen yer, yakından boş
görüldükçe silinir (sahibinin kararı, 2026-12-18).

Neden ayrı bir harita: yüzey haritası (kasif.submaps) güzel bir ağ çıkarır, ama uçuşun sorularına yavaştı. Bilinen
bölgenin kıyısı ve arama ağaçları her anahtar karede yeniden hesaplanıyordu: ortanca 0,8 s, en çok 2 s; döngü
kapanınca 15 s'yi aşıyordu. İlk gerçek uçuşta (2026-12-18) bu süre boyunca görüntü de çubuk komutu da bekledi.

- Oy (_vote): karenin görüş alanındaki kutuların merkezi kameraya izdüşürülür, pikselinin derinliğiyle karşılaştırılır.
  Yüzeyin FRONT_M önünden TRUNCATION_M arkasına kadar "yüzey", daha önde "boş"; arkası görülmez, oy almaz.
  MAX_DEPTH_M'den uzak yüzeye giden ışın OPEN_M'ye kadar boş oyu verir.
- Ölçek (kasif.scale_graph): kareler aynı duvarı farklı uzaklıkta görüyor; derinlikler ortak yüzeylerden birbirine
  ayarlanır, oylar ayarlı derinlikle verilir. Çarpanı değişen karenin oyları, yeri düzelen kareninki gibi yenilenir.
- Kör cep (_pocket): kamera kendi bulunduğu yeri, hemen üstünü ve altını göremez. Drone orada asılı durduğuna göre orası
  boştur: karenin çevresindeki (POCKET_M, POCKET_UP_M) oysuz kutular boş sayılır. Önceden bilinmiyor kalıyordu: ilk
  gerçek uçuşta (2026-12-18) planlayıcı drone'un yerinden çıkacak yol bulamadı, emniyet de kalkışta cebin kıyısını
  engel saydı. Oyu olan kutuda cebin sözü geçmez.
- Yer düzelince (move): karenin eski yerindeki oyları çıkarılır, yeni yerinde yeniden verilir. Oylar tamsayı toplamdır:
  çıkarma tamdır, harita baştan kurulmaz.
- Sorgular değişmez bir görünüşten (View): harita iş parçacığı değişen blokları kopyalayıp yeniler, okuyanlar kilit
  beklemez.
- Uzaklık (View.clearance) yalnız REACH_M'ye kadar aranır: emniyetin ve planlayıcının eşikleri bunun içinde."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy.spatial import cKDTree

from kasif.engine import Floats, Floats32
from kasif.mapping import FREE, MAX_DEPTH_M, OCCUPIED, TRUNCATION_VOXELS, UNKNOWN, VOXEL_M, _key
from kasif.scale_graph import ScaleGraph

Votes = npt.NDArray[np.int32]  # (BLOCK, BLOCK, BLOCK, 3): yüzey oyları, boş oyları, kör cebinde olduğu kareler
Key = tuple[int, int, int]

CELL_M = 0.08  # kutunun kenarı
BLOCK = 16  # bloğun bir kenarındaki kutu (1,28 m): yalnız görülen yerde blok açılır
TRUNCATION_M = TRUNCATION_VOXELS * VOXEL_M  # yüzeyin arkasında "dolu" sayılan pay: yüzey haritasındakiyle aynı
FRONT_M = 0.08  # ... önünde: bir kutu. 16 cm'ken duvarın önü sahte engeldi (DOLULUK, "Sahte engeli azaltmak")
SKY_M = 1000.0  # gök (sonsuz derinlik; kasif.nested) bu kadar uzak bir yüzey sayılır: önü OPEN_M'ye kadar boş
OPEN_M = 4.0  # MAX_DEPTH_M'den uzak yüzeye giden ışın buraya kadar boş oyu verir (sahibinin onayı, 2026-12-14, soru 9)
STRIDE = 4  # derinliğin her bu kadar pikselinden biri: 6 m'de 6 cm, kutudan sık
OCCUPIED_SHARE = 0.2  # yüzey oylarının payı bunu geçerse kutu dolu. Gerçek değerli 9 dizide cismi boş sanma %1,9'dan
# %2,7'ye çıkarken uzak sahte engel %15,8'den %9,9'a iner; 0,3'te %3,5 ve %7,7 (DOLULUK, "Pay")
REACH_M = 1.0  # engel bu kadar uzağa kadar aranır; ötesi sonsuz
POCKET_M, POCKET_UP_M = 0.5, 0.5  # kör cep. Yatayda: kameranın dikey görüşü (±20,5°) bu uzaklığa kadar, konum tutarken
# ölçülen ±19 cm'lik iniş çıkışı kaplamıyor (ilk gerçek uçuş). Cepsiz, drone'un durduğu yerlerin %43'ünde her yön kapalı
# sayılıyordu; 0,35 m'de %0. Dikeyde: emniyetin baktığı bant (safety.Thresholds.shore_band_m, 0,3 m) ve o oynama
# (0,2 m). 0,3 m'yken, karelerin çekildiği yüksekliğin 10 cm altında kalan drone'a gerçek uçuşta yönlerin %29'u
# kapanıyordu (DOLULUK, "Kör cebin boyu")
MOVED_M, MOVED_DEG = 0.02, 0.5  # karenin yeri bundan çok düzelince oyları yeniden verilir
EMPTY: Votes = np.zeros((BLOCK, BLOCK, BLOCK, 3), np.int32)
_LOCAL = np.stack(np.meshgrid(*[np.arange(BLOCK)] * 3, indexing="ij"), axis=-1).reshape(-1, 3)  # bloktaki kutular
SIDES = ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))  # altı komşu: (eksen, yön)


@dataclass
class _Frame:
    """Haritadaki kare: seyreltilmiş derinliği, o boydaki kamerası ve oylarının verildiği yer."""

    depth: Floats32
    intrinsics: Floats
    pose: Floats  # kameradan dünyaya
    factor: float = 1.0  # derinliğin çarpanı (ölçek grafiği)


@dataclass(frozen=True)
class View:
    """Haritanın bir andaki değişmez hâli; her iş parçacığından kilitsiz sorulur. Noktalar dünyada (N, 3), m."""

    blocks: Mapping[Key, Votes]
    share: float = OCCUPIED_SHARE
    looks: tuple[tuple[Floats32, Floats, Floats, float], ...] = ()  # kareler: derinlik, kamera, poz, çarpan

    def state(self, points: Floats) -> npt.NDArray[np.int8]:
        """Noktaların kutusunun durumu: UNKNOWN, FREE ya da OCCUPIED."""
        cells = np.round(np.asarray(points, np.float64).reshape(-1, 3) / CELL_M).astype(np.int64)
        if not len(cells):
            return np.zeros(0, np.int8)
        _, first, which = np.unique(_key(cells // BLOCK), return_index=True, return_inverse=True)
        keys = (cells[first] // BLOCK).tolist()
        stack = np.stack([self.blocks.get((i, j, k), EMPTY) for i, j, k in keys])
        local = cells % BLOCK
        return _kinds(stack[which, local[:, 0], local[:, 1], local[:, 2]], self.share)

    def lattice(self, x: Floats, y: Floats, z: Floats) -> npt.NDArray[np.int8]:
        """Üç eksenin çarpımındaki noktaların durumu, (x, y, z) dizisi. Planlayıcı zeminden tavana milyonlarca nokta
        sorar: state ile 1–2 s, böyle 0,1 s."""
        cells = [np.round(np.asarray(axis, np.float64) / CELL_M).astype(np.int64) for axis in (x, y, z)]
        low, high = (np.array([end(axis) for axis in cells]) for end in (np.min, np.max))
        return self._box(low, high)[np.ix_(*(axis - first for axis, first in zip(cells, low, strict=True)))]

    def clearance(self, points: Floats, shore: bool = True, band: float | None = None) -> Floats:
        """Noktaların en yakın engele uzaklığı, m; REACH_M içinde engel yoksa sonsuz, boş olmayan noktada 0. Engel: dolu
        kutu ve shore ise bilinen bölgenin kıyısı (altı komşusundan biri hiç görülmemiş boş kutu). band: kıyı yalnız
        noktanın yüksekliğinin (z) ±band içinde sayılır; dolu kutular her yönde."""
        points = np.asarray(points, np.float64).reshape(-1, 3)
        out = np.zeros(len(points))
        free = self.state(points) == FREE
        if not free.any():
            return out
        query = points[free]
        low = np.floor((query.min(axis=0) - REACH_M) / CELL_M).astype(np.int64)
        high = np.ceil((query.max(axis=0) + REACH_M) / CELL_M).astype(np.int64)
        kinds = self._box(low - 1, high + 1)  # bir kutu pay: kıyının komşusu da kutunun içinde
        best = _nearest(_centers(kinds == OCCUPIED, low - 1), query)
        if shore:
            edge = _edges(kinds)
            rim = _centers(edge, low - 1)
            if band is None:
                best = np.minimum(best, _nearest(rim, query))
            else:
                for height in np.unique(query[:, 2]):  # emniyetin yolu düz uçuşta tek yükseklikte
                    same = query[:, 2] == height
                    level = rim[np.abs(rim[:, 2] - height) <= band]
                    best[same] = np.minimum(best[same], _nearest(level, query[same]))
        out[free] = best
        return out

    def closest(self, points: Floats) -> Floats:
        """Noktadaki yüzey en yakın kaç metreden görüldü (kameranın bakış ekseninde); hiç görülmediyse sonsuz. Yakından
        görülen yüzey daha doğrudur (otopilotun yüzey turu; kasif.planner)."""
        points = np.asarray(points, np.float64).reshape(-1, 3)
        out = np.full(len(points), math.inf)
        for depth, k, pose, factor in self.looks:
            camera = (points - pose[:3, 3]) @ pose[:3, :3]
            z = camera[:, 2]
            ahead = np.flatnonzero((z > CELL_M) & (z < np.minimum(out, MAX_DEPTH_M)))
            u = np.rint(camera[ahead, 0] / z[ahead] * k[0, 0] + k[0, 2]).astype(np.int64)
            v = np.rint(camera[ahead, 1] / z[ahead] * k[1, 1] + k[1, 2]).astype(np.int64)
            inside = (u >= 0) & (u < depth.shape[1]) & (v >= 0) & (v < depth.shape[0])
            ahead = ahead[inside]
            seen = depth[v[inside], u[inside]].astype(np.float64) * factor
            hit = ahead[(seen > 0.0) & (np.abs(seen - z[ahead]) <= TRUNCATION_M)]
            out[hit] = z[hit]
        return out

    def obstacles(self) -> Floats:
        """Dolu kutuların merkezleri (N, 3)."""
        found = [np.zeros((0, 3))]
        for key, votes in self.blocks.items():
            solid = _LOCAL[(_kinds(votes, self.share) == OCCUPIED).reshape(-1)]
            found.append((solid + np.array(key) * BLOCK) * CELL_M)
        out: Floats = np.vstack(found)
        return out

    def _box(self, low: npt.NDArray[np.int64], high: npt.NDArray[np.int64]) -> npt.NDArray[np.int8]:
        """[low, high] kutularının durumu, yoğun dizi (kutu konumu − low)."""
        out = np.zeros(tuple(high - low + 1), np.int8)  # UNKNOWN = 0
        first, last = low // BLOCK, high // BLOCK
        for i in range(first[0], last[0] + 1):
            for j in range(first[1], last[1] + 1):
                for k in range(first[2], last[2] + 1):
                    votes = self.blocks.get((i, j, k))
                    if votes is None:
                        continue
                    base = np.array((i, j, k)) * BLOCK
                    start, stop = np.maximum(low, base), np.minimum(high, base + BLOCK - 1) + 1
                    mine = tuple(slice(a, b) for a, b in zip(start - base, stop - base, strict=True))
                    there = tuple(slice(a, b) for a, b in zip(start - low, stop - low, strict=True))
                    out[there] = _kinds(votes[mine], self.share)
        return out


class Occupancy:
    """Doluluk haritası: yalnız harita iş parçacığı değiştirir (add, move, tidy); okuyanlar view'ı alır."""

    def __init__(self, share: float = OCCUPIED_SHARE) -> None:
        self.share = share
        self._blocks: dict[Key, Votes] = {}
        self._frames: dict[int, _Frame] = {}
        self._scales = ScaleGraph()
        self._stale: dict[int, tuple[Floats, float]] = {}  # yeri ya da çarpanı değişen ama oyları daha yenilenmemiş
        # kareler: yeni yerleri ve çarpanları

    def add(self, frame: int, depth: Floats32, intrinsics: Floats, pose: Floats) -> None:
        """Karenin oylarını verir. depth: (h, w), m, optik eksen boyunca; geçersizde 0 ya da nan, gökte sonsuz.
        intrinsics: derinliğin boyunda. pose: kameradan dünyaya."""
        thin = np.asarray(depth, np.float32)[STRIDE // 2 :: STRIDE, STRIDE // 2 :: STRIDE]
        small = np.nan_to_num(thin, nan=0.0, posinf=SKY_M)
        k = np.array(intrinsics, np.float64)
        k[:2, 2] -= STRIDE // 2  # alınan ilk piksel
        k[:2] /= STRIDE
        self._frames[frame] = _Frame(small, k, pose.copy())
        self._scales.add(frame, np.where(small < SKY_M, small, 0.0).astype(np.float32), k, pose.copy())
        self._rescale(fresh=frame)
        self._vote(self._frames[frame], 1)

    def move(self, poses: Mapping[int, Floats]) -> None:
        """Poz grafiği kareleri oynattı: yeri MOVED_M ya da MOVED_DEG'den çok değişenler sıraya girer (tidy yeniler)."""
        moved = {}
        for number, frame in self._frames.items():
            new = poses.get(number)
            if new is None:
                continue
            pose, factor = self._stale.pop(number, (frame.pose, frame.factor))
            target = new.copy() if _apart(frame.pose, new) else frame.pose
            if target is not pose:
                moved[number] = target
            self._want(number, target, factor)
        self._scales.move(moved)

    def tidy(self, limit: int | None = None) -> bool:
        """Boş vakitte yapılacak işler (en çok limit adım): yeri düzelen karelerin ölçeği yeniden karşılaştırılır, sonra
        oyları yeni yerlerinde ve çarpanlarıyla yeniden verilir (yenilerden eskiye). Kalan varsa True."""
        steps = 0
        while self.stale and (limit is None or steps < limit):
            steps += 1
            if self._scales.loose:
                self._scales.match()
                if not self._scales.loose:
                    self._rescale()
                continue
            number = max(self._stale)
            frame = self._frames[number]
            self._vote(frame, -1)
            frame.pose, frame.factor = self._stale.pop(number)
            self._vote(frame, 1)
        return self.stale

    def factor(self, frame: int) -> float:
        """Karenin derinliğinin güncel çarpanı (ölçek grafiği); haritada olmayan karede 1."""
        if frame in self._stale:
            return self._stale[frame][1]
        return self._frames[frame].factor if frame in self._frames else 1.0

    def _rescale(self, fresh: int | None = None) -> None:
        """Ölçek grafiğini çözer: yeni karenin (fresh; daha oy vermedi) çarpanı hemen, ötekilerinki sırayla (tidy)."""
        for number, factor in self._scales.factors().items():
            frame = self._frames[number]
            if number == fresh:
                frame.factor = factor
            else:
                self._want(number, self._stale.pop(number, (frame.pose, 1.0))[0], factor)

    def _want(self, number: int, pose: Floats, factor: float) -> None:
        """Karenin olması gereken yeri ve çarpanı; oylarının verildiğinden farklıysa sıraya girer."""
        frame = self._frames[number]
        if pose is not frame.pose or factor != frame.factor:
            self._stale[number] = (pose, factor)

    def view(self) -> View:
        """Haritanın şimdiki hâli; sonraki değişiklikler onu etkilemez (değişen blok kopyalanır)."""
        looks = tuple((f.depth, f.intrinsics, f.pose, f.factor) for f in self._frames.values())
        return View(dict(self._blocks), self.share, looks)

    @property
    def stale(self) -> bool:
        """Boş vakti bekleyen iş var mı: yeniden karşılaştırma ya da oy yenileme."""
        return bool(self._stale) or self._scales.loose

    def _change(self, key: Key, votes: Votes) -> None:
        """Bloğa oy ekler; okuyanların elindeki blok değişmesin diye kopyasına."""
        self._blocks[key] = self._blocks.get(key, EMPTY) + votes

    def _pocket(self, frame: _Frame, sign: int) -> None:
        """Karenin kör cebini (yukarıda) işaretler ya da siler: kameranın çevresinde dik bir silindir (z: aşağı)."""
        here = frame.pose[:3, 3]
        reach = np.array([POCKET_M, POCKET_M, POCKET_UP_M])
        low, high = (np.round((here + way * reach) / CELL_M).astype(np.int64) for way in (-1, 1))
        axes = [np.arange(a, b + 1) for a, b in zip(low, high, strict=True)]
        cells = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
        cells = cells[np.hypot(*(cells[:, :2] * CELL_M - here[:2]).T) <= POCKET_M]
        blocks, local = cells // BLOCK, cells % BLOCK
        for i, j, k in np.unique(blocks, axis=0).tolist():
            mine = local[(blocks == (i, j, k)).all(axis=1)]
            votes = np.zeros_like(EMPTY)
            votes[mine[:, 0], mine[:, 1], mine[:, 2], 2] = sign
            self._change((i, j, k), votes)

    def _vote(self, frame: _Frame, sign: int) -> None:
        """Karenin oylarını ekler (sign = 1) ya da çıkarır (−1): aynı yerde aynı oylar çıkar, toplam tam döner."""
        self._pocket(frame, sign)
        depth, k = frame.depth * np.float32(frame.factor), frame.intrinsics
        if not (depth > 0).any():
            return
        far = min(float(depth.max()), MAX_DEPTH_M) + TRUNCATION_M
        keys = _blocks_in_view(frame, far)  # geçen ışın TRUNCATION_M arkaya dek oy verir
        if not len(keys):
            return
        rotation, origin = frame.pose[:3, :3], frame.pose[:3, 3]
        # kutu merkezlerinin kameradaki yeri: blok tabanı + bloktaki konum (ikisi ayrı çevrilir, sonra toplanır)
        bases = (keys * BLOCK * CELL_M - origin) @ rotation
        local = (_LOCAL * CELL_M) @ rotation
        camera = (bases[:, None, :] + local[None, :, :]).astype(np.float32)
        z = camera[..., 2]
        ahead = z > CELL_M
        safe = np.where(ahead, z, 1.0)
        u = np.rint(camera[..., 0] / safe * np.float32(k[0, 0]) + np.float32(k[0, 2])).astype(np.int32)
        v = np.rint(camera[..., 1] / safe * np.float32(k[1, 1]) + np.float32(k[1, 2])).astype(np.int32)
        inside = ahead & (u >= 0) & (u < depth.shape[1]) & (v >= 0) & (v < depth.shape[0])
        seen = np.zeros(z.shape, np.float32)
        seen[inside] = depth[v[inside], u[inside]]
        gap = seen - z
        near = (seen > 0) & (seen <= MAX_DEPTH_M)
        hit = near & (gap >= -TRUNCATION_M) & (gap <= FRONT_M)
        clear = (near & (gap > FRONT_M)) | ((seen > MAX_DEPTH_M) & (z <= OPEN_M))
        touched = (hit | clear).any(axis=1)
        for index in np.flatnonzero(touched):
            votes = np.zeros_like(EMPTY)
            votes[..., 0] = sign * hit[index].reshape(BLOCK, BLOCK, BLOCK)
            votes[..., 1] = sign * clear[index].reshape(BLOCK, BLOCK, BLOCK)
            self._change((int(keys[index, 0]), int(keys[index, 1]), int(keys[index, 2])), votes)


def _kinds(votes: Votes, share: float) -> npt.NDArray[np.int8]:
    """Oylardan durum: payı share'i geçen dolu, oyu olan ya da kör cepteki boş, öteki bilinmiyor."""
    total = votes[..., 0] + votes[..., 1]
    out = np.where((total > 0) | (votes[..., 2] > 0), FREE, UNKNOWN).astype(np.int8)
    out[(votes[..., 0] > share * total) & (total > 0)] = OCCUPIED
    return out


def _blocks_in_view(frame: _Frame, far: float) -> npt.NDArray[np.int64]:
    """Karenin görüş alanına (far uzaklığa kadar) değen bloklar, (B, 3)."""
    h, w = frame.depth.shape
    k = frame.intrinsics
    corners = [((u - k[0, 2]) / k[0, 0], (v - k[1, 2]) / k[1, 1]) for u in (-0.5, w - 0.5) for v in (-0.5, h - 0.5)]
    camera = np.array([[0.0, 0.0, 0.0], *[[x * far, y * far, far] for x, y in corners]])
    world = camera @ frame.pose[:3, :3].T + frame.pose[:3, 3]
    size = BLOCK * CELL_M
    low, high = np.floor(world.min(axis=0) / size).astype(np.int64), np.floor(world.max(axis=0) / size).astype(np.int64)
    grid = np.stack(np.meshgrid(*[np.arange(a, b + 1) for a, b in zip(low, high, strict=True)], indexing="ij"), axis=-1)
    keys: npt.NDArray[np.int64] = grid.reshape(-1, 3)
    center = ((keys + 0.5) * size - CELL_M / 2 - frame.pose[:3, 3]) @ frame.pose[:3, :3]
    radius = size * math.sqrt(3.0) / 2.0
    keep = (center[:, 2] > -radius) & (center[:, 2] < far + radius)
    for axis, focal, middle, extent in ((0, k[0, 0], k[0, 2], w), (1, k[1, 1], k[1, 2], h)):
        left, right = (-0.5 - middle) / focal, (extent - 0.5 - middle) / focal  # görüş alanının iki yan düzlemi
        keep &= (center[:, axis] - left * center[:, 2]) / math.hypot(1.0, left) > -radius
        keep &= (right * center[:, 2] - center[:, axis]) / math.hypot(1.0, right) > -radius
    return keys[keep]


def _edges(kinds: npt.NDArray[np.int8]) -> npt.NDArray[np.bool_]:
    """Bilinen bölgenin kıyısı: altı komşusundan biri bilinmeyen boş kutular. Dizinin en dış katı kıyı sayılmaz
    (komşusu dizide değil)."""
    unknown = kinds == UNKNOWN
    beside = np.zeros(kinds.shape, bool)
    for axis, step in SIDES:
        beside |= np.roll(unknown, step, axis=axis)
    out: npt.NDArray[np.bool_] = (kinds == FREE) & beside
    for axis in range(3):
        outer: list[slice | int] = [slice(None)] * 3
        for end in (0, -1):
            outer[axis] = end
            out[tuple(outer)] = False
    return out


def _centers(mask: npt.NDArray[np.bool_], low: npt.NDArray[np.int64]) -> Floats:
    out: Floats = np.asarray((np.argwhere(mask) + low) * CELL_M, np.float64)
    return out


def _nearest(cells: Floats, points: Floats) -> Floats:
    """Her noktanın en yakın kutu merkezine uzaklığı; REACH_M'den uzaksa sonsuz."""
    if not len(cells):
        return np.full(len(points), math.inf)
    tree = cKDTree(cells, balanced_tree=False, compact_nodes=False)  # kurması hızlı, GIL'i tutmaz
    distance, _ = tree.query(points, distance_upper_bound=REACH_M)
    return np.asarray(distance, np.float64)


def _apart(a: Floats, b: Floats) -> bool:
    turn = math.degrees(math.acos(float(np.clip((np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2, -1.0, 1.0))))
    return bool(np.linalg.norm(a[:3, 3] - b[:3, 3]) > MOVED_M or turn > MOVED_DEG)


def from_frames(frames: Iterable[tuple[int, Floats32, Floats, Floats]], share: float = OCCUPIED_SHARE) -> Occupancy:
    """Karelerden (numara, derinlik, kamera, poz) harita."""
    out = Occupancy(share)
    for frame in frames:
        out.add(*frame)
    return out
