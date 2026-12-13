"""Poz grafiği, Faz 5b (karar 0012; docs/bilesenler/POZ_GRAFIGI.md).

Benzetme: anahtar kareler boncuk, aralarındaki ölçümler yay. Zincirin her ölçümü (yeni karenin çapasına göre yeri) iki
boncuğu bağlayan bir yaydır; döngü (eski bir yeri tanımak) uzak iki boncuğu bağlar. Boncuklar bütün yayların
gerginliği en aza inecek biçimde yerleşir: döngünün gösterdiği kayma aradaki bütün yola dağılır. Yanlış döngünün yayı
kırılabilir (GNC-TLS; Yang ve ark. 2020, Map2SLAM'deki gibi): zincirle ve öbür döngülerle çelişen yayın ağırlığı adım
adım sıfıra iner; ağırlığı yarının altına düşen döngü atılır.

Çapalar tek boncuğu dünyaya bağlayan yaylardır (dünyanın yukarısı verilince):
- yükseklik: kameranın zeminden yüksekliği (ToF ve algılayıcının kameraya uzaklığı); bütün uçuşta tek zemin, zeminin
  düzeyi de çözülür (sahibinin kararı, 2026-12-09);
- yön: dünyanın yukarısı çevresindeki dönüş (pusula; sahibinin isteği, 2026-12-09);
- eğim: yatay eksenler çevresindeki dönüş (yerçekimi: gimbal yerçekimine göre dengelenir; öneri).
Çapalar gürbüzdür (Huber): sınırın ötesindeki hata doğrusal sayılır; ToF'un eşyanın üstüne düşmesi zinciri bozmasın.

Hesap: her düğüm bir SE(3) pozu (kameradan dünyaya); ölçek metrik olduğu için Sim(3) gerekmiyor (Nested her pencerenin
ölçeğini ayrı bulur, ölçek hatası birikmez). Kenarın hatası E = Z⁻¹ · Ta⁻¹ · Tb (Z: ölçülen, b'nin a'ya göre pozu); hata
vektörü (E'nin yeri, E'nin dönmesinin logaritması), bilgi matrisiyle (6 × 6; yer, dönme) tartılır. Gauss-Newton
(Levenberg-Marquardt sönümlemesiyle): pozlar kendi çerçevelerinde küçük adımlarla düzeltilir; normal denklemler seyrek
matrisle çözülür (scipy; her yay yalnız iki düğümü bağlar). Yoğun matrisle 400 düğümde her adım 0,45 s sürüyordu;
uçuş uzadıkça kübü kadar büyür (2026-12-12; POZ_GRAFIGI.md, "Çözümün süresi"). İlk düğüm sabittir; ona bağlı olmayan
düğümler çözülmez."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy.sparse import linalg

from kasif.engine import Floats

TLS_CHI2 = 16.81  # döngünün (bilgiyle tartılmış) hatasının karesi bundan büyükse aykırı: 6 serbestlikte χ²'nin %99'u
GNC_STEP = 1.4  # GNC'nin μ'sü her aşamada bu kat büyür (Yang ve ark. 2020)
GNC_STAGES = 100  # en çok aşama
KEEP = 0.5  # GNC'den sonra ağırlığı bundan küçük döngü atılır (Map2SLAM)
HUBER = 2.0  # çapalar: tartılmış hata bundan (σ'nın katı) büyükse doğrusal sayılır
ITERATIONS = 30  # bir çözümde en çok Gauss-Newton adımı
STAGE_ITERATIONS = 5  # GNC'nin her aşamasında en çok adım (bir önceki aşamanın çözümünden başlar)
SETTLED = 1e-3  # GNC: ağırlıklar bir aşamada bundan az değişince durur
STEP_TOL = 1e-7  # adım bundan küçükse çözüm durur
LOOP = "döngü"


@dataclass
class Edge:
    """İki düğüm arasındaki ölçüm (yay)."""

    a: int
    b: int
    measured: Floats  # 4 × 4: b'nin a'ya göre pozu (b'nin kamerasından a'nın kamerasına)
    information: Floats  # 6 × 6, sıra: yer (3), dönme (3); kovaryansın tersi
    kind: str  # "zincir", "köprü" ya da "döngü" (yalnız döngü kırılabilir)
    weight: float = 1.0  # döngünün GNC ağırlığı: 1 tam, 0 atıldı


@dataclass(frozen=True)
class Height:
    """Yükseklik çapası: kameranın zeminden yüksekliği, m."""

    node: int
    value: float
    sigma: float


@dataclass(frozen=True)
class Attitude:
    """Yön ve eğim çapası: kameranın dünyadaki yönü (gimbalden). σ'lar radyan; None o çapanın olmadığını söyler."""

    node: int
    rotation: Floats  # 3 × 3, kameradan dünyaya
    yaw_sigma: float | None
    tilt_sigma: float | None


