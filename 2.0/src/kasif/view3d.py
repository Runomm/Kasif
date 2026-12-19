"""Üç boyutlu harita çizimi (docs/SIM_ISTASYONU.md, "3B harita penceresi"; sahibinin isteği, 2026-12-16 ve 17).

Yukarıdan eğik bir bakış (FUEL'in Rviz görüntüsü gibi): istasyonun haritası yüksekliğe göre renkli küpler (tavana
yakın olanlar kesilir ki içi görünsün), yolu ve kameranın görüş konisi; simde odanın gerçek modeli (tavansız, yarı
saydam gri) ve drone'un gerçek yeri (istasyonun sandığıyla arasındaki fark gözle görülür).

Çizici Open3D'nin ekransız çizicisidir (Filament, ekran kartında; Renderer). İki yerde kullanılır: istasyonun canlı
3B penceresi (Live) ve koşunun kaydından üç boyutlu kareler (kasif.sim.visual.render_3d, `--ciz3b`). Aynı kod, aynı
görünüş.

Canlı pencere AYRI BİR SÜREÇTE çizer (serve); istasyon yalnız değişeni yollar (harita, yer, bakış), resim ortak
bellekten döner. Neden: çizim istasyonun sürecindeyken harita her değiştiğinde programın bütün iş parçacıkları 1,3 s
donuyordu (Python'da aynı anda tek iş parçacığı yürür). Sahibinin şato uçuşunda (2026-12-19) 515 saniyenin 115'i donuk
geçti, zincir üç kez koptu, drone yerini şaşırdı.

Bakış bir yörüngedir: bakılan noktanın çevresinde yön, yükseliş ve uzaklık. Pencerede sol tuşla sürükleyince maket elle
tutulmuş gibi döner, sağ tuşla kayar (bakılan nokta değişir), tekerlekle yakınlaşır, çift tıklayınca başa döner.
Benzetme: masadaki maketin çevresinde dolaşarak bakmak.

Eksenler: çizim dünyası (doğu, kuzey, yukarı), m."""

from __future__ import annotations

import logging
import multiprocessing
import threading
from collections.abc import Callable
from multiprocessing.shared_memory import SharedMemory
from typing import TYPE_CHECKING, Any

import cv2
import numpy as np
import numpy.typing as npt

from kasif.evaluation import camera_rotation
from kasif.occupancy import CELL_M
from kasif.replay import NED_TO_UP
from kasif.visual import cubes, height_colors

if TYPE_CHECKING:
    from kasif.session import Session

Floats = npt.NDArray[np.float64]
Ints = npt.NDArray[np.int64]
Image = npt.NDArray[np.uint8]

SIZE = (1280, 720)  # çizimin boyu
FOV_DEG = 40.0  # bakışın görüş açısı
EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE = -115.0, 52.0, 0.95  # bakış: doğudan açı, yükseklik, köşegen payı
ELEVATION_RANGE = (5.0, 89.0)  # fareyle yükseliş bu aralıkta
DISTANCE_RANGE = (0.25, 3.0)  # tekerlekle uzaklık (köşegenin katı) bu aralıkta
TURN_PER_PX = 0.3  # sürüklemede piksel başına dönüş, derece
ZOOM_STEP = 0.9  # tekerleğin bir adımı uzaklığı bu kadarla çarpar
RENDER_TRIES, BLACK_MEAN = 5, 5.0  # boş (siyah) gelen görüntü bu kadar kez yeniden çizilir
CEILING_CUT_M = 0.35  # tavana bu kadar yakın üçgen ve hücre çizilmez (içi görünsün)
CELLS_CUT_M = 2.0  # simde hücreler zeminden bu yükseklikte kesilir: Nested'in tavanı alçak çıkabilir (ICL: 2,3 m)
CONE_M = 0.8  # kameranın görüş konisinin boyu
MIN_SPAN_M = 4.0  # gerçek uçuşta çerçeve en az bu kadar (harita küçükken bakış çok yaklaşmasın)
PERIOD_S = 0.25  # istasyonun durumuna bu aralıkla bakılır; bakış (fare) beklemeden yollanır
HEADER = 64  # ortak belleğin başı: çizilen resmin sırası (int64); ardından iki resimlik yer (biri yazılır, biri okunur)
NOMINAL = np.array([[962.962, 0.0, 642.418], [0.0, 961.113, 370.713], [0.0, 0.0, 1.0]])  # kalibrasyon yoksa
# konide Mini 3'ünki (kalibrasyon/mini3-01): Nested kamerayı kendisi kestirir, koni yalnız yön gösterir

