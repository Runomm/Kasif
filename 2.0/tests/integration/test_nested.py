"""Nested motoru gerçek ağırlıkla (Faz 2'nin kapısı; KALITE.md): uçuşun 1280 × 720'lik kareleriyle biçimler, süre ve
bellek bütçesi, kamera bilgisiyle de bilgisiz de. Kareler uçuştan (integration/conftest.py)."""

from collections.abc import Callable, Iterator

import numpy as np
import pytest
import torch

from kasif import config
from kasif.engine import Floats, Image, Result, Window
from kasif.nested import CLAMP, NestedEngine

pytestmark = [pytest.mark.integration, pytest.mark.gpu, pytest.mark.slow]

BUDGET_S = 0.7  # KALITE.md: 3 karelik pencerenin süresi, p95
BUDGET_GB = 7.0  # KALITE.md: en yüksek ekran kartı belleği
WINDOWS = 12  # ısınmadan sonra ölçülen pencere
Property = Callable[[str, object], None]  # pytest'in record_property'si: değeri test raporuna (JUnit XML) yazar


@pytest.fixture(scope="module")
def frames(flight_frames: list[Image]) -> list[Image]:
    return flight_frames[: 3 * (WINDOWS + 1)]


@pytest.fixture(scope="module")
def engine() -> Iterator[NestedEngine]:
    engine = NestedEngine(config.load().models)
    yield engine
    engine.close()


def run_windows(engine: NestedEngine, frames: list[Image], intrinsics: Floats | None = None) -> list[Result]:
    """Kareleri 3'erli pencerelerle motordan geçirir; ilki ısınma, sayılmaz."""
    results = []
    for start in range(0, len(frames) - 2, 3):
        results.append(engine.run(Window(frames[start : start + 3], list(range(start, start + 3)), intrinsics)))
    return results[1:]


def focal(intrinsics: Floats) -> float:
    """DA3'ün metrik ölçeklemede kullandığı odak: (fx + fy) / 2, karelerin ortalaması."""
    return float(np.mean((intrinsics[:, 0, 0] + intrinsics[:, 1, 1]) / 2))


def test_results_have_the_documented_shapes(engine: NestedEngine, frames: list[Image]) -> None:
    result = engine.run(Window(frames[:3], [7, 8, 9]))
    assert result.ids == [7, 8, 9]
    assert result.size == (504, 280)
    assert result.depth.shape == (3, 280, 504)
    assert result.confidence.shape == (3, 280, 504)
    assert np.all(np.isfinite(result.depth))
    assert np.all(result.depth > 0)
    assert np.allclose(result.poses[0], np.eye(4), atol=1e-5)  # ilk karenin kamerası
    assert np.allclose(result.poses[:, 3], [0, 0, 0, 1])
    rotations = result.poses[:, :3, :3]
    assert np.allclose(rotations @ rotations.transpose(0, 2, 1), np.eye(3), atol=1e-4)
    assert np.all((result.intrinsics[:, 0, 0] > 200) & (result.intrinsics[:, 0, 0] < 800))  # 504 piksel genişlikte
    assert 3.0 < engine.available_gb() < 8.0


def test_fingerprints_belong_to_each_frame_alone(engine: NestedEngine, frames: list[Image]) -> None:
    """Parmak izi (Faz 5; kasif.loop): kare başına birim uzunlukta bir vektör, metrik koldan. O kol kareleri tek tek
    işler: aynı karenin izi hangi pencerede olursa olsun aynı (16 bitlik sayıların gürültüsü kadar farkla); komşu iki
    kare birbirine uzak bir kareden daha benzer."""
    first = engine.run(Window(frames[:3], [0, 1, 2]))
    second = engine.run(Window([frames[2], frames[30], frames[31]], [2, 30, 31]))
    assert first.fingerprints is not None
    assert second.fingerprints is not None
    assert first.fingerprints.shape == (3, 1024)
    assert np.allclose(np.linalg.norm(first.fingerprints, axis=1), 1.0, atol=1e-4)
    assert float(first.fingerprints[2] @ second.fingerprints[0]) > 0.99
    assert float(first.fingerprints[1] @ first.fingerprints[2]) > float(first.fingerprints[2] @ second.fingerprints[2])


