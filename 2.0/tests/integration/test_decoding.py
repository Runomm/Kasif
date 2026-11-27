"""Gerçek kayıtların çözülmesi: drone'un akışında her paket hemen tek bir kare verir.

Bütün kayıtların bütün paketleri (111 922) bir kez çözülüp ölçüldü (docs/bilesenler/COZUCU.md); bu test her kaydın
başını denetler, çünkü hepsini çözmek ~4 dakika sürer ve kayıtlar değişmez."""

import itertools

import pytest

from kasif import recording
from kasif.decoder import Decoder

pytestmark = pytest.mark.integration


def test_each_packet_gives_one_frame_at_once(recordings: list[recording.Recording]) -> None:
    """İlk 90 paket (3 I-kare): her paket hemen tek kare verir, kare paketin numarasını taşır; I-kare işareti
    FFmpeg'in kare türüyle aynı."""
    videos = [rec for rec in recordings if rec.packets is not None and rec.codec is not None]
    assert videos
    for rec in videos:
        assert rec.packets is not None
        assert rec.codec is not None
        decoder = Decoder(rec.codec)
        for index, payload in itertools.islice(rec.payloads(), 90):
            frames = decoder.decode(index, payload)
            assert [frame.pts for frame in frames] == [index], (rec.path.name, index)
            assert (frames[0].width, frames[0].height) == (rec.packets.width, rec.packets.height)
            assert frames[0].key_frame == rec.packets.keyframe[index], (rec.path.name, index)
