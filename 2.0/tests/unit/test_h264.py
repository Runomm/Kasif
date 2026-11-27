"""kasif.h264: drone'un fişini (frame_num) okuyan ayrıştırıcı. libx264'ün ürettiği akışlarla ve bozuk paketlerle."""

import re

import pytest

from kasif import h264


def pictures(packets: list[bytes]) -> list[h264.Picture]:
    parser = h264.Parser()
    return [parser.picture(packet) for packet in packets]


def test_tickets_count_up_and_restart_at_each_i_frame(encode_h264) -> None:
    """Drone'unki gibi bir akış: her kare referans; fiş I-karede 0'dan başlar, birer artar ve 16'da başa sarar."""
    result = pictures(encode_h264(30, gop=20))
    assert [p.idr for p in result] == [i % 20 == 0 for i in range(30)]
    assert [p.frame_num for p in result] == [(i % 20) % 16 for i in range(30)]
    assert {(p.max_frame_num, p.reference) for p in result} == {(16, True)}


def test_high_444_profile(encode_h264) -> None:
    """High 4:4:4 profilinin SPS'inde sayaçtan önce renk biçimi alanları var; okuyucu onları geçer."""
    packets = encode_h264(14, pix_fmt="yuv444p", options={"profile": "high444"})
    assert packets[0][5] == 244  # profil: High 4:4:4
    assert [p.frame_num for p in pictures(packets)] == [i % 12 for i in range(14)]


def test_b_frames_are_not_references(encode_h264) -> None:
    """B-kareye hiçbir kare dayanmaz; fişi, kendinden sonra gelen referans kareninkiyle aynıdır."""
    packets = encode_h264(8, b_frames=2, options={"preset": "veryfast", "tune": "film"}, params="b-pyramid=none")
    assert [(p.frame_num, p.reference) for p in pictures(packets)] == [
        (0, True),
        (1, True),
        (2, False),
        (2, False),
        (2, True),
        (3, False),
        (3, False),
        (3, True),
    ]


def test_frame_in_several_slices_is_one_picture(encode_h264) -> None:
    """Bir kare birkaç dilimle kodlanabilir; paket yine tek kare sayılır. Yalnız ikinci dilim gelirse paket karenin
    ortasından başlıyordur."""
    packets = encode_h264(3, params="slices=2")
    parser = h264.Parser()
    assert [parser.picture(packet).frame_num for packet in packets] == [0, 1, 2]
    last_slice = packets[2][[m.start() for m in re.finditer(rb"\x00\x00\x01", packets[2])][-1] :]
    with pytest.raises(h264.ParseError, match="ortasından"):
        parser.picture(last_slice)


def test_two_frames_in_one_packet(encode_h264) -> None:
    packets = encode_h264(3)
    parser = h264.Parser()
    parser.picture(packets[0])
    with pytest.raises(h264.ParseError, match="ikinci bir kare"):
        parser.picture(packets[1] + packets[2])


def test_slice_before_its_parameter_sets(encode_h264) -> None:
    """SPS ve PPS ilk I-karenin paketinde gelir; ondan önceki dilimin fişi okunamaz."""
    with pytest.raises(h264.ParseError, match="henüz gelmedi"):
        h264.Parser().picture(encode_h264(2)[1])


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b"", "dilimi yok"),
        (b"\xde\xad\xbe\xef" * 4, "dilimi yok"),
        (b"\x00\x00\x00\x01\x67\x64", "erken bitti"),  # yarım SPS
        (b"\x00\x00\x00\x01\x68" + bytes(5), "geçersiz"),  # PPS: 40 sıfır bit
        # Drone'un kullanmadığı iki seçenek; elle kurulmuş High profil SPS'leri
        (b"\x00\x00\x00\x01\x67\x64\x00\x1f\xad\x00", "nicemleme tablosu"),  # 4:2:0, tablo bayrağı 1
        (b"\x00\x00\x00\x01\x67\xf4\x00\x1f\x92\x00", "ayrı renk"),  # 4:4:4, ayrı düzlem bayrağı 1
    ],
)
def test_broken_packets(payload: bytes, message: str) -> None:
    with pytest.raises(h264.ParseError, match=message):
        h264.Parser().picture(payload)


def test_emulation_prevention_bytes_are_removed() -> None:
    """Kodlayıcı, veride başlangıç kodu belirmesin diye 00 00'dan sonra 03 ekler; okurken çıkarılır."""
    assert h264._rbsp(b"\x00\x00\x03\x01\x00\x00\x03\x00\x00\x03") == b"\x00\x00\x01\x00\x00\x00\x00"
