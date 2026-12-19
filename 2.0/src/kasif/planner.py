"""Planlayıcı, 360 kipi: sonraki durak ve yol (Faz 7c; docs/bilesenler/PLANLAYICI.md; OTONOMI_PLANI, "Algoritma").

Benzetme: karanlık bir evi el feneriyle keşfetmek. Her odada durup feneri dört bir yana çeviriyorsun; sonra en çok yeni
yer göreceğin ama en az yürüyeceğin kapıya gidiyorsun; saat daralınca eve dönüş yoluna uzak kapıları seçmiyorsun.

Harita, uçuş yüksekliğinde yatay bir kesitle okunur (survey). Kesit CELL_M'lik hücrelerdir; her hücrenin:
- durumu: içinden SAMPLES × SAMPLES noktayla sorulur; biri doluysa dolu, değilse biri bilinmiyorsa bilinmiyor, yoksa boş
  (temkinli: ince bir duvar hücrenin arasından kaçmasın);
- yatayda engele uzaklığı: uçuş yüksekliğinin ±BAND_M bandında dolu olan hücrelere (2B). Sahibinin 0,8 m sınırı
  yatayda uygulanır: 3B uzaklıkla, 1,2 m'de uçan drone için 0,75 m'lik bir masa bile engel olur (ICL odasında 1,33
  m'deki boş hücrelerin yalnız %17'si her yönde 0,8 m'den uzak);
- her yönde engele uzaklığı (3B; yalnız dolu küpler, kasif.mapping): en az NEAR_M (emniyetin "yavaşla" eşiği);
- bilinmeyene uzaklığı: kesitte en yakın bilinmeyen hücreye (2B). Kıyının 3B uzaklığı burada işe yaramaz: drone'un tam
  üstü hiç görülmediği için yerinde duran drone'un bile kıyıya uzaklığı birkaç santimdir.
Güvenli hücre: boş; yatayda engelden en az CLEARANCE_M, her yönde en az NEAR_M; bilinmeyenden en az SHORE_M. Yol yalnız
güvenli hücrelerden geçer: drone bilinmeyene girmez, bilinmeyenin kıyısında yavaşlamaz. Tek ayrık: drone'un bulunduğu
yerin (ve başlangıcın) ESCAPE_M çevresinde bilinmeyene yakınlık aranmaz (passable). Drone zaten orada; kamera yalnız
önünü gördüğü için yanı başında görülmemiş küçük cepler kalabiliyor (ICL'de pencereye doğru), yerinden çıkamamasın.

Umutsuz hücreler (hopeless): HOPELESS_LOOKS ayrı bakışta görüş alanında kalıp yine bilinmeyen kalan hücreler: pencereden
dışarısı, cam. Kazanca sayılmaz; yoksa planlayıcı aynı pencereye bakmak için durak seçip durur. Tek bakış yetmez: harita
6 m'den uzaktaki yüzeye giden ışında aradaki boşluğu da işlemez (kasif.mapping), yaklaşınca görülecek yer ilk bakışta
bilinmeyen kalır (iki odalı sahnede öbür oda). Kesit kafese oturur (köşesi hücre boyunun katında), bu yüzden hücreler
duraktan durağa aynı adla (key) tanınır. Aynı yerde yeniden taramak yeni bir şey göstermez: önceki durakların REVISIT_M
yakınına durak konmaz.

Sonraki durak (best_stop):
1. Adaylar: güvenli hücreler (her STRIDE hücreden biri).
2. Kazanç: adaydan RAYS yöne SEE_M'ye kadar ışın; dolu hücrede ışın durur; görülen bilinmeyen hücrelerin alanı, m².
3. Bedel: oraya gitme süresi (güvenli hücrelerde en kısa yol ÷ SPEED_MPS) + taramanın süresi (SCAN_S).
4. Seçim: kazanç ÷ süre en büyük aday. Koşul: adaya gidip tarayıp başlangıca dönmek, kalan süreye RESERVE_S payla
   sığmalı. Kazancı MIN_GAIN_M2'den küçük aday sayılmaz; aday kalmazsa keşif biter.
Yol (route): güvenli hücrelerde en kısa yol (Dijkstra, 8 komşu), sonra doğru çizgiyle kısaltılır (güvenli kaldıkça)."""

