"""Harita (kasif.mapping): kusursuz derinlikten kurulan TSDF'in yüzeyi, zincirden harita (şüpheli kare girmez, parçanın
ilk karesi çapa olduğu pencereden), karşılaştırma ölçüleri ve nokta bulutundan derinlik. Derinlik sahte motorun kutu
odasından (kusursuz)."""

import math

import numpy as np
import pytest

from kasif import chain, mapping
from kasif.engine import processed_size
from kasif.fake_engine import FOCAL_RATIO, FakeEngine, Orbit, Room, look_at

IMAGE = np.zeros((48, 64, 3), np.uint8)


def camera() -> tuple[np.ndarray, tuple[int, int]]:
    size = processed_size(640, 480)
    focal = FOCAL_RATIO * size[0]
    return np.array([[focal, 0.0, size[0] / 2], [0.0, focal, size[1] / 2], [0.0, 0.0, 1.0]]), size


def to_room(points: np.ndarray, room: Room) -> np.ndarray:
    """Noktaların kutu odanın en yakın yüzüne uzaklığı."""
    faces = [
        points[:, 0] - room.half_x,
        points[:, 0] + room.half_x,
        points[:, 1] - room.half_y,
        points[:, 1] + room.half_y,
        points[:, 2],
        points[:, 2] - room.height,
    ]
    return np.min(np.abs(np.stack(faces)), axis=0)


def test_surface_from_exact_depth_lies_on_the_walls() -> None:
    """Kusursuz derinlikle haritanın yüzeyi odanın duvarlarında: küpün kenarının (4 cm) çok altında hata."""
    room, orbit = Room(), Orbit()
    intrinsics, size = camera()
    built = mapping.Map()
    for i in range(24):
        built.integrate(room.depth(orbit(i), intrinsics, size), intrinsics, orbit(i))
    points = built.points()
    assert built.frames == 24
    assert len(points) > 10_000
    assert built.blocks > 100
    assert float(np.mean(to_room(points, room))) < 0.002
    assert float(np.max(to_room(points, room))) < 0.01


def test_surface_needs_enough_views() -> None:
    """Tek karenin gördüğü yer seen=1'de var, seen=2'de yok."""
    intrinsics, size = camera()
    pose = Orbit()(0)
    built = mapping.Map()
    built.integrate(Room().depth(pose, intrinsics, size), intrinsics, pose)
    assert len(built.points(seen=1)) > 1000
    assert len(built.points(seen=2)) == 0


