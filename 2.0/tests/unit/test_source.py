"""kasif.source: kaynağın kareleri, açıların ara değerlenmesi ve kayıp kare koruması. Sentetik kayıtlarla: kareler
30 kare/s, telemetri 10 Hz, her 12 karede bir I-kare (tests/conftest.py)."""

import re
from dataclasses import replace
from pathlib import Path

import pytest

from kasif import protocol, recording
from kasif.decoder import Decoder
from kasif.lag import INITIAL_MS, LagEstimator
from kasif.source import Assembler, RecordingSource

T0 = 1_700_000_000_000.0


def frames_of(folder: Path) -> tuple[list, RecordingSource]:
    source = RecordingSource(recording.load(folder))
    return list(source), source


def pixel(frame) -> int:
    return int(frame.rgb()[0, 0, 0])


def telem(t: float, yaw: float) -> protocol.Telemetry:
    return protocol.telemetry({"type": "telem", "t": t, "att": [1.0, 2.0, yaw], "gimbal": [0.0, -30.0, yaw]})


def test_every_frame_comes_with_its_angles(tmp_path: Path, encode_h264, recording_maker, frame_value) -> None:
    """Gövde 10 °/s döner. Her kare çözülmüş gelir; açısı, karenin çekildiği ana (damgası − ilk fark) ara
    değerlenmiştir."""
    folder = recording_maker(tmp_path, encode_h264(40), yaw=lambda t: t / 100)
    frames, source = frames_of(folder)
    assert [f.index for f in frames] == list(range(40))
    assert all(f.usable for f in frames)
    assert [f.keyframe for f in frames] == [i % 12 == 0 for i in range(40)]
    for f in frames:
        assert pixel(f) == pytest.approx(frame_value(f.index), abs=3)
        assert f.attitude is not None
        assert f.attitude[2] == pytest.approx((f.t - T0 - INITIAL_MS) / 100)
        assert f.gimbal == pytest.approx((0.0, -30.0, (f.t - T0 - INITIAL_MS) / 100))
    assert (source.guard.losses, source.guard.dropped) == ([], 0)


