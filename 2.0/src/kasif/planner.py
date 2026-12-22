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
Güvenli hücre: boş; yatayda engelden en az CLEARANCE_M, her yönde en az NEAR_M; bilinmeyenden en az SHORE_M; altında
OVER_M'den yakın eşya yok (low). Drone masanın üstünden geçer (sahibinin gözlemi, 2026-12-20: "ne brave ne de curious
kırmızı masanın üstünden uçmaya cesaret edemedi"); üstü drone'a OVER_M'den yakın eşyanın (dolap, raf) yanından dolanır.
Masanın kenarında iki huy var: DJI yüksekliği alttaki yüzeye bakarak tuttuğu için kendiliğinden alçalabiliyor (otopilot
yüksekliği altimetre ve ToF'la tutar: kasif.autopilot._climb) ve hızı alttaki yüzeye uzaklıkla ölçeklediği için kısa
süre komuttan hızlı gidiyor (ortanca 1,5, en çok 1,9 kat; 2026-12-19). Önceden eşyanın üstünden hiç geçilmiyordu; bu
salonda ulaşılan alanı 29'dan 17 m²'ye indiriyordu. Yol yalnız güvenli hücrelerden geçer: drone bilinmeyene girmez,
bilinmeyenin kıyısında yavaşlamaz. Tek ayrık: drone'un bulunduğu yerin (ve başlangıcın) ESCAPE_M çevresinde bilinmeyene
yakınlık aranmaz, engele de o yerden daha yakın olmamak yeter
(passable). Drone zaten orada; kamera yalnız önünü gördüğü için yanı başında görülmemiş küçük cepler kalabiliyor (ICL'de
pencereye doğru), sınırın içine sürüklenmiş de olabilir (ikinci gerçek uçuşta masanın dibinde kalan drone keşfi 518 s
kala bırakmıştı): yerinden çıkabilsin.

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

Yüzey turu (next_detail; sahibinin gözlemi, 2026-12-19: şatonun bir yanı "jagged" ve boşluklu kalmış, drone oraya
hiç gitmemişti). Yukarıdaki iki kip yalnız uçuş yüksekliğindeki kesite bakar: kesitte bilinmeyen kalmayınca keşif
biterdi, zemindeki delik ve yalnız uzaktan görülmüş (kaba) duvar sayılmazdı. Süre kaldıkça eksik sütunlara (weak)
gidilir: altında hiç yüzey görülmemiş boş hücre ya da en yakın DETAIL_M'den uzaktan görülmüş yüzey. Bakış noktaları
curious kipindeki gibi bulunur; sıra turla değil kazanç ÷ süreyle seçilir: eksiklerin hepsine yetecek süre yoktur, önce
büyük delikler kapansın.

Yol (route): güvenli hücrelerde en kısa yol (Dijkstra, 8 komşu), sonra doğru çizgiyle kısaltılır (güvenli kaldıkça)."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy import ndimage, sparse
from scipy.sparse import csgraph

from kasif.mapping import FREE, OCCUPIED, UNKNOWN

Floats = npt.NDArray[np.float64]
Cell = tuple[int, int]  # (satır: kuzey, sütun: doğu)
Point = tuple[float, float]  # (doğu, kuzey), m

CELL_M = 0.2  # kesitin hücresi
SAMPLES = 3  # hücrenin durumu bu kadar × bu kadar noktadan
RANGE_M = 8.0  # kesit drone'dan her yönde bu kadar uzanır
CLEARANCE_M = 0.8  # yatayda engelden en az (sahibinin sınırı, 2026-12-13)
BAND_M = 0.3  # uçuş yüksekliğinin bu kadar altı ve üstündeki engeller yatay uzaklığa girer
RAISED_M = 0.4  # zeminden bundan yüksek yüzey eşyadır: üstünden ancak OVER_M yukarıdan geçilir
LEAVE_M = 1.0  # drone eşyanın üstündeyse o eşyanın bu kadar yakını serbest: oradan inebilsin
NEAR_M = 0.5  # her yönde (3B) engelden en az: emniyetin "yavaşla" eşiği
OVER_M = 0.5  # eşyanın üstünden en az bu kadar yukarıdan geçilir (DJI 0,5 m'de alçalmayı durdurur; brave'de de)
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

DETAIL_M = 3.0  # yüzey bundan yakından görülmediyse eksik: derinliğin hatası uzaklıkla büyür
DETAIL_UP_M = 0.7  # eksikler zeminden, uçuş yüksekliğinin bu kadar üstüne dek aranır (kamera düz bakarken gördüğü)
DETAIL_STEP_M = 0.08  # sütunda sorulan noktaların arası (haritanın kutusu)
DETAIL_GAIN_M2 = 0.4  # bundan az eksik gösterecek bakışa gidilmez (duvarda 2 m, zeminde 0,4 m²'lik delik)
DETAIL_S = 30.0  # bir eksiğe bakmanın süresi (iki eğim, geniş kümede üç yön)

LOOK_NEAR_M, LOOK_FAR_M = 0.6, 3.0  # bir bakışın göstereceği yer: kameradan bu aralıkta (unseen)

StateQuery = Callable[[Floats], npt.NDArray[np.int8]]


@dataclass(frozen=True)
class Margins:
    """Güvenli hücrenin en az uzaklıkları, m."""

    walls: float  # yatayda engelden
    near: float  # her yönde (3B) engelden
    shore: float  # bilinmeyenden


CAREFUL = Margins(CLEARANCE_M, NEAR_M, SHORE_M)  # 360 ve curious
# Brave: ~1 m'lik geçitten geçer (salondaki 1,07 m'lik geçit haritada 0,42 çıkıyor). Drone'un yarı genişliği 0,18 m.
# Yatay uzaklık ayrıca aranmaz: hücreden hücreye ölçülür, 0,1 m eksik çıkar; 3B uzaklık onu da kapsar
BOLD = Margins(0.0, 0.35, 0.4)
TOLL = 3.0  # brave: engele yakın hücrenin yolu bu kata dek uzun sayılır; yol geçidin ortasından, açıkta uzaktan gider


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
    unseen: Floats  # kesitte (brave'de uçuş bandında) en yakın bilinmeyen hücreye uzaklık, m
    low: npt.NDArray[np.bool_]  # altında OVER_M'den yakın eşya (üstünde durulan eşyanın LEAVE_M yakını sayılmaz)
    margins: Margins = CAREFUL

    @property
    def safe(self) -> npt.NDArray[np.bool_]:
        free, m = (self.state == FREE) & ~self.low, self.margins
        safe: npt.NDArray[np.bool_] = free & (self.walls >= m.walls) & (self.clear >= m.near) & (self.unseen >= m.shore)
        return safe

    @property
    def room(self) -> Floats | None:
        """Brave'in yolu bunu büyük tutmaya çalışır: engele uzaklık (CLEARANCE_M'den genişi eşit). Öbür kipte None."""
        return None if self.margins is CAREFUL else np.minimum(self.clear, CLEARANCE_M)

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
    floor: float = math.inf,
    margins: Margins = CAREFUL,
) -> Grid:
    """here'in (doğu, kuzey, yukarı) çevresinde, onun yüksekliğinde haritanın kesiti. reach (doğu, kuzey; keşifte
    başlangıç) verilirse kesit onu da REACH_MARGIN_M payla kapsar: kesitin dışındaki nokta cell_of'ta kenara kırpılır,
    dönüşün süresi kenardan ölçülür ve dönüş yolu kenarda biterdi. floor: zeminin yüksekliği (yukarı); bilinmiyorsa
    (sonsuz) eşyanın üstü sorulmaz."""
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
    # brave bilinmeyenin dibinde uçar: emniyet gibi bandın tamamına bakılır, yoksa planladığı yolu kendisi kapalı bulur
    unknown = (kinds == UNKNOWN).any(axis=(0, -1)) if margins is BOLD else grid == UNKNOWN
    unseen = ndimage.distance_transform_edt(~unknown) * cell if unknown.any() else np.full((n, n), np.inf)
    low = np.zeros((n, n), bool)
    lowest = max(floor + RAISED_M, up - OVER_M)  # bunun altında kalan eşyanın üstünden geçilir
    under = np.arange(lowest, up - BAND_M, DETAIL_STEP_M) if math.isfinite(floor) else np.zeros(0)
    if len(under):
        column = np.stack(np.broadcast_arrays(sub_e[..., None], sub_n[..., None], under), axis=-1)
        low = (np.asarray(state(column.reshape(-1, 3))) == OCCUPIED).reshape(n, n, -1).any(axis=-1)
    far = np.asarray(walls, np.float64), clear, np.asarray(unseen, np.float64)
    out = Grid(corner, cell, up, grid, *far, low, margins)
    labels, _ = ndimage.label(low, structure=np.ones((3, 3), bool))
    i, j = out.cell_of((east, north))
    if labels[i, j]:
        low[(labels == labels[i, j]) & (np.hypot(rows - i, cols - j) * cell <= LEAVE_M)] = False
    return out


