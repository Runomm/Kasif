"""kasif.guard: kayıp kare korumasının kuralları, elle kurulmuş fiş dizileriyle. Kareler 33 ms arayla gelir; sayaç
drone'daki gibi 16'da başa sarar."""

import logging

import pytest

from kasif.guard import GAP_MS, Guard, Loss
from kasif.h264 import Picture

IDR = Picture(0, 16, idr=True, reference=True)


def p(frame_num: int, reference: bool = True) -> Picture:
    return Picture(frame_num % 16, 16, idr=False, reference=reference)


def feed(guard: Guard, frames: list[Picture], gaps: dict[int, float] | None = None) -> list[bool]:
    """Kareleri sırayla verir; gaps: {kare sırası: önceki kareden bu yana geçen ms} (varsayılan 33)."""
    t, result = 0.0, []
    for index, picture in enumerate(frames):
        t += (gaps or {}).get(index, 33.0)
        result.append(guard.check(t, picture))
    return result


def test_continuous_stream_is_all_usable() -> None:
    """Fiş 15'ten sonra 0'a döner; bu kayıp değildir."""
    guard = Guard()
    assert all(feed(guard, [IDR] + [p(n) for n in range(1, 40)]))
    assert (guard.losses, guard.dropped) == ([], 0)


def test_stream_must_start_with_an_i_frame() -> None:
    """İlk I-kareden önce gelen kareler çözülemez; kayıp olarak sayılır."""
    guard = Guard()
    assert feed(guard, [p(5), p(6), IDR, p(1)]) == [False, False, True, True]
    assert guard.losses == [Loss(33.0, "akışın başında I-kare yok", 2)]


def test_skipped_ticket_drops_frames_until_the_next_i_frame() -> None:
    """3 numaralı kare yolda kayboldu: 4, 5 ve 6 ona dayandığı için bozuk çözülürdü."""
    guard = Guard()
    assert feed(guard, [IDR, p(1), p(2), p(4), p(5), p(6), IDR, p(1)]) == [
        True,
        True,
        True,
        False,
        False,
        False,
        True,
        True,
    ]
    assert guard.losses == [Loss(4 * 33.0, "fiş atladı: 3 beklenirken 4", 3)]
    assert guard.dropped == 3


def test_lost_i_frame() -> None:
    """I-kare kaybolursa sonraki P-kare yeni zincirin parçasıdır; fiş bir önceki zincire uymaz."""
    guard = Guard()
    assert feed(guard, [IDR, *(p(n) for n in range(1, 13)), p(1)])[-1] is False
    assert guard.losses[0].reason == "fiş atladı: 13 beklenirken 1"


def test_hidden_loss_of_sixteen_frames_is_caught_by_the_gap() -> None:
    """Tam 16 kare kaybolursa fiş kesintisiz görünür (3'ten sonra yine 4 gelir); ama araya 17 × 33 = 561 ms girer."""
    guard = Guard()
    assert feed(guard, [IDR, p(1), p(2), p(3), p(4), p(5)], gaps={4: 17 * 33.0}) == [True] * 4 + [False, False]
    assert guard.losses[0].reason == "561 ms boşluk ve ardından I-kare değil"


@pytest.mark.parametrize("gap", [445.0, GAP_MS])
def test_late_frames_are_not_a_loss(gap: float) -> None:
    """Sınıra kadar olan boşluk kayıp sayılmaz: kareler geç gelmiş olabilir (kayıtlarda 445 ms'lik örnek var)."""
    guard = Guard()
    assert all(feed(guard, [IDR, p(1), p(2), p(3)], gaps={2: gap}))


def test_gap_before_an_i_frame_is_not_a_loss() -> None:
    """Köprü kareleri atınca I-kareyi bekler; I-kareyle süren akışta bozulma olmaz."""
    guard = Guard()
    assert all(feed(guard, [IDR, p(1), IDR, p(1)], gaps={2: 7000.0}))


def test_non_reference_frames_share_a_ticket() -> None:
    """B-kare referans değil; fişi bir sonraki referans kareyle aynı olabilir."""
    guard = Guard()
    frames = [IDR, p(1), p(2, reference=False), p(2, reference=False), p(2), p(3, reference=False), p(3)]
    assert all(feed(guard, frames))


def test_failed_frame_waits_for_the_next_i_frame() -> None:
    """Çözülemeyen kareye sonrakiler dayanır; onlar da I-kareye kadar kullanılmaz. Kayıp zaten sürerken gelen hata
    yeni bir kayıp açmaz."""
    guard = Guard()
    assert guard.check(0.0, IDR)
    guard.fail(33.0, "paket 1 çözülemedi")
    guard.fail(66.0, "paket 2 çözülemedi")
    assert feed(guard, [p(3), IDR]) == [False, True]
    assert guard.losses == [Loss(33.0, "paket 1 çözülemedi", 3)]


def test_losses_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="kasif.guard"):
        feed(Guard(), [IDR, p(1), p(3), p(4), IDR])
    assert [record.levelname for record in caplog.records] == ["WARNING", "INFO"]
    assert "fiş atladı: 2 beklenirken 3" in caplog.records[0].getMessage()
    assert caplog.records[1].getMessage() == "kayıp bitti: 2 kare kullanılmadı (fiş atladı: 2 beklenirken 3)"
