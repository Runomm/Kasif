"""Simülasyonun odaları (kasif.sim.rooms): kurulum, kalkış noktasının denetimi, üstten plan."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import numpy as np
import open3d as o3d
import pytest

from kasif import config
from kasif.sim import rooms
from kasif.sim.drone import PARKED_M, TAKEOFF_M, Drone
from kasif.sim.scene import MeshScene, _merge


@pytest.fixture(scope="module")
def box(box_room: rooms.Room) -> rooms.Site:
    return rooms.Site.open(box_room, Path("yok"))


@pytest.fixture(scope="module")
def two(two_rooms: rooms.Room) -> rooms.Site:
    return rooms.Site.open(two_rooms, Path("yok"))


def test_catalogue_has_only_realistic_rooms() -> None:
    """Sahibinin kararı (2026-12-18): kendi kurduğumuz yapay odalar listede yok. Üç dış mekân da gerçek yer taraması
    (sahibinin isteği, 2026-12-20)."""
    assert [room.key for room in rooms.ROOMS if not room.outdoor] == ["icl", "replica", "replica_2", "sato"]
    assert [room.key for room in rooms.ROOMS if room.outdoor] == ["avlu", "bahce", "koy"]
    assert rooms.find("sato").name == "Şato salonu"
    with pytest.raises(KeyError):
        rooms.find("kutu")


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


def _solid(x: float, bottom: float, z: float, width: float, height: float, depth: float) -> tuple[Any, int]:
    """Sahnenin koordinatında (y yukarı) bir dolu kutu: tabanı bottom'da, ortası (x, z)'de."""
    part = o3d.geometry.TriangleMesh.create_box(width, height, depth, create_uv_map=True)
    part.translate((x - width / 2, bottom, z - depth / 2))
    return part, 0


def test_ornate_ceiling_and_uneven_floor_are_not_furniture() -> None:
    """Şato salonu gibi: 6 m'lik tavandan sarkan süs planı örtmez; 4 cm yüksek taş zemin eşya sayılmaz, drone taşın
    üstünde durur; 30 cm'lik sedir eşyadır."""
    parts = [_solid(0.0, 0.0, 0.0, 8.0, 6.0, 8.0), _solid(0.0, 4.0, 0.0, 6.0, 1.0, 6.0)]
    parts += [_solid(2.0, 0.0, 0.0, 1.5, 0.04, 1.5), _solid(-2.0, 0.0, 0.0, 1.5, 0.3, 1.5)]  # doğuda taş, batıda sedir
    scene = MeshScene(*_merge(parts), [None])
    site = rooms.Site(rooms.Room("s", "S", "", "", (0.0, 0.0, -1.2), lambda data: scene), scene, 0.0, -4.0)
    assert site.check(0.0, 0.0) is None
    assert site.check(0.0, 2.0) is None
    assert site.parked(0.0, 2.0)[2] == pytest.approx(-0.04 - PARKED_M, abs=1e-5)
    assert str(site.check(0.0, -2.0)).startswith("Eşyanın üstü (0,3 m)")
    plan = site.plan((300, 300))
    for east, floor in ((0.2, True), (2.2, True), (-1.8, False)):  # ızgaradan uzak
        x, y = plan.pixel(0.2, east)
        assert (tuple(int(v) for v in plan.image[y, x]) == rooms.FLOOR) is floor


def test_open_sky_is_not_a_takeoff_point(box_room: rooms.Room) -> None:
    """Tavanı olmayan yer (yalnız bir zemin): üstü açık."""
    floor = np.array([[-3.0, 0.0, -3.0], [3.0, 0.0, -3.0], [3.0, 0.0, 3.0], [-3.0, 0.0, 3.0]])  # sahnede y yukarı
    scene = MeshScene(floor, np.array([[0, 2, 1], [0, 3, 2]]), np.zeros((2, 3, 2)), np.zeros(2, np.int64), [None])
    site = rooms.Site(box_room, scene, 0.0, -2.6)
    reason = site.check(0.0, 0.0)
    assert reason is not None
    assert reason.startswith("Tavan yok")


def test_outdoors_needs_no_ceiling(box_room: rooms.Room) -> None:
    """Dış mekân sahnesi tavansız kurulur ve üstü açık yer kalkışa uygundur; büyük avlunun planı yine çabuk çizilir."""
    flat = MeshScene(
        np.array([[-60.0, 0.0, -60.0], [60.0, 0.0, -60.0], [60.0, 0.0, 60.0], [-60.0, 0.0, 60.0]]),
        np.array([[0, 1, 2], [0, 2, 3]]),
        np.zeros((2, 3, 2)),
        np.zeros(2, np.int64),
        [None],
    )
    yard = dataclasses.replace(box_room, make=lambda data: flat, start=(0.0, 0.0, -1.2), outdoor=True)
    site = rooms.Site.open(yard, Path("yok"))
    assert site.floor_z == pytest.approx(0.0, abs=1e-6)
    assert site.check(10.0, -20.0) is None
    slope = MeshScene(
        np.array(
            [[-60.0, -6.0, -60.0], [60.0, 6.0, -60.0], [60.0, 6.0, 60.0], [-60.0, -6.0, 60.0]]
        ),  # doğuya %10 yokuş
        np.array([[0, 1, 2], [0, 2, 3]]),
        np.zeros((2, 3, 2)),
        np.zeros(2, np.int64),
        [None],
    )
    hill = rooms.Site.open(dataclasses.replace(yard, make=lambda data: slope), Path("yok"))
    assert hill.check(0.0, 40.0) is None  # başlangıçtan 4 m yukarıda ama çevresiyle bir: zemin
    assert hill.parked(0.0, 40.0)[2] == pytest.approx(-4.0 - PARKED_M, abs=0.01)
    plan = site.plan((400, 400))
    assert plan.world(*plan.pixel(30.0, -40.0)) == pytest.approx((30.0, -40.0), abs=0.5)
    with pytest.raises(ValueError, match="odanın içinde değil"):
        rooms.Site.open(dataclasses.replace(yard, outdoor=False), Path("yok"))


@pytest.mark.parametrize(("key", "told"), [("icl", "ICL-NUIM"), ("sato", "skokloster-castle.glb")])
def test_missing_dataset_room_cannot_be_opened(tmp_path: Path, key: str, told: str) -> None:
    room = rooms.find(key)
    assert room.missing(tmp_path) is not None
    with pytest.raises(ValueError, match=told):
        rooms.Site.open(room, tmp_path)


@pytest.mark.parametrize("room", rooms.ROOMS, ids=lambda room: room.key)
def test_downloaded_rooms_open_at_a_good_takeoff_point(room: rooms.Room) -> None:
    """Veri setinden gelen odalar (depo dışında; yoksa atlanır): kurulur, önerilen nokta kalkışa uygun, kamera orada
    dokulu bir yer görür."""
    data = config.load().recordings.parent
    if room.missing(data) is not None:
        pytest.skip(str(room.missing(data)))
    site = rooms.Site.open(room, data)
    north, east, _ = room.start
    assert site.check(north, east) is None
    here = Drone(site.parked(north, east) - np.array([0.0, 0.0, TAKEOFF_M]), yaw_deg=room.yaw_deg)
    rgb, depth = site.scene.view(here.camera(), np.array([[120.0, 0, 80], [0, 120, 45], [0, 0, 1]]), (160, 90))
    assert (depth > 0).mean() > (0.5 if room.outdoor else 0.95)  # dışarıda ufkun üstü gök
    assert rgb.std() > 20.0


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