from __future__ import annotations

import heapq
import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy import ndimage

from kasif.mapping import FREE, OCCUPIED, UNKNOWN

Floats = npt.NDArray[np.float64]
Cell = tuple[int, int]  # (satır: kuzey, sütun: doğu)
Point = tuple[float, float]  # (doğu, kuzey), m

CELL_M = 0.2  # kesitin hücresi
SAMPLES = 3  # hücrenin durumu bu kadar × bu kadar noktadan
RANGE_M = 8.0  # kesit drone'dan her yönde bu kadar uzanır
CLEARANCE_M = 0.8  # yatayda engelden en az (sahibinin sınırı, 2026-12-13)
BAND_M = 0.3  # uçuş yüksekliğinin bu kadar altı ve üstündeki engeller yatay uzaklığa girer
NEAR_M = 0.5  # her yönde (3B) engelden en az: emniyetin "yavaşla" eşiği
SHORE_M = 0.5  # bilinmeyenden en az (emniyetin "yavaşla" eşiği: yol bilinen boşlukta, kıyıdan uzak)
SEE_M = 6.0  # taramanın göreceği en uzak yer: haritaya giren en uzak derinlik (kasif.mapping.MAX_DEPTH_M)
RAYS = 90  # kazanç için ışın (4°'de bir)
STRIDE = 2  # adaylar her bu kadar hücreden biri (0,4 m arayla)
ESCAPE_M = 0.6  # drone'un yerinin ve başlangıcın bu kadar çevresinde bilinmeyene yakınlık aranmaz
SPEED_MPS = 0.2  # yatay hız: sabit ve yavaş (sahibinin isteği, 2026-12-19; sınırı 0,3): harita yetişir, dur-kalk olmaz
SCAN_S = 70.0  # bir 360 tarama (simülasyonda 63–69 s)
RESERVE_S = 30.0  # başlangıca dönüşte pay
MIN_GAIN_M2 = 1.0  # bundan az yer gösterecek durağa gidilmez
HOPELESS_LOOKS = 2  # bu kadar ayrı bakışta görülüp bilinmeyen kalan hücre umutsuzdur
REVISIT_M = 1.0  # önceki durakların bu kadar yakınına durak konmaz
REACH_MARGIN_M = 1.0  # kesit başlangıcı (reach) çevresindeki bu payla kapsar: 0,8 m kuralı kesitin içinde ölçülsün

StateQuery = Callable[[Floats], npt.NDArray[np.int8]]


@dataclass(frozen=True)
class Grid:
    """Haritanın uçuş yüksekliğindeki kesiti. Hücre (i, j)'nin merkezi: doğu = corner[0] + j·cell, kuzey = corner[1] +
    i·cell; yükseklik up."""

    corner: Point
    cell: float
    up: float
    state: npt.NDArray[np.int8]
    walls: Floats  # yatayda, uçuş bandında dolu olan en yakın hücreye uzaklık, m
    clear: Floats  # her yönde (3B) dolu küpe uzaklık, m; boş olmayan hücrede 0
    unseen: Floats  # kesitte en yakın bilinmeyen hücreye uzaklık, m

    @property
    def safe(self) -> npt.NDArray[np.bool_]:
        free = self.state == FREE
        safe: npt.NDArray[np.bool_] = (
            free & (self.walls >= CLEARANCE_M) & (self.clear >= NEAR_M) & (self.unseen >= SHORE_M)
        )
        return safe

    def cell_of(self, point: Point) -> Cell:
        rows, cols = self.state.shape
        i = round((point[1] - self.corner[1]) / self.cell)
        j = round((point[0] - self.corner[0]) / self.cell)
        return min(max(i, 0), rows - 1), min(max(j, 0), cols - 1)

    def center(self, cell: Cell) -> Point:
        return self.corner[0] + cell[1] * self.cell, self.corner[1] + cell[0] * self.cell

    def key(self, cell: Cell) -> Cell:
        """Hücrenin kafesteki adı: kesitten kesite değişmez."""
        return round(self.corner[1] / self.cell) + cell[0], round(self.corner[0] / self.cell) + cell[1]