def passable(grid: Grid, *anchors: Cell) -> npt.NDArray[np.bool_]:
    """Geçilebilir hücreler: güvenliler ve anchors'ın (drone'un yeri, başlangıç) ESCAPE_M çevresindeki boş hücrelerden
    bilinmeyene yakın olanlarla engele anchor'ın kendisinden yakın olmayanlar."""
    rows, cols = np.mgrid[0 : grid.state.shape[0], 0 : grid.state.shape[1]]
    out, m = grid.safe, grid.margins
    for i, j in anchors:
        near = np.hypot(rows - i, cols - j) * grid.cell <= ESCAPE_M
        roomy = (grid.walls >= min(m.walls, grid.walls[i, j])) & (grid.clear >= min(m.near, grid.clear[i, j]))
        out |= near & roomy & (grid.state == FREE) & ~grid.low
    return out


def distances(grid: Grid, start: Cell, mask: npt.NDArray[np.bool_]) -> tuple[Floats, npt.NDArray[np.int64]]:
    """Geçilebilir hücrelerde (mask) start'tan her hücreye en kısa yolun boyu (m; ulaşılamayana sonsuz; brave'de engele
    yakın parça TOLL'la uzun sayılır) ve önceki hücre (düz sırayla; yoksa −1). Başlangıç hücresi geçilebilir olmasa da
    çıkılabilir (drone oradadır)."""
    rows, cols = grid.state.shape
    leave = mask.copy()
    leave[start] = True
    toll = np.ones(mask.shape) if grid.room is None else 1.0 + TOLL * (1.0 - grid.room / CLEARANCE_M)
    index = np.arange(rows * cols).reshape(rows, cols)
    here, there, costs = [], [], []
    for di, dj in ((di, dj) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj):
        a = slice(max(0, -di), rows - max(0, di)), slice(max(0, -dj), cols - max(0, dj))  # çıkılan hücreler
        b = slice(max(0, di), rows - max(0, -di)), slice(max(0, dj), cols - max(0, -dj))  # komşuları
        open_ = leave[a] & mask[b]
        if di and dj:  # köşeden kesme: iki yanı da güvenli olmalı
            open_ &= mask[a[0], b[1]] & mask[b[0], a[1]]
        here.append(index[a][open_])
        there.append(index[b][open_])
        costs.append(grid.cell * math.hypot(di, dj) * toll[b][open_])
    edges = (np.concatenate(costs), (np.concatenate(here), np.concatenate(there)))
    graph = sparse.csr_matrix(edges, shape=(rows * cols, rows * cols))
    dist, previous = csgraph.dijkstra(graph, indices=index[start], return_predecessors=True)
    return dist.reshape(rows, cols), np.where(previous < 0, -1, previous).astype(np.int64)