log = logging.getLogger(__name__)


class Renderer:
    """Filament'in ekransız çizicisi ve sahnenin parçaları: oda, harita, yol, koni, gerçek yer. Onu kuran iş
    parçacığında kullanılmalı."""

    def __init__(self, size: tuple[int, int] = SIZE) -> None:
        import open3d as o3d

        self._o3d = o3d
        self._renderer = o3d.visualization.rendering.OffscreenRenderer(*size)
        self._view = self._renderer.scene
        self._view.set_background([1.0, 1.0, 1.0, 1.0])
        rendering = o3d.visualization.rendering
        self._glass = rendering.MaterialRecord()
        self._glass.shader, self._glass.base_color = "defaultLitTransparency", [0.62, 0.62, 0.66, 0.28]
        self._lit = rendering.MaterialRecord()
        self._lit.shader = "defaultLit"
        self._line = rendering.MaterialRecord()
        self._line.shader, self._line.line_width = "unlitLine", 3.0
        self.low, self.high = np.zeros(3), np.ones(3)  # çerçeve
        self.shift = np.zeros(3)  # bakılan noktanın çerçevenin ortasından kayması
        self.azimuth, self.elevation, self.distance = EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE

    def room(self, corners: Floats, triangles: Ints) -> None:
        """Sahnenin gerçek modeli (köşeler çizim dünyasında): tavan üçgenleri çıkarılır, yarı saydam gri. Çerçeve
        sahnenin kendisi olur."""
        top = float(corners[:, 2].max())
        keep = ~(corners[triangles][:, :, 2] > top - CEILING_CUT_M).all(axis=1)
        mesh = self._o3d.geometry.TriangleMesh(
            self._o3d.utility.Vector3dVector(corners), self._o3d.utility.Vector3iVector(triangles[keep])
        )
        mesh.compute_vertex_normals()
        self._replace("oda", mesh, self._glass)
        self.low, self.high = corners.min(axis=0), corners.max(axis=0)

    def cells(self, centers: Floats, low: float, high: float) -> None:
        """Haritanın hücreleri (CELL_M'lik küpler), yüksekliğe göre renkli (low: mavi, high: kırmızı)."""
        if len(centers):
            self._replace("harita", cubes(centers, CELL_M, height_colors(centers[:, 2], low, high)), self._lit)
        else:
            self._remove("harita")

    def path(self, points: Floats, name: str = "yol", color: tuple[float, float, float] = (0.1, 0.1, 0.1)) -> None:
        """Yol (çizgi). Filament boyutsuz nesnede durur: yol bir noktadaysa çizilmez."""
        if len(points) < 2 or float(np.ptp(points, axis=0).max()) <= 1e-3:
            self._remove(name)
            return
        segments = np.stack([np.arange(len(points) - 1), np.arange(1, len(points))], axis=1)
        line = self._o3d.geometry.LineSet(
            self._o3d.utility.Vector3dVector(points), self._o3d.utility.Vector2iVector(segments)
        )
        line.paint_uniform_color(list(color))
        self._replace(name, line, self._line)

    def cone(
        self,
        here: Floats,
        rotation: Floats,
        camera: Floats,
        name: str = "koni",
        color: tuple[float, float, float] = (0.85, 0.15, 0.15),
    ) -> None:
        """Kameranın görüş konisi: here (çizim dünyasında yer), rotation (kameradan çizim dünyasına; sütunlar sağ,
        aşağı, ileri), camera (iç parametreler; görüntünün kenarı)."""
        corners = np.array([[x, y, 1.0] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        corners[:, 0] *= camera[0, 2] / camera[0, 0]  # görüntünün kenarı: yarım en / odak
        corners[:, 1] *= camera[1, 2] / camera[1, 1]
        rays = (corners * CONE_M) @ np.asarray(rotation).T + here
        line = self._o3d.geometry.LineSet(
            self._o3d.utility.Vector3dVector(np.vstack([here, rays])),
            self._o3d.utility.Vector2iVector([[0, 1], [0, 2], [0, 3], [0, 4], [1, 2], [2, 3], [3, 4], [4, 1]]),
        )
        line.paint_uniform_color(list(color))
        self._replace(name, line, self._line)

    def marker(self, name: str, here: Floats | None, color: tuple[float, float, float]) -> None:
        """Küçük bir küre (ör. drone'un gerçek yeri); here None ise kaldırılır."""
        if here is None:
            self._remove(name)
            return
        ball = self._o3d.geometry.TriangleMesh.create_sphere(radius=0.08)
        ball.translate(np.asarray(here, np.float64))
        ball.paint_uniform_color(list(color))
        ball.compute_vertex_normals()
        self._replace(name, ball, self._lit)

    def render(self) -> Image:
        """Bakış yörüngeden kurulur, görüntü çizilir (BGR). Filament'in ekransız çizicisi nesneler değişince ara sıra
        boş (siyah) görüntü döndürüyor (2026-12-17 gecesi karelerin ~%15'i): siyahsa yeniden çizilir."""
        center = (self.low + self.high) / 2.0 + self.shift
        azimuth, elevation = np.radians(self.azimuth), np.radians(self.elevation)
        direction = np.array(
            [np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth), np.sin(elevation)]
        )
        reach = self.distance * max(float(np.linalg.norm(self.high - self.low)), 1e-3)
        self._renderer.setup_camera(FOV_DEG, center, center + reach * direction, [0, 0, 1])
        image = np.zeros((1, 1, 3), np.uint8)
        for _ in range(RENDER_TRIES):
            image = np.asarray(self._renderer.render_to_image())
            if image.mean() > BLACK_MEAN:
                break
        return np.asarray(cv2.cvtColor(image, cv2.COLOR_RGB2BGR), np.uint8)

    def close(self) -> None:
        self._view.clear_geometry()

    def _replace(self, name: str, geometry: Any, material: Any) -> None:
        self._remove(name)
        self._view.add_geometry(name, geometry, material)

    def _remove(self, name: str) -> None:
        if self._view.has_geometry(name):
            self._view.remove_geometry(name)


def serve(connection: Any, name: str, size: tuple[int, int], make: Callable[[tuple[int, int]], Any] = Renderer) -> None:
    """Çizim sürecinin gövdesi. connection'dan değişenler gelir (sözlük; Live._news ve "view", "close"); birikenlerin
    yalnız sonuncusu çizilir. Resim name adlı ortak belleğe yazılır. Hata olursa metni connection'a yollanır."""
    memory = SharedMemory(name=name)
    count = np.ndarray((1,), np.int64, memory.buf)
    pictures = np.ndarray((2, size[1], size[0], 3), np.uint8, memory.buf, HEADER)
    try:
        renderer = make(size)
        while True:
            news = dict(connection.recv())
            while connection.poll(0):
                news |= connection.recv()
            if "close" in news:
                break
            _apply(renderer, news)
            turn = int(count[0]) + 1
            pictures[turn % 2] = renderer.render()
            count[0] = turn
        renderer.close()
    except EOFError:  # istasyon kapandı
        pass
    except Exception as error:  # ekran kartı ya da Filament yok, çizim bozuldu: pencere söyler
        connection.send(f"3B çizim durdu: {type(error).__name__}: {error}")
    finally:
        del count, pictures
        memory.close()


def _apply(renderer: Any, news: dict[str, Any]) -> None:
    """Değişenleri çiziciye işler."""
    if "room" in news:
        renderer.room(*news["room"])
    if "frame" in news:
        renderer.low, renderer.high = news["frame"]
    if "cells" in news:
        renderer.cells(*news["cells"])
    if "path" in news:
        renderer.path(news["path"])
    if "cone" in news:
        renderer.cone(*news["cone"])
    if "marker" in news:
        renderer.marker("gerçek", news["marker"], (0.2, 0.2, 0.2))
    if "view" in news:
        renderer.azimuth, renderer.elevation, renderer.distance, renderer.shift = news["view"]


class Live:
    """İstasyonun canlı 3B haritası: çizim sürecini kurar, değişenleri ona kendi iş parçacığından yollar; pencere
    image'i okur. rotate, pan, zoom ve reset bakışı değiştirir (pencereden; hiçbiri beklemez)."""

    def __init__(
        self,
        session: Session,
        size: tuple[int, int] = SIZE,
        period_s: float = PERIOD_S,
        launch: Callable[..., Any] | None = None,
    ) -> None:
        """launch: serve'ü (bağlantı, bellek adı, boy) ile başlatan (testte iş parçacığı); verilmezse ayrı süreç."""
        self.session, self._size, self._period_s = session, size, period_s
        self.error: str | None = None
        self._launch = launch or _process
        self._lock = threading.Lock()
        self._view = [EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE]
        self._shift = np.zeros(3)
        self._turned = True  # bakış değişti, daha yollanmadı
        self._span = MIN_SPAN_M  # çerçevenin köşegeni, m (kaydırmanın ölçüsü)
        self._low, self._high = 0.0, 1.0  # simde sahnenin en alçak ve en yüksek yeri (renk ve tavan kesimi)
        self._sent: dict[str, object] = {}  # son yollananlar
        self._picture: Image | None = None
        self._shown = 0  # _picture'ın sırası
        self._halt, self._wake = threading.Event(), threading.Event()
        self._memory: SharedMemory | None = None
        self._worker: Any = None
        self._link: Any = None
        self._thread = threading.Thread(target=self._run, name="kasif-3b", daemon=True)

    def start(self) -> Live:
        width, height = self._size
        self._memory = SharedMemory(create=True, size=HEADER + 2 * width * height * 3)
        np.ndarray((1,), np.int64, self._memory.buf)[0] = 0
        self._link, far = multiprocessing.get_context("spawn").Pipe()
        self._worker = self._launch(far, self._memory.name, self._size)
        self._thread.start()
        return self

    def close(self) -> None:
        self._halt.set()
        self._wake.set()
        if self._thread.is_alive():
            self._thread.join(timeout=10.0)
        memory, self._memory = self._memory, None
        if memory is not None:
            memory.close()
            memory.unlink()

    @property
    def image(self) -> Image | None:
        """Son çizilen resim (BGR); daha çizilmediyse None. Yeni resim yoksa aynı dizi döner."""
        if self._memory is not None:
            count = int(np.ndarray((1,), np.int64, self._memory.buf)[0])
            if count != self._shown:
                shape = (2, self._size[1], self._size[0], 3)
                self._picture = np.ndarray(shape, np.uint8, self._memory.buf, HEADER)[count % 2].copy()
                self._shown = count
        return self._picture

    def rotate(self, dx_px: float, dy_px: float) -> None:
        """Sol tuşla sürükleme: maket elle tutulmuş gibi döner. Sağa çekince sağa döner, aşağı çekince üstü görünür."""
        low, high = ELEVATION_RANGE
        with self._lock:
            self._view[0] -= dx_px * TURN_PER_PX
            self._view[1] = min(high, max(low, self._view[1] + dy_px * TURN_PER_PX))
        self._look()

    def pan(self, dx_px: float, dy_px: float) -> None:
        """Sağ tuşla sürükleme: maket masada kayar; bakılan (çevresinde dönülen) nokta değişir."""
        with self._lock:
            azimuth, elevation = np.radians(self._view[0]), np.radians(self._view[1])
            meters = 2.0 * self._view[2] * self._span * float(np.tan(np.radians(FOV_DEG / 2))) / self._size[1]
            right = np.array([-np.sin(azimuth), np.cos(azimuth), 0.0])
            ahead = np.array([-np.cos(azimuth), -np.sin(azimuth), 0.0]) / max(float(np.sin(elevation)), 0.3)
            self._shift = self._shift + meters * (ahead * dy_px - right * dx_px)
        self._look()

    def zoom(self, steps: float) -> None:
        """Tekerlek: artı yakınlaşır."""
        low, high = DISTANCE_RANGE
        with self._lock:
            self._view[2] = min(high, max(low, self._view[2] * ZOOM_STEP**steps))
        self._look()

    def reset(self) -> None:
        with self._lock:
            self._view, self._shift = [EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE], np.zeros(3)
        self._look()

    def _look(self) -> None:
        self._turned = True
        self._wake.set()

    def _run(self) -> None:
        """Değişenleri yollar. Yalnız bu iş parçacığı yollar: çizici meşgulken yollama bekler, pencere beklememeli."""
        try:
            while not self._halt.is_set():
                if self._link.poll(0):
                    self.error = str(self._link.recv())
                    return
                news = self._news()
                if self._turned:
                    self._turned = False
                    with self._lock:
                        news["view"] = (*self._view, self._shift)
                if news:
                    self._link.send(news)
                if self._wake.wait(self._period_s):
                    self._wake.clear()
            self._link.send({"close": True})
            self._worker.join(timeout=5.0)
        except (EOFError, OSError) as error:
            self.error = f"3B çizim süreci kapandı: {error}"
        except Exception as error:
            log.exception("3B harita durdu")
            self.error = f"3B harita durdu: {error}"
        finally:
            if self._worker.is_alive() and hasattr(self._worker, "terminate"):
                self._worker.terminate()

    def _news(self) -> dict[str, Any]:
        """Son yollanandan beri değişenler."""
        session, sim = self.session, self.session.sim
        out: dict[str, Any] = {}
        points, path = session.station.overview()  # istasyonun dünyası (doğu, kuzey, yukarı)
        status = session.station.status()
        shift, offset = np.zeros(3), None
        if sim is not None:
            if self._new("room", id(sim.scene)):
                corners = sim.scene.corners @ NED_TO_UP
                low, high = corners.min(axis=0), corners.max(axis=0)
                out["room"] = (corners, sim.scene.triangles)
                self._span, self._low, self._high = float(np.linalg.norm(high - low)), float(low[2]), float(high[2])
            offset = sim.offset()  # istasyonun dünyasından sahneye (KDA); ilk anahtar kareye dek yok
            if offset is None:
                points, path = np.zeros((0, 3)), np.zeros((0, 3))
            else:
                shift = NED_TO_UP @ offset
        place = None if offset is None else tuple(np.round(offset, 3).tolist())
        if self._new("cells", (id(points) if len(points) else None, place)):
            cells = points + shift
            if sim is not None:
                cells = cells[cells[:, 2] < min(self._high - CEILING_CUT_M, self._low + CELLS_CUT_M)]
                out["cells"] = (cells, self._low, self._high)
            else:
                heights = cells[:, 2] if len(cells) else np.array([0.0, 1.0])
                out["cells"] = (cells, float(heights.min()), float(heights.max()))
        if self._new("path", (id(path) if len(path) else None, place)):
            out["path"] = path + shift
        position, sample = status.position, status.telemetry
        gimbal = None if sample is None or sample.gimbal is None else sample.gimbal[1]
        if position is not None and status.heading_deg is not None and gimbal is not None:
            here = np.asarray(position) + shift
            if self._new("cone", (*np.round(here, 2).tolist(), round(status.heading_deg), round(gimbal))):
                camera = session.station.camera
                rotation = NED_TO_UP @ camera_rotation(gimbal, status.heading_deg)
                out["cone"] = (here, rotation, NOMINAL if camera is None else camera)
        if sim is not None:
            real = NED_TO_UP @ sim.bridge.drone.position
            if self._new("marker", tuple(np.round(real, 2).tolist())):
                out["marker"] = real
        elif "cells" in out or "path" in out or "cone" in out:
            frame = _frame(points, path, position)
            self._span = float(np.linalg.norm(frame[1] - frame[0]))
            out["frame"] = frame
        return out

    def _new(self, key: str, value: object) -> bool:
        """Değer son yollanandan farklı mı; farklıysa yollanmış sayılır."""
        if key in self._sent and self._sent[key] == value:
            return False
        self._sent[key] = value
        return True


def _process(connection: Any, name: str, size: tuple[int, int]) -> Any:
    """serve'ü ayrı bir süreçte başlatır."""
    process = multiprocessing.get_context("spawn").Process(
        target=serve, args=(connection, name, size), name="kasif-3b", daemon=True
    )
    process.start()
    connection.close()
    return process


def _frame(points: Floats, path: Floats, position: Any) -> tuple[Floats, Floats]:
    """Gerçek uçuşta çerçeve (en küçük ve en büyük köşe) haritanın kendisi: en az MIN_SPAN_M, drone'un çevresinde
    büyür."""
    parts = [np.asarray(points).reshape(-1, 3), np.asarray(path).reshape(-1, 3)]
    if position is not None:
        parts.append(np.asarray(position, np.float64).reshape(1, 3))
    everything = np.vstack(parts)
    if not len(everything):
        everything = np.zeros((1, 3))
    low, high = everything.min(axis=0), everything.max(axis=0)
    middle = (low + high) / 2.0
    half = np.maximum((high - low) / 2.0, MIN_SPAN_M / 2.0)
    return middle - half, middle + half
