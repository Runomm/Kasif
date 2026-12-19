"""Uçuşun doluluk haritası (kasif.occupancy): oylar, payla karar, yer düzelince oyların taşınması, değişmez görünüş,
engel uzaklığı (kıyı ve bant). Derinlik elle kurulan düz duvardan."""

import math

import numpy as np
import pytest

from kasif import occupancy
from kasif.evaluation import camera_rotation
from kasif.mapping import FREE, OCCUPIED, UNKNOWN
from kasif.occupancy import CELL_M, REACH_M, Occupancy

SIZE = (252, 140)  # genişlik, yükseklik
CAMERA = np.array([[190.0, 0.0, 126.0], [0.0, 190.0, 70.0], [0.0, 0.0, 1.0]])


def wall(distance: float) -> np.ndarray:
    """Kameraya dik, bütün kadrajı kaplayan duvar."""
    return np.full(SIZE[::-1], distance, np.float32)


def looking_north(north: float = 0.0, east: float = 0.0) -> np.ndarray:
    """Ufka, kuzeye bakan kamera (KDA: kuzey, doğu, aşağı)."""
    pose = np.eye(4)
    pose[:3, :3] = camera_rotation(0.0, 0.0)
    pose[:3, 3] = [north, east, 0.0]
    return pose


def north(*meters: float) -> np.ndarray:
    """Kameranın tam önünde, verilen uzaklıklarda noktalar."""
    return np.array([[m, 0.0, 0.0] for m in meters])


def test_a_frame_marks_free_surface_and_leaves_the_rest_unknown() -> None:
    space = Occupancy()
    space.add(0, wall(3.0), CAMERA, looking_north())
    beside = [[2.0, 3.0, 0.0], [-1.0, 0.0, 0.0]]
    states = space.view().state(np.vstack([north(0.5, 2.0, 2.75, 3.0, 3.1, 3.4), beside]))
    assert list(states) == [FREE, FREE, FREE, OCCUPIED, OCCUPIED, UNKNOWN, UNKNOWN, UNKNOWN]


def test_new_looks_clear_a_wrong_wall_by_their_share() -> None:
    """Uzaktan yanlış dolu çizilen yer, arkası görüldükçe silinir (sahibinin kararı, 2026-12-18): yüzey oyunun payı
    OCCUPIED_SHARE'i (0,2) geçmeyince boş. Bir yüzey oyu üç boş oya dayanır (1/4), dördüncüde silinir (1/5)."""
    space = Occupancy()
    space.add(0, wall(2.0), CAMERA, looking_north())
    for count, expected in ((1, OCCUPIED), (2, OCCUPIED), (3, OCCUPIED), (4, FREE)):
        space.add(count, wall(4.0), CAMERA, looking_north())
        assert space.view().state(north(2.0))[0] == expected
    assert space.view().state(north(4.0))[0] == OCCUPIED


def test_rays_to_far_surfaces_clear_only_the_near_part() -> None:
    """6 m'den uzak yüzeyin kendisi çizilmez, ışını 4 m'ye kadar boş oyu verir (soru 9); geçersiz derinlik oy vermez."""
    space = Occupancy()
    space.add(0, wall(9.0), CAMERA, looking_north())
    assert list(space.view().state(north(1.0, 3.9, 4.2, 9.0))) == [FREE, FREE, UNKNOWN, UNKNOWN]
    blind = Occupancy()
    blind.add(0, wall(0.0), CAMERA, looking_north())
    blind.add(1, np.full(SIZE[::-1], np.nan, np.float32), CAMERA, looking_north())
    assert list(blind.view().state(north(1.0, 3.0))) == [UNKNOWN, UNKNOWN]


def test_the_drone_is_not_locked_in_its_own_blind_spot() -> None:
    """Kamera kendi yerini, hemen üstünü ve altını göremez; drone orada asılı durduğuna göre boştur (kör cep). Oy varsa
    cebin sözü geçmez: kameranın 0,3 m önündeki duvar dolu kalır."""
    space = Occupancy()
    space.add(0, wall(3.0), CAMERA, looking_north())
    around = np.array([[0.0, 0.0, 0.0], [-0.4, 0.0, 0.0], [0.0, 0.4, 0.2], [-0.7, 0.0, 0.0], [0.0, 0.0, 0.5]])
    assert list(space.view().state(around)) == [FREE, FREE, FREE, UNKNOWN, UNKNOWN]
    close = Occupancy()
    close.add(0, wall(0.3), CAMERA, looking_north())
    assert close.view().state(north(0.3))[0] == OCCUPIED


