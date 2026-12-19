"""Planlayıcı, 360 kipi (kasif.planner): haritanın kesiti, güvenli ve geçilebilir hücreler, kazanç, sonraki durak, yol,
süre koşulu, umutsuz hücreler. Harita yapaydır: iki oda, aralarında 2,4 m'lik bir geçiş; doğudaki oda bilinmiyor."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest

from kasif import planner
from kasif.mapping import FREE, OCCUPIED, UNKNOWN

ROOM = (4.0, 3.0)  # yarı boylar: doğu −4…4, kuzey −3…3
PARTITION = (-0.1, 0.1, -3.0, 0.6)  # doğu 0'da bölme duvarı; kuzeyde 0,6'dan 3'e geçiş (2,4 m)
HERE = (-2.5, -1.5, 0.0)


class World:
    """Yapay harita (doğu, kuzey, yukarı): duvarlar ve bölme dolu; known_east'ten doğusu ve pockets bilinmiyor."""

    def __init__(self, known_east: float = 0.0, pockets: tuple[tuple[float, float, float, float], ...] = ()) -> None:
        self.known_east, self.pockets = known_east, pockets

    def state(self, points: np.ndarray) -> np.ndarray:
        e, n = points[:, 0], points[:, 1]
        out = np.full(len(points), FREE, np.int8)
        out[e > self.known_east] = UNKNOWN
        for e0, e1, n0, n1 in self.pockets:
            out[(e >= e0) & (e <= e1) & (n >= n0) & (n <= n1)] = UNKNOWN
        out[_inside(e, n, PARTITION) | (np.abs(e) > ROOM[0]) | (np.abs(n) > ROOM[1])] = OCCUPIED
        return out

    def clearance(self, points: np.ndarray, shore: bool = True) -> np.ndarray:
        e, n = points[:, 0], points[:, 1]
        walls = np.minimum(ROOM[0] - np.abs(e), ROOM[1] - np.abs(n))
        de = np.maximum(np.maximum(PARTITION[0] - e, e - PARTITION[1]), 0.0)
        dn = np.maximum(np.maximum(PARTITION[2] - n, n - PARTITION[3]), 0.0)
        distance = np.minimum(walls, np.hypot(de, dn))
        return np.where(self.state(points) == FREE, distance, 0.0)


def _inside(e: np.ndarray, n: np.ndarray, box: tuple[float, float, float, float]) -> np.ndarray:
    return (e >= box[0]) & (e <= box[1]) & (n >= box[2]) & (n <= box[3])


def grid_of(world: World, here: tuple[float, float, float] = HERE) -> planner.Grid:
    return planner.survey(world.state, world.clearance, here)


def test_survey_reads_the_slice_on_a_fixed_lattice() -> None:
    world = World()
    grid = grid_of(world)
    assert grid.state[grid.cell_of((-2.0, 0.0))] == FREE
    assert grid.state[grid.cell_of((2.0, 0.0))] == UNKNOWN
    assert grid.state[grid.cell_of((0.0, -1.0))] == OCCUPIED  # bölme
    assert grid.walls[grid.cell_of((-2.0, -1.0))] == pytest.approx(1.9, abs=0.15)  # bölmeye 2 m (yarım hücre pay)
    assert grid.unseen[grid.cell_of((-2.0, 2.0))] == pytest.approx(2.0, abs=0.15)  # geçişten bilinmeyene
    moved = grid_of(world, (-2.43, -1.38, 0.0))  # başka bir yerden: aynı hücre aynı adı taşır
    point = (-1.0, 1.0)
    assert grid.key(grid.cell_of(point)) == moved.key(moved.cell_of(point))


def test_safe_cells_keep_away_from_walls_and_the_unknown() -> None:
    grid = grid_of(World())
    assert grid.safe[grid.cell_of((-2.0, -1.0))]
    assert not grid.safe[grid.cell_of((-3.5, 0.0))]  # batı duvarına 0,5 m
    assert not grid.safe[grid.cell_of((-0.6, -1.0))]  # bölmeye 0,5 m
    assert not grid.safe[grid.cell_of((-1.0, 2.6))]  # kuzey duvarına 0,4 m


