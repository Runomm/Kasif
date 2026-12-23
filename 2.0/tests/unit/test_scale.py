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


def test_floor_right_below_the_camera() -> None:
    """İnerken kamera zemine 20 cm kala dağılımda bir iki dilim kalır; ölçüm yine çalışır. 2026-12-23'te simülasyondaki
    ilk otomatik iniş haritayı burada durdurdu (IndexError)."""
    for height in np.arange(0.18, 0.3, 0.005):
        found = floor_of(look_at(np.array([0.5, 0.2, height]), np.array([0.5, 0.2, 0.0])))
        assert found is None or found == pytest.approx(height, abs=0.01)


def test_floor_is_the_lowest_crowded_level_not_a_table() -> None:
    """Masanın üstü de yatay; zemin en alçak kalabalık düzeydir."""
    pose = look_at(np.array([-1.2, 0.0, 1.6]), np.array([0.3, 0.0, 0.0]))
    assert floor_of(pose, table=0.7) == pytest.approx(1.6, abs=0.01)


def test_a_table_top_with_lower_surfaces_in_view_is_not_the_floor() -> None:
    """Kadrajı masa doldurur, zemin yalnız kenarda (kalabalık düzey sayılmayacak kadar az) görünürse en alçak kalabalık
    düzey masadır: düzlemin altında bir yer göründüğü için ölçüm yok. İlk gerçek uçuşta (2026-12-18) böyle ölçümler
    ölçeği 1,62'ye şişirdi. Altında hiçbir yer görünmüyorsa (yalnız masa) ayırt edilemez: düzlem döner."""
    intrinsics, size = camera()
    pose = look_at(np.array([0.0, 0.0, 1.4]), np.array([0.9, 0.0, 0.0]))
    u, v = np.meshgrid(np.arange(size[0]) + 0.5, np.arange(size[1]) + 0.5)
    rays = np.stack([u, v, np.ones_like(u)], axis=-1) @ np.linalg.inv(intrinsics).T @ pose[:3, :3].T
    table, floor = (0.7 - 1.4) / rays[..., 2], -1.4 / rays[..., 2]  # masa 0,7 m'de
    edge = u > size[0] * 0.97  # masanın bittiği dar kenar
    depth = np.where(edge, floor, table).astype(np.float32)
    assert scale.floor_height(depth, intrinsics, pose[:3, :3], UP) is None
    only = scale.floor_height(table.astype(np.float32), intrinsics, pose[:3, :3], UP)
    assert only == pytest.approx(0.7, abs=0.01)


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


def test_takeoff_over_a_table_teaches_no_wrong_scale() -> None:
    """Uçuş masanın üstünde başlar: ToF 0,5 m, kamera zemini 1,2 m'de görüyor. Nested hiçbir uçuşta bu kadar uzun
    bulmadı (RAW_MIN): tanık yokken de ölçüm alınmaz, zemine geçince ilk ölçüm doğrudur. EuRoC V2_01 böyle başlıyor,
    ölçek yarıya düşüyordu (2026-12-19)."""
    estimate = scale.Scale()
    assert not any(estimate.add(0.5, 10.0, 1.2) for _ in range(4))
    assert all(estimate.add(1.2, 10.0, 1.2) for _ in range(4))
    assert estimate.resets == 0
    assert estimate.value == pytest.approx(1.0, abs=0.03)


def test_a_very_short_model_is_still_corrected() -> None:
    """Dışarıda Nested uzaklığı 1,6–2,3 kat kısa buluyor (1 Kasım uçuşu). Oranın üst sınırı olsaydı hiçbir ölçüm
    alınmaz, ölçek doğrulanmaz, harita hiç başlamazdı (2026-12-19'da denendi: 36 karede 3 ölçüm, 0 çizilen kare)."""
    drone = Hover(raw=0.45)
    assert [drone.look(1.2, 5.0) for _ in range(6)] == [True] * 6
    assert drone.estimate.ready


