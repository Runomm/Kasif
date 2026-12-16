"""Simülasyonun görselleştirmesi (sahibinin isteği: soru 9 ve 2026-12-16; SIMULASYON.md, "Görselleştirme").

İki adım; çizim koşuyu yavaşlatmasın diye koşudan sonra yapılır. Benzetme: maç kaydı; oyun sırasında kamera kaydeder,
yorum sonra çizilir.
- Kayıt (Recorder): koşu sırasında her PERIOD_S'de bir anlık görüntü diske yazılır: drone'un son karesi (JPEG), o
  karenin gerçek kamera pozu ve gerçek derinliği (küçük), istasyonun engelleri ve yolu (üstten görünüş; 10 cm'lik
  hücreler), istasyonun bildiği yer, otopilotun ve emniyetin durumu. Koşunun sonunda (finish) istasyonun dünyasını
  sahneye oturtan kayma ve gerçek duvarların uçuş yüksekliğindeki kesiti yazılır.
- Çizim (render): her anlık görüntüden iki panelli bir kare (PNG; çizim parçaları kasif.visual'da): solda drone'un
  gözü ve istasyonun haritasındaki engeller ("sanal duvarlar"), sağda kuş bakışı (gerçek duvarlar ve eşyalar uçuş
  yüksekliğinin ±BAND_M bandında). Kareler sırayla izlenince haritanın nasıl oluştuğu görülür.
Eksenler: sahne KDA (kuzey, doğu, aşağı); istasyonun üstten görünüşü (doğu, kuzey, yukarı), başlangıcı ilk anahtar
karenin yeri.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import cv2
import numpy as np
import numpy.typing as npt

from kasif.planner import BAND_M
from kasif.replay import NED_TO_UP
from kasif.sim.scene import MeshScene
from kasif.visual import CELL_M, PATH_COLOR, TRUE_COLOR, bird_view, cubes, header, height_colors, text, walls_in_view

Floats = npt.NDArray[np.float64]
Image = npt.NDArray[np.uint8]

PERIOD_S = 0.5  # anlık görüntülerin aralığı
DEPTH_SIZE = (160, 90)  # saklanan gerçek derinliğin boyu (gizleme sınaması için)
WALL_GRID_M = 0.05  # gerçek duvar kesitinin hücresi
WALL_NEAR_M = 0.06  # sahnenin yüzeyine bu kadar yakın nokta duvar sayılır
MARGIN_M = 0.5  # kuş bakışında sahnenin çevresine pay
VIEW_3D = (1280, 720)  # üç boyutlu karelerin boyu
CEILING_CUT_M = 0.35  # üç boyutlu çizimde tavana bu kadar yakın üçgen ve hücre çizilmez (içi görünsün)
CELLS_CUT_M = 2.0  # istasyonun hücreleri zeminden bu yükseklikte kesilir: Nested'in tavanı alçak çıkabilir (ICL: 2,3 m)
CONE_M = 0.8  # üç boyutlu çizimde kameranın görüş konisinin boyu
RENDER_TRIES, BLACK_MEAN = 5, 5.0  # boş (siyah) gelen görüntü bu kadar kez yeniden çizilir
EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE = -115.0, 52.0, 0.95  # bakış: doğudan açı, yükseklik, köşegen payı


class StationLike(Protocol):
    def preview(self) -> Any: ...

    def status(self) -> Any: ...

    def overview(self) -> tuple[Floats, Floats]: ...


@dataclass(frozen=True)
class Snapshot:
    """Bir an: kare, gerçek kamera pozu ve derinliği, istasyonun haritası ve durum."""

    t: float  # koşunun başından saniye
    image: Image  # (H, W, 3) RGB
    pose: Floats  # 4 × 4, kameradan sahneye (KDA)
    depth: npt.NDArray[np.float32]  # DEPTH_SIZE boyunda gerçek derinlik
    obstacles: Floats  # (N, 3) istasyonun engelleri: doğu, kuzey, yukarı (istasyonun dünyası)
    path: Floats  # (M, 3) istasyonun bildiği yol: doğu, kuzey, yukarı
    position: Floats | None  # istasyonun bildiği son yer: doğu, kuzey, yukarı
    lines: tuple[str, ...]  # durum satırları


class Recorder:
    """Koşu sırasında anlık görüntüleri folder'a yazar. camera: yayın boyundaki kamera bilgisi; truth: köprü zamanı
    (ms) → gerçek kamera pozu (kameradan sahneye); describe: o anın durum satırları."""

    def __init__(
        self,
        folder: Path,
        station: StationLike,
        scene: MeshScene,
        camera: Floats,
        truth: dict[int, Floats],
        describe: Any,
        start_s: float,
    ) -> None:
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self._station, self._scene, self._camera, self._truth = station, scene, camera, truth
        self._describe = describe
        self._start = start_s
        self._last = -math.inf
        self._obstacles: Floats | None = None  # son yazılan engeller (istasyonun önbelleğindeki dizi)
        self.count = 0
        self.costs: dict[str, list[float]] = {"total": [], "overview": []}  # s

    def capture(self, now_s: float) -> bool:
        """PERIOD_S geçtiyse bir anlık görüntü yazar; yazdıysa True."""
        if now_s - self._last < PERIOD_S:
            return False
        frame = self._station.preview()
        pose = None if frame is None else self._truth.get(round(frame.t))
        if frame is None or pose is None:
            return False
        self._last = now_s
        began = time.perf_counter()
        image = frame.rgb()
        height, width = image.shape[:2]
        small = _scaled_camera(self._camera, (width, height), DEPTH_SIZE)
        depth = self._scene.view(pose, small, DEPTH_SIZE)[1].astype(np.float16)
        before = time.perf_counter()
        obstacles, path = self._station.overview()
        self.costs["overview"].append(time.perf_counter() - before)
        status = self._station.status()
        ok, jpeg = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
        assert ok
        fields: dict[str, Any] = {
            "t": np.array(now_s - self._start),
            "jpeg": np.frombuffer(jpeg.tobytes(), np.uint8),
            "pose": pose.astype(np.float32),
            "depth": depth,
            "path": path.astype(np.float32),
            "position": np.array(status.position if status.position is not None else [np.nan] * 3, np.float32),
            "lines": np.array(self._describe()),
        }
        if obstacles is not self._obstacles:  # engeller yalnız harita değişince yazılır (çoğu anda aynı dizi)
            fields["obstacles"] = np.round(obstacles / CELL_M).astype(np.int16)
            self._obstacles = obstacles
        np.savez(self.folder / f"{self.count:05d}.npz", **fields)  # sıkıştırmasız: JPEG zaten sıkışık, hızlı
        self.costs["total"].append(time.perf_counter() - began)
        self.count += 1
        return True

    def finish(self, offset: Floats | None, height: float) -> None:
        """Koşunun sonu: istasyonun dünyasından sahneye kayma (eksenler KDA; ilk anahtar karenin gerçek yeri), gerçek
        duvarların kesiti (uçuş yüksekliği height, KDA'da z; ±BAND_M) ve kamera bilgisi meta.json'a yazılır."""
        walls, corner = wall_slice(self._scene, height)
        np.savez_compressed(self.folder / "duvarlar.npz", walls=walls, corner=np.array(corner), cell=WALL_GRID_M)
        meta = {
            "offset": None if offset is None else [float(v) for v in offset],
            "height": height,
            "camera": np.asarray(self._camera).tolist(),
            "count": self.count,
            "cost_ms": {k: _summary(v) for k, v in self.costs.items()},  # kaydın koşuya yükü
        }
        (self.folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def wall_slice(scene: MeshScene, height: float) -> tuple[npt.NDArray[np.bool_], tuple[float, float]]:
    """Gerçek duvar ve eşyaların kuş bakışı kesiti: uçuş yüksekliğinin (KDA z'si) ±BAND_M bandında sahnenin yüzeyine
    WALL_NEAR_M'den yakın noktalar. Sonuç: (satır kuzey, sütun doğu) boole ızgara ve köşesi (kuzey, doğu)."""
    low, high = scene.bounds
    north = np.arange(low[0] - MARGIN_M, high[0] + MARGIN_M, WALL_GRID_M)
    east = np.arange(low[1] - MARGIN_M, high[1] + MARGIN_M, WALL_GRID_M)
    grid_n, grid_e = np.meshgrid(north, east, indexing="ij")
    hit = np.zeros(grid_n.shape, bool)
    for dz in (-BAND_M, 0.0, BAND_M):
        points = np.stack([grid_n.ravel(), grid_e.ravel(), np.full(grid_n.size, height + dz)], axis=1)
        hit |= (np.asarray(scene.distance(points)) <= WALL_NEAR_M).reshape(grid_n.shape)
    return hit, (float(north[0]), float(east[0]))


def load(folder: Path) -> tuple[dict[str, Any], list[Path]]:
    """Kaydın meta'sı ve anlık görüntülerin dosyaları, sırasıyla."""
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    return meta, sorted(folder.glob("[0-9]*.npz"))


def snapshot(path: Path, previous: Floats | None = None) -> Snapshot:
    """Bir anlık görüntüyü okur. Engelleri yazılmamışsa (harita değişmemiş) previous'unkiler (bir önceki)."""
    data = np.load(path)
    if "obstacles" in data:
        obstacles = data["obstacles"].astype(np.float64) * CELL_M
    else:
        obstacles = np.zeros((0, 3)) if previous is None else previous
    decoded = cv2.imdecode(data["jpeg"], cv2.IMREAD_COLOR)
    assert decoded is not None
    image = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
    position = data["position"].astype(np.float64)
    return Snapshot(
        t=float(data["t"]),
        image=np.asarray(image, np.uint8),
        pose=data["pose"].astype(np.float64),
        depth=data["depth"].astype(np.float32),
        obstacles=obstacles,
        path=data["path"].astype(np.float64),
        position=None if not np.isfinite(position).all() else position,
        lines=tuple(str(v) for v in data["lines"]),
    )


def to_scene(points: Floats, offset: Floats) -> Floats:
    """İstasyonun (doğu, kuzey, yukarı) noktaları sahneye (KDA): eksen değişimi (NED_TO_UP kendi tersi) ve kayma."""
    out: Floats = np.asarray(points, np.float64).reshape(-1, 3) @ NED_TO_UP + offset
    return out


def render(
    shot: Snapshot, meta: dict[str, Any], walls: npt.NDArray[np.bool_], corner: tuple[float, float], true_path: Floats
) -> Image:
    """İki panelli kare (BGR): solda drone'un gözü ve sanal duvarlar, sağda kuş bakışı (x doğu, y kuzey). true_path: o
    ana dek gerçek kamera yerleri (KDA)."""
    offset = np.array(meta["offset"], np.float64)
    camera = np.array(meta["camera"], np.float64)
    title = "Drone'un gözü: istasyonun haritası (sanal duvarlar), gerçek kameradan"
    obstacles = to_scene(shot.obstacles, offset) if len(shot.obstacles) else np.zeros((0, 3))
    left = walls_in_view(shot.image, obstacles, shot.pose, camera, shot.depth, title)

    def flat(points: Floats) -> Floats:  # KDA → (doğu, kuzey)
        return np.asarray(points, np.float64).reshape(-1, 3)[:, [1, 0]]

    rows, cols = np.nonzero(walls)
    gray = np.stack([corner[1] + (cols + 0.5) * WALL_GRID_M, corner[0] + (rows + 0.5) * WALL_GRID_M], axis=1)
    low = np.array([corner[1], corner[0]])
    extent = (low, low + np.array([walls.shape[1], walls.shape[0]]) * WALL_GRID_M)
    band = np.abs(obstacles[:, 2] - meta["height"]) <= BAND_M
    known = None if shot.position is None else flat(to_scene(shot.position, offset))[0]
    path = to_scene(shot.path, offset) if len(shot.path) else np.zeros((0, 3))
    forward = shot.pose[:3, 2]
    right = bird_view(
        extent,
        gray,
        WALL_GRID_M,
        flat(obstacles[band]),
        ((flat(true_path), TRUE_COLOR), (flat(path), PATH_COLOR)),
        flat(shot.pose[:3, 3])[0],
        math.atan2(forward[0], forward[1]),  # x doğu, y kuzey
        math.atan2(shot.image.shape[1] / 2, camera[0, 0]),
        known,
        "Kuş bakışı: uçuş yüksekliği ±0,3 m",
    )
    body = np.hstack([left, right])
    seconds = f"{shot.t:.1f}".replace(".", ",")
    line = f"Kâşif · simülasyon   t = {seconds} s   " + "   ".join(shot.lines)
    return np.vstack([header(body.shape[1], line), body])


def render_all(record: Path, out: Path) -> int:
    """Kaydın (record) bütün anlık görüntülerinden kareleri out'a yazar (00000.png, ...); kare sayısını döndürür."""
    meta, files = load(record)
    walls_file = np.load(record / "duvarlar.npz")
    walls, corner = walls_file["walls"], (float(walls_file["corner"][0]), float(walls_file["corner"][1]))
    if meta["offset"] is None:
        return 0
    out.mkdir(parents=True, exist_ok=True)
    true_path: list[Floats] = []
    shot = None
    for k, path in enumerate(files):
        shot = snapshot(path, None if shot is None else shot.obstacles)
        true_path.append(shot.pose[:3, 3])
        cv2.imwrite(str(out / f"{k:05d}.png"), render(shot, meta, walls, corner, np.array(true_path)))
    return len(files)


def _summary(seconds: list[float]) -> dict[str, float]:
    if not seconds:
        return {}
    ms = np.array(seconds) * 1000.0
    return {"median": float(np.median(ms)), "max": float(ms.max()), "sum": float(ms.sum())}


def _scaled_camera(camera: Floats, source: tuple[int, int], target: tuple[int, int]) -> Floats:
    out: Floats = np.diag([target[0] / source[0], target[1] / source[1], 1.0]) @ np.asarray(camera, np.float64)
    return out


def _rendered(renderer: Any) -> Image:
    """Çizicinin görüntüsü (BGR). Filament'in ekransız çizicisi nesneler değişince ara sıra boş (siyah) görüntü
    döndürüyor (2026-12-17 gecesi karelerin ~%15'i): siyahsa yeniden çizilir."""
    for _ in range(RENDER_TRIES):
        image = np.asarray(renderer.render_to_image())
        if image.mean() > BLACK_MEAN:
            break
    return np.asarray(cv2.cvtColor(image, cv2.COLOR_RGB2BGR), np.uint8)


def render_3d(record: Path, scene: MeshScene, out: Path) -> int:
    """Üç boyutlu kareler (FUEL'in Rviz görüntüsü gibi; sahibinin isteği, 2026-12-16): yukarıdan eğik sabit bir bakış;
    sahnenin gerçek modeli tavansız ve yarı saydam gri, istasyonun her andaki haritası yüksekliğe göre renkli küpler
    (tavana yakın olanlar kesilir ki içi görünsün), drone'un gerçek yolu ve kameranın görüş konisi. Çizici Open3D'nin
    ekransız çizicisi (Filament, ekran kartında). Kayıttaki her anlık görüntüden bir kare (out/00000.png …); sayısı.
    scene: koşunun sahnesi (kayıt sahneyi saklamaz)."""
    import open3d as o3d

    meta, files = load(record)
    if meta["offset"] is None or not files:
        return 0
    offset = np.array(meta["offset"], np.float64)
    camera = np.array(meta["camera"], np.float64)
    world = scene.corners @ NED_TO_UP  # çizim dünyası: doğu, kuzey, yukarı
    floor, top = float(world[:, 2].min()), float(world[:, 2].max())
    keep = ~(world[scene.triangles][:, :, 2] > top - CEILING_CUT_M).all(axis=1)  # tavan üçgenleri çıkar
    room = o3d.geometry.TriangleMesh(
        o3d.utility.Vector3dVector(world), o3d.utility.Vector3iVector(scene.triangles[keep])
    )
    room.compute_vertex_normals()
    renderer = o3d.visualization.rendering.OffscreenRenderer(*VIEW_3D)
    view = renderer.scene
    view.set_background([1.0, 1.0, 1.0, 1.0])
    glass = o3d.visualization.rendering.MaterialRecord()
    glass.shader, glass.base_color = "defaultLitTransparency", [0.62, 0.62, 0.66, 0.28]
    lit = o3d.visualization.rendering.MaterialRecord()
    lit.shader = "defaultLit"
    line = o3d.visualization.rendering.MaterialRecord()
    line.shader, line.line_width = "unlitLine", 3.0
    view.add_geometry("oda", room, glass)
    low, high = world.min(axis=0), world.max(axis=0)
    center = (low + high) / 2
    azimuth, elevation = np.radians(EYE_AZIMUTH_DEG), np.radians(EYE_ELEVATION_DEG)
    direction = np.array([np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)])
    renderer.setup_camera(
        40.0, center, center + EYE_DISTANCE * float(np.linalg.norm(high - low)) * direction, [0, 0, 1]
    )
    corners = np.array([[x, y, 1.0] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    corners[:, 0] *= camera[0, 2] / camera[0, 0]  # görüntünün kenarı: yarım en / odak
    corners[:, 1] *= camera[1, 2] / camera[1, 1]
    out.mkdir(parents=True, exist_ok=True)
    walked: list[Floats] = []
    previous = None
    for k, path in enumerate(files):
        shot = snapshot(path, previous)
        previous = shot.obstacles
        here = shot.pose[:3, 3] @ NED_TO_UP
        walked.append(here)
        cells = to_scene(shot.obstacles, offset) @ NED_TO_UP if len(shot.obstacles) else np.zeros((0, 3))
        cells = cells[
            cells[:, 2] < min(top - CEILING_CUT_M, floor + CELLS_CUT_M)
        ]  # haritanın tavanı da (alçak olabilir)
        for name in ("harita", "yol", "koni"):
            if view.has_geometry(name):
                view.remove_geometry(name)
        if len(cells):
            view.add_geometry("harita", cubes(cells, CELL_M * 0.92, height_colors(cells[:, 2], floor, top)), lit)
        if np.ptp(np.array(walked), axis=0).max() > 1e-3:  # Filament boyutsuz nesnede durur (drone yerinde)
            trail = o3d.geometry.LineSet(
                o3d.utility.Vector3dVector(np.array(walked)),
                o3d.utility.Vector2iVector(np.stack([np.arange(len(walked) - 1), np.arange(1, len(walked))], axis=1)),
            )
            trail.paint_uniform_color([0.1, 0.1, 0.1])
            view.add_geometry("yol", trail, line)
        rays = (corners * CONE_M) @ shot.pose[:3, :3].T @ NED_TO_UP + here  # kameradan dünyaya, sonra çizim dünyası
        cone = o3d.geometry.LineSet(
            o3d.utility.Vector3dVector(np.vstack([here, rays])),
            o3d.utility.Vector2iVector([[0, 1], [0, 2], [0, 3], [0, 4], [1, 2], [2, 3], [3, 4], [4, 1]]),
        )
        cone.paint_uniform_color([0.85, 0.15, 0.15])
        view.add_geometry("koni", cone, line)
        image = _rendered(renderer)
        seconds = f"{shot.t:.1f}".replace(".", ",")
        frame = np.vstack(
            [header(image.shape[1], f"Kâşif · simülasyon   t = {seconds} s   " + "   ".join(shot.lines)), image]
        )
        legend = (
            ("gerçek sahne (yarı saydam)", (170, 165, 160)),
            ("istasyonun haritası: yüksekliğe göre renkli küpler", (60, 180, 60)),
            ("drone'un yolu", (25, 25, 25)),
            ("kameranın görüşü", (40, 40, 215)),
        )
        for row, (name, color) in enumerate(legend):
            y = frame.shape[0] - 18 - 22 * (len(legend) - 1 - row)
            cv2.rectangle(frame, (14, y - 11), (26, y + 1), color, -1)
            text(frame, name, (32, y), (40, 40, 40), 15)
        cv2.imwrite(str(out / f"{k:05d}.png"), frame)
    return len(files)