def _closest(reach: Floats, target: Cell) -> Cell:
    """target'ın kendisi; oraya ulaşılamıyorsa (reach sonsuz) ulaşılabilen hücrelerden ona en yakını. Başlangıcın
    hücresi sonradan çizilen bir engele 0,8 m'den yakın kalabilir; dönüş yolu yok sayılınca keşif 790 s kala bitmişti
    (2026-12-19)."""
    if np.isfinite(reach[target]):
        return target
    rows, cols = np.nonzero(np.isfinite(reach))  # drone'un hücresi hep içinde (uzaklığı 0)
    nearest = int(np.argmin(np.hypot(rows - target[0], cols - target[1])))
    return int(rows[nearest]), int(cols[nearest])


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
    room = grid.room
    out, at = [grid.center(cells[0])], 0
    while at < len(cells) - 1:
        reach = at + 1
        for k in range(len(cells) - 1, at + 1, -1):
            line = _line(cells[at], cells[k])
            if not mask[line].all():
                continue
            # brave: kısa yol, kısalttığından daha dar bir yerden geçmesin
            if room is None or room[line].min() >= min(room[cell] for cell in cells[at + 1 : k + 1]):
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
    to_home, _ = distances(grid, _closest(to_here, back_to), mask)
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


def route(grid: Grid, here: Point, goal: Point, shut: Sequence[Point] = ()) -> list[Point]:
    """here'den goal'e geçilebilir hücrelerde kısaltılmış yol; shut: giderken kapalı bulunan yerler, SHUT_M yakınından
    geçilmez. goal'e ulaşılamıyorsa ulaşılabilen hücrelerden goal'e en
    yakınına: başlangıca dönüşte başlangıcın hücresi haritada 0,8 m kuralını tutmayabilir (0,2 m'lik ızgara ve küp payı
    yüzünden gerçekte ~0,9 m'lik açıklık 0,7 görünür; simülasyon, 2026-12-16), drone yine de oraya en yakın güvenli yere
    döner. Hiçbir yere gidilemiyorsa yol yalnız drone'un yeridir."""
    start, target = grid.cell_of(here), grid.cell_of(goal)
    mask = passable(grid, start, target)
    rows, cols = np.mgrid[0 : mask.shape[0], 0 : mask.shape[1]]
    for i, j in map(grid.cell_of, shut):
        mask &= np.hypot(rows - i, cols - j) * grid.cell > SHUT_M
    dist, previous = distances(grid, start, mask)
    return shorten(grid, path_to(grid, previous, _closest(dist, target)), mask)


