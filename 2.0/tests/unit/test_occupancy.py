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


def test_the_sky_is_open_space_not_a_wall() -> None:
    """Gökte (sonsuz derinlik) yüzey yok: önü 4 m'ye kadar boş. Bilinmiyor kalınca drone dışarıda hiç kalkamıyordu
    (bahçe, 2026-12-20). Ölçek grafiği göğü görmez: iki karede gök, yüzeylerin ölçeğini birbirine çekmez."""
    sky = wall(3.0)
    sky[: sky.shape[0] // 2] = np.inf
    space = Occupancy()
    space.add(0, sky, CAMERA, looking_north())
    points = np.array([[2.0, 0.0, -0.6], [2.0, 0.0, 0.3], [3.0, 0.0, 0.3]])  # göğe, duvara doğru, duvar
    assert list(space.view().state(points)) == [FREE, FREE, OCCUPIED]
    assert space.view().state(np.array([[5.0, 0.0, -1.5]]))[0] == UNKNOWN
    shut = wall(3.3)
    shut[: shut.shape[0] // 2] = np.inf
    space.add(1, shut, CAMERA, looking_north())
    while space.tidy():
        pass
    assert space.factor(0) * 3.0 == pytest.approx(space.factor(1) * 3.3, rel=0.02)


def test_the_drone_is_not_locked_in_its_own_blind_spot() -> None:
    """Kamera kendi yerini, hemen üstünü ve altını göremez; drone orada asılı durduğuna göre boştur (kör cep). Oy varsa
    cebin sözü geçmez: kameranın 0,3 m önündeki duvar dolu kalır."""
    space = Occupancy()
    space.add(0, wall(3.0), CAMERA, looking_north())
    around = np.array([[0.0, 0.0, 0.0], [-0.4, 0.0, 0.0], [0.0, 0.4, 0.4], [-0.7, 0.0, 0.0], [0.0, 0.0, 0.7]])
    assert list(space.view().state(around)) == [FREE, FREE, FREE, UNKNOWN, UNKNOWN]
    close = Occupancy()
    close.add(0, wall(0.3), CAMERA, looking_north())
    assert close.view().state(north(0.3))[0] == OCCUPIED


def test_corrected_poses_move_the_votes_exactly() -> None:
    """Döngü karelerin yerini düzeltince oylar taşınır, ölçekler yeniden karşılaştırılır: sonuç, yeni yerlerle baştan
    kurulan haritayla birebir aynı. İş parça parça yapılabilir; geri alınan düzeltme haritayı değiştirmez."""

    def filled(space: Occupancy) -> dict[occupancy.Key, np.ndarray]:
        return {key: votes for key, votes in space.view().blocks.items() if votes.any()}

    def same(a: dict[occupancy.Key, np.ndarray], b: dict[occupancy.Key, np.ndarray]) -> bool:
        return a.keys() == b.keys() and all(np.array_equal(votes, b[key]) for key, votes in a.items())

    old = {i: looking_north(0.1 * i) for i in range(4)}
    new = {i: looking_north(0.1 * i + (0.01 if i == 0 else 0.2), 0.1) if i else looking_north(0.01) for i in old}
    space = Occupancy()
    for i, pose in old.items():
        space.add(i, wall(3.0 - 0.1 * i), CAMERA, pose)
    before = filled(space)
    space.move(new)
    assert space.stale
    space.move(old)
    assert not space.tidy()
    assert same(filled(space), before)
    space.move(new)
    assert space.tidy(1)  # adım adım
    assert not space.tidy()
    fresh = Occupancy()
    for i in old:
        fresh.add(i, wall(3.0 - 0.1 * i), CAMERA, new[i] if i else old[i])  # ilk karenin düzeltmesi MOVED_M'den küçük
    assert not fresh.tidy()
    assert same(filled(space), filled(fresh))


def test_frames_that_disagree_on_a_wall_draw_one_wall() -> None:
    """Nested aynı duvarı kareden kareye farklı uzaklıkta görür (3,0 ve 3,3 m): ölçek grafiği kareleri uzlaştırır,
    duvarın önünde ikinci bir kopya kalmaz."""
    space = Occupancy()
    for i in range(6):
        space.add(i, wall(3.0 if i % 2 else 3.3), CAMERA, looking_north(0.0, 0.05 * i))
    assert not space.tidy()
    assert [space.factor(i) for i in (0, 1)] == pytest.approx([0.95, 1.05], abs=0.015)
    assert space.factor(99) == 1.0
    line = north(*np.arange(2.5, 3.6, CELL_M))
    solid = line[space.view().state(line) == OCCUPIED][:, 0]
    assert solid.min() > 3.0
    assert len(solid) <= 5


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


def test_the_lattice_query_matches_the_point_query() -> None:
    """Planlayıcının toplu sorgusu, eksenlerin her birleşiminde nokta sorgusuyla aynı cevabı verir (eksi yerler, blok
    sınırları ve hiç görülmemiş yer dahil)."""
    space = Occupancy()
    space.add(0, wall(3.0), CAMERA, looking_north())
    view = space.view()
    x, y, z = np.arange(-1.3, 4.7, 0.11), np.arange(-2.4, 2.4, 0.13), np.arange(-1.5, 1.5, 0.08)
    points = np.stack(np.meshgrid(x, y, z, indexing="ij"), axis=-1)
    found = view.lattice(x, y, z)
    assert found.shape == points.shape[:3]
    assert {FREE, OCCUPIED, UNKNOWN} == set(np.unique(found).tolist())
    assert np.array_equal(found.reshape(-1), view.state(points.reshape(-1, 3)))


def test_closest_look_at_a_surface() -> None:
    """Yüzeyin en yakın kaç metreden görüldüğü: uzaktaki bakıştan sonra yakından bakılınca küçülür; yüzey olmayan ve
    hiç görülmeyen yerde sonsuz."""
    space = Occupancy()
    space.add(0, wall(5.0), CAMERA, looking_north())
    assert space.view().closest(north(5.0))[0] == pytest.approx(5.0, abs=0.01)
    space.add(1, wall(2.0), CAMERA, looking_north(3.0))
    seen = space.view().closest(np.vstack([north(5.0, 4.0), [[0.0, 9.0, 0.0]]]))
    assert seen[0] == pytest.approx(2.0, abs=0.01)
    assert np.isinf(seen[1:]).all()


def test_empty_map_is_unknown_everywhere() -> None:
    view = Occupancy().view()
    assert list(view.state(north(0.0, 1.0))) == [UNKNOWN, UNKNOWN]
    assert view.clearance(north(0.0))[0] == 0.0
    assert view.obstacles().shape == (0, 3)
    assert view.state(np.zeros((0, 3))).shape == (0,)
    assert occupancy.EMPTY.sum() == 0
