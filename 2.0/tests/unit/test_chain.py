"""Pencere zinciri (kasif.chain): sıçrama kuralı, çapalardan yer bulma, parçalar, zayıf kare, sağlamlık denetimleri
(ortak kare, yön, birini çıkar) ve parça köprüsü. Motor sahte (kasif.fake_engine): pozları kesin bildiği için zincir
gerçek yolu kesin bulmalı; "yalancı" motor belirli bir karede bilerek yanlış poz verir."""

import math

import numpy as np
import pytest

from kasif import chain
from kasif.engine import Result, Window
from kasif.evaluation import camera_rotation
from kasif.fake_engine import FakeEngine, Orbit
from kasif.selector import Keyframe
from kasif.source import Frame

IMAGE = np.zeros((48, 64, 3), np.uint8)


def view(degrees: float) -> np.ndarray:
    """Yatay düzlemde degrees yönüne bakış (birim vektör)."""
    a = np.radians(degrees)
    return np.array([np.cos(a), np.sin(a), 0.0])


def turn_z(degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])


def clues(orbit: Orbit, index: int, telemetry: bool = True) -> chain.Clues:
    """Kusursuz telemetri: gimbal gerçek yön, yer değişimi gerçek yoldan."""
    pose = orbit(index)
    return chain.Clues(pose[:3, :3], pose[:3, 3] - orbit(0)[:3, 3] if telemetry else None)


class Liar:
    """Sahte motor; bad kimlikli kare pencerenin en yeni karesiyken (yeri bulunurken) onu bozar: turn derece döndürür,
    shift metre kaydırır (penceredeki pozunda, axis ekseni boyunca). only_triple: yalnız üç karelik pencerede (iki
    karelikte doğru)."""

    def __init__(
        self,
        orbit: Orbit,
        bad: int | set[int],
        turn: float = 0.0,
        shift: float = 0.0,
        only_triple: bool = False,
        axis: int = 0,
    ):
        self.engine = FakeEngine(orbit)
        self.bad = bad if isinstance(bad, set) else {bad}
        self.turn, self.shift, self.only_triple, self.axis = turn, shift, only_triple, axis
        self.windows: list[list[int]] = []

    def run(self, window: Window) -> Result:
        self.windows.append(list(window.ids))
        result = self.engine.run(window)
        if window.ids[-1] in self.bad and (len(window.ids) == 3 or not self.only_triple):
            poses = result.poses.copy()
            poses[-1, :3, :3] = turn_z(self.turn) @ poses[-1, :3, :3]
            poses[-1, self.axis, 3] += self.shift  # pencerenin bir ekseni boyunca (0: x, sağ; 1: y, aşağı)
            return Result(**{**result.__dict__, "poses": poses})
        return result

    def close(self) -> None:
        self.engine.close()


def build(orbit: Orbit, count: int, engine: Liar) -> tuple[list[chain.Placement], chain.Chain]:
    links = chain.Chain(engine)
    return [links.add(i, IMAGE, clues(orbit, i)) for i in range(count)], links


def test_choose_follows_the_jump_rule() -> None:
    """Çapalar yeni kareye ve birbirine 45°'den yakın olanlardan; en yeni ikili önce; ikili yoksa en yeni aday; aday
    yoksa yeni parça."""
    recent = [(view(0), 0), (view(15), 0), (view(30), 0)]
    assert chain.choose(recent, view(20)) == [1, 2]
    assert chain.choose(recent, view(100)) == []
    spread = [(view(-40), 0), (view(40), 0), (view(100), 0)]
    assert chain.choose(spread, view(0)) == [1]  # iki aday var ama birbirine 80°: yalnız en yenisi
    assert chain.choose(spread, view(70)) == [2]  # adaylar 40° ve 100°: birbirine 60°
    assert chain.choose([(view(0), 0), (view(60), 0), (view(10), 0)], view(30)) == [0, 2]  # (1, 2) 50° ayrık
    assert chain.choose([(view(0), 0), (view(10), 0)], view(46)) == [1]  # 0'ın bakışı 46°: aday değil
    assert chain.choose([(view(0), 0)], view(10)) == [0]
    assert chain.choose([], view(0)) == []


