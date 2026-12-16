"""Simülasyonun görselleştirmesi (kasif.sim.visual): izdüşüm, istasyonun dünyasından sahneye, iki panelli kare, gizlenen
sanal duvar, kayıt ve yeniden çizim."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from kasif import visual as drawing
from kasif.sim import visual
from kasif.sim.bridge import CAMERA
from kasif.sim.drone import Drone
from kasif.sim.scene import MeshScene

HEIGHT = -1.2  # KDA'da uçuş yüksekliği
OFFSET = np.array([0.0, 0.0, HEIGHT])  # istasyonun dünyasının başlangıcı sahnede: drone'un kalkış yeri


def north_camera() -> np.ndarray:
    return Drone(np.array([0.0, 0.0, HEIGHT])).camera()  # kuzeye, düz bakıyor


def shot(depth_m: float, obstacles: np.ndarray) -> visual.Snapshot:
    return visual.Snapshot(
        t=1.0,
        image=np.full((720, 1280, 3), 128, np.uint8),
        pose=north_camera(),
        depth=np.full((visual.DEPTH_SIZE[1], visual.DEPTH_SIZE[0]), depth_m, np.float32),
        obstacles=obstacles,
        path=np.array([[0.0, 0.0, 0.0], [0.0, 0.5, 0.0]]),
        position=np.array([0.0, 0.5, 0.0]),
        lines=("otopilot: tarama", "emniyet: tamam"),
    )


def wall_ahead(north_m: float = 2.0) -> np.ndarray:
    """İstasyonun dünyasında (doğu, kuzey, yukarı) drone'un önünde north_m'de bir duvar parçası."""
    east = np.arange(-0.5, 0.51, 0.1)
    return np.stack([east, np.full(len(east), north_m), np.zeros(len(east))], axis=1)


META = {"offset": OFFSET.tolist(), "camera": CAMERA.tolist(), "height": HEIGHT}
LEFT_PX = 960  # 1280 × 720'lik kare 540 piksel boya


def middle(frame: np.ndarray) -> np.ndarray:
    """Sol panelin ortası (başlığın ve renk ölçeğinin dışı)."""
    top = drawing.HEADER_PX + drawing.PANEL_PX // 4
    return frame[top : top + drawing.PANEL_PX // 2, LEFT_PX // 4 : 3 * LEFT_PX // 4]


def test_a_point_ahead_projects_to_the_principal_point() -> None:
    pose = north_camera()
    pixels, depth = drawing.project(np.array([[2.0, 0.0, HEIGHT]]), pose, CAMERA)
    assert depth[0] == pytest.approx(2.0)
    assert pixels[0] == pytest.approx([CAMERA[0, 2], CAMERA[1, 2]])


def test_station_points_move_into_the_scene() -> None:
    """İstasyonun (doğu, kuzey, yukarı) noktası sahnenin KDA'sına: eksenler değişir, kayma eklenir."""
    out = visual.to_scene(np.array([1.0, 2.0, 0.5]), np.array([10.0, 20.0, -1.0]))
    assert out[0] == pytest.approx([12.0, 21.0, -1.5])


def test_render_draws_both_panels() -> None:
    """Solda önündeki duvarın sanal noktaları (2 m: sarı), sağda kuş bakışında istasyonun engelleri (kırmızı)."""
    walls = np.zeros((80, 80), bool)
    walls[60, :] = True  # gerçek duvar
    frame = visual.render(shot(3.0, wall_ahead()), META, walls, (-2.0, -2.0), np.array([[0.0, 0.0, HEIGHT]]))
    assert frame.shape == (drawing.HEADER_PX + drawing.PANEL_PX, LEFT_PX + drawing.PANEL_PX, 3)
    right = frame[drawing.HEADER_PX :, LEFT_PX:]
    assert (middle(frame) != 128).any()  # sanal duvar çizildi
    assert ((right == drawing.OBSTACLE_COLOR).all(axis=-1)).any()  # istasyonun engeli
    assert ((right == drawing.WALL_COLOR).all(axis=-1)).any()  # gerçek duvar


