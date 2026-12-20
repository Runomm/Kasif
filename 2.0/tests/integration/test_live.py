"""kasif.live ve kasif.fake_bridge: canlı kaynak, kaydı telefon gibi yayınlayan sahte köprüye bağlanır. Drone'suz,
uçtan uca: kimlik doğrulama, ping, saat farkı, kayıp kare koruması, yeniden bağlanma. Sentetik kayıtlarla
(tests/conftest.py): kareler 30 kare/s, her 12 karede bir I-kare."""

import contextlib
import json
import logging
import socket
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import numpy as np
import pytest

from kasif import fake_bridge, live, protocol, recording
from kasif.fake_bridge import FakeBridge
from kasif.lag import INITIAL_MS
from kasif.live import MAX_LINE_BYTES, LiveSource
from kasif.motion import INDOOR
from kasif.recorder import Recorder
from kasif.source import Frame

pytestmark = pytest.mark.integration

T0 = 1_700_000_000_000.0
KEY = bytes(range(32))


def greet(sock: socket.socket, key: bytes) -> dict[str, Any]:
    """Yer istasyonu gibi el sıkışır; köprünün yanıtını (hello ya da günlük satırı) döndürür."""
    reader = sock.makefile("rb")
    handshake = protocol.Handshake(key)
    sock.sendall(handshake.answer(protocol.decode(reader.readline())))
    return protocol.decode(reader.readline())


def run(bridge: FakeBridge, source: LiveSource) -> list[Frame]:
    """Kareleri geldikçe okur; yayın bitince kaynak kapatılır ve okuma, gelmiş olanlar bitince durur."""

    def stop() -> None:
        bridge.finished.wait(10)
        time.sleep(0.3)  # son kareler de gelsin
        source.close()

    closer = threading.Thread(target=stop)
    closer.start()
    frames = list(source)
    closer.join()
    assert bridge.finished.is_set()
    return frames


def packets_of(frames: list[Frame], rec: recording.Recording) -> list[int]:
    """Karelerin kayıttaki paket numaraları. Köprü kareleri kendi saatiyle damgalar; aralıklar kayıttakiyle aynıdır."""
    assert rec.packets is not None
    times = rec.packets.t_bridge
    shift = frames[0].t - times[0]
    return [int(np.argmin(np.abs(times - (frame.t - shift)))) for frame in frames]


def wait_for(condition: Callable[[], bool], timeout: float = 3.0) -> None:
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "zaman aşımı"
        time.sleep(0.02)


def test_live_frames_match_the_recording(tmp_path, encode_h264, recording_maker, frame_value) -> None:
    """60 kare (2 s). Canlı kaynak her kareyi alır; açısı, karenin anına ara değerlenir. Ping bağlantıyı köprünün
    1,5 s'lik bekçisine karşı canlı tutar; saat farkı birkaç ms içinde bulunur."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(60), yaw=lambda t: t / 100))
    with FakeBridge(rec) as bridge:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
        frames = run(bridge, source)
    assert packets_of(frames, rec) == list(range(60))
    assert [f.index for f in frames] == list(range(60))
    assert all(f.usable for f in frames)
    shift = frames[0].t - T0
    for f in frames:
        assert int(f.rgb()[0, 0, 0]) == pytest.approx(frame_value(f.index), abs=3)
        assert f.attitude is not None
        assert f.attitude[2] == pytest.approx((f.t - shift - T0 - INITIAL_MS) / 100, abs=0.01)  # ms yuvarlaması
    assert bridge.connections == source.connections == 1
    assert source.clock.offset_ms == pytest.approx(bridge.offset_ms, abs=5)
    assert source.guard.losses == []


def test_frame_lost_on_the_radio(tmp_path, encode_h264, recording_maker) -> None:
    """Paket 20 drone ile kumanda arasında kayboldu. Ondan sonraki 21–23 bozuk çözülürdü; kullanılmaz. 24 I-kare."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(40)))
    with FakeBridge(rec, drop={20}) as bridge:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
        frames = run(bridge, source)
    assert packets_of(frames, rec) == [*range(20), *range(21, 40)]
    assert [f.usable for f in frames] == [True] * 20 + [False] * 3 + [True] * 16
    assert [(loss.reason, loss.frames) for loss in source.guard.losses] == [("fiş atladı: 8 beklenirken 9", 3)]
    assert source.bridge_dropped == 0  # kare köprüye hiç ulaşmadı: köprünün numarası atlamaz


