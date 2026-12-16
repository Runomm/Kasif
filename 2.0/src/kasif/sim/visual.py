"""Simülasyonun görselleştirmesi (sahibinin isteği: soru 9 ve 2026-12-16; SIMULASYON.md, "Görselleştirme").

İki adım; çizim koşuyu yavaşlatmasın diye koşudan sonra yapılır. Benzetme: maç kaydı; oyun sırasında kamera kaydeder,
yorum sonra çizilir.
- Kayıt (Recorder): koşu sırasında her PERIOD_S'de bir anlık görüntü diske yazılır: drone'un son karesi (JPEG), o
  karenin gerçek kamera pozu ve gerçek derinliği (küçük), istasyonun engelleri ve yolu (üstten görünüş; 10 cm'lik
  hücreler), istasyonun bildiği yer, otopilotun ve emniyetin durumu. Koşunun sonunda (finish) istasyonun dünyasını
  sahneye oturtan kayma ve gerçek duvarların uçuş yüksekliğindeki kesiti yazılır.
- Çizim (render): her anlık görüntüden iki panelli bir kare (PNG).
  - Solda drone'un gözü. Üstünde istasyonun haritasındaki engeller, gerçek kameradan izdüşürülmüş, uzaklığa göre renkli
    yarı saydam bir örtü ("drone'un gördüğü sanal duvarlar"). Harita doğruysa örtü gerçek yüzeylerin üstüne düşer;
    kayıksa yanına. Gerçek yüzeyin arkasında kalan hücreler çizilmez.
  - Sağda kuş bakışı: gerçek duvarlar ve eşyalar (uçuş yüksekliğinin ±BAND_M bandında, gri), istasyonun engelleri
    (aynı bantta, kırmızı), gerçek yol (yeşil), istasyonun bildiği yol (mavi), drone ve kameranın görüş açısı.
  Kareler sırayla izlenince haritanın nasıl oluştuğu görülür.
Eksenler: sahne KDA (kuzey, doğu, aşağı); istasyonun üstten görünüşü (doğu, kuzey, yukarı), başlangıcı ilk anahtar
karenin yeri.
"""

from __future__ import annotations

import functools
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

Floats = npt.NDArray[np.float64]
Image = npt.NDArray[np.uint8]

PERIOD_S = 0.5  # anlık görüntülerin aralığı
CELL_M = 0.1  # istasyonun engel hücresi (Station.overview)
DEPTH_SIZE = (160, 90)  # saklanan gerçek derinliğin boyu (gizleme sınaması için)
HIDDEN_M = 0.3  # gerçek yüzeyin bu kadar arkasındaki sanal duvar çizilmez
NEAR_M, FAR_M = 0.2, 8.0  # izdüşürülen engellerin uzaklık aralığı
COLOR_NEAR_M, COLOR_FAR_M = 0.5, 5.0  # renk ölçeğinin uçları: yakın kırmızı, uzak mavi
DOT_SHARE, DOT_PX = 0.12, (2, 6)  # sanal duvarın noktası: hücrenin ekrandaki boyunun payı, en az ve en çok yarıçap
DOT_ALPHA = 0.85
VIEW_SIZE = (960, 540)  # sol panel
MAP_PX = 540  # sağ panel (kare)
MAP_PAD_PX = 24  # kuş bakışında yanların payı
MAP_TOP_PX, LEGEND_PX = 40, 64  # kuş bakışında başlığın ve lejantın yeri
HEADER_PX = 36
FOV_M = 1.2  # kuş bakışında görüş açısının boyu
WALL_COLOR, OBSTACLE_COLOR = (175, 175, 175), (50, 50, 215)  # BGR
TRUE_COLOR, PATH_COLOR = (70, 160, 60), (200, 110, 30)
WALL_GRID_M = 0.05  # gerçek duvar kesitinin hücresi
WALL_NEAR_M = 0.06  # sahnenin yüzeyine bu kadar yakın nokta duvar sayılır
MARGIN_M = 0.5  # kuş bakışında sahnenin çevresine pay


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


