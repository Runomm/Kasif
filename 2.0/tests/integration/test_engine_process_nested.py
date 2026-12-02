"""Ekran kartı süreci ve pencere boyu, gerçek Nested'le (Faz 2'nin kapısı; KALITE.md): motor süreci çökünce yeniden
başlar ve süresi ölçülür; belleği taşan pencere küçülerek bütçeye döner. Kareler uçuştan (integration/conftest.py)."""

from collections.abc import Callable, Iterator

import pytest

from kasif import config
from kasif.engine import Image, Window
from kasif.engine_process import EngineProcess, NestedSpec, warmup_window
from kasif.sizer import SLOW, WindowSizer

pytestmark = [pytest.mark.integration, pytest.mark.gpu, pytest.mark.slow]

RESTART_S = 10.0  # KALITE.md: ekran kartı süreci çökünce yeniden başlama süresi
Property = Callable[[str, object], None]  # pytest'in record_property'si: değeri test raporuna (JUnit XML) yazar


@pytest.fixture(scope="module")
def process() -> Iterator[EngineProcess]:
    process = EngineProcess(NestedSpec(config.load().models), warmup=warmup_window())
    process.start()
    yield process
    process.close()


def window(frames: list[Image], start: int, count: int) -> Window:
    """start'tan count kare (kareler bitince baştan)."""
    return Window([frames[(start + k) % len(frames)] for k in range(count)], list(range(start, start + count)))


def test_process_restarts_after_a_crash(
    process: EngineProcess, flight_frames: list[Image], record_property: Property
) -> None:
    first = process.health.start_s
    assert process.run(window(flight_frames, 0, 3)).depth.shape == (3, 280, 504)
    assert process._process is not None
    process._process.kill()  # sürücü çökmesinin taklidi
    process._process.join()
    after = process.run(window(flight_frames, 3, 3))  # yeniden başlatır; ısınmış motorda ilk pencere
    assert after.ids == [3, 4, 5]
    second = process.run(window(flight_frames, 6, 3))
    assert process.health.crashes == 1
    assert process.health.restarts == 1
    record_property("ilk_baslama_s", round(first, 1))
    record_property("yeniden_baslama_s", round(process.health.start_s, 1))
    record_property("isinma_s", round(process.health.warmup_s, 2))
    record_property("yeniden_sonra_pencereler_s", [round(after.seconds, 2), round(second.seconds, 2)])
    assert process.health.start_s <= RESTART_S, f"yeniden başlama {process.health.start_s:.1f} s"
    assert after.seconds < 1.5 * second.seconds  # ısınmasız ilk pencere iki kat sürüyordu


def best_per_frame(process: EngineProcess, frames: list[Image]) -> float:
    """Isınmış 3 karelik pencerede kare başına süre, s: seçicinin karşılaştırma noktası."""
    process.run(window(frames, 0, 3))
    return min(process.run(window(frames, 3 * k, 3)).seconds / 3 for k in range(1, 3))


def test_memory_rule_picks_a_window_that_does_not_overflow(
    process: EngineProcess, flight_frames: list[Image], record_property: Property
) -> None:
    """Başlarken boy, motorun bildirdiği kullanılabilir belleğe göre seçilir; o boydaki pencereler taşmamalı."""
    best = best_per_frame(process, flight_frames)
    size = WindowSizer(10).fit(process.health.available_gb)
    seconds = [process.run(window(flight_frames, 10 * k, size)).seconds for k in range(4)]
    record_property("kullanilabilir_gb", round(process.health.available_gb, 2))
    record_property("secilen_boy", size)
    record_property("sureler", [round(x, 2) for x in seconds])
    assert 3 <= size < 10
    assert min(seconds) / size <= SLOW * best, (size, seconds, best)


def test_overflowing_window_shrinks(
    process: EngineProcess, flight_frames: list[Image], record_property: Property
) -> None:
    """10 kare bu kartın belleğine sığmaz (uçuş karelerinde 6 sığıyor, 8 taşıyor): taşan pencere kare başına en iyi
    sürenin SLOW katını aşar; üst üste iki taşmada pencere bir kare küçülür. 10 ve 9 kare her zaman taşıyor; 6 pencerede
    en az 8'e inmeli. Nereye kadar ineceği öteki uygulamaların ekran kartını ne kadar kullandığına bağlı (ölçüm
    2026-12-01: 8 ile 5 arası); bu yüzden yalnız küçülme sınanır."""
    sizer = WindowSizer(10, best=best_per_frame(process, flight_frames))
    seen = []
    for k in range(6):
        size = sizer.size
        seconds = process.run(window(flight_frames, 10 * k, size)).seconds
        seen.append((size, round(seconds, 2)))
        sizer.observe(size, seconds)
    record_property("pencereler", seen)
    assert sizer.size <= 8, seen