def test_frames_dropped_in_the_bridge_are_counted(tmp_path, encode_h264, recording_maker, caplog) -> None:
    """Köprünün kuyruğu paket 20'de taştı: köprü 20–23'ü attı ve I-kare 24'ü bekledi. Köprünün sıra numarasındaki
    boşluk bunu gösterir. Bozuk kare yok, çünkü köprü I-kareden devam etti (KORUMA.md, kural 4)."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(40)))
    with caplog.at_level(logging.WARNING, logger="kasif.live"), FakeBridge(rec, overflow={20}) as bridge:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
        frames = run(bridge, source)
    assert packets_of(frames, rec) == [*range(20), *range(24, 40)]
    assert all(f.usable for f in frames)
    assert source.guard.losses == []
    assert source.bridge_dropped == 4
    assert "köprü 4 kare attı" in caplog.text


def test_reconnects_after_the_connection_drops(tmp_path, encode_h264, recording_maker) -> None:
    """Wi-Fi paket 30'dan önce koptu. Kaynak yeniden bağlanır; köprü yeni bağlantıya I-kareden başlar. Aradaki
    kareler hiç gelmez, bozuk kare de olmaz."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(72)))
    with FakeBridge(rec, cut={30}) as bridge:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, retry_s=0.1)
        frames = run(bridge, source)
    received = packets_of(frames, rec)
    assert received[:30] == list(range(30))
    resumed = received[30]
    assert resumed % 12 == 0  # I-kare
    assert received[30:] == list(range(resumed, 72))
    assert all(f.usable for f in frames)
    assert bridge.connections == source.connections == 2
    assert source.guard.losses == []
    assert source.bridge_dropped == 0  # yeni video bağlantısında numara yeniden başlar


def test_station_with_the_wrong_key_cannot_hold_the_bridge(tmp_path, encode_h264, recording_maker, caplog) -> None:
    """Anahtarı bilmeyen yer istasyonu kimliğini kanıtlayamaz; köprü onu geri çevirir. Tek yer istasyonu yerini de
    tutamaz: o denemeyi sürdürürken doğru anahtarlı istasyon bağlanır."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(12)))
    with caplog.at_level(logging.WARNING, logger="kasif.live"), FakeBridge(rec) as bridge:
        stranger = LiveSource("127.0.0.1", bridge.control_port, key=bytes(32), retry_s=0.1)
        wait_for(lambda: stranger.connections >= 2)
        with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key):
            wait_for(lambda: bridge.connections == 1)
        stranger.close()
        assert list(stranger) == []
    assert "köprü: kimlik doğrulanamadı" in caplog.text


def test_bridge_turns_away_a_second_station(tmp_path, encode_h264, recording_maker) -> None:
    rec = recording.load(recording_maker(tmp_path, encode_h264(30)))
    with FakeBridge(rec) as bridge, LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
        wait_for(lambda: bridge.connections == 1)
        with socket.create_connection(("127.0.0.1", bridge.control_port), timeout=5) as other:
            reply = greet(other, bridge.key)
        assert reply["msg"].startswith("meşgul")
        assert source.connections == 1


def test_bridge_drops_a_station_that_stops_pinging(tmp_path, encode_h264, recording_maker) -> None:
    """Köprünün bekçisi: 1,5 s mesaj gelmezse PC kopmuş sayılır. Canlı kaynak bu yüzden 0,5 s'de bir ping atar."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(12)))
    with FakeBridge(rec) as bridge, socket.create_connection(("127.0.0.1", bridge.control_port), timeout=5) as station:
        assert greet(station, bridge.key)["type"] == "hello"  # sonra hiç ping yok
        start = time.monotonic()
        while station.recv(65536):
            pass
        assert 1.4 < time.monotonic() - start < 2.5


