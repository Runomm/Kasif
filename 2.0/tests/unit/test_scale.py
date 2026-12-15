"""ToF'la ölçek (kasif.scale): zeminin derinlikten bulunması, oranların ortancası, eşyanın tanıklarla ayrılması ve
zincirde ölçeğin düzelmesi. Derinlik sahte motorun kutu odasından (zemin z = 0'da, kusursuz)."""

import numpy as np
import pytest

from kasif import chain, scale
from kasif.engine import Result, Window, processed_size
from kasif.fake_engine import FOCAL_RATIO, FakeEngine, Orbit, Room, look_at

UP = np.array([0.0, 0.0, 1.0])
IMAGE = np.zeros((48, 64, 3), np.uint8)


def camera() -> tuple[np.ndarray, tuple[int, int]]:
    size = processed_size(64, 48)
    focal = FOCAL_RATIO * size[0]
    return np.array([[focal, 0.0, size[0] / 2], [0.0, focal, size[1] / 2], [0.0, 0.0, 1.0]]), size


def floor_of(pose: np.ndarray, stretch: float = 1.0, table: float | None = None) -> float | None:
    """Kutu odada pose'daki kameranın derinliğinden zemin yüksekliği. table: odanın ortasında 1 × 1 m'lik masanın
    üstünün yüksekliği (verilirse ışın önce masaya çarpabilir)."""
    intrinsics, size = camera()
    depth = Room().depth(pose, intrinsics, size).astype(np.float64)
    if table is not None:
        u, v = np.meshgrid(np.arange(size[0]) + 0.5, np.arange(size[1]) + 0.5)
        rays = np.stack([u, v, np.ones_like(u)], axis=-1) @ np.linalg.inv(intrinsics).T @ pose[:3, :3].T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (table - pose[2, 3]) / rays[..., 2]
        hit = pose[:3, 3] + rays * t[..., None]
        on = (t > 0) & (np.abs(hit[..., 0]) < 0.5) & (np.abs(hit[..., 1]) < 0.5)
        depth = np.where(on & (t < depth), t, depth)
    return scale.floor_height((depth * stretch).astype(np.float32), intrinsics, pose[:3, :3], UP)


def test_floor_height_from_depth() -> None:
    """Aşağı eğik bakan kamera zemini görür; yükseklik derinliğin ölçeğiyle büyür; dümdüz aşağı bakış da olur."""
    pose = Orbit()(3)  # 1,5 m'de, 20° aşağı
    assert floor_of(pose) == pytest.approx(1.5, abs=0.01)
    assert floor_of(pose, stretch=1.2) == pytest.approx(1.8, abs=0.012)
    down = look_at(np.array([0.5, 0.2, 1.1]), np.array([0.5, 0.2, 0.0]))
    assert floor_of(down) == pytest.approx(1.1, abs=0.01)


def test_floor_is_the_lowest_crowded_level_not_a_table() -> None:
    """Masanın üstü de yatay; zemin en alçak kalabalık düzeydir."""
    pose = look_at(np.array([-1.2, 0.0, 1.6]), np.array([0.3, 0.0, 0.0]))
    assert floor_of(pose, table=0.7) == pytest.approx(1.6, abs=0.01)


def test_no_floor_when_looking_up() -> None:
    pose = look_at(np.array([0.0, 0.0, 1.0]), np.array([2.0, 0.0, 2.5]))
    assert floor_of(pose) is None


def test_scale_is_the_median_of_trusted_ratios() -> None:
    """Ölçüm yokken 1; oranlar (ToF + algılayıcının yeri) / Nested; ortanca tek bir aykırıyı yutar; ToF yoksa, menzil
    dışındaysa ya da zemin görünmüyorsa ölçüm alınmaz."""
    estimate = scale.Scale()
    assert estimate.value == 1.0
    height = 1.5
    for k in range(5):
        tof = height - scale.TOF_OFFSET_M + 0.01 * k
        assert estimate.add(tof, 10.0 + 0.01 * k, (tof + scale.TOF_OFFSET_M) * 1.25)
    assert estimate.value == pytest.approx(0.8, abs=1e-6)
    assert not estimate.add(None, 10.0, 1.8)
    assert not estimate.add(9.0, 10.0, 1.8)
    assert not estimate.add(1.5, 10.0, None)
    assert estimate.count == 5


