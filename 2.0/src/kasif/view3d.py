"""Üç boyutlu harita çizimi (docs/SIM_ISTASYONU.md, "3B harita penceresi"; sahibinin isteği, 2026-12-16 ve 17).

Yukarıdan eğik bir bakış (FUEL'in Rviz görüntüsü gibi): istasyonun haritası yüksekliğe göre renkli küpler (tavana
yakın olanlar kesilir ki içi görünsün), yolu ve kameranın görüş konisi; simde odanın gerçek modeli (tavansız, yarı
saydam gri) ve drone'un gerçek yeri (istasyonun sandığıyla arasındaki fark gözle görülür).

Çizici Open3D'nin ekransız çizicisidir (Filament, ekran kartında; Renderer). İki yerde kullanılır: istasyonun canlı
3B penceresi (Live: kendi iş parçacığında, saniyede 2 kez) ve koşunun kaydından üç boyutlu kareler
(kasif.sim.visual.render_3d, `--ciz3b`). Aynı kod, aynı görünüş.

Bakış bir yörüngedir: çerçevenin (sahnenin ya da haritanın) ortası çevresinde yön, yükseliş ve uzaklık. Pencerede
fareyle sürükleyince döner, tekerlekle yakınlaşır, çift tıklayınca başa döner. Benzetme: masadaki maketin çevresinde
dolaşarak bakmak.

Eksenler: çizim dünyası (doğu, kuzey, yukarı), m."""

from __future__ import annotations

import logging
import threading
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
TURN_PER_PX = 0.4  # sürüklemede piksel başına dönüş, derece
ZOOM_STEP = 0.9  # tekerleğin bir adımı uzaklığı bu kadarla çarpar
RENDER_TRIES, BLACK_MEAN = 5, 5.0  # boş (siyah) gelen görüntü bu kadar kez yeniden çizilir
CEILING_CUT_M = 0.35  # tavana bu kadar yakın üçgen ve hücre çizilmez (içi görünsün)
CELLS_CUT_M = 2.0  # simde hücreler zeminden bu yükseklikte kesilir: Nested'in tavanı alçak çıkabilir (ICL: 2,3 m)
CONE_M = 0.8  # kameranın görüş konisinin boyu
MIN_SPAN_M = 4.0  # gerçek uçuşta çerçeve en az bu kadar (harita küçükken bakış çok yaklaşmasın)
PERIOD_S = 0.5  # canlı çizimin aralığı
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
            self._replace("harita", cubes(centers, CELL_M * 0.92, height_colors(centers[:, 2], low, high)), self._lit)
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
        center = (self.low + self.high) / 2.0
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


class Live:
    """İstasyonun canlı 3B haritası. Kendi iş parçacığında PERIOD_S'de bir çizer (Filament'i kuran iş parçacığı);
    pencere image'i okur. rotate, zoom ve reset bakışı değiştirir (pencereden)."""

    def __init__(self, session: Session, size: tuple[int, int] = SIZE, period_s: float = PERIOD_S) -> None:
        self.session, self._size, self._period_s = session, size, period_s
        self.image: Image | None = None
        self.error: str | None = None
        self._lock = threading.Lock()
        self._view = [EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE]
        self._halt = threading.Event()
        self._thread = threading.Thread(target=self._run, name="kasif-3b", daemon=True)

    def start(self) -> Live:
        self._thread.start()
        return self

    def close(self) -> None:
        self._halt.set()
        if self._thread.is_alive():
            self._thread.join(timeout=10.0)

    def rotate(self, dx_px: float, dy_px: float) -> None:
        """Fareyle sürükleme: sağa sürükleyince maket sağa döner, yukarı sürükleyince daha yukarıdan bakılır."""
        low, high = ELEVATION_RANGE
        with self._lock:
            self._view[0] -= dx_px * TURN_PER_PX
            self._view[1] = min(high, max(low, self._view[1] - dy_px * TURN_PER_PX))

    def zoom(self, steps: float) -> None:
        """Tekerlek: artı yakınlaşır."""
        low, high = DISTANCE_RANGE
        with self._lock:
            self._view[2] = min(high, max(low, self._view[2] * ZOOM_STEP**steps))

    def reset(self) -> None:
        with self._lock:
            self._view = [EYE_AZIMUTH_DEG, EYE_ELEVATION_DEG, EYE_DISTANCE]

    def _run(self) -> None:
        try:
            renderer = Renderer(self._size)
        except Exception as error:  # ekran kartı ya da Filament yok: pencere söyler
            log.exception("3B çizici kurulamadı")
            self.error = f"3B çizici kurulamadı: {error}"
            return
        try:
            self._draw(renderer)
        except Exception as error:
            log.exception("3B çizim durdu")
            self.error = f"3B çizim durdu: {error}"
        finally:
            renderer.close()

    def _draw(self, renderer: Renderer) -> None:
        session = self.session
        sim = session.sim
        floor = top = 0.0
        if sim is not None:
            corners = sim.scene.corners @ NED_TO_UP
            renderer.room(corners, sim.scene.triangles)
            floor, top = float(corners[:, 2].min()), float(corners[:, 2].max())
        drawn: object = None
        while True:
            points, path = session.station.overview()  # istasyonun dünyası (doğu, kuzey, yukarı)
            status = session.station.status()
            shift = np.zeros(3)
            if sim is not None:
                offset = sim.offset()  # istasyonun dünyasından sahneye (KDA); ilk anahtar kareye dek yok
                if offset is None:
                    points, path = np.zeros((0, 3)), np.zeros((0, 3))
                else:
                    shift = NED_TO_UP @ offset
            if points is not drawn:  # harita değişmedikçe küpler yeniden kurulmaz
                cells = points + shift
                if sim is not None:
                    cells = cells[cells[:, 2] < min(top - CEILING_CUT_M, floor + CELLS_CUT_M)]
                    low, high = floor, top
                else:
                    low, high = (float(cells[:, 2].min()), float(cells[:, 2].max())) if len(cells) else (0.0, 1.0)
                renderer.cells(cells, low, high)
                drawn = points
            renderer.path(path + shift)
            position, sample = status.position, status.telemetry
            gimbal = None if sample is None or sample.gimbal is None else sample.gimbal[1]
            if position is not None and status.heading_deg is not None and gimbal is not None:
                rotation = NED_TO_UP @ camera_rotation(gimbal, status.heading_deg)
                camera = session.station.camera
                renderer.cone(np.asarray(position) + shift, rotation, NOMINAL if camera is None else camera)
            if sim is not None:
                renderer.marker("gerçek", NED_TO_UP @ sim.bridge.drone.position, (0.2, 0.2, 0.2))
            else:
                self._frame(renderer, points, path, position)
            with self._lock:
                renderer.azimuth, renderer.elevation, renderer.distance = self._view
            self.image = renderer.render()
            if self._halt.wait(self._period_s):
                return

    @staticmethod
    def _frame(renderer: Renderer, points: Floats, path: Floats, position: Any) -> None:
        """Gerçek uçuşta çerçeve haritanın kendisi: en az MIN_SPAN_M, drone'un çevresinde büyür."""
        parts = [np.asarray(points).reshape(-1, 3), np.asarray(path).reshape(-1, 3)]
        if position is not None:
            parts.append(np.asarray(position, np.float64).reshape(1, 3))
        everything = np.vstack(parts)
        if not len(everything):
            everything = np.zeros((1, 3))
        low, high = everything.min(axis=0), everything.max(axis=0)
        middle = (low + high) / 2.0
        half = np.maximum((high - low) / 2.0, MIN_SPAN_M / 2.0)
        renderer.low, renderer.high = middle - half, middle + half