def test_video_is_only_for_the_authenticated_station(tmp_path, encode_h264, recording_maker) -> None:
    """Kimliğini kanıtlamamış birinin video bağlantısı hemen kapatılır; görüntü alamaz."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(12)))
    with FakeBridge(rec) as bridge, socket.create_connection(("127.0.0.1", bridge.video_port), timeout=5) as stranger:
        assert stranger.recv(65536) == b""


def test_fake_bridge_needs_video(tmp_path, encode_h264, recording_maker) -> None:
    folder = recording_maker(tmp_path, encode_h264(2))
    (folder / "frames.csv").unlink()
    (folder / "video.h264").unlink()
    with pytest.raises(ValueError, match="video yok"):
        FakeBridge(recording.load(folder))


@contextmanager
def bridge_saying(
    lines: list[bytes], hang_up: bool = False, key: bytes | None = None, video_port: int = 9001, sign: bool = True
) -> Iterator[int]:
    """Her bağlantıya verilen satırları yollayan bir köprü; bağlantı noktasını verir. key verilirse önce gerçek köprü
    gibi el sıkışır, hello'yu yollar ve satırları oturum anahtarıyla imzalar (sign=False: olduğu gibi yollar; boş
    satırlar hep olduğu gibi). Sonra ya dinler ya da kapatır (hang_up)."""
    server = socket.create_server(("127.0.0.1", 0))

    def serve() -> None:
        while True:
            try:
                sock, _ = server.accept()
            except OSError:
                return
            with sock, contextlib.suppress(OSError):
                out = lines
                if key is not None:
                    proven = fake_bridge.authenticate(sock, key)
                    assert proven is not None
                    mac, session = proven
                    hello = {"type": "hello", "role": "bridge", "proto": protocol.VERSION, "video_port": video_port}
                    sock.sendall(protocol.encode({**hello, "mac": mac}))
                    sock.settimeout(None)
                    if sign:
                        channel = protocol.Channel(session, protocol.BRIDGE, protocol.PC)
                        out = [channel.seal(line) if line.strip() else line for line in lines]
                sock.sendall(b"".join(out))
                if hang_up:  # yalnız yazma yönü kapanır: okunmamış veriyle kapatılan soket Windows'ta sıfırlanır
                    sock.shutdown(socket.SHUT_WR)
                while sock.recv(65536):
                    pass

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        yield server.getsockname()[1]
    finally:
        server.close()
        thread.join()


def test_bad_lines_are_skipped_without_dropping_the_connection(caplog) -> None:
    """Bozuk satır atlanır ve sayılır; bağlantı kopmaz. Pong gelmediği sürece saat farkı bilinmiyor."""
    lines = [b"\n", b"{yar\xc4\xb1m\n", b'{"type":"telem","t":"x"}\n', b'{"type":"log","msg":"selam"}\n']
    with caplog.at_level(logging.INFO, logger="kasif.live"), bridge_saying(lines, key=KEY) as port:
        source = LiveSource("127.0.0.1", port, key=KEY)
        wait_for(lambda: "köprü: selam" in caplog.text)
        assert (source.bad_lines, source.connections) == (2, 1)
        assert source.clock.offset_ms is None
        source.close()


def test_trouble_is_told_in_plain_words(tmp_path, encode_h264, recording_maker) -> None:
    """Bağlanamamanın nedeni pilota sade dille: yanıt yok, yanlış anahtar, meşgul köprü. Bağlanınca silinir."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]  # kapalı: dinleyen yok
    with LiveSource("127.0.0.1", port, key=KEY, retry_s=0.05) as source:
        wait_for(lambda: source.trouble is not None)
        assert source.trouble.startswith("telefondan yanıt yok: köprü uygulaması açık mı")
    assert live.plain(protocol.ProtocolError("köprü güncellenmeli")) == "köprü güncellenmeli"
    rec = recording.load(recording_maker(tmp_path, encode_h264(300)))
    with FakeBridge(rec) as bridge:
        with LiveSource("127.0.0.1", bridge.control_port, key=bytes(protocol.KEY_BYTES), retry_s=0.05) as source:
            wait_for(lambda: source.trouble == "köprü: kimlik doğrulanamadı")
        with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, retry_s=0.05) as first:
            assert first.wait_connected(5.0)
            assert first.trouble is None
            with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, retry_s=0.05) as second:
                wait_for(lambda: second.trouble is not None and "meşgul" in second.trouble)


