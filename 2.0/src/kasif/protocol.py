"""Köprüyle iletişim sözleşmesinin PC tarafı (sürüm 3): kimlik doğrulama, imzalı mesaj satırları ve video kareleri,
telemetri ve video başlığı.

Sözleşme docs/bilesenler/KOPRU.md'de yazılı; köprüdeki karşılığı android_bridge/.../bridge/Protocol.kt. İki taraftaki
sabitlerin, video başlığının, kimlik kanıtının ve imzaların aynı kaldığını tests/unit/test_protocol.py denetler."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import struct
from dataclasses import dataclass
from typing import Any, TypeGuard

from kasif import motion

VERSION = 3  # 2: kimlik doğrulama ve video başlığında sıra numarası; 3: her satır ve video karesi imzalı
CONTROL_PORT = 9000  # satır satır JSON: telemetri, olay, yanıt; PC'den ping ve komut
VIDEO_PORT = 9001  # her kare: 32 baytlık başlık + ham H.264
TELEMETRY_PERIOD_MS = 100  # köprü telemetriyi bu aralıkla yollar
CLIENT_SILENCE_MS = 1500  # köprü bu kadar mesaj almazsa PC'yi kopmuş sayar (sanal çubuğu 10 s daha açık tutar)
PING_PERIOD_MS = 500  # PC'nin seçimi: bekçinin süresinin üçte biri; iki ping kaybolsa da bağlantı düşmez
KEY_BYTES = 32  # köprüyle ortak gizli anahtar
NONCE_BYTES = 16  # her bağlantıda yeni, rastgele soru
TAG_BYTES = 16  # imzanın (HMAC-SHA256) kısaltılmış boyu: 128 bit
PC, BRIDGE = "gs", "bridge"  # imzalardaki yön etiketleri: PC'nin ve köprünün yazdıkları

CODEC_H264 = 1
CODEC_H265 = 2
FLAG_KEYFRAME = 0x01
VIDEO_MAGIC = b"DHV1"
# big-endian: imza, kodek, bayraklar, sıra numarası, genişlik, yükseklik, t_bridge, pts, uzunluk (32 bayt)
VIDEO_HEADER = struct.Struct(">4sBBHHHqqI")
SEQ_MODULO = 1 << 16  # köprünün sıra numarası 2 bayt: 65 536'da başa döner
# Bozuk bir başlık dev bir okuma başlatmasın. Gerçek kareler 130 KB'ın altında; sınır geniş tutuldu.
MAX_FRAME_BYTES = 8 * 1024 * 1024


class ProtocolError(ValueError):
    """Sözleşmeye uymayan satır, mesaj ya da başlık."""


def decode(line: bytes | str) -> dict[str, Any]:
    """Bir satırı mesaja çevirir. Mesaj, metin bir "type" alanı olan bir JSON nesnesidir."""
    try:
        message = json.loads(line)
    except ValueError as error:  # JSON hatası ya da UTF-8 olmayan bayt
        raise ProtocolError(f"JSON değil: {error}") from error
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise ProtocolError("metin bir 'type' alanı olan JSON nesnesi değil")
    return message


def encode(message: dict[str, Any]) -> bytes:
    """Bir mesajı satıra çevirir: JSON ve sonunda satır sonu."""
    return json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def ping(seq: int, t_pc: float) -> bytes:
    """Hem "buradayım" (köprünün bekçisi için) hem saat sorusu: köprü pong'a kendi saatini ekler."""
    return encode({"type": "ping", "seq": seq, "t_pc": t_pc})


def command(number: int, name: str, args: dict[str, Any]) -> bytes:
    """Köprüye bir komut (KOPRU.md, `cmd`); köprü aynı numarayla `ack` yollar. Şimdilik yalnız masa testinin gimbal
    komutu kullanılıyor."""
    return encode({"type": "cmd", "id": number, "name": name, "args": args})


