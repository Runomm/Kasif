"""Canlı kaynak: telefondaki köprüye bağlanır; kareleri kayıt kaynağıyla aynı biçimde verir (docs/bilesenler/KAYNAK.md).

Üç iş parçacığı çalışır:
- kontrol (9000): önce el sıkışma (iki taraf da ortak anahtarı bildiğini kanıtlar), sonra yarım saniyede bir ping,
  telemetri ve pong; kopunca yeniden bağlanır. El sıkışmadan sonra her satır oturum anahtarıyla imzalıdır (sözleşme 3):
  imzası ya da sırası tutmayan satır bağlantıyı bitirir;
- video (9001): başlık + kare + imza; 5 s kare gelmezse ya da imza tutmazsa yeniden bağlanır;
- okuyan (for frame in source): ikisinden gelenleri geliş sırasıyla Assembler'dan geçirir.
Kopmadan sonra köprü yeni bağlantıya I-kareden başlar; araya giren kareler kayıp kare korumasından geçtiği için kopma
bozuk kareye yol açmaz.

Kayıt cihazı verilirse kontrol ve video iş parçacıkları aldıklarını hemen ona yazar; okuyan taraf yavaşlasa da kayıt
eksik kalmaz."""

from __future__ import annotations

import hmac
import itertools
import logging
import math
import queue
import socket
import threading
import time
from collections import deque
from collections.abc import Iterator
from types import TracebackType
from typing import Any, Protocol

from kasif import motion, protocol
from kasif.source import Assembler, Frame

log = logging.getLogger(__name__)


class Sink(Protocol):
    """Köprüden geleni ve köprüye gideni yazan: kayıt cihazı (kasif.recorder) ya da onu açıp kapatan anahtar
    (kasif.capture)."""

    def message(self, message: dict[str, Any], t_pc: float) -> None: ...

    def clock(self, sample: protocol.ClockSample) -> None: ...

    def packet(self, header: protocol.VideoHeader, payload: bytes, t_pc: float) -> None: ...

    def sent(self, line: bytes, t_pc: float) -> None: ...


CONNECT_TIMEOUT_S = 2.0
VIDEO_SILENCE_S = 5.0  # bu kadar kare gelmezse video yeniden bağlanır; köprü DJI'ın dinleyicisini o zaman tazeler
MAX_LINE_BYTES = 1024 * 1024  # bundan uzun satır bozuk sayılır; telemetri satırı ~2 KB
CLOCK_WINDOW = 20  # saat farkı son 20 örnekten (10 s) bulunur
SLOW_MS, SLOW_COUNT = 200.0, 3  # penceredeki pinglerin bu kadarı bundan geç dönerse bağlantı zayıf (iyisi ~15 ms)
REFUSALS = frozenset({"takeoff_fail", "motor_fail"})  # DJI'ın kalkışa ya da motora izin vermediği olaylar (KOPRU.md)

Packet = tuple[int, protocol.VideoHeader, bytes]  # paket numarası, başlık, kare


_EPOCH_MS = time.time() * 1000.0 - time.perf_counter() * 1000.0  # sayaç duvar saatine bir kez bağlanır


def now_ms() -> float:
    """PC saati, ms (sözleşmedeki t_pc). Başlangıcı duvar saati, adımı kesin sayaç: Python 3.12'de time.time()
    Windows'ta, o an çalışan programlara göre 1 ms ya da 15,6 ms adımla ilerler; gecikme ölçümü buna dayanamaz.
    Aynı süreçteki bütün damgalar bu saatten: kayıt, ping, masa testinin ekran işareti."""
    return _EPOCH_MS + time.perf_counter() * 1000.0


class Clock:
    """Köprü saati ile PC saati arasındaki fark. Son 10 s'deki örneklerin en kısa gidiş-dönüşlüsü alınır: yolda en az
    beklemiş olan en doğrusudur. Pencere kaydığı için saatlerin zamanla kayması da izlenir."""

    def __init__(self) -> None:
        self.samples: deque[protocol.ClockSample] = deque(maxlen=CLOCK_WINDOW)

    @property
    def offset_ms(self) -> float | None:
        """Köprü saati − PC saati; henüz pong gelmediyse None."""
        if not self.samples:
            return None
        return min(self.samples, key=lambda sample: sample.rtt_ms).offset_ms

    @property
    def weak(self) -> bool:
        """Telefonla bağlantı zayıflıyor mu: ağ kopmadan önce pingler gecikmeye başlar."""
        return sum(sample.rtt_ms > SLOW_MS for sample in list(self.samples)) >= SLOW_COUNT