@dataclass(frozen=True)
class Stop:
    """Seçilen durak."""

    position: tuple[float, float, float]  # (doğu, kuzey, yukarı)
    gain_m2: float  # taramanın göstereceği bilinmeyen alan
    travel_s: float  # oraya gitme süresi
    path: list[Point]  # şimdiki yerden durağa yol (kısaltılmış)
    score: float  # kazanç ÷ (gitme + tarama), m²/s


def survey(
    state: StateQuery,
    clearance: Callable[..., Floats],
    here: tuple[float, float, float],
    radius: float = RANGE_M,
    cell: float = CELL_M,
    reach: Point | None = None,
) -> Grid:
    """here'in (doğu, kuzey, yukarı) çevresinde, onun yüksekliğinde haritanın kesiti. reach (doğu, kuzey; keşifte
    başlangıç) verilirse kesit onu da REACH_MARGIN_M payla kapsar: kesitin dışındaki nokta cell_of'ta kenara kırpılır,
    dönüşün süresi kenardan ölçülür ve dönüş yolu kenarda biterdi."""
    east, north, up = here
    if reach is not None:
        radius = max(radius, math.dist((east, north), reach) + REACH_MARGIN_M)
    n = round(2 * radius / cell) + 1
    corner = (round((east - radius) / cell) * cell, round((north - radius) / cell) * cell)  # kafese oturur
    rows, cols = np.mgrid[0:n, 0:n]
    centers_e, centers_n = corner[0] + cols * cell, corner[1] + rows * cell
    offsets = ((np.arange(SAMPLES) + 0.5) / SAMPLES - 0.5) * cell
    sub_e = centers_e[:, :, None, None] + offsets[None, None, :, None]
    sub_n = centers_n[:, :, None, None] + offsets[None, None, None, :]
    sub_e, sub_n = np.broadcast_arrays(sub_e, sub_n)
    heights = (up, up - BAND_M, up + BAND_M)  # ilki uçuş yüksekliği
    layers = [np.stack([sub_e, sub_n, np.full(sub_e.shape, h)], axis=-1).reshape(-1, 3) for h in heights]
    points = np.concatenate(layers)
    kinds = np.asarray(state(points)).reshape(len(heights), n, n, SAMPLES * SAMPLES)
    grid = np.full((n, n), FREE, np.int8)
    grid[(kinds[0] == UNKNOWN).any(axis=-1)] = UNKNOWN
    grid[(kinds[0] == OCCUPIED).any(axis=-1)] = OCCUPIED
    band = (kinds == OCCUPIED).any(axis=(0, -1))
    walls = ndimage.distance_transform_edt(~band) * cell - cell / 2 if band.any() else np.full((n, n), np.inf)
    clear = np.zeros((n, n))
    free = grid == FREE
    if free.any():
        centers = np.stack([centers_e[free], centers_n[free], np.full(int(free.sum()), up)], axis=1)
        clear[free] = np.asarray(clearance(centers, shore=False), np.float64)
    unknown = grid == UNKNOWN
    unseen = ndimage.distance_transform_edt(~unknown) * cell if unknown.any() else np.full((n, n), np.inf)
    return Grid(corner, cell, up, grid, np.asarray(walls, np.float64), clear, np.asarray(unseen, np.float64))


def passable(grid: Grid, *anchors: Cell) -> npt.NDArray[np.bool_]:
    """Geçilebilir hücreler: güvenliler ve anchors'ın (drone'un yeri, başlangıç) ESCAPE_M çevresinde boş, yatayda
    engelden CLEARANCE_M, her yönde NEAR_M uzak olanlar (bilinmeyene yakın olsalar da)."""
    rows, cols = np.mgrid[0 : grid.state.shape[0], 0 : grid.state.shape[1]]
    near = np.zeros(grid.state.shape, bool)
    for i, j in anchors:
        near |= np.hypot(rows - i, cols - j) * grid.cell <= ESCAPE_M
    roomy = (grid.state == FREE) & (grid.walls >= CLEARANCE_M) & (grid.clear >= NEAR_M)
    out: npt.NDArray[np.bool_] = grid.safe | (near & roomy)
    return out