def _line(a: Cell, b: Cell) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
    """a'dan b'ye doğru çizginin hücreleri (yarım hücre arayla). a yok: drone oradadır, güvenli olmayabilir."""
    count = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2 + 1
    rows = np.rint(np.linspace(a[0], b[0], count)).astype(np.int64)
    cols = np.rint(np.linspace(a[1], b[1], count)).astype(np.int64)
    return rows[1:], cols[1:]


# --- Curious kipi: FUEL'in katmanları (sınır kümeleri, bakış noktaları, global tur, yerel inceltme) ---

FOV_DEG, FOV_UP_DEG = 67.0, 41.0  # kameranın yatay ve dikey görüşü (kalibrasyon: 2·atan(640 / 963), 2·atan(360 / 963))
VIEW_MIN_M, VIEW_MAX_M = 1.0, 3.0  # bakış noktası kümenin ortasına bu aralıkta uzak (Nested yakında ve uzakta kaba)
VIEW_STRIDE = 3  # bakış noktası adayları her bu kadar hücreden biri (0,6 m arayla)
CLUSTER_M = 2.0  # küme bundan geniş yayılıyorsa ikiye bölünür (FUEL: büyük kümeler bölünür)
MIN_CLUSTER = 3  # bundan az hücreli küme sayılmaz (gürültü)
SHUT_M = 0.3  # dönüşte kapalı bulunan yerin bu kadar yakınından geçilmez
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
    return _clusters(frontier, grid.cell)


def _clusters(cells: npt.NDArray[np.bool_], cell: float) -> list[list[Cell]]:
    """Hücrelerin bağlı kümeleri; geniş küme bölünür, küçük küme sayılmaz."""
    labels, count = ndimage.label(cells, structure=np.ones((3, 3), bool))
    out: list[list[Cell]] = []
    for k in range(1, count + 1):
        out += _split(np.argwhere(labels == k), cell)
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