def test_a_virtual_wall_behind_a_real_surface_is_not_drawn() -> None:
    """Gerçek yüzey 1 m'de: 2 m'deki sanal duvar onun arkasında kalır, drone'un gözünde çizilmez."""
    walls = np.zeros((80, 80), bool)
    frame = visual.render(shot(1.0, wall_ahead()), META, walls, (-2.0, -2.0), np.array([[0.0, 0.0, HEIGHT]]))
    assert (middle(frame) == 128).all()


def test_recorder_writes_snapshots_and_draws_them(tmp_path: Path) -> None:
    """Kayıt PERIOD_S'de bir anlık görüntü yazar; sonunda meta ve gerçek duvarlar; çizim her birinden bir kare."""
    scene = MeshScene.box(4.0, 5.0, 2.6)
    pose = Drone(np.array([0.0, 0.0, -1.2])).camera()
    image = np.full((720, 1280, 3), 100, np.uint8)
    frame = SimpleNamespace(t=1000.0, rgb=lambda: image)
    seen = (wall_ahead(), np.zeros((1, 3)))  # istasyonun önbelleği: harita değişmedikçe aynı diziler
    station = SimpleNamespace(
        preview=lambda: frame,
        status=lambda: SimpleNamespace(position=(0.0, 0.0, 0.0)),
        overview=lambda: seen,
    )
    recorder = visual.Recorder(tmp_path / "kayit", station, scene, CAMERA, {1000: pose}, lambda: ("a", "b"), 0.0)
    assert recorder.capture(0.0)
    assert not recorder.capture(0.2)  # PERIOD_S dolmadı
    assert recorder.capture(0.6)
    recorder.finish(np.array([0.0, 0.0, -1.2]), -1.2)
    meta = json.loads((tmp_path / "kayit" / "meta.json").read_text(encoding="utf-8"))
    assert meta["count"] == 2
    assert visual.render_all(tmp_path / "kayit", tmp_path / "gorsel") == 2
    assert sorted(p.name for p in (tmp_path / "gorsel").iterdir()) == ["00000.png", "00001.png"]
    first = visual.snapshot(tmp_path / "kayit" / "00000.npz")
    assert first.obstacles == pytest.approx(wall_ahead(), abs=0.051)  # 10 cm'lik hücreye yuvarlanır
    assert first.depth.max() > 0  # kutu odanın duvarı
    assert "obstacles" not in np.load(tmp_path / "kayit" / "00001.npz")  # harita değişmedi: engeller yazılmadı
    second = visual.snapshot(tmp_path / "kayit" / "00001.npz", first.obstacles)
    assert second.obstacles is first.obstacles


@pytest.mark.gpu
def test_render_3d_draws_every_snapshot(tmp_path: Path) -> None:
    """Üç boyutlu çizim (Open3D'nin ekransız çizicisi, ekran kartında): her anlık görüntüden bir kare, boş değil."""
    scene = MeshScene.box(4.0, 5.0, 2.6)
    image = np.full((720, 1280, 3), 100, np.uint8)
    times = iter((1000.0, 1100.0))
    poses = {1000: Drone(np.array([0.0, 0.0, -1.2])).camera(), 1100: Drone(np.array([0.3, 0.2, -1.2])).camera()}
    seen = (wall_ahead(), np.zeros((1, 3)))
    station = SimpleNamespace(
        preview=lambda: SimpleNamespace(t=next(times), rgb=lambda: image),
        status=lambda: SimpleNamespace(position=(0.0, 0.0, 0.0)),
        overview=lambda: seen,
    )
    recorder = visual.Recorder(tmp_path / "kayit", station, scene, CAMERA, poses, lambda: ("a",), 0.0)
    assert recorder.capture(0.0)
    assert recorder.capture(0.6)
    recorder.finish(np.array([0.0, 0.0, -1.2]), -1.2)
    assert visual.render_3d(tmp_path / "kayit", scene, tmp_path / "gorsel3b") == 2
    for path in sorted((tmp_path / "gorsel3b").iterdir()):
        assert cv2.imread(str(path)).mean() > 100  # açık zemin: boş (siyah) kare değil