class LiveSource:
    def __init__(
        self,
        host: str,
        port: int = protocol.CONTROL_PORT,
        *,
        key: bytes,
        retry_s: float = 1.0,
        recorder: Sink | None = None,
    ) -> None:
        """key: köprüyle ortak gizli anahtar (config.bridge_key). recorder: köprüden gelen her şeyin yazılacağı kayıt;
        kaynak kapandıktan sonra çağıran kapatır."""
        self.host = host
        self._address = (host, port)
        self._key = key
        self._retry_s = retry_s
        self._recorder = recorder
        self._assembler = Assembler()
        self.guard = self._assembler.guard
        self.lag = self._assembler.lag  # video ile telemetri arasındaki fark; uçarken öğrenilir
        self.clock = Clock()
        self.connections = 0  # kurulan kontrol bağlantısı sayısı
        self.hello: dict[str, Any] | None = None  # köprünün doğrulanmış son hello'su: drone'un adı (kalibrasyon)
        self.trouble: str | None = None  # bağlanamamanın son nedeni, pilota sade dille; bağlıyken None
        self._told: str | None = None  # bu bağlantıda köprünün el sıkışmadan önceki sözü ("meşgul"…)
        self.bad_lines = 0  # sözleşmeye uymadığı için atlanan satır
        self.bridge_dropped = 0  # köprünün attığı kare (sıra numarasındaki boşluklar; kuyruğu taşmış)
        self.acks: dict[int, dict[str, Any]] = {}  # komut numarası → köprünün yanıtı (ack)
        self.last_telemetry: protocol.Telemetry | None = None  # en son gelen telemetri (ör. gimbal hedefine vardı mı)
        self._steering = motion.Steering()  # yollanan çubuklar: DJI'ın kaba hızını inceltir
        self.refusal: tuple[float, str] | None = None  # DJI'ın kalkışa son izin vermeyişi: (geldiği an, ms; nedeni)
        self._events: queue.Queue[protocol.Telemetry | Packet] = queue.Queue()
        self._outgoing: queue.SimpleQueue[bytes] = queue.SimpleQueue()  # yollanacak komutlar
        self._numbers = itertools.count(1)  # komut numaraları
        self._authenticated = threading.Event()  # şu anki bağlantıda iki taraf da kimliğini kanıtladı
        self._closed = threading.Event()
        self._index = 0  # paket numarası; bağlantılar boyunca artar
        self._frames = self._read()
        self._thread = threading.Thread(target=self._control, name="kasif-kontrol", daemon=True)
        self._thread.start()

    def __iter__(self) -> Iterator[Frame]:
        return self._frames

    def close(self) -> None:
        """Bağlantıları kapatır. Okuyan taraf, gelmiş olanları verdikten sonra durur."""
        self._closed.set()
        self._thread.join()

    def wait_connected(self, timeout_s: float) -> bool:
        """Köprüyle kimliği doğrulanmış bir bağlantı kurulana kadar bekler; kurulamazsa False."""
        return self._authenticated.wait(timeout_s)

    def command(self, name: str, args: dict[str, Any]) -> int | None:
        """Köprüye bir komut yollar (KOPRU.md, `cmd`); numarasını döndürür, yanıtı `acks`'e düşer. Kimliği doğrulanmış
        bağlantı yoksa yollanmaz (None). Bağlantı koparsa yollanmamış komutlar atılır: eski bir komut sonradan, yeni bir
        bağlantıda gitmesin."""
        if not self._authenticated.is_set():
            log.warning("komut yollanmadı, köprü bağlı değil: %s", name)
            return None
        number = next(self._numbers)
        self._outgoing.put(protocol.command(number, name, args))
        return number

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
        """Sanal çubuk komutu (protocol.stick): gövde ekseninde gerçek hız, m/s ve °/s; DJI'ın cetveline burada çevrilir
        (kasif.motion). Kimliği doğrulanmış bağlantı yoksa yollanmaz (False)."""
        if not self._authenticated.is_set():
            return False
        scale = motion.gain(None if self.last_telemetry is None else self.last_telemetry.raw)
        self._steering.sent(now_ms(), forward / scale, right / scale)
        self._outgoing.put(protocol.stick(next(self._numbers), forward / scale, right / scale, up, yaw_rate))
        return True

    def __enter__(self) -> LiveSource:
        return self

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        self.close()

    def _read(self) -> Iterator[Frame]:
        assembler = self._assembler
        while not (self._closed.is_set() and self._events.empty()):
            try:
                item = self._events.get(timeout=0.1)
            except queue.Empty:
                continue
            if isinstance(item, protocol.Telemetry):
                yield from assembler.telemetry(item)
                continue
            index, header, payload = item
            yield from assembler.packet(index, float(header.t_bridge), payload, header.codec)
        yield from assembler.finish()

    def _control(self) -> None:
        while not self._closed.is_set():
            try:
                self._session()
            except (OSError, protocol.ProtocolError) as error:
                self.trouble = self._told or plain(error)
                log.warning("köprü bağlantısı: %s; %.1f s sonra yeniden denenecek", error, self._retry_s)
            self._closed.wait(self._retry_s)

    def _session(self) -> None:
        """Bir kontrol bağlantısı: kopana ya da kaynak kapanana kadar sürer. Önce el sıkışma; video ve ping ancak iki
        taraf da kimliğini kanıtladıktan sonra başlar."""
        self._told = None
        stop = threading.Event()  # bu bağlantının video iş parçacığı için
        video: threading.Thread | None = None
        handshake = protocol.Handshake(self._key)
        while not self._outgoing.empty():  # önceki bağlantıdan kalan, yollanmamış komutlar atılır
            self._outgoing.get_nowait()
        with socket.create_connection(self._address, timeout=CONNECT_TIMEOUT_S) as sock:
            self.connections += 1
            sock.settimeout(0.05)
            seq, next_ping, heard, buffer = 0, 0.0, time.monotonic(), b""
            channel: protocol.Channel | None = None  # hello doğrulanınca: imzalı satırlar
            try:
                while not self._closed.is_set():
                    if channel is not None and time.monotonic() >= next_ping:  # bekçi için "buradayım", saat sorusu
                        sock.sendall(channel.seal(protocol.ping(seq, now_ms())))
                        seq, next_ping = seq + 1, time.monotonic() + protocol.PING_PERIOD_MS / 1000
                    if channel is not None:
                        self._send_waiting(sock, channel)
                    try:
                        data = sock.recv(65536)
                    except TimeoutError:
                        if time.monotonic() - heard > protocol.CLIENT_SILENCE_MS / 1000:
                            raise ConnectionError("köprü 1,5 s sessiz") from None
                        continue
                    received = now_ms()
                    if not data:
                        raise ConnectionError("köprü bağlantıyı kapattı")
                    heard = time.monotonic()
                    *lines, buffer = (buffer + data).split(b"\n")
                    if len(buffer) > MAX_LINE_BYTES:
                        raise protocol.ProtocolError("satır sonu gelmeden 1 MB geçti")
                    for line in lines:
                        if not line.strip():
                            continue
                        if channel is not None:
                            self._handle(channel.open(line), received)  # imza tutmazsa bağlantı biter
                        elif (port := self._greet(sock, handshake, line, received)) is not None:
                            assert handshake.session is not None  # hello doğrulandı
                            channel = protocol.Channel(handshake.session, protocol.PC, protocol.BRIDGE)
                            args = (port, stop, handshake.session)
                            video = threading.Thread(target=self._video, args=args, daemon=True)
                            video.start()
                            self.trouble = None
                            self._authenticated.set()
                if channel is not None:  # kapanırken verilen son komut da gitsin: sanal çubuğu kapat
                    self._send_waiting(sock, channel)
            finally:
                self._authenticated.clear()
                stop.set()
                if video is not None:
                    video.join()

    def _send_waiting(self, sock: socket.socket, channel: protocol.Channel) -> None:
        """Sıradaki komutları yollar; sokete yalnız kontrol iş parçacığı yazar."""
        while not self._outgoing.empty():
            line = self._outgoing.get_nowait()
            sock.sendall(channel.seal(line))
            if self._recorder is not None:  # imzasız hâli: kayda anahtarla ilgili bir şey girmez
                self._recorder.sent(line, now_ms())

    def _greet(self, sock: socket.socket, handshake: protocol.Handshake, line: bytes, received: float) -> int | None:
        """El sıkışma satırı: köprünün sorusu, günlük satırı ("meşgul", "kimlik doğrulanamadı") ya da hello. Hello'yu
        doğrulayınca video bağlantı noktasını döndürür. Her hata bağlantıyı bitirir: kimliği kanıtlanmamış bir köprüyle
        konuşulmaz."""
        message = protocol.decode(line)
        if self._recorder is not None:
            self._recorder.message(message, received)
        if message["type"] == "log":
            self._told = f"köprü: {message.get('msg')}"
            log.warning(self._told)
            return None
        if message["type"] == "challenge":
            sock.sendall(handshake.answer(message))
            return None
        port = handshake.video_port(message)
        self.hello = message
        return port

    def _handle(self, line: bytes, received: float) -> None:
        """El sıkışmadan sonra kontrol kanalından gelen bir satır."""
        try:
            message = protocol.decode(line)
            if message["type"] == "pong":
                sample = protocol.clock_sample(message, received)
                self.clock.samples.append(sample)
                if self._recorder is not None:
                    self._recorder.clock(sample)
            else:
                if self._recorder is not None:  # sözleşmeye uymayan telemetri de yazılır; okuyucu onu atlar
                    self._recorder.message(message, received)
                if message["type"] == "telem":
                    self.last_telemetry = protocol.telemetry(message, self._steering.expected(message, received))
                    self._events.put(self.last_telemetry)
                elif message["type"] == "ack" and isinstance(number := message.get("id"), int):
                    self.acks[number] = message
                elif message["type"] == "event" and message.get("name") in REFUSALS:
                    data = message.get("data")
                    self.refusal = (received, str(data.get("reason")) if isinstance(data, dict) else "bilinmiyor")
        except protocol.ProtocolError as error:
            self.bad_lines += 1  # bağlantı koparılmaz
            log.warning("köprüden gelen satır atlandı: %s", error)
            return
        if message["type"] == "log":
            log.info("köprü: %s", message.get("msg"))
        elif message["type"] == "ack" and message.get("ok") is not True:
            log.warning("köprü komutu yapmadı: %s", message.get("err"))

    def _video(self, port: int, stop: threading.Event, session: bytes) -> None:
        """Video bağlantısı; kontrol bağlantısı sürdükçe kopunca yeniden kurulur. Köprü videoyu yalnız kimliğini
        kanıtlamış yer istasyonunun adresine verir. Her karenin imzası oturum anahtarıyla denetlenir; köprünün saati
        geri giden kare (yeniden yollanmış eski kare) de imza hatası sayılır."""
        while not stop.is_set():
            try:
                with socket.create_connection((self._address[0], port), timeout=CONNECT_TIMEOUT_S) as sock:
                    sock.settimeout(0.1)  # kısa bekleme: kontrol bağlantısı bitince okuma hemen dursun
                    last: int | None = None  # köprünün son sıra numarası; her video bağlantısında yeniden başlar
                    latest = -math.inf  # köprünün son kare anı
                    while True:
                        raw = _read_exact(sock, protocol.VIDEO_HEADER.size, stop)
                        header = protocol.VideoHeader.unpack(raw)
                        payload = _read_exact(sock, header.length, stop)
                        tag = _read_exact(sock, protocol.TAG_BYTES, stop)
                        if not hmac.compare_digest(protocol.video_tag(session, raw, payload), tag):
                            raise protocol.SignatureError("video karesinin imzası tutmuyor")
                        if header.t_bridge < latest:
                            raise protocol.SignatureError("video karesi geriye gitti: yeniden yollanmış olabilir")
                        latest = header.t_bridge
                        if last is not None and (gap := (header.seq - last - 1) % protocol.SEQ_MODULO):
                            self.bridge_dropped += (
                                gap  # köprü bu kareleri attı; sonra I-kare beklediği için bozulma yok
                            )
                            log.warning("köprü %d kare attı: kuyruğu taştı", gap)
                        last = header.seq
                        if self._recorder is not None:
                            self._recorder.packet(header, payload, now_ms())
                        self._events.put((self._index, header, payload))
                        self._index += 1
            except (OSError, protocol.ProtocolError) as error:
                if not stop.is_set():
                    log.warning("video bağlantısı: %s; yeniden bağlanılacak", error)
            stop.wait(0.2)


