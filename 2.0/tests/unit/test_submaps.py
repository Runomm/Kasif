"""Alt haritalı harita (kasif.submaps): parçaların açılması, tek parça haritayla aynı sonuç, kaydırma (katı uydurma),
temkinli durum ve birleşik kıyı. Derinlik sahte motorun kutu odasından (kusursuz)."""

import numpy as np
import open3d as o3d
import pytest

from kasif import chain, mapping, submaps
from kasif.engine import processed_size
from kasif.fake_engine import FOCAL_RATIO, FakeEngine, Orbit, Room
from kasif.submaps import _cloud, _nearest_in_band

IMAGE = np.zeros((48, 64, 3), np.uint8)
AHEAD = np.array([1.71, 0.0, 0.99])  # 0. kameranın bakış ışınında, 1,5 m önde: görülmüş boşluk (test_mapping'deki gibi)


def camera() -> tuple[np.ndarray, tuple[int, int]]:
    size = processed_size(640, 480)
    focal = FOCAL_RATIO * size[0]
    return np.array([[focal, 0.0, size[0] / 2], [0.0, focal, size[1] / 2], [0.0, 0.0, 1.0]]), size


def to_room(points: np.ndarray, room: Room) -> np.ndarray:
    """Noktaların kutu odanın en yakın yüzüne uzaklığı."""
    x, y, z = points.T
    faces = [x - room.half_x, x + room.half_x, y - room.half_y, y + room.half_y, z, z - room.height]
    return np.min(np.abs(np.stack(faces)), axis=0)


def placements(count: int, orbit: Orbit | None = None) -> list[chain.Placement]:
    """Yörüngenin kareleri zincirden (sahte motor: kusursuz); koordinat ilk karenin kamerası."""
    orbit = orbit or Orbit()
    links = chain.Chain(FakeEngine(orbit))
    first = orbit(0)[:3, 3]
    return [links.add(i, IMAGE, chain.Clues(orbit(i)[:3, :3], orbit(i)[:3, 3] - first)) for i in range(count)]


def world_poses(placed: list[chain.Placement]) -> dict[int, np.ndarray]:
    """Karelerin dünyadaki pozu: zincirin koordinatından odanın koordinatına (ilk karenin gerçek pozu)."""
    first = Orbit()(0)
    return {p.id: first @ p.joined for p in placed if p.joined is not None}


def built(count: int = 24, keys: int = 5) -> tuple[submaps.Atlas, dict[int, np.ndarray]]:
    placed = placements(count)
    poses = world_poses(placed)
    atlas = submaps.Atlas(keys=keys)
    for p in placed:
        atlas.add(p, poses)
    return atlas, poses


def single(count: int = 24) -> mapping.Map:
    """Aynı karelerden tek parça harita (karşılaştırma için)."""
    room, orbit = Room(), Orbit()
    intrinsics, size = camera()
    whole = mapping.Map()
    for i in range(count):
        whole.integrate(room.depth(orbit(i), intrinsics, size), intrinsics, orbit(i))
    return whole


def test_new_submap_every_keys_frames_and_segment() -> None:
    """Parça keys kareyle dolar; ilk kare (penceresiz) çapa olduğu pencereden ilk parçaya girer. Zincirin yeni parçası
    yeni alt harita açar."""
    atlas, _ = built(12, keys=5)
    assert atlas.frames == 12
    assert [len(s.members) for s in atlas.submaps] == [5, 5, 2]
    placed = placements(4)
    poses = world_poses(placed)
    atlas = submaps.Atlas(keys=10)
    for k, p in enumerate(placed):
        moved = p if k < 2 else chain.Placement(**{**p.__dict__, "segment": 1})
        atlas.add(moved, poses)
    assert [s.segment for s in atlas.submaps] == [0, 1]


def test_surface_and_queries_match_the_single_map() -> None:
    """Döngü kapamasız alt haritalı harita, tek parça haritanın sonucunu verir: yüzey duvarlarda, durum ve engel
    mesafesi aynı (küpün kenarı kadar farkla)."""
    atlas, _ = built(24, keys=5)
    whole = single(24)
    assert len(atlas.submaps) == 5
    assert float(np.mean(to_room(atlas.points(), Room()))) < 0.003
    points = np.array([AHEAD, [2.99, 0.0, 1.0], [3.5, 0.0, 1.0], [0.0, 0.0, -0.5], [0.0, 0.0, 1.2]])
    assert list(atlas.state(points)) == list(whole.state(points))
    assert atlas.clearance(AHEAD[None])[0] == pytest.approx(whole.clearance(AHEAD[None])[0], abs=0.05)
    assert atlas.clearance(AHEAD[None], shore=False)[0] == pytest.approx(
        whole.clearance(AHEAD[None], shore=False)[0], abs=0.05
    )
    assert atlas.safe(AHEAD, 0.2)
    assert not atlas.safe(AHEAD, 2.0)
    space = mapping.compare_space(atlas, whole, np.eye(4), samples=20_000)
    assert space["false_free"] < 0.01
    assert space["free_recall"] > 0.95


