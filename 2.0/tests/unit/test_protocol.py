"""kasif.protocol: köprüyle sözleşme. Sabitler, video başlığının düzeni ve kimlik kanıtı köprünün kaynağından
(Protocol.kt, ProtocolTest.kt) okunup karşılaştırılır; bir taraf değişip öteki unutulursa bu testler kırmızı yanar."""

import math
import re
from pathlib import Path
from typing import Any

import pytest

from kasif import autopilot, protocol
from kasif.motion import INDOOR

BRIDGE = Path(__file__).resolve().parents[2] / "android_bridge/app/src"
PACKAGE = "java/com/droneharitalama/bridge"
KEY = bytes(range(32))


def kotlin(name: str = "main/" + PACKAGE + "/Protocol.kt") -> str:
    return (BRIDGE / name).read_text(encoding="utf-8")


def kotlin_integers() -> dict[str, int]:
    """Protocol.kt'deki tam sayı sabitleri (100L, 0x01 gibi yazımlar dahil; 3.0 gibi ondalıklar hariç)."""
    found = re.findall(r"const val (\w+) = (0x[0-9A-Fa-f]+|\d+)L?\b(?!\.)", kotlin())
    return {name: int(value, 0) for name, value in found}


def test_constants_match_the_bridge() -> None:
    bridge = kotlin_integers()
    assert bridge["VERSION"] == protocol.VERSION
    assert bridge["CONTROL_PORT"] == protocol.CONTROL_PORT
    assert bridge["VIDEO_PORT"] == protocol.VIDEO_PORT
    assert bridge["CODEC_H264"] == protocol.CODEC_H264
    assert bridge["CODEC_H265"] == protocol.CODEC_H265
    assert bridge["FLAG_KEYFRAME"] == protocol.FLAG_KEYFRAME
    assert bridge["VIDEO_HEADER_SIZE"] == protocol.VIDEO_HEADER.size
    assert bridge["TELEMETRY_PERIOD_MS"] == protocol.TELEMETRY_PERIOD_MS
    assert bridge["CLIENT_SILENCE_MS"] == protocol.CLIENT_SILENCE_MS
    assert bridge["KEY_BYTES"] == protocol.KEY_BYTES
    assert bridge["NONCE_BYTES"] == protocol.NONCE_BYTES
    assert bridge["TAG_BYTES"] == protocol.TAG_BYTES
    labels = dict(re.findall(r'const val (PC_LABEL|BRIDGE_LABEL) = "(\w+)"', kotlin()))
    assert labels == {"PC_LABEL": protocol.PC, "BRIDGE_LABEL": protocol.BRIDGE}
    assert protocol.PING_PERIOD_MS * 3 <= protocol.CLIENT_SILENCE_MS  # iki ping kaybolsa da bekçi tetiklenmez
    stick = re.search(r"const val PILOT_STICK = ([\d.]+)", kotlin())
    assert stick is not None
    assert float(stick.group(1)) == autopilot.PILOT_STICK  # telefon ve PC aynı itişte bırakır


def test_proof_matches_the_bridge() -> None:
    """Köprünün birim testindeki örnek kanıt (ProtocolTest.kt) PC'de de aynı çıkar: iki taraf aynı biçimde imzalar."""
    found = re.search(r'PROOF_VECTOR = "([0-9a-f]{64})"', kotlin("test/" + PACKAGE + "/ProtocolTest.kt"))
    assert found is not None
    assert protocol.proof(KEY, "gs", "00" * 16, "ff" * 16) == found.group(1)


def vector(name: str) -> str:
    """ProtocolTest.kt'deki bir örnek değer (Kotlin dizgisi; kaçışlı tırnaklar çözülür)."""
    found = re.search(name + r' = "((?:[^"\\]|\\.)*)"', kotlin("test/" + PACKAGE + "/ProtocolTest.kt"))
    assert found is not None, name
    return found.group(1).replace('\\"', '"')


def test_session_key_and_signatures_match_the_bridge() -> None:
    """Oturum anahtarı, imzalı satır ve video imzası köprünün birim testindeki örneklerle aynı (sözleşme 3)."""
    session = protocol.session_key(KEY, "00" * 16, "ff" * 16)
    assert session.hex() == vector("SESSION_VECTOR")
    sealed = protocol.Channel(session, protocol.BRIDGE, protocol.PC).seal(b'{"type":"pong","seq":1}\n')
    assert sealed == vector("SEALED_VECTOR").encode() + b"\n"
    assert protocol.video_tag(session, bytes(range(32)), b"kasif").hex() == vector("VIDEO_TAG_VECTOR")


