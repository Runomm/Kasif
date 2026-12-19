"""Haritanın görselleştirmesi (sahibinin isteği, 2026-12-16; docs/bilesenler/GORSEL.md).

Çizim parçaları (simülasyonun kaydı da kullanır, kasif.sim.visual):
- walls_in_view: drone'un gözü. İstasyonun haritasındaki engeller ("sanal duvarlar") kameraya izdüşürülmüş noktalar;
  renk uzaklığı gösterir (0,5 m kırmızı … 5 m mavi), yakın nokta büyük ve uzaktakinin üstünde. Gerçek yüzeyin
  arkasında kalanlar çizilmez. Harita doğruysa noktalar gerçek yüzeylerin üstüne düşer, kayıksa yanına.
- bird_view: kuş bakışı. Gerçek yüzey (gri), istasyonun engelleri (kırmızı), gerçek yol (yeşil), istasyonun bildiği
  yol (mavi), drone ve kameranın görüş açısı. Gri kırmızının üstüne çizilir: açıkta kalan kırmızının altında gerçek
  yüzey yok (sahte engel ya da gerçek yüzeyin ölçemediği yer).

Veri setleri (DataRecorder, render_data): veri testinin zinciri (datasets.chains, --gorsel) her anahtar karede bir
anlık görüntü yazar: kare, gerçek poz, gerçek derinlik (küçük), istasyonun engelleri (8 cm'lik hücreler) ve bildiği
yol. Dizinin sonunda istasyonun dünyasını gerçeğe oturtan katı dönüşüm (anahtar karelerin yolu üzerinden; veri
testinin harita ölçüsündeki gibi), gerçek yüzey, son harita (renkli ağ) ve anahtar karelerin son pozları yazılır
(Gaussian splatting'in girdisi, kasif.splat). Çizim kayıttan sonra: her anlık görüntüden iki panelli bir kare.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

import cv2
import numpy as np
import numpy.typing as npt

from kasif import evaluation
from kasif.graph import LOOP
from kasif.occupancy import CELL_M
from kasif.planner import BAND_M

if TYPE_CHECKING:
    from kasif.loop import Loops
    from kasif.submaps import Atlas

Floats = npt.NDArray[np.float64]
Floats32 = npt.NDArray[np.float32]
Image = npt.NDArray[np.uint8]
Color = tuple[int, int, int]

HIDDEN_M = 0.3  # gerçek yüzeyin bu kadar arkasındaki sanal duvar çizilmez
NEAR_M, FAR_M = 0.2, 8.0  # izdüşürülen engellerin uzaklık aralığı
COLOR_NEAR_M, COLOR_FAR_M = 0.5, 5.0  # renk ölçeğinin uçları: yakın kırmızı, uzak mavi
DOT_SHARE, DOT_PX = 0.12, (2, 6)  # sanal duvarın noktası: hücrenin ekrandaki boyunun payı, en az ve en çok yarıçap
DOT_ALPHA = 0.85
PANEL_PX = 540  # panellerin boyu (kuş bakışı kare)
MAP_PAD_PX = 24  # kuş bakışında yanların payı
MAP_TOP_PX, LEGEND_PX = 40, 64  # kuş bakışında başlığın ve lejantın yeri
HEADER_PX = 36
FOV_M = 1.2  # kuş bakışında görüş açısının boyu
WALL_COLOR, OBSTACLE_COLOR = (110, 110, 110), (60, 60, 225)  # BGR
TRUE_COLOR, PATH_COLOR = (70, 160, 60), (200, 110, 30)
JPEG_QUALITY = 95  # veri setinin kareleri (Gaussian splatting de bunları kullanır)
DEPTH_WIDTH = 160  # saklanan gerçek derinliğin eni (gizleme sınaması için)
SPREAD_SHARE = 0.05  # up_of: kameranın sağları bundan az yayılıyorsa yukarı onlardan çıkarılmaz
PAINT_M = 0.03  # paint: ağın derinliği köşeninkinden bu kadar ayrıysa köşe o karede örtülü


def project(points: Floats, pose: Floats, camera: Floats) -> tuple[Floats, Floats]:
    """Dünyadaki noktaların kameradaki görüntüsü: piksel (u, v) ve derinlik (optik eksen boyunca). pose: kameradan
    dünyaya (kameranın z'si ileri, y'si aşağı)."""
    local = (np.asarray(points, np.float64).reshape(-1, 3) - pose[:3, 3]) @ pose[:3, :3]
    z = local[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = camera[0, 0] * local[:, 0] / z + camera[0, 2]
        v = camera[1, 1] * local[:, 1] / z + camera[1, 2]
    return np.stack([u, v], axis=1), z


def transformed(points: Floats, transform: Floats) -> Floats:
    """Noktalar (N, 3) 4 × 4 dönüşümle."""
    out: Floats = np.asarray(points, np.float64).reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    return out


def cell_of(shot: Any) -> float:
    """Yazılmış engel hücrelerinin boyu; 2026-12-19'dan önceki kayıtlarda 0,1 m (dosyada yazmıyordu)."""
    return float(shot["cell"]) if "cell" in shot else 0.1