def test_shore_is_searched_in_the_combined_map() -> None:
    """Parçanın kıyısı öbür parçanın gördüğü yerdeyse engel değildir: alt haritalı haritanın kıyısı tek parça
    haritanınkinden çok fazla olmaz."""
    atlas, _ = built(24, keys=3)
    whole = single(24)
    edge = len(atlas.obstacles()) - len(atlas.obstacles(shore=False))
    whole_edge = len(whole.obstacles()) - len(whole.obstacles(shore=False))
    assert edge < 1.5 * whole_edge


def test_move_shifts_submaps_rigidly() -> None:
    """Kareler katı bir dönüşümle taşınınca parçalar da taşınır, yüzey yeni yerde; açık parça kapanır."""
    atlas, poses = built(12, keys=5)
    turn = np.eye(4)
    turn[:3, :3] = chain.nearest_rotation(np.array([[1.0, -0.1, 0.0], [0.1, 1.0, 0.0], [0.0, 0.0, 1.0]]))
    turn[:3, 3] = [0.3, -0.2, 0.1]
    atlas.move({i: turn @ pose for i, pose in poses.items()})
    assert all(s.closed for s in atlas.submaps)
    back = mapping.transformed(atlas.points(), np.linalg.inv(turn))
    assert float(np.mean(to_room(back, Room()))) < 0.003


def test_non_rigid_correction_rebuilds_the_submap() -> None:
    """Düzeltme parçanın içinde katı değilse (karelerin yarısı 10 cm kaymış) parça "eskidi" olur ve ilk sorguda bir
    kez yeniden kurulur (araya giren ikinci düzeltmenin yerleriyle): her üyenin yeri tam yeni yeri olur. Katı
    düzeltmede yeniden kurulmaz."""
    atlas, poses = built(10, keys=10)
    bent = {i: pose.copy() for i, pose in poses.items()}
    for i in range(5, 10):
        bent[i][0, 3] += 0.10
    atlas.move({i: pose + 0.0 for i, pose in bent.items()})
    for i in range(5, 10):
        bent[i][1, 3] += 0.05
    atlas.move(bent)
    assert atlas.rebuilt == 0
    atlas.state(np.array([AHEAD]))
    assert atlas.rebuilt == 1
    submap = atlas.submaps[0]
    for i, local in submap.members.items():
        assert submap.base @ local == pytest.approx(bent[i], abs=1e-9)
    assert atlas.frames == 10
    rigid, poses = built(10, keys=10)
    shift = np.eye(4)
    shift[:3, 3] = [0.2, 0.2, 0.2]  # bütün kareler aynı kaymada: katı
    rigid.move({i: shift @ pose for i, pose in poses.items()})
    assert rigid.rebuilt == 0


def test_rigid_fit_recovers_the_transform() -> None:
    """Bilinen katı dönüşüm, karelerin eski ve yeni pozlarından bulunur: çok kare, tek kare ve yerinde dönen kareler."""
    rng = np.random.default_rng(3)
    known = np.eye(4)
    known[:3, :3] = chain.nearest_rotation(np.eye(3) + 0.3 * rng.standard_normal((3, 3)))
    known[:3, 3] = [1.0, 2.0, -0.5]
    orbit = Orbit()
    for old in ([orbit(i) for i in range(8)], [orbit(0)], [Orbit(radius=0.0)(i) for i in range(3)]):
        fit = submaps.rigid_fit(old, [known @ pose for pose in old])
        assert fit == pytest.approx(known, abs=1e-9)


def test_state_takes_the_most_cautious_answer() -> None:
    """Bir parça boş, öbürü dolu diyorsa dolu: ikinci kare 50 cm geride konunca duvarı, ilk parçanın boş gördüğü
    yere düşer."""
    placed = placements(2)
    poses = world_poses(placed)
    shifted = {**poses, 1: poses[1].copy()}
    shifted[1][0, 3] -= 0.5
    atlas = submaps.Atlas(keys=1)
    for p in placed:
        atlas.add(p, shifted)
    point = np.array([[2.5, 0.0, 1.2]])
    first = atlas.submaps[0]
    assert first.map.state(mapping.transformed(point, np.linalg.inv(first.base)))[0] == mapping.FREE
    assert atlas.state(point)[0] == mapping.OCCUPIED