def test_choose_keeps_anchors_in_one_segment() -> None:
    """Adaylar başka parçalardan gelirse en yeni adayın parçası seçilir: iki parça Nested'le bağlanmaz."""
    recent = [(view(0), 0), (view(10), 0), (view(20), 1)]
    assert chain.choose(recent, view(15)) == [2]


def test_chain_finds_the_true_path() -> None:
    """Sahte motorun pozları kesin: zincir her kareyi ilk kareye göre gerçek yerine koyar; iki çapanın kestirimi aynı,
    denetimler tutuyor."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=-1)
    placements, links = build(orbit, 8, engine)
    assert engine.windows[:3] == [[0, 1], [0, 1, 2], [1, 2, 3]]  # en yeni ikili
    first = np.linalg.inv(orbit(0))
    for p in placements:
        np.testing.assert_allclose(p.pose, first @ orbit(p.id), atol=1e-9)
        assert p.joined is not None
        np.testing.assert_allclose(p.joined, p.pose, atol=1e-12)  # tek parça: ilk parçanın koordinatı aynı
        assert p.segment == 0
    assert placements[0].verdict == "yeni parça"
    assert placements[0].result is None
    assert placements[1].anchors == [0]
    assert math.isnan(placements[1].spread_m)
    assert placements[5].anchors == [3, 4]
    assert placements[5].spread_m == pytest.approx(0.0, abs=1e-9)
    assert placements[5].turn_deg == pytest.approx(0.0, abs=1e-6)
    assert all(p.verdict == "güvenilir" and not p.problems for p in placements[1:])
    assert placements[5].result is not None
    assert placements[5].result.ids == [3, 4, 5]
    assert links.segments == 1


def test_jump_starts_a_new_segment_bridged_by_telemetry() -> None:
    """Her adımda bakış 60° dönerse hiçbir kare çapa olamaz: her kare yeni bir parçanın ilk karesi, motor çalışmaz.
    Kusursuz telemetriyle köprü her kareyi ilk parçanın koordinatında gerçek yerine koyar."""
    orbit = Orbit(step_deg=60.0)
    engine = Liar(orbit, bad=-1)
    placements, links = build(orbit, 4, engine)
    assert [p.segment for p in placements] == [0, 1, 2, 3]
    assert [p.verdict for p in placements] == ["yeni parça"] * 4
    assert engine.windows == []
    first = np.linalg.inv(orbit(0))
    for p in placements:
        np.testing.assert_allclose(p.pose, np.eye(4))
        assert p.joined is not None
        np.testing.assert_allclose(p.joined, first @ orbit(p.id), atol=1e-9)
    assert links.segments == 4


def test_bridge_needs_telemetry() -> None:
    """Yer değişimi bilinmeyen yeni parça bağlanamaz; sonraki parçalar da bağlanamaz."""
    orbit = Orbit(step_deg=60.0)
    links = chain.Chain(FakeEngine(orbit))
    first = links.add(0, IMAGE, clues(orbit, 0))
    second = links.add(1, IMAGE, clues(orbit, 1, telemetry=False))
    third = links.add(2, IMAGE, clues(orbit, 2))
    assert first.joined is not None
    assert second.joined is None
    assert third.joined is None


def test_weak_frame_is_placed_but_never_an_anchor() -> None:
    """Zayıf kare yerini bulur, ama sonraki karelere çapa olmaz (karar 0011)."""
    orbit = Orbit(step_deg=10.0)
    links = chain.Chain(FakeEngine(orbit))
    links.add(0, IMAGE, clues(orbit, 0))
    weak = links.add(1, IMAGE, clues(orbit, 1), weak=True)
    after = links.add(2, IMAGE, clues(orbit, 2))
    assert weak.anchors == [0]
    assert after.anchors == [0]
    np.testing.assert_allclose(after.pose, np.linalg.inv(orbit(0)) @ orbit(2), atol=1e-9)


def test_wrong_turn_makes_the_new_frame_suspect() -> None:
    """Nested yeni kareyi 10° yanlış döndürürse (her pencerede) yön tutmaz; birini çıkar düzeltemez: kare şüpheli,
    sonraki karelere çapa olmaz."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=4, turn=10.0)
    placements, _ = build(orbit, 7, engine)
    bad = placements[4]
    assert bad.problems == ["yön"]
    assert bad.turn_deg == pytest.approx(10.0, abs=0.5)
    assert bad.verdict == "şüpheli"
    assert [2, 3] in engine.windows  # birini çıkar: çapalar kendi başına
    assert [2, 4] in engine.windows  # yeni kare her çapayla ayrı
    assert [3, 4] in engine.windows
    assert placements[5].anchors == [2, 3]  # şüpheli kare çapa değil
    assert placements[6].anchors == [3, 5]


