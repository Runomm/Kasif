"""Motor arayüzü (kasif.engine): pencerenin denetimi, işlenen boy ve pozların ilk kareye göre yazılması."""

import numpy as np
import pytest

from kasif import engine
from kasif.fake_engine import Orbit


def image(height: int = 48, width: int = 64) -> np.ndarray:
    return np.zeros((height, width, 3), np.uint8)


def test_window_rejects_bad_input() -> None:
    with pytest.raises(ValueError, match="boş"):
        engine.Window([], [])
    with pytest.raises(ValueError, match="kimlik"):
        engine.Window([image()], [1, 2])
    with pytest.raises(ValueError, match="RGB"):
        engine.Window([np.zeros((4, 4), np.uint8)], [0])
    with pytest.raises(ValueError, match="aynı boyda"):
        engine.Window([image(), image(40)], [0, 1])
    with pytest.raises(ValueError, match="uint8"):
        engine.Window([image().astype(np.float32)], [0])  # type: ignore[list-item]
    with pytest.raises(ValueError, match="3×3"):
        engine.Window([image()], [0], np.eye(4))
    assert engine.Window([image()], [7], np.eye(3)).ids == [7]


def test_processed_size_keeps_aspect_in_whole_patches() -> None:
    assert engine.processed_size(1280, 720) == (504, 280)  # drone: 504 × 280 (20 yama)
    assert engine.processed_size(640, 480) == (504, 378)  # TUM: 504 × 378 (27 yama)
    assert engine.processed_size(504, 280) == (504, 280)
    assert engine.processed_size(1000, 10) == (504, 14)  # en az bir yama


def test_intrinsics_follow_the_resize() -> None:
    k = np.array([[952.0, 0.0, 640.0], [0.0, 952.0, 360.0], [0.0, 0.0, 1.0]])
    scaled = engine.scale_intrinsics(k, (1280, 720), (504, 280))
    assert scaled[0, 0] == pytest.approx(952 * 504 / 1280)
    assert scaled[1, 1] == pytest.approx(952 * 280 / 720)
    assert scaled[0, 2] == pytest.approx(640 * 504 / 1280)
    assert scaled[1, 2] == pytest.approx(360 * 280 / 720)
    assert scaled[2].tolist() == [0.0, 0.0, 1.0]


def test_poses_are_written_relative_to_the_first_frame() -> None:
    orbit = Orbit()
    poses = np.stack([orbit(i) for i in range(3)])
    rel = engine.relative(poses)
    assert np.allclose(rel[0], np.eye(4))
    assert np.allclose(rel[2], np.linalg.inv(poses[0]) @ poses[2])
