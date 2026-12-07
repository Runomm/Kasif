"""Hata ölçüleri (kasif.evaluation): açılar, pencere içi hata, ölçek, derinlik, ortak kareler, anahtar kare seçimi."""

import math

import numpy as np
import pytest

from kasif import evaluation
from kasif.engine import relative
from kasif.fake_engine import Orbit, Room


def rotation_z(degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])


def pose(rotation: np.ndarray, position: list[float]) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = rotation, position
    return out


def test_angles() -> None:
    assert evaluation.angle(np.eye(3)) == pytest.approx(0.0)
    assert evaluation.angle(rotation_z(30)) == pytest.approx(30.0)
    orbit = Orbit(step_deg=15.0, tilt_deg=0.0)
    assert evaluation.look_angle(orbit(0), orbit(2)) == pytest.approx(30.0)


def test_relative_errors_and_scale() -> None:
    orbit = Orbit()
    truth = np.stack([orbit(i) for i in range(4)])
    position, rotation = evaluation.relative_errors(truth, truth)
    assert np.allclose(position, 0)
    assert np.allclose(rotation, 0, atol=1e-6)
    assert evaluation.best_scale(truth, truth) == pytest.approx(1.0)
    shrunk = relative(truth)
    shrunk[:, :3, 3] *= 0.5  # motor yer değişimini yarım bulmuş
    assert evaluation.best_scale(shrunk, truth) == pytest.approx(2.0)
    position, _ = evaluation.relative_errors(shrunk, truth)
    assert position[0] == pytest.approx(0.0, abs=1e-12)
    assert position[-1] > 0.1
    still = np.stack([np.eye(4)] * 3)
    assert math.isnan(evaluation.best_scale(still, truth[:3]))  # hiç yer değişimi yok: ölçek tanımsız


def test_step_errors_do_not_grow_with_the_window() -> None:
    """Her adımda 1 cm fazla giden kestirim: ilk kareye göre hata birikir (1, 2, 3 cm), adım hatası hep 1 cm."""
    truth = np.stack([pose(np.eye(3), [0.1 * k, 0.0, 0.0]) for k in range(4)])
    estimate = np.stack([pose(np.eye(3), [0.11 * k, 0.0, 0.0]) for k in range(4)])
    position, _ = evaluation.relative_errors(estimate, truth)
    steps, turns = evaluation.step_errors(estimate, truth)
    assert position == pytest.approx([0.0, 0.01, 0.02, 0.03])
    assert steps == pytest.approx([0.01, 0.01, 0.01])
    assert turns == pytest.approx([0.0, 0.0, 0.0], abs=1e-6)
    turned = np.stack([pose(rotation_z(10.0 * k), [0.0, 0.0, 0.0]) for k in range(3)])
    _, turns = evaluation.step_errors(turned, np.stack([pose(rotation_z(12.0 * k), [0, 0, 0]) for k in range(3)]))
    assert turns == pytest.approx([2.0, 2.0])