def facing(grid: Grid, cell: Cell, heading: float, half_deg: float, targets: npt.NDArray[np.bool_]) -> set[Cell]:
    """Hücreden, heading'in iki yanına half_deg'lik dilimde DETAIL_M'ye dek görülecek eksik (targets) hücreler
    (kafesteki adlarıyla). Işın ilk dolu hücrede durur; o hücre de görülür (duvarın yüzü)."""
    angles = np.radians(heading + np.arange(-half_deg, half_deg + 1.0, 360.0 / RAYS))
    reach = np.arange(1, int(DETAIL_M / grid.cell) + 1)
    ri = np.rint(cell[0] + np.cos(angles)[:, None] * reach).astype(np.int64)
    rj = np.rint(cell[1] + np.sin(angles)[:, None] * reach).astype(np.int64)
    inside = (ri >= 0) & (ri < grid.state.shape[0]) & (rj >= 0) & (rj < grid.state.shape[1])
    ci, cj = np.where(inside, ri, 0), np.where(inside, rj, 0)
    solid = ~inside | (grid.state[ci, cj] != FREE)
    open_ = np.cumsum(solid, axis=1) - solid == 0  # önünde dolu hücre yok
    seen = inside & open_ & targets[ci, cj]
    return {grid.key((int(i), int(j))) for i, j in zip(ri[seen].tolist(), rj[seen].tolist(), strict=True)}


def _views(
    grid: Grid,
    cluster: list[Cell],
    reach: Floats,
    sight: Callable[[Cell, float, float], set[Cell]],
    least_m2: float,
    refused: tuple[Point, ...],
) -> list[View]:
    """Kümenin en iyi VIEWPOINTS bakışı: kümenin ortasına VIEW_MIN_M–VIEW_MAX_M uzak, ulaşılabilir, güvenli hücrelerden;
    yön kümenin ortasına, süpürme kümenin açısal genişliğinin yarısı; kazanç dilimde görülecek alan (sight: hücre, yön,
    yarı dilim → görülecek hücreler), en az least_m2."""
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
        gain = len(sight((int(i), int(j)), heading, span + FOV_DEG / 2)) * grid.cell**2
        if gain >= least_m2:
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
    to_home, _ = distances(grid, _closest(reach, back_to), mask)

    def sight(cell: Cell, heading: float, half: float) -> set[Cell]:
        return visible(grid, cell, heading, half) - hopeless

    clusters = frontier_clusters(grid, hopeless)
    options = [views for c in clusters if (views := _views(grid, c, reach, sight, MIN_GAIN_M2, refused))]
    if not options:
        return None
    nodes = [View(start, heading, 0.0, 0.0)] + [views[0] for views in options]
    paths = [distances(grid, node.cell, mask)[0] for node in nodes]
    costs = np.array(
        [[paths[a][b.cell] / speed + _turn_s(nodes[a].heading, b.heading) for b in nodes] for a in range(len(nodes))]
    )
    order = _tour(costs)
    head = _refine(grid, mask, nodes[0], [options[k - 1] for k in order[:REFINE]], speed)
    for view in [head, *(nodes[k] for k in order[1:])]:
        travel = float(reach[view.cell]) / speed
        if travel + LOOK_S + float(to_home[view.cell]) / speed + RESERVE_S > remaining_s:
            continue
        return _look(grid, previous, mask, view, travel, len(options))
    return None


# --- Brave kipi: başlangıçtan en uzağa götüren açıklık ---


def _bearing(a: Cell, b: Floats) -> float:
    """a hücresinden b'ye (satır, sütun) yön, kuzeyden saat yönünde °."""
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 360.0


AWAY_BACK = 0.8  # uzaklıktan, oraya gitmek için uçulacak yolun bu kadarı düşülür: önünde açıklık dururken geri dönmez.
# 0,5'te gerçek uçuşun haritasında önündeki 15 m²'lik alanı bırakıp 12 m gerideki 1 m²'lik cebe dönüyordu
AWAY_GAIN = 0.2  # açıklığın göstereceği her m², bu kadar metre uzaklığa denk: geniş açıklık dar cepten iyidir