def test_takeoff_refusal_is_remembered() -> None:
    """DJI'ın kalkışa izin vermeme nedeni ayrı bir olayda gelir; sonuncusu saklanır, öteki olaylar karışmaz."""
    lines = [
        protocol.encode({"type": "event", "name": "motor_fail", "data": {"reason": "ATTITUDE_ABNORMAL"}}),
        protocol.encode({"type": "event", "name": "takeoff_fail", "data": {"reason": "BACKUP_COMMUNICATE_FAIL"}}),
        protocol.encode({"type": "event", "name": "authority", "data": {"reason": "MSDK_REQUEST"}}),
        b'{"type":"telem","t":1.0}\n',
    ]
    with bridge_saying(lines, key=KEY) as port:
        source = LiveSource("127.0.0.1", port, key=KEY)
        assert source.refusal is None
        wait_for(lambda: source.last_telemetry is not None)
        assert source.refusal is not None
        assert source.refusal[1] == "BACKUP_COMMUNICATE_FAIL"
        source.close()


@pytest.mark.parametrize(
    ("lines", "hang_up", "message"),
    [
        (
            [protocol.encode({"type": "hello", "role": "bridge", "proto": 1, "video_port": 9001})],
            False,
            "sözleşme sürümü 3 değil, gelen: 1; köprü güncellenmeli",
        ),
        ([b"x" * (MAX_LINE_BYTES + 1)], False, "1 MB"),
        ([], False, "sessiz"),
        ([], True, "bağlantıyı kapattı"),
    ],
)
def test_broken_bridge_is_left_and_retried(caplog, lines: list[bytes], hang_up: bool, message: str) -> None:
    """Eski sürüm, satırı bitmeyen, 1,5 s susan ya da kapatan köprüden ayrılınır; yeniden bağlanılır."""
    with caplog.at_level(logging.WARNING, logger="kasif.live"), bridge_saying(lines, hang_up) as port:
        source = LiveSource("127.0.0.1", port, key=KEY, retry_s=0.1)
        wait_for(lambda: source.connections >= 2)
        source.close()
    assert message in caplog.text


def test_bridge_that_does_not_know_the_key_is_left(caplog) -> None:
    """Köprü gibi davranan ama anahtarı bilmeyen bir cihaz: hello'sundaki kanıt tutmaz. Ondan gelen telemetriye
    güvenilmez; bağlantı bırakılır."""
    question = {"type": "challenge", "proto": protocol.VERSION, "nonce": "00" * 16}
    hello = {"type": "hello", "role": "bridge", "proto": protocol.VERSION, "video_port": 9001, "mac": "0" * 64}
    lines = [protocol.encode(question), protocol.encode(hello), protocol.encode({"type": "telem", "t": 5})]
    with caplog.at_level(logging.WARNING, logger="kasif.live"), bridge_saying(lines) as port:
        source = LiveSource("127.0.0.1", port, key=KEY, retry_s=0.1)
        wait_for(lambda: source.connections >= 2)
        source.close()
        assert list(source) == []
    assert "köprünün kanıtı tutmuyor" in caplog.text