@dataclass(frozen=True)
class Solution:
    """Bir çözümün özeti."""

    iterations: int  # toplam Gauss-Newton adımı
    stages: int  # GNC aşaması (döngü yoksa ya da hepsi tutuyorsa 0)
    cost: float  # sondaki toplam hata (tartılmış, karesi)
    moved_m: float  # düğümlerin en büyük yer değişimi
    turned_deg: float  # ... yön değişimi
    rejected: list[Edge]  # GNC'nin attığı döngüler


class PoseGraph:
    """Anahtar karelerin poz grafiği. up: dünyanın yukarısı (birim vektör); çapalar için gerekli."""

    def __init__(self, up: Floats | None = None) -> None:
        self.up = None if up is None else np.asarray(up, np.float64) / np.linalg.norm(up)
        self.poses: dict[int, Floats] = {}  # düğüm → kameradan dünyaya
        self.edges: list[Edge] = []
        self.heights: list[Height] = []
        self.attitudes: list[Attitude] = []
        self.floor: float | None = None  # zeminin düzeyi (dünyada, up boyunca); ilk yükseklik çapasıyla bulunur
        self.first: int | None = None  # sabit düğüm

    def add(self, node: int, pose: Floats) -> None:
        """Düğüm ekler (ilki sabit kalır). pose: kameradan dünyaya ilk tahmin."""
        if self.first is None:
            self.first = node
        self.poses[node] = np.asarray(pose, np.float64).copy()

    def link(self, a: int, b: int, measured: Floats, information: Floats, kind: str = "zincir") -> Edge:
        """İki düğüm arasına yay. measured: b'nin a'ya göre pozu; information: 6 × 6 (yer, dönme)."""
        edge = Edge(a, b, np.asarray(measured, np.float64), np.asarray(information, np.float64), kind)
        self.edges.append(edge)
        return edge

    def anchor_height(self, node: int, value: float, sigma: float) -> None:
        """Yükseklik çapası: node'un kamerası zeminden value (m) yüksekte."""
        up = self._need_up()
        self.heights.append(Height(node, value, sigma))
        if self.floor is None and node in self.poses:
            self.floor = float(up @ self.poses[node][:3, 3]) - value

    def anchor_attitude(
        self, node: int, rotation: Floats, yaw_sigma: float | None = None, tilt_sigma: float | None = None
    ) -> None:
        """Yön (yaw_sigma) ve eğim (tilt_sigma) çapası: node'un kamerasının dünyadaki yönü rotation (3 × 3)."""
        self._need_up()
        if yaw_sigma is not None or tilt_sigma is not None:
            self.attitudes.append(Attitude(node, np.asarray(rotation, np.float64), yaw_sigma, tilt_sigma))

    def connected(self) -> set[int]:
        """İlk düğüme (ağırlığı sıfır olmayan yaylarla) bağlı düğümler."""
        if self.first is None:
            return set()
        neighbors: dict[int, list[int]] = defaultdict(list)
        for edge in self.edges:
            if edge.weight > 0 and edge.a in self.poses and edge.b in self.poses:
                neighbors[edge.a].append(edge.b)
                neighbors[edge.b].append(edge.a)
        seen, queue = {self.first}, deque([self.first])
        while queue:
            for other in neighbors[queue.popleft()]:
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
        return seen

    def error(self, edge: Edge) -> float:
        """Yayın tartılmış hatasının karesi (Mahalanobis), güncel pozlarda."""
        r, _, _ = edge_terms(self.poses[edge.a], self.poses[edge.b], edge.measured)
        return float(r @ edge.information @ r)

    def optimize(self, robust: bool = True) -> Solution:
        """Bütün pozları birlikte iyileştirir. robust: döngüler GNC-TLS'le seçilir (yanlışı atılır); değilse hepsi
        tam ağırlıkla. Önce önceki ağırlıklarla çözülür (yeni döngü tam ağırlıkla). Sınıflama tutarlıysa (kalan
        döngülerin hepsi tutuyor, atılanlar hâlâ tutmuyor) GNC'ye gerek yok; değilse bütün döngüler baştan
        değerlendirilir: önce atılan bir döngü yeni kanıtla geri gelebilir."""
        before = {node: pose.copy() for node, pose in self.poses.items()}
        loops = [edge for edge in self.edges if edge.kind == LOOP]
        if not robust:
            for edge in loops:
                edge.weight = 1.0
        iterations, stages = self._solve(), 0
        errors = [self.error(edge) for edge in loops]
        consistent = all((r2 <= TLS_CHI2) == (edge.weight > 0) for edge, r2 in zip(loops, errors, strict=True))
        if robust and loops and not consistent:
            for edge in loops:
                edge.weight = 1.0
            iterations += self._solve()
            errors = [self.error(edge) for edge in loops]
            mu = TLS_CHI2 / max(2 * max(errors) - TLS_CHI2, 1e-12)
            while max(errors) > TLS_CHI2 and stages < GNC_STAGES:
                weights = [tls_weight(r2, mu) for r2 in errors]
                change = max(abs(w - edge.weight) for w, edge in zip(weights, loops, strict=True))
                for edge, w in zip(loops, weights, strict=True):
                    edge.weight = w
                iterations += self._solve(STAGE_ITERATIONS)
                errors = [self.error(edge) for edge in loops]
                stages += 1
                if change < SETTLED and all(min(edge.weight, 1 - edge.weight) < 0.05 for edge in loops):
                    break
                mu *= GNC_STEP
            for edge in loops:
                edge.weight = 1.0 if edge.weight >= KEEP else 0.0
            iterations += self._solve()
        moved = [np.linalg.norm(self.poses[n][:3, 3] - before[n][:3, 3]) for n in before]
        turned = [_degrees(before[n][:3, :3].T @ self.poses[n][:3, :3]) for n in before]
        return Solution(
            iterations,
            stages,
            self._cost(),
            float(max(moved, default=0.0)),
            float(max(turned, default=0.0)),
            [edge for edge in loops if edge.weight == 0.0],
        )

    def _need_up(self) -> Floats:
        if self.up is None:
            raise ValueError("çapa için dünyanın yukarısı (up) gerekli")
        return self.up

    def _solve(self, limit: int = ITERATIONS) -> int:
        """Ağırlıklar sabitken en küçük kareler: Levenberg-Marquardt, en çok limit adım. Sonuç: adım sayısı."""
        connected = self.connected()
        free = sorted(connected - {self.first})
        index = {node: 6 * k for k, node in enumerate(free)}
        floor = 6 * len(free) if self.floor is not None and any(h.node in connected for h in self.heights) else None
        size = 6 * len(free) + int(floor is not None)
        if size == 0:
            return 0
        damping = 1e-4
        cost = self._cost()
        for step in range(1, limit + 1):
            hessian, gradient = self._normal(connected, index, floor, size)
            diagonal = hessian.diagonal()
            while True:
                damped = (hessian + sparse.diags(damping * diagonal + 1e-12)).tocsc()
                delta = np.asarray(linalg.spsolve(damped, -gradient), np.float64)
                saved = ({n: self.poses[n].copy() for n in free}, self.floor)
                self._apply(delta, index, floor)
                trial = self._cost()
                if trial <= cost:
                    cost, damping = trial, max(damping / 3, 1e-9)
                    break
                self.poses.update(saved[0])
                self.floor = saved[1]
                damping *= 4
                if damping > 1e8:
                    return step
            if np.linalg.norm(delta) < STEP_TOL:
                return step
        return limit

    def _normal(
        self, connected: set[int], index: dict[int, int], floor: int | None, size: int
    ) -> tuple[sparse.csc_matrix, Floats]:
        """Normal denklemler: Jᵀ·W·J (seyrek; her terimin blokları satır, sütun, değer üçlüleriyle toplanır, aynı yere
        düşenler toplanır) ve Jᵀ·W·r."""
        rows: list[Floats] = []
        cols: list[Floats] = []
        values: list[Floats] = []
        gradient = np.zeros(size)
        for blocks, r, information, _ in self._terms(connected, index, floor):
            for i, ji in blocks:
                left = ji.T @ information
                gradient[i : i + ji.shape[1]] += left @ r
                for j, jj in blocks:
                    block = left @ jj
                    rows.append(np.repeat(np.arange(i, i + block.shape[0]), block.shape[1]))
                    cols.append(np.tile(np.arange(j, j + block.shape[1]), block.shape[0]))
                    values.append(block.ravel())
        if not values:
            return sparse.csc_matrix((size, size)), gradient
        triplets = (np.concatenate(values), (np.concatenate(rows), np.concatenate(cols)))
        return sparse.coo_matrix(triplets, shape=(size, size)).tocsc(), gradient

    def _apply(self, delta: Floats, index: dict[int, int], floor: int | None) -> None:
        for node, i in index.items():
            pose = self.poses[node]
            moved = pose.copy()
            moved[:3, 3] = pose[:3, 3] + pose[:3, :3] @ delta[i : i + 3]
            moved[:3, :3] = pose[:3, :3] @ exp_so3(delta[i + 3 : i + 6])
            self.poses[node] = moved
        if floor is not None and self.floor is not None:
            self.floor += float(delta[floor])

    def _cost(self) -> float:
        """Toplam hata: yaylarda ağırlıkla tartılmış karesi, çapalarda Huber'in işlevi."""
        return sum(cost for _, _, _, cost in self._terms(self.connected(), {}, None))

    def _terms(
        self, connected: set[int], index: dict[int, int], floor: int | None
    ) -> Iterator[tuple[list[tuple[int, Floats]], Floats, Floats, float]]:
        """Her yayın ve çapanın hatası r, Jakobyenleri (değişkenin sırasıyla), normal denklemdeki tartısı ve hataya
        katkısı. index: serbest düğüm → değişkenin sırası (index'te olmayan düğüm sabit sayılır); floor: zeminin
        düzeyinin sırası (None: sabit)."""
        for edge in self.edges:
            if edge.weight <= 0 or edge.a not in connected or edge.b not in connected:
                continue
            r, ja, jb = edge_terms(self.poses[edge.a], self.poses[edge.b], edge.measured)
            blocks = [(index[n], j) for n, j in ((edge.a, ja), (edge.b, jb)) if n in index]
            weighted = edge.weight * edge.information
            yield blocks, r, weighted, float(r @ weighted @ r)
        up = self.up
        if up is None:
            return
        for height in self.heights:
            if height.node not in connected or self.floor is None:
                continue
            pose = self.poses[height.node]
            r = np.array([float(up @ pose[:3, 3]) - self.floor - height.value])
            blocks = []
            if height.node in index:
                blocks.append((index[height.node], np.hstack([up @ pose[:3, :3], np.zeros(3)])[None]))
            if floor is not None:
                blocks.append((floor, -np.ones((1, 1))))
            yield blocks, r, *_huber(r, np.array([[1 / height.sigma**2]]))
        for attitude in self.attitudes:
            if attitude.node not in connected:
                continue
            rotation = self.poses[attitude.node][:3, :3]
            psi = log_so3(attitude.rotation @ rotation.T)
            rows, sigmas = [], []
            if attitude.yaw_sigma is not None:
                rows.append(up)
                sigmas.append(attitude.yaw_sigma)
            if attitude.tilt_sigma is not None:
                rows += list(_across(up))
                sigmas += [attitude.tilt_sigma] * 2
            basis = np.array(rows)
            r = basis @ psi
            jacobian = np.hstack([np.zeros((len(rows), 3)), -basis @ right_jacobian_inv(psi) @ rotation])
            blocks = [(index[attitude.node], jacobian)] if attitude.node in index else []
            yield blocks, r, *_huber(r, np.diag(1 / np.array(sigmas) ** 2))