def next_far(
    grid: Grid,
    here: Point,
    home: Point,
    remaining_s: float,
    hopeless: set[Cell] | frozenset[Cell] = frozenset(),
    speed: float = SPEED_MPS,
    refused: tuple[Point, ...] = (),
) -> Look | None:
    """Brave kipinde sonraki bakış: her sınır kümesine (açıklığa) ulaşılabilen en yakın hücre; aralarından başlangıca en
    uzak olan. Puan, m: başlangıçtan oraya yol − AWAY_BACK · şimdiki yerden yol − hücreden açıklığa kalan (çok kaldıysa
    oradan geçilemiyor, yalnız bakılır) + AWAY_GAIN · görülecek alan. Süre koşulu curious'taki gibi."""
    start, back_to = grid.cell_of(here), grid.cell_of(home)
    mask = passable(grid, start, back_to)
    reach, previous = distances(grid, start, mask)
    to_home, _ = distances(grid, _closest(reach, back_to), mask)
    rows, cols = np.mgrid[0 : grid.state.shape[0], 0 : grid.state.shape[1]]
    ok = mask & np.isfinite(reach)
    for point in refused:
        i, j = grid.cell_of(point)
        ok &= np.hypot(rows - i, cols - j) * grid.cell > REFUSED_M
    tight = CLEARANCE_M - np.minimum(grid.clear, CLEARANCE_M)  # duvar dibinde değil, az geride ama açıkta durup baksın
    clusters, best, travel = frontier_clusters(grid, hopeless), None, 0.0
    top = -math.inf
    for cluster in clusters:
        center = np.mean(np.array(cluster, np.float64), axis=0)
        gap = np.where(ok, np.hypot(rows - center[0], cols - center[1]) * grid.cell + tight, np.inf)
        i, j = (int(k) for k in np.unravel_index(int(np.argmin(gap)), gap.shape))
        if gap[i, j] > VIEW_MAX_M:
            continue
        beyond = visible(grid, (i, j), _bearing((i, j), center), 90.0) - hopeless
        if not beyond:
            continue
        heading = _bearing(grid.key((i, j)), np.mean(np.array(sorted(beyond), np.float64), axis=0))  # ardına bak
        gain = len(visible(grid, (i, j), heading, FOV_DEG / 2) - hopeless) * grid.cell**2
        seconds = float(reach[i, j]) / speed
        if gain < MIN_GAIN_M2 or seconds + LOOK_S + float(to_home[i, j]) / speed + RESERVE_S > remaining_s:
            continue
        score = float(to_home[i, j] - AWAY_BACK * reach[i, j] - gap[i, j]) + AWAY_GAIN * gain
        if score > top:
            top, best, travel = score, View((i, j), heading, 0.0, gain), seconds
    return None if best is None else _look(grid, previous, mask, best, travel, len(clusters))


def _look(
    grid: Grid,
    previous: npt.NDArray[np.int64],
    mask: npt.NDArray[np.bool_],
    view: View,
    travel: float,
    clusters: int,
) -> Look:
    """Seçilen bakış, yoluyla."""
    path = shorten(grid, path_to(grid, previous, view.cell), mask)
    position = (*grid.center(view.cell), grid.up)
    return Look(position, view.heading, view.span, view.gain_m2, travel, path, clusters)


def unseen(state: StateQuery, here: tuple[float, float, float], heading: float, pitch: float) -> float:
    """here'den heading yönüne (kuzeyden saat yönünde °) ve pitch eğimine (yukarı artı) bakışın yeni yer gösterecek
    payı: görüş alanındaki ışınlardan, ilk dolu kutuya ya da LOOK_FAR_M'ye varmadan bilinmeyene girenlerin oranı."""
    yaw, tilt = math.radians(heading), math.radians(pitch)
    ahead = np.array([math.cos(tilt) * math.sin(yaw), math.cos(tilt) * math.cos(yaw), math.sin(tilt)])
    right = np.array([math.cos(yaw), -math.sin(yaw), 0.0])
    up = np.cross(right, ahead)
    aside, above = (np.tan(np.radians(np.linspace(-0.4, 0.4, 9) * fov)) for fov in (FOV_DEG, FOV_UP_DEG))
    rays = (ahead + aside[:, None, None] * right + above[None, :, None] * up).reshape(-1, 3)
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    reach = np.arange(LOOK_NEAR_M, LOOK_FAR_M, DETAIL_STEP_M)
    points = np.asarray(here) + rays[:, None, :] * reach[:, None]
    kinds = np.asarray(state(points.reshape(-1, 3))).reshape(len(rays), len(reach))
    unknown, solid = kinds == UNKNOWN, kinds == OCCUPIED
    first = np.where(unknown.any(axis=1), unknown.argmax(axis=1), len(reach))
    wall = np.where(solid.any(axis=1), solid.argmax(axis=1), len(reach))
    return float(np.mean(first < wall))


