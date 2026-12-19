"""Haritanın görselleştirmesi (kasif.visual): dünyanın yukarısı ve kuş bakışının düzlemi, iki panel, gizlenen sanal
duvar, veri setinin kaydı ve kareleri."""

from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import open3d as o3d
import pytest

from kasif import visual
from kasif.graph import LOOP

CAMERA = np.array([[500.0, 0.0, 320.0], [0.0, 500.0, 240.0], [0.0, 0.0, 1.0]])
SIZE = (640, 480)


def looking(yaw: float, pitch: float = 0.0, at: tuple[float, float, float] = (0.0, 0.0, 1.5)) -> np.ndarray:
    """Kameradan dünyaya poz (dünyanın z'si yukarı): yaw yönüne bakan, pitch kadar aşağı eğik dik kamera."""
    forward = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch)])
    right = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    down = np.cross(forward, right)
    pose = np.eye(4)
    pose[:3, :3] = np.stack([right, down, forward], axis=1)
    pose[:3, 3] = at
    return pose


def wall(distance: float = 2.0) -> np.ndarray:
    """Kameranın önünde (x yönünde) distance'ta, kamera yüksekliğinde bir duvar parçası."""
    side = np.arange(-0.5, 0.51, 0.1)
    return np.stack([np.full(len(side), distance), side, np.full(len(side), 1.5)], axis=1)


def test_the_world_up_comes_from_upright_cameras() -> None:
    """Öne eğik ama dik tutulan kameralar: dönerken sağları yatay düzlemi tarar, yukarı ona dik (çeyrek turda da).
    Hep aynı yöne bakan kamerada aşağısının ortalaması kullanılır: öne eğiklik yukarıyı eğer (bilinen sınır)."""
    turning = [looking(yaw, pitch=0.4) for yaw in np.linspace(0.0, math.pi / 2, 6)]
    assert visual.up_of(turning) == pytest.approx([0.0, 0.0, 1.0], abs=1e-9)
    still = [looking(0.0, pitch=0.4)] * 3
    assert visual.up_of(still) == pytest.approx([math.sin(0.4), 0.0, math.cos(0.4)], abs=1e-9)  # ileri eğik
    x, y = visual.plane(np.array([0.0, 0.0, 1.0]))
    assert np.cross(x, y) == pytest.approx([0.0, 0.0, 1.0])
    assert x @ np.array([0.0, 0.0, 1.0]) == pytest.approx(0.0)


def test_walls_in_view_draws_dots_and_hides_the_ones_behind_a_surface() -> None:
    image = np.full((SIZE[1], SIZE[0], 3), 128, np.uint8)
    pose = looking(0.0)
    near = np.full((120, 160), 3.0, np.float32)  # gerçek yüzey 3 m'de: 2 m'deki duvar önünde, görünür
    seen = visual.walls_in_view(image, wall(), pose, CAMERA, near, "deneme")
    assert seen.shape == (visual.PANEL_PX, 720, 3)
    middle = (slice(200, 340), slice(260, 460))
    assert (seen[middle] != 128).any()
    behind = visual.walls_in_view(image, wall(), pose, CAMERA, np.full((120, 160), 1.0, np.float32), "deneme")
    assert (behind[middle] == 128).all()  # gerçek yüzey 1 m'de: duvar arkasında kalır


def test_bird_view_draws_the_true_surface_obstacles_and_paths() -> None:
    panel = visual.bird_view(
        (np.array([-3.0, -3.0]), np.array([3.0, 3.0])),
        np.array([[2.0, y] for y in np.arange(-2.0, 2.0, 0.02)]),
        0.02,
        np.array([[1.9, y] for y in np.arange(-1.0, 1.0, 0.1)]),
        (
            (np.array([[0.0, 0.0], [0.5, 0.5]]), visual.TRUE_COLOR),
            (np.array([[0.0, 0.1], [0.5, 0.6]]), visual.PATH_COLOR),
        ),
        np.array([0.5, 0.5]),
        0.0,
        0.5,
        np.array([0.5, 0.6]),
        "deneme",
        north=False,
    )
    assert panel.shape == (visual.PANEL_PX, visual.PANEL_PX, 3)
    for color in (visual.WALL_COLOR, visual.OBSTACLE_COLOR, visual.TRUE_COLOR, visual.PATH_COLOR):
        assert (panel == color).all(axis=-1).sum() > 20


