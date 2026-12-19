"""Canlı 3B harita (kasif.view3d): çizim ayrı bir süreçte; istasyon yalnız değişeni yollar, resim ortak bellekten döner.
Burada süreç yerine iş parçacığı, çizici yerine gelenleri kaydeden bir sahte var (ekran kartı gerekmez)."""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from kasif import view3d
from kasif.replay import NED_TO_UP

SIZE = (32, 18)


class Canvas:
    """Çizicinin yerine: gelenleri tutar; resmin ilk pikseli kaçıncı çizim olduğu."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.size = size
        self.low, self.high, self.shift = np.zeros(3), np.ones(3), np.zeros(3)
        self.azimuth = self.elevation = self.distance = 0.0
        self.seen: dict[str, Any] = {}
        self.drawn = 0
        self.slow = 0.0

    def _keep(self, name: str) -> Callable[..., None]:
        def keep(*values: Any) -> None:
            self.seen[name] = values
            self.seen[name + " sayısı"] = self.seen.get(name + " sayısı", 0) + 1

        return keep

    def __getattr__(self, name: str) -> Callable[..., None]:
        if name in ("room", "cells", "path", "cone", "marker"):
            return self._keep(name)
        raise AttributeError(name)

    def render(self) -> np.ndarray:
        time.sleep(self.slow)
        self.drawn += 1
        return np.full((self.size[1], self.size[0], 3), self.drawn % 256, np.uint8)

    def close(self) -> None:
        self.seen["close"] = True


def wait_for(condition: Callable[[], bool], timeout: float = 5.0) -> None:
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "beklenen olmadı"
        time.sleep(0.01)


class Scene:
    """Sahte oturum: iki hücreli harita, sabit yer; simde sahne ve drone."""

    def __init__(self, sim: bool) -> None:
        self.points = np.array([[0.0, 1.0, 0.0], [0.0, 1.0, 5.0]])  # doğu, kuzey, yukarı
        self.path = np.array([[0.0, 0.0, 0.0], [0.0, 0.5, 0.0]])
        self.place = (0.0, 0.5, 0.0)
        self.drone = SimpleNamespace(position=np.array([0.5, 0.0, -1.0]))
        box = np.array([[-2.0, -2.0, -3.0], [2.0, 2.0, 0.0], [0.0, 0.0, 0.0]])  # KDA: tavan 3 m
        self.sim = None
        if sim:
            self.sim = SimpleNamespace(
                scene=SimpleNamespace(corners=box, triangles=np.array([[0, 1, 2]])),
                offset=lambda: np.array([1.0, 0.0, 0.0]),
                bridge=SimpleNamespace(drone=self.drone),
            )
        sample = SimpleNamespace(gimbal=(0.0, -15.0, 0.0))
        self.station = SimpleNamespace(
            overview=lambda: (self.points, self.path),
            status=lambda: SimpleNamespace(position=self.place, heading_deg=0.0, telemetry=sample),
            camera=None,
        )


def opened(scene: Scene, canvas: Canvas) -> view3d.Live:
    def launch(connection: Any, name: str, size: tuple[int, int]) -> threading.Thread:
        worker = threading.Thread(target=view3d.serve, args=(connection, name, size, lambda _: canvas), daemon=True)
        worker.start()
        return worker

    return view3d.Live(scene, SIZE, period_s=0.02, launch=launch).start()  # type: ignore[arg-type]


def test_only_changes_are_sent_and_the_picture_comes_back() -> None:
    scene, canvas = Scene(sim=True), Canvas(SIZE)
    live = opened(scene, canvas)
    try:
        wait_for(lambda: live.image is not None)
        first = live.image
        assert first is not None
        assert first.shape == (18, 32, 3)
        wait_for(lambda: "marker" in canvas.seen)
        cells, low, high = canvas.seen["cells"]
        assert cells.tolist() == [[0.0, 2.0, 0.0]]  # kayma eklendi (kuzeye 1 m), tavana yakın hücre kesildi
        assert (low, high) == (0.0, 3.0)
        assert canvas.seen["marker"][1] == pytest.approx(NED_TO_UP @ scene.drone.position)
        count = canvas.drawn
        time.sleep(0.2)  # değişen yok: çizim yok
        assert canvas.drawn == count
        assert live.image is live.image
        scene.points = np.array([[0.0, 1.0, 0.0]])
        scene.drone.position = np.array([0.7, 0.0, -1.0])
        wait_for(lambda: canvas.seen["cells sayısı"] == 2)
        wait_for(lambda: canvas.seen["marker sayısı"] == 2)
        assert canvas.seen["room sayısı"] == 1  # oda bir kez
        assert canvas.seen["cone sayısı"] == 1
    finally:
        live.close()
    assert canvas.seen["close"]
    assert live.error is None


def test_the_mouse_never_waits_for_the_drawing() -> None:
    """Çizim yavaşken de sürükleme hemen döner; birikenlerin sonuncusu çizilir. Aşağı çekince üstü görünür, sağ tuş
    bakılan noktayı kaydırır, sıfırlama başa döndürür."""
    canvas = Canvas(SIZE)
    canvas.slow = 0.2
    live = opened(Scene(sim=False), canvas)
    try:
        wait_for(lambda: canvas.elevation == view3d.EYE_ELEVATION_DEG)
        began = time.perf_counter()
        for _ in range(50):
            live.rotate(2.0, 1.0)
        assert time.perf_counter() - began < 0.1
        wait_for(lambda: canvas.azimuth == pytest.approx(view3d.EYE_AZIMUTH_DEG - 100.0 * view3d.TURN_PER_PX))
        assert canvas.elevation == pytest.approx(view3d.EYE_ELEVATION_DEG + 50.0 * view3d.TURN_PER_PX)
        live.reset()
        live.zoom(1.0)
        live.pan(0.0, 9.0)  # yarım pencere aşağı: bakılan nokta, bakış yönünde ileri
        wait_for(lambda: float(np.linalg.norm(canvas.shift)) > 0.1)
        assert canvas.distance == pytest.approx(view3d.EYE_DISTANCE * view3d.ZOOM_STEP)
        azimuth = math.radians(view3d.EYE_AZIMUTH_DEG)
        assert canvas.shift @ np.array([math.cos(azimuth), math.sin(azimuth), 0.0]) < 0.0
        assert canvas.shift[2] == 0.0
        assert (canvas.high - canvas.low).min() >= view3d.MIN_SPAN_M - 1e-9  # gerçek uçuşta çerçeve haritadan
    finally:
        live.close()


def test_a_broken_renderer_is_told_in_the_window() -> None:
    def broken(connection: Any, name: str, size: tuple[int, int]) -> threading.Thread:
        def fail(_: tuple[int, int]) -> Any:
            raise RuntimeError("ekran kartı yok")

        worker = threading.Thread(target=view3d.serve, args=(connection, name, size, fail), daemon=True)
        worker.start()
        return worker

    live = view3d.Live(Scene(sim=False), SIZE, period_s=0.02, launch=broken).start()  # type: ignore[arg-type]
    wait_for(lambda: live.error is not None)
    assert live.error == "3B çizim durdu: RuntimeError: ekran kartı yok"
    assert live.image is None
    live.close()