def test_yaw_is_interpolated_across_north(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Yaw 180°'yi geçince -180°'ye atlar. 179° ile -179° arasındaki kare 180° olmalı, 0° değil."""

    def yaw(t: float) -> float:
        return (175 + t / 20 + 180) % 360 - 180

    frames, _ = frames_of(recording_maker(tmp_path, encode_h264(12), yaw=yaw))
    for f in frames:
        assert f.attitude is not None
        error = (f.attitude[2] - yaw(f.t - T0 - INITIAL_MS) + 180) % 360 - 180
        assert error == pytest.approx(0, abs=1e-6)


def test_lost_frame_is_not_used_until_the_next_i_frame(
    tmp_path: Path, encode_h264, recording_maker, frame_value
) -> None:
    """Kare 5 yolda kayboldu. Çözücü 6–11'i hatasız ama bozuk çözerdi (sessiz bozulma); koruma onları ayırır."""
    packets = encode_h264(16)
    damaged = packets[:5] + packets[6:]  # kayıttaki 5. paket, kaynaktaki kare 6
    decoder = Decoder("h264")
    silent = [decoder.decode(i, payload)[0].to_ndarray(format="rgb24")[0, 0, 0] for i, payload in enumerate(damaged)]
    assert silent[5] != pytest.approx(frame_value(6), abs=3)  # hata yok, ama görüntü yanlış

    frames, source = frames_of(recording_maker(tmp_path, damaged))
    assert [f.usable for f in frames] == [True] * 5 + [False] * 6 + [True] * 4
    assert all(f.image is None for f in frames if not f.usable)
    assert [(loss.reason, loss.frames) for loss in source.guard.losses] == [("fiş atladı: 5 beklenirken 6", 6)]


def test_frames_without_telemetry_have_no_angles(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Telemetri yoksa kareler yine gelir; açıları bilinmiyor."""
    folder = recording_maker(tmp_path, encode_h264(20))
    (folder / "telemetry.jsonl").write_text("", encoding="utf-8")
    frames, _ = frames_of(folder)
    assert [f.index for f in frames] == list(range(20))
    assert all(f.usable and f.attitude is None and f.gimbal is None for f in frames)


def test_angles_are_taken_from_when_the_frame_was_shot(encode_h264) -> None:
    """Kare telemetriden 140 ms geç damgalanır. 290. ms'de damgalanan kare 150. ms'de çekilmiştir: açısı 100 ile 200
    arasından alınır. O anın sonraki telemetrisi zaten geldiği için kare beklemez."""
    assembler = Assembler(LagEstimator(140.0, learn=False))
    for t, yaw in ((0.0, 0.0), (100.0, 10.0), (200.0, 20.0)):
        assembler.telemetry(telem(t, yaw))
    [frame] = assembler.packet(0, 290.0, encode_h264(1)[0])
    assert frame.attitude == pytest.approx((1.0, 2.0, 15.0))


def test_angles_wait_for_the_next_telemetry(encode_h264) -> None:
    """Kare, sonraki telemetri gelene kadar bekletilir; telemetri hiç gelmezse 500 ms (akış zamanı) sonra açısız
    verilir. Arası 250 ms'den uzun iki telemetri arasında ara değerleme yapılmaz. Gecikme farkı burada 0: yalnız
    bekleme denenir."""
    packets = encode_h264(4)
    assembler = Assembler(LagEstimator(0.0, learn=False))
    assert assembler.telemetry(telem(0.0, 10.0)) == []
    assert assembler.packet(0, 25.0, packets[0]) == []  # telemetrisini bekliyor
    [first] = assembler.telemetry(telem(100.0, 20.0))
    assert first.attitude == pytest.approx((1.0, 2.0, 12.5))
    assert assembler.packet(1, 150.0, packets[1]) == []
    assert assembler.packet(2, 600.0, packets[2]) == []
    [second] = assembler.packet(3, 651.0, packets[3])  # 150. ms'deki kare 500 ms bekledi
    assert (second.index, second.attitude) == (1, None)  # 100. ms'den sonra telemetri yok
    [third, fourth] = assembler.telemetry(telem(700.0, 30.0))
    assert third.attitude is None  # 100 ile 700 arası çok uzun
    assert fourth.index == 3
    assert assembler.finish() == []


def test_impossible_telemetry_is_dropped(encode_h264) -> None:
    """Fiziksel sınırı aşan örnek (SINIRLAR.md) hiçbir kareye girmez: 100. ms'deki yaw 0,1 s'de 150° sıçramış
    (1500°/s). 150. ms'deki kare 0 ile 200 arasından ara değerlenir; bozuk örnek kullanılsaydı yaw 85° olurdu."""
    assembler = Assembler(LagEstimator(0.0, learn=False))
    assembler.telemetry(telem(0.0, 0.0))
    assert assembler.telemetry(telem(100.0, 150.0)) == []
    assert assembler.packet(0, 150.0, encode_h264(1)[0]) == []
    [frame] = assembler.telemetry(telem(200.0, 20.0))
    assert frame.attitude == pytest.approx((1.0, 2.0, 15.0))
    assert assembler.limits.rejected == 1


def test_velocity_height_and_tof_are_taken_from_when_the_frame_was_shot(encode_h264) -> None:
    """Hız, yükseklik ve ToF da karenin çekildiği ana ara değerlenir (kare seçici yer değiştirmeyi onlardan bulur).
    ToF bir mesajda yoksa (DJI kullanmıyor) o aralıkta bilinmiyor."""

    def sample(t: float, north: float, altitude: float, tof: float | None) -> protocol.Telemetry:
        message = {"type": "telem", "t": t, "att": [0.0, 0.0, 0.0], "gimbal": [0.0, -30.0, 0.0]}
        out = protocol.telemetry(message | {"alt": altitude, "tof": tof})
        return replace(out, velocity=(north, 0.0, -0.1))

    assembler = Assembler(LagEstimator(140.0, learn=False))
    for t, north, altitude, tof in ((0.0, 0.0, 1.0, 1.2), (100.0, 0.4, 1.2, 1.4), (200.0, 0.8, 1.4, None)):
        assembler.telemetry(sample(t, north, altitude, tof))
    [first] = assembler.packet(0, 190.0, encode_h264(1)[0])  # 50. ms'de çekilmiş
    assert first.velocity == pytest.approx((0.2, 0.0, -0.1))
    assert (first.altitude, first.tof) == (pytest.approx(1.1), pytest.approx(1.3))
    [second] = assembler.packet(1, 290.0, encode_h264(2)[1])  # 150. ms'de: ToF'un sonraki değeri yok
    assert (second.altitude, second.tof) == (pytest.approx(1.3), None)


def test_angle_unknown_to_the_bridge(encode_h264) -> None:
    """Köprü bir açıyı bilemezse null yollar; o açı karede de bilinmiyor, öteki yine ara değerlenir."""
    assembler = Assembler(LagEstimator(140.0, learn=False))
    assembler.telemetry(protocol.telemetry({"type": "telem", "t": 0.0, "gimbal": [0.0, -30.0, 0.0]}))
    assembler.packet(0, 150.0, encode_h264(1)[0])  # 10. ms'de çekilmiş
    [frame] = assembler.telemetry(telem(100.0, 0.0))
    assert frame.attitude is None
    assert frame.gimbal == pytest.approx((0.0, -30.0, 0.0))


def test_unreadable_and_undecodable_packets(encode_h264) -> None:
    """Fişi okunamayan, başka kodekte gelen ya da çözülemeyen paket kullanılmaz; sonrakiler I-kareyi bekler."""
    packets = encode_h264(13)
    idr = packets[0].rfind(b"\x00\x00\x01\x65") + 6  # I-kare diliminin başı sağlam, gerisi bozuk
    broken = packets[0][:idr] + b"\x80" * (len(packets[0]) - idr)
    assembler = Assembler()
    out = assembler.packet(0, 0.0, broken)
    out += assembler.packet(1, 33.0, packets[1])
    out += assembler.packet(2, 66.0, b"\xde\xad\xbe\xef")
    out += assembler.packet(3, 99.0, packets[3], codec=protocol.CODEC_H265)
    out += assembler.packet(12, 400.0, packets[12])  # I-kare
    out += assembler.finish()
    assert [(f.index, f.usable) for f in out] == [(0, False), (1, False), (2, False), (3, False), (12, True)]
    assert [loss.frames for loss in assembler.guard.losses] == [4]
    assert assembler.guard.losses[0].reason.startswith("paket 0 çözülemedi")


def test_stream_with_held_frames_is_not_used(encode_h264) -> None:
    """B-kareli akışta çözücü kareleri bekletir; paket hemen kendi karesini vermez. Drone'un akışı böyle değil; böyle
    bir akış kullanılmaz ve kayıp olarak görünür."""
    packets = encode_h264(4, b_frames=2, options={"preset": "veryfast", "tune": "film"}, params="b-pyramid=none")
    assembler = Assembler()
    out = [f for i, payload in enumerate(packets) for f in assembler.packet(i, 33.0 * i, payload)]
    out += assembler.finish()
    assert not any(f.usable for f in out)
    assert assembler.guard.losses[0].reason == "paket 0 tek kare vermedi (0 kare)"


def test_rgb_needs_an_image(tmp_path: Path, encode_h264, recording_maker) -> None:
    packets = encode_h264(3)
    frames, _ = frames_of(recording_maker(tmp_path, packets[1:]))  # I-kare yok
    assert not frames[0].usable
    with pytest.raises(ValueError, match="kare 0 kullanılamaz"):
        frames[0].rgb()


def test_source_needs_h264_video(tmp_path: Path, encode_h264, recording_maker) -> None:
    folder = recording_maker(tmp_path, encode_h264(2))
    (folder / "video.h264").rename(folder / "video.h265")
    with pytest.raises(ValueError, match=re.escape("yalnız H.264")):
        RecordingSource(recording.load(folder))
    (folder / "video.h265").unlink()
    (folder / "frames.csv").unlink()
    with pytest.raises(ValueError, match="video yok"):
        RecordingSource(recording.load(folder))


def test_angle_is_taken_where_the_value_arrived(tmp_path: Path, encode_h264, recording_maker) -> None:
    """K1: değer mesajdan 60 ms önce gelmiş, köprü bunu yolluyor (att_t). Açı o ana yerleşir: karenin açısı, çekildiği
    andaki gerçek açı. Damgasız eski köprüde bu 60 ms'lik bayatlık açıya hata olarak girerdi (10 °/s'de 0,6°)."""

    def turn(t: float) -> float:
        return t / 100  # 10 °/s

    for stamped, error in ((True, 0.0), (False, 0.6)):
        folder = recording_maker(tmp_path / str(stamped), encode_h264(60), yaw=turn, stale_ms=60.0, stamped=stamped)
        frames = list(RecordingSource(recording.load(folder), LagEstimator(0.0, learn=False)))
        known = [f for f in frames if f.attitude is not None]
        assert len(known) > 50
        assert all(f.attitude[2] == pytest.approx((f.t - T0) / 100 - error, abs=0.01) for f in known)


def test_unchanged_value_holds_until_the_message(encode_h264) -> None:
    """Gimbal kımıldamıyor: DJI yeni değer yollamıyor, köprü aynı anı (gimbal_t) yineliyor. Değerin mesajın anına kadar
    değişmediği biliniyor; kareler açısız kalmaz ve fazladan beklemez."""
    packets = encode_h264(30)
    assembler = Assembler(LagEstimator(100.0, learn=False))
    events = [(T0 + 100.0 * step, "telem", step) for step in range(16)]
    events += [(T0 + round(index * 1000 / 30), "kare", index) for index in range(30)]
    frames = []
    for t, kind, number in sorted(events):
        if kind == "kare":
            frames += assembler.packet(number, t, packets[number])
            continue
        still = {"type": "telem", "t": t, "att": [0.0, 0.0, 0.0], "gimbal": [0.0, -30.0, 0.0], "gimbal_t": T0}
        frames += assembler.telemetry(protocol.telemetry(still))
        assert len(assembler._pending) <= 4  # kare, kendi anından sonraki mesajı beklemekle kalır
    frames += assembler.finish()
    covered = [f for f in frames if f.t - 100.0 >= T0]
    assert len(covered) == 27
    assert all(f.gimbal == (0.0, -30.0, 0.0) for f in covered)
