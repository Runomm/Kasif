"""Kayıp kare koruması drone'un kendi akışında: gerçek bir kayıttan bilerek kare düşürülür (hata enjeksiyonu).

Görüntüler yalnız bellekte karşılaştırılır; hiçbir yere yazılmaz."""

import itertools

import numpy as np
import pytest

from kasif import h264, recording
from kasif.decoder import Decoder
from kasif.source import Assembler, RecordingSource

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def gop(recordings: list[recording.Recording]) -> tuple[list[bytes], list[float]]:
    """Bir kaydın ilk 30 paketi: 0 ve 29 I-kare, aradakiler P-kare. Kareler arası zaman, 16 kare kaybolunca en az
    500 ms'lik boşluk bırakacak kadar düzenli (kayıtlarda konumların %99,96'sı böyle)."""
    for rec in recordings:
        if rec.packets is None:
            continue
        key, t = rec.packets.keyframe, rec.packets.t_bridge
        if len(t) > 30 and key[0] and key[29] and not key[1:29].any() and t[21] - t[4] > 500:
            payloads = [payload for _, payload in itertools.islice(rec.payloads(), 30)]
            return payloads, [float(x) for x in t[:30]]
    pytest.skip("uygun kayıt yok")


def decode(payloads: list[bytes]) -> list[np.ndarray]:
    decoder = Decoder("h264")
    return [decoder.decode(i, payload)[0].to_ndarray(format="rgb24") for i, payload in enumerate(payloads)]


def usable(payloads: list[bytes], times: list[float], lost: set[int]) -> tuple[list[bool], Assembler]:
    assembler = Assembler()
    frames = [f for i in range(30) if i not in lost for f in assembler.packet(i, times[i], payloads[i])]
    frames += assembler.finish()
    return [f.usable for f in frames], assembler


def test_lost_frame_corrupts_the_drone_stream_silently(gop: tuple[list[bytes], list[float]]) -> None:
    """Kare 5 kaybolunca çözücü sonrakileri hatasız, ama yanlış çözer; koruma 6–28'i ayırır. 29 I-kare: temiz."""
    payloads, times = gop
    clean = decode(payloads)
    damaged = decode(payloads[:5] + payloads[6:])  # hata yok
    differences = [int(np.abs(clean[i].astype(int) - damaged[i - 1]).max()) for i in range(6, 30)]
    assert any(differences[:-1])  # 6–28: en az biri yanlış
    assert differences[-1] == 0  # 29: I-kareyle düzeldi
    flags, assembler = usable(payloads, times, {5})
    assert flags == [True] * 5 + [False] * 23 + [True]
    assert assembler.guard.losses[0].reason == "fiş atladı: 5 beklenirken 6"


def test_hidden_loss_of_sixteen_frames_is_caught(gop: tuple[list[bytes], list[float]]) -> None:
    """5–20 kaybolunca 21'in fişi kesintisiz görünür (sayaç 16'da başa sarar); boşluk kuralı yakalar."""
    payloads, times = gop
    parser = h264.Parser()
    tickets = [parser.picture(payload).frame_num for payload in payloads]
    assert tickets[21] == (tickets[4] + 1) % 16  # fişten görünmüyor
    flags, assembler = usable(payloads, times, set(range(5, 21)))
    assert flags == [True] * 5 + [False] * 8 + [True]
    assert assembler.guard.losses[0].reason.endswith("ms boşluk ve ardından I-kare değil")


def test_recording_source_on_a_real_flight(recordings: list[recording.Recording]) -> None:
    """Gerçek bir uçuşun ilk 300 karesi: hepsi kullanılabilir ve açılarıyla gelir."""
    rec = next(rec for rec in recordings if rec.packets is not None and len(rec.packets) > 300)
    frames = list(itertools.islice(RecordingSource(rec), 300))
    assert [f.index for f in frames] == list(range(300))
    assert all(f.usable for f in frames)
    assert sum(f.attitude is not None and f.gimbal is not None for f in frames) >= 295