def weak_cells(
    grid: Grid, state: StateQuery, closest: Callable[[Floats], Floats], floor: float
) -> npt.NDArray[np.bool_]:
    """Eksik hücreler: sütununda (floor'dan uçuş yüksekliğinin DETAIL_UP_M üstüne) hiç yüzey olmayan boş hücre (zemini
    görülmemiş delik) ya da yüzeyinin yarısı bile DETAIL_M'den yakından görülmemiş hücre. floor: zeminin yüksekliği
    (yukarı)."""
    rows, cols = np.nonzero(grid.state != UNKNOWN)
    heights = np.arange(floor - 2 * DETAIL_STEP_M, grid.up + DETAIL_UP_M, DETAIL_STEP_M)
    east, north = grid.corner[0] + cols * grid.cell, grid.corner[1] + rows * grid.cell
    quarter = grid.cell / 4
    points = np.stack(
        [
            np.stack(np.broadcast_arrays((east + a)[:, None], (north + b)[:, None], heights), axis=-1)
            for a, b in ((-quarter, -quarter), (quarter, quarter), (-quarter, quarter), (quarter, -quarter))
        ],
        axis=1,
    )  # (hücre, 4 nokta, yükseklik, 3)
    solid = (np.asarray(state(points.reshape(-1, 3))) == OCCUPIED).reshape(points.shape[:-1])
    asked = np.zeros(solid.shape, bool)
    asked[:, :2, ::3] = solid[:, :2, ::3]  # uzaklık seyrek sorulur: bütün karelere bakmak pahalı
    near = np.zeros(solid.shape, bool)
    near[asked] = closest(points[asked]) <= DETAIL_M
    count = asked.sum(axis=(1, 2))
    far = (count > 0) & (near.sum(axis=(1, 2)) < count / 2)
    low = heights < grid.up - BAND_M
    hole = (grid.state[rows, cols] == FREE) & ~solid[:, :, low].any(axis=(1, 2))
    out = np.zeros(grid.state.shape, bool)
    out[rows, cols] = far | hole
    return out


def next_detail(
    queries: tuple[StateQuery, Callable[..., Floats], Callable[[Floats], Floats]],
    here: tuple[float, float, float],
    home: Point,
    floor: float,
    heading: float,
    remaining_s: float,
    tried: set[Cell] | frozenset[Cell] = frozenset(),
    refused: tuple[Point, ...] = (),
) -> tuple[Look, set[Cell]] | None:
    """Yüzey turunda sonraki bakış ve orada görülecek eksik hücreler; eksik kalmadıysa ya da süre yetmiyorsa None.
    queries: haritanın sorguları (state, clearance, closest; kasif.station). tried: yeterince bakılmış hücreler
    (yakından bakılınca da yüzey vermeyen yer: cam, siyah eşya)."""
    state, clearance, closest = queries
    grid = survey(state, clearance, here, reach=home, floor=floor)
    weak = weak_cells(grid, state, closest, floor)
    for i, j in np.argwhere(weak).tolist():
        if grid.key((i, j)) in tried:
            weak[i, j] = False
    start, back_to = grid.cell_of(here[:2]), grid.cell_of(home)
    mask = passable(grid, start, back_to)
    reach, previous = distances(grid, start, mask)
    to_home, _ = distances(grid, _closest(reach, back_to), mask)

    def sight(cell: Cell, heading: float, half: float) -> set[Cell]:
        return facing(grid, cell, heading, half, weak)

    clusters, best = _clusters(weak, grid.cell), (0.0, 0.0, View(start, heading, 0.0, 0.0))
    for view in (v for cluster in clusters for v in _views(grid, cluster, reach, sight, DETAIL_GAIN_M2, refused)):
        travel = float(reach[view.cell]) / SPEED_MPS + _turn_s(heading, view.heading)
        if travel + DETAIL_S + float(to_home[view.cell]) / SPEED_MPS + RESERVE_S <= remaining_s:
            best = max(best, (view.gain_m2 / (travel + DETAIL_S), travel, view), key=lambda option: option[0])
    rate, travel, view = best
    if rate == 0.0:
        return None
    look = _look(grid, previous, mask, view, travel, len(clusters))
    return look, sight(view.cell, view.heading, view.span + FOV_DEG / 2)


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
