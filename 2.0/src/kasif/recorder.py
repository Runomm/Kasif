"""Kayıt cihazı: canlı kaynağın köprüden aldığı ve köprüye yolladığı her şeyi o anda diske yazar
(docs/bilesenler/KAYIT.md).

Biçim, kayıt okuyucunun (kasif.recording) okuduğu biçimdir; 1.0'ın kayıtlarıyla aynı. Tek fark clock.jsonl'da: her
pong'un kendi örneği yazılır. 1.0 saniyede bir, süzülmüş farkı yazıyordu; süzülmüş fark örneklerden yeniden bulunur.

Canlı kaynağın kontrol ve video iş parçacıkları yazar; kareleri okuyan taraf yavaşlasa da kayıt eksik kalmaz. Her satır
ve her kare yazılınca işletim sistemine teslim edilir: program çökerse en çok son satır yarım kalır, okuyucu onu atlar.
Disk dolarsa kayıt durur ama canlı kaynak sürer: drone, kayıt yazılamıyor diye kör kalmamalı.

Komut satırı: python scripts/kaydet.py <telefonun IP'si> [--seconds N] [--masa]. Ctrl+C ile durur. --masa: otomatik
masa testi; gimbal düzlenir, 60 s ekran işareti (kasif.screen), sonra gimbal köprüye yollanan komutlarla taranır."""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import math
import threading
import time
from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import IO, Any

from kasif import config, protocol, screen
from kasif.lag import LagEstimator
from kasif.live import LiveSource
from kasif.recording import FRAMES_COLUMNS

log = logging.getLogger(__name__)

VIDEO_FILES = {protocol.CODEC_H264: "video.h264", protocol.CODEC_H265: "video.h265"}
WRITER = "kasif 2.0"  # meta.json'da: bu kayıtta clock.jsonl'daki örnekler ham (1.0'ınkilerde süzülmüş)
# Masa testinin gimbal hareketleri (MASA.md). Köprü her hareketi 1 s'de, yumuşakça yapar.
CONNECT_WAIT_S = 10.0  # köprüyle bağlantı bu kadar sürede kurulmazsa masa testi yapılmaz
SETTLE_S = 2.0  # gimbal düzlendikten sonra, ekran işaretinden önce bekleme
SWEEPS = 4  # ekran işaretinden sonra gimbal 4 kez aşağı ve yukarı taranır
SWEEP_PITCH = -30.0  # taramanın alt ucu, derece; üst ucu 0° (düz)
HOLD_S = 2.0  # her hareket komutundan sonra bekleme: 1 s hareket, 1 s duruş
REACH_DEG = 3.0  # gimbal hedefin bu kadar yakınına varmalı; köprünün "yaptım" yanıtı yalnız komutun kabulü demek


