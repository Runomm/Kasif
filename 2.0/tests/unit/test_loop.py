"""Döngü kapama (kasif.loop): yörünge bir tur dönüp başa gelince döngü bulunur, doğrulanır ve zincirin biriken
dönme kayması düzelir; aday kuralları (yaş, bakış, zayıf ve köprü karesi); Nested'in yanlış göreli pozu derinlik
tutarlılığından geçemez; çapalar grafiğe girer. Motor: sahte (kusursuz derinlik); her pencerede yeni karenin pozu
biraz döndürülür (yerel hata, zincirde birikir)."""

import dataclasses
import itertools
import math

import numpy as np
import pytest

from kasif import chain, graph, loop
from kasif.engine import Floats, Result, Window
from kasif.fake_engine import FakeEngine, Orbit

IMAGE = np.zeros((48, 64, 3), np.uint8)
SECONDS = 3.0  # kareler arası süre: 24 karelik tur 72 s (döngünün yaşı yeter)
TURN = graph.exp_so3(np.array([0.0, math.radians(0.5), 0.0]))  # pencere başına 0,5° (kameranın dikey ekseni çevresinde)


@dataclasses.dataclass
class Drifting:
    """Sahte motor; her pencerenin son karesi TURN kadar dönük (zincir her adımda 0,5° kayar). wrong: uzak iki karenin
    penceresinde (döngü doğrulaması) ikinci kare 1 m kaydırılır (Nested'in yanlış göreli pozu)."""

    orbit: Orbit = dataclasses.field(default_factory=Orbit)
    wrong: bool = False
    runs: int = 0

    def run(self, window: Window) -> Result:
        self.runs += 1
        result = FakeEngine(self.orbit).run(window)
        poses = result.poses.copy()
        poses[-1][:3, :3] = poses[-1][:3, :3] @ TURN
        if self.wrong and abs(window.ids[-1] - window.ids[0]) > 10:
            poses[-1][:3, 3] += [1.0, 0.0, 0.0]
        return dataclasses.replace(result, poses=poses)

    def close(self) -> None:
        pass


def clues(orbit: Orbit, i: int) -> chain.Clues:
    return chain.Clues(orbit(i)[:3, :3], orbit(i)[:3, 3] - orbit(0)[:3, 3])


def truth(orbit: Orbit, i: int) -> Floats:
    """Gerçek poz, grafiğin dünyasında (ilk kamera başlangıç, yönler odanın)."""
    pose = orbit(i).copy()
    pose[:3, 3] -= orbit(0)[:3, 3]
    return pose


def fly(
    count: int, engine: Drifting, settings: loop.Settings | None = None, weak: set[int] = frozenset()
) -> loop.Loops:
    orbit = engine.orbit
    links = chain.Chain(engine)
    loops = loop.Loops(engine, settings=settings or loop.Settings())
    for i in range(count):
        placement = links.add(i, IMAGE, clues(orbit, i), weak=i in weak)
        loops.add(placement, IMAGE, clues(orbit, i), i * SECONDS, weak=i in weak)
    return loops


def turn_error(loops: loop.Loops, orbit: Orbit, i: int) -> float:
    return math.degrees(np.linalg.norm(graph.log_so3(truth(orbit, i)[:3, :3].T @ loops.poses[i][:3, :3])))


def test_loop_after_one_turn_removes_the_drift() -> None:
    """Bir turun sonunda (24 kare, 15°'de bir) yörünge başa gelir: döngü bulunur, doğrulanır (derinlik, yön, kayma) ve
    grafik çözülür. Zincirin ~7°'lik dönme kaymasının çoğu gider (döngünün payı bilgilerin oranında; kalan ~2°)."""
    drifting = Drifting()
    before = fly(25, drifting, loop.Settings(search=False))
    loops = fly(28, Drifting())
    accepted = [e for e in loops.events if e.verdict == "kabul"]
    assert accepted
    first = accepted[0]
    assert first.new >= 21
    assert first.old <= 3
    assert first.agreement > loop.AGREE_SHARE
    assert first.turn_deg < 1.0
    assert turn_error(before, drifting.orbit, first.new) > 5
    assert turn_error(loops, drifting.orbit, first.new) < 0.4 * turn_error(before, drifting.orbit, first.new)
    assert loops.solutions[0].moved_m > 0.0
    assert [e.kind for e in loops.graph.edges].count(graph.LOOP) == len(accepted)


def test_candidates_need_age_and_a_close_view() -> None:
    """Yeterince eski olmayan kare aday olmaz (yaş 100 s'de döngü yok); döngüden sonra LOOP_GAP kare aranmaz."""
    assert fly(28, Drifting(), loop.Settings(age_s=100.0)).events == []
    loops = fly(28, Drifting())
    news = [e.new for e in loops.events if e.verdict == "kabul"]
    assert all(b - a >= loop.LOOP_GAP for a, b in itertools.pairwise(news))


