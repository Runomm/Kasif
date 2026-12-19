"""Ölçek grafiği: karelerin derinliğini ortak gördükleri yüzeylerden birbirine ayarlar (bilesenler/OLCEK_GRAFIGI.md).

Benzetme: aynı odayı birkaç kişi ölçüyor, ama herkesin şerit metresi biraz farklı. Ortak ölçtükleri duvarlara bakıp
metreleri birbirine ayarlarsın; sonra herkesin çizimi üst üste oturur.

Neden: Nested aynı duvarı kareden kareye %3–15 farklı uzaklıkta görüyor. Haritada aynı duvarın birkaç kopyası çıkıyor,
öndeki kopyalar sahte engel oluyordu. Gerçek değerli 9 dizide kareler arasındaki fark ortanca %3–7'den %1'in altına,
sahte engelin kapattığı boş yer %32'den %20'ye indi; cismi görememe artmadı (2026-12-19).

- Karşılaştırma (_compare): her yeni kare, aynı yöne ve yakın yerden bakan eski karelerle karşılaştırılır. Birinin
  noktaları ötekine izdüşürülür; iki uzaklığın oranının ortancası, iki yönün ortalaması alınır.
- Çözüm (factors): karelerin çarpanları bütün ikili oranlara birlikte uydurulur (en küçük kareler; aykırı çift az
  sayılır). Her kare kendi ölçeğine HOLD kadar bağlıdır: harita topluca büyüyüp küçülmesin, boyu ToF'un ölçeğinde
  kalsın (kasif.scale).
- Yer düzelince (move): oran karelerin yerine bağlı olduğundan karşılaştırmalar boş vakitte yenilenir (match).

Yalnız harita iş parçacığı kullanır (kasif.occupancy)."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy import sparse
from scipy.sparse.linalg import spsolve

from kasif.engine import Floats, Floats32

NEAR_M, FAR_M = 0.3, 5.0  # bu aralıktaki derinlik karşılaştırılır: yakını bulanık, uzağı kaba
STEP = 3  # derinliğin her bu kadar pikselinden biri (126 × 70'lik derinlikte ~950 nokta)
APART_M = 4.0  # karşılaştırılan karelerin yerleri en çok bu kadar uzak
FACING = 0.5  # ... ve bakışları birbirinden en çok 60° ayrı
RECENT, SIMILAR = 6, 10  # son bu kadar uygun kare ve en benzer bakışlı bu kadar eski kare
SHARED = 0.2  # noktaların en az bu payı ortak görülmeli; yoksa çift sayılmaz
RATIO = 0.4  # log oranı bundan büyük nokta ortak yüzey değildir (araya giren cisim)
HOLD = 1.0  # karenin kendi ölçeğine bağlılığı; bir çiftin tipik ağırlığı 0,5 (16 çiftte 8)
OUTLIER = 0.05  # çözümden bundan çok ayrılan çiftin ağırlığı azalır (Huber)
ROUNDS = 5  # yeniden ağırlıklandırma turu
STEP_LOG = 0.01  # çarpan %1'lik basamaklara yuvarlanır: küçük oynamada kare yeniden çizilmez


@dataclass
class _Look:
    """Karşılaştırılan kare: derinliği, kamerası, yeri; seçilmiş noktaları (kamerada)."""

    depth: Floats32
    intrinsics: Floats
    pose: Floats
    points: Floats


class ScaleGraph:
    """Karelerin ölçek çarpanları. add sırasıyla çağrılır; factors hepsinin çarpanını verir."""

    def __init__(self) -> None:
        self._looks: dict[int, _Look] = {}
        self._pairs: dict[int, list[tuple[int, float, float]]] = {}  # kare → (eski kare, log(eski / yeni), ağırlık)
        self._loose: list[int] = []  # yeri düzelince yeniden karşılaştırılacak kareler, eskiden yeniye

    def add(self, frame: int, depth: Floats32, intrinsics: Floats, pose: Floats) -> None:
        """Kareyi ekler ve öncekilerle karşılaştırır. depth: (h, w), m; geçersiz yerde 0."""
        v, u = np.mgrid[STEP // 2 : depth.shape[0] : STEP, STEP // 2 : depth.shape[1] : STEP]
        z = depth[v, u].astype(np.float64)
        good = (z > NEAR_M) & (z < FAR_M)
        u, v, z = u[good], v[good], z[good]
        x = (u - intrinsics[0, 2]) / intrinsics[0, 0] * z
        y = (v - intrinsics[1, 2]) / intrinsics[1, 1] * z
        self._looks[frame] = _Look(depth, intrinsics, pose, np.stack([x, y, z], axis=1))
        self._pairs[frame] = self._compare(frame)

    def move(self, poses: Mapping[int, Floats]) -> None:
        """Karelerin yeni yerleri (yalnız oynayanlar). Oynayan ilk kareden sonrakiler yeniden karşılaştırılır: oran iki
        karenin yerine de bağlı."""
        moved = [frame for frame in poses if frame in self._looks]
        for frame in moved:
            self._looks[frame].pose = poses[frame]
        if moved:
            order = list(self._looks)
            self._loose = sorted(set(self._loose) | set(order[min(order.index(f) for f in moved) :]), key=order.index)

    @property
    def loose(self) -> bool:
        """Yeniden karşılaştırılacak kare var mı."""
        return bool(self._loose)

    def match(self) -> None:
        """Sıradaki bir kareyi yeniden karşılaştırır (~3 ms)."""
        frame = self._loose.pop(0)
        self._pairs[frame] = self._compare(frame)

    def factors(self) -> dict[int, float]:
        """Her karenin derinlik çarpanı, STEP_LOG'a yuvarlanmış."""
        frames = list(self._looks)
        index = {frame: k for k, frame in enumerate(frames)}
        rows = [
            (index[old], index[new], gap, weight) for new, pairs in self._pairs.items() for old, gap, weight in pairs
        ]
        if not rows:
            return dict.fromkeys(frames, 1.0)
        old, new = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
        gap, base = np.array([r[2] for r in rows]), np.array([r[3] for r in rows])
        count, weight = len(frames), base
        logs, hold = np.zeros(count), HOLD * sparse.identity(count, format="csc")
        for _ in range(ROUNDS):  # log çarpan: çarpan[yeni] − çarpan[eski] = gap
            where = (np.concatenate([old, new, old, new]), np.concatenate([old, new, new, old]))
            values = np.concatenate([weight, weight, -weight, -weight])
            matrix = sparse.csc_matrix((values, where), shape=(count, count)) + hold
            right = np.bincount(new, weight * gap, count) - np.bincount(old, weight * gap, count)
            logs = np.asarray(spsolve(matrix, right)).reshape(-1)
            error = np.abs(logs[new] - logs[old] - gap)
            weight = base * np.minimum(1.0, OUTLIER / np.maximum(error, 1e-9))
        steps = np.round(logs / STEP_LOG) * STEP_LOG
        return {frame: math.exp(step) for frame, step in zip(frames, steps.tolist(), strict=True)}

    def _compare(self, frame: int) -> list[tuple[int, float, float]]:
        """Karenin eski karelerle çiftleri: (eski kare, log(eski / yeni uzaklık), ağırlık)."""
        look = self._looks[frame]
        older = []
        for number in self._looks:
            if number == frame:
                break
            older.append(number)
        if not older:
            return []
        places = np.array([self._looks[n].pose[:3, 3] for n in older]) - look.pose[:3, 3]
        facing = np.array([self._looks[n].pose[:3, 2] for n in older]) @ look.pose[:3, 2]
        apart = np.linalg.norm(places, axis=1)
        near = np.flatnonzero((apart < APART_M) & (facing > FACING))
        alike = near[np.argsort(apart[near] + 2.0 * (1.0 - facing[near]), kind="stable")[:SIMILAR]]
        out = []
        for k in sorted({*near[-RECENT:].tolist(), *alike.tolist()}):
            other = self._looks[older[k]]
            there, here = _ratio(look, other), _ratio(other, look)
            if there is None or here is None:
                continue
            spread = 0.02 + (there[2] + here[2]) / 2.0
            out.append((older[k], (there[0] - here[0]) / 2.0, 0.05 * min(there[1], here[1]) / spread))
        return out