def edge_terms(a: Floats, b: Floats, measured: Floats) -> tuple[Floats, Floats, Floats]:
    """Yayın hatası r (6: yer, dönme) ve a ile b'ye göre Jakobyenleri (6 × 6; değişken: düğümün kendi çerçevesinde
    yer ve dönme adımı). E = Z⁻¹ · A⁻¹ · B."""
    rz, tz = measured[:3, :3], measured[:3, 3]
    relative = a[:3, :3].T @ b[:3, :3]
    shift = a[:3, :3].T @ (b[:3, 3] - a[:3, 3])
    phi = log_so3(rz.T @ relative)
    inverse = right_jacobian_inv(phi)
    r = np.concatenate([rz.T @ (shift - tz), phi])
    ja, jb = np.zeros((6, 6)), np.zeros((6, 6))
    ja[:3, :3] = -rz.T
    ja[:3, 3:] = rz.T @ hat(shift)
    ja[3:, 3:] = -inverse @ relative.T
    jb[:3, :3] = rz.T @ relative
    jb[3:, 3:] = inverse
    return r, ja, jb


def tls_weight(r2: float, mu: float, limit: float = TLS_CHI2) -> float:
    """GNC-TLS'in ağırlığı (Yang ve ark. 2020, denklem 14): hatanın karesi r2, aşama mu."""
    if r2 >= (mu + 1) / mu * limit:
        return 0.0
    if r2 <= mu / (mu + 1) * limit:
        return 1.0
    return float(np.clip(math.sqrt(limit * mu * (mu + 1) / r2) - mu, 0.0, 1.0))


