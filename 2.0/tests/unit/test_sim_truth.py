"""İdeal algı (kasif.sim.truth): Nested'in yerine sahnenin gerçek derinliği ve pencerenin ilk karesine göre gerçek
pozlar; karelerin gerçek pozu paket numarasından bulunur."""

from __future__ import annotations

import numpy as np
import pytest

from kasif.engine import Window, processed_size
from kasif.sim.bridge import CAMERA
from kasif.sim.drone import Drone
from kasif.sim.scene import MeshScene
from kasif.sim.truth import TruthEngine


@pytest.mark.parametrize(("outdoor", "sky"), [(True, np.inf), (False, 0.0)])
def test_outdoors_the_sky_is_infinitely_far(outdoor: bool, sky: float) -> None:
    """Dış mekânda yüzey görülmeyen yer Nested'deki gibi gök (sonsuz); odada pencerenin dışı ölçüm yok (0)."""
    up = Drone(np.array([0.0, 0.0, -3.0]), gimbal_deg=20.0)  # duvarların (2,6 m) üstünde
    engine = TruthEngine(MeshScene.box(4.0, 5.0, 2.6), {1: up.camera()}.__getitem__, CAMERA, outdoor=outdoor)
    depth = engine.run(Window([np.zeros((720, 1280, 3), np.uint8)], [1])).depth[0]
    assert (depth[0] == sky).all()


def test_truth_engine_gives_true_depth_and_relative_poses() -> None:
    room = MeshScene.box(4.0, 5.0, 2.6)
    drone = Drone(np.array([0.0, 0.0, -1.2]))
    north = drone.camera()
    drone.yaw_deg = 90.0
    east = drone.camera()
    truth = {7: north, 8: east}  # paket numarası → kameradan dünyaya poz
    engine = TruthEngine(room, truth.__getitem__, CAMERA)
    image = np.zeros((720, 1280, 3), np.uint8)
    result = engine.run(Window([image, image], [7, 8]))
    width, height = processed_size(1280, 720)
    assert result.depth.shape == (2, height, width)
    assert result.depth[0][height // 2, width // 2] == pytest.approx(2.5, abs=0.02)  # kuzey duvarı (dik)
    assert result.depth[1][height // 2, width // 2] == pytest.approx(2.0, abs=0.02)  # doğu duvarı
    np.testing.assert_allclose(result.poses[0], np.eye(4), atol=1e-9)
    np.testing.assert_allclose(result.poses[1], np.linalg.inv(north) @ east, atol=1e-9)
    assert result.intrinsics.shape == (2, 3, 3)
    assert result.fingerprints is not None
    assert result.scale == 1.0
    assert engine.windows == 1