def test_budget_without_camera_information(
    engine: NestedEngine, frames: list[Image], record_property: Property
) -> None:
    torch.cuda.reset_peak_memory_stats()
    results = run_windows(engine, frames)
    seconds = [r.seconds for r in results]
    reserved = torch.cuda.max_memory_reserved() / 2**30
    record_property("p95_s", round(float(np.percentile(seconds, 95)), 3))
    record_property("tepe_ayrilan_gb", round(max(r.peak_gb for r in results), 2))
    record_property("tepe_tutulan_gb", round(reserved, 2))
    assert np.percentile(seconds, 95) <= BUDGET_S, seconds
    assert max(r.peak_gb for r in results) <= BUDGET_GB
    assert reserved <= BUDGET_GB


def test_budget_with_camera_information(engine: NestedEngine, frames: list[Image], record_property: Property) -> None:
    """Kamera bilgisiyle de süre bütçede kalır. Mini 3'ün kalibrasyonu yerine Nested'in ilk pencerede bulduğu kamera,
    görüntünün boyuna çevrilerek verilir: süre kameranın değerine bağlı değil."""
    found = engine.run(Window(frames[:3], [0, 1, 2])).intrinsics[0]
    known = np.diag([1280 / 504, 720 / 280, 1.0]) @ found
    seconds = [r.seconds for r in run_windows(engine, frames, known)]
    record_property("kamerayla_p95_s", round(float(np.percentile(seconds, 95)), 3))
    assert np.percentile(seconds, 95) <= BUDGET_S, seconds


@pytest.mark.parametrize("factor", [1.03, 0.7, 1.5])  # bandın içi; Nested'in odağı +%43 (yere dik bakış gibi); −%33
def test_focal_is_clamped_around_the_known_camera(engine: NestedEngine, frames: list[Image], factor: float) -> None:
    """Bilinen kamera Nested'in kamerasının yerine geçmez: Nested'in odağı bilinenin ±%10'u içindeyse kalır, dışındaysa
    sınıra çekilir; merkez Nested'in (CLAMP; MOTOR.md, "Kamera bilgisi verilirse"). Metrik ölçek odakla orantılı
    (DA3: derinlik × odak / 300): derinlik odakların oranıyla değişir."""
    unknown = engine.run(Window(frames[3:6], [3, 4, 5]))
    known = np.diag([1280 / 504, 720 / 280, 1.0]) @ unknown.intrinsics[0]
    known[:2, :2] *= factor
    given = engine.run(Window(frames[3:6], [3, 4, 5], known))
    own, reference = unknown.intrinsics[:, 0, 0], factor * unknown.intrinsics[0, 0, 0]
    expected = reference * np.clip(own / reference, 1 / (1 + CLAMP), 1 + CLAMP)
    assert given.intrinsics[:, 0, 0] == pytest.approx(expected, rel=1e-2)  # bf16'da yuvarlanabilir
    assert given.intrinsics[:, :2, 2] == pytest.approx(unknown.intrinsics[:, :2, 2], rel=1e-2)
    ratio = focal(given.intrinsics) / focal(unknown.intrinsics)
    assert float(np.median(given.depth / unknown.depth)) == pytest.approx(ratio, rel=0.05)


def test_depth_only_head_matches_the_full_head(engine: NestedEngine, frames: list[Image]) -> None:
    """Göreli dalın başlığı ışın kolu olmadan çalışır (kasif.nested._depth_only): derinlik ve güven, DA3'ün tam
    başlığınınkiyle bit bit aynı."""
    head = engine.net.da3.head
    captured: dict[str, object] = {}
    hook = head.register_forward_pre_hook(lambda m, a, k: captured.setdefault("in", (a, k)), with_kwargs=True)
    try:
        engine.run(Window(frames[:3], [0, 1, 2]))
    finally:
        hook.remove()
    args, kwargs = captured["in"]  # type: ignore[misc]
    feats, height, width = args[0], args[1], args[2]
    start = kwargs.get("patch_start_idx", 0)
    b, s, n, c = feats[0][0].shape
    flat = [f[0].reshape(b * s, n, c).float() for f in feats]
    with torch.inference_mode(), torch.autocast("cuda", enabled=False):
        full = type(head)._forward_impl(head, flat, height, width, start)
        pruned = head._forward_impl(flat, height, width, start)
    assert set(pruned) == {"depth", "depth_conf"}
    for key in pruned:
        assert torch.equal(full[key], pruned[key]), key