def _ratio(a: _Look, b: _Look) -> tuple[float, float, float] | None:
    """a'nın noktaları b'ye izdüşer: log(b'nin gördüğü / a'nın söylediği)'nin ortancası, ortak noktaların payı ve
    ortancadan ortanca sapma. Ortak nokta azsa None."""
    points = (a.points @ a.pose[:3, :3].T + a.pose[:3, 3] - b.pose[:3, 3]) @ b.pose[:3, :3]
    z = points[:, 2]
    ahead = z > NEAR_M
    x, y, z = points[ahead, 0], points[ahead, 1], z[ahead]
    u = np.rint(x / z * b.intrinsics[0, 0] + b.intrinsics[0, 2]).astype(np.int64)
    v = np.rint(y / z * b.intrinsics[1, 1] + b.intrinsics[1, 2]).astype(np.int64)
    inside = (u >= 0) & (u < b.depth.shape[1]) & (v >= 0) & (v < b.depth.shape[0])
    seen = b.depth[v[inside], u[inside]].astype(np.float64)
    good = (seen > NEAR_M) & (seen < FAR_M)
    logs: npt.NDArray[np.float64] = np.log(seen[good] / z[inside][good])
    logs = logs[np.abs(logs) < RATIO]
    if len(logs) < max(SHARED * len(a.points), 50):
        return None
    middle = float(np.median(logs))
    return middle, len(logs) / len(a.points), float(np.median(np.abs(logs - middle)))
