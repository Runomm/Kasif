"""kasif.decoder: PyAV'ın kodlayıcısıyla üretilen küçük sentetik akışlarla. Her kare düz bir renk; değeri, karenin
kaynaktaki sırasını söyler (20 × sıra + 10). Böylece çözülen karenin hangi paketten çıktığı içeriğinden denetlenir."""

import re
from fractions import Fraction

import av
import numpy as np
import pytest

from kasif.decoder import DecodeError, Decoder

FAST = {"preset": "ultrafast", "tune": "zerolatency"}  # B-kare yok: drone'un akışı gibi


def encode(
    count: int, codec: str = "libx264", options: dict[str, str] = FAST, b_frames: int = 0
) -> list[tuple[bytes, int]]:
    """count kareyi kodlar. Paketleri çözme sırasıyla (bayt, taşıdığı karenin kaynak sırası) olarak döndürür.
    Her 6 karede bir I-kare."""
    context = av.CodecContext.create(codec, "w")
    assert isinstance(context, av.VideoCodecContext)
    context.width, context.height, context.pix_fmt = 64, 48, "yuv420p"
    context.time_base = Fraction(1, 30)
    context.gop_size = 6
    context.max_b_frames = b_frames
    context.options = options
    packets: list[av.Packet] = []
    for index in range(count):
        frame = av.VideoFrame.from_ndarray(np.full((48, 64, 3), 20 * index + 10, np.uint8), format="rgb24")
        frame.pts = index
        packets += context.encode(frame)
    packets += context.encode(None)
    return [(bytes(packet), int(packet.pts or 0)) for packet in packets]


def value(frame: av.VideoFrame) -> int:
    return int(frame.to_ndarray(format="rgb24")[0, 0, 0])


@pytest.mark.parametrize(
    ("codec", "encoder", "options"),
    [("h264", "libx264", FAST), ("hevc", "libx265", {**FAST, "x265-params": "log-level=none"})],
)
def test_each_packet_gives_its_frame_at_once(codec: str, encoder: str, options: dict[str, str]) -> None:
    """B-karesiz akışta her paket hemen tam bir kare verir; kare, paketin numarasını taşır."""
    decoder = Decoder(codec)
    for index, (payload, _) in enumerate(encode(10, encoder, options)):
        frames = decoder.decode(index, payload)
        assert [frame.pts for frame in frames] == [index]
        assert (frames[0].width, frames[0].height) == (64, 48)
        assert value(frames[0]) == pytest.approx(20 * index + 10, abs=3)
    assert decoder.flush() == []


def test_held_frames_still_point_to_their_packets() -> None:
    """B-kareli akışta çözücü kareleri bekletir ve gösterim sırasıyla verir. Karenin pts'i yine çıktığı paketin
    numarasıdır: içeriği, o paketin taşıdığı kaynak kareninkiyle aynı."""
    packets = encode(10, options={"preset": "fast"}, b_frames=2)
    source = [index for _, index in packets]  # her paketteki karenin kaynak sırası
    assert source != sorted(source)  # paketler gösterim sırasında değil: akışta B-kare var
    decoder = Decoder("h264")
    first = decoder.decode(0, packets[0][0])
    later = [frame for index, (payload, _) in enumerate(packets[1:], 1) for frame in decoder.decode(index, payload)]
    out = first + later + decoder.flush()
    assert first == []  # çözücü ilk kareyi bekletti
    assert sorted(frame.pts for frame in out) == list(range(len(packets)))  # her paketten tam bir kare
    for frame in out:
        assert value(frame) == pytest.approx(20 * source[frame.pts] + 10, abs=3)
    assert [source[frame.pts] for frame in out] == sorted(source)  # gösterim sırası


def test_packets_before_an_i_frame_raise_and_decoding_recovers() -> None:
    """I-kare kaçarsa sonraki P-kareler çözülemez; çözücü bir sonraki I-karede kendiliğinden toparlanır."""
    packets = encode(10)
    decoder = Decoder("h264")
    for index in range(1, 6):
        with pytest.raises(DecodeError, match=re.escape(f"paket {index} çözülemedi")):
            decoder.decode(index, packets[index][0])
    assert [frame.pts for frame in decoder.decode(6, packets[6][0])] == [6]


@pytest.mark.parametrize("payload", [b"\xde\xad\xbe\xef" * 10, b"\x00\x00\x00\x01\x67" + b"\xff" * 20])
def test_garbage_raises_and_decoding_recovers(payload: bytes) -> None:
    decoder = Decoder("h264")
    with pytest.raises(DecodeError):
        decoder.decode(0, payload)
    assert [frame.pts for frame in decoder.decode(1, encode(1)[0][0])] == [1]


@pytest.mark.parametrize(("codec", "message"), [("aac", "video kodeki değil: aac"), ("yok-boyle", "yok-boyle")])
def test_codec_must_be_a_known_video_codec(codec: str, message: str) -> None:
    with pytest.raises(ValueError, match=re.escape(message)):
        Decoder(codec)