def room_window(count: int = 3, size: tuple[int, int] = (64, 48)) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sanal odada yörüngedeki kameraların kusursuz derinliği, kamera bilgisi ve pozları."""
    focal = 0.75 * size[0]
    k = np.array([[focal, 0.0, size[0] / 2], [0.0, focal, size[1] / 2], [0.0, 0.0, 1.0]])
    poses = np.stack([Orbit()(i) for i in range(count)])
    depth = np.stack([Room().depth(p, k, size) for p in poses])
    return depth, np.stack([k] * count), poses


def test_thickness_is_zero_for_a_consistent_window_and_grows_when_a_frame_is_wrong() -> None:
    depth, intrinsics, poses = room_window()
    assert evaluation.thickness(depth, intrinsics, poses) < 0.01  # yalnız piksele yuvarlama
    wrong = depth.copy()
    wrong[1] *= 1.1  # orta kare duvarları %10 uzağa koymuş (oda 2,5–3 m: ~25 cm)
    assert 0.1 < evaluation.thickness(wrong, intrinsics, poses) < 0.3


def test_thickness_without_overlap_is_unknown() -> None:
    depth, intrinsics, poses = room_window(count=2)
    behind = poses.copy()
    behind[1, :3, :3] = poses[0, :3, :3] @ np.diag([-1.0, 1.0, -1.0])  # ikinci kamera tam arkaya bakıyor
    assert math.isnan(evaluation.thickness(depth, intrinsics, behind))
    assert math.isnan(evaluation.thickness(depth[:1], intrinsics[:1], poses[:1]))  # tek kare: çift yok


def test_depth_errors_separate_scale_from_shape() -> None:
    rng = np.random.default_rng(0)
    truth = rng.uniform(1.0, 4.0, (48, 64)).astype(np.float32)
    predicted = truth[::2, ::2] * 1.1  # yarı boyda ve %10 büyük
    relative_error, ratio, shape = evaluation.depth_errors(predicted.astype(np.float32), truth)
    assert ratio == pytest.approx(1.1, rel=1e-3)
    assert relative_error == pytest.approx(0.1, rel=1e-2)
    assert shape == pytest.approx(0.0, abs=1e-4)
    assert all(math.isnan(v) for v in evaluation.depth_errors(predicted, np.zeros_like(truth)))  # ölçüm yok


def test_shared_frames_agree_in_consistent_windows() -> None:
    orbit = Orbit()
    first = relative(np.stack([orbit(i) for i in (0, 1, 2, 3)]))
    second = relative(np.stack([orbit(i) for i in (2, 3, 4, 5)]))
    position, rotation = evaluation.shared_consistency(first, [0, 1, 2, 3], second, [2, 3, 4, 5])
    assert position == pytest.approx(0.0, abs=1e-9)
    assert rotation == pytest.approx(0.0, abs=1e-5)
    jumped = second.copy()
    jumped[1, :3, 3] += [1.0, 0.0, 0.0]  # k3 ikinci pencerede 1 m kaymış
    position, _ = evaluation.shared_consistency(first, [0, 1, 2, 3], jumped, [2, 3, 4, 5])
    assert position == pytest.approx(1.0)
    assert all(math.isnan(v) for v in evaluation.shared_consistency(first, [0, 1, 2, 3], second, [3, 4, 5, 6]))


def rotation_x(degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    return np.array([[1.0, 0.0, 0.0], [0.0, np.cos(a), -np.sin(a)], [0.0, np.sin(a), np.cos(a)]])


def test_keyframes_by_turn_or_move() -> None:
    # Bakış kameranın z ekseni: x çevresinde dönüş bakışı değiştirir, z çevresinde dönüş (roll) değiştirmez.
    # Adımlar eşikten belirgin uzak seçildi: 3 × 5,5° = 16,5° ≥ 15°, 3 × 0,11 m = 0,33 m ≥ 0,3 m.
    tilting = [pose(rotation_x(5.5 * i), [0.0, 0.0, 0.0]) for i in range(10)]
    assert evaluation.select_keyframes(tilting, 15.0, 0.3) == [0, 3, 6, 9]
    rolling = [pose(rotation_z(5.5 * i), [0.0, 0.0, 0.0]) for i in range(10)]
    assert evaluation.select_keyframes(rolling, 15.0, 0.3) == [0]
    walking = [None, *[pose(np.eye(3), [0.11 * i, 0.0, 0.0]) for i in range(1, 9)]]
    assert evaluation.select_keyframes(walking, 15.0, 0.3) == [1, 4, 7]


def test_windows_share_frames_and_reach_the_end() -> None:
    assert evaluation.windows(8, 4, 2) == [[0, 1, 2, 3], [2, 3, 4, 5], [4, 5, 6, 7]]
    assert evaluation.windows(7, 4, 2) == [[0, 1, 2, 3], [2, 3, 4, 5], [3, 4, 5, 6]]  # son pencere sona dayanır
    assert evaluation.windows(3, 4, 2) == []
    with pytest.raises(ValueError, match="en az 2"):
        evaluation.windows(10, 1, 0)
    with pytest.raises(ValueError, match="ortak"):
        evaluation.windows(10, 4, 4)


def test_camera_rotation_from_gimbal() -> None:
    level_north = evaluation.camera_rotation(0.0, 0.0)
    assert np.allclose(level_north[:, 2], [1, 0, 0])  # ileri: kuzey
    assert np.allclose(level_north[:, 1], [0, 0, 1])  # görüntünün aşağısı: KDA'da aşağı
    down = evaluation.camera_rotation(-90.0, 0.0)
    assert np.allclose(down[:, 2], [0, 0, 1], atol=1e-9)
    east = evaluation.camera_rotation(0.0, 90.0)
    assert np.allclose(east[:, 2], [0, 1, 0], atol=1e-9)
    assert np.linalg.det(east) == pytest.approx(1.0)


def test_align_rotations_recovers_the_common_rotation() -> None:
    orbit = Orbit()
    estimates = [orbit(i)[:3, :3] for i in range(5)]
    common = rotation_z(70.0) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    references = [common @ e for e in estimates]
    rotation, residuals = evaluation.align_rotations(estimates, references)
    assert np.allclose(rotation, common)
    assert np.allclose(residuals, 0, atol=1e-5)


def test_umeyama_recovers_a_known_similarity() -> None:
    """Bilinen dönme, öteleme ve ölçekle taşınmış noktalar: hizalama üçünü de bulur; katı hizalamada ölçek 1 ve hata
    kalır."""
    points = np.random.default_rng(0).normal(size=(20, 3))
    rotation = rotation_z(30.0) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    truth = 1.3 * points @ rotation.T + np.array([1.0, 2.0, 3.0])
    found, shift, scale = evaluation.umeyama(points, truth, with_scale=True)
    assert np.allclose(found, rotation)
    assert np.allclose(shift, [1.0, 2.0, 3.0])
    assert scale == pytest.approx(1.3)
    errors, fitted = evaluation.trajectory_errors(points, truth, with_scale=True)
    assert np.allclose(errors, 0.0, atol=1e-9)
    assert fitted == pytest.approx(1.3)
    rigid, one = evaluation.trajectory_errors(points, truth, with_scale=False)
    assert one == 1.0
    assert rigid.mean() > 0.1


def test_drift_errors_measure_the_relative_motion() -> None:
    """Düz bir yolda kestirim yolu %10 kısa buluyorsa 1 m'lik her parçada yer hatası yolun %10'u; yön hatası yok. Yol
    istenen uzunluktan kısaysa ölçü yok."""
    truth = np.stack([pose(np.eye(3), [0.25 * k, 0.0, 0.0]) for k in range(9)])
    estimate = truth.copy()
    estimate[:, :3, 3] *= 0.9
    position, rotation = evaluation.drift_errors(estimate, truth, 1.0)
    assert len(position) == 5  # 2 m'lik yolda 1 m'lik parçalar: 0–4, 1–5, ..., 4–8
    assert np.allclose(position, 10.0)
    assert np.allclose(rotation, 0.0, atol=1e-6)
    short, _ = evaluation.drift_errors(estimate, truth, 5.0)
    assert len(short) == 0
