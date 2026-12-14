"""Sahte köprü: bir kaydı, telefondaki köprü gibi yayınlar (docs/bilesenler/SAHTE_KOPRU.md).

Canlı kaynak drone'suz test edilsin diye. Gerçek köprünün davranışını taklit eder (BridgeServer.kt, VideoForwarder.kt):
- bağlanan önce kimliğini kanıtlar (ortak anahtarla sorgu-yanıt); kanıtlayamayan geri çevrilir;
- el sıkışmadan sonra her satır ve video karesi oturum anahtarıyla imzalanır (sözleşme 3); imzası tutmayan satır
  bağlantıyı bitirir;
- tek yer istasyonu kabul edilir; ikincisine "meşgul" denir;
- 1,5 s mesaj yollamayan yer istasyonu düşürülür;
- video yalnız kimliğini kanıtlamış yer istasyonunun adresine verilir; yeni video istemcisine I-kareden başlanır;
- kareler köprüye geliş sırasıyla numaralanır;
- kareler ve telemetri, köprüye vardıkları anda köprünün saatiyle damgalanır.
Köprünün saati PC'ninkinden offset_ms kadar farklıdır. Yayın, ilk yer istasyonu videoya bağlanınca başlar ve kaydın
kendi hızında sürer. Bilerek bozulabilir (hata enjeksiyonu): bazı kareler yolda kaybolur, köprünün kuyruğu taşar ya da
bağlantı bir anda kesilir.

Sunucu yanı (kimlik, tek yer istasyonu, imzalı satırlar, video kapısı) BridgeServer'dadır; yayını alt sınıf kurar:
FakeBridge bir kaydı oynatır, kasif.sim.bridge.SimBridge simülasyondaki drone'u (docs/bilesenler/SIMULASYON.md)."""

from __future__ import annotations

import contextlib
import itertools
import json
import secrets
import socket
import threading
import time
from collections.abc import Callable, Collection, Iterator
from types import TracebackType
from typing import Any

from kasif import live, protocol, recording

Event = tuple[float, protocol.Telemetry | None, int, bytes]  # an, telemetri ya da (paket numarası, kare)

AUTH_TIMEOUT_S = 2.0  # köprüdeki gibi: PC bu sürede kimliğini kanıtlamazsa bağlantı kapanır
MAX_LINE_BYTES = 64 * 1024  # köprüdeki satır sınırı
COMMANDS = frozenset({"gimbal", "stop"})  # sahte köprünün kabul ettiği komutlar; gerçek köprününkiler KOPRU.md'de
VALUE_TIMES = ("att_t", "gimbal_t")  # değerlerin köprüye vardığı anlar (KOPRU.md, K1)


def authenticate(sock: socket.socket, key: bytes) -> tuple[str, bytes] | None:
    """Köprü tarafının sorgu-yanıtı (BridgeServer.kt). Soruyu yollar, PC'nin yanıtını denetler. PC kanıtlarsa köprünün
    kendi kanıtını (hello'ya girer) ve oturum anahtarını döndürür; kanıtlayamazsa "kimlik doğrulanamadı" yollar ve
    None döndürür."""
    bridge_nonce = protocol.nonce()
    sock.sendall(protocol.encode({"type": "challenge", "proto": protocol.VERSION, "nonce": bridge_nonce}))
    sock.settimeout(AUTH_TIMEOUT_S)
    try:
        reply = protocol.decode(_read_line(sock))
    except (OSError, protocol.ProtocolError):
        reply = {}
    pc_nonce = reply.get("nonce")
    if (
        reply.get("type") != "auth"
        or reply.get("proto") != protocol.VERSION
        or not protocol.is_nonce(pc_nonce)
        or not protocol.same_proof(protocol.proof(key, "gs", bridge_nonce, pc_nonce), reply.get("mac"))
    ):
        with contextlib.suppress(OSError):
            sock.sendall(protocol.encode({"type": "log", "msg": "kimlik doğrulanamadı"}))
        return None
    return protocol.proof(key, "bridge", pc_nonce, bridge_nonce), protocol.session_key(key, bridge_nonce, pc_nonce)


def _read_line(sock: socket.socket) -> bytes:
    """Tek satır okur. PC el sıkışmada yanıtından sonra hello'yu bekler; satırdan sonra okunacak bayt kalmaz."""
    data = b""
    while not data.endswith(b"\n"):
        chunk = sock.recv(4096)
        if not chunk or len(data) > MAX_LINE_BYTES:
            raise ConnectionError("satır tamamlanmadı")
        data += chunk
    return data