def plain(error: Exception) -> str:
    """Bağlanamamanın pilota sade nedeni. Uygulama kapalıyken de Windows çoğunlukla "reddedildi" değil zaman aşımı
    verir (reddi ~2 s yeniden dener): iki durum ayrılamaz, üç olası neden birlikte sorulur."""
    if isinstance(error, TimeoutError | ConnectionRefusedError):
        return "telefondan yanıt yok: köprü uygulaması açık mı, dizüstü telefonun hotspot'unda mı, adres doğru mu?"
    return str(error)


def _read_exact(sock: socket.socket, size: int, stop: threading.Event) -> bytes:
    """size bayt okur. stop gelirse ya da 5 s hiç bayt gelmezse hata verir."""
    data = bytearray()
    heard = time.monotonic()
    while len(data) < size:
        if stop.is_set():
            raise ConnectionError("kontrol bağlantısı bitti")
        try:
            chunk = sock.recv(size - len(data))
        except TimeoutError:
            if time.monotonic() - heard > VIDEO_SILENCE_S:
                raise TimeoutError(f"{VIDEO_SILENCE_S:.0f} s kare gelmedi") from None
            continue
        if not chunk:
            raise ConnectionError("video bağlantısı kapandı")
        heard = time.monotonic()
        data += chunk
    return bytes(data)
