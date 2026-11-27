"""Kayıt cihazı: canlı kaynağın köprüden aldığı her şeyi, alındığı anda diske yazar (docs/bilesenler/KAYIT.md).

Biçim, kayıt okuyucunun (kasif.recording) okuduğu biçimdir; 1.0'ın kayıtlarıyla aynı. Tek fark clock.jsonl'da: her
pong'un kendi örneği yazılır. 1.0 saniyede bir, süzülmüş farkı yazıyordu; süzülmüş fark örneklerden yeniden bulunur.

Canlı kaynağın kontrol ve video iş parçacıkları yazar; kareleri okuyan taraf yavaşlasa da kayıt eksik kalmaz. Her satır
ve her kare yazılınca işletim sistemine teslim edilir: program çökerse en çok son satır yarım kalır, okuyucu onu atlar.
Disk dolarsa kayıt durur ama canlı kaynak sürer: drone, kayıt yazılamıyor diye kör kalmamalı.

Komut satırı: python scripts/kaydet.py <telefonun IP'si> [--seconds N] [--masa]. Ctrl+C ile durur. --masa: masa
testi; önce 60 s ekran işareti (kasif.screen), sonra gimbal taraması."""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import math
import threading
import time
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
        """Masa testinin ekran işaretinde bir değişim (kasif.screen): PC saatiyle an ve ekranın yeni rengi. screen.jsonl
        ilk değişimde açılır; yalnız masa testi kayıtlarında vardır."""
        with self._lock:
            if self._stopped:
                return
            if "screen" not in self._files:
                try:
                    self._files["screen"] = (self.path / "screen.jsonl").open("wb")
                except OSError as error:
                    self._fail(error)
                    return
            self._write("screen", protocol.encode({"t_pc": round(t_pc, 1), "bright": bright}))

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
        help="masa testi: önce 60 s ekran işareti (drone'un kamerası ekrana bakar), sonra gimbal taraması",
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

            stopped = False
            if args.masa:
                print("masa testi: kamera ekrana baksın; ekran 60 s yanıp sönecek (Esc: erken bitir)", flush=True)
                stopped = screen.flash(recorder.screen, status)
                if not stopped:
                    print("ekran işareti bitti: gimbali birkaç kez aşağı yukarı oynatın; bitince Ctrl+C", flush=True)
            try:
                while not stopped and (elapsed := time.monotonic() - started) < args.seconds:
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
