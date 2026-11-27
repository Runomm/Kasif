"""Gerçek kayıtlar (git dışındaki kayıt klasörü, ayar: paths.recordings): okuyucu hepsini hasarsız okur; bayt
sayılarıyla ayrılan her paket tek ve tam bir karedir ve drone'un fişi hiç atlamaz."""

import itertools

import pytest

from kasif import h264, protocol, recording
from kasif.guard import Guard

pytestmark = pytest.mark.integration


def test_every_recording_reads_without_damage(recordings: list[recording.Recording]) -> None:
    assert recordings
    assert {rec.path.name: rec.warnings for rec in recordings if rec.warnings} == {}


def test_video_is_h264_720p(recordings: list[recording.Recording]) -> None:
    videos = [rec for rec in recordings if rec.packets is not None]
    assert videos
    for rec in videos:
        assert rec.packets is not None
        assert rec.codec == "h264"
        assert (rec.packets.width, rec.packets.height) == (1280, 720)
        assert rec.packets.size.max() < protocol.MAX_FRAME_BYTES


def check_frames(rec: recording.Recording, limit: int | None) -> list[tuple[str, int]]:
    """Her paket başlangıç koduyla başlar ve tek, tam bir karedir: fiş okuyucu yarım kareyi ve iki kareyi reddeder.
    I-kare yalnız I-kare işaretli pakette. Kayıp kare korumasının bulduğu kayıpları (neden, atılan kare) verir."""
    assert rec.packets is not None
    parser, guard = h264.Parser(), Guard()
    for index, payload in itertools.islice(rec.payloads(), limit):
        assert payload.startswith(b"\x00\x00\x00\x01"), (rec.path.name, index)
        picture = parser.picture(payload)
        assert picture.idr == rec.packets.keyframe[index], (rec.path.name, index)
        guard.check(float(rec.packets.t_bridge[index]), picture)
    return [(loss.reason, loss.frames) for loss in guard.losses]


def test_packets_are_whole_frames(recordings: list[recording.Recording]) -> None:
    for rec in recordings:
        if rec.packets is not None:
            assert check_frames(rec, 100) == [], rec.path.name


@pytest.mark.slow
def test_every_packet_is_a_whole_frame_and_none_is_lost(recordings: list[recording.Recording]) -> None:
    """111 922 paketin hiçbirinde fiş atlamıyor: kayıp kare yok. Boşluk kuralı yalnız bir kayıttaki iki duraklamada
    tetikleniyor: kareler 1,3–2,5 s geç gelmiş ama kaybolmamış; sonraki I-kareye kadar 26 kare gereksiz yere atılıyor.
    Güvenli yönde bir bedel (docs/bilesenler/KORUMA.md)."""
    losses = {rec.path.name: check_frames(rec, None) for rec in recordings if rec.packets is not None}
    assert {name: found for name, found in losses.items() if found} == {
        "20261105_204347_039": [
            ("1337 ms boşluk ve ardından I-kare değil", 9),
            ("1345 ms boşluk ve ardından I-kare değil", 17),
        ]
    }
