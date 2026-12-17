"""Simülasyonun odaları (kasif.sim.rooms): kurulum, kalkış noktasının denetimi, üstten plan."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from kasif.sim import rooms
from kasif.sim.drone import PARKED_M, TAKEOFF_M
from kasif.sim.scene import MeshScene


@pytest.fixture(scope="module")
def box() -> rooms.Site:
    return rooms.Site.open(rooms.find("kutu"), Path("yok"))


@pytest.fixture(scope="module")
def two() -> rooms.Site:
    return rooms.Site.open(rooms.find("iki_oda"), Path("yok"))


def test_catalogue_keys_are_unique_and_found() -> None:
    keys = [room.key for room in rooms.ROOMS]
    assert len(keys) == len(set(keys))
    assert rooms.find("iki_oda").name == "İki oda"
    with pytest.raises(KeyError):
        rooms.find("mutfak")


def test_floor_and_ceiling_are_measured_at_the_suggested_point(box: rooms.Site) -> None:
    assert box.floor_z == pytest.approx(0.0, abs=1e-3)
    assert box.ceiling_z == pytest.approx(-2.6, abs=1e-3)
    assert box.parked(1.0, 0.5) == pytest.approx([1.0, 0.5, -PARKED_M], abs=1e-5)  # ışın izleme float32
    assert box.airborne(1.0, 0.5) == pytest.approx([1.0, 0.5, -TAKEOFF_M], abs=1e-5)


def test_suggested_points_are_good_takeoff_points(box: rooms.Site, two: rooms.Site) -> None:
    for site in (box, two):
        north, east, _ = site.room.start
        assert site.check(north, east) is None


def test_takeoff_point_outside_the_room_is_refused(box: rooms.Site) -> None:
    reason = box.check(4.0, 0.0)  # kutu oda kuzey-güney 5 m: kuzey duvarı 2,5 m'de
    assert reason is not None
    assert reason.startswith("Odanın dışı")


def test_takeoff_point_on_furniture_is_refused(two: rooms.Site) -> None:
    reason = two.check(-2.5, 1.2)  # güneydeki odadaki masa (0,75 m)
    assert reason is not None
    assert reason.startswith("Eşyanın üstü (0,8 m)")


def test_takeoff_point_near_a_wall_is_refused(box: rooms.Site, two: rooms.Site) -> None:
    reason = box.check(0.0, 1.8)  # doğu duvarı 2 m'de
    assert reason is not None
    assert reason.startswith("Duvara ya da eşyaya 0,2 m")
    assert two.check(0.0, -2.0) is not None  # bölme duvarının içi


def test_takeoff_point_needs_headroom() -> None:
    room = rooms.Room("alcak", "Alçak", "", "", (0.0, 0.0, -1.0), lambda data: MeshScene.box(4.0, 4.0, 1.8))
    reason = rooms.Site.open(room, Path("yok")).check(0.0, 0.0)
    assert reason is not None
    assert reason.startswith("Tavan yok ya da alçak")


def test_open_sky_is_not_a_takeoff_point() -> None:
    """Tavanı olmayan yer (yalnız bir zemin): üstü açık."""
    floor = np.array([[-3.0, 0.0, -3.0], [3.0, 0.0, -3.0], [3.0, 0.0, 3.0], [-3.0, 0.0, 3.0]])  # sahnede y yukarı
    scene = MeshScene(floor, np.array([[0, 2, 1], [0, 3, 2]]), np.zeros((2, 3, 2)), np.zeros(2, np.int64), [None])
    site = rooms.Site(rooms.find("kutu"), scene, 0.0, -2.6)
    reason = site.check(0.0, 0.0)
    assert reason is not None
    assert reason.startswith("Tavan yok")


def test_missing_dataset_room_cannot_be_opened(tmp_path: Path) -> None:
    room = rooms.find("icl")
    assert room.missing(tmp_path) is not None
    with pytest.raises(ValueError, match="ICL-NUIM"):
        rooms.Site.open(room, tmp_path)


def test_plan_fits_and_maps_pixels_to_the_world(two: rooms.Site) -> None:
    plan = two.plan((400, 400))
    height, width = plan.image.shape[:2]
    assert height <= 400
    assert width <= 400
    assert max(height, width) >= 395
    x, y = plan.pixel(-2.5, -1.0)
    north, east = plan.world(x, y)
    assert north == pytest.approx(-2.5, abs=1.0 / plan.scale)
    assert east == pytest.approx(-1.0, abs=1.0 / plan.scale)

    def color(north: float, east: float) -> tuple[int, ...]:
        x, y = plan.pixel(north, east)
        return tuple(int(v) for v in plan.image[y, x])

    assert color(-2.2, -1.2) == rooms.FLOOR  # zemin (ızgaradan uzak)
    assert color(0.0, -1.8) == rooms.EDGE  # bölme duvarı (ortası da dolu)
    table, wardrobe = np.array(color(-2.5, 1.2)), np.array(color(3.0, -1.4))
    assert table.sum() > wardrobe.sum()  # yüksek eşya koyu
    assert color(-2.5, 1.2) not in (rooms.FLOOR, rooms.EDGE)


def test_mark_draws_a_green_drone_or_a_red_cross(box: rooms.Site) -> None:
    plan = box.plan((300, 300))
    x, y = plan.pixel(0.0, 0.0)
    good = rooms.mark(plan, 0.0, 0.0, 90.0, ok=True)
    bad = rooms.mark(plan, 0.0, 0.0, 90.0, ok=False)
    assert good[y, x, 1] > good[y, x, 2]
    assert good[y, x, 1] > good[y, x, 0]
    assert bad[y, x, 2] > bad[y, x, 1]  # kırmızı (BGR)
    assert np.array_equal(plan.image, box.plan((300, 300)).image)  # plan bozulmaz