def test_furniture_below_is_rejected() -> None:
    """Drone masanın üstüne gelince ToF 0,7 m azalır, barometre değişmez: ölçüm alınmaz. Barometre kayınca (eşya yok)
    Nested ToF'u doğrular: ölçüm alınır."""
    estimate = scale.Scale()
    for _ in range(3):
        assert estimate.add(1.5, 20.0, 1.5 * 1.1)
    assert not estimate.add(0.8, 20.0, 1.5 * 1.1)  # Nested zemini görüyor (1,5 m), ToF masanın üstünü (0,8 m)
    assert estimate.add(1.5, 20.4, 1.5 * 1.1)  # barometre 0,4 m kaydı; Nested ToF'u tutuyor
    assert estimate.count == 4


def test_first_reading_over_furniture_heals() -> None:
    """İlk ölçüm eşyanın üstünde: zemin sayılır (sahibinin kuralı: ilk ölçüm zemindir), oranı yanlış. Zemine geçince ToF
    birden uzar: barometre tanığı susar, Nested'in henüz ölçeği yok, ölçümler alınır; uzama RESET_SAMPLES ölçüm sürünce
    tanığın zemini yeni düzeye döner. Doğru ölçümler ortancayı düzeltir."""
    estimate = scale.Scale()
    assert estimate.add(0.5, 10.0, 1.5 * 1.1)
    floor = [estimate.add(1.5, 10.0, 1.5 * 1.1) for _ in range(5)]
    assert floor == [True, True, True, True, True]
    assert estimate.resets == 1
    assert estimate.value == pytest.approx((1.5 + scale.TOF_OFFSET_M) / 1.65)


def test_long_hover_over_furniture_does_not_become_floor() -> None:
    """Drone eşyanın üstünde uzun bekler (bir 360 tarama, ~30 ölçüm): reddedilen ölçümler barometre tanığının
    hafızasına girmediği için eşya zemin sayılmaz (ICL'de keşif, 2026-12-14; sahibinin kararı). Önceden ~8 ölçümde
    hafıza eşyaya kayıyor ve eşya "zemin" diye kabul ediliyordu."""
    estimate = scale.Scale()
    for _ in range(5):
        assert estimate.add(1.33, 10.0, 1.33 * 1.1)
    over = [estimate.add(0.79, 10.0, 1.33 * 1.1) for _ in range(30)]  # ToF eşyanın üstünü, Nested zemini görüyor
    assert not any(over)
    assert estimate.count == 5
    assert estimate.add(1.33, 10.0, 1.33 * 1.1)  # zemine dönünce yine alınır
    assert estimate.resets == 0


def test_takeoff_over_furniture_heals_when_the_floor_shows_up() -> None:
    """Uçuş eşyanın üstünde başlar: ilk ölçüm zemin sayılır, ölçek yanlış öğrenilir. Drone zeminin üstüne geçince ToF
    birden uzar; RESET_SAMPLES ölçüm sürünce önceki "zemin"in eşya olduğu anlaşılır (eşya hep zeminin üstündedir),
    hafıza yeni düzeye döner ve doğru ölçümler alınır."""
    estimate = scale.Scale()
    for _ in range(4):
        assert estimate.add(0.79, 10.0, 1.33 * 1.1)  # ToF masanın üstünü ölçüyor, Nested zemini görüyor
    floor = [estimate.add(1.33, 10.0, 1.33 * 1.1) for _ in range(5)]
    assert floor == [False, False, True, True, True]
    assert estimate.resets == 1


def test_one_long_reading_does_not_move_the_floor() -> None:
    """Tek bir hatalı uzun ToF okuması (ör. yansıma) zemini değiştirmez: uzama RESET_SAMPLES ölçüm sürmeli."""
    estimate = scale.Scale()
    for _ in range(5):
        estimate.add(1.33, 10.0, 1.33 * 1.1)
    assert not estimate.add(1.9, 10.0, 1.33 * 1.1)  # tek uzun okuma: tanık susar, Nested tutmuyor
    assert [estimate.add(1.33, 10.0, 1.33 * 1.1) for _ in range(3)] == [True, True, True]
    assert estimate.resets == 0


def test_anchor_forgets_its_floor() -> None:
    """Yükseklik çapası zeminin düzeyini ilk güvenilir ölçümle kurar; ölçek önceki "zemin"in eşya olduğunu anlayınca
    (Scale.resets) zincir çapaya unutturur ve düzey sonraki ölçümle yeniden kurulur."""
    anchor = scale.Anchor()
    assert anchor.correct(0, 1.0, 0.79) == pytest.approx(0.0)  # düzey eşyanın üstüne kuruldu
    assert anchor.correct(0, 1.0, 1.33) == pytest.approx(0.27)  # zeminde: eski düzeye göre 27 cm düzeltme
    anchor.forget()
    assert anchor.correct(0, 1.0, 1.33) == pytest.approx(0.0)  # yeniden kuruldu


