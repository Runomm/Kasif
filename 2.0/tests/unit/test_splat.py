"""Gaussian splatting (kasif.splat): sunum bakışları, benzerlik ölçüleri, başlangıç lekeleri, kaydın okunması,
derlenmiş kodun denetimi, haritanın ağının görüntüsü; ekran kartında küçük bir sahnenin öğrenilmesi."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
import pytest

from kasif import splat, visual

CAMERA = np.array([[100.0, 0.0, 40.0], [0.0, 100.0, 30.0], [0.0, 0.0, 1.0]])
UP = np.array([0.0, 0.0, 1.0])
TARGET = np.array([1.0, 2.0, 0.8])


def ring(count: int = 8, radius: float = 2.0, height: float = 1.5) -> np.ndarray:
    """TARGET'ın çevresinde, ona bakan kameralar."""
    poses = []
    for k in range(count):
        angle = 2 * math.pi * k / count
        position = TARGET + np.array([radius * math.cos(angle), radius * math.sin(angle), height - TARGET[2]])
        poses.append(splat.look_at(position, TARGET, UP))
    return np.array(poses)


def views(poses: np.ndarray, points: np.ndarray | None = None) -> splat.Views:
    found = np.random.default_rng(0).uniform(-1.0, 1.0, (50, 3)) if points is None else points
    images = [np.full((60, 80, 3), 100, np.uint8) for _ in poses]
    return splat.Views(images, poses, CAMERA, found, np.full(found.shape, 0.5), UP)


def test_look_at_faces_the_target_upright() -> None:
    pose = splat.look_at(np.array([0.0, 0.0, 1.5]), TARGET, UP)
    forward = TARGET - pose[:3, 3]
    assert pose[:3, 2] == pytest.approx(forward / np.linalg.norm(forward))
    assert pose[:3, 0] @ UP == pytest.approx(0.0)  # sağı yatay: kamera yana yatmamış
    assert pose[:3, 1] @ UP < 0  # aşağısı aşağıda
    assert np.linalg.det(pose[:3, :3]) == pytest.approx(1.0)


def test_focus_is_where_the_cameras_look() -> None:
    assert splat.focus(ring()) == pytest.approx(TARGET, abs=1e-9)


def test_orbit_circles_the_focus_a_little_higher() -> None:
    poses = splat.orbit(views(ring()), 6, rise_m=0.4, share=0.5)
    assert len(poses) == 6
    for pose in poses:
        forward = TARGET - pose[:3, 3]
        assert pose[:3, 2] == pytest.approx(forward / np.linalg.norm(forward))
        assert pose[2, 3] == pytest.approx(1.5 + 0.4)
        assert np.linalg.norm((pose[:3, 3] - TARGET)[:2]) == pytest.approx(1.0)


def test_similarity_scores() -> None:
    torch = pytest.importorskip("torch")
    image = torch.rand(40, 50, 3, generator=torch.Generator().manual_seed(0))
    assert float(splat.ssim(image, image)) == pytest.approx(1.0, abs=1e-5)
    noisy = (image + 0.2 * torch.randn(40, 50, 3, generator=torch.Generator().manual_seed(1))).clamp(0, 1)
    assert float(splat.ssim(noisy, image)) < 0.9
    picture = np.full((10, 10, 3), 100, np.uint8)
    assert splat.psnr(picture, picture) == math.inf
    assert splat.psnr(picture + 10, picture) == pytest.approx(10 * math.log10(255**2 / 100))


def test_start_puts_round_splats_on_the_map_points() -> None:
    torch = pytest.importorskip("torch")
    grid = np.array([[x, y, 0.0] for x in np.arange(0.0, 1.0, 0.1) for y in np.arange(0.0, 1.0, 0.1)])
    params = splat.start(views(ring(), grid), torch.device("cpu"))
    assert params["means"].detach().numpy() == pytest.approx(grid)
    assert torch.exp(params["scales"]).detach().numpy() == pytest.approx(np.full((100, 3), 0.1), rel=0.25)
    assert float(torch.sigmoid(params["opacities"]).mean()) == pytest.approx(splat.START_OPACITY)
    color = params["sh0"][:, 0].detach().numpy() * splat.SH_C0 + 0.5
    assert color == pytest.approx(np.full((100, 3), 0.5), abs=1e-6)
    assert params["shN"].shape == (100, (splat.SH_DEGREE + 1) ** 2 - 1, 3)


