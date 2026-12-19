"""Ölçek grafiği (kasif.scale_graph): aynı odayı farklı ölçekte gören kareler birbirine ayarlanır; ortak yüzeyi
olmayan kare kendi ölçeğinde kalır; bozuk çift çözümü çekmez; yer düzelince karşılaştırma yenilenir."""

import numpy as np
import pytest

from kasif.evaluation import camera_rotation
from kasif.scale_graph import ScaleGraph

SIZE = (126, 70)  # genişlik, yükseklik
CAMERA = np.array([[95.0, 0.0, 63.0], [0.0, 95.0, 35.0], [0.0, 0.0, 1.0]])


def pose(north: float, east: float, yaw: float = 0.0) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3] = camera_rotation(0.0, yaw)
    out[:3, 3] = [north, east, 0.0]
    return out


def corner(here: np.ndarray, distance: float = 4.0, side: float = 2.0) -> np.ndarray:
    """Kuzeyde (distance) ve doğuda (side) birer duvarın derinliği."""
    u, v = np.meshgrid(np.arange(SIZE[0]), np.arange(SIZE[1]))
    rays = np.stack([(u - CAMERA[0, 2]) / CAMERA[0, 0], (v - CAMERA[1, 2]) / CAMERA[1, 1], np.ones(u.shape)], -1)
    world = rays @ here[:3, :3].T
    with np.errstate(divide="ignore"):
        ahead = np.where(world[..., 0] > 0, (distance - here[0, 3]) / world[..., 0], np.inf)
        right = np.where(world[..., 1] > 0, (side - here[1, 3]) / world[..., 1], np.inf)
    depth = np.minimum(ahead, right)
    return np.where(np.isfinite(depth), depth, 0.0).astype(np.float32)


def test_frames_with_different_rulers_are_matched() -> None:
    """On kare aynı köşeyi %12'ye varan ölçek farkıyla görüyor: çarpanlardan sonra fark %1'lik basamağın içinde; ortak
    ölçek değişmez (harita topluca büyümez)."""
    rng = np.random.default_rng(4)
    errors = np.exp(rng.uniform(-0.12, 0.12, 10))
    errors /= np.exp(np.log(errors).mean())
    graph = ScaleGraph()
    for i, error in enumerate(errors):
        here = pose(0.1 * i, 0.05 * i, 4.0 * i)
        graph.add(i, corner(here) * np.float32(error), CAMERA, here)
    factors = graph.factors()
    after = np.log([factors[i] * error for i, error in enumerate(errors)])
    assert np.log(errors).std() > 0.05
    assert after.std() < 0.015
    assert abs(after.mean()) < 0.01


def test_a_frame_without_shared_surface_keeps_its_scale() -> None:
    graph = ScaleGraph()
    graph.add(0, corner(pose(0.0, 0.0)), CAMERA, pose(0.0, 0.0))
    assert graph.factors() == {0: 1.0}
    away = pose(0.0, 0.0, 180.0)
    graph.add(1, np.full(SIZE[::-1], 2.0, np.float32), CAMERA, away)  # arkaya bakıyor
    assert graph.factors() == {0: 1.0, 1: 1.0}


def test_one_bad_frame_does_not_pull_the_others() -> None:
    """Bir kare duvarı %30 yakın görüyor: ötekilerin çarpanı 1'in %3 yakınında, düzeltmenin çoğu bozuk karede."""
    graph = ScaleGraph()
    for i in range(12):
        here = pose(0.05 * i, 0.0)
        graph.add(i, corner(here) * np.float32(0.7 if i == 6 else 1.0), CAMERA, here)
    factors = graph.factors()
    assert all(abs(factors[i] - 1.0) <= 0.035 for i in range(12) if i != 6)
    assert factors[6] > 1.15


def test_corrected_poses_are_compared_again() -> None:
    """Yer düzelince oranlar yenilenir; sonuç, yeni yerlerle baştan kurulanla aynı."""
    old = {i: pose(0.1 * i, 0.0) for i in range(5)}
    new = {3: pose(0.5, 0.0), 4: pose(0.6, 0.0)}
    graph, fresh = ScaleGraph(), ScaleGraph()
    for i, here in old.items():
        graph.add(i, corner(here), CAMERA, here)
        fresh.add(i, corner(here), CAMERA, new.get(i, here))
    assert graph.factors() == pytest.approx(dict.fromkeys(old, 1.0))
    graph.move({})
    assert not graph.loose
    graph.move(new)
    steps = 0
    while graph.loose:
        graph.match()
        steps += 1
    assert steps == 2  # oynayan ilk kareden sonrakiler
    assert graph.factors() == fresh.factors()
    assert graph.factors()[4] != 1.0