class Stretch:
    """Ölçeği şaşan motor: derinlikler ve yer değişimleri factor katı (Nested'in ölçek hatası gibi)."""

    def __init__(self, orbit: Orbit, factor: float) -> None:
        self.engine, self.factor = FakeEngine(orbit), factor

    def run(self, window: Window) -> Result:
        return scale.scaled(self.engine.run(window), self.factor)

    def close(self) -> None:
        self.engine.close()


@pytest.mark.parametrize(("tof", "expected"), [(True, 1.0), (False, 1.2)])
def test_chain_takes_its_scale_from_tof(tof: bool, expected: float) -> None:
    """Motor yolu %20 uzun buluyor. ToF'la zincirin çarpanı gerçek ölçeğe yavaşça döner (anahtar kare başına en çok
    %2) ve hiçbir kare şüpheli olmaz; ToF yoksa yol %20 uzun kalır."""
    orbit = Orbit()
    estimate = scale.Scale()
    links = chain.Chain(Stretch(orbit, 1.2), up=UP, scale=estimate)
    placements = []
    for i in range(30):
        truth = orbit(i)
        height = float(truth[2, 3])
        clues = chain.Clues(truth[:3, :3], None, height, height - scale.TOF_OFFSET_M if tof else None)
        placements.append(links.add(i, IMAGE, clues))
    poses = [p.pose for p in placements]
    steps = [np.linalg.norm(poses[i + 1][:3, 3] - poses[i][:3, 3]) for i in range(24, 29)]
    truth_steps = [np.linalg.norm(orbit(i + 1)[:3, 3] - orbit(i)[:3, 3]) for i in range(24, 29)]
    assert np.array(steps) / np.array(truth_steps) == pytest.approx(expected, rel=0.01)
    assert estimate.value == pytest.approx(1 / 1.2 if tof else 1.0, rel=0.01)
    assert estimate.factor == pytest.approx(1 / 1.2 if tof else 1.0, rel=0.01)
    assert [p.verdict for p in placements].count("şüpheli") == 0
    assert links.segments == 1


def test_factor_moves_slowly() -> None:
    """Üç ölçüm toplanana dek çarpan 1; sonra kestirime anahtar kare başına en çok %2 yaklaşır."""
    estimate = scale.Scale()
    factors = []
    for _ in range(10):
        estimate.add(1.5, 10.0, (1.5 + scale.TOF_OFFSET_M) / 1.25)
        factors.append(estimate.factor)
    assert factors[:2] == [1.0, 1.0]
    assert factors[2] == pytest.approx(1 + scale.FACTOR_STEP)
    assert factors[-1] == pytest.approx((1 + scale.FACTOR_STEP) ** 8)
    assert estimate.value == pytest.approx(1.25)


def test_scaled_result_keeps_rotations() -> None:
    orbit = Orbit()
    result = FakeEngine(orbit).run(Window([IMAGE, IMAGE], [0, 1]))
    double = scale.scaled(result, 2.0)
    assert np.allclose(double.depth, 2 * result.depth)
    assert np.allclose(double.poses[:, :3, 3], 2 * result.poses[:, :3, 3])
    assert np.allclose(double.poses[:, :3, :3], result.poses[:, :3, :3])
    assert double.scale == 2.0


def test_anchor_pulls_height_back_to_tof() -> None:
    """İlk ölçüm zeminin düzeyini kurar (düzeltme yok); sonra zincirin yüksekliği ToF'tan 20 cm kaçınca farkın yarısı
    geri alınır. Her parçanın zemini ayrı."""
    anchor = scale.Anchor()
    assert anchor.correct(0, 1.0, 1.5) == 0.0  # zemin -0,5'te
    assert anchor.correct(0, 1.2, 1.5) == pytest.approx(-0.1)
    assert anchor.correct(1, 3.0, 1.0) == 0.0


class Rising:
    """Dikeyde kayan motor: her pencerede yeni kare çapalara göre rise metre fazla yükselir (derinlik doğru)."""

    def __init__(self, orbit: Orbit, rise: float) -> None:
        self.engine, self.rise, self.orbit = FakeEngine(orbit), rise, orbit

    def run(self, window: Window) -> Result:
        result = self.engine.run(window)
        poses = result.poses.copy()
        first = self.orbit(window.ids[0])
        poses[-1, :3, 3] += first[:3, :3].T @ np.array([0.0, 0.0, self.rise])  # dünyanın yukarısı pencerede
        return Result(**{**result.__dict__, "poses": poses})

    def close(self) -> None:
        self.engine.close()