def test_channel_signs_and_checks_both_ways() -> None:
    """PC'nin imzaladığını köprü, köprününkini PC açar; sıra her yönde 1'den başlar ve birer artar."""
    session = protocol.session_key(KEY, "00" * 16, "ff" * 16)
    pc, bridge = (
        protocol.Channel(session, protocol.PC, protocol.BRIDGE),
        protocol.Channel(session, protocol.BRIDGE, protocol.PC),
    )
    for seq in (1, 2, 3):
        line = pc.seal(protocol.ping(seq, 5.0))
        assert line.startswith(f"{seq} ".encode())
        assert protocol.decode(bridge.open(line))["seq"] == seq
    answer = bridge.seal(protocol.encode({"type": "pong", "seq": 3}))
    assert protocol.decode(pc.open(answer))["type"] == "pong"
    assert (pc.sent, pc.received, bridge.sent, bridge.received) == (3, 1, 1, 3)


def _tampered(line: bytes) -> bytes:
    return line.replace(b'"seq":1', b'"seq":2')


@pytest.mark.parametrize(
    ("make", "error"),
    [
        (_tampered, "imza tutmuyor"),  # yolda değiştirilmiş
        (lambda line: line.replace(b"1 ", b"2 ", 1), "sıra tutmuyor"),  # araya satır sokulmuş
        (lambda line: line.split(b" ", 2)[2], "imzasız"),  # imzasız
        (lambda line: b"+" + line, "imzasız"),  # sıra yalnız rakam
    ],
)
def test_channel_rejects_forged_lines(make: Any, error: str) -> None:
    session = protocol.session_key(KEY, "00" * 16, "ff" * 16)
    line = protocol.Channel(session, protocol.PC, protocol.BRIDGE).seal(protocol.ping(1, 5.0))
    with pytest.raises(protocol.SignatureError, match=error):
        protocol.Channel(session, protocol.BRIDGE, protocol.PC).open(make(line))


def test_channel_rejects_replayed_reflected_and_foreign_lines() -> None:
    session = protocol.session_key(KEY, "00" * 16, "ff" * 16)
    line = protocol.Channel(session, protocol.PC, protocol.BRIDGE).seal(protocol.ping(1, 5.0))
    bridge = protocol.Channel(session, protocol.BRIDGE, protocol.PC)
    bridge.open(line)
    with pytest.raises(protocol.SignatureError, match="sıra tutmuyor"):
        bridge.open(line)  # aynı satır yeniden yollanmış
    with pytest.raises(protocol.SignatureError, match="imza tutmuyor"):
        protocol.Channel(session, protocol.PC, protocol.BRIDGE).open(line)  # PC'nin kendi satırı ona geri yollanmış
    other = protocol.session_key(KEY, "00" * 16, "ee" * 16)  # başka bir bağlantının oturumu
    with pytest.raises(protocol.SignatureError, match="imza tutmuyor"):
        protocol.Channel(other, protocol.BRIDGE, protocol.PC).open(line)


def test_handshake_ends_with_the_session_key() -> None:
    handshake = protocol.Handshake(KEY)
    assert handshake.session is None
    auth = protocol.decode(handshake.answer(challenge()))
    handshake.video_port(bridge_hello(auth))
    assert handshake.session == protocol.session_key(KEY, "00" * 16, auth["nonce"])


def test_video_header_layout_matches_the_bridge() -> None:
    """Köprünün videoHeader işlevindeki put çağrıları sırayla struct biçimine çevrilir."""
    text = kotlin()
    body = text[text.index("fun videoHeader") :]
    body = body[: body.index(".array()")]
    calls = re.findall(r"\b(put|putShort|putLong|putInt)\((\w*)", body)
    codes = {"putShort": "H", "putLong": "q", "putInt": "I"}
    layout = ">" + "".join("4s" if argument == "MAGIC" else codes.get(call, "B") for call, argument in calls)
    assert layout == protocol.VIDEO_HEADER.format
    magic = re.search(r'MAGIC = "(\w+)"', text)
    assert magic is not None
    assert magic.group(1).encode("ascii") == protocol.VIDEO_MAGIC