def distances(grid: Grid, start: Cell, mask: npt.NDArray[np.bool_]) -> tuple[Floats, npt.NDArray[np.int64]]:
    """Geçilebilir hücrelerde (mask) start'tan her hücreye en kısa yolun boyu (m; ulaşılamayana sonsuz) ve önceki
    hücre (düz sırayla; yoksa −1). Başlangıç hücresi geçilebilir olmasa da çıkılabilir (drone oradadır)."""
    rows, cols = grid.state.shape
    passable = mask
    dist = np.full(rows * cols, np.inf)
    previous = np.full(rows * cols, -1, np.int64)
    first = start[0] * cols + start[1]
    dist[first] = 0.0
    heap = [(0.0, first)]
    steps = [(di, dj, grid.cell * math.hypot(di, dj)) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
    while heap:
        d, index = heapq.heappop(heap)
        if d > dist[index]:
            continue
        i, j = divmod(index, cols)
        for di, dj, cost in steps:
            ni, nj = i + di, j + dj
            if not (0 <= ni < rows and 0 <= nj < cols) or not passable[ni, nj]:
                continue
            if di and dj and not (passable[i, nj] and passable[ni, j]):
                continue  # köşeden kesme: iki yanı da güvenli olmalı
            nd = d + cost
            near = ni * cols + nj
            if nd < dist[near]:
                dist[near], previous[near] = nd, index
                heapq.heappush(heap, (nd, near))
    return dist.reshape(rows, cols), previous


def path_to(grid: Grid, previous: npt.NDArray[np.int64], goal: Cell) -> list[Cell]:
    """distances'ın önceki hücrelerinden goal'e giden hücreler, baştan sona."""
    cols = grid.state.shape[1]
    index = goal[0] * cols + goal[1]
    cells = []
    while index >= 0:
        cells.append(divmod(int(index), cols))
        index = int(previous[index])
    return [(int(i), int(j)) for i, j in reversed(cells)]


def shorten(grid: Grid, cells: list[Cell], mask: npt.NDArray[np.bool_]) -> list[Point]:
    """Hücre yolunu doğru parçalara indirir: bir noktadan görülebilen en uzak hücreye (aradaki çizgi geçilebilir
    kaldıkça) doğrudan gidilir. Sonuç: noktalar (doğu, kuzey), ilki başlangıç."""
    if not cells:
        return []
    safe = mask
    out, at = [grid.center(cells[0])], 0
    while at < len(cells) - 1:
        reach = at + 1
        for k in range(len(cells) - 1, at + 1, -1):
            if _clear_line(safe, cells[at], cells[k]):
                reach = k
                break
        out.append(grid.center(cells[reach]))
        at = reach
    return out


def visible(grid: Grid, cell: Cell, heading: float = 0.0, half_deg: float = 180.0) -> set[Cell]:
    """Hücreden görülecek bilinmeyen hücreler (kafesteki adlarıyla): RAYS yöne (360 tarama) ya da heading'in (kuzeyden
    saat yönünde) iki yanına half_deg'lik dilime SEE_M'ye kadar ışın; dolu hücrede ya da uçuş bandındaki engelde ışın
    durur."""
    rows, cols = grid.state.shape
    angles = np.linspace(0.0, 2.0 * np.pi, RAYS, endpoint=False)  # doğudan saat tersine (sin: kuzey, cos: doğu)
    if half_deg < 180.0:
        compass = (90.0 - np.degrees(angles)) % 360.0
        angles = angles[np.abs((compass - heading + 180.0) % 360.0 - 180.0) <= half_deg]
    reach = np.arange(1, int(SEE_M / grid.cell) + 1)
    ri = np.rint(cell[0] + np.sin(angles)[:, None] * reach).astype(np.int64)
    rj = np.rint(cell[1] + np.cos(angles)[:, None] * reach).astype(np.int64)
    inside = (ri >= 0) & (ri < rows) & (rj >= 0) & (rj < cols)
    ci, cj = np.clip(ri, 0, rows - 1), np.clip(rj, 0, cols - 1)
    kinds = np.where(inside, grid.state[ci, cj], OCCUPIED)
    blocked = (kinds == OCCUPIED) | (grid.walls[ci, cj] < 0)
    open_ = np.cumsum(blocked, axis=1) == 0  # ışın henüz bir engele çarpmadı
    seen = open_ & (kinds == UNKNOWN)
    return {grid.key((int(i), int(j))) for i, j in zip(ri[seen].tolist(), rj[seen].tolist(), strict=True)}


def gains(grid: Grid, cells: list[Cell], hopeless: set[Cell] | frozenset[Cell] = frozenset()) -> Floats:
    """Her adaydan 360 taramayla görülecek bilinmeyen alan, m²; umutsuz hücreler sayılmaz."""
    return np.array([len(visible(grid, cell) - hopeless) * grid.cell**2 for cell in cells])


def best_stop(
    grid: Grid,
    here: Point,
    home: Point,
    remaining_s: float,
    speed: float = SPEED_MPS,
    scan_s: float = SCAN_S,
    hopeless: set[Cell] | frozenset[Cell] = frozenset(),
    visited: tuple[Point, ...] = (),
) -> Stop | None:
    """Kazanç ÷ süre en büyük durak; adaya gidip tarayıp başlangıca dönmek remaining_s'ye RESERVE_S payla sığmalı;
    önceki duraklara (visited) REVISIT_M'den yakın aday sayılmaz."""
    start, back_to = grid.cell_of(here), grid.cell_of(home)
    mask = passable(grid, start, back_to)
    to_here, previous = distances(grid, start, mask)
    to_home, _ = distances(grid, back_to, mask)
    safe = grid.safe
    candidates = [
        (int(i), int(j))
        for i, j in zip(*np.nonzero(safe), strict=True)
        if i % STRIDE == 0
        and j % STRIDE == 0
        and np.isfinite(to_here[i, j])
        and np.isfinite(to_home[i, j])
        and all(math.dist(grid.center((int(i), int(j))), point) >= REVISIT_M for point in visited)
    ]
    if not candidates:
        return None
    seen = gains(grid, candidates, hopeless)
    best: Stop | None = None
    for (i, j), gain in zip(candidates, seen, strict=True):
        travel = float(to_here[i, j]) / speed
        back = float(to_home[i, j]) / speed
        if gain < MIN_GAIN_M2 or travel + scan_s + back + RESERVE_S > remaining_s:
            continue
        score = gain / (travel + scan_s)
        if best is None or score > best.score:
            east, north = grid.center((i, j))
            path = shorten(grid, path_to(grid, previous, (i, j)), mask)
            best = Stop((east, north, grid.up), float(gain), travel, path, score)
    return best


def route(grid: Grid, here: Point, goal: Point) -> list[Point]:
    """here'den goal'e geçilebilir hücrelerde kısaltılmış yol. goal'e ulaşılamıyorsa ulaşılabilen hücrelerden goal'e en
    yakınına: başlangıca dönüşte başlangıcın hücresi haritada 0,8 m kuralını tutmayabilir (0,2 m'lik ızgara ve küp payı
    yüzünden gerçekte ~0,9 m'lik açıklık 0,7 görünür; simülasyon, 2026-12-16), drone yine de oraya en yakın güvenli yere
    döner. Hiçbir yere gidilemiyorsa yol yalnız drone'un yeridir."""
    start, target = grid.cell_of(here), grid.cell_of(goal)
    mask = passable(grid, start, target)
    dist, previous = distances(grid, start, mask)
    if not np.isfinite(dist[target]):
        rows, cols = np.nonzero(np.isfinite(dist))  # drone'un hücresi hep içinde (uzaklığı 0)
        nearest = int(np.argmin(np.hypot(rows - target[0], cols - target[1])))
        target = (int(rows[nearest]), int(cols[nearest]))
    return shorten(grid, path_to(grid, previous, target), mask)


def _clear_line(safe: npt.NDArray[np.bool_], a: Cell, b: Cell) -> bool:
    """a'dan b'ye doğru çizgi yalnız güvenli hücrelerden geçiyor mu (yarım hücre arayla örneklenir)."""
    count = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2 + 1
    rows = np.rint(np.linspace(a[0], b[0], count)).astype(np.int64)
    cols = np.rint(np.linspace(a[1], b[1], count)).astype(np.int64)
    return bool(safe[rows, cols][1:].all())  # başlangıç hücresi güvenli olmayabilir (drone oradadır)


# --- Curious kipi: FUEL'in katmanları (sınır kümeleri, bakış noktaları, global tur, yerel inceltme) ---

FOV_DEG = 67.0  # kameranın yatay görüşü (kalibrasyon: 2·atan(640 / 963))
VIEW_MIN_M, VIEW_MAX_M = 1.0, 3.0  # bakış noktası kümenin ortasına bu aralıkta uzak (Nested yakında ve uzakta kaba)
VIEW_STRIDE = 3  # bakış noktası adayları her bu kadar hücreden biri (0,6 m arayla)
CLUSTER_M = 2.0  # küme bundan geniş yayılıyorsa ikiye bölünür (FUEL: büyük kümeler bölünür)
MIN_CLUSTER = 3  # bundan az hücreli küme sayılmaz (gürültü)
REFUSED_M = 0.5  # yolu kapanan bakış noktasının bu kadar yakınına yeniden gidilmez
VIEWPOINTS = 3  # kümenin en iyi kaç bakış noktası tutulur; yerel inceltme bunlardan seçer
REFINE = 3  # turun ilk kaç kümesi yerelde inceltilir (FUEL gibi)
EXACT_TOUR = 8  # bu kadar kümeye kadar tur tam çözülür (Held–Karp); fazlasında en yakın komşu + 2-opt
LOOK_S = 12.0  # bir kümeye bakmanın süresi: dönüş, süpürme, harita (simülasyonda ölçülecek)
SPAN_MAX_DEG = 40.0  # kümeyi görmek için yön en çok bu kadar sağa ve sola süpürülür
TURN_DPS = 20.0  # tur bedelinde yön değiştirmenin hızı (otopilotun dönüş hızı)


@dataclass(frozen=True)
class View:
    """Bir kümeye bakış: nokta, yön (kuzeyden saat yönünde), süpürme (yönün iki yanına) ve kazanç."""

    cell: Cell
    heading: float
    span: float
    gain_m2: float


@dataclass(frozen=True)
class Look:
    """Curious kipinde sonraki bakış."""

    position: tuple[float, float, float]
    heading: float
    span: float
    gain_m2: float
    travel_s: float
    path: list[Point]
    clusters: int  # haritadaki sınır kümesi (bilgi için)


def frontier_clusters(grid: Grid, hopeless: set[Cell] | frozenset[Cell] = frozenset()) -> list[list[Cell]]:
    """Sınır hücreleri (umutsuz olmayan bilinmeyene komşu boş hücreler), bağlı kümeler hâlinde; geniş küme bölünür."""
    unknown = grid.state == UNKNOWN
    if hopeless:
        base = grid.key((0, 0))
        for i, j in hopeless:
            ri, rj = i - base[0], j - base[1]
            if 0 <= ri < unknown.shape[0] and 0 <= rj < unknown.shape[1]:
                unknown[ri, rj] = False
    cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
    frontier = (grid.state == FREE) & ndimage.binary_dilation(unknown, structure=cross)
    labels, count = ndimage.label(frontier, structure=np.ones((3, 3), bool))
    out: list[list[Cell]] = []
    for k in range(1, count + 1):
        out += _split(np.argwhere(labels == k), grid.cell)
    return [cluster for cluster in out if len(cluster) >= MIN_CLUSTER]


def _split(cells: npt.NDArray[np.int64], cell: float) -> list[list[Cell]]:
    """Küme asıl ekseni boyunca CLUSTER_M'den genişse ortancasından ikiye bölünür (yinelenerek)."""
    points = cells.astype(np.float64) * cell
    centered = points - points.mean(axis=0)
    axis = np.linalg.svd(centered, full_matrices=False)[2][0] if len(cells) > 1 else np.array([1.0, 0.0])
    along = centered @ axis
    if np.ptp(along) <= CLUSTER_M or len(cells) < 2 * MIN_CLUSTER:
        return [[(int(i), int(j)) for i, j in cells]]
    middle = float(np.median(along))
    return _split(cells[along <= middle], cell) + _split(cells[along > middle], cell)


def _views(
    grid: Grid, cluster: list[Cell], reach: Floats, hopeless: set[Cell] | frozenset[Cell], refused: tuple[Point, ...]
) -> list[View]:
    """Kümenin en iyi VIEWPOINTS bakışı: kümenin ortasına VIEW_MIN_M–VIEW_MAX_M uzak, ulaşılabilir, güvenli hücrelerden;
    yön kümenin ortasına, süpürme kümenin açısal genişliğinin yarısı; kazanç dilimde görülecek bilinmeyen alan."""
    center = np.mean(np.array(cluster, np.float64), axis=0)
    rows, cols = np.mgrid[0 : grid.state.shape[0], 0 : grid.state.shape[1]]
    span_m = np.hypot(rows - center[0], cols - center[1]) * grid.cell
    ok = grid.safe & np.isfinite(reach) & (span_m >= VIEW_MIN_M) & (span_m <= VIEW_MAX_M)
    ok &= (rows % VIEW_STRIDE == 0) & (cols % VIEW_STRIDE == 0)
    for point in refused:  # yolu kapanmış bakış noktalarının çevresi
        i, j = grid.cell_of(point)
        ok &= np.hypot(rows - i, cols - j) * grid.cell > REFUSED_M
    members = np.array(cluster, np.float64)
    views = []
    for i, j in zip(*np.nonzero(ok), strict=True):
        bearings = np.degrees(np.arctan2(members[:, 1] - j, members[:, 0] - i)) % 360.0  # kuzeyden saat yönünde
        heading = float(np.degrees(np.arctan2(center[1] - j, center[0] - i)) % 360.0)
        offsets = (bearings - heading + 180.0) % 360.0 - 180.0
        span = float(min(SPAN_MAX_DEG, np.abs(offsets).max()))
        seen = visible(grid, (int(i), int(j)), heading, span + FOV_DEG / 2) - hopeless
        gain = len(seen) * grid.cell**2
        if gain >= MIN_GAIN_M2:
            views.append(View((int(i), int(j)), heading, span, gain))
    views.sort(key=lambda view: -view.gain_m2)
    return views[:VIEWPOINTS]


def _turn_s(a: float, b: float) -> float:
    return abs((b - a + 180.0) % 360.0 - 180.0) / TURN_DPS


def _tour(costs: Floats) -> list[int]:
    """Açık tur: 0. düğümden başlayıp her düğüme bir kez uğrayan en ucuz sıra (0 hariç düğümler). EXACT_TOUR düğüme
    kadar tam (Held–Karp), fazlasında en yakın komşu ve 2-opt."""
    n = len(costs) - 1
    if n == 0:
        return []
    if n <= EXACT_TOUR:
        best: dict[tuple[int, int], tuple[float, int]] = {(1 << k, k): (float(costs[0, k + 1]), -1) for k in range(n)}
        for size in range(2, n + 1):
            for subset in range(1 << n):
                if bin(subset).count("1") != size:
                    continue
                for last in range(n):
                    if not subset & (1 << last):
                        continue
                    rest = subset & ~(1 << last)
                    options = [
                        (best[(rest, k)][0] + float(costs[k + 1, last + 1]), k)
                        for k in range(n)
                        if rest & (1 << k) and (rest, k) in best
                    ]
                    if options:
                        best[(subset, last)] = min(options)
        full = (1 << n) - 1
        last = min(range(n), key=lambda k: best[(full, k)][0])
        order, subset = [], full
        while last >= 0:
            order.append(last)
            subset, last = subset & ~(1 << last), best[(subset, last)][1]
        return [k + 1 for k in reversed(order)]
    order, left = [], set(range(1, n + 1))
    at = 0
    while left:
        at = min(left, key=lambda k: costs[at, k])
        order.append(at)
        left.remove(at)
    improved = True
    while improved:  # 2-opt: iki kenarı değiş tokuş et, aradaki sırayı ters çevir; kısalmıyorsa dur
        improved = False
        for a in range(len(order) - 1):
            for b in range(a + 1, len(order)):
                walk = [0, *order]
                tail = b + 2 < len(walk)
                before = costs[walk[a], walk[a + 1]] + (costs[walk[b + 1], walk[b + 2]] if tail else 0.0)
                after = costs[walk[a], walk[b + 1]] + (costs[walk[a + 1], walk[b + 2]] if tail else 0.0)
                if after + 1e-9 < before:
                    order[a : b + 1] = reversed(order[a : b + 1])
                    improved = True
    return order


def next_look(
    grid: Grid,
    here: Point,
    home: Point,
    heading: float,
    remaining_s: float,
    hopeless: set[Cell] | frozenset[Cell] = frozenset(),
    speed: float = SPEED_MPS,
    refused: tuple[Point, ...] = (),
) -> Look | None:
    """Curious kipinde sonraki bakış (FUEL'in katmanları): sınır kümeleri ve en iyi bakışları; bütün kümeleri dolaşan
    en ucuz tur (bedel: yol ÷ hız + yön değişimi ÷ dönüş hızı); turun ilk REFINE kümesinin bakışları yerelde
    inceltilir. Koşul: bakışa gidip bakıp başlangıca dönmek kalan süreye RESERVE_S payla sığmalı; turun başı sığmazsa
    sıradaki denenir. refused: giderken yolu kapanan bakış noktaları; REFUSED_M yakınları seçilmez."""
    start, back_to = grid.cell_of(here), grid.cell_of(home)
    mask = passable(grid, start, back_to)
    reach, previous = distances(grid, start, mask)
    to_home, _ = distances(grid, back_to, mask)
    clusters = frontier_clusters(grid, hopeless)
    options = [(views, cluster) for cluster in clusters if (views := _views(grid, cluster, reach, hopeless, refused))]
    if not options:
        return None
    nodes = [View(start, heading, 0.0, 0.0)] + [views[0] for views, _ in options]
    paths = [distances(grid, node.cell, mask)[0] for node in nodes]
    costs = np.array(
        [[paths[a][b.cell] / speed + _turn_s(nodes[a].heading, b.heading) for b in nodes] for a in range(len(nodes))]
    )
    order = _tour(costs)
    head = _refine(grid, mask, nodes[0], [options[k - 1][0] for k in order[:REFINE]], speed)
    for view in [head, *(nodes[k] for k in order[1:])]:
        travel = float(reach[view.cell]) / speed
        if travel + LOOK_S + float(to_home[view.cell]) / speed + RESERVE_S > remaining_s:
            continue
        east, north = grid.center(view.cell)
        path = shorten(grid, path_to(grid, previous, view.cell), mask)
        return Look((east, north, grid.up), view.heading, view.span, view.gain_m2, travel, path, len(options))
    return None


def _refine(grid: Grid, mask: npt.NDArray[np.bool_], start: View, layers: list[list[View]], speed: float) -> View:
    """Turun ilk kümelerinde bakışlar arasından en ucuz zinciri seçer (katmanlı en kısa yol): her katmanda her bakış
    için en ucuz bedel ve ona giden zincirin ilk bakışı tutulur; sonunda en ucuz zincirin ilk bakışı döner."""
    previous: list[View] = [start]
    best: dict[Cell, tuple[float, View]] = {start.cell: (0.0, start)}
    for depth, layer in enumerate(layers):
        reach = {view.cell: distances(grid, view.cell, mask)[0] for view in previous}
        current: dict[Cell, tuple[float, View]] = {}
        for view in layer:
            for before in previous:
                moving = float(reach[before.cell][view.cell]) / speed + _turn_s(before.heading, view.heading)
                cost = best[before.cell][0] + moving
                first = view if depth == 0 else best[before.cell][1]
                if view.cell not in current or cost < current[view.cell][0]:
                    current[view.cell] = (cost, first)
        previous, best = layer, current
    return min(best.values(), key=lambda item: item[0])[1]