def test_best_stop_looks_through_the_opening_within_the_time() -> None:
    """Burası tarandı: buradan görülüp bilinmeyen kalanlar umutsuz. En iyi durak geçişin önünde: doğudaki odanın çoğunu
    gösterir; yol geçilebilir hücrelerden, süresi yolun boyu ÷ hız."""
    grid = grid_of(World())
    here = grid.cell_of(HERE[:2])
    hopeless = planner.visible(grid, here)
    stop = planner.best_stop(grid, HERE[:2], HERE[:2], 900.0, hopeless=hopeless)
    assert stop is not None
    east, north, _ = stop.position
    assert -2.0 < east < 0.0
    assert north > 0.0  # geçişe doğru
    assert stop.gain_m2 > 5.0
    mask = planner.passable(grid, here)
    assert all(mask[grid.cell_of(point)] for point in stop.path[1:])
    length = sum(math.dist(a, b) for a, b in zip(stop.path, stop.path[1:], strict=False))
    assert stop.travel_s == pytest.approx(length / planner.SPEED_MPS, rel=0.15)  # hücre yolu kısaltılmış yoldan uzun
    tight = planner.best_stop(grid, HERE[:2], HERE[:2], planner.SCAN_S + planner.RESERVE_S, hopeless=hopeless)
    assert tight is None  # gidip tarayıp dönmeye süre yok


def test_hopeless_cells_bring_no_gain() -> None:
    grid = grid_of(World())
    everything = {grid.key((int(i), int(j))) for i, j in zip(*np.nonzero(grid.state == UNKNOWN), strict=True)}
    assert planner.best_stop(grid, HERE[:2], HERE[:2], 900.0, hopeless=everything) is None


def test_route_goes_through_the_opening() -> None:
    grid = grid_of(World(known_east=5.0), here=(0.0, 0.0, 0.0))  # iki oda da biliniyor
    path = planner.route(grid, (-2.5, -1.5), (2.5, -1.5))
    assert max(north for _, north in path) > 0.6  # bölmenin ucunu dolanır
    assert math.dist(path[-1], (2.5, -1.5)) < planner.CELL_M


def test_the_slice_reaches_a_far_home() -> None:
    """Başlangıç kesitin dışındaysa cell_of onu kenara kırpar: dönüş yolu kenarda biter, dönüşün süresi kenardan
    ölçülür. reach verilince kesit başlangıcı da kapsar, yol başlangıca varır (kesit burada 3 m: odada 8 m'yi aşan
    uzaklığın yerine)."""
    world = World(known_east=5.0)
    here, home = (2.5, -1.5, 0.0), (-2.5, -1.5)
    short = planner.survey(world.state, world.clearance, here, radius=3.0)
    assert math.dist(planner.route(short, here[:2], home)[-1], home) > 1.0
    grid = planner.survey(world.state, world.clearance, here, radius=3.0, reach=home)
    assert math.dist(grid.center(grid.cell_of(home)), home) < planner.CELL_M
    assert math.dist(planner.route(grid, here[:2], home)[-1], home) < planner.CELL_M


def test_route_ends_at_the_nearest_safe_place_when_the_goal_is_too_close_to_a_wall() -> None:
    """Hedef köşede, duvarlara 0,3 m (0,8 m kuralını tutmuyor): yol hedefe en yakın güvenli yerde biter, kurala
    uyarak. Başlangıca dönüşte görüldü: başlangıcın hücresi haritada kuralı tutmuyordu, dönüş yolu bulunamıyordu."""
    grid = grid_of(World())
    here, goal = (-2.5, -1.5), (-3.7, -2.7)
    path = planner.route(grid, here, goal)
    end = grid.cell_of(path[-1])
    assert grid.walls[end] >= planner.CLEARANCE_M
    assert math.dist(path[-1], goal) < math.dist(here, goal)
    assert math.dist(path[-1], goal) < 1.0  # iki duvara da kuralı tutan en yakın hücre: (−3,0; −2,0), ~0,99 m