def test_video_header_bytes_follow_the_documented_layout() -> None:
    """Beklenen baytlar struct'tan değil, KOPRU.md'deki tablodan alan alan kurulur (değerler gerçek bir kayıttan)."""
    header = protocol.VideoHeader(1, True, 1280, 720, 1793394270042, 1793394270080, 66239, seq=513)
    expected = b"".join(
        [
            b"DHV1",
            bytes([1, 0x01]),
            (513).to_bytes(2, "big"),
            (1280).to_bytes(2, "big"),
            (720).to_bytes(2, "big"),
            (1793394270042).to_bytes(8, "big"),
            (1793394270080).to_bytes(8, "big"),
            (66239).to_bytes(4, "big"),
        ]
    )
    assert header.pack() == expected
    assert protocol.VideoHeader.unpack(expected) == header


def test_video_header_without_keyframe_flag() -> None:
    header = protocol.VideoHeader(protocol.CODEC_H265, False, 1920, 1080, 1, 2, 3, seq=protocol.SEQ_MODULO - 1)
    assert protocol.VideoHeader.unpack(header.pack()) == header


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"\x00" * 31, "32 bayt olmalı"),
        (b"XXXX" + bytes(28), "imzası yanlış"),
        (b"DHV1" + bytes([3]) + bytes(27), "bilinmeyen kodek"),
        (protocol.VIDEO_HEADER.pack(b"DHV1", 1, 0, 0, 1, 1, 0, 0, protocol.MAX_FRAME_BYTES + 1), "çok büyük"),
    ],
)
def test_broken_video_header_is_rejected(data: bytes, message: str) -> None:
    with pytest.raises(protocol.ProtocolError, match=re.escape(message)):
        protocol.VideoHeader.unpack(data)


@pytest.mark.parametrize(
    "line",
    [
        b'{"type":"challenge","proto":2,"nonce":"9f86d081884c7d659a2feaa0c55ad015"}\n',
        b'{"type":"hello","role":"bridge","proto":2,"drone_id":"mini3-01","product":"DJI_PRODUCT_0","sdk":"5.18.0",'
        b'"video_port":9001,"mac":"' + b"a" * 64 + b'"}\n',
        b'{"type":"pong","seq":12,"t_pc":1729790000123.4,"t_bridge":1729790000180}\n',
        b'{"type":"ack","id":7,"ok":true,"err":null}\n',
        b'{"type":"event","name":"vs_state","t":1729790000200,"data":{"on":true,"adv":true,"auth":"MSDK"}}\n',
        '{"type":"log","msg":"meşgul: başka bir yer istasyonu bağlı"}\n'.encode(),
    ],
)
def test_bridge_messages_decode(line: bytes) -> None:
    """KOPRU.md'deki örnek satırlar (köprünün yolladığı biçimde)."""
    assert protocol.decode(line)["type"] in {"challenge", "hello", "pong", "ack", "event", "log"}


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (b'{"type":"telem"', "JSON değil"),
        (b'{"type":"\xc3\x28"}', "JSON değil"),  # UTF-8 olmayan bayt
        (b"[1, 2]", "JSON nesnesi değil"),
        (b'{"t": 5}', "JSON nesnesi değil"),
        (b'{"type": 5}', "JSON nesnesi değil"),
    ],
)
def test_broken_line_is_rejected(line: bytes, message: str) -> None:
    with pytest.raises(protocol.ProtocolError, match=re.escape(message)):
        protocol.decode(line)


def test_telemetry_fields() -> None:
    line = '{"type":"telem","t":1729790000250,"att":[0.4,-1.2,92.3],"gimbal":[0,-30.1,92],"flying":true,"bat":71}'
    telemetry = protocol.telemetry(protocol.decode(line))
    assert telemetry.t == 1729790000250.0
    assert telemetry.attitude == (0.4, -1.2, 92.3)
    assert telemetry.gimbal == (0.0, -30.1, 92.0)
    assert telemetry.flying is True
    assert telemetry.raw["bat"] == 71


