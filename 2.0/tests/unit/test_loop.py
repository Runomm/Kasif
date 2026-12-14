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


def test_age_applies_only_within_a_segment() -> None:
    """Kopan zincirin öbür parçasındaki kare 30 s beklemeden aday olur; aynı parçadaki yeni kare olmaz (sahibinin
    kararı, 2026-12-14)."""
    loops = loop.Loops(FakeEngine(Orbit()))
    seen = chain.Clues(np.eye(3))

    def node(index: int, segment: int, seconds: float, mark: list[float]) -> loop._Node:
        loops._nodes[index] = loop._Node(
            index, seconds, np.eye(4), None, seen, 0.0, segment, image=IMAGE, fingerprint=np.array(mark, np.float32)
        )
        return loops._nodes[index]

    node(0, 0, 0.0, [1.0, 0.0, 0.0])  # öbür parça, 20 s önce
    node(1, 1, 15.0, [0.9, 0.1, 0.0])  # aynı parça, 5 s önce: yaş kuralına takılır
    node(2, 0, 10.0, [0.0, 0.0, 1.0])  # benzemiyor
    new = node(3, 1, 20.0, [1.0, 0.0, 0.0])
    assert [old.id for old, _ in loops._candidates(new)] == [0]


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