def test_turn_limit_is_a_setting() -> None:
    """Yön denetiminin sınırı ayarlanabilir: 0,1°'de (pencerenin 0,5°'lik hatası aşar) döngüler "yön"le reddedilir."""
    strict = fly(28, Drifting(), loop.Settings(turn_deg=0.1))
    assert strict.events
    assert {e.verdict for e in strict.events} == {"yön"}


def test_weak_frames_are_not_candidates() -> None:
    """Zayıf kare ne aday ne sorgu olur: başta zayıf olan kareler varken döngü onlara kurulmaz."""
    loops = fly(26, Drifting(), weak={0, 1, 24})
    assert all(e.old not in (0, 1) and e.new != 24 for e in loops.events)


def test_wrong_relative_pose_fails_the_depth_check() -> None:
    """Nested yanlış göreli poz verirse (1 m kaymış) hiçbir döngü kabul edilmez: çoğu derinlik tutarlılığında, kalanı
    kayma sınırında ya da grafikte (GNC) atılır. Düz bir duvara paralel kayma derinliği bozmaz: o yüzden üç kat.
    Doğrulama kapalıyken birbirini tutan iki yanlış döngü GNC'yi de geçer, yol 0,5 m kayar (Map2SLAM'in ölçümündeki
    gibi: doğrulamasız döngü kapama, hiç kapamamaktan kötü)."""
    loops = fly(28, Drifting(wrong=True))
    verdicts = [e.verdict for e in loops.events]
    assert "derinlik" in verdicts
    assert "kabul" not in verdicts
    assert all(e.weight == 0.0 for e in loops.graph.edges if e.kind == graph.LOOP)
    unchecked = fly(28, Drifting(wrong=True), loop.Settings(verify=False))
    assert [e for e in unchecked.graph.edges if e.kind == graph.LOOP and e.weight > 0]
    assert np.linalg.norm(unchecked.poses[22][:3, 3] - truth(Orbit(), 22)[:3, 3]) > 0.3
    assert np.linalg.norm(loops.poses[22][:3, 3] - truth(Orbit(), 22)[:3, 3]) < 0.1


def test_agreement_share_of_identical_views_is_full() -> None:
    """Aynı karenin iki kopyası: derinlikler bire bir tutar."""
    orbit = Orbit()
    result = FakeEngine(orbit).run(Window([IMAGE, IMAGE], [3, 3]))
    assert loop.agreement_share(result) == pytest.approx(1.0)


def test_anchors_enter_the_graph() -> None:
    """Yukarı bilinince: ToF zemini ölçtüyse yükseklik çapası (ToF + algılayıcının uzaklığı); yön ve eğim çapası
    ayarla."""
    orbit = Orbit()
    links = chain.Chain(Drifting())
    settings = loop.Settings(height=True, yaw=True, tilt=True)
    loops = loop.Loops(Drifting(), up=np.array([0.0, 0.0, 1.0]), settings=settings)
    for i in range(3):
        placement = dataclasses.replace(links.add(i, IMAGE, clues(orbit, i)), floor=i != 1)
        seen = dataclasses.replace(clues(orbit, i), tof=1.4)
        loops.add(placement, IMAGE, seen, i * SECONDS)
    assert [h.node for h in loops.graph.heights] == [0, 2]
    assert loops.graph.heights[0].value == pytest.approx(1.4 + 0.023)
    assert len(loops.graph.attitudes) == 3
    assert loops.graph.attitudes[0].yaw_sigma is not None


@pytest.mark.parametrize(
    ("segment", "seconds", "candidate"),
    [
        (1, 15.0, False),  # aynı parça, 5 s önce: yaş kuralına takılır
        (1, -10.0, True),  # aynı parça, tam 30 s önce: sınırda aday
        (1, -20.0, True),  # aynı parça, 40 s önce
        (0, 15.0, True),  # kopan zincirin öbür parçası, 5 s önce: beklemeden aday
        (0, -20.0, True),  # öbür parça, 40 s önce
    ],
)
def test_age_applies_only_within_a_segment(segment: int, seconds: float, candidate: bool) -> None:
    """Yaş kuralı (LOOP_AGE_S) yalnız aynı zincir parçasındaki adaylara: kopan zincirin öbür parçasındaki kare
    beklemeden aday olur (sahibinin kararı, 2026-12-14). Yeni kare 20 s'de, 1. parçada."""
    loops = loop.Loops(FakeEngine(Orbit()))
    seen = chain.Clues(np.eye(3))

    def node(index: int, part: int, at: float, mark: list[float]) -> loop._Node:
        loops._nodes[index] = loop._Node(
            index, at, np.eye(4), None, seen, 0.0, part, image=IMAGE, fingerprint=np.array(mark, np.float32)
        )
        return loops._nodes[index]

    node(0, segment, seconds, [1.0, 0.0, 0.0])  # aday: yeni kareye benziyor
    node(1, 2, -50.0, [0.0, 0.0, 1.0])  # benzemeyen eski bir kare
    new = node(2, 1, 20.0, [1.0, 0.0, 0.0])
    assert [old.id for old, _ in loops._candidates(new)] == ([0] if candidate else [])