def test_corrected_poses_move_the_votes_exactly() -> None:
    """Döngü karelerin yerini düzeltince oylar taşınır: sonuç, yeni yerlerle baştan kurulan haritayla birebir aynı.
    Taşıma parça parça yapılabilir; küçük düzeltme (MOVED_M) ve geri alınan düzeltme sıraya girmez."""
    old = {i: looking_north(0.1 * i) for i in range(4)}
    new = {i: looking_north(0.1 * i + (0.01 if i == 0 else 0.2), 0.1) if i else looking_north(0.01) for i in old}
    space = Occupancy()
    for i, pose in old.items():
        space.add(i, wall(3.0 - 0.1 * i), CAMERA, pose)
    space.move(new)
    assert space.stale
    space.move(old)
    assert not space.stale
    space.move(new)
    assert space.tidy(1)  # üç kare oynadı: ikisi kaldı
    assert not space.tidy()
    fresh = Occupancy()
    for i in old:
        fresh.add(i, wall(3.0 - 0.1 * i), CAMERA, new[i] if i else old[i])
    ours = {key: votes for key, votes in space.view().blocks.items() if votes.any()}
    assert ours.keys() == fresh.view().blocks.keys()
    assert all(np.array_equal(votes, fresh.view().blocks[key]) for key, votes in ours.items())


def test_a_view_does_not_change_afterwards() -> None:
    """Emniyetin elindeki görünüş, harita iş parçacığı yeni kare işlerken değişmez."""
    space = Occupancy()
    space.add(0, wall(2.0), CAMERA, looking_north())
    before = space.view()
    votes = {key: block.copy() for key, block in before.blocks.items()}
    space.add(1, wall(4.0), CAMERA, looking_north())
    assert before.blocks.keys() == votes.keys()
    assert all(np.array_equal(before.blocks[key], block) for key, block in votes.items())


def test_clearance_matches_a_direct_search() -> None:
    """Uzaklık, dolu kutuların ve kıyının merkezlerinde doğrudan aramayla aynı; REACH_M'nin ötesi sonsuz, boş olmayan
    noktada 0. Bantlı sorguda (emniyetin yol denetimi) kıyı yalnız noktanın yüksekliğinin ±bandında."""
    space = Occupancy()
    space.add(0, wall(3.0), CAMERA, looking_north())
    view = space.view()
    points = np.vstack([north(1.0, 2.0, 2.5, 3.0, 5.0), [[2.0, 0.5, 0.2]]])
    solid = view.obstacles()
    corner = np.floor(solid.min(axis=0) / CELL_M).astype(int) - 60
    grid = np.stack(np.meshgrid(*[np.arange(c, c + 140) for c in corner], indexing="ij"), -1).reshape(-1, 3)
    kinds = view.state(grid * CELL_M).reshape(140, 140, 140)
    beside = np.zeros(kinds.shape, bool)
    for axis in range(3):
        for step in (1, -1):
            beside |= np.roll(kinds == UNKNOWN, step, axis)
    rim = grid[((kinds == FREE) & beside).reshape(-1)] * CELL_M

    def direct(cells: np.ndarray, point: np.ndarray) -> float:
        nearest = float(np.linalg.norm(cells - point, axis=1).min())
        return nearest if nearest < REACH_M else math.inf

    free = view.state(points) == FREE
    for shore, band in ((False, None), (True, None), (True, 0.3), (True, 0.1)):
        expected = np.zeros(len(points))
        for k in np.flatnonzero(free):
            level = rim[np.abs(rim[:, 2] - points[k, 2]) <= (math.inf if band is None else band)]
            expected[k] = direct(np.vstack([solid, level]) if shore else solid, points[k])
        assert view.clearance(points, shore=shore, band=band) == pytest.approx(expected, abs=1e-9)
    assert math.isinf(view.clearance(north(1.0), shore=False)[0])


def test_empty_map_is_unknown_everywhere() -> None:
    view = Occupancy().view()
    assert list(view.state(north(0.0, 1.0))) == [UNKNOWN, UNKNOWN]
    assert view.clearance(north(0.0))[0] == 0.0
    assert view.obstacles().shape == (0, 3)
    assert view.state(np.zeros((0, 3))).shape == (0,)
    assert occupancy.EMPTY.sum() == 0