def information(sigma_m: float, sigma_deg: float) -> Floats:
    """Yerde sigma_m (m), yönde sigma_deg (°) belirsizlikli ölçümün bilgi matrisi (6 × 6)."""
    radians = math.radians(sigma_deg)
    out: Floats = np.diag([1 / sigma_m**2] * 3 + [1 / radians**2] * 3)
    return out


def hat(v: Floats) -> Floats:
    """Vektörün çapraz çarpım matrisi: hat(v) · w = v × w."""
    out: Floats = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])
    return out


def exp_so3(phi: Floats) -> Floats:
    """Eksen-açı vektöründen dönme matrisi (Rodrigues)."""
    theta = float(np.linalg.norm(phi))
    k = hat(phi)
    if theta < 1e-9:
        small: Floats = np.eye(3) + k + k @ k / 2
        return small
    out: Floats = np.eye(3) + math.sin(theta) / theta * k + (1 - math.cos(theta)) / theta**2 * k @ k
    return out


def log_so3(rotation: Floats) -> Floats:
    """Dönme matrisinden eksen-açı vektörü (exp_so3'ün tersi); 180°'ye yakında da kararlı."""
    cos = float(np.clip((np.trace(rotation) - 1) / 2, -1.0, 1.0))
    theta = math.acos(cos)
    skew = np.array([rotation[2, 1] - rotation[1, 2], rotation[0, 2] - rotation[2, 0], rotation[1, 0] - rotation[0, 1]])
    if theta < 1e-6:
        small: Floats = skew / 2
        return small
    if theta > math.pi - 1e-4:
        diagonal = np.sqrt(np.clip((np.diag(rotation) + 1) / 2, 0.0, None))
        axis = diagonal.copy()
        largest = int(np.argmax(diagonal))
        for k in range(3):
            if k != largest:
                axis[k] = (rotation[largest, k] + rotation[k, largest]) / (4 * diagonal[largest])
        if skew @ axis < 0:
            axis = -axis
        out: Floats = theta * axis / np.linalg.norm(axis)
        return out
    out = theta / (2 * math.sin(theta)) * skew
    return out