def test_load_reads_known_frames_and_the_colored_map(tmp_path: Path) -> None:
    """Kayıttan: son pozu bilinen kareler (bilinmeyen atlanır), ağın renkli köşeleri (seyreltilir), yukarı."""
    poses = ring(3)
    estimate = poses.copy()
    estimate[1] = np.nan  # istasyon bu kareyi yerleştirememiş
    for k in range(3):
        _, jpeg = cv2.imencode(".jpg", np.full((60, 80, 3), 50 * k, np.uint8))
        np.savez(tmp_path / f"{k:05d}.npz", index=10 + k, jpeg=np.frombuffer(jpeg.tobytes(), np.uint8))
    transform = np.eye(4)
    np.savez(
        tmp_path / "son.npz",
        indices=np.array([10, 11, 12]),
        estimate=estimate,
        transform=transform,
        up=UP,
        camera=CAMERA,
    )
    mesh = o3d.geometry.TriangleMesh.create_box()
    mesh.paint_uniform_color([0.2, 0.4, 0.6])
    o3d.io.write_triangle_mesh(str(tmp_path / "harita.ply"), mesh)
    loaded = splat.load(tmp_path, limit=5)
    assert len(loaded.images) == 2
    assert loaded.poses == pytest.approx(poses[[0, 2]])
    assert loaded.points.shape == (5, 3)
    assert loaded.colors == pytest.approx(np.tile([0.2, 0.4, 0.6], (5, 1)), abs=0.01)
    assert loaded.up == pytest.approx(UP)
    mesh = mesh.subdivide_midpoint(2)  # yüzlerin içinde köşe olsun (kenardaki köşe ışınla ıskalanabilir)
    mesh.paint_uniform_color([0.5, 0.5, 0.5])  # veri testinin haritası gibi tek tip gri: karelerden boyanır
    o3d.io.write_triangle_mesh(str(tmp_path / "harita.ply"), mesh)
    painted = splat.load(tmp_path)
    assert np.abs(painted.colors - 0.5).max() > 0.1
    small = splat.load(tmp_path, width=40)  # kareler ve kamera yarıya
    assert small.images[0].shape == (30, 40, 3)
    assert small.camera[0, 0] == pytest.approx(CAMERA[0, 0] / 2)


def test_read_returns_the_exported_splats(tmp_path: Path) -> None:
    """splat.ply'den okunan lekeler gsplat'in yazdıklarıyla aynı (yeniden öğrenmeden çizmek için)."""
    torch = pytest.importorskip("torch")
    gsplat = pytest.importorskip("gsplat")
    grid = np.random.default_rng(1).uniform(-1.0, 1.0, (30, 3))
    params = splat.start(views(ring(), grid), torch.device("cpu"))
    with torch.no_grad():
        params["shN"].normal_()  # bakışa bağlı renk de gidip gelsin
    names = ("means", "scales", "quats", "opacities", "sh0", "shN")
    gsplat.export_splats(*(params[k].detach() for k in names), format="ply", save_to=str(tmp_path / "splat.ply"))
    found = splat.read(tmp_path / "splat.ply")
    for name in names:
        assert found[name].numpy() == pytest.approx(params[name].detach().numpy(), abs=1e-6), name