@pytest.mark.parametrize("anchored", [True, False])
def test_chain_height_stays_on_tof(anchored: bool) -> None:
    """Motor her adımda 3 cm yükseliyor (gerçekte drone aynı yükseklikte). Çapayla kayma birikmez: zeminin kurulduğu
    andaki pay (birkaç adımın kayması) kalır, sonra büyümez. Çapasız kayma her adımda büyür."""
    orbit = Orbit()
    links = chain.Chain(Rising(orbit, 0.03), up=UP, scale=scale.Scale(), anchor=scale.Anchor() if anchored else None)
    errors = []
    for i in range(20):
        truth = orbit(i)
        clues = chain.Clues(truth[:3, :3], None, 1.5, 1.5 - scale.TOF_OFFSET_M)
        placement = links.add(i, IMAGE, clues)
        errors.append(float((orbit(0) @ placement.pose)[2, 3]) - 1.5)  # dünyada
    growth = errors[-1] - errors[9]
    if anchored:
        assert abs(growth) < 0.01
        assert abs(errors[-1]) < 0.1
    else:
        assert growth > 0.2


def test_grazing_floor_is_not_trusted() -> None:
    """Mini 3'ün görüşü (16:9, dikeyde ±20,6°): kamera 2,2 m'de ufka bakınca zemin yalnız ~20°'den yatık görünür; yatık
    zemine güvenilmez, ölçüm yok (D uçuşunda Nested onu kısa buluyordu). Aynı yerden 45° aşağı bakınca ölçüm var."""
    width, height, focal = 504, 280, 504 * 955 / 1280  # Mini 3'ün odağı işlenen boyda
    intrinsics = np.array([[focal, 0.0, width / 2], [0.0, focal, height / 2], [0.0, 0.0, 1.0]])
    for target, expected in (([3.0, 0.0, 2.2], None), ([-0.7, 0.0, 0.0], 2.2)):
        pose = look_at(np.array([-2.9, 0.0, 2.2]), np.array(target))
        depth = Room().depth(pose, intrinsics, (width, height))
        found = scale.floor_height(depth, intrinsics, pose[:3, :3], UP)
        assert found == (None if expected is None else pytest.approx(expected, abs=0.01))


def test_new_view_must_agree_with_other_views() -> None:
    """D uçuşu (2026-12-09): aşağı bakışta oran ~1,05. Eğik bakışın ilk ölçümü 1,6 (ToF alttaki alçak zemini, kamera
    çevredeki yüksek yüzeyi ölçmüş): öbür bakışlardan %35'ten çok ayrı, alınmaz. 1,2 (bakışa bağlı olağan fark)
    alınır."""

    def floor_for(ratio: float) -> float:
        return (2.0 + scale.TOF_OFFSET_M) / ratio

    estimate = scale.Scale()
    for ratio in (1.02, 1.05, 1.08):
        assert estimate.add(2.0, 1.5, floor_for(ratio), pitch=-90.0)
    assert not estimate.add(2.0, 1.5, floor_for(1.6), pitch=-40.0)
    assert estimate.count == 3
    assert estimate.add(2.0, 1.5, floor_for(1.2), pitch=-40.0)
    assert estimate.value == pytest.approx(1.065)


def test_first_view_has_nothing_to_compare() -> None:
    """Uçuşun ilk ölçümü karşılaştıracak öbür bakış bulamaz, alınır; aynı bakışın sonraki ölçümleri de karşılaştırılmaz
    (bugünkü tanıklar düzeltir)."""
    estimate = scale.Scale()
    assert estimate.add(2.0, 1.5, (2.0 + scale.TOF_OFFSET_M) / 1.6, pitch=-40.0)
    assert estimate.add(2.0, 1.5, (2.0 + scale.TOF_OFFSET_M) / 1.05, pitch=-45.0)
    assert estimate.count == 2


def test_scale_comes_from_similar_views() -> None:
    """Aşağı bakarken (−90°) oran 0,86 (C uçuşundaki gibi). Aşağı bakışın ölçeği 0,86; ileri bakışın (0°) ölçümü yok:
    çarpan ileri bakarken 1'e döner (Nested'e güvenilir), aşağı bakınca yine 0,86'ya iner."""
    estimate = scale.Scale()
    for _ in range(20):
        estimate.add(1.0, 5.0, (1.0 + scale.TOF_OFFSET_M) / 0.86, pitch=-90.0)
    assert estimate.value_at(-80.0) == pytest.approx(0.86)
    assert estimate.value_at(0.0) is None
    assert estimate.factor == pytest.approx(0.86)
    for _ in range(20):
        estimate.add(1.0, 5.0, None, pitch=0.0)  # ileri bakış: zemin görünmüyor
    assert estimate.factor == pytest.approx(1.0)