def test_the_drone_can_leave_a_pocket_next_to_it() -> None:
    """Drone'un yanı başında görülmemiş küçük bir cep: güvenli değil, ama drone oradan çıkabilir (ESCAPE_M)."""
    world = World(pockets=((-2.75, -2.55, -1.6, -1.4),))
    grid = grid_of(world)
    here = grid.cell_of(HERE[:2])
    assert not grid.safe[here]
    mask = planner.passable(grid, here)
    assert mask.sum() > grid.safe.sum()
    dist, _ = planner.distances(grid, here, mask)
    assert np.isfinite(dist[grid.cell_of((-2.0, 0.0))])
    stuck, _ = planner.distances(grid, here, grid.safe)
    assert np.isinf(stuck[grid.cell_of((-2.0, 0.0))])


def tour_cost(costs: np.ndarray, order: list[int]) -> float:
    return float(sum(costs[a, b] for a, b in itertools.pairwise([0, *order])))


def test_frontier_clusters_line_the_opening() -> None:
    """Sınır: umutsuz olmayan bilinmeyene komşu boş hücreler; geçişin önünde. Bölme duvarı sınır değil (arkası dolu)."""
    grid = grid_of(World())
    clusters = planner.frontier_clusters(grid)
    assert clusters
    for cluster in clusters:
        points = [grid.center(cell) for cell in cluster]
        assert max(east for east, _ in points) <= 0.05  # bilinen yanda
        assert min(north for _, north in points) >= 0.6  # geçişin önünde
    everything = {grid.key((int(i), int(j))) for i, j in zip(*np.nonzero(grid.state == UNKNOWN), strict=True)}
    assert planner.frontier_clusters(grid, everything) == []


def test_wide_clusters_are_split() -> None:
    line = np.array([(0, j) for j in range(20)])  # 20 hücre: 3,8 m
    parts = planner._split(line, planner.CELL_M)
    assert len(parts) == 2
    assert sorted(cell for part in parts for cell in part) == [(0, j) for j in range(20)]
    assert planner._split(line[:8], planner.CELL_M) == [[(0, j) for j in range(8)]]


def test_tour_is_exact_for_few_nodes_and_good_for_many() -> None:
    rng = np.random.default_rng(3)
    points = rng.uniform(0.0, 10.0, size=(8, 2))
    costs = np.linalg.norm(points[:, None] - points[None], axis=-1)
    order = planner._tour(costs)
    assert sorted(order) == list(range(1, 8))
    best = min(tour_cost(costs, list(p)) for p in itertools.permutations(range(1, 8)))
    assert tour_cost(costs, order) == pytest.approx(best)
    line = np.abs(np.arange(12.0)[:, None] - np.arange(12.0)[None])  # 12 düğüm bir doğruda: sezgisel yol
    assert planner._tour(line) == list(range(1, 12))


def test_next_look_faces_the_unknown_room_within_the_time() -> None:
    grid = grid_of(World())
    look = planner.next_look(grid, HERE[:2], HERE[:2], 0.0, 900.0)
    assert look is not None
    assert look.position[0] < 0.0  # bilinen yanda
    assert 45.0 <= look.heading <= 135.0  # doğuya, bilinmeyen odaya bakar
    assert look.clusters >= 1
    assert look.gain_m2 >= planner.MIN_GAIN_M2
    mask = planner.passable(grid, grid.cell_of(HERE[:2]))
    assert all(mask[grid.cell_of(point)] for point in look.path[1:])
    assert planner.next_look(grid, HERE[:2], HERE[:2], 0.0, planner.LOOK_S + planner.RESERVE_S) is None
    everything = {grid.key((int(i), int(j))) for i, j in zip(*np.nonzero(grid.state == UNKNOWN), strict=True)}
    assert planner.next_look(grid, HERE[:2], HERE[:2], 0.0, 900.0, everything) is None