def test_telemetry_fields_for_the_limits() -> None:
    """Faz 2'de okunan alanlar (SINIRLAR.md): hız (kuzey-doğu-aşağı), yükseklik, ToF ve pil."""
    message = {"type": "telem", "t": 5, "vel": [0.1, -0.2, 0.3], "alt": -2.5, "tof": 1.2, "bat": 71}
    telemetry = protocol.telemetry(message)
    assert telemetry.velocity == pytest.approx(
        (0.15 * INDOOR, -0.25 * INDOOR, 0.3)
    )  # yatayı düzeltilmiş (kasif.motion)
    assert (telemetry.altitude, telemetry.tof, telemetry.battery) == (-2.5, 1.2, 71.0)
    unknown = protocol.telemetry({"type": "telem", "t": 5, "tof": None, "vel": [0.0, None, 0.0]})
    assert (unknown.velocity, unknown.altitude, unknown.tof, unknown.battery) == (None, None, None, None)


def test_old_telemetry_with_only_time_is_valid() -> None:
    """Eski kayıtlarda yeni alanlar yok; yalnız type ve t zorunlu."""
    telemetry = protocol.telemetry({"type": "telem", "t": 5})
    assert (telemetry.attitude, telemetry.gimbal, telemetry.flying) == (None, None, None)


def test_unknown_angle_makes_the_triple_unknown() -> None:
    """Köprü bilemediği bir öğeyi null yollar; yarım bir açı üçlüsü kullanılmaz."""
    telemetry = protocol.telemetry({"type": "telem", "t": 5, "att": [0.1, None, 3.0], "gimbal": None})
    assert (telemetry.attitude, telemetry.gimbal) == (None, None)


@pytest.mark.parametrize(
    ("message", "error"),
    [
        ({"type": "event", "t": 5}, "telem bekleniyordu"),
        ({"type": "telem"}, "telem.t sonlu bir sayı"),
        ({"type": "telem", "t": True}, "telem.t sonlu bir sayı"),
        ({"type": "telem", "t": float("nan")}, "telem.t sonlu bir sayı"),
        ({"type": "telem", "t": "5"}, "telem.t sonlu bir sayı"),
        ({"type": "telem", "t": 5, "att": [1, 2]}, "üç öğeli"),
        ({"type": "telem", "t": 5, "gimbal": {"pitch": 0}}, "üç öğeli"),
        ({"type": "telem", "t": 5, "att": [1, "2", 3]}, "telem.att sonlu bir sayı"),
        ({"type": "telem", "t": 5, "flying": 1}, "telem.flying mantıksal"),
        ({"type": "telem", "t": 5, "vel": [1, 2]}, "üç öğeli"),
        ({"type": "telem", "t": 5, "alt": "12"}, "telem.alt sonlu bir sayı"),
        ({"type": "telem", "t": 5, "tof": float("inf")}, "telem.tof sonlu bir sayı"),
    ],
)
def test_broken_telemetry_is_rejected(message: dict[str, object], error: str) -> None:
    with pytest.raises(protocol.ProtocolError, match=re.escape(error)):
        protocol.telemetry(message)


def test_command_from_the_station() -> None:
    """Komut satırı KOPRU.md'deki biçimde: tür, numara, ad ve argümanlar."""
    line = protocol.command(7, "gimbal", {"pitch": -30.0})
    assert protocol.decode(line) == {"type": "cmd", "id": 7, "name": "gimbal", "args": {"pitch": -30.0}}


def test_stick_from_the_station() -> None:
    """Sanal çubuk satırı KOPRU.md'deki biçimde (BridgeServer.kt'nin okuduğu adlar: fwd, right, up, yaw_rate)."""
    line = protocol.stick(881, 0.5, 0.0, -0.2, 15.0)
    assert protocol.decode(line) == {
        "type": "stick",
        "seq": 881,
        "fwd": 0.5,
        "right": 0.0,
        "up": -0.2,
        "yaw_rate": 15.0,
    }


def test_ping_from_the_station() -> None:
    """PC'nin pingi KOPRU.md'deki biçimde; köprü onu satır satır okur."""
    assert protocol.decode(protocol.ping(12, 1729790000123.4)) == {"type": "ping", "seq": 12, "t_pc": 1729790000123.4}


def challenge(nonce: object = "00" * 16, **change: object) -> dict[str, Any]:
    return {"type": "challenge", "proto": protocol.VERSION, "nonce": nonce} | change