def stick(seq: int, forward: float, right: float, up: float, yaw_rate: float) -> bytes:
    """Sanal çubuk komutu (KOPRU.md, `stick`): gövde ekseninde hız, m/s ve °/s; yalnız sanal çubuk açıkken etkili.
    Köprü sınırlarla kırpar; 0,5 s yeni stick gelmezse drone havada durur (otopilot sık yollar)."""
    return encode({"type": "stick", "seq": seq, "fwd": forward, "right": right, "up": up, "yaw_rate": yaw_rate})


def nonce() -> str:
    """Yeni, rastgele bir soru (onaltılık)."""
    return secrets.token_hex(NONCE_BYTES)


def is_nonce(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and len(value) == 2 * NONCE_BYTES and all(c in "0123456789abcdef" for c in value)


def proof(key: bytes, label: str, first: str, second: str) -> str:
    """Kimlik kanıtı: HMAC-SHA256(anahtar, "kasif <etiket> <soru1> <soru2>"), onaltılık.

    Anahtar ağda dolaşmaz, yalnız kanıt dolaşır. Sorular her bağlantıda yeni olduğu için kaydedilmiş bir kanıt işe
    yaramaz. Etiket, bir tarafın kanıtının öteki taraf için kullanılmasını önler:
    - PC'nin kanıtı: proof(anahtar, "gs", köprünün sorusu, PC'nin sorusu);
    - köprünün kanıtı: proof(anahtar, "bridge", PC'nin sorusu, köprünün sorusu)."""
    return hmac.new(key, f"kasif {label} {first} {second}".encode(), hashlib.sha256).hexdigest()


def session_key(key: bytes, bridge_nonce: str, pc_nonce: str) -> bytes:
    """Oturum anahtarı: HMAC-SHA256(anahtar, "kasif oturum <köprünün sorusu> <PC'nin sorusu>"). İki taraf da el
    sıkışmadaki iki soruyu bilir; asıl anahtar gibi ağda dolaşmaz. Sorular her bağlantıda yeni olduğu için oturum
    anahtarı da her bağlantıda yeni: eski bir bağlantıdan kaydedilmiş imzalı satır yenisinde işe yaramaz."""
    return hmac.new(key, f"kasif oturum {bridge_nonce} {pc_nonce}".encode(), hashlib.sha256).digest()


def line_tag(session: bytes, label: str, number: int, body: bytes) -> str:
    """Satırın imzası: HMAC-SHA256(oturum, "<yön> <sıra> <json>")'un ilk 16 baytı, onaltılık. Yön etiketi, bir tarafın
    satırının öteki taraf yazmış gibi geri yollanmasını önler."""
    tag = hmac.new(session, f"{label} {number} ".encode() + body, hashlib.sha256).digest()
    return tag[:TAG_BYTES].hex()


def video_tag(session: bytes, header: bytes, payload: bytes) -> bytes:
    """Video karesinin imzası: HMAC-SHA256(oturum, "video" + başlık + kare)'nin ilk 16 baytı. Kare başlıktan sonra,
    kendisinden sonra imzası gelir."""
    mac = hmac.new(session, b"video", hashlib.sha256)
    mac.update(header)
    mac.update(payload)
    return mac.digest()[:TAG_BYTES]


class SignatureError(ProtocolError):
    """İmza ya da sıra tutmuyor: satır yolda değiştirilmiş, araya satır sokulmuş ya da eski bir satır yeniden yollanmış
    olabilir. Bağlantı kapatılır: imzası tutmayan bir kaynağa güvenilmez."""


class Channel:
    """El sıkışmadan sonraki kontrol kanalı: yollanan her satır imzalanır, gelen her satırın imzası ve sırası
    denetlenir.

    Satır biçimi: "<sıra> <imza> <json>\n". Sıra her yönde 1'den başlar ve birer artar (TCP sırayı korur; boşluk ya da
    tekrar araya girilmiş demektir). JSON'a dokunulmaz: imza satırın baytları üstündedir, iki dilin JSON yazımı farklı
    olsa da tutar. Benzetme: her mektubun zarfına numara ve mühür basılır; numarası atlayan ya da mührü tutmayan
    mektup açılmaz."""

    def __init__(self, session: bytes, mine: str, theirs: str) -> None:
        """mine: bu tarafın yön etiketi (PC ya da BRIDGE); theirs: öteki tarafın."""
        self._session, self._mine, self._theirs = session, mine, theirs
        self.sent = self.received = 0

    def seal(self, line: bytes) -> bytes:
        """Yollanacak JSON satırı (encode'un çıktısı) → imzalı satır."""
        body = line.rstrip(b"\n")
        self.sent += 1
        return f"{self.sent} {line_tag(self._session, self._mine, self.sent, body)} ".encode() + body + b"\n"

    def open(self, line: bytes) -> bytes:
        """Gelen imzalı satır → JSON'u (bayt). İmzasızsa, sırası atlıyorsa ya da imzası tutmuyorsa SignatureError."""
        parts = line.rstrip(b"\r\n").split(b" ", 2)
        if len(parts) != 3 or not parts[0].isdigit():
            raise SignatureError("imzasız satır")
        number = int(parts[0])
        if number != self.received + 1:
            raise SignatureError(f"sıra tutmuyor: {self.received + 1} bekleniyordu, gelen {number}")
        expected = line_tag(self._session, self._theirs, number, parts[2])
        if not hmac.compare_digest(expected.encode(), parts[1]):
            raise SignatureError("imza tutmuyor")
        self.received = number
        return parts[2]


def same_proof(expected: str, received: object) -> bool:
    """Kanıtları sabit sürede karşılaştırır: yanıtın süresinden doğru kanıt tahmin edilemesin."""
    return hmac.compare_digest(expected.encode(), str(received).encode())


class Handshake:
    """PC tarafının el sıkışması (KOPRU.md, kimlik doğrulama). Bir bağlantı için:
    1. köprü sorusunu yollar: {"type": "challenge", "proto": 2, "nonce": ...};
    2. PC kanıtını ve kendi sorusunu yollar (answer): {"type": "auth", "role": "gs", "proto": 2, "nonce", "mac"};
    3. köprü PC'yi doğrularsa hello'suna kendi kanıtını ekler; PC onu denetler (video_port). Köprü de anahtarı bilmeli:
       bilmeyen bir cihazın telemetrisine ve görüntüsüne güvenilmez.
    Hello doğrulanınca session dolar: bundan sonraki her satır ve video karesi onunla imzalanır (Channel, video_tag)."""

    def __init__(self, key: bytes) -> None:
        self._key = key
        self._nonce = nonce()
        self._bridge_nonce: str | None = None
        self.session: bytes | None = None  # oturum anahtarı; hello doğrulanınca

    def answer(self, message: dict[str, Any]) -> bytes:
        """Köprünün sorusuna PC'nin auth satırı."""
        _expect(message, "challenge")
        bridge_nonce = message.get("nonce")
        if not is_nonce(bridge_nonce):
            raise ProtocolError(f"köprünün sorusu geçersiz: {bridge_nonce!r}")
        self._bridge_nonce = bridge_nonce
        mac = proof(self._key, "gs", bridge_nonce, self._nonce)
        return encode({"type": "auth", "role": "gs", "proto": VERSION, "nonce": self._nonce, "mac": mac})

    def video_port(self, message: dict[str, Any]) -> int:
        """Köprünün hello'su: kanıtı denetlenir, video bağlantı noktası döndürülür."""
        _expect(message, "hello")
        if self._bridge_nonce is None:
            raise ProtocolError("köprü soru sormadan hello yolladı")
        if not same_proof(proof(self._key, "bridge", self._nonce, self._bridge_nonce), message.get("mac")):
            raise ProtocolError("köprünün kanıtı tutmuyor: köprü aynı anahtarı bilmiyor")
        port = number(message.get("video_port"), "hello.video_port")
        if not port.is_integer() or not 0 < port < 65536:
            raise ProtocolError(f"geçersiz video bağlantı noktası: {port}")
        self.session = session_key(self._key, self._bridge_nonce, self._nonce)
        return int(port)


def _expect(message: dict[str, Any], kind: str) -> None:
    if message.get("proto") != VERSION:
        raise ProtocolError(
            f"köprü sözleşme sürümü {VERSION} değil, gelen: {message.get('proto')!r}; köprü güncellenmeli"
        )
    if message.get("type") != kind:
        raise ProtocolError(f"{kind} bekleniyordu, gelen: {message.get('type')!r}")


@dataclass(frozen=True)
class ClockSample:
    """Bir ping/pong'dan saat farkı. clock.jsonl'daki satırla aynı alanlar."""

    t_pc: float  # pong'un PC'ye vardığı an, ms
    offset_ms: float  # köprü saati − PC saati
    rtt_ms: float  # gidiş-dönüş süresi


def clock_sample(message: dict[str, Any], t_received: float) -> ClockSample:
    """Pong'dan saat farkı. Köprü pingi yolun ortasında yanıtlamış sayılır: fark = köprü − (gidiş + dönüş) / 2."""
    if message.get("type") != "pong":
        raise ProtocolError(f"pong bekleniyordu, gelen: {message.get('type')!r}")
    t_sent = number(message.get("t_pc"), "pong.t_pc")
    t_bridge = number(message.get("t_bridge"), "pong.t_bridge")
    return ClockSample(t_received, t_bridge - (t_sent + t_received) / 2, t_received - t_sent)


def number(value: object, name: str) -> float:
    """JSON'dan gelen sonlu bir sayı. Python'da True bir tam sayı sayıldığından mantıksal değer ayrıca reddedilir."""
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise ProtocolError(f"{name} sonlu bir sayı olmalı, gelen: {value!r}")
    return float(value)


@dataclass(frozen=True)
class Telemetry:
    """Bir telem mesajının 2.0'ın şimdi kullandığı alanları; mesajın tamamı raw'da durur.

    İki kuzey var. DJI gövdenin yönünü ve hızı uçuş denetleyicisinin pusulasına göre, gimbalin yönünü gimbalin kendi
    başlangıcına göre verir; aradaki açı uçuş boyunca sabit ama uçuştan uçuşa rastgele (kayıtlarda çoğu −10…0°, üçünde
    76°, −134°, −78°). Harita gimbalin yönüyle kurulur. Bu yüzden hız burada haritanın eksenlerine çevrilir, burnun
    yönü de oradan okunur (heading). İlk gerçek otonom uçuşta (2026-12-18) otopilot gövdenin yönüyle uçuyordu: seçtiği
    noktanın 78° yanına gitti."""

    t: float  # köprü saati, ms: mesajın kurulduğu an
    attitude: tuple[float, float, float] | None  # gövde roll, pitch, yaw; derece (yaw DJI'ın pusulasında)
    gimbal: tuple[float, float, float] | None  # gimbal roll, pitch, yaw; derece (yaw haritanın eksenlerinde)
    flying: bool | None  # drone havada mı (DJI'ın söylediği); bilinmiyorsa None
    raw: dict[str, Any]
    # Değerin DJI'dan köprüye vardığı an (att_t, gimbal_t; KOPRU.md, K1). Değer mesajın anından 0–100 ms eski olabilir.
    # Eski köprü bu alanları yollamaz; o zaman mesajın anı.
    attitude_t: float
    gimbal_t: float
    # Faz 2'de eklenen alanlar (telemetri sınırları; SINIRLAR.md). Bilinmiyorsa None.
    velocity: tuple[float, float, float] | None = None  # m/s, haritanın kuzey-doğu-aşağısı, düzeltilmiş (kasif.motion)
    altitude: float | None = None  # m, kalkış noktasına göre (barometrik; eksi olabilir)
    tof: float | None = None  # m, aşağıdaki ilk yüzeye; yalnız DJI ToF'u kullanırken (köprü öbür durumda null yollar)
    battery: float | None = None  # pil, %
    # Köprü 3.0.0'da eklenenler (zincirin hız ve yatay denetimleri, Faz 6g). Eski kayıtlarda yok: None.
    sticks: tuple[float, float, float, float] | None = None  # kumanda çubukları −1…1: sol yatay, sol dikey, sağ yatay,
    # sağ dikey (Mod 2'de sağ çubuk yatay hareket, sol yatay dönüş)
    positioning: str | None = None  # DJI'ın konum kaynağı: GPS, MVO (görüş), RTK, NONE, UNKNOWN
    vision: bool | None = None  # DJI görüşle konum tutuyor mu

    @property
    def heading(self) -> float | None:
        """Burnun yönü haritanın eksenlerinde, kuzeyden saat yönünde °: gimbalinki. Mini 3'ün gimbali yatayda dönmez,
        kamera hep burnun baktığı yere bakar. Gimbal bilinmiyorsa gövdenin yönü."""
        source = self.gimbal or self.attitude
        return None if source is None else source[2]


def telemetry(message: dict[str, Any], steer: motion.Pair | None = None) -> Telemetry:
    """Bir telem mesajını doğrular ve çevirir. Yalnız type ve t zorunlu; öteki alanlar eski kayıtlarda yok. steer:
    yollanan sanal çubuğun o anda drone'a yaptırdığı hız (kasif.motion.Steering); kaba hızı inceltir."""
    if message.get("type") != "telem":
        raise ProtocolError(f"telem bekleniyordu, gelen: {message.get('type')!r}")
    flying = message.get("flying")
    if flying is not None and not isinstance(flying, bool):
        raise ProtocolError(f"telem.flying mantıksal olmalı, gelen: {flying!r}")
    t = number(message.get("t"), "telem.t")
    attitude, gimbal = _angles(message, "att"), _angles(message, "gimbal")
    return Telemetry(
        t,
        attitude,
        gimbal,
        flying,
        message,
        _arrived(message, "att_t", t),
        _arrived(message, "gimbal_t", t),
        velocity=_on_map(_angles(message, "vel"), attitude, gimbal, motion.gain(message), steer),
        altitude=_optional(message, "alt"),
        tof=_optional(message, "tof"),
        battery=_optional(message, "bat"),
        sticks=_sticks(message),
        positioning=_text(message, "pos_src"),
        vision=_flag(message, "vision"),
    )


def _on_map(
    velocity: tuple[float, float, float] | None,
    attitude: tuple[float, float, float] | None,
    gimbal: tuple[float, float, float] | None,
    scale: float,
    steer: motion.Pair | None,
) -> tuple[float, float, float] | None:
    """DJI'ın hızı (gövdenin kuzeyine göre, basamaklı ve kısa) düzeltilip (kasif.motion) haritanın eksenlerine
    çevrilir: gimbal ile gövde arasındaki açı kadar döner."""
    if velocity is None:
        return None
    body = 0.0 if attitude is None else attitude[2]
    north, east = motion.true_speed(velocity[:2], body, scale, None if attitude is None else steer)
    down = velocity[2]
    if attitude is None or gimbal is None:
        return north, east, down
    turn = math.radians(gimbal[2] - attitude[2])
    return north * math.cos(turn) - east * math.sin(turn), north * math.sin(turn) + east * math.cos(turn), down


def _sticks(message: dict[str, Any]) -> tuple[float, float, float, float] | None:
    value = message.get("rc")
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 4:
        raise ProtocolError(f"telem.rc dört sayı olmalı, gelen: {value!r}")
    left_h, left_v, right_h, right_v = (number(v, "telem.rc") for v in value)
    return left_h, left_v, right_h, right_v


def _text(message: dict[str, Any], key: str) -> str | None:
    value = message.get(key)
    if value is not None and not isinstance(value, str):
        raise ProtocolError(f"telem.{key} metin olmalı, gelen: {value!r}")
    return value


def _flag(message: dict[str, Any], key: str) -> bool | None:
    value = message.get(key)
    if value is not None and not isinstance(value, bool):
        raise ProtocolError(f"telem.{key} mantıksal olmalı, gelen: {value!r}")
    return value


def _optional(message: dict[str, Any], key: str) -> float | None:
    """İsteğe bağlı bir sayı alanı: yoksa ya da null ise None, varsa sonlu bir sayı olmalı."""
    value = message.get(key)
    return None if value is None else number(value, f"telem.{key}")


def placed(value_t: float, t: float, previous_value_t: float | None) -> float:
    """Bir açının zamandaki yeri (K1). Değer yenilendiyse köprüye vardığı an. Yenilenmediyse (önceki mesajdakiyle aynı
    an; ör. gimbal kımıldamıyor) mesajın anı: değerin o ana kadar değişmediği biliniyor. Eski köprüde ikisi aynı."""
    return t if value_t == previous_value_t else value_t


def _arrived(message: dict[str, Any], key: str, t: float) -> float:
    """Değerin köprüye vardığı an; alan yoksa mesajın anı. Mesajdan sonra olamaz: telefonun saati geri ayarlanırsa
    mesajın anına çekilir."""
    value = message.get(key)
    return t if value is None else min(number(value, f"telem.{key}"), t)


def _angles(message: dict[str, Any], key: str) -> tuple[float, float, float] | None:
    """Üç öğeli bir liste: açılar için [roll, pitch, yaw], hız için [kuzey, doğu, aşağı]. Alan yoksa ya da köprü bir
    öğeyi bilemeyip null yolladıysa None."""
    value = message.get(key)
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 3:
        raise ProtocolError(f"telem.{key} üç öğeli bir liste olmalı, gelen: {value!r}")
    if None in value:
        return None
    roll, pitch, yaw = (number(item, f"telem.{key}") for item in value)
    return roll, pitch, yaw


@dataclass(frozen=True)
class VideoHeader:
    """9001'deki her karenin başlığı."""

    codec: int  # CODEC_H264 ya da CODEC_H265
    keyframe: bool
    width: int
    height: int
    t_bridge: int  # köprü saati, ms: karenin köprüye vardığı an
    pts: int  # DJI'ın zamanı, ms; güvenilmez (KOPRU.md, K4)
    length: int  # başlıktan sonra gelen bayt sayısı
    # Köprünün sıra numarası: DJI'dan aldığı her karede bir artar. Köprünün attığı kareler numarada boşluk bırakır;
    # kaybın köprüde mi radyoda mı olduğu böyle ayrılır (KORUMA.md, kural 4).
    seq: int

    def pack(self) -> bytes:
        flags = FLAG_KEYFRAME if self.keyframe else 0
        fields = (self.codec, flags, self.seq, self.width, self.height, self.t_bridge, self.pts, self.length)
        return VIDEO_HEADER.pack(VIDEO_MAGIC, *fields)

    @classmethod
    def unpack(cls, data: bytes) -> VideoHeader:
        """32 baytı çözer. Yanlış uzunluk, yanlış imza, bilinmeyen kodek ya da sınırı aşan kare ProtocolError verir."""
        if len(data) != VIDEO_HEADER.size:
            raise ProtocolError(f"video başlığı {VIDEO_HEADER.size} bayt olmalı, gelen: {len(data)}")
        magic, codec, flags, seq, width, height, t_bridge, pts, length = VIDEO_HEADER.unpack(data)
        if magic != VIDEO_MAGIC:
            raise ProtocolError(f"video imzası yanlış: {magic!r}")
        if codec not in (CODEC_H264, CODEC_H265):
            raise ProtocolError(f"bilinmeyen kodek: {codec}")
        if length > MAX_FRAME_BYTES:
            raise ProtocolError(f"kare çok büyük: {length} bayt")
        return cls(codec, bool(flags & FLAG_KEYFRAME), width, height, t_bridge, pts, length, seq)