def test_bad_triple_window_is_remeasured() -> None:
    """Üçlü pencere yeni kareyi 0,3 m kaydırıyorsa ama ikili pencereler doğruysa yer yeniden ölçülür: iki çapayla ayrı
    ölçümlerin ortalaması gerçek yer."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=4, shift=0.3, turn=8.0, only_triple=True)
    placements, _ = build(orbit, 6, engine)
    bad = placements[4]
    assert "yön" in bad.problems
    assert bad.verdict == "yeniden ölçüldü"
    assert bad.blamed is None
    np.testing.assert_allclose(bad.pose, np.linalg.inv(orbit(0)) @ orbit(4), atol=1e-9)
    assert placements[5].anchors == [3, 4]


def test_misplaced_anchor_is_blamed() -> None:
    """Bir karenin yeri yalnız kaydırılarak bozulursa (yön doğru) kendi penceresinde denetimler görmez. Çapa olunca
    ortak kare tutmaz; çapaların kendi başına ölçümü zinciri tutmadığı için en yeni çapa suçlanır, çapalığı biter;
    yeni kare eski çapayla doğru yerine konur."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=3, shift=0.5, only_triple=True)
    placements, _ = build(orbit, 6, engine)
    assert placements[3].verdict == "güvenilir"  # kendi penceresinde yakalanmadı
    after = placements[4]
    assert after.problems == ["ortak kare"]
    assert after.spread_m == pytest.approx(0.5, abs=0.05)
    assert after.blamed == 3
    assert after.verdict == "yeniden ölçüldü"
    np.testing.assert_allclose(after.pose, np.linalg.inv(orbit(0)) @ orbit(4), atol=1e-9)
    assert placements[5].anchors == [2, 4]  # 3 artık çapa değil