def test_a_broken_chain_rejoins_through_a_young_loop() -> None:
    """Canlı motorda (parça köprüsü yok) zincir bir sıçramada kopar; drone geri döner. Kopan parçanın kareleri 30 s'den
    yeni olsa da döngü adayıdır: yeni parça hemen eski haritaya bağlanır (sahibinin kararı, 2026-12-14). Aynı parçanın
    yeni kareleri aday olmaz."""
    orbit = Orbit()
    views = [0, 1, 2, 3, 4, 5, 10, 11, 10, 9, 8, 7, 6, 5]  # 5'ten 10'a ~70°'lik sıçrama, sonra 15°'lik adımlarla geri

    def pose(k: int) -> Floats:
        return orbit(views[k])

    engine = FakeEngine(pose)
    links = chain.Chain(engine)
    loops = loop.Loops(engine, settings=loop.Settings(bridge=False))
    segments = []
    for k in range(len(views)):
        seen = chain.Clues(pose(k)[:3, :3], pose(k)[:3, 3] - pose(0)[:3, 3])
        placement = links.add(k, IMAGE, seen)
        loops.add(placement, IMAGE, seen, k * SECONDS)
        segments.append(placement.segment)
        if k == 7:
            assert 7 not in loops.poses  # kopan parça henüz haritada değil
    assert segments[6] == segments[5] + 1  # sıçramada zincir koptu
    assert segments[-1] == segments[6]  # geri dönüş aynı yeni parçada
    accepted = [e for e in loops.events if e.verdict == "kabul"]
    assert accepted
    first = accepted[0]
    assert segments[first.old] == segments[0]
    assert segments[first.new] == segments[6]
    assert (first.new - first.old) * SECONDS < loop.LOOP_AGE_S  # 30 s'den yeni aday
    assert all(segments[e.old] != segments[e.new] for e in loops.events)  # aynı parçanın yeni kareleri denenmedi
    assert all(k in loops.poses for k in range(len(views)))  # yeni parça haritaya bağlandı
    for k in range(len(views)):
        truth = pose(k).copy()
        truth[:3, 3] -= pose(0)[:3, 3]
        assert np.linalg.norm(loops.poses[k][:3, 3] - truth[:3, 3]) < 0.05


def test_segment_bridge_only_in_the_replay_engine() -> None:
    """Zincir kopunca yeni parça (çapasız ilk kare) kayıt motorunda telemetri köprüsüyle eski parçaya bağlanır ve
    bilinir; canlı motorda (bridge kapalı) bir döngü bağlayana kadar bağlı değildir, haritaya girmez (sahibinin kararı,
    2026-12-13)."""
    moved = np.eye(4)
    moved[:3, 3] = [1.0, 0.0, 0.0]
    seen = chain.Clues(np.eye(3))
    for bridge in (True, False):
        loops = loop.Loops(FakeEngine(Orbit()), settings=loop.Settings(search=False, bridge=bridge))
        for frame, segment, joined in ((0, 0, np.eye(4)), (1, 1, moved)):
            placement = chain.Placement(
                id=frame,
                pose=np.eye(4),
                segment=segment,
                anchors=[],
                spread_m=math.nan,
                spread_deg=math.nan,
                turn_deg=math.nan,
                climb_m=math.nan,
                problems=[],
                verdict="yeni parça",
                blamed=None,
                joined=joined,
                result=None,
            )
            loops.add(placement, IMAGE, seen, frame * SECONDS)
        assert 0 in loops.poses
        assert (1 in loops.poses) is bridge


@pytest.mark.parametrize("linked", [True, False])
def test_a_big_jump_must_fit_the_map(linked: bool) -> None:
    """Yarım metreden çok taşıyan döngü çevredeki eski karelere sorulur: birbirinin eşi iki yeri iki kare ayırt edemez.
    Yeri doğru karede 1,5 m yana taşıyan döngü tutmaz; yeri gerçekten 1,5 m kaymış karede doğru döngü tutar. Kopmuş
    parçanın karesinin şimdiki yeri telemetriden: bağlı son kareden beri yer değişimi."""
    loops = fly(28, Drifting(), loop.Settings(search=False))
    orbit, new, old = Orbit(), 27, 3
    for i in loops.graph.poses:
        loops.graph.poses[i] = truth(orbit, i)
    if not linked:
        loops.graph.edges = [e for e in loops.graph.edges if new not in (e.a, e.b)]
    node, seen = loops._nodes[new], loops._nodes[old]
    right = np.linalg.inv(truth(orbit, old)) @ truth(orbit, new)
    wrong = right.copy()
    wrong[:3, 3] += [1.5, 0.0, 0.0]
    assert loops._fit(node, truth(orbit, new), seen) > 0.9
    assert loops._believed(node) == pytest.approx(truth(orbit, new), abs=1e-6)
    assert not loops._settles(seen, node, wrong)
    shifted = truth(orbit, old) @ wrong  # kare gerçekten kaymış
    if linked:
        loops.graph.poses[new] = shifted
    else:
        moved = node.clues.moved + shifted[:3, 3] - truth(orbit, new)[:3, 3]
        node.clues = dataclasses.replace(node.clues, moved=moved)
    assert loops._settles(seen, node, right)