def test_measuring_the_same_table_says_nothing_about_the_floor(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drone masanın üstünde, kamera yalnız masayı görüyor: ToF ile Nested aynı yüzeyi ölçer, ölçek için geçerli ölçüm.
    Ama barometre "altta eşya" dediği için kare zemini ölçmüş sayılmaz: yükseklik çapası kurulmaz. İlk gerçek uçuşta
    (2026-12-18) böyle dört kare drone'u haritada 0,7 m aşağı çekmişti."""
    orbit, estimate = Orbit(), scale.Scale()
    links = chain.Chain(FakeEngine(orbit), up=UP, scale=estimate)
    surface = [1.2, 1.2, 1.2, 1.2, 1.2, 0.6, 1.2]  # kameranın ve ToF'un altındaki yüzeye uzaklık
    monkeypatch.setattr(chain, "floor_height", lambda *_: below)
    grounded = []
    for i, below in enumerate(surface):
        clues = chain.Clues(orbit(i)[:3, :3], None, float(orbit(i)[2, 3]), below - scale.TOF_OFFSET_M)
        grounded.append(links.add(i, IMAGE, clues).floor)
    assert grounded == [False, True, True, True, True, False, True]  # ilk karenin penceresi yok
    assert estimate.count == 6  # masadaki ölçüm ölçeğe girdi


def test_first_reading_over_low_furniture_heals() -> None:
    """İlk ölçüm alçak bir eşyanın üstünde (25 cm; oran RAW_MIN üstünde kalıyor): zemin sayılır (sahibinin kuralı: ilk
    ölçüm zemindir), oranı yanlış. Zemine geçince ToF birden uzar: barometre tanığı susar, Nested'in henüz ölçeği yok,
    ölçümler alınır; uzama RESET_SAMPLES ölçüm sürünce tanığın zemini yeni düzeye döner. Doğru ölçümler ortancayı
    düzeltir."""
    estimate = scale.Scale()
    assert estimate.add(1.25, 10.0, 1.5 * 1.1)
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


def test_takeoff_over_low_furniture_heals_when_the_floor_shows_up() -> None:
    """Uçuş alçak bir eşyanın üstünde başlar: ilk ölçüm zemin sayılır, ölçek yanlış öğrenilir. Drone zeminin üstüne
    geçince ToF birden uzar; RESET_SAMPLES ölçüm sürünce önceki "zemin"in eşya olduğu anlaşılır (eşya hep zeminin
    üstündedir), hafıza yeni düzeye döner ve doğru ölçümler alınır."""
    estimate = scale.Scale()
    for _ in range(4):
        assert estimate.add(1.1, 10.0, 1.33 * 1.1)  # ToF 23 cm'lik eşyanın üstünü ölçüyor, Nested zemini görüyor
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


def test_barometer_remembers_only_accepted_measurements() -> None:
    """Barometre tanığının hafızasına yalnız kabul edilen ölçümler girer (sahibinin kuralı, 2026-12-14). Zemin
    görünmeyen okumalar (Nested'in zemini yok) hafızayı değiştirmez: masanın üstünde kalkıp zemine geçen drone düz
    bakarken masanın farkı "zemin" olmaz, sıfırlama da sayılmaz. Kabul edilen ilk ölçüm hafızaya bir kez girer."""
    estimate = scale.Scale()
    for _ in range(2):
        estimate.add(0.5, 0.0, None)  # masanın üstü, zemin görünmüyor
    for _ in range(scale.RESET_SAMPLES):
        estimate.add(1.2, 0.0, None)  # zeminin üstü, yine görünmüyor
    assert estimate.resets == 0
    assert len(estimate._gaps) == 0
    assert estimate.add(1.2, 0.0, (1.2 + scale.TOF_OFFSET_M) / 0.9)  # ilk ölçüm: zemin
    assert list(estimate._gaps) == [pytest.approx(1.2)]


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


def scan_pose(index: int) -> np.ndarray:
    """Otopilotun 360 taramasının bakışları (yılan düzeni): 12 yön, her yönde aşağı (−35°), düz ve yukarı (+20°);
    kamera 0,3 m'lik çemberde, 1,2 m yükseklikte. 36'dan sonra tarama yinelenir."""
    turn, row = divmod(index % 36, 3)
    pitch = ((-35.0, 0.0, 20.0) if turn % 2 == 0 else (20.0, 0.0, -35.0))[row]
    heading, tilt = np.radians(30.0 * turn), np.radians(pitch)
    position = np.array([0.3 * np.cos(heading), 0.3 * np.sin(heading), 1.2])
    ahead = np.array([np.cos(heading) * np.cos(tilt), np.sin(heading) * np.cos(tilt), np.sin(tilt)])
    return look_at(position, position + ahead)


class ViewBias:
    """Simülasyondaki Nested gibi (DURUM, soru 11): pencerenin ölçeği içeriğine bağlı. Yukarı bakan kareler pencereyi
    kısaltır: hiçbiri yukarı bakmıyorsa 0,89; hepsi bakıyorsa 0,66."""

    def __init__(self) -> None:
        self.engine = FakeEngine(scan_pose)

    def run(self, window: Window) -> Result:
        up = np.mean([scan_pose(i)[2, 2] > 0.1 for i in window.ids])  # bakış yönünün yukarı bileşeni
        return scale.scaled(self.engine.run(window), 0.89 - 0.23 * float(up))

    def close(self) -> None:
        self.engine.close()


def test_carry_takes_the_scale_of_the_anchors() -> None:
    """Dayanaksız pencere factor'la ölçeklenir; yerleşen karenin derinliği dayanak olur (penceredeki dayanaksız kare
    de: yeni parçanın ilk karesi). Sonraki pencerenin çarpanı dayanağın bu penceredeki derinliğine oranıdır."""
    engine = FakeEngine(scan_pose)
    estimate = scale.Scale(carry=True)
    first = engine.run(Window([IMAGE, IMAGE], [0, 1]))
    out, factor = estimate.apply(scale.scaled(first, 0.8))
    assert factor == 1.0
    estimate.keep(out)
    window = engine.run(Window([IMAGE, IMAGE, IMAGE], [0, 1, 2]))
    later, factor = estimate.apply(scale.scaled(window, 0.6))
    assert factor == pytest.approx(0.8 / 0.6, rel=1e-4)  # yeni karenin çarpanı örtüşmeden (float32)
    assert np.allclose(later.depth, 0.8 * window.depth, rtol=1e-4)
    assert np.allclose(later.poses[:, :3, 3], 0.8 * window.poses[:, :3, 3], atol=1e-6)


def test_carry_is_off_by_default() -> None:
    engine = FakeEngine(scan_pose)
    estimate = scale.Scale()
    out, _ = estimate.apply(engine.run(Window([IMAGE, IMAGE], [0, 1])))
    estimate.keep(out)
    _, factor = estimate.apply(scale.scaled(engine.run(Window([IMAGE, IMAGE], [1, 2])), 0.6))
    assert factor == 1.0


def test_tof_corrects_half_of_the_carried_error() -> None:
    """ToF'un kabul edilen ölçümü taşınan ölçeğin hatasını ölçer; yerleşen karenin dayanağı hatanın yarısı kadar (en
    çok %20) düzeltilir, sonraki pencere düzeltilmiş ölçeği taşır. Hatasız ölçüm dayanağı değiştirmez. (Ölçek
    doğrulanmış: ilk bayraktan sonraki kural.)"""
    engine = FakeEngine(scan_pose)
    estimate = scale.Scale(carry=True)
    estimate.ready = True
    shares = []  # her yeni karenin derinliğinin gerçeğe oranı
    first = scale.scaled(engine.run(Window([IMAGE, IMAGE], [0, 1])), 0.6)
    estimate.keep(first, 1 / 0.6)  # %40 kısa: hatanın yarısı %29, en çok %20
    for i in (2, 3, 4):
        window = engine.run(Window([IMAGE, IMAGE], [i - 1, i]))
        out, _ = estimate.apply(window)
        shares.append(float(np.median(out.depth[-1] / window.depth[-1])))
        estimate.keep(out, 1 / shares[-1] if i < 4 else 1.0)
    assert shares[0] == pytest.approx(0.6 * (1 + scale.CARRY_STEP), rel=1e-4)
    assert shares[1] == pytest.approx(shares[0] * (1 / shares[0]) ** scale.CARRY_GAIN, rel=1e-4)
    assert shares[2] == pytest.approx(shares[1] * (1 / shares[1]) ** scale.CARRY_GAIN, rel=1e-4)
    out, _ = estimate.apply(engine.run(Window([IMAGE, IMAGE], [4, 5])))
    assert float(np.median(out.depth[-1] / engine.run(Window([IMAGE, IMAGE], [4, 5])).depth[-1])) == pytest.approx(
        shares[2], rel=1e-4
    )


def test_first_baton_is_confirmed_by_tof() -> None:
    """İlk bayrak (sahibinin kararı, 2026-12-17): doğrulanmadan önce ToF'un ölçümü hatanın tamamını (en çok %50) bütün
    dayanaklarda düzeltir; taşınan ölçek CONFIRM_SAMPLES ardışık ölçümde ToF'un adımı içinde kalınca hazır olur (o ana
    dek istasyon haritayı çizmez). Taşımasız ölçek hep hazır."""
    assert scale.Scale().ready
    engine = FakeEngine(scan_pose)
    estimate = scale.Scale(carry=True)
    assert not estimate.ready
    first = scale.scaled(engine.run(Window([IMAGE, IMAGE], [0, 1])), 0.85)  # Nested %15 kısa (31 Ekim gibi)
    estimate.keep(first, 1 / 0.85)
    shares = []
    for i in (2, 3, 4):
        assert not estimate.ready
        window = engine.run(Window([IMAGE, IMAGE], [i - 1, i]))
        out, _ = estimate.apply(window)
        shares.append(float(np.median(out.depth[-1] / window.depth[-1])))
        estimate.keep(out, 1.0)  # ToF'un adımı içinde: tutuyor
    assert shares == pytest.approx([1.0, 1.0, 1.0], rel=1e-4)  # tek ölçümde düzeldi
    assert estimate.ready


class Hover:
    """Taşımalı ölçek, zincirin yaptığı sırayla (apply, add, keep): kamera 1,2 m'de aşağı bakıyor, Nested uzaklığı raw
    katı buluyor (%20 kısa)."""

    def __init__(self, raw: float = 0.8) -> None:
        self.engine, self.estimate, self.frame, self.raw = FakeEngine(scan_pose), scale.Scale(carry=True), 0, raw

    def look(self, below: float, altitude: float | None, seen: float = 1.2) -> bool:
        """below: ToF'un gördüğü yüzeyin kameraya uzaklığı; seen: kameranın gördüğü zemininki. Ölçüm alındı mı."""
        self.frame += 1
        window = scale.scaled(self.engine.run(Window([IMAGE, IMAGE], [self.frame - 1, self.frame])), self.raw)
        out, factor = self.estimate.apply(window)
        floor, tof = self.raw * seen * factor, below - scale.TOF_OFFSET_M
        accepted = self.estimate.add(tof, altitude, floor / factor, -35.0, floor)
        self.estimate.keep(out, scale.tof_error(tof, floor) if accepted else None)
        return accepted


def test_a_drifting_barometer_does_not_lock_the_scale() -> None:
    """Barometre ilk ölçümden sonra 15 cm'den çok kayarsa (gerçek uçuşlarda dakikada 20–40 cm) kural "altta eşya" deyip
    her ölçümü reddediyor, reddedilen ölçüm hafızayı güncellemediği için kilit açılmıyordu (29 Ekim uçuşu: zemin
    kadrajdayken art arda 11 ret, harita hiç çizilmezdi). ToF'la düzeltilmiş taşınan ölçek artık tanık: gördüğü zemin
    ToF'u tutuyorsa ölçüm alınır."""
    drone = Hover()
    taken = [drone.look(1.2, 5.0 + drift) for drift in (0.0, 0.2, 0.4, 0.6, 0.8)]
    assert taken == [True] * 5
    assert drone.estimate.ready
    assert drone.estimate.resets == 0
    blind = Hover()  # barometre hiç yok: Nested'in ham ölçeği (%20 kısa) ilk ölçüme karşı tanık sayılmaz
    assert [blind.look(1.2, None) for _ in range(4)] == [True] * 4


def test_the_carried_scale_still_tells_furniture_from_floor() -> None:
    """Taşınan ölçek tanıkken de eşya ayrılır: ToF masanın üstünü (0,5 m) okurken kamera zemini 1,2 m'de görüyor,
    barometre değişmiyor: alınmaz. Uçuş alçak bir eşyanın üstünde başladıysa (ilk ölçüm zemin sayılır) zemine geçince
    düzelir."""
    drone = Hover()
    assert [drone.look(1.2, 5.0) for _ in range(4)] == [True] * 4
    assert [drone.look(0.5, 5.0) for _ in range(6)] == [False] * 6
    assert drone.look(1.2, 5.0)
    above = Hover()
    assert above.look(0.95, 5.0)  # 25 cm'lik eşyanın üstünde kalktı: yanlış ölçek
    assert [above.look(1.2, 5.0) for _ in range(4)] == [False, False, True, True]
    assert above.estimate.resets == 1


def test_first_baton_tolerance_grows_with_the_height() -> None:
    """Doğrulamanın payı yüksekliğin %4'ü: dışarıda 2,3 m'de ±5 cm yalnız %2'ydi, ölçek doğru olduğu hâlde 33 kare
    doğrulanmadı (1 Kasım uçuşu, 2026-12-18). Payın dışındaki tek ölçüm sayacı sıfırlar."""
    engine = FakeEngine(scan_pose)
    estimate = scale.Scale(carry=True)

    def look(i: int, floor: float, tof: float = 2.3) -> None:
        estimate.keep(engine.run(Window([IMAGE, IMAGE], [i - 1, i])), scale.tof_error(tof, floor))

    height = 2.3 + scale.TOF_OFFSET_M
    look(1, 0.97 * height)  # %3 kısa: 7 cm, adımın dışında ama payın içinde
    look(2, 1.03 * height)
    look(3, 0.94 * height)  # %6: sayaç baştan
    assert not estimate.ready
    look(4, 0.97 * height)
    look(5, height)
    assert not estimate.ready
    look(6, 1.03 * height)
    assert estimate.ready
    low = scale.Scale(carry=True)
    for i in (1, 2, 3):  # 1,2 m'de pay ToF'un adımından dar: bugüne dek olduğu gibi ±5 cm yeter
        assert not low.ready
        low.keep(engine.run(Window([IMAGE, IMAGE], [i - 1, i])), scale.tof_error(1.0, 1.0 + scale.TOF_OFFSET_M + 0.049))
    assert low.ready


def test_scale_is_ready_without_tof() -> None:
    """ToF ABSENT_SAMPLES anahtar karedir yoksa (menzil dışı, ToF'suz platform) taşınan ölçek doğrulanmadan hazır:
    sistem ToF'suz da çalışır. Yerdeki 0 okuma "yok" sayılmaz."""
    estimate = scale.Scale(carry=True)
    for _ in range(scale.ABSENT_SAMPLES):
        estimate.add(0.0, 0.0, 1.0)  # yerde
    assert not estimate.ready
    for _ in range(scale.ABSENT_SAMPLES - 1):
        estimate.add(None, 5.0, None)
    assert not estimate.ready
    estimate.add(9.0, 9.0, None)  # menzil dışı
    assert estimate.ready


class Glitch:
    """Nested'in arada bir yaptığı gibi (simülasyon, 2026-12-15): verilen karenin yeni kare olduğu pencerede o karenin
    derinliği çapalarından %30 kısa; pencerenin pozları doğru."""

    def __init__(self, frame: int) -> None:
        self.engine, self.frame = FakeEngine(scan_pose), frame

    def run(self, window: Window) -> Result:
        result = self.engine.run(window)
        if window.ids[-1] == self.frame:
            result.depth[-1] *= np.float32(0.7)
        return result

    def close(self) -> None:
        self.engine.close()


def test_tof_heals_a_bad_window() -> None:
    """Yukarı bakıştan düze geçen karenin (16) penceresi bozuk: derinliği çapalarından %30 kısa. Hata taşınır (o karenin
    kendi ToF ölçümü öbür bakışlardan %35'ten çok ayrıldığı için alınmaz); sonraki aşağı bakışların ToF ölçümleri her
    seferinde hatanın yarısını düzeltir. 8 kare sonra her bakış ToF'un adımı içinde (1,2 m'de %4,2); düzeltme aşmaz."""
    intrinsics, size = camera()
    links = chain.Chain(Glitch(16), up=UP, scale=scale.Scale(carry=True))
    shares = {}
    for i in range(40):
        truth = scan_pose(i)
        height = float(truth[2, 3])
        placement = links.add(i, IMAGE, chain.Clues(truth[:3, :3], None, height, height - scale.TOF_OFFSET_M))
        if placement.result is not None:
            shares[i] = float(np.median(placement.result.depth[-1] / Room().depth(truth, intrinsics, size)))
    assert shares[16] == pytest.approx(0.7, abs=0.01)
    assert all(abs(shares[i] - 1) < 0.05 for i in range(24, 40))
    assert max(shares.values()) < 1.01
    assert links.segments == 1


def test_tof_error_ignores_the_step() -> None:
    """ToF 0,1 m adımla okur: derinliğin yüksekliği okumanın ±5 cm'si içindeyse hata yok (yuvarlamanın payı ölçülemez);
    dışındaysa ToF'un yüksekliği bölü derinliğin yüksekliği."""
    height = 1.2 + scale.TOF_OFFSET_M
    assert scale.tof_error(1.2, height - 0.049) == 1.0
    assert scale.tof_error(1.2, height + 0.049) == 1.0
    assert scale.tof_error(1.2, 0.8) == pytest.approx(height / 0.8)
    assert scale.tof_error(1.2, 1.5) == pytest.approx(height / 1.5)


def turned(axis: list[float], degrees: float) -> np.ndarray:
    """axis çevresinde degrees kadar dönme (Rodrigues)."""
    k = np.array(axis) / np.linalg.norm(axis)
    cross = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    angle = np.radians(degrees)
    return np.eye(3) + np.sin(angle) * cross + (1 - np.cos(angle)) * cross @ cross


@pytest.mark.parametrize("degrees", [0.0, 1.0, 3.0])
def test_floor_ignores_a_wrong_attitude(degrees: float) -> None:
    """Halı yolu (2026-12-17): yükseklik zemin düzlemine dik uzaklık, gimbalin eğimi yalnız noktaları seçer. Eğim
    birkaç derece kayık da olsa (video ile telemetri arasındaki farkın payı bilinmezken gimbal eğilince) zemin aynı.
    Eskiden gimbalin yukarısına izdüşümle 1,2 m'deki zemin 1°'de ~2 cm, 3°'de ~6 cm kısa çıkıyordu."""
    intrinsics, size = camera()
    truth = scan_pose(0)  # 1,2 m'de, 35° aşağı
    depth = Room().depth(truth, intrinsics, size)
    attitude = truth[:3, :3] @ turned([1.0, 0.0, 0.3], degrees)  # kamerada: çoğu eğim, biraz yuvarlanma
    assert scale.floor_height(depth, intrinsics, attitude, UP) == pytest.approx(1.2, abs=0.002)


def test_a_wrong_attitude_does_not_move_the_carried_scale() -> None:
    """Gecenin hatası (simülasyon, 2026-12-17): aşağı bakışa inen karede (5) eğim 3° kayık. İzdüşümle zemin 1,2 m yerine
    ~1,14 m çıkıyor, taşınan ölçek ~%3 kayıyor ve ToF'un adımı içinde kaldığı için geri dönmüyordu. Düzleme uzaklıkla
    zemin doğru: ölçek kaymaz."""
    intrinsics, size = camera()
    links = chain.Chain(FakeEngine(scan_pose), up=UP, scale=scale.Scale(carry=True))
    for i in range(12):
        truth = scan_pose(i)
        height = float(truth[2, 3])
        attitude = truth[:3, :3] @ turned([1.0, 0.0, 0.0], 3.0) if i == 5 else truth[:3, :3]
        placement = links.add(i, IMAGE, chain.Clues(attitude, None, height, height - scale.TOF_OFFSET_M))
    assert placement.result is not None
    share = float(np.median(placement.result.depth[-1] / Room().depth(truth, intrinsics, size)))
    assert share == pytest.approx(1.0, abs=0.002)


@pytest.mark.parametrize("carry", [False, True])
def test_carried_scale_keeps_every_view_true(carry: bool) -> None:
    """Simülasyondaki hata: yukarı bakan kareler pencereyi kısaltıyor, ToF yalnız zemini gören bakışların ölçeğini
    ölçebiliyor. Taşımasız zincirde çarpan tek, pencerelerin ölçeği farklı: kimi bakışın derinliği %15'ten çok yanlış
    (bu modelde aşağı bakış %21'e dek uzun). Taşımayla ölçek çapalardan gelir, ToF taşınan ölçeği düzeltir: ikinci
    turda her bakışın derinliği gerçeğe %3 içinde. İkisinde de zincir kopmuyor."""
    intrinsics, size = camera()
    links = chain.Chain(ViewBias(), up=UP, scale=scale.Scale(carry=carry))
    shares: dict[int, list[float]] = {}  # bakışın eğimi (°) → derinliğin gerçeğe oranı (ikinci tur)
    verdicts = []
    for i in range(72):
        truth = scan_pose(i)
        height = float(truth[2, 3])
        placement = links.add(i, IMAGE, chain.Clues(truth[:3, :3], None, height, height - scale.TOF_OFFSET_M))
        verdicts.append(placement.verdict)
        if i >= 36 and placement.result is not None:
            share = np.median(placement.result.depth[-1] / Room().depth(truth, intrinsics, size))
            shares.setdefault(round(float(np.degrees(np.arcsin(truth[2, 2])))), []).append(float(share))
    worst = {pitch: max(abs(s - 1) for s in values) for pitch, values in shares.items()}
    assert links.segments == 1
    assert "şüpheli" not in verdicts
    if carry:
        assert max(worst.values()) < 0.03
    else:
        assert max(worst.values()) > 0.15