def test_data_recorder_writes_the_mapping_and_draws_it(tmp_path: Path) -> None:
    """Kayıt her anahtar karede bir anlık görüntü yazar; sonunda dönüşüm, yukarı, harita; çizim her birinden bir kare.
    İstasyonun dünyası gerçeğe göre 1 m kaymış: katı dönüşüm kaymayı bulur."""
    truth = [looking(yaw, pitch=0.3, at=(0.0, 0.0, 1.5)) for yaw in (0.0, 0.5, 1.0, 1.5)]
    for k, t in enumerate(truth):
        t[:3, 3] += [0.2 * k, 0.1 * k * k, 0.0]  # kamera yürüyor (hizalama için yol düz değil)
    shift = np.eye(4)
    shift[:3, 3] = [-1.0, 0.0, 0.0]  # istasyonun dünyası = gerçek, 1 m geri
    poses = {k: shift @ t for k, t in enumerate(truth)}
    closer = SimpleNamespace(poses={}, graph=SimpleNamespace(edges=[SimpleNamespace(kind=LOOP, weight=1.0)]))
    atlas = SimpleNamespace(
        obstacles=lambda shore=True: visual.transformed(wall(), shift),
        frames=0,
        mesh=lambda: o3d.geometry.TriangleMesh.create_box(),
    )
    recorder = visual.DataRecorder(tmp_path / "gorsel")
    recorder.begin("tum/deneme", CAMERA, SIZE, lambda index, size: np.full((size[1], size[0]), 3.0, np.float32))
    image = np.full((SIZE[1], SIZE[0], 3), 90, np.uint8)
    for k, t in enumerate(truth):
        closer.poses = {j: poses[j] for j in range(k + 1)}
        atlas.frames = k + 1
        recorder.frame(k, image, t, closer, atlas.obstacles(), atlas.frames, 1)  # type: ignore[arg-type]
    surface = np.array([[2.0, y, 1.5] for y in np.arange(-1.0, 1.0, 0.02)])
    recorder.end(list(range(len(truth))), truth, closer, atlas, surface)  # type: ignore[arg-type]
    folder = tmp_path / "gorsel" / "tum_deneme"
    final = np.load(folder / "son.npz")
    assert final["transform"][:3, 3] == pytest.approx([1.0, 0.0, 0.0], abs=1e-9)
    assert final["up"] == pytest.approx([0.0, 0.0, 1.0], abs=1e-6)
    assert (folder / "harita.ply").exists()
    assert visual.render_data(folder, folder / "kareler", "tum/deneme") == len(truth)
    assert len(list((folder / "kareler").glob("*.png"))) == len(truth)


def test_cubes_draw_only_the_faces_that_can_be_seen() -> None:
    """Küpler (üç boyutlu çizimde haritanın hücreleri): yan yana iki hücrenin arasındaki yüzler ve alttaki yüzler
    kurulmaz; yüzler düz, dışa bakar, hücrenin renginde. Yükseklik rengi alçakta mavi, yüksekte kırmızı."""
    centers = np.array([[0.0, 0.0, 0.0], [0.1, 0.0, 0.0], [1.0, 2.0, 3.0]])
    colors = visual.height_colors(centers[:, 2], 0.0, 3.0)
    assert colors[0, 2] > colors[0, 0]  # alçak: mavi baskın
    assert colors[2, 0] > colors[2, 2]  # yüksek: kırmızı baskın
    mesh = visual.cubes(centers, 0.1, colors)
    vertices, normals = mesh.vertex.positions.numpy(), mesh.vertex.normals.numpy()
    triangles, tints = mesh.triangle.indices.numpy(), mesh.vertex.colors.numpy()
    faces = 5 + 4 + 4  # tek küp: beş yüz; bitişik ikili: aradaki yüzler yok
    assert len(vertices) == 4 * faces
    assert len(triangles) == 2 * faces
    assert (normals[:, 2] >= 0.0).all()  # alt yüz yok
    a, b, c = (vertices[triangles[:, k]] for k in range(3))
    facing = np.cross(b - a, c - a)
    assert (np.einsum("ij,ij->i", facing, normals[triangles[:, 0]]) > 0.0).all()  # dışa bakıyor
    alone = vertices[:, 2] > 2.0
    half = 0.1 * visual.CUBE_SHARE / 2
    assert vertices[alone].max(axis=0) == pytest.approx([1.0 + half, 2.0 + half, 3.0 + half], abs=1e-6)
    assert tints[alone] == pytest.approx(np.tile(colors[2], (20, 1)), abs=1e-6)