def right_jacobian_inv(phi: Floats) -> Floats:
    """SO(3)'ün sağ Jakobyeninin tersi: log(R · exp(δ)) ≈ log(R) + J⁻¹ · δ."""
    theta = float(np.linalg.norm(phi))
    k = hat(phi)
    if theta < 1e-6:
        small: Floats = np.eye(3) + k / 2 + k @ k / 12
        return small
    coefficient = 1 / theta**2 - (1 + math.cos(theta)) / (2 * theta * math.sin(theta))
    out: Floats = np.eye(3) + k / 2 + coefficient * k @ k
    return out


def _degrees(rotation: Floats) -> float:
    return math.degrees(float(np.linalg.norm(log_so3(rotation))))


def _across(up: Floats) -> Floats:
    """up'a dik iki birim vektör (2 × 3)."""
    helper = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    first = np.cross(up, helper)
    first /= np.linalg.norm(first)
    out: Floats = np.stack([first, np.cross(up, first)])
    return out


def _huber(r: Floats, information: Floats) -> tuple[Floats, float]:
    """Çapanın normal denklemdeki tartısı ve hataya katkısı (Huber): tartılmış hata HUBER'den büyükse tartı
    HUBER / hata katı küçülür, katkı doğrusal büyür."""
    norm = math.sqrt(float(r @ information @ r))
    if norm <= HUBER:
        return information, norm**2
    return information * (HUBER / norm), 2 * HUBER * norm - HUBER**2