def project(points: Floats, pose: Floats, camera: Floats) -> tuple[Floats, Floats]:
    """Sahnedeki noktaların (KDA) kameradaki görüntüsü: piksel (u, v) ve derinlik (optik eksen boyunca)."""
    local = (np.asarray(points, np.float64) - pose[:3, 3]) @ pose[:3, :3]
    z = local[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = camera[0, 0] * local[:, 0] / z + camera[0, 2]
        v = camera[1, 1] * local[:, 1] / z + camera[1, 2]
    return np.stack([u, v], axis=1), z


def render(
    shot: Snapshot, meta: dict[str, Any], walls: npt.NDArray[np.bool_], corner: tuple[float, float], true_path: Floats
) -> Image:
    """İki panelli kare (BGR): solda drone'un gözü ve sanal duvarlar, sağda kuş bakışı. true_path: o ana dek gerçek
    kamera yerleri (KDA)."""
    offset = np.array(meta["offset"], np.float64)
    camera = np.array(meta["camera"], np.float64)
    left = _drone_view(shot, offset, camera)
    right = _bird_view(shot, offset, camera, meta["height"], walls, corner, true_path)
    body = np.hstack([left, right])
    header = np.full((HEADER_PX, body.shape[1], 3), 24, np.uint8)
    seconds = f"{shot.t:.1f}".replace(".", ",")
    _text(header, f"Kâşif · simülasyon   t = {seconds} s   " + "   ".join(shot.lines), (12, 24), size=17)
    return np.vstack([header, body])


def _drone_view(shot: Snapshot, offset: Floats, camera: Floats) -> Image:
    """Kare ve üstünde sanal duvarlar: her engel hücresi bir nokta, uzaklığa göre renkli; yakın olan büyük ve
    uzaktakinin üstüne çizilir."""
    height, width = shot.image.shape[:2]
    scale = VIEW_SIZE[0] / width
    bgr = cv2.cvtColor(shot.image, cv2.COLOR_RGB2BGR)
    view = np.asarray(cv2.resize(bgr, VIEW_SIZE, interpolation=cv2.INTER_AREA), np.uint8)
    if len(shot.obstacles):
        points = to_scene(shot.obstacles, offset)
        pixels, depth = project(points, shot.pose, camera)
        inside = (depth > NEAR_M) & (depth < FAR_M) & (pixels[:, 0] >= 0) & (pixels[:, 0] < width)
        inside &= (pixels[:, 1] >= 0) & (pixels[:, 1] < height)
        dw, dh = shot.depth.shape[1], shot.depth.shape[0]
        col = np.clip((pixels[inside, 0] * dw / width).astype(int), 0, dw - 1)
        row = np.clip((pixels[inside, 1] * dh / height).astype(int), 0, dh - 1)
        real = shot.depth[row, col]
        shown = np.flatnonzero(inside)[(real <= 0) | (depth[inside] <= real + HIDDEN_M)]  # arkadakiler çizilmez
        distance = np.linalg.norm(points[shown] - shot.pose[:3, 3], axis=1)
        colors = _colors(distance)
        size = camera[0, 0] * CELL_M / depth[shown] * scale  # hücrenin ekrandaki boyu, piksel
        radius = np.clip(size * DOT_SHARE, *DOT_PX).astype(int)
        overlay = view.copy()
        for k in np.argsort(-depth[shown]):
            x, y = int(pixels[shown[k], 0] * scale), int(pixels[shown[k], 1] * scale)
            cv2.circle(overlay, (x, y), int(radius[k]), colors[k], -1, cv2.LINE_AA)
        view = np.asarray(cv2.addWeighted(overlay, DOT_ALPHA, view, 1 - DOT_ALPHA, 0), np.uint8)
    _caption(view, "Drone'un gözü: istasyonun haritası (sanal duvarlar), gerçek kameradan")
    _colorbar(view)
    return view


def _bird_view(
    shot: Snapshot,
    offset: Floats,
    camera: Floats,
    height: float,
    walls: npt.NDArray[np.bool_],
    corner: tuple[float, float],
    true_path: Floats,
) -> Image:
    """Kuş bakışı, kuzey yukarıda: gerçek duvarlar, istasyonun engelleri (uçuş yüksekliğinin bandında), iki yol, drone
    ve görüş açısı."""
    rows, cols = walls.shape
    room = (MAP_PX - 2 * MAP_PAD_PX, MAP_PX - MAP_TOP_PX - LEGEND_PX)  # haritanın alanı (en, boy), piksel
    px = min(room[0] / (cols * WALL_GRID_M), room[1] / (rows * WALL_GRID_M))  # piksel / metre
    left = (MAP_PX - cols * WALL_GRID_M * px) / 2
    bottom = LEGEND_PX + (room[1] - rows * WALL_GRID_M * px) / 2

    def pixel(north: float, east: float) -> tuple[int, int]:
        return round(left + (east - corner[1]) * px), round(MAP_PX - bottom - (north - corner[0]) * px)

    panel = np.full((MAP_PX, MAP_PX, 3), 248, np.uint8)
    north_cells, east_cells = np.nonzero(walls)
    cell = max(1, round(WALL_GRID_M * px / 2))
    for n, e in zip(north_cells, east_cells, strict=True):
        x, y = pixel(corner[0] + (n + 0.5) * WALL_GRID_M, corner[1] + (e + 0.5) * WALL_GRID_M)
        cv2.rectangle(panel, (x - cell, y - cell), (x + cell, y + cell), WALL_COLOR, -1)
    if len(shot.obstacles):
        points = to_scene(shot.obstacles, offset)
        half = max(1, round(CELL_M * px / 2))
        for n, e, _ in points[np.abs(points[:, 2] - height) <= BAND_M]:
            x, y = pixel(n, e)
            cv2.rectangle(panel, (x - half, y - half), (x + half - 1, y + half - 1), OBSTACLE_COLOR, -1)
    north, east = shot.pose[0, 3], shot.pose[1, 3]
    forward = shot.pose[:3, 2]
    yaw = math.atan2(forward[1], forward[0])
    spread = math.atan2(shot.image.shape[1] / 2, camera[0, 0])  # kameranın yarım yatay görüş açısı
    here = pixel(north, east)
    wedge = [here] + [
        pixel(north + FOV_M * math.cos(a), east + FOV_M * math.sin(a)) for a in (yaw - spread, yaw + spread)
    ]
    shade = panel.copy()
    cv2.fillPoly(shade, [np.array(wedge, np.int32)], (120, 200, 255), cv2.LINE_AA)
    panel = np.asarray(cv2.addWeighted(shade, 0.35, panel, 0.65, 0), np.uint8)
    for path, color in (
        (true_path, TRUE_COLOR),
        (to_scene(shot.path, offset) if len(shot.path) else shot.path, PATH_COLOR),
    ):
        if len(path) > 1:
            line = np.array([pixel(n, e) for n, e, _ in path], np.int32)
            cv2.polylines(panel, [line], False, color, 2, cv2.LINE_AA)
    cv2.circle(panel, here, 7, (40, 40, 40), -1, cv2.LINE_AA)
    cv2.line(
        panel, here, pixel(north + 0.35 * math.cos(yaw), east + 0.35 * math.sin(yaw)), (40, 40, 40), 3, cv2.LINE_AA
    )
    if shot.position is not None:
        known = to_scene(shot.position, offset)[0]
        cv2.circle(panel, pixel(known[0], known[1]), 5, PATH_COLOR, -1, cv2.LINE_AA)
    _caption(panel, "Kuş bakışı: uçuş yüksekliği ±0,3 m", dark=False)
    legend = (
        ("gerçek duvar ve eşya", WALL_COLOR),
        ("istasyonun engeli", OBSTACLE_COLOR),
        ("gerçek yol", TRUE_COLOR),
        ("istasyonun bildiği yol", PATH_COLOR),
    )
    for k, (text, color) in enumerate(legend):  # iki sütun
        x, y = 14 + 200 * (k % 2), MAP_PX - LEGEND_PX + 26 + 22 * (k // 2)
        cv2.rectangle(panel, (x, y - 11), (x + 12, y + 1), color, -1)
        _text(panel, text, (x + 18, y), (40, 40, 40), 14)
    bar = round(px)  # 1 m
    cv2.line(panel, (MAP_PX - 20 - bar, MAP_PX - 20), (MAP_PX - 20, MAP_PX - 20), (40, 40, 40), 3)
    _text(panel, "1 m", (MAP_PX - 20 - bar // 2 - 10, MAP_PX - 28), (40, 40, 40), 14)
    cv2.arrowedLine(panel, (MAP_PX - 24, 58), (MAP_PX - 24, 30), (40, 40, 40), 2, cv2.LINE_AA, tipLength=0.3)
    _text(panel, "K", (MAP_PX - 44, 50), (40, 40, 40), 15)
    return panel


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


def _colors(distance: Floats) -> list[tuple[int, int, int]]:
    """Uzaklığın rengi (BGR): yakın kırmızı, uzak mavi (turbo renk ölçeği, COLOR_NEAR_M…COLOR_FAR_M)."""
    share = np.clip((distance - COLOR_NEAR_M) / (COLOR_FAR_M - COLOR_NEAR_M), 0.0, 1.0)
    values = np.round(255 * (1 - share)).astype(np.uint8).reshape(-1, 1)
    mapped = cv2.applyColorMap(values, cv2.COLORMAP_TURBO).reshape(-1, 3)
    return [(int(b), int(g), int(r)) for b, g, r in mapped]


def _colorbar(image: Image) -> None:
    """Sol altta uzaklığın renk ölçeği."""
    x, y, width = 16, image.shape[0] - 30, 180
    shade = image.copy()
    cv2.rectangle(shade, (x - 10, y - 30), (x + width + 10, y + 26), (20, 20, 20), -1)
    image[:] = cv2.addWeighted(shade, 0.6, image, 0.4, 0)
    ramp = _colors(np.linspace(COLOR_NEAR_M, COLOR_FAR_M, width))
    for k, color in enumerate(ramp):
        cv2.line(image, (x + k, y - 5), (x + k, y + 5), color, 1)
    _text(image, "sanal duvarın uzaklığı", (x, y - 12), size=14)
    _text(image, f"{COLOR_NEAR_M:.1f} m".replace(".", ","), (x, y + 21), size=13)
    _text(image, f"{COLOR_FAR_M:.0f} m", (x + width - 24, y + 21), size=13)


def _caption(image: Image, text: str, dark: bool = True) -> None:
    """Panelin sol üstünde başlık; görüntünün üstünde okunsun diye koyu, yarı saydam zeminde."""
    width = round(8.2 * len(text)) + 20
    if dark:
        shade = image.copy()
        cv2.rectangle(shade, (0, 0), (width, 30), (20, 20, 20), -1)
        image[:] = cv2.addWeighted(shade, 0.6, image, 0.4, 0)
    _text(image, text, (10, 21), (235, 235, 235) if dark else (40, 40, 40), 15)


@functools.cache
def _face() -> Any:
    return cv2.FontFace("sans")


def _text(
    image: Image, text: str, org: tuple[int, int], color: tuple[int, int, int] = (235, 235, 235), size: int = 15
) -> None:
    """Türkçe harfli yazı (OpenCV 5'in yazı yüzü; eski yazı işlevi yalnız ASCII basar)."""
    cv2.putText(image, text, org, color, _face(), size)