def test_recording_without_truth_draws_from_the_station_pose(tmp_path: Path) -> None:
    """Gerçek konumu olmayan kayıt (kendi uçuşlarımız): kamera istasyonun pozundan; istasyonun yerleştiremediği kare
    atlanır; gizleme son haritanın derinliğiyle; dönüşüm birim; kuş bakışında gerçek yol yok."""
    poses = [looking(yaw) for yaw in (0.0, 0.1, 0.2)]  # duvara düz bakan kamera
    seen = [poses[0], np.full((4, 4), np.nan), poses[2]]
    closer = SimpleNamespace(poses={}, graph=SimpleNamespace(edges=[]))
    mesh = o3d.geometry.TriangleMesh.create_box(0.2, 2.0, 2.0)
    mesh.translate((2.0, -1.0, 0.5))  # wall() noktalarının duvarı
    atlas = SimpleNamespace(obstacles=lambda shore=True: wall(), frames=0, mesh=lambda: mesh)
    recorder = visual.DataRecorder(tmp_path / "gorsel")
    recorder.begin("kayit", CAMERA, SIZE, lambda index, size: None)
    image = np.full((SIZE[1], SIZE[0], 3), 90, np.uint8)
    for k, pose in enumerate(seen):
        closer.poses = {j: seen[j] for j in range(k + 1) if np.isfinite(seen[j]).all()}
        atlas.frames = k + 1
        recorder.frame(k, image, pose, closer, atlas.obstacles(), atlas.frames, 1)  # type: ignore[arg-type]
    recorder.end([0, 1, 2], seen, closer, atlas, None, up=np.array([0.0, 0.0, 1.0]), truth_known=False)  # type: ignore[arg-type]
    folder = tmp_path / "gorsel" / "kayit"
    final = np.load(folder / "son.npz")
    assert not final["truth_known"]
    assert final["transform"] == pytest.approx(np.eye(4))
    assert visual.render_data(folder, folder / "kareler", "kayit") == 2
    frame = cv2.imread(str(folder / "kareler" / "00000.png"))
    left = frame[visual.HEADER_PX :, : frame.shape[1] - visual.PANEL_PX]
    right = frame[visual.HEADER_PX :, -visual.PANEL_PX :]
    assert (left[100:440, 200:520] != 90).any()  # duvarın noktaları haritanın yüzeyinde: gizlenmedi
    assert not (right == visual.TRUE_COLOR).all(axis=-1).any()  # gerçek yol yok


def test_video_writes_every_frame_and_holds_the_last(tmp_path: Path) -> None:
    """Video: kareler sırayla, son kare bekletilir; H.264, boy çifte yuvarlanır."""
    av = pytest.importorskip("av")
    frames = []
    for k in range(3):
        path = tmp_path / f"{k:05d}.png"
        cv2.imwrite(str(path), np.full((61, 81, 3), 60 * k, np.uint8))
        frames.append(path)
    count = visual.video(frames, tmp_path / "v.mp4", fps=10, hold_s=0.5)
    assert count == 3 + 5
    with av.open(str(tmp_path / "v.mp4")) as container:
        stream = container.streams.video[0]
        assert (stream.codec_context.name, stream.width, stream.height) == ("h264", 80, 60)
        assert sum(1 for _ in container.decode(video=0)) == count