class BridgeServer:
    """Köprünün sunucu yanı (sözleşme 3): kontrol ve video kapıları, kimlik, tek yer istasyonu, imzalı satırlar ve
    kareler. Yayını alt sınıf kurar (_start ile kendi iş parçacığını başlatır; send ve _send_frame ile yollar); gelen
    komutu _command, sanal çubuğu _stick karşılar."""

    def __init__(
        self,
        *,
        key: bytes | None = None,
        offset_ms: float = -1234.5,
        host: str = "127.0.0.1",
        ports: tuple[int, int] = (0, 0),
        drone_id: str = "sahte",
    ) -> None:
        """key: ortak gizli anahtar; verilmezse rastgele. offset_ms: köprü saati − PC saati. ports: kontrol ve video
        kapıları (0: işletim sistemi seçer; gerçek köprününkiler protocol.CONTROL_PORT ve VIDEO_PORT)."""
        self.key = secrets.token_bytes(protocol.KEY_BYTES) if key is None else key
        self._channel: protocol.Channel | None = None  # bağlı yer istasyonunun imzalı kanalı
        self._session_key: bytes | None = None  # ... oturum anahtarı (video kareleri de onunla imzalanır)
        self.bad_signatures = 0  # imzası ya da sırası tutmayan satır (bağlantı kapatıldı)
        self.offset_ms = offset_ms
        self.commands: list[dict[str, Any]] = []  # yer istasyonundan gelen komutlar, geliş sırasıyla
        self.connections = 0  # kimliğini kanıtlayıp kabul edilen yer istasyonu bağlantısı
        self._drone_id = drone_id
        self._closed = threading.Event()
        self._started = threading.Event()  # ilk yer istasyonu kontrol ve videoya bağlandı
        self._lock = threading.Lock()
        self._client: socket.socket | None = None
        self._client_address: str | None = None  # kimliğini kanıtlamış yer istasyonunun adresi
        self._video: socket.socket | None = None
        self._wait_keyframe = True
        self._seq = 0  # köprünün sıra numarası: köprüye ulaşan her karede bir artar
        self._servers = [socket.create_server((host, ports[0])), socket.create_server((host, ports[1]))]
        self.control_port, self.video_port = (server.getsockname()[1] for server in self._servers)
        self._threads: list[threading.Thread] = []
        self._start(self._accept_control, self._accept_video)

    def _start(self, *targets: Callable[[], None]) -> None:
        for target in targets:
            thread = threading.Thread(target=target, daemon=True)
            thread.start()
            self._threads.append(thread)

    def now(self) -> float:
        """Köprünün saati, ms: PC'nin saatinden offset_ms ileride (testler bu farkı geri bulur)."""
        return live.now_ms() + self.offset_ms

    def close(self) -> None:
        self._closed.set()
        self._started.set()
        for server in self._servers:
            server.close()
        self._disconnect()
        for thread in self._threads:
            thread.join()

    def __enter__(self) -> BridgeServer:
        return self

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        self.close()

    @property
    def connected(self) -> bool:
        """Kimliğini kanıtlamış bir yer istasyonu bağlı mı."""
        return self._client is not None

    def _accept_control(self) -> None:
        while not self._closed.is_set():
            try:
                sock, _ = self._servers[0].accept()
            except OSError:  # sunucu kapatıldı
                return
            threading.Thread(target=self._session, args=(sock,), daemon=True).start()

    def _session(self, sock: socket.socket) -> None:
        """Bir bağlantı: önce kimlik, sonra tek yer istasyonu yeri, sonra mesajlar."""
        with contextlib.suppress(OSError):
            proven = authenticate(sock, self.key)
            if proven is None:
                sock.close()
                return
            mac, session = proven
            hello = {"type": "hello", "role": "bridge", "proto": protocol.VERSION, "drone_id": self._drone_id}
            with self._lock:
                busy = self._client is not None
                if not busy:  # hello telemetriden önce gider: yer istasyonu ancak ondan sonra görünür
                    sock.sendall(protocol.encode({**hello, "video_port": self.video_port, "mac": mac}))
                    self._client, self._client_address = sock, sock.getpeername()[0]
                    self._channel = protocol.Channel(session, protocol.BRIDGE, protocol.PC)
                    self._session_key = session
                    self.connections += 1
            if busy:
                sock.sendall(protocol.encode({"type": "log", "msg": "meşgul: başka bir yer istasyonu bağlı"}))
                sock.close()
                return
            self._listen(sock)
        self._forget(sock)

    def _listen(self, sock: socket.socket) -> None:
        """Yer istasyonunun satırları: ping'e pong; komuta ack (_command karar verir); sanal çubuk _stick'e. 1,5 s
        hiçbir şey gelmezse bağlantı kopmuş sayılır."""
        sock.settimeout(protocol.CLIENT_SILENCE_MS / 1000)
        buffer = b""
        channel = self._channel
        assert channel is not None
        with contextlib.suppress(OSError, ValueError):
            while data := sock.recv(65536):
                *lines, buffer = (buffer + data).split(b"\n")
                for line in filter(None, lines):
                    try:
                        body = channel.open(line)
                    except protocol.SignatureError:
                        self.bad_signatures += 1  # köprüdeki gibi: bağlantı kapanır
                        return
                    message = json.loads(body)
                    kind = message.get("type")
                    if kind == "ping":
                        pong = {"type": "pong", "seq": message.get("seq"), "t_pc": message.get("t_pc")}
                        self._send(sock, {**pong, "t_bridge": self.now()})
                    elif kind == "cmd":
                        self.commands.append(message)
                        ok, error = self._command(message)
                        self._send(sock, {"type": "ack", "id": message.get("id"), "ok": ok, "err": error})
                    elif kind == "stick":
                        self._stick(message)

    def _command(self, message: dict[str, Any]) -> tuple[bool, str | None]:
        """Komutun karşılığı: (yapıldı mı, hata). Temel sunucu COMMANDS'tekileri kabul eder."""
        ok = message.get("name") in COMMANDS
        return ok, None if ok else f"bilinmeyen komut: {message.get('name')}"

    def _stick(self, message: dict[str, Any]) -> None:
        """Sanal çubuk satırı (sahte köprüde etkisiz)."""

    def _accept_video(self) -> None:
        while not self._closed.is_set():
            try:
                sock, (address, _) = self._servers[1].accept()
            except OSError:
                return
            old = None
            with (
                self._lock
            ):  # yalnız kimliğini kanıtlamış yer istasyonu; yenisi eskisinin yerini alır, I-kareden başlar
                allowed = self._client is not None and address == self._client_address
                if allowed:
                    old, self._video, self._wait_keyframe = self._video, sock, True
            if not allowed:
                sock.close()
                continue
            if old is not None:
                old.close()
            self._started.set()

    def send(self, message: dict[str, Any]) -> None:
        """Bağlı yer istasyonuna imzalı satır; bağlı değilse yollanmaz."""
        client = self._client
        if client is not None:
            self._send(client, message)

    def _send(self, sock: socket.socket, message: dict[str, Any]) -> None:
        """İmzalı satır: sıra numarası yazılış sırasıyla verilir (kilit altında)."""
        try:
            with self._lock:
                if self._client is not sock or self._channel is None:
                    return
                sock.sendall(self._channel.seal(protocol.encode(message)))
        except OSError:
            self._forget(sock)

    def _send_frame(
        self,
        stamp: float,
        payload: bytes,
        keyframe: bool,
        size: tuple[int, int],
        *,
        overflow: bool = False,
        forge: bool = False,
    ) -> None:
        """Köprüye ulaşan bir H.264 karesi: numaralanır ve imzalanıp videoya yollanır. overflow: köprünün kuyruğu taştı
        (kare atılır, sonraki I-kare beklenir). forge: imzası bozuk (araya girilmiş kare taklidi)."""
        seq, self._seq = self._seq, (self._seq + 1) % protocol.SEQ_MODULO
        with self._lock:
            sock, session = self._video, self._session_key
            if overflow:
                self._wait_keyframe = True
                return
            if sock is None or session is None or (self._wait_keyframe and not keyframe):
                return
            self._wait_keyframe = False
        header = protocol.VideoHeader(
            protocol.CODEC_H264, keyframe, size[0], size[1], round(stamp), round(stamp), len(payload), seq
        )
        raw = header.pack()
        tag = protocol.video_tag(session, raw, payload)
        if forge:
            tag = bytes(b ^ 0xFF for b in tag)
        try:
            sock.sendall(raw + payload + tag)
        except OSError:
            with self._lock:
                if self._video is sock:
                    self._video = None

    def _forget(self, sock: socket.socket) -> None:
        """Yer istasyonu gitti. Video da kapanır: video yalnız bağlı ve kimliği kanıtlanmış istasyona verilir."""
        with self._lock:
            video = None
            if self._client is sock:
                self._client = self._client_address = None
                self._channel = self._session_key = None
                video, self._video = self._video, None
        for closing in (sock, video):
            if closing is not None:
                closing.close()

    def _disconnect(self) -> None:
        """Wi-Fi kopması: iki bağlantı birden kapanır."""
        with self._lock:
            sockets, self._client, self._client_address, self._video = (self._client, self._video), None, None, None
            self._channel = self._session_key = None
        for sock in sockets:
            if sock is not None:
                with contextlib.suppress(OSError):
                    sock.shutdown(socket.SHUT_RDWR)
                sock.close()


