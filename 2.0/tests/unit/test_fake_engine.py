"""Sahte motor (kasif.fake_engine): sanal odanın derinliği, kusursuz pozlar ve hata, gecikme, taşma taklitleri."""

import numpy as np
import pytest

from kasif.engine import Window, relative, scale_intrinsics
from kasif.fake_engine import FakeEngine, FakeSpec, Orbit, Room, look_at


def frames(count: int, height: int = 48, width: int = 64) -> list[np.ndarray]:
    return [np.zeros((height, width, 3), np.uint8) for _ in range(count)]


def test_look_at_gives_a_level_right_handed_camera() -> None:
    pose = look_at(np.array([0.0, 0.0, 1.5]), np.array([1.0, 0.0, 1.5]))
    rotation = pose[:3, :3]
    assert np.allclose(rotation.T @ rotation, np.eye(3))
    assert np.linalg.det(rotation) == pytest.approx(1.0)
    assert np.allclose(rotation[:, 2], [1, 0, 0])  # ileri: +x
    assert np.allclose(rotation[:, 1], [0, 0, -1])  # görüntünün aşağısı dünyanın aşağısı
    assert np.allclose(rotation[:, 0], [0, -1, 0])  # +x'e bakarken sağ taraf −y
    down = look_at(np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 0.0]))  # dümdüz aşağı: sağ yön keyfî ama geçerli
    assert np.linalg.det(down[:3, :3]) == pytest.approx(1.0)
    assert np.allclose(down[:3, 2], [0, 0, -1])


def test_room_depth_is_the_distance_along_the_optical_axis() -> None:
    k = np.array([[100.0, 0.0, 50.0], [0.0, 100.0, 40.0], [0.0, 0.0, 1.0]])
    facing_wall = look_at(np.array([0.0, 0.0, 1.5]), np.array([1.0, 0.0, 1.5]))
    depth = Room(3.0, 2.5, 2.6).depth(facing_wall, k, (100, 80))
    assert depth.shape == (80, 100)
    assert depth[40, 50] == pytest.approx(3.0)  # karşıdaki duvar x = 3; dik bakıldığından her pikselde 3
    assert np.all(depth <= 3.0 + 1e-6)
    assert np.all(depth > 0)
    looking_down = look_at(np.array([0.5, 0.5, 1.5]), np.array([0.5, 0.5, 0.0]))
    floor = Room().depth(looking_down, k, (100, 80))
    assert np.allclose(floor, 1.5)  # zemin dik görülüyor


def test_fake_engine_returns_the_true_relative_poses_and_depth() -> None:
    orbit = Orbit()
    engine = FakeEngine(orbit)
    result = engine.run(Window(frames(3), [0, 1, 2]))
    assert np.allclose(result.poses, relative(np.stack([orbit(i) for i in range(3)])))
    assert result.depth.shape == (3, 378, 504)
    assert result.size == (504, 378)
    assert result.intrinsics[0, 0, 0] == pytest.approx(0.75 * 504)
    assert result.scale == 1.0
    assert result.peak_gb == pytest.approx(3.5 + 3 * 0.54)
    assert np.all(result.confidence == 1.0)
    k = np.array([[50.0, 0.0, 32.0], [0.0, 50.0, 24.0], [0.0, 0.0, 1.0]])
    known = engine.run(Window(frames(2), [3, 4], k))
    assert np.allclose(known.intrinsics[1], scale_intrinsics(k, (64, 48), (504, 378)))


def test_fake_engine_fails_on_request_and_keeps_working() -> None:
    engine = FakeEngine(Orbit(), fail_on=2)
    engine.run(Window(frames(2), [0, 1]))
    with pytest.raises(RuntimeError, match="bilerek"):
        engine.run(Window(frames(2), [1, 2]))  # 2 kimlikli kare bu pencerede
    engine.run(Window(frames(2), [3, 4]))
    assert engine.available_gb() == pytest.approx(6.94)
    engine.close()
    assert engine.closed


def test_overflow_makes_big_windows_slow() -> None:
    engine = FakeEngine(Orbit(), seconds_per_frame=0.02, overflow_above=2, overflow_factor=3.0)
    small = engine.run(Window(frames(2), [0, 1]))
    big = engine.run(Window(frames(3), [0, 1, 2]))
    assert big.seconds >= 0.17  # 3 kare × 0,02 s × 3
    assert small.seconds < 0.12


def test_spec_builds_the_engine_or_fails_on_request() -> None:
    engine = FakeSpec(fail_on=3, overflow_above=5).build()
    assert isinstance(engine, FakeEngine)
    assert (engine.fail_on, engine.overflow_above) == (3, 5)
    with pytest.raises(RuntimeError, match="kurulamadı"):
        FakeSpec(fail_build=True).build()