def walls_in_view(
    image: Image, points: Floats, pose: Floats, camera: Floats, depth: Floats32 | None, title: str
) -> Image:
    """Drone'un gözü (BGR, boyu PANEL_PX): image (RGB) ve üstünde points (dünyada, (N, 3)). pose: kameradan dünyaya;
    camera: image'ın boyundaki kamera bilgisi; depth: gerçek derinlik (her boyda; yoksa gizleme yapılmaz)."""
    height, width = image.shape[:2]
    scale = PANEL_PX / height
    bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    view = np.asarray(cv2.resize(bgr, (round(width * scale), PANEL_PX), interpolation=cv2.INTER_AREA), np.uint8)
    if len(points):
        pixels, along = project(points, pose, camera)
        inside = (along > NEAR_M) & (along < FAR_M) & (pixels[:, 0] >= 0) & (pixels[:, 0] < width)
        inside &= (pixels[:, 1] >= 0) & (pixels[:, 1] < height)
        shown = np.flatnonzero(inside)
        if depth is not None and shown.size:
            rows, cols = depth.shape
            col = np.clip((pixels[shown, 0] * cols / width).astype(int), 0, cols - 1)
            row = np.clip((pixels[shown, 1] * rows / height).astype(int), 0, rows - 1)
            real = depth[row, col]
            shown = shown[~np.isfinite(real) | (real <= 0) | (along[shown] <= real + HIDDEN_M)]  # arkadakiler yok
        tint = colors(np.linalg.norm(points[shown] - pose[:3, 3], axis=1))
        size = camera[0, 0] * CELL_M / along[shown] * scale  # hücrenin ekrandaki boyu, piksel
        radius = np.clip(size * DOT_SHARE, *DOT_PX).astype(int)
        overlay = view.copy()
        for k in np.argsort(-along[shown]):
            at = (int(pixels[shown[k], 0] * scale), int(pixels[shown[k], 1] * scale))
            cv2.circle(overlay, at, int(radius[k]), tint[k], -1, cv2.LINE_AA)
        view = np.asarray(cv2.addWeighted(overlay, DOT_ALPHA, view, 1 - DOT_ALPHA, 0), np.uint8)
    caption(view, title)
    colorbar(view)
    return view