def bridge_hello(
    auth: dict[str, Any], bridge_nonce: str = "00" * 16, key: bytes = KEY, **change: object
) -> dict[str, Any]:
    """Köprünün hello'su: köprü kendi kanıtını PC'nin sorusuyla kurar."""
    mac = protocol.proof(key, "bridge", auth["nonce"], bridge_nonce)
    return {"type": "hello", "role": "bridge", "proto": protocol.VERSION, "video_port": 9001, "mac": mac} | change


def test_handshake() -> None:
    """PC köprünün sorusuna anahtarla imzalı kanıtını ve kendi sorusunu yollar; köprünün kanıtını denetler."""
    handshake = protocol.Handshake(KEY)
    auth = protocol.decode(handshake.answer(challenge()))
    assert auth["type"] == "auth"
    assert auth["role"] == "gs"
    assert auth["proto"] == protocol.VERSION
    assert protocol.is_nonce(auth["nonce"])
    assert auth["mac"] == protocol.proof(KEY, "gs", "00" * 16, auth["nonce"])
    assert handshake.video_port(bridge_hello(auth)) == 9001


def test_every_connection_asks_a_new_question() -> None:
    """Sorular her bağlantıda yeni: kaydedilmiş eski bir kanıt yeni bağlantıda işe yaramaz."""
    first = protocol.decode(protocol.Handshake(KEY).answer(challenge()))
    second = protocol.Handshake(KEY)
    second.answer(challenge())
    with pytest.raises(protocol.ProtocolError, match="kanıtı tutmuyor"):
        second.video_port(bridge_hello(first))


@pytest.mark.parametrize(
    ("message", "error"),
    [
        (challenge(proto=1), "sözleşme sürümü 3 değil, gelen: 1; köprü güncellenmeli"),
        ({"type": "hello", "role": "bridge", "proto": 1, "video_port": 9001}, "sözleşme sürümü 3 değil"),
        (challenge(type="hello"), "challenge bekleniyordu"),
        (challenge(nonce="00" * 15), "köprünün sorusu geçersiz"),
        (challenge(nonce="AB" * 16), "köprünün sorusu geçersiz"),
        (challenge(nonce=5), "köprünün sorusu geçersiz"),
    ],
)
def test_bad_challenge_is_rejected(message: dict[str, Any], error: str) -> None:
    with pytest.raises(protocol.ProtocolError, match=re.escape(error)):
        protocol.Handshake(KEY).answer(message)


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"mac": "0" * 64}, "köprünün kanıtı tutmuyor"),
        ({"mac": "ş" * 64}, "köprünün kanıtı tutmuyor"),  # ASCII olmayan kanıt da hata değil, ret
        ({"mac": None}, "köprünün kanıtı tutmuyor"),
        ({"type": "log"}, "hello bekleniyordu"),
        ({"video_port": "9001"}, "sonlu bir sayı"),
        ({"video_port": 90.5}, "geçersiz video"),
        ({"video_port": 0}, "geçersiz video"),
        ({"video_port": 70000}, "geçersiz video"),
    ],
)
def test_bad_bridge_hello_is_rejected(change: dict[str, object], error: str) -> None:
    handshake = protocol.Handshake(KEY)
    auth = protocol.decode(handshake.answer(challenge()))
    with pytest.raises(protocol.ProtocolError, match=re.escape(error)):
        handshake.video_port(bridge_hello(auth, **change))


def test_bridge_that_does_not_know_the_key_is_rejected() -> None:
    handshake = protocol.Handshake(KEY)
    auth = protocol.decode(handshake.answer(challenge()))
    with pytest.raises(protocol.ProtocolError, match="aynı anahtarı bilmiyor"):
        handshake.video_port(bridge_hello(auth, key=bytes(32)))


def test_hello_before_the_question_is_rejected() -> None:
    with pytest.raises(protocol.ProtocolError, match="soru sormadan"):
        protocol.Handshake(KEY).video_port({"type": "hello", "proto": protocol.VERSION, "video_port": 9001})


def test_clock_sample_from_a_pong() -> None:
    """Ping PC saatinde 1000'de gitti, pong 1020'de döndü; köprü 1510'da yanıtladı. Köprü yolun ortasında (1010)
    yanıtlamış sayılır: köprü saati PC'ninkinden 500 ms ileride."""
    sample = protocol.clock_sample({"type": "pong", "seq": 1, "t_pc": 1000.0, "t_bridge": 1510}, 1020.0)
    assert sample == protocol.ClockSample(t_pc=1020.0, offset_ms=500.0, rtt_ms=20.0)
    with pytest.raises(protocol.ProtocolError, match="pong bekleniyordu"):
        protocol.clock_sample({"type": "ping"}, 0.0)