class FakeBridge(BridgeServer):
    def __init__(
        self,
        rec: recording.Recording,
        *,
        key: bytes | None = None,
        drop: Collection[int] = (),
        overflow: Collection[int] = (),
        cut: Collection[int] = (),
        offset_ms: float = -1234.5,
        host: str = "127.0.0.1",
        gimbal_moves: bool = True,
        forge: Collection[int] = (),
    ) -> None:
        """key: ortak gizli anahtar; verilmezse rastgele. drop: yolda kaybolan paketler (drone ile kumanda arasındaki
        radyo; köprüye hiç ulaşmazlar). overflow: bu paketlerde köprünün kuyruğu taşar; kare atılır ve sonraki I-kare
        beklenir. cut: bu paketten hemen önce bağlantılar kesilir (Wi-Fi kopması). offset_ms: köprü saati − PC saati.
        gimbal_moves: gimbal komutla verilen açıya döner (telemetride görünür); False: komut kabul edilir ama gimbal
        kımıldamaz (takılı gimbal; gerçek köprüde GIMBAL_STUCK). forge: bu paketlerin imzası bozuk yollanır (araya
        girilmiş kare taklidi)."""
        if rec.packets is None:
            raise ValueError(f"{rec.path.name}: kayıtta video yok")
        self._rec, self._packets = rec, rec.packets
        self._drop, self._overflow, self._cut = frozenset(drop), frozenset(overflow), frozenset(cut)
        self._forge = frozenset(forge)
        self._gimbal_moves = gimbal_moves
        self._gimbal_pitch: float | None = None  # komutla verilen gimbal açısı; telemetride kayıttakinin yerine geçer
        self.finished = threading.Event()  # kaydın sonuna gelindi
        super().__init__(key=key, offset_ms=offset_ms, host=host)
        self._start(self._play)

    def __enter__(self) -> FakeBridge:
        return self

    def _command(self, message: dict[str, Any]) -> tuple[bool, str | None]:
        """Gimbal yapılır (gimbal_moves ise telemetrinin açısı değişir), dur kabul edilir, öteki adlar bilinmez."""
        ok, error = super()._command(message)
        if ok and self._gimbal_moves and message.get("name") == "gimbal":
            self._gimbal_pitch = float(message["args"]["pitch"])
        return ok, error

    def _play(self) -> None:
        self._started.wait()
        start, first, shift = time.monotonic(), None, 0.0
        for when, sample, index, payload in self._timeline():
            if first is None:
                first, shift = when, self.now() - when  # kaydın zamanı → köprünün saati
            if self._closed.wait(max(0.0, start + (when - first) / 1000 - time.monotonic())):
                return
            if sample is not None:
                if self.connected:  # kayıt cihazının eklediği t_pc köprünün mesajında yok
                    message = {key: value for key, value in sample.raw.items() if key != "t_pc"}
                    for key in VALUE_TIMES:  # değerlerin anları da köprünün saatine, mesajla aynı kadar
                        if isinstance(value := message.get(key), int | float):
                            message[key] = round(value + shift)
                    if self._gimbal_pitch is not None and isinstance(gimbal := message.get("gimbal"), list):
                        message["gimbal"] = [gimbal[0], self._gimbal_pitch, gimbal[2]]  # gimbal komutla döndü
                    self.send(message | {"t": round(when + shift)})  # köprü tam ms damgalar
                continue
            if index in self._cut:
                self._disconnect()
            if index not in self._drop:  # radyoda kaybolan kare köprüye hiç ulaşmaz; numara da almaz
                self._send_frame(
                    when + shift,
                    payload,
                    bool(self._packets.keyframe[index]),
                    (self._packets.width, self._packets.height),
                    overflow=index in self._overflow,
                    forge=index in self._forge,
                )
        self.finished.set()

    def _timeline(self) -> Iterator[Event]:
        """Telemetri ve paketler, kayıttaki köprü zamanı sırasıyla."""
        telemetry = iter(self._rec.telemetry)
        sample = next(telemetry, None)
        for index, payload in self._rec.payloads():
            when = float(self._packets.t_bridge[index])
            while sample is not None and sample.t <= when:
                yield sample.t, sample, -1, b""
                sample = next(telemetry, None)
            yield when, None, index, payload
        for rest in itertools.chain([sample] if sample is not None else [], telemetry):
            yield rest.t, rest, -1, b""