def test_detail_tour_visits_holes_and_walls_seen_only_from_afar() -> None:
    """Yüzey turu: kesiti tamamen bilinen iki odada, zemini görülmemiş bir yer (delik) ve yalnız 5 m'den görülmüş batı
    duvarı eksiktir. Her bakış eksiğe 1–3 m'den; yakından görülünce eksik kapanır ve tur biter."""
    world, floor, hole = World(known_east=5.0), -1.2, (2.0, 3.0, 1.0, 2.0)
    left = {"delik", "duvar"}

    def state(points: np.ndarray) -> np.ndarray:
        out = world.state(points)
        ground = (points[:, 2] <= floor + 0.04) & (out == FREE)
        missing = _inside(points[:, 0], points[:, 1], hole) & ("delik" in left)
        out[ground] = np.where(missing[ground], UNKNOWN, OCCUPIED)
        return out

    def closest(points: np.ndarray) -> np.ndarray:
        return np.where((points[:, 0] < -ROOM[0]) & ("duvar" in left), 5.0, 1.5)

    queries = (state, world.clearance, closest)
    grid = grid_of(world)
    weak = planner.weak_cells(grid, state, closest, floor)
    assert weak[grid.cell_of((2.5, 1.5))]  # delik
    assert weak[grid.cell_of((-4.2, 0.0))]  # uzaktan görülmüş duvar
    assert not weak[grid.cell_of((-2.0, 0.0))]
    assert not weak[grid.cell_of((0.0, 3.2))]  # yakından görülmüş duvar
    here, seen = HERE, []
    for _ in range(8):
        found = planner.next_detail(queries, here, HERE[:2], floor, 0.0, 900.0)
        if found is None:
            break
        look, cells = found
        here = look.position
        assert cells
        target = "delik" if here[0] > 0.0 or 45.0 < look.heading < 135.0 else "duvar"
        place = (2.5, 1.5) if target == "delik" else (-4.1, here[1])
        assert math.dist(here[:2], place) <= planner.VIEW_MAX_M + 0.5
        seen.append(target)
        left.discard(target)
    assert left == set()
    assert len(seen) == 2
    left |= {"delik", "duvar"}
    everything = {grid.key((int(i), int(j))) for i, j in np.argwhere(weak)}
    assert planner.next_detail(queries, HERE, HERE[:2], floor, 0.0, 900.0, tried=everything) is None  # bakılmış
    assert planner.next_detail(queries, HERE, HERE[:2], floor, 0.0, planner.RESERVE_S) is None  # süre yok


def test_best_stop_does_not_scan_the_same_place_again() -> None:
    grid = grid_of(World())
    first = planner.best_stop(grid, HERE[:2], HERE[:2], 900.0)
    assert first is not None
    again = planner.best_stop(grid, HERE[:2], HERE[:2], 900.0, visited=(first.position[:2],))
    assert again is not None
    assert math.dist(again.position[:2], first.position[:2]) >= planner.REVISIT_M


def test_refine_picks_the_cheaper_chain() -> None:
    """İlk kümenin iki bakışı: biri yakın ama ikinci kümeden uzak, öbürü biraz uzak ama ikinciye yakın; tek kümede
    yakın olan, iki kümede zincirin toplamı ucuz olan seçilir."""
    grid = grid_of(World(known_east=5.0), here=(0.0, 0.0, 0.0))
    start = planner.View(grid.cell_of((-3.0, 0.0)), 0.0, 0.0, 0.0)
    mask = planner.passable(grid, start.cell)
    near = planner.View(grid.cell_of((-3.0, -1.0)), 0.0, 0.0, 5.0)
    toward = planner.View(grid.cell_of((-2.0, 1.0)), 0.0, 0.0, 5.0)
    second = planner.View(grid.cell_of((-1.0, 2.0)), 0.0, 0.0, 5.0)
    assert planner._refine(grid, mask, start, [[near, toward]], planner.SPEED_MPS) == near
    assert planner._refine(grid, mask, start, [[near, toward], [second]], planner.SPEED_MPS) == toward