def test_far_and_invalid_depth_stay_out() -> None:
    """Derinliği MAX_DEPTH_M'den uzak, 0 ya da nan olan piksel haritaya girmez."""
    intrinsics, size = camera()
    pose = look_at(np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 1.0]))
    built = mapping.Map(max_depth=2.0)
    depth = np.full((size[1], size[0]), 3.0, np.float32)
    depth[:, : size[0] // 2] = np.nan
    built.integrate(depth, intrinsics, pose)
    assert len(built.points()) == 0


def test_map_from_the_chain() -> None:
    """Zincirin karelerinden harita: ilk kare (penceresiz) çapa olduğu pencereden işlenir; şüpheli ve köprüsüz kare
    girmez."""
    orbit = Orbit()
    links = chain.Chain(FakeEngine(orbit))
    built = mapping.Map()
    placements = []
    for i in range(6):
        truth = orbit(i)
        placements.append(links.add(i, IMAGE, chain.Clues(truth[:3, :3], truth[:3, 3] - orbit(0)[:3, 3])))
    assert not built.add(placements[0])  # bekler
    assert built.frames == 0
    assert built.add(placements[1])  # kendisi ve bekleyen ilk kare
    assert built.frames == 2
    suspect = placements[2].__class__(**{**placements[2].__dict__, "verdict": "şüpheli"})
    unbridged = placements[3].__class__(**{**placements[3].__dict__, "joined": None})
    assert not built.add(suspect)
    assert not built.add(unbridged)
    assert built.add(placements[4], IMAGE)
    assert built.frames == 3
    world = mapping.transformed(built.points(), orbit(0))  # zincirin koordinatı ilk karenin kamerası
    assert float(np.mean(to_room(world, Room()))) < 0.005


def test_bridge_frame_is_not_drawn_but_brings_the_waiting_first_frame() -> None:
    """Köprü karesi (draw=False) kendisi çizilmez, ama penceresinde bekleyen parçanın ilk karesi çizilir."""
    orbit = Orbit()
    links = chain.Chain(FakeEngine(orbit))
    placements = [
        links.add(i, IMAGE, chain.Clues(orbit(i)[:3, :3], orbit(i)[:3, 3] - orbit(0)[:3, 3])) for i in range(2)
    ]
    built = mapping.Map()
    assert not built.add(placements[0])
    assert not built.add(placements[1], draw=False)
    assert built.frames == 1


def test_compare_measures_both_directions() -> None:
    """Aynı yüzey: hata 0, oranlar 1. Yüzey 10 cm kaymış: doğruluk ve tamlık 10 cm, oranlar 0. Haritada yalnız
    gerçeğin yarısı: doğruluk 0, tamlık oranı yarıdan biraz çok (sınırın 5 cm ötesi de yakın sayılır)."""
    grid = np.arange(0.0, 1.0, 0.01)
    xs, ys = np.meshgrid(grid, grid)
    plane = np.column_stack([xs.ravel(), ys.ravel(), np.zeros(xs.size)])
    same = mapping.compare(plane, plane)
    assert same["accuracy_m"] == 0.0
    assert same["recall"] == same["precision"] == same["f"] == 1.0
    shifted = mapping.compare(plane + np.array([0.0, 0.0, 0.1]), plane)
    assert shifted["accuracy_m"] == pytest.approx(0.1)
    assert shifted["completion_m"] == pytest.approx(0.1)
    assert shifted["precision"] == shifted["recall"] == shifted["f"] == 0.0
    half = mapping.compare(plane[plane[:, 0] < 0.5], plane)
    assert half["accuracy_m"] == 0.0
    assert half["recall"] == pytest.approx(0.54)  # x 0,50–0,53 sınırdan 5 cm içinde
    assert all(math.isnan(v) for v in mapping.compare(np.zeros((0, 3)), plane).values())


def test_scan_depth_keeps_the_nearest_point() -> None:
    """Nokta bulutundan derinlik: önde 2 m'de, arkada 3 m'de iki düzlem; piksele öndeki düşer, nokta düşmeyen piksel
    0. Ölçekli dönüşüm noktaları büyütür."""
    grid = np.arange(-0.5, 0.5, 0.002)
    xs, ys = np.meshgrid(grid, grid)
    front = np.column_stack([xs.ravel(), ys.ravel(), np.full(xs.size, 2.0)])
    back = front + np.array([0.0, 0.0, 1.0])
    intrinsics = np.array([[50.0, 0.0, 32.0], [0.0, 50.0, 24.0], [0.0, 0.0, 1.0]])
    depth = mapping.scan_depth(np.vstack([back, front]), intrinsics, np.eye(4), (64, 48))
    assert depth[24, 32] == pytest.approx(2.0)
    assert depth[0, 0] == 0.0
    double = np.diag([2.0, 2.0, 2.0, 1.0])
    assert mapping.transformed(front, double)[:, 2] == pytest.approx(4.0)


def orbit_map(count: int = 24, weak: set[int] | None = None, skip: set[int] | None = None) -> mapping.Map:
    """Kutu odada yörüngenin karelerinden harita (kusursuz derinlik). weak: zayıf sayılan kareler; skip:
    işlenmeyenler."""
    room, orbit = Room(), Orbit()
    intrinsics, size = camera()
    built = mapping.Map()
    for i in range(count):
        if skip and i in skip:
            continue
        built.integrate(room.depth(orbit(i), intrinsics, size), intrinsics, orbit(i), weak=bool(weak and i in weak))
    return built


AHEAD = np.array([1.71, 0.0, 0.99])  # 0. kameranın (0,3; 0; 1,5) bakış ışınında, 1,5 m önde: görülmüş boşluk


def test_free_occupied_and_unknown() -> None:
    """Işınların geçtiği yer boş; duvarın dibi dolu; duvarın arkası, zeminin altı ve kameraların arkasında kalan oda
    ortası bilinmiyor (yörüngede kameralar dışarı bakıyor)."""
    built = orbit_map()
    points = np.array([AHEAD, [2.99, 0.0, 1.0], [3.5, 0.0, 1.0], [0.0, 0.0, -0.5], [0.0, 0.0, 1.2]])
    expected = [mapping.FREE, mapping.OCCUPIED, mapping.UNKNOWN, mapping.UNKNOWN, mapping.UNKNOWN]
    assert list(built.state(points)) == expected


def test_clearance_and_safety() -> None:
    """Görülmüş boş noktanın en yakın engeli, zemine uzaklıktan (0,99 m eksi dolu sayılan 16 cm'lik yüzey bandı)
    uzak olamaz; bilinen bölgenin kıyısı daha yakın olabilir. Güvenlik sorgusu yarıçapa göre; dolu ve bilinmeyen
    noktada uzaklık 0. Boş haritada engel yok."""
    built = orbit_map()
    clearance = built.clearance(np.array([AHEAD, [2.99, 0.0, 1.0], [3.5, 0.0, 1.0]]))
    assert 0.2 < clearance[0] <= 0.99 - 0.16 + 0.04
    assert list(clearance[1:]) == [0.0, 0.0]
    assert built.safe(AHEAD, 0.2)
    assert not built.safe(AHEAD, 2.0)
    assert not built.safe(np.array([3.5, 0.0, 1.0]), 0.1)
    assert len(mapping.Map().obstacles()) == 0


def test_weak_frames_mark_what_only_they_saw() -> None:
    """Yörüngenin yarısını güvenilir kareler, bir kareyi (karşı yön) yalnız zayıf kare görüyor: sarı alan o karenin
    gördüğü duvarda. Zayıf kare yoksa sarı yok."""
    assert len(orbit_map(12).weak_points()) == 0
    built = orbit_map(24, weak={18}, skip=set(range(12, 18)) | set(range(19, 24)))
    yellow = built.weak_points()
    assert len(yellow) > 500
    heading = np.degrees(np.arctan2(yellow[:, 1], yellow[:, 0]))
    assert np.median(heading) == pytest.approx(-90.0, abs=35.0)  # 18 × 15° = 270°: −y duvarı


def test_compare_space_and_clearance_with_itself() -> None:
    """Harita kendisiyle karşılaştırılınca yanlış boş ve yanlış güven 0, boşun kesinliği ve tamlığı 1, uzaklık
    hatası 0."""
    built = orbit_map(12)
    space = mapping.compare_space(built, built, np.eye(4))
    assert space["false_free"] == 0.0
    assert space["free_precision"] == space["free_recall"] == 1.0
    assert space["unknown"] == 0.0
    clear = mapping.compare_clearance(built, built, np.eye(4), samples=2000)
    assert clear["clearance_error_m"] == pytest.approx(0.0, abs=1e-9)
    assert clear["false_trust_0.3"] == 0.0
    assert clear["safe_recall_0.3"] == 1.0


def test_shore_counts_as_obstacle_only_when_asked() -> None:
    """Kıyı (bilinmeyene komşu boş küp) güvenlik için engeldir; karşılaştırmada yalnız dolu küpler sayılır."""
    built = orbit_map()
    assert len(built.obstacles(shore=False)) < len(built.obstacles())
    assert built.clearance(AHEAD[None], shore=False)[0] >= built.clearance(AHEAD[None])[0]
