"""Nested motoru gerçek ağırlıkla (Faz 2'nin kapısı; KALITE.md): uçuşun 1280 × 720'lik kareleriyle biçimler, süre ve
bellek bütçesi, kamera bilgisiyle de bilgisiz de. Kareler uçuştan (integration/conftest.py)."""

from collections.abc import Callable, Iterator

import numpy as np
import pytest
import torch

from kasif import config
from kasif.engine import Floats, Image, Result, Window
from kasif.nested import NestedEngine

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
    """Kalibrasyon yok (Faz 3); kamera bilgisi olarak Nested'in ilk pencerede bulduğu kamera, görüntünün boyuna
    çevrilerek verilir. Bilinen kamera kullanılmalı ve süre bütçede kalmalı."""
    found = engine.run(Window(frames[:3], [0, 1, 2])).intrinsics[0]
    known = np.diag([1280 / 504, 720 / 280, 1.0]) @ found
    results = run_windows(engine, frames, known)
    assert np.allclose(results[0].intrinsics, found, rtol=1e-2)  # bf16'da yuvarlanabilir
    seconds = [r.seconds for r in results]
    record_property("kamerayla_p95_s", round(float(np.percentile(seconds, 95)), 3))
    assert np.percentile(seconds, 95) <= BUDGET_S, seconds
    # Metrik ölçek odakla orantılı (DA3: derinlik × odak / 300): derinlik, odakların oranıyla değişmeli
    unknown = engine.run(Window(frames[3:6], [3, 4, 5]))
    given = engine.run(Window(frames[3:6], [3, 4, 5], known))
    expected = focal(given.intrinsics) / focal(unknown.intrinsics)
    assert float(np.median(given.depth / unknown.depth)) == pytest.approx(expected, rel=0.05)