def test_ready_says_how_to_build_gsplat(monkeypatch: pytest.MonkeyPatch) -> None:
    """Derlenmiş CUDA kodu yoksa öğrenme başlamadan ne yapılacağı söylenir (yoksa gsplat derlemeye kalkıp kalır)."""
    monkeypatch.setattr(splat.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(RuntimeError, match="gsplat_derle"):
        splat.ready()


def test_correction_is_a_rigid_motion() -> None:
    """Poz düzeltmesi: sıfırda dönüşüm yok; dönme eksen-açıdan (Rodrigues), öteleme olduğu gibi; düzeltilmiş poz."""
    torch = pytest.importorskip("torch")
    from scipy.spatial.transform import Rotation

    assert splat.correction(torch.zeros(1, 6))[0].numpy() == pytest.approx(np.eye(4))
    adjust = torch.tensor([[0.1, -0.2, 0.05, 0.3, 0.0, -0.1]])
    delta = splat.correction(adjust)[0].numpy()
    assert delta[:3, :3] == pytest.approx(Rotation.from_rotvec([0.1, -0.2, 0.05]).as_matrix(), abs=1e-6)
    assert delta[:3, 3] == pytest.approx([0.3, 0.0, -0.1])
    pose = ring(1)[0]
    assert np.linalg.inv(splat.refined(pose, adjust[0])) == pytest.approx(delta @ np.linalg.inv(pose), abs=1e-5)


def test_paint_colors_only_the_corners_a_frame_sees() -> None:
    """Ağın köşeleri karelerden boyanır: kameraya bakan yüzün köşeleri karenin rengini alır, arkadakiler gri kalır."""
    mesh = o3d.geometry.TriangleMesh.create_box(0.5, 0.5, 0.5).subdivide_midpoint(2)
    mesh.translate((-0.25, -0.25, 2.0))
    image = np.zeros((60, 80, 3), np.uint8)
    image[..., 0] = 200
    visual.paint(mesh, [image], [np.eye(4)], CAMERA)
    vertices, colors = np.asarray(mesh.vertices), np.asarray(mesh.vertex_colors)
    front = (vertices[:, 2] < 2.001) & (np.abs(vertices[:, :2]).max(axis=1) < 0.2)
    assert front.sum() > 0
    assert colors[front] == pytest.approx(np.tile([200 / 255, 0, 0], (front.sum(), 1)))
    assert colors[vertices[:, 2] > 2.499] == pytest.approx(0.5)


def test_mesh_view_draws_the_colored_map() -> None:
    """Ağın görüntüsü: ortada kutunun rengi (gölgeli), kutunun dışı koyu gri."""
    mesh = o3d.geometry.TriangleMesh.create_box(0.5, 0.5, 0.5)
    mesh.translate((-0.25, -0.25, 2.0))  # 2 m önde: görüntünün ortasında küçük bir kare
    mesh.paint_uniform_color([1.0, 0.0, 0.0])
    mesh.compute_triangle_normals()
    image = visual.MeshView(mesh).render(np.eye(4), CAMERA, (80, 60))
    center = image[30, 40].astype(int)
    assert center[0] > 150
    assert center[1:] == pytest.approx([0, 0])
    assert image[2, 2] == pytest.approx([40, 40, 40])


@pytest.mark.gpu
def test_training_learns_a_small_scene() -> None:
    """Ekran kartında: düzlemdeki renkli lekelerden çizilen kareleri öğrenme, gri başlangıçtan; sınama karelerinde
    PSNR yükselir."""
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("CUDA yok")
    rng = np.random.default_rng(0)
    grid = np.array([[x, y, 0.8] for x in np.arange(0.0, 2.0, 0.05) for y in np.arange(1.0, 3.0, 0.05)])
    colors = np.where(((grid[:, :1] * 4).astype(int) + (grid[:, 1:2] * 4).astype(int)) % 2 == 0, 0.9, 0.1)
    colors = np.repeat(colors, 3, axis=1) * np.array([1.0, 0.6, 0.3])
    poses = ring(16, radius=1.2, height=2.2)
    truth = splat.start(splat.Views([], poses, CAMERA, grid, colors, UP), torch.device("cuda"))
    images = [splat.render(dict(truth), pose, CAMERA, (80, 60)) for pose in poses]
    start = splat.Views(images, poses, CAMERA, grid + rng.normal(0, 0.01, grid.shape), np.full(grid.shape, 0.5), UP)
    before = np.mean([splat.psnr(np.full_like(images[k], 128), images[k]) for k in range(16) if splat.held_out(k)])
    params = splat.train(start, steps=400)
    after = np.mean(
        [
            splat.psnr(splat.render(params, poses[k], CAMERA, (80, 60)), images[k])
            for k in range(16)
            if splat.held_out(k)
        ]
    )
    assert after > before + 5
    assert params["adjust"].shape == (16, 6)  # karelerin poz düzeltmesi
    k = next(k for k in range(16) if splat.held_out(k))
    off = poses[k].copy()
    off[:3, 3] += [0.03, -0.02, 0.0]  # istasyonun pozu gibi birkaç cm kaymış
    fixed = splat.align(params, images[k], off, CAMERA)
    assert np.linalg.norm(fixed[:3, 3] - poses[k][:3, 3]) < 0.5 * np.linalg.norm(off[:3, 3] - poses[k][:3, 3])