def test_suspect_skipped_and_unplaced_frames_stay_out() -> None:
    """Şüpheli ve atlanan kare ve yeri bilinmeyen (poses'ta olmayan) kare çizilmez; köprü karesi (draw=False) kendisi
    çizilmez ama bekleyen ilk kareyi getirir."""
    placed = placements(5)
    poses = world_poses(placed)
    atlas = submaps.Atlas()
    assert not atlas.add(placed[0], poses)
    assert not atlas.add(placed[1], poses, draw=False)
    assert atlas.frames == 1
    assert not atlas.add(chain.Placement(**{**placed[2].__dict__, "verdict": "şüpheli"}), poses)
    assert not atlas.add(chain.Placement(**{**placed[3].__dict__, "verdict": "atlandı"}), poses)
    assert not atlas.add(placed[4], {i: p for i, p in poses.items() if i != 4})
    assert atlas.frames == 1
    assert atlas.blocks > 0
    assert len(submaps.Atlas().obstacles()) == 0


def full_obstacles(atlas: submaps.Atlas) -> np.ndarray:
    """Engeller önbelleksiz (Faz 4c-5'in yolu): her parçanın dolu küpleri ve kıyı adaylarından komşusu hiçbir parçada
    bilinmeyenler, her sorguda baştan."""
    found = [np.zeros((0, 3))]
    for submap in atlas.submaps:
        found.append(mapping.transformed(submap.map.obstacles(shore=False), submap.base))
        inner, outer = (cells.astype(np.float64) * atlas.voxel for cells in submap.map.edges())
        unknown = atlas.state(mapping.transformed(outer, submap.base)) == mapping.UNKNOWN
        found.append(mapping.transformed(np.unique(inner[unknown], axis=0), submap.base))
    return np.vstack(found)


def as_set(points: np.ndarray) -> np.ndarray:
    rounded = np.round(points, 9)
    return rounded[np.lexsort(rounded.T[::-1])]


def test_cached_shore_and_clearance_match_a_full_recount() -> None:
    """Emniyetin sorguları önbellekli (artımlı kıyı, parça başına arama ağacı): her karede, katı kaydırmadan ve
    parçanın yeniden kurulmasından sonra engeller önbelleksiz hesapla aynı küme; uzaklık, bütün engellerin tek ağacıyla
    aynı."""
    placed = placements(16)
    poses = world_poses(placed)
    atlas = submaps.Atlas(keys=3)
    points = np.array([AHEAD, [0.4, 0.3, 1.2], [-0.5, 0.6, 0.8], [0.2, -0.7, 1.5], [3.5, 0.0, 1.0]])

    def same() -> None:
        cached = atlas.obstacles()
        assert as_set(cached) == pytest.approx(as_set(full_obstacles(atlas)), abs=1e-9)
        free = atlas.state(points) == mapping.FREE
        expected = np.zeros(len(points))
        if len(cached):
            expected[free] = [np.min(np.linalg.norm(cached - p, axis=1)) for p in points[free]]
        assert atlas.clearance(points) == pytest.approx(expected, abs=1e-9)

    for p in placed:
        atlas.add(p, poses)
        if len(atlas.submaps):
            same()
    turn = np.eye(4)
    turn[:3, :3] = chain.nearest_rotation(np.array([[1.0, -0.05, 0.0], [0.05, 1.0, 0.0], [0.0, 0.0, 1.0]]))
    turn[:3, 3] = [0.1, -0.05, 0.02]
    atlas.move({i: turn @ pose for i, pose in poses.items()})
    same()
    bent = {i: turn @ pose for i, pose in poses.items()}
    for i in bent:
        if i % 3 == 1:
            bent[i][0, 3] += 0.10  # her parçada bir kare kayar: katı olmayan düzeltme, parçalar yeniden kurulur
    atlas.move(bent)
    same()
    assert atlas.rebuilt >= 1


def test_shore_in_band_counts_only_near_the_flight_height() -> None:
    """Bantlı kıyı sorgusu (emniyetin yol denetimi): sınır değerleri. Nokta 1,2 m yükseklikte (KDA'da z = −1,2), bant
    ±0,3 m: 0,29 m üstteki kıyı sayılır, 0,31 m üstteki sayılmaz; aramanın yarıçapı BAND_REACH_M."""
    here = np.array([[0.0, 0.0, -1.2]])
    cells = np.array([[0.0, 0.0, -1.49], [0.0, 0.0, -1.51], [0.0, 0.6, -1.2]])  # 0,29 ve 0,31 m üstte; 0,6 m yanda
    tree = o3d.geometry.KDTreeFlann(_cloud(cells))
    assert _nearest_in_band(tree, cells, here, 0.3)[0] == pytest.approx(0.29)
    assert _nearest_in_band(tree, cells, here, 0.2)[0] == pytest.approx(0.6)  # yalnız yandaki
    alone = cells[1:2]
    assert np.isinf(_nearest_in_band(o3d.geometry.KDTreeFlann(_cloud(alone)), alone, here, 0.3)[0])  # bandın dışında
    far = np.array([[submaps.BAND_REACH_M + 0.1, 0.0, -1.2]])
    assert np.isinf(_nearest_in_band(o3d.geometry.KDTreeFlann(_cloud(far)), far, here, 0.3)[0])
