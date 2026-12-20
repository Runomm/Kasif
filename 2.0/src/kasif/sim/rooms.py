"""Simülasyonun test odaları (docs/SIM_ISTASYONU.md, "Odalar"): kurulumu, üstten planı, kalkış noktasının denetimi.

İstasyonun sim kipinde sahibi bir oda seçer (oyunda bölüm seçer gibi) ve planda kalkış noktasını tıklar. Nokta
denetlenir (Site.check): odanın içinde, zeminde (eşyanın üstü değil), üstünde en az HEADROOM_M tavan, çevresinde en
az CLEAR_M boşluk. Drone orada yerde, motorları kapalı başlar (kasif.sim.bridge, flying=False). Koşular
(scripts/simulasyon.py) aynı odaları kullanır; onlar havada, odanın önerilen noktasında başlar.

Dünya KDA (kuzey, doğu, aşağı), metre; plan kuzey yukarıda, doğu sağda."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import numpy.typing as npt

from kasif.sim import icl
from kasif.sim.drone import PARKED_M, TAKEOFF_M
from kasif.sim.scene import MeshScene

Floats = npt.NDArray[np.float64]
Image = npt.NDArray[np.uint8]

CLEAR_M = 0.5  # kalkış noktasının çevresinde duvar ve eşyaya en az bu kadar boşluk
HEADROOM_M = 2.0  # kalkış noktasının üstünde en az bu kadar boşluk (tavan)
FLOOR_TOL_M = 0.05  # zeminden bu kadar yüksek yüzey eşya sayılır (şatonun eski taş zemini 4 cm oynuyor)
CEILING_GAP_M = 0.03  # planın ve denetimin ışınları tavanın bu kadar altından atılır ...
CUT_M = 2.4  # ... ama yerden bundan yüksekten değil: şato salonunun süslü tavanı planı örtmesin
PLAN_CELL_M = 0.05  # planın çözünürlüğü ...
PLAN_CELLS = 700  # ... ama kenarı en çok bu kadar hücre: 100 m'lik avluda 14 cm
EDGE_M = 0.04  # WALL_HEIGHTS'te yüzeye bu kadar yakın plan hücresi duvar (ya da uzun eşyanın kenarı) çizilir
WALL_HEIGHTS = (1.2, 2.0)  # planda duvarların arandığı yükseklikler (yerden), m
AROUND_M, MOUND_M = 1.0, 0.3  # dış mekânda zemin düz değil: nokta bu uzaklıktaki çevresinden bu kadar yüksekse eşyadır
STEP_M = 0.1  # komşu hücreyle yüksekliği bu kadar farklı hücre eşyanın kenarı çizilir
SIDE_HEIGHTS = (0.1, 0.3, 0.6, 0.9, 1.2, 1.5)  # çevredeki boşluğun denetlendiği yükseklikler (yerden), m
SIDE_RAYS = 24  # her yükseklikte yatay ışın
OUTSIDE, FLOOR, EDGE = (48, 48, 48), (226, 230, 232), (30, 30, 30)  # planın renkleri (BGR)
FURNITURE_LOW, FURNITURE_HIGH = (150, 175, 196), (60, 80, 110)  # eşya: alçaktan yükseğe (BGR)
GRID = (200, 204, 206)  # 1 m'lik ızgara


@dataclass(frozen=True)
class Room:
    """Bir test odası. start: odanın içinde, önerilen kalkış noktasının üstünde havada bir nokta (KDA, m); koşular
    orada başlar, istasyon odanın zeminini ve tavanını oradan bulur. yaw_deg: önerilen yön."""

    key: str
    name: str
    size: str
    purpose: str
    start: tuple[float, float, float]
    make: Callable[[Path], MeshScene]  # veri klasörü (data) → sahne
    missing: Callable[[Path], str | None] = lambda data: None  # sahne kurulamıyorsa nedeni
    yaw_deg: float = 0.0
    outdoor: bool = False  # tavan yok, GPS var


def _icl_model(data: Path) -> Path:
    """ICL-NUIM oturma odasının hazır modeli; ilk kullanımda veri setinden hazırlanır (kasif.sim.icl)."""
    prepared = data / "simulasyon" / "icl_oturma_odasi"
    model = prepared / "living-room.obj"
    if not model.exists():
        model = icl.prepare(data / "veri_setleri" / "icl" / "living_room_model", prepared)
    return model


def _icl_missing(data: Path) -> str | None:
    if (data / "simulasyon" / "icl_oturma_odasi" / "living-room.obj").exists():
        return None
    if (data / "veri_setleri" / "icl" / "living_room_model" / "living-room.obj").exists():
        return None
    return "ICL-NUIM'in modeli yok (data/veri_setleri/icl/living_room_model)"


REPLICA = Path("veri_setleri") / "replicacad"  # Meta, ReplicaCAD (CC BY 4.0)
LIVING, LOUNGE = REPLICA / "Baked_sc2_staging_00.glb", REPLICA / "Baked_sc1_staging_00.glb"
CASTLE = Path("veri_setleri") / "habitat_test" / "skokloster-castle.glb"  # Habitat'ın test sahnesi (CC BY-NC 4.0)
CASTLE_SCALE = 0.63  # dosya metre değil: 14 sandalyenin oturma yeri 0,76, masa 1,26 m çıkıyordu; böyle 0,48 ve 0,79 m


OUTDOOR = Path("veri_setleri") / "zenodo_dis"  # gerçek yerlerin fotogrametri taramaları (Zenodo, CC BY 4.0)
COURT, GARDEN, VILLAGE = (OUTDOOR / name / f"{name}.glb" for name in ("mannheim", "londra", "altburg"))
COURT_SCALE = 0.0604  # dosya metre değil: avlunun iki genişliği OpenStreetMap'te 97,3 ve 136,1 m (aralarında %1)


def _needs(file: Path) -> Callable[[Path], str | None]:
    return lambda data: None if (data / file).exists() else f"Sahne dosyası yok (data/{file.as_posix()})"


ROOMS = (  # yalnız gerçekçi sahneler (sahibinin kararı, 2026-12-18)
    Room(
        "icl",
        "ICL oturma odası",
        "~9 × 5,5 m (modelin sınırları), tavan ~2,8 m",
        "Gerçekçi doku ve eşya (ICL-NUIM veri seti).",
        (-1.9, 0.0, -1.33),  # odanın açık yeri, yerden 1,2 m, engelden ≥ 1 m (2026-12-14'te ızgarayla bulundu)
        lambda data: MeshScene.load(_icl_model(data)),
        _icl_missing,
    ),
    Room(
        "replica",
        "Replica dairesi",
        "7 × 13 m, tavan ~3 m; salon, hol, merdiven",
        "Gerçek bir dairenin kopyası: eşya, doku ve ışık gerçekçi (ReplicaCAD).",
        (-0.8, 2.6, -1.2),  # salonun açık yeri: her yönde en az 1,2 m boş (2026-12-19'da ızgarayla bulundu)
        lambda data: MeshScene.load(data / LIVING),
        _needs(LIVING),
        180.0,
    ),
    Room(
        "replica_2",
        "Replica dairesi, 2. yerleşim",
        "7 × 13 m, tavan ~3 m; salon, hol, merdiven",
        "Aynı daire, eşyaları başka yerde: orta açık, oturma köşesi güneyde.",
        (-1.0, -0.9, -1.2),  # her yönde en az 1,2 m boş (ızgarayla bulundu)
        lambda data: MeshScene.load(data / LOUNGE),
        _needs(LOUNGE),
        180.0,
    ),
    Room(
        "sato",
        "Şato salonu",
        "~9 × 12 m, tavan 4 m",
        "Gerçek bir yerin taraması (Skokloster şatosu): fotoğraf dokusu, sandalyeler, tablolar; büyük ve yüksek.",
        (-5.0, -3.3, -1.2),  # salonun kuzeybatısı: her yönde en az 1,2 m boş (ızgarayla bulundu)
        lambda data: MeshScene.load(data / CASTLE, z_up=True, scale=CASTLE_SCALE),
        _needs(CASTLE),
        135.0,
    ),
    Room(
        "avlu",
        "Mannheim avlusu (dış)",
        "97 × 105 m, üç yanı saray; GPS var",
        "Gerçek bir yerin taraması (Mannheim Üniversitesi): açık alanda uzağa gitme.",
        (-40.0, -30.0, -2.7),
        lambda data: MeshScene.load(data / COURT, scale=COURT_SCALE, ground=(150, 142, 136), below=3.4),
        _needs(COURT),
        90.0,
        outdoor=True,
    ),
    Room(
        "bahce",
        "Londra'da duvarlı bahçe (dış)",
        "21 × 85 m; çimen, Roma suru, ağaçlar, patika; GPS var",
        "Gerçek bir yerin taraması (Barber Surgeon's Hall bahçesi): eğimli zemin, sur ile çalı arasından geçiş.",
        (5.0, 15.1, -4.64),  # çimenin ortası: her yönde 3,3 m boş, zemin 8 yönde de ölçülüyor (2026-12-20'de arandı)
        lambda data: MeshScene.load(data / GARDEN, ground=(74, 92, 48), below=2.4),
        _needs(GARDEN),
        90.0,
        outdoor=True,
    ),
    Room(
        "koy",
        "Altburg köyü (dış)",
        "111 × 119 m; 9 ev, çitler, kapılar; GPS var",
        "Gerçek bir yerin taraması (yeniden kurulmuş Kelt köyü): evlerin arasından ve çitin kapısından geçiş, yokuş.",
        (7.7, 6.3, -0.39),  # çitin içinde, ateş yerinin yanı: her yönde 3 m boş
        lambda data: MeshScene.load(data / VILLAGE, ground=(120, 124, 84)),
        _needs(VILLAGE),
        200.0,
        outdoor=True,
    ),
)


def find(key: str) -> Room:
    for room in ROOMS:
        if room.key == key:
            return room
    raise KeyError(f"böyle bir oda yok: {key}")


@dataclass(frozen=True)
class Plan:
    """Odanın üstten planı (BGR). Pikselin dünyadaki yeri: kuzey = north0 − y / scale, doğu = east0 + x / scale."""

    image: Image
    north0: float
    east0: float
    scale: float  # piksel / m

    def pixel(self, north: float, east: float) -> tuple[int, int]:
        return round((east - self.east0) * self.scale), round((self.north0 - north) * self.scale)

    def world(self, x: float, y: float) -> tuple[float, float]:
        return self.north0 - y / self.scale, self.east0 + x / self.scale


@dataclass
class Site:
    """Kurulmuş bir oda: sahnesi, zemininin ve tavanının yüksekliği (KDA z'si; önerilen noktada ölçülür)."""

    room: Room
    scene: MeshScene
    floor_z: float
    ceiling_z: float

    @classmethod
    def open(cls, room: Room, data: Path) -> Site:
        """Odayı kurar (ICL ilk kullanımda birkaç saniye hazırlanır). Kurulamıyorsa ValueError."""
        reason = room.missing(data)
        if reason is not None:
            raise ValueError(reason)
        scene = room.make(data)
        point = np.asarray(room.start, np.float64)
        down, up = scene.cast(np.stack([point, point]), np.array([[0.0, 0.0, 1.0], [0.0, 0.0, -1.0]]))
        if not (math.isfinite(down) and (room.outdoor or math.isfinite(up))):
            raise ValueError(f"{room.name}: önerilen nokta odanın içinde değil")
        return cls(room, scene, float(point[2] + down), float(point[2] - up))

    @property
    def cut_z(self) -> float:
        """Planın ve denetimin yukarıdan baktığı yükseklik (KDA z'si)."""
        return max(self.ceiling_z + CEILING_GAP_M, self.floor_z - CUT_M)

    def surface_z(self, north: float, east: float) -> float:
        """Noktada yukarıdan görülen ilk yüzey (KDA z'si): zemin ya da eşyanın üstü; odanın dışında sonsuz."""
        high = self.cut_z
        if self.room.outdoor:  # yokuşun tepesinin de üstünden
            high = min(high, float(self.scene.bounds[0][2]) - 1.0)
        top = np.array([[north, east, high]])
        return high + float(self.scene.cast(top, np.array([[0.0, 0.0, 1.0]]))[0])

    def parked(self, north: float, east: float) -> Floats:
        """Yerde duran drone'un yeri (KDA): altındaki yüzeyin PARKED_M üstü."""
        return np.array([north, east, self.surface_z(north, east) - PARKED_M])

    def airborne(self, north: float, east: float) -> Floats:
        """Kalkıştan sonraki yer (KDA): zeminin TAKEOFF_M üstü."""
        return np.array([north, east, self.floor_z - TAKEOFF_M])

    def check(self, north: float, east: float) -> str | None:
        """Kalkış noktasının sorunu (sahibine gösterilen kısa bir cümle) ya da uygunsa None."""
        surface = self.surface_z(north, east)
        if not math.isfinite(surface):
            return "Odanın dışı: odanın içinde bir yere tıkla."
        tolerance = MOUND_M if self.room.outdoor else FLOOR_TOL_M
        height = self._ground(north, east) - surface  # yüzeyin zeminden yüksekliği
        if height > tolerance:
            return f"Eşyanın üstü ({_m(height)} m): drone yerden kalkar, zemine tıkla."
        if height < -tolerance:
            return "Zemin odanınkinden alçak: odanın zeminine tıkla."
        ground = np.array([[north, east, surface - FLOOR_TOL_M]])
        room = float(self.scene.cast(ground, np.array([[0.0, 0.0, -1.0]]))[0])
        if room < HEADROOM_M or not (self.room.outdoor or math.isfinite(room)):  # sonsuz: üstü açık
            return f"Tavan yok ya da alçak: üstünde en az {_m(HEADROOM_M)} m boşluk olmalı."
        gap = self.side_gap(north, east)
        if gap < CLEAR_M:
            return f"Duvara ya da eşyaya {_m(gap)} m: çevresinde en az {_m(CLEAR_M)} m boşluk olmalı."
        return None

    def _ground(self, north: float, east: float) -> float:
        """Noktanın çevresindeki zemin (KDA z'si): odada hep aynı; dışarıda AROUND_M uzaktaki yüzeylerin ortancası."""
        if not self.room.outdoor:
            return self.floor_z
        angles = np.arange(SIDE_RAYS) * 2.0 * math.pi / SIDE_RAYS
        ring = [(north + AROUND_M * math.cos(a), east + AROUND_M * math.sin(a)) for a in angles]
        return float(np.median([self.surface_z(*point) for point in ring]))

    def side_gap(self, north: float, east: float) -> float:
        """Noktanın çevresindeki en yakın duvar ya da eşya, m: SIDE_HEIGHTS'te yatay ışınlar (dış mekânda yokuş duvar
        sayılmasın: yalnız 0,6 m'den yukarısı)."""
        heights = [h for h in SIDE_HEIGHTS if h >= 0.6 or not self.room.outdoor]
        ground = self._ground(north, east)
        angles = np.arange(SIDE_RAYS) * 2.0 * math.pi / SIDE_RAYS
        directions = np.stack([np.cos(angles), np.sin(angles), np.zeros(SIDE_RAYS)], axis=1)
        origins = np.array([[north, east, ground - h] for h in heights for _ in angles])
        hits = self.scene.cast(origins, np.tile(directions, (len(heights), 1)))
        return float(hits.min())

    def plan(self, size: tuple[int, int]) -> Plan:
        """Üstten plan, verilen boya sığacak ölçekte: zemin açık, eşya yüksekliğine göre koyu, duvarların ve eşyaların
        kenarı siyah, odanın dışı koyu gri; 1 m'lik ızgara."""
        low, high = self.scene.bounds
        cell = max(PLAN_CELL_M, float((high - low)[:2].max()) / PLAN_CELLS)
        rows, columns = (math.ceil((high[k] - low[k]) / cell) for k in (0, 1))
        north = high[0] - (np.arange(rows) + 0.5) * cell  # hücrelerin ortası; satır kuzeyden güneye
        east = low[1] + (np.arange(columns) + 0.5) * cell
        grid_n, grid_e = np.meshgrid(north, east, indexing="ij")
        flat = np.stack([grid_n.ravel(), grid_e.ravel()], axis=1)
        top = np.column_stack([flat, np.full(len(flat), self.cut_z)])
        fall = self.scene.cast(top, np.tile([0.0, 0.0, 1.0], (len(flat), 1)))
        height = self.floor_z - (self.cut_z + fall)
        span = max(self.floor_z - self.cut_z, 1e-6)
        share = np.clip(height / span, 0.0, 1.0)[:, None]
        low_color, high_color = np.array(FURNITURE_LOW, np.float64), np.array(FURNITURE_HIGH, np.float64)
        colors = np.where(
            (height > FLOOR_TOL_M)[:, None], low_color + (high_color - low_color) * share, np.array(FLOOR, np.float64)
        )
        colors[~np.isfinite(fall)] = OUTSIDE
        walls = np.zeros(len(flat), bool)
        for h in WALL_HEIGHTS:
            level = np.column_stack([flat, np.full(len(flat), self.floor_z - h)])
            walls |= self.scene.distance(level) <= max(EDGE_M, 0.6 * cell)
        # kapama: ince bir duvarın (ör. 15 cm'lik bölme) iki yüzü arasındaki hücre de dolu çizilir
        kernel = np.ones((3, 3), np.uint8)
        edges = cv2.morphologyEx(walls.reshape(rows, columns).astype(np.uint8), cv2.MORPH_CLOSE, kernel) > 0
        # alçak eşyanın kenarı: komşu hücreyle yükseklik sıçrar
        steps = np.nan_to_num(height.reshape(rows, columns), nan=0.0, posinf=0.0, neginf=0.0)
        edges[:-1] |= np.abs(np.diff(steps, axis=0)) > STEP_M
        edges[:, :-1] |= np.abs(np.diff(steps, axis=1)) > STEP_M
        colors[edges.ravel() & np.isfinite(fall)] = EDGE
        image = colors.reshape(rows, columns, 3).astype(np.uint8)
        scale = min(size[0] / columns, size[1] / rows)  # piksel / hücre
        shown = cv2.resize(image, (round(columns * scale), round(rows * scale)), interpolation=cv2.INTER_NEAREST)
        plan = Plan(np.ascontiguousarray(shown), float(high[0]), float(low[1]), scale / cell)
        _grid(plan, low, high)
        return plan


def mark(plan: Plan, north: float, east: float, yaw_deg: float, ok: bool) -> Image:
    """Planın kalkış noktalı kopyası: uygunsa yeşil drone (burnu yaw_deg yönünde), değilse kırmızı çarpı."""
    image = plan.image.copy()
    x, y = plan.pixel(north, east)
    radius = max(6, round(0.25 * plan.scale))
    if ok:
        yaw = math.radians(yaw_deg)
        nose = (x + round(radius * 1.6 * math.sin(yaw)), y - round(radius * 1.6 * math.cos(yaw)))
        cv2.circle(image, (x, y), radius, (60, 160, 60), -1, cv2.LINE_AA)
        cv2.arrowedLine(image, (x, y), nose, (20, 90, 20), 3, cv2.LINE_AA, tipLength=0.45)
    else:
        for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
            start = (x + a[0] * radius, y + a[1] * radius)
            end = (x + b[0] * radius, y + b[1] * radius)
            cv2.line(image, start, end, (40, 40, 210), 3, cv2.LINE_AA)
    return image


def _grid(plan: Plan, low: Floats, high: Floats) -> None:
    """1 m'lik ızgara (yalnız odanın içinde, zeminin üstünde) ve köşede kuzey oku."""
    image = plan.image
    floor = np.all(image == np.array(FLOOR, np.uint8), axis=2)
    lines = np.zeros(floor.shape, bool)
    for north in np.arange(math.ceil(low[0]), math.floor(high[0]) + 1):
        y = plan.pixel(float(north), 0.0)[1]
        if 0 <= y < image.shape[0]:
            lines[y, :] = True
    for east in np.arange(math.ceil(low[1]), math.floor(high[1]) + 1):
        x = plan.pixel(0.0, float(east))[0]
        if 0 <= x < image.shape[1]:
            lines[:, x] = True
    image[lines & floor] = GRID
    cv2.circle(image, (24, 26), 18, EDGE, -1, cv2.LINE_AA)
    cv2.arrowedLine(image, (18, 38), (18, 12), (240, 240, 240), 2, cv2.LINE_AA, tipLength=0.35)
    cv2.putText(image, "K", (25, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (240, 240, 240), 1, cv2.LINE_AA)


def _m(value: float) -> str:
    """Metre, Türkçe ondalıkla."""
    return f"{value:.1f}".replace(".", ",")