def test_moment_each_value_arrived() -> None:
    """K1: değerin köprüye vardığı an (att_t, gimbal_t). Eski köprüde yok: mesajın anı. Mesajdan sonra olamaz: telefonun
    saati geri ayarlanırsa mesajın anına çekilir."""
    base = {"type": "telem", "t": 1000.0, "att": [0, 0, 1], "gimbal": [0, -10, 5]}
    old = protocol.telemetry(base)
    assert (old.attitude_t, old.gimbal_t) == (1000.0, 1000.0)
    new = protocol.telemetry(base | {"att_t": 940, "gimbal_t": 960})
    assert (new.attitude_t, new.gimbal_t) == (940.0, 960.0)
    assert protocol.telemetry(base | {"gimbal_t": 1200}).gimbal_t == 1000.0
    with pytest.raises(protocol.ProtocolError, match=r"telem\.gimbal_t"):
        protocol.telemetry(base | {"gimbal_t": "dün"})


def test_where_a_value_is_placed_in_time() -> None:
    """Yenilenen değer geldiği ana, yenilenmeyen (aynı an yinelenmiş; gimbal kımıldamıyor) mesajın anına yerleşir."""
    assert protocol.placed(960.0, 1000.0, 860.0) == 960.0
    assert protocol.placed(960.0, 1100.0, 960.0) == 1100.0
    assert protocol.placed(1000.0, 1000.0, None) == 1000.0


def test_telemetry_carries_sticks_and_positioning() -> None:
    """Köprü 3.0.0'ın alanları: kumanda çubukları, DJI'ın konum kaynağı, görüşle konum tutma (Faz 6g)."""
    message = {"type": "telem", "t": 5, "rc": [0.0, 0.1, -0.02, 0.5], "pos_src": "MVO", "vision": True}
    sample = protocol.telemetry(message)
    assert sample.sticks == (0.0, 0.1, -0.02, 0.5)
    assert sample.positioning == "MVO"
    assert sample.vision is True
    old = protocol.telemetry({"type": "telem", "t": 5})
    assert (old.sticks, old.positioning, old.vision) == (None, None, None)


@pytest.mark.parametrize(
    ("field", "error"),
    [
        ({"rc": [0.0, 0.0, 0.0]}, "telem.rc dört sayı"),
        ({"rc": [0.0, 0.0, 0.0, "x"]}, "telem.rc"),
        ({"pos_src": 3}, "telem.pos_src metin"),
        ({"vision": 1}, "telem.vision mantıksal"),
    ],
)
def test_broken_sticks_or_positioning_are_rejected(field: dict[str, Any], error: str) -> None:
    with pytest.raises(protocol.ProtocolError, match=re.escape(error)):
        protocol.telemetry({"type": "telem", "t": 5} | field)


def test_velocity_and_heading_are_on_the_axes_of_the_map() -> None:
    """DJI'ın hızı gövdenin kuzeyine, harita gimbalinkine göre; aradaki açı uçuştan uçuşa rastgele (ilk gerçek uçuşta
    −78°). Burun yönünde giden drone haritada da burnun (kameranın) baktığı yöne gider; yollanan çubuk bilinince DJI'ın
    sıfıra doğru kestiği okumadan hızın boyu da bulunur."""
    message = {"type": "telem", "t": 1.0, "att": [0.0, 0.0, 70.0], "gimbal": [0.0, -15.0, -8.0]}
    sample = protocol.telemetry({**message, "vel": [0.0, 0.2, -0.1]}, steer=(0.3 / INDOOR, 0.0))
    assert sample.heading == -8.0
    assert sample.velocity is not None
    north, east, down = sample.velocity
    assert math.degrees(math.atan2(east, north)) == pytest.approx(-8.0)
    assert math.hypot(north, east) == pytest.approx(0.3)
    assert down == -0.1
    unknown = protocol.telemetry({"type": "telem", "t": 1.0, "vel": [0.3, 0.0, 0.0]})  # açı bilinmiyor
    assert unknown.velocity == pytest.approx((0.35 * INDOOR, 0.0, 0.0))
    assert protocol.telemetry({"type": "telem", "t": 1.0, "att": [0.0, 0.0, 70.0]}).heading == 70.0
