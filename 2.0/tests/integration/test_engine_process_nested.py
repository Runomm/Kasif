"""Ekran kartı süreci ve pencere boyu, gerçek Nested'le (Faz 2'nin kapısı; KALITE.md): motor süreci çökünce yeniden
başlar ve süresi ölçülür; belleği taşan pencere küçülerek bütçeye döner. Kareler uçuştan (integration/conftest.py)."""

import contextlib
from collections.abc import Callable, Iterator

import pytest
import torch

from kasif import config
from kasif.engine import Image, Window
from kasif.engine_process import EngineProcess, NestedSpec, warmup_window
from kasif.sizer import BASE_GB, FRAME_GB, SLOW, WindowSizer

pytestmark = [pytest.mark.integration, pytest.mark.gpu, pytest.mark.slow]

RESTART_S = 10.0  # KALITE.md: ekran kartı süreci çökünce yeniden başlama süresi
WINDOW = 6  # taşırılan pencere: arka plan katmanının boyu (karar 0011); bu boyda kare başına hesap hemen hemen sabit
EXCESS_GB = 2.0  # bellek modeline göre pencere kalan belleği bu kadar aşsın. Ölçüm (2026-12-05, 6 kare): aşım 1,0
# GB'ta %10 yavaş (taşma yok), 1,5 GB'ta 2,1–2,3 kat, 2,0 GB'ta 3,5 kat; kartın gücü ~80 W'tan ~45 W'a iniyor (bekliyor)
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
    health = process.health
    assert health.crashes == 1
    assert health.restarts == 1
    record_property("ilk_baslama_s", round(first, 1))
    record_property("yeniden_baslama_s", round(health.start_s, 1))
    record_property("kurulum_s", round(health.load_s, 2))
    record_property("isinma_s", round(health.warmup_s, 2))
    record_property("yeniden_sonra_pencereler_s", [round(after.seconds, 2), round(second.seconds, 2)])
    # Kalırsa süre nerede: kurulum (torch, CUDA, dosya, karta taşıma), ısınma, geri kalanı sürecin açılması
    assert health.start_s <= RESTART_S, (
        f"yeniden başlama {health.start_s:.1f} s: kurulum {health.load_s:.1f} s, ısınma {health.warmup_s:.1f} s "
        f"(ilk başlama {first:.1f} s)"
    )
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


@contextlib.contextmanager
def occupied(gb: float) -> Iterator[None]:
    """Bu süreç (test) ekran kartında gb GB yer tutar: kartı kullanan öteki uygulamaların (ekran, tarayıcı) taklidi."""
    block = torch.ones(int(gb * 2**30), dtype=torch.uint8, device="cuda")
    try:
        yield
    finally:
        del block
        torch.cuda.empty_cache()


def test_overflowing_window_shrinks(
    process: EngineProcess, flight_frames: list[Image], record_property: Property
) -> None:
    """Kart doluysa Windows pencerenin fazlasını sistem belleğine taşır: pencere bozulmaz ama yavaşlar. Üst üste iki
    yavaş pencerede seçici bir kare küçültür. Test taşmayı kendisi kurar: seçicinin bellek modeline göre (taban + kare
    başına GB) 6 karelik pencere kalan belleği EXCESS_GB aşacak kadar kartta yer tutar. Böylece sonuç, ekranı hangi
    kartın sürdüğüne ve öteki uygulamalara bağlı kalmaz. Pencereyi büyüterek taşma kurulamıyor: 8 kareden sonra bellek
    az büyüyor, kare başına süre ise hesaptan artıyor (MOTOR.md, "Pencere boyu seçici"). Küçülmenin mantığı
    donanımsız da sınanır (unit/test_sizer.py)."""
    best = best_per_frame(process, flight_frames)  # son pencere 3 kare: 6'ya geçerken motor boş parçalarını bırakır
    load = max(0.0, process.health.available_gb - (BASE_GB + WINDOW * FRAME_GB) + EXCESS_GB)
    sizer = WindowSizer(WINDOW, best=best)
    seen = []
    with occupied(load):
        for k in range(6):
            size = sizer.size
            seconds = process.run(window(flight_frames, 10 * k, size)).seconds
            seen.append((size, round(seconds, 2)))
            sizer.observe(size, seconds)
    record_property("yuk_gb", round(load, 2))
    record_property("pencereler", seen)
    assert sizer.size <= WINDOW - 2, (load, seen)