def test_silent_video_is_reconnected(monkeypatch, caplog) -> None:
    """Köprü 5 s kare yollamazsa video yeniden bağlanır; köprü yeni bağlantıda DJI'ın dinleyicisini tazeler. Testte
    süre 0,3 s."""
    monkeypatch.setattr(live, "VIDEO_SILENCE_S", 0.3)
    monkeypatch.setattr(protocol, "CLIENT_SILENCE_MS", 60_000)  # kontrol kanalı susuyor; bu test onu beklemiyor
    video = socket.create_server(("127.0.0.1", 0))  # bağlantıyı kabul eder, hiç kare yollamaz
    accepted: list[socket.socket] = []
    threading.Thread(target=lambda: [accepted.append(video.accept()[0]) for _ in range(2)], daemon=True).start()
    with (
        caplog.at_level(logging.WARNING, logger="kasif.live"),
        bridge_saying([], key=KEY, video_port=video.getsockname()[1]) as port,
    ):
        source = LiveSource("127.0.0.1", port, key=KEY)
        wait_for(lambda: len(accepted) == 2)
        source.close()
    video.close()
    assert "0 s kare gelmedi" in caplog.text


def test_bridge_line_with_a_bad_signature_drops_the_connection(caplog) -> None:
    """El sıkışmadan sonra imzası tutmayan satır (araya girilmiş): bağlantı bırakılır, yeniden kurulur."""
    forged = [b"1 " + b"0" * 32 + b' {"type":"log","msg":"sahte"}\n']
    with caplog.at_level(logging.WARNING, logger="kasif.live"), bridge_saying(forged, key=KEY, sign=False) as port:
        source = LiveSource("127.0.0.1", port, key=KEY, retry_s=0.1)
        wait_for(lambda: source.connections >= 2)
        source.close()
    assert "imza tutmuyor" in caplog.text
    assert "köprü: sahte" not in caplog.text


def test_unsigned_line_from_the_station_closes_the_bridge(tmp_path, encode_h264, recording_maker) -> None:
    """Köprü de yer istasyonunun satırlarını denetler: el sıkışmadan sonra imzasız satır bağlantıyı bitirir."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(12)))
    with FakeBridge(rec) as bridge, socket.create_connection(("127.0.0.1", bridge.control_port), timeout=5) as station:
        assert greet(station, bridge.key)["type"] == "hello"
        station.sendall(protocol.ping(1, 5.0))  # imzasız
        while station.recv(65536):
            pass
        wait_for(lambda: bridge.bad_signatures == 1)


def test_forged_video_frame_is_rejected_and_video_reconnects(tmp_path, encode_h264, recording_maker, caplog) -> None:
    """İmzası tutmayan kare (araya girilmiş) atılır; video yeniden bağlanır ve sonraki I-kareden sürer."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(48)))
    with caplog.at_level(logging.WARNING, logger="kasif.live"), FakeBridge(rec, forge={20}) as bridge:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
        frames = run(bridge, source)
    packets = packets_of(frames, rec)
    assert 20 not in packets
    assert max(packets) > 24  # sonraki I-kareden (24) sonra görüntü sürdü
    assert "video karesinin imzası tutmuyor" in caplog.text


def test_pc_clock_is_fine_grained() -> None:
    """PC saati milisaniyenin altında adımla ilerler ve duvar saatine bağlı. time.time() Windows'ta 15,6 ms adımla
    ilerleyebilir; masa testinin ölçtüğü gecikme buna dayanamaz."""
    steps, last = [], live.now_ms()
    end = time.perf_counter() + 0.05
    while time.perf_counter() < end:
        if (current := live.now_ms()) != last:
            steps.append(current - last)
            last = current
    assert float(np.median(steps)) < 0.1
    assert live.now_ms() == pytest.approx(time.time() * 1000.0, abs=50)