def test_single_anchor_with_wrong_turn_is_suspect() -> None:
    """Tek çapalı pencerede çıkarılacak kare yok: yön tutmazsa yeni kare doğrudan şüpheli."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=1, turn=10.0)
    placements, _ = build(orbit, 2, engine)
    assert placements[1].problems == ["yön"]
    assert placements[1].verdict == "şüpheli"
    assert engine.windows == [[0, 1]]


def test_locate_averages_the_anchors_and_reports_their_spread() -> None:
    """Pencere çapaların göreli yerini zincirden 0,2 m farklı bulursa iki kestirim 0,2 m ayrılır; sonuç ortalaması."""
    first, second = np.eye(4), np.eye(4)
    second[:3, 3] = [1.0, 0.0, 0.0]
    window = np.stack([np.eye(4), np.eye(4), np.eye(4)])
    window[1, :3, 3] = [0.8, 0.0, 0.0]  # pencerede ikinci çapa 0,8 m'de (zincirde 1 m)
    window[2, :3, 3] = [1.0, 0.5, 0.0]
    pose, spread_m, spread_deg = chain.locate([first, second], window)
    np.testing.assert_allclose(pose[:3, 3], [1.1, 0.5, 0.0])
    np.testing.assert_allclose(pose[:3, :3], np.eye(3), atol=1e-12)
    assert spread_m == pytest.approx(0.2)
    assert spread_deg == pytest.approx(0.0, abs=1e-6)
    alone, nothing, _ = chain.locate([second], window[1:])
    np.testing.assert_allclose(alone[:3, 3], [1.2, 0.5, 0.0])
    assert math.isnan(nothing)


def test_nearest_rotation_is_a_rotation() -> None:
    middle = chain.nearest_rotation(np.eye(3) + turn_z(30.0))  # 0° ile 30°'nin ortası: 15°
    assert np.linalg.det(middle) == pytest.approx(1.0)
    np.testing.assert_allclose(middle, turn_z(15.0), atol=1e-12)


def test_clues_come_from_the_keyframe() -> None:
    """Anahtar karenin gimbal açıları kameranın yönü olur; kaba yer değişimi olduğu gibi geçer."""
    frame = Frame(7, 100.0, False, True, None, None, (0.0, -30.0, 90.0))
    keyframe = Keyframe(frame, np.array([0.0, 1.0, 0.0]), 5.0, 10.0, False, 15.0, "bakış", np.array([1.0, 2.0, -0.5]))
    found = chain.clues(keyframe)
    np.testing.assert_allclose(found.attitude, camera_rotation(-30.0, 90.0))
    assert found.moved is not None
    np.testing.assert_allclose(found.moved, [1.0, 2.0, -0.5])


UP = np.array([0.0, 0.0, 1.0])  # sahte odanın yukarısı


def heights(orbit: Orbit, index: int, altitude: float = 0.0, tof: float = 0.0) -> chain.Clues:
    """Yörüngenin yüksekliği sabit: barometre ve ToF onu söyler; altitude, tof eklenir (ToF eşyanın üstünde sıçrar)."""
    pose = orbit(index)
    height = float(pose[2, 3])
    return chain.Clues(pose[:3, :3], None, height + altitude, height + tof)


def test_wrong_climb_is_caught_by_the_witnesses() -> None:
    """Üçlü pencere yeni kareyi 0,5 m aşağı koyarsa (kameranın y'si ~aşağı) barometre ve ToF tutmaz: dikey; ikili
    pencereler doğru, yer yeniden ölçülür."""
    orbit = Orbit(step_deg=15.0)
    links = chain.Chain(Liar(orbit, bad=4, shift=0.5, only_triple=True, axis=1), None, UP)
    placements = [links.add(i, IMAGE, heights(orbit, i)) for i in range(5)]
    bad = placements[4]
    assert bad.problems == ["dikey"]
    assert bad.climb_m == pytest.approx(0.5 * np.cos(np.radians(orbit.tilt_deg)), abs=0.02)
    assert bad.verdict == "yeniden ölçüldü"
    np.testing.assert_allclose(bad.pose, np.linalg.inv(orbit(0)) @ orbit(4), atol=1e-9)
    assert placements[3].climb_m == pytest.approx(0.0, abs=1e-9)


def test_tof_jump_alone_is_not_a_problem() -> None:
    """ToF eşyanın üstünde 0,5 m kısalır; barometre ve Nested yükselme görmez: iki tanıktan biri tutuyor, sorun yok.
    Dünyanın yukarısı verilmezse dikey denetim yapılmaz."""
    orbit = Orbit(step_deg=15.0)
    links = chain.Chain(FakeEngine(orbit), None, UP)
    placements = [links.add(i, IMAGE, heights(orbit, i, tof=-0.5 if i == 3 else 0.0)) for i in range(4)]
    assert placements[3].problems == []
    assert placements[3].climb_m == pytest.approx(0.0, abs=1e-9)
    blind = chain.Chain(FakeEngine(orbit))
    assert math.isnan([blind.add(i, IMAGE, heights(orbit, i)) for i in range(2)][1].climb_m)


def test_old_anchor_leaves_the_pool_after_three_suspects() -> None:
    """Şüpheli kare de son 3 kareye sayılır: art arda üç şüpheli kareden sonra eski çapalar havuzdan düşer, yeni kare
    yeni parça başlatır (uzak geçmişten çapa alınmaz; karar 0011)."""
    orbit = Orbit(step_deg=10.0)
    engine = Liar(orbit, bad={3, 4, 5}, turn=10.0)
    placements, links = build(orbit, 8, engine)
    assert [p.verdict for p in placements[3:6]] == ["şüpheli"] * 3
    assert placements[4].anchors == [1, 2]
    assert placements[5].anchors == [2]
    assert placements[6].verdict == "yeni parça"
    assert placements[7].anchors == [6]
    assert links.segments == 2


def test_suspect_bridge_frames_leave_the_pool_alone() -> None:
    """Aynı üç kare köprü karesiyse (hızlı dönüşte çekilmiş) şüpheli çıkınca hiç alınmamış sayılır: havuzda yer
    kaplamaz, eski çapa kalır, zincir kopmaz (31 Ekim uçuşu, 2026-12-10)."""
    orbit = Orbit(step_deg=10.0)
    links = chain.Chain(Liar(orbit, bad={3, 4, 5}, turn=10.0))
    placements = [links.add(i, IMAGE, clues(orbit, i), bridge=i in {3, 4, 5}) for i in range(8)]
    assert [p.verdict for p in placements[3:6]] == ["atlandı"] * 3
    assert all(p.joined is None and p.result is None for p in placements[3:6])
    assert placements[6].verdict == "güvenilir"
    assert placements[6].anchors == [2]
    assert links.segments == 1


def test_unlinkable_bridge_frame_is_skipped() -> None:
    """Çapası bulunamayan köprü karesi (bakış 45°'den çok sıçramış) yeni parça başlatmaz, atlanır."""
    orbit = Orbit(step_deg=60.0)
    links = chain.Chain(FakeEngine(orbit))
    assert links.add(0, IMAGE, clues(orbit, 0)).verdict == "yeni parça"
    skipped = links.add(1, IMAGE, clues(orbit, 1), bridge=True)
    assert skipped.verdict == "atlandı"
    assert skipped.joined is None
    assert links.segments == 1


def test_sound_bridge_frame_links_the_chain() -> None:
    """Sağlam köprü karesi olağan kare gibi yerleşir ve sonraki karelere çapa olur."""
    orbit = Orbit(step_deg=10.0)
    links = chain.Chain(FakeEngine(orbit))
    placements = [links.add(i, IMAGE, clues(orbit, i), bridge=i == 2) for i in range(4)]
    assert placements[2].verdict == "güvenilir"
    assert 2 in placements[3].anchors


def held_clues(orbit: Orbit, index: int, steady: bool = True, held: bool = True) -> chain.Clues:
    """Kusursuz telemetri; DJI'ın konum kaynağı başından beri güvenilir (steady), çubuk başından beri ortada (held)."""
    pose = orbit(index)
    since = (0.0 if steady else math.inf, 0.0 if held else math.inf)
    moved = pose[:3, 3] - orbit(0)[:3, 3]
    return chain.Clues(pose[:3, :3], moved, None, None, 1000.0 * index, since[0], since[1])


@pytest.mark.parametrize(
    ("steady", "held", "expected"),
    [
        (True, True, ["hız", "yatay"]),  # konum tutuluyor: iki denetim de
        (True, False, ["hız"]),  # pilot sağ çubuğu itiyor: yalnız hız
        (False, False, []),  # konum kaynağı yok (eski kayıt, ATTI): ikisi de uygulanmaz
    ],
)
def test_jump_against_djis_motion(steady: bool, held: bool, expected: list[str]) -> None:
    """Nested 4. kareyi 1 m kaydırır (k55 gibi). DJI'ın konum kaynağı güvenilirken hızın tümlevi yol kadar kısa: hız
    tutmaz. Konum tutulurken (çubuk ortada) 0,4 m'lik çember aşılır: yatay da tutmaz."""
    orbit = Orbit(step_deg=15.0)
    engine = Liar(orbit, bad=4, shift=1.0)
    links = chain.Chain(engine)
    placements = [links.add(i, IMAGE, held_clues(orbit, i, steady, held)) for i in range(6)]
    assert [p for p in placements[4].problems if p in ("hız", "yatay")] == expected
    assert all(not set(p.problems) & {"hız", "yatay"} for k, p in enumerate(placements) if k != 4)


def test_speed_and_hold_checks_need_the_whole_interval() -> None:
    """Denetimler iki kare boyunca koşul sürdüyse uygulanır: konum tutma çapadan sonra başladıysa yatay bakılmaz."""
    before = chain.Clues(np.eye(3), np.zeros(3), t=1000.0)
    road = np.array([2.0, 0.0, 0.0])
    late = chain.Clues(np.eye(3), np.zeros(3), t=2000.0, steady_since=1500.0, held_since=1500.0)
    assert not chain.too_fast(before, late, road)
    assert not chain.drifted(before, late, road)
    early = chain.Clues(np.eye(3), np.zeros(3), t=2000.0, steady_since=900.0, held_since=900.0)
    assert chain.too_fast(before, early, road)
    assert chain.drifted(before, early, road)
    small = np.array([0.5, 0.0, 0.0])  # 0,4 m + yerinde dönüşte kameranın kayması (2 × 8 cm) içinde
    assert not chain.drifted(before, early, small)
    unknown = chain.Clues(np.eye(3), None, t=2000.0, steady_since=900.0)
    assert not chain.too_fast(before, unknown, road)  # hızın tümlevi yoksa hız denetimi yok