def bird_view(
    extent: tuple[Floats, Floats],
    gray: Floats,
    gray_cell: float,
    red: Floats,
    paths: Sequence[tuple[Floats, Color]],
    here: Floats,
    heading: float,
    spread: float,
    known: Floats | None,
    title: str,
    labels: tuple[str, str] = ("gerçek duvar ve eşya", "istasyonun engeli"),
    north: bool = True,
    truth: bool = True,
) -> Image:
    """Kuş bakışı (BGR, PANEL_PX kare). Bütün yerler yatay düzlemde (x sağa, y yukarı), m: extent (en küçük, en büyük
    köşe); gray: gerçek yüzey (gray_cell boyunda hücreler); red: istasyonun engelleri (CELL_M); paths: (yol, renk);
    here: drone; heading: bakış yönü (rad, x'ten y'ye); spread: yarım görüş açısı (rad); known: istasyonun bildiği
    yer. labels: lejantta gri ve kırmızının adı; north: y kuzey (kuzey oku çizilir); truth değilse gerçek konum yok
    (lejantta yalnız istasyonun engeli ve yolu)."""
    low, high = np.asarray(extent[0], np.float64), np.asarray(extent[1], np.float64)
    room = (PANEL_PX - 2 * MAP_PAD_PX, PANEL_PX - MAP_TOP_PX - LEGEND_PX)  # haritanın alanı (en, boy), piksel
    span = np.maximum(high - low, 1e-6)
    px = float(min(room[0] / span[0], room[1] / span[1]))  # piksel / metre
    left = (PANEL_PX - span[0] * px) / 2
    bottom = LEGEND_PX + (room[1] - span[1] * px) / 2

    def pixels(points: Floats) -> npt.NDArray[np.int64]:
        at = np.asarray(points, np.float64).reshape(-1, 2)
        x = np.round(left + (at[:, 0] - low[0]) * px)
        y = np.round(PANEL_PX - bottom - (at[:, 1] - low[1]) * px)
        return np.stack([x, y], axis=1).astype(np.int64)

    def pixel(point: Floats) -> tuple[int, int]:
        x, y = pixels(point)[0]
        return int(x), int(y)

    panel = np.full((PANEL_PX, PANEL_PX, 3), 248, np.uint8)
    _stamp(panel, pixels(red), max(1, math.ceil(CELL_M * px / 2)), OBSTACLE_COLOR)
    _stamp(panel, pixels(gray), max(1, math.ceil(gray_cell * px / 2)), WALL_COLOR)  # üstte: kırmızının kalanı yüzeysiz
    wedge = [pixel(here)]
    for angle in (heading - spread, heading + spread):
        wedge.append(pixel(here + FOV_M * np.array([math.cos(angle), math.sin(angle)])))
    shade = panel.copy()
    cv2.fillPoly(shade, [np.array(wedge, np.int32)], (120, 200, 255), cv2.LINE_AA)
    panel = np.asarray(cv2.addWeighted(shade, 0.35, panel, 0.65, 0), np.uint8)
    for path, color in paths:
        if len(path) > 1:
            cv2.polylines(panel, [pixels(path).astype(np.int32)], False, color, 2, cv2.LINE_AA)
    tip = pixel(here + 0.35 * np.array([math.cos(heading), math.sin(heading)]))
    cv2.circle(panel, pixel(here), 7, (40, 40, 40), -1, cv2.LINE_AA)
    cv2.line(panel, pixel(here), tip, (40, 40, 40), 3, cv2.LINE_AA)
    if known is not None:
        cv2.circle(panel, pixel(known), 5, PATH_COLOR, -1, cv2.LINE_AA)
    caption(panel, title, dark=False)
    legend = [(labels[0], WALL_COLOR), (labels[1], OBSTACLE_COLOR), ("gerçek yol", TRUE_COLOR)] if truth else []
    legend += [] if truth else [(labels[1], OBSTACLE_COLOR)]
    for k, (name, color) in enumerate((*legend, ("istasyonun bildiği yol", PATH_COLOR))):  # iki sütun
        x, y = 14 + 200 * (k % 2), PANEL_PX - LEGEND_PX + 26 + 22 * (k // 2)
        cv2.rectangle(panel, (x, y - 11), (x + 12, y + 1), color, -1)
        text(panel, name, (x + 18, y), (40, 40, 40), 14)
    bar = round(px)  # 1 m
    cv2.line(panel, (PANEL_PX - 20 - bar, PANEL_PX - 20), (PANEL_PX - 20, PANEL_PX - 20), (40, 40, 40), 3)
    text(panel, "1 m", (PANEL_PX - 20 - bar // 2 - 10, PANEL_PX - 28), (40, 40, 40), 14)
    if north:
        cv2.arrowedLine(panel, (PANEL_PX - 24, 58), (PANEL_PX - 24, 30), (40, 40, 40), 2, cv2.LINE_AA, tipLength=0.3)
        text(panel, "K", (PANEL_PX - 44, 50), (40, 40, 40), 15)
    return panel


def header(width: int, line: str) -> Image:
    """Karenin üstündeki koyu şerit."""
    strip = np.full((HEADER_PX, width, 3), 24, np.uint8)
    text(strip, line, (12, 24), size=17)
    return strip


def colors(distance: Floats) -> list[Color]:
    """Uzaklığın rengi (BGR): yakın kırmızı, uzak mavi (turbo renk ölçeği, COLOR_NEAR_M…COLOR_FAR_M)."""
    share = np.clip((np.asarray(distance) - COLOR_NEAR_M) / (COLOR_FAR_M - COLOR_NEAR_M), 0.0, 1.0)
    values = np.round(255 * (1 - share)).astype(np.uint8).reshape(-1, 1)
    mapped = cv2.applyColorMap(values, cv2.COLORMAP_TURBO).reshape(-1, 3)
    return [(int(b), int(g), int(r)) for b, g, r in mapped]


def colorbar(image: Image) -> None:
    """Sol altta uzaklığın renk ölçeği."""
    x, y, width = 16, image.shape[0] - 30, 180
    shade = image.copy()
    cv2.rectangle(shade, (x - 10, y - 30), (x + width + 10, y + 26), (20, 20, 20), -1)
    image[:] = cv2.addWeighted(shade, 0.6, image, 0.4, 0)
    for k, color in enumerate(colors(np.linspace(COLOR_NEAR_M, COLOR_FAR_M, width))):
        cv2.line(image, (x + k, y - 5), (x + k, y + 5), color, 1)
    text(image, "sanal duvarın uzaklığı", (x, y - 12), size=14)
    text(image, f"{COLOR_NEAR_M:.1f} m".replace(".", ","), (x, y + 21), size=13)
    text(image, f"{COLOR_FAR_M:.0f} m", (x + width - 24, y + 21), size=13)


def caption(image: Image, line: str, dark: bool = True) -> None:
    """Panelin sol üstünde başlık; görüntünün üstünde okunsun diye koyu, yarı saydam zeminde."""
    if dark:
        shade = image.copy()
        cv2.rectangle(shade, (0, 0), (round(8.2 * len(line)) + 20, 30), (20, 20, 20), -1)
        image[:] = cv2.addWeighted(shade, 0.6, image, 0.4, 0)
    text(image, line, (10, 21), (235, 235, 235) if dark else (40, 40, 40), 15)


def text(image: Image, line: str, org: tuple[int, int], color: Color = (235, 235, 235), size: int = 15) -> None:
    """Türkçe harfli yazı (OpenCV 5'in yazı yüzü; eski yazı işlevi yalnız ASCII basar)."""
    cv2.putText(image, line, org, color, _face(), size)


@functools.cache
def _face() -> Any:
    return cv2.FontFace("sans")


def _stamp(panel: Image, at: npt.NDArray[np.int64], half: int, color: Color) -> None:
    """Noktaları (piksel) 2·half kenarlı kareler olarak boyar (döngüsüz: her kaydırma için bir dizi ataması)."""
    if not len(at):
        return
    for dy in range(-half, half):
        for dx in range(-half, half):
            x, y = at[:, 0] + dx, at[:, 1] + dy
            inside = (x >= 0) & (x < panel.shape[1]) & (y >= 0) & (y < panel.shape[0])
            panel[y[inside], x[inside]] = color


class DataRecorder:
    """Veri setinde haritalama sürecinin kaydı (datasets.chains çağırır; --gorsel). Her dizi folder/<dizi>/'ye:
    anahtar kare başına 00000.npz …, sonunda son.npz ve harita.ply (istasyonun dünyasında, renkli ağ)."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self._here = folder
        self._depth: Callable[[int, tuple[int, int]], Floats32 | None] = lambda index, size: None
        self._camera = np.eye(3)
        self._size = (0, 0)
        self.count = 0

    def begin(
        self,
        name: str,
        camera: Floats,
        size: tuple[int, int],
        depth: Callable[[int, tuple[int, int]], Floats32 | None],
    ) -> None:
        """Yeni dizi. camera ve size: karelerin kamera bilgisi ve boyu (en, boy); depth(kare, boy): gerçek derinlik."""
        self._here = self.folder / name.replace("/", "_")
        self._here.mkdir(parents=True, exist_ok=True)
        self._camera, self._size, self._depth = np.asarray(camera, np.float64), size, depth
        self.count = 0

    def frame(
        self,
        index: int,
        image: Image,
        truth: Floats,
        closer: Loops,
        obstacles: Floats,
        frames: int,
        segments: int,
    ) -> None:
        """Bir anahtar kare işlendi: index (dizideki sırası), image (RGB), truth (gerçek poz), closer (istasyonun poz
        grafiği), obstacles (haritanın dolu kutuları), frames (haritadaki kare), segments (zincirin parçası)."""
        poses = closer.poses
        path = np.array([poses[k][:3, 3] for k in sorted(poses)]).reshape(-1, 3)
        pose = poses.get(index, np.full((4, 4), np.nan))
        small = (DEPTH_WIDTH, round(DEPTH_WIDTH * self._size[1] / self._size[0]))
        depth = self._depth(index, small)
        loops = sum(e.kind == LOOP and e.weight > 0 for e in closer.graph.edges)
        ok, jpeg = cv2.imencode(
            ".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
        )
        assert ok
        np.savez(
            self._here / f"{self.count:05d}.npz",
            index=index,
            jpeg=np.frombuffer(jpeg.tobytes(), np.uint8),
            truth=np.asarray(truth, np.float64),
            pose=pose,
            depth=np.zeros((0, 0), np.float16) if depth is None else depth.astype(np.float16),
            obstacles=np.round(obstacles / CELL_M).astype(np.int16),
            cell=CELL_M,
            path=path.astype(np.float32),
            lines=np.array((f"zincir: {segments} parça, {loops} döngü", f"haritada {frames} kare")),
        )
        self.count += 1

    def end(
        self,
        indices: list[int],
        truth: list[Floats],
        closer: Loops,
        atlas: Atlas,
        surface: Floats | None,
        up: Floats | None = None,
        truth_known: bool = True,
    ) -> None:
        """Dizinin sonu: indices ve truth haritaya giren anahtar karelerin sırası ve gerçek pozu; surface gerçek yüzey
        (yoksa None); up dünyanın yukarısı (verilmezse pozlardan, up_of). truth_known değilse (kendi kayıtlarımız:
        gerçek konum yok) truth istasyonun pozlarıdır, dönüşüm birimdir."""
        import open3d as o3d  # ağır içe aktarma: yalnız harita yazılırken

        poses = closer.poses
        pairs = [(poses[i], t) for i, t in zip(indices, truth, strict=True) if i in poses]
        transform = np.eye(4)
        if truth_known and len(pairs) >= 3:
            rotation, shift, _ = evaluation.umeyama(
                np.array([p[:3, 3] for p, _ in pairs]), np.array([t[:3, 3] for _, t in pairs]), with_scale=False
            )
            transform[:3, :3], transform[:3, 3] = rotation, shift
        estimate = np.array([poses.get(i, np.full((4, 4), np.nan)) for i in indices]).reshape(-1, 4, 4)
        np.savez(
            self._here / "son.npz",
            indices=np.array(indices),
            truth=np.array(truth).reshape(-1, 4, 4),
            estimate=estimate,
            transform=transform,
            up=up_of([t for t in truth if np.isfinite(t).all()]) if up is None else np.asarray(up, np.float64),
            truth_known=truth_known,
            surface=np.zeros((0, 3), np.float32) if surface is None else surface.astype(np.float32),
            camera=self._camera,
            size=np.array(self._size),
        )
        o3d.io.write_triangle_mesh(str(self._here / "harita.ply"), atlas.mesh())


def decoded(jpeg: npt.NDArray[np.uint8]) -> Image:
    """Kayıttaki JPEG'den kare (RGB)."""
    image = cv2.imdecode(jpeg, cv2.IMREAD_COLOR)
    assert image is not None
    return np.asarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), np.uint8)


def up_of(truth: Sequence[Floats]) -> Floats:
    """Gerçek pozlardan dünyanın yukarısı. Elde tutulan kamera dik durur (yana yatmaz): sağı (x ekseni) hep yataydır;
    kamera dönüp durdukça sağlar yatay düzlemi tarar, yukarı onların en az yayıldığı yöndür (öne eğiklik buna
    karışmaz). Kamera hep aynı yöne bakıyorsa (sağlar tek doğru) kameranın aşağısının ortalaması kullanılır; o zaman
    öne eğiklik yukarıyı eğer."""
    right = np.array([np.asarray(t)[:3, 0] for t in truth])
    down = np.mean([np.asarray(t)[:3, 1] for t in truth], axis=0)
    spread, axes = np.linalg.eigh(right.T @ right)
    if spread[1] < SPREAD_SHARE * spread[2]:  # sağlar tek doğru üstünde: yukarı onlardan çıkmaz
        flat: Floats = -down / np.linalg.norm(down)
        return flat
    up: Floats = axes[:, 0] if axes[:, 0] @ down < 0 else -axes[:, 0]
    return up


def plane(up: Floats) -> tuple[Floats, Floats]:
    """Yukarıya dik iki birim eksen (x, y; x × y = yukarı): kuş bakışının düzlemi."""
    seed = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    x = seed - (seed @ up) * up
    x /= np.linalg.norm(x)
    y: Floats = np.cross(up, x)
    return x, y


def render_data(record: Path, out: Path, name: str) -> int:
    """Veri setinin ya da kendi kaydımızın görselleştirme kaydından (record: DataRecorder'ın dizi klasörü) iki panelli
    kareler out'a (00000.png …); sayısı. Veri setinde istasyonun haritası gerçek dünyaya son.npz'deki katı dönüşümle
    oturtulur, kamera gerçek pozunda; gerçek konumu olmayan kayıtta (truth_known değil) kamera istasyonun pozundan
    bakar, gizleme istasyonun son haritasının derinliğiyle yapılır, gerçek yüzey ve gerçek yol yoktur."""
    import open3d as o3d  # ağır içe aktarma: yalnız kayıtta gerçek derinlik yoksa

    final = np.load(record / "son.npz")
    known_truth = bool(final["truth_known"]) if "truth_known" in final.files else True
    transform, up = final["transform"], final["up"]
    camera, size = final["camera"], tuple(int(v) for v in final["size"])
    axis_x, axis_y = plane(up)

    def flat(points: Floats) -> Floats:
        at = np.asarray(points, np.float64).reshape(-1, 3)
        return np.stack([at @ axis_x, at @ axis_y], axis=1)

    surface = final["surface"].astype(np.float64)
    truth = final["truth"]
    seen = np.isfinite(truth).all(axis=(1, 2))
    files = sorted(record.glob("[0-9]*.npz"))
    last = np.load(files[-1]) if files else None
    reach = [surface, truth[seen, :3, 3]]
    if last is not None and not len(surface):  # gerçek yüzey yok: kuş bakışının sınırı istasyonun haritasından
        reach.append(transformed(last["obstacles"].astype(np.float64) * cell_of(last), transform))
    corners = flat(np.vstack(reach))
    extent = (np.percentile(corners, 0.5, axis=0) - 0.3, np.percentile(corners, 99.5, axis=0) + 0.3)
    spread = math.atan2(size[0] / 2, camera[0, 0])
    small = (DEPTH_WIDTH, round(DEPTH_WIDTH * size[1] / size[0]))
    small_camera = np.diag([small[0] / size[0], small[1] / size[1], 1.0]) @ camera
    depth_of = None  # kayıtta gerçek derinlik yoksa gizleme son haritanın derinliğiyle
    if (record / "harita.ply").exists():
        mesh = o3d.io.read_triangle_mesh(str(record / "harita.ply"))
        depth_of = MeshView(mesh) if len(mesh.triangles) else None
    eye = "gerçek pozdan" if known_truth else "istasyonun pozundan"
    title = f"Kameranın gözü: istasyonun haritası (sanal duvarlar), {eye}"
    out.mkdir(parents=True, exist_ok=True)
    walked: list[Floats] = []
    count = 0
    for k, path in enumerate(files):
        shot = np.load(path)
        pose = shot["truth"]
        if not np.isfinite(pose).all():  # istasyon bu kareyi yerleştirememiş (gerçek konumu olmayan kayıt)
            continue
        image = decoded(shot["jpeg"])
        if shot["depth"].size:
            depth = shot["depth"].astype(np.float32)
        elif depth_of is not None:
            depth = depth_of.depth(pose, small_camera, small).astype(np.float32)
        else:
            depth = None
        obstacles = transformed(shot["obstacles"].astype(np.float64) * cell_of(shot), transform)
        left = walls_in_view(image, obstacles, pose, camera, depth, title)
        level = pose[:3, 3] @ up
        band = np.abs(surface @ up - level) <= BAND_M if len(surface) else np.zeros(0, bool)
        near = np.abs(obstacles @ up - level) <= BAND_M
        walked.append(pose[:3, 3])
        station_path = (flat(transformed(shot["path"], transform)), PATH_COLOR)
        paths = ((flat(np.array(walked)), TRUE_COLOR), station_path) if known_truth else (station_path,)
        known = shot["pose"]
        forward = pose[:3, 2]
        right = bird_view(
            extent,
            flat(surface[band]),
            0.02,
            flat(obstacles[near]),
            paths,
            flat(pose[:3, 3])[0],
            math.atan2(forward @ axis_y, forward @ axis_x),
            spread,
            None if not (known_truth and np.isfinite(known).all()) else flat(transformed(known[:3, 3], transform))[0],
            f"Kuş bakışı: {'kameranın' if known_truth else 'drone' + chr(39) + 'un'} yüksekliği ±0,3 m",
            labels=("gerçek yüzey", "istasyonun engeli"),
            north=False,
            truth=known_truth,
        )
        body = np.hstack([left, right])
        line = f"Kâşif · {name} · anahtar kare {k + 1}/{len(files)}   " + "   ".join(str(v) for v in shot["lines"])
        cv2.imwrite(str(out / f"{count:05d}.png"), np.vstack([header(body.shape[1], line), body]))
        count += 1
    return count


class MeshView:
    """Renkli ağın (son harita) bir kameradan görüntüsü: ışın izleme (Open3D); köşe renkleri üçgende karıştırılır,
    yüzeyin bakışa açısıyla hafif gölge verilir (derinlik algısı için). Ağ bir kez yüklenir, her bakış ucuzdur."""

    def __init__(self, mesh: Any) -> None:
        import open3d as o3d

        self._scene = o3d.t.geometry.RaycastingScene()
        self._scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        self._triangles = np.asarray(mesh.triangles, np.int64)
        count = len(mesh.vertices)
        self._colors = np.asarray(mesh.vertex_colors) if mesh.has_vertex_colors() else np.full((count, 3), 0.6)

    def render(self, pose: Floats, camera: Floats, size: tuple[int, int]) -> Image:
        """pose'dan (kameradan dünyaya) görüntü, RGB; ağın görünmediği yer koyu gri."""
        hit, directions = self._cast(pose, camera, size)
        seen = np.isfinite(hit["t_hit"].numpy())
        weights = hit["primitive_uvs"].numpy()[seen].astype(np.float64)
        corners = self._colors[self._triangles[hit["primitive_ids"].numpy()[seen].astype(np.int64)]]
        color = (1 - weights.sum(axis=1))[:, None] * corners[:, 0]
        color += weights[:, :1] * corners[:, 1] + weights[:, 1:] * corners[:, 2]
        facing = np.abs((hit["primitive_normals"].numpy()[seen] * directions[seen]).sum(axis=1))
        facing /= np.linalg.norm(directions[seen], axis=1)
        image = np.full((size[1] * size[0], 3), 40.0)
        image[seen] = 255 * color * (0.65 + 0.35 * facing)[:, None]
        out: Image = image.reshape(size[1], size[0], 3).clip(0, 255).astype(np.uint8)
        return out

    def depth(self, pose: Floats, camera: Floats, size: tuple[int, int]) -> Floats:
        """pose'dan derinlik (optik eksen boyunca, m); ağın görünmediği yer sonsuz."""
        hit, _ = self._cast(pose, camera, size)
        out: Floats = hit["t_hit"].numpy().astype(np.float64).reshape(size[1], size[0])
        return out  # ışının kamerada z bileşeni 1: boyu derinliktir

    def _cast(self, pose: Floats, camera: Floats, size: tuple[int, int]) -> tuple[Any, Floats]:
        import open3d as o3d

        width, height = size
        u, v = np.meshgrid(np.arange(width) + 0.5, np.arange(height) + 0.5)
        rays = np.stack([(u - camera[0, 2]) / camera[0, 0], (v - camera[1, 2]) / camera[1, 1], np.ones_like(u)], -1)
        directions = rays.reshape(-1, 3) @ pose[:3, :3].T
        casting = np.concatenate([np.broadcast_to(pose[:3, 3], directions.shape), directions], axis=1)
        return self._scene.cast_rays(o3d.core.Tensor(casting.astype(np.float32))), directions


def paint(mesh: Any, images: Sequence[Image], poses: Sequence[Floats], camera: Floats) -> None:
    """Ağın köşelerini karelerden boyar: her köşe, onu engelsiz gören (ağın derinliği köşeninkiyle PAINT_M içinde)
    karelerdeki renklerinin ortalaması; hiçbirinde görünmeyen gri. Veri testinin haritası renk taşımaz."""
    import open3d as o3d

    view = MeshView(mesh)
    vertices = np.asarray(mesh.vertices, np.float64)
    total, count = np.zeros((len(vertices), 3)), np.zeros(len(vertices))
    for image, pose in zip(images, poses, strict=True):
        height, width = image.shape[:2]
        depth = view.depth(pose, camera, (width, height))
        pixels, along = project(vertices, pose, camera)
        inside = (along > NEAR_M) & (pixels[:, 0] >= 0) & (pixels[:, 0] < width)
        inside &= (pixels[:, 1] >= 0) & (pixels[:, 1] < height)
        index = np.flatnonzero(inside)
        u, v = pixels[index, 0].astype(int), pixels[index, 1].astype(int)
        seen = np.abs(depth[v, u] - along[index]) <= PAINT_M
        total[index[seen]] += image[v[seen], u[seen]] / 255.0
        count[index[seen]] += 1
    colors = np.where(count[:, None] > 0, total / np.maximum(count, 1)[:, None], 0.5)
    mesh.vertex_colors = o3d.utility.Vector3dVector(colors)


CUBE_SHARE = 0.92  # küpün kenarı / hücre: aralarında ince bir boşluk, küpler tek tek seçilsin


def cubes(centers: Floats, cell: float, colors: Floats) -> Any:
    """Hücrelerin küpleri, üçgen ağı (Open3D, tensör). Yalnız görünebilen yüzler kurulur: komşusu dolu olan ve alttaki
    yüz atlanır (bakış hep yukarıdan). 125 bin hücrede 1,7 s'lik iş 0,06 s'ye indi (2026-12-19). centers: (N, 3),
    cell'in katlarında; colors: (N, 3), 0–1."""
    import open3d as o3d

    centers = np.asarray(centers, np.float64)
    grid = np.round((centers - centers.min(axis=0)) / cell).astype(np.int64) + 1
    shape = grid.max(axis=0) + 2
    solid = np.zeros(tuple(shape), bool)
    solid[tuple(grid.T)] = True
    positions, normals, tints = [], [], []
    for axis, sign in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1)):
        normal = np.zeros(3, np.int64)
        normal[axis] = sign
        bare = ~solid[tuple((grid + normal).T)]
        u, v = np.roll(np.eye(3), -(axis + 1), axis=0)[:2]  # öteki iki eksen; u × v = dikme (dışa bakan yüz)
        u, v = (u, v) if sign > 0 else (v, u)
        corners = np.array([normal + a * u + b * v for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        positions.append((centers[bare][:, None] + corners * cell * CUBE_SHARE / 2).reshape(-1, 3))
        normals.append(np.tile(normal, (4 * int(bare.sum()), 1)))
        tints.append(np.repeat(np.asarray(colors)[bare], 4, axis=0))
    quads = 4 * np.arange(sum(len(p) for p in positions) // 4, dtype=np.int32)[:, None]
    mesh = o3d.t.geometry.TriangleMesh()
    mesh.vertex.positions = o3d.core.Tensor(np.concatenate(positions).astype(np.float32))
    mesh.vertex.normals = o3d.core.Tensor(np.concatenate(normals).astype(np.float32))
    mesh.vertex.colors = o3d.core.Tensor(np.concatenate(tints).astype(np.float32))
    mesh.triangle.indices = o3d.core.Tensor(
        np.concatenate([quads + np.array([0, 1, 2], np.int32), quads + np.array([0, 2, 3], np.int32)])
    )
    return mesh


def height_colors(heights: Floats, low: float, high: float) -> Floats:
    """Yüksekliğin rengi (RGB, 0–1): alçak mavi, yüksek kırmızı (turbo renk ölçeği; FUEL'in görüntüsündeki gibi)."""
    share = np.clip((np.asarray(heights) - low) / max(high - low, 1e-6), 0.0, 1.0)
    values = np.round(255 * share).astype(np.uint8).reshape(-1, 1)
    bgr = cv2.applyColorMap(values, cv2.COLORMAP_TURBO).reshape(-1, 3)
    out: Floats = bgr[:, ::-1].astype(np.float64) / 255.0
    return out


def video(frames: Sequence[Path], out: Path, fps: float = 10.0, repeat: int = 1, hold_s: float = 1.5) -> int:
    """Karelerden video (MP4, H.264; PyAV'ın libx264'ü; PowerPoint ve tarayıcı oynatır): frames sırayla, repeat kez;
    son kare hold_s bekletilir. Boy çifte yuvarlanır (yuv420p). Yazılan kare sayısı."""
    from fractions import Fraction

    import av

    first = cv2.imread(str(frames[0]))
    assert first is not None
    height, width = first.shape[0] - first.shape[0] % 2, first.shape[1] - first.shape[1] % 2
    rate = Fraction(fps).limit_denominator(1000)
    out.parent.mkdir(parents=True, exist_ok=True)
    sequence = [p for _ in range(repeat) for p in frames] + [frames[-1]] * round(hold_s * fps)
    with av.open(str(out), mode="w", options={"movflags": "faststart"}) as container:
        stream = container.add_stream("libx264", rate=rate)
        stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
        stream.options = {"crf": "20", "preset": "slow"}
        for path in sequence:
            read = cv2.imread(str(path))
            assert read is not None
            image = np.ascontiguousarray(read[:height, :width], np.uint8)
            for packet in stream.encode(av.VideoFrame.from_ndarray(image, format="bgr24")):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    return len(sequence)