def test_commands_go_only_over_an_authenticated_connection(tmp_path, encode_h264, recording_maker, caplog) -> None:
    """Komut, kimliği doğrulanmış bağlantıdan gider; köprünün yanıtı (ack) numarasıyla saklanır. Bilinmeyen komutu köprü
    reddeder, bu günlüğe yazılır. Kaynak kapanınca komut yollanmaz."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(300)))
    with (
        FakeBridge(rec) as bridge,
        Recorder(tmp_path / "kayit", {}) as recorder,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, recorder=recorder) as source,
    ):
        assert source.wait_connected(5.0)
        assert source.hello is not None
        assert source.hello["drone_id"] == "sahte"
        tilt = source.command("gimbal", {"pitch": -30.0})
        unknown = source.command("uc", {})
        wait_for(lambda: len(source.acks) == 2)
    assert tilt is not None
    assert unknown is not None
    assert (source.acks[tilt]["ok"], source.acks[unknown]["ok"]) == (True, False)
    assert bridge.commands == [
        {"type": "cmd", "id": tilt, "name": "gimbal", "args": {"pitch": -30.0}},
        {"type": "cmd", "id": unknown, "name": "uc", "args": {}},
    ]
    written = (recorder.path / "commands.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in written]
    assert all(row.pop("t_pc") > 0 for row in rows)
    assert rows == bridge.commands  # köprünün aldığı komutlar kayıtta, imzasız
    assert "köprü komutu yapmadı: bilinmeyen komut: uc" in caplog.text
    assert source.command("gimbal", {"pitch": 0.0}) is None


def test_the_stick_is_sent_in_the_ruler_of_dji(tmp_path, encode_h264, recording_maker, monkeypatch) -> None:
    """Çubuk gerçek hızı ister; GPS yokken DJI kendi kısa cetveliyle izlediği için bölünerek yollanır (kasif.motion)."""
    rec, sticks = recording.load(recording_maker(tmp_path, encode_h264(300))), []
    monkeypatch.setattr(FakeBridge, "_stick", lambda self, message: sticks.append(message))
    with (
        FakeBridge(rec) as bridge,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source,
    ):
        assert source.wait_connected(5.0)
        wait_for(lambda: source.last_telemetry is not None)
        assert source.stick(0.2, -0.1, 0.3, 20.0)
        wait_for(lambda: sticks)
    sent = sticks[-1]
    assert (sent["fwd"], sent["right"]) == pytest.approx((0.2 / INDOOR, -0.1 / INDOOR))
    assert (sent["up"], sent["yaw_rate"]) == (0.3, 20.0)


def test_the_last_command_is_sent_before_closing(tmp_path, encode_h264, recording_maker) -> None:
    """Kapanmadan hemen önce verilen komut (sanal çubuğu kapat) yollanır. Köprü 3.0.3 çubuğu 10 s açık tuttuğu için
    yollanamayan komut drone'u o kadar süre programın elinde bırakırdı."""
    rec = recording.load(recording_maker(tmp_path, encode_h264(300)))
    with FakeBridge(rec) as bridge:
        for count in range(1, 6):
            with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
                assert source.wait_connected(5.0)
                source.command("vs_disable", {})
            wait_for(lambda count=count: len(bridge.commands) == count)


def test_commands_left_from_an_old_connection_are_dropped() -> None:
    """Köprü yokken komut yollanmaz. Kuyrukta kalmış eski bir komut, yeni bir bağlantı denenmeden önce atılır: sonradan
    beklenmedik bir anda gitmesin."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]  # kapalı: bağlantı kurulamaz
    with LiveSource("127.0.0.1", port, key=bytes(protocol.KEY_BYTES), retry_s=0.05) as source:
        assert source.command("gimbal", {"pitch": 0.0}) is None
        source._outgoing.put(protocol.command(99, "gimbal", {"pitch": 0.0}))  # eski bağlantıdan kalmış gibi
        wait_for(source._outgoing.empty)


def test_value_moments_move_with_the_bridge_clock(tmp_path, encode_h264, recording_maker) -> None:
    """Sahte köprü kaydın zamanını kendi saatine kaydırırken değerlerin geldiği anları (att_t, gimbal_t) da aynı kadar
    kaydırır: değer mesajdan yine 60 ms önce gelmiş görünür."""
    rec = recording.load(recording_maker(tmp_path / "asil", encode_h264(30), stale_ms=60.0, stamped=True))
    with (
        FakeBridge(rec) as bridge,
        Recorder(tmp_path / "kayit", {}) as recorder,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, recorder=recorder) as source,
    ):
        run(bridge, source)
    copy = recording.load(recorder.path)
    assert len(copy.telemetry) > 5
    assert all(s.t - s.gimbal_t == pytest.approx(60.0, abs=1) for s in copy.telemetry)
    assert all(s.t - s.attitude_t == pytest.approx(60.0, abs=1) for s in copy.telemetry)