class Recorder:
    """Bir kayıt oturumu: root altında, başladığı anın adını taşıyan yeni bir klasör. Kontrol ve video iş parçacıkları
    aynı anda yazabilir; dosyalar bir kilitle korunur."""

    def __init__(self, root: Path, meta: dict[str, Any]) -> None:
        started = time.time()
        moment = time.localtime(started)
        # 1.0'daki ad: tarih_saat_ms. Klasör zaten varsa hata verir; başka bir kaydın üstüne yazılmaz.
        self.path = root / f"{time.strftime('%Y%m%d_%H%M%S', moment)}_{int(started * 1000) % 1000:03d}"
        self.path.mkdir(parents=True)
        meta = {**meta, "started": time.strftime("%Y-%m-%dT%H:%M:%S", moment), "writer": WRITER}
        (self.path / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        self.counts = dict.fromkeys(("telemetry", "events", "clock", "packets", "skipped"), 0)
        self.error: str | None = None  # yazma hatası: kayıt durdu
        self._lock = threading.Lock()
        self._stopped = False
        self._format: tuple[int, int, int] | None = None  # ilk karenin kodeği, genişliği, yüksekliği
        self._files: dict[str, IO[bytes]] = {}
        for name in ("telemetry", "events", "clock"):
            self._files[name] = (self.path / f"{name}.jsonl").open("wb")

    def message(self, message: dict[str, Any], t_pc: float) -> None:
        """Köprünün pong dışındaki bir mesajı ve PC'ye vardığı an. telem → telemetry.jsonl, öteki türler →
        events.jsonl."""
        name = "telemetry" if message["type"] == "telem" else "events"
        with self._lock:
            if self._write(name, protocol.encode({**message, "t_pc": round(t_pc, 1)})):
                self.counts[name] += 1

    def clock(self, sample: protocol.ClockSample) -> None:
        """Bir pong'un saat örneği; süzülmemiş."""
        row = {
            "t_pc": round(sample.t_pc, 1),
            "offset_ms": round(sample.offset_ms, 3),
            "rtt_ms": round(sample.rtt_ms, 3),
        }
        with self._lock:
            if self._write("clock", protocol.encode(row)):
                self.counts["clock"] += 1

    def packet(self, header: protocol.VideoHeader, payload: bytes, t_pc: float) -> None:
        """Bir kare: baytları video dosyasına, satırı frames.csv'ye; önce baytlar. Satırı yazılamamış baytları okuyucu
        atlar. Kodeği ya da çözünürlüğü ilk kareden farklı kare yazılmaz, çünkü okuyucu tek biçimli video ister."""
        kind = (header.codec, header.width, header.height)
        with self._lock:
            if self._stopped:
                return
            if self._format is None:
                self._format = kind
                if not self._open_video(header.codec):
                    return
            if kind != self._format:
                self.counts["skipped"] += 1
                if self.counts["skipped"] == 1:
                    log.warning(
                        "kayıt: kodeği ya da çözünürlüğü değişen kareler yazılmıyor (%s → %s)", self._format, kind
                    )
                return
            number = self.counts["packets"]
            row = f"{number},{header.t_bridge},{header.pts},{t_pc:.1f},{int(header.keyframe)},{len(payload)},"
            row += f"{header.width},{header.height},{header.seq}\n"
            if self._write("video", payload) and self._write("frames", row.encode()):
                self.counts["packets"] += 1

    def screen(self, t_pc: float, bright: bool) -> None:
        """Masa testinin ekran işaretinde bir değişim (kasif.screen): PC saatiyle an ve ekranın yeni rengi."""
        self._row("screen", {"t_pc": round(t_pc, 1), "bright": bright})

    def sent(self, line: bytes, t_pc: float) -> None:
        """Köprüye yollanan bir komut (`cmd`) ya da sanal çubuk (`stick`) ve yollandığı an: commands.jsonl. Uçuşta ters
        giden bir hareketin kimden geldiği (klavye, otopilot, pilot) buradan ayrılır."""
        self._row("commands", {**protocol.decode(line), "t_pc": round(t_pc, 1)})

    def _row(self, name: str, row: dict[str, Any]) -> None:
        """Satırı name.jsonl'a yazar. Her kayıtta bulunmayan dosya: ilk satırda açılır."""
        with self._lock:
            if self._stopped:
                return
            if name not in self._files:
                try:
                    self._files[name] = (self.path / f"{name}.jsonl").open("wb")
                except OSError as error:
                    self._fail(error)
                    return
            self._write(name, protocol.encode(row))

    def close(self) -> None:
        with self._lock:
            self._close_files()

    def __enter__(self) -> Recorder:
        return self

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        self.close()

    def _open_video(self, codec: int) -> bool:
        """Kilit tutulurken çağrılır: ilk karede video dosyası ve frames.csv açılır."""
        try:
            self._files["video"] = (self.path / VIDEO_FILES[codec]).open("wb")
            self._files["frames"] = (self.path / "frames.csv").open("wb")
        except OSError as error:
            self._fail(error)
            return False
        return self._write("frames", (",".join(FRAMES_COLUMNS) + "\n").encode())

    def _write(self, name: str, data: bytes) -> bool:
        """Kilit tutulurken çağrılır. Veri hemen işletim sistemine teslim edilir (flush). Yazma hatasında kayıt durur;
        çağıran canlı kaynak etkilenmez."""
        if self._stopped:
            return False
        try:
            file = self._files[name]
            file.write(data)
            file.flush()
        except OSError as error:
            self._fail(error)
            return False
        return True

    def _fail(self, error: OSError) -> None:
        log.error("kayıt durdu: %s (%s)", error, self.path)
        self.error = str(error)
        self._close_files()

    def _close_files(self) -> None:
        self._stopped = True
        for file in self._files.values():
            with contextlib.suppress(OSError):  # veri her yazmada teslim edildi; kapatma hatası veri kaybettirmez
                file.close()
        self._files.clear()


def main(argv: list[str] | None = None) -> int:
    """Köprüye bağlanır ve aldığı her şeyi paths.recordings altına kaydeder. Saniyede bir durum satırı yazar."""
    parser = argparse.ArgumentParser(
        prog="scripts/kaydet.py", description="Köprüye bağlanır ve aldığı her şeyi kaydeder. Ctrl+C ile durur."
    )
    parser.add_argument("host", help="köprünün, yani telefonun IP adresi")
    parser.add_argument("--port", type=int, default=protocol.CONTROL_PORT, help="kontrol bağlantı noktası")
    parser.add_argument("--seconds", type=float, default=math.inf, help="bu kadar saniye sonra durur")
    parser.add_argument(
        "--masa",
        action="store_true",
        help="otomatik masa testi: gimbal düzlenir, 60 s ekran işareti (kamera ekrana bakar), sonra gimbal taraması; "
        "kayıt test bitince durur",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        key = config.bridge_key()
    except ValueError as error:  # anahtar yok ya da bozuk: kayıt klasörü hiç açılmaz
        print(f"kayıt başlamadı: {error}")
        return 1
    with Recorder(config.load().recordings, {"host": args.host, "port": args.port}) as recorder:
        print(f"kayıt: {recorder.path}", flush=True)
        with LiveSource(args.host, args.port, key=key, recorder=recorder) as source:
            reader = threading.Thread(target=_drain, args=(source,), daemon=True)
            reader.start()
            started = time.monotonic()

            def status() -> None:
                print(_status(time.monotonic() - started, source, recorder), flush=True)

            try:
                if args.masa:
                    _desk_test(source, recorder, status)
                else:
                    while (elapsed := time.monotonic() - started) < args.seconds:
                        time.sleep(min(1.0, args.seconds - elapsed))
                        status()
            except KeyboardInterrupt:
                pass
        reader.join()
    counts = recorder.counts
    print(f"kayıt bitti: {counts['packets']} kare, {counts['telemetry']} telemetri, {counts['clock']} saat örneği")
    return 0 if recorder.error is None else 1


def _drain(source: LiveSource) -> None:
    """Kareleri okuyup bırakır. Okunmayan kareler bellekte birikirdi; koruma ve çözücü de böylece çalışır."""
    for _frame in source:
        pass


def _desk_test(source: LiveSource, recorder: Recorder, status: Callable[[], None]) -> None:
    """Otomatik masa testi (MASA.md): gimbal düzlenir, ekran 60 s yanıp söner, sonra gimbal 4 kez aşağı yukarı taranır.
    Gimbali köprü komutla oynatır: her testte aynı, pürüzsüz hareket; insan eli değmez (sahibinin isteği, 2026-11-27).
    Her hareketten sonra gimbalin hedefine varıp varmadığına telemetriden bakılır: köprünün "yaptım" yanıtı yalnız
    DJI'ın komutu kabul ettiğini söyler. Varmadıysa (ör. takılı gimbal) uyarı ve drone'un durumu yazılır; fark bu
    kayıttan ölçülemeyebilir."""
    if not source.wait_connected(CONNECT_WAIT_S):
        print(f"masa testi yapılmadı: köprüye {CONNECT_WAIT_S:.0f} s'de bağlanılamadı", flush=True)
        return
    print(
        "masa testi: gimbal düzleniyor, kamera ekrana baksın; ekran 60 s yanıp sönecek (Esc: erken bitir)", flush=True
    )
    sent = [source.command("gimbal", {"pitch": 0.0})]
    time.sleep(SETTLE_S)
    missed = 0 if _reached(source, 0.0) else 1  # hedefine varmayan hareket
    if screen.flash(recorder.screen, status):
        return  # Ctrl+C: kayıt da biter
    print("ekran işareti bitti: gimbal taranıyor", flush=True)
    for _ in range(SWEEPS):
        for pitch in (SWEEP_PITCH, 0.0):
            sent.append(source.command("gimbal", {"pitch": pitch}))
            time.sleep(HOLD_S)
            status()
            missed += not _reached(source, pitch)
    failed = sum(number is None or source.acks.get(number, {}).get("ok") is not True for number in sent)
    problems = [f"{failed}/{len(sent)} gimbal komutu yapılmadı"] if failed else []
    problems += [f"gimbal {missed}/{len(sent)} harekette hedefine varmadı"] if missed else []
    if problems:
        print(f"UYARI: {'; '.join(problems)}; fark bu kayıttan ölçülemeyebilir{_drone_status(source)}", flush=True)
    else:
        print(f"masa testi bitti: {len(sent)} gimbal hareketi yapıldı, hepsi hedefine vardı", flush=True)


def _reached(source: LiveSource, pitch: float) -> bool:
    """En son telemetrideki gimbal açısı hedefin REACH_DEG yakınında mı?"""
    sample = source.last_telemetry
    return sample is not None and sample.gimbal is not None and abs(sample.gimbal[1] - pitch) <= REACH_DEG


def _drone_status(source: LiveSource) -> str:
    """Drone'un o anki durum mesajı (telemetrinin status alanı), uyarıya eklenmek üzere; yoksa boş."""
    sample = source.last_telemetry
    state = sample.raw.get("status") if sample is not None else None
    if not isinstance(state, dict) or not state.get("name"):
        return ""
    return f". Drone'un durumu: {state['name']} ({state.get('text', '')})"


def _status(seconds: float, source: LiveSource, recorder: Recorder) -> str:
    offset = source.clock.offset_ms
    clock = "yok" if offset is None else f"{offset:+.1f} ms".replace(".", ",")
    counts = recorder.counts
    parts = [
        f"{seconds:.0f} s",
        f"bağlantı {source.connections}",
        f"kare {counts['packets']} (kullanılamayan {source.guard.dropped})",
        f"telemetri {counts['telemetry']}",
        f"saat farkı {clock}",
        f"video–telemetri farkı {source.lag.lag_ms:.0f} ms ({_lag_note(source.lag)})",
    ]
    if recorder.error is not None:
        parts.append(f"KAYIT DURDU: {recorder.error}")
    return " · ".join(parts)


def _lag_note(estimator: LagEstimator) -> str:
    """Farkın durumu. Sahibinin kuralları (2026-11-27): her kalkıştan sonra gimbal bir kez aşağı yukarı oynatılır;
    uçarken fark en geç 60 s'de bir yeniden ölçülür (gimbal taraması ya da gövde dönüşü)."""
    if estimator.age_ms is None:
        return "ölçülmedi: gimbali bir kez aşağı yukarı oynatın" if estimator.flying else "henüz ölçülmedi"
    note = f"{estimator.age_ms / 1000:.0f} s önce ölçüldü"
    return f"{note}: dönüş gerekli" if estimator.stale else note
