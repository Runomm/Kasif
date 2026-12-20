"""Kayıt okuyucu: bir kayıt oturumunun klasörünü okur. Biçim ve kurallar: docs/bilesenler/KAYIT.md

Video paketleri dosyadan, frames.csv'deki bayt sayılarıyla birebir ayrılır. Köprü her kareyi tek parça yolladı, kayıt
cihazı da her parçayı sırayla dosyaya ekledi; böylece hangi baytın hangi satıra ait olduğu tahmin edilmez."""

from __future__ import annotations

import csv
import itertools
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from kasif import motion, protocol

FRAMES_COLUMNS = ["packet", "t_bridge", "pts", "t_pc", "keyframe", "bytes", "width", "height", "seq"]
OLD_FRAMES_COLUMNS = FRAMES_COLUMNS[:-1]  # 1.0 kayıtları: köprünün sıra numarası yok
VIDEO_CODECS = {"video.h264": "h264", "video.h265": "hevc"}  # dosya adı → PyAV kodek adı

Floats = npt.NDArray[np.float64]
Ints = npt.NDArray[np.int64]


class RecordingError(ValueError):
    """Kayıt klasörü biçime uymuyor; okunursa yanlış veri verirdi."""


@dataclass(frozen=True)
class Packets:
    """frames.csv: her satır bir video paketi, yani bir kare. Zamanlar ms."""

    t_bridge: Floats  # köprü saati: paketin köprüye vardığı an; kare zamanı olarak bu kullanılır
    pts: Floats  # DJI'ın zamanı; güvenilmez, yalnız saklanır (KOPRU.md, K4)
    t_pc: Floats  # PC saati: paketin PC'ye vardığı an
    keyframe: npt.NDArray[np.bool_]
    offset: Ints  # paketin video dosyasında başladığı bayt
    size: Ints  # bayt
    width: int
    height: int
    seq: Ints | None  # köprünün sıra numarası (KORUMA.md, kural 4); 1.0 kayıtlarında yok

    def __len__(self) -> int:
        return len(self.t_bridge)


@dataclass(frozen=True)
class Clock:
    """clock.jsonl: köprü saati = PC saati + offset_ms. 1.0'ın kayıt cihazı saniyede bir süzülmüş farkı, 2.0'ınki
    (meta.json'da writer) her pong'un ham örneğini yazar."""

    t_pc: Floats
    offset_ms: Floats
    rtt_ms: Floats


@dataclass(frozen=True)
class Screen:
    """screen.jsonl, yalnız masa testinde: ekran işaretinin her değişimi (kasif.screen); PC saatiyle an ve ekranın
    yeni rengi."""

    t_pc: Floats
    bright: npt.NDArray[np.bool_]


@dataclass(frozen=True)
class Recording:
    path: Path
    meta: dict[str, Any]  # bağlantı bilgisi ve köprünün hello mesajı
    telemetry: list[protocol.Telemetry]  # dosyadaki sırayla
    events: list[dict[str, Any]]  # ack, event, log ve hello mesajları
    clock: Clock
    video: Path | None  # None: bu kayıtta video yok
    codec: str | None  # PyAV kodek adı
    packets: Packets | None
    warnings: list[str]  # okurken atlananlar
    screen: Screen | None = None  # None: masa testi kaydı değil

    def payloads(self, start: int = 0, stop: int | None = None) -> Iterator[tuple[int, bytes]]:
        """Video paketlerini sırayla (paket numarası, bayt) olarak verir; start ile stop arasındakileri (stop hariç)."""
        if self.video is None or self.packets is None:
            return
        stop = len(self.packets) if stop is None else min(stop, len(self.packets))
        with self.video.open("rb") as file:
            if start < stop:
                file.seek(int(self.packets.offset[start]))
            for index in range(start, stop):
                yield index, file.read(int(self.packets.size[index]))


def load(path: Path) -> Recording:
    """Kayıt klasörünü okur. Onarılabilen hasar (yarım satır, kısa ya da uzun video dosyası) atlanır ve warnings'e
    yazılır; biçime uymayan klasör RecordingError verir."""
    warnings: list[str] = []
    meta = _meta(path / "meta.json", warnings)
    telemetry = _telemetry(path / "telemetry.jsonl", _steering(path / "commands.jsonl", warnings), warnings)
    events = _events(path / "events.jsonl", warnings)
    clock = _clock(path / "clock.jsonl", warnings)
    video, codec, packets = _video(path, warnings)
    screen = _screen(path / "screen.jsonl", warnings)
    return Recording(path, meta, telemetry, events, clock, video, codec, packets, warnings, screen)


def _objects(path: Path, warnings: list[str]) -> Iterator[tuple[int, dict[str, Any]]]:
    """JSONL dosyasındaki nesneler (satır numarası, nesne). JSON nesnesi olmayan satır atlanır."""
    if not path.exists():
        return
    with path.open("rb") as file:
        for number, line in enumerate(file, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except ValueError:  # yarım kalmış satır ya da UTF-8 olmayan bayt
                value = None
            if isinstance(value, dict):
                yield number, value
            else:
                warnings.append(f"{path.name}:{number}: JSON nesnesi değil, atlandı")


def _meta(path: Path, warnings: list[str]) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_bytes())
    except ValueError:
        value = None
    if not isinstance(value, dict):
        warnings.append(f"{path.name}: JSON nesnesi değil, atlandı")
        return {}
    return value


def _steering(path: Path, warnings: list[str]) -> motion.Steering:
    """Kayıtta yollanmış sanal çubuklar (eski kayıtlarda yok)."""
    steering = motion.Steering()
    for _, message in _objects(path, warnings):
        if message.get("type") == "stick":
            steering.sent(message["t_pc"], message["fwd"], message["right"])
    return steering


def _telemetry(path: Path, steering: motion.Steering, warnings: list[str]) -> list[protocol.Telemetry]:
    result: list[protocol.Telemetry] = []
    for number, message in _objects(path, warnings):
        try:
            result.append(protocol.telemetry(message, steering.expected(message, message.get("t_pc", 0.0))))
        except protocol.ProtocolError as error:
            warnings.append(f"{path.name}:{number}: {error}")
    backwards = sum(1 for before, after in itertools.pairwise(result) if after.t < before.t)
    if backwards:  # telefonun saati oturum ortasında geri ayarlanmış olabilir
        warnings.append(f"{path.name}: köprü zamanı {backwards} kez geri gitti")
    return result


def _events(path: Path, warnings: list[str]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for number, message in _objects(path, warnings):
        if isinstance(message.get("type"), str):
            result.append(message)
        else:
            warnings.append(f"{path.name}:{number}: 'type' alanı yok, atlandı")
    return result


def _clock(path: Path, warnings: list[str]) -> Clock:
    rows: list[tuple[float, float, float]] = []
    for number, sample in _objects(path, warnings):
        if sample.get("offset_ms") is None:  # eşitleme henüz ilk yanıtını almamıştı
            continue
        try:
            t_pc, offset, rtt = (protocol.number(sample.get(key), key) for key in ("t_pc", "offset_ms", "rtt_ms"))
            rows.append((t_pc, offset, rtt))
        except protocol.ProtocolError as error:
            warnings.append(f"{path.name}:{number}: {error}")
    table = np.array(rows, dtype=np.float64).reshape(len(rows), 3)
    return Clock(table[:, 0], table[:, 1], table[:, 2])


def _screen(path: Path, warnings: list[str]) -> Screen | None:
    if not path.exists():
        return None
    times: list[float] = []
    colors: list[bool] = []
    for number, change in _objects(path, warnings):
        try:
            t_pc = protocol.number(change.get("t_pc"), "t_pc")
        except protocol.ProtocolError as error:
            warnings.append(f"{path.name}:{number}: {error}")
            continue
        if not isinstance(change.get("bright"), bool):
            warnings.append(f"{path.name}:{number}: bright mantıksal olmalı, atlandı")
            continue
        times.append(t_pc)
        colors.append(change["bright"])
    return Screen(np.array(times, dtype=np.float64), np.array(colors, dtype=bool))


def _video(path: Path, warnings: list[str]) -> tuple[Path | None, str | None, Packets | None]:
    found = [path / name for name in VIDEO_CODECS if (path / name).exists()]
    frames = path / "frames.csv"
    if not frames.exists():
        if found:
            raise RecordingError(f"{path.name}: video dosyası var ama frames.csv yok")
        return None, None, None
    if len(found) != 1:
        raise RecordingError(f"{path.name}: frames.csv'nin yanında tek bir video dosyası olmalı, bulunan: {len(found)}")
    video = found[0]
    return video, VIDEO_CODECS[video.name], _packets(frames, video.stat().st_size, warnings)


def _packets(frames: Path, video_bytes: int, warnings: list[str]) -> Packets:
    with frames.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, [])
        if header not in (FRAMES_COLUMNS, OLD_FRAMES_COLUMNS):
            raise RecordingError(f"frames.csv başlığı beklenenden farklı: {header}")
        rows = [row for row in reader if row]
    try:
        table = np.array(rows, dtype=np.float64).reshape(len(rows), len(header))
    except ValueError as error:
        raise RecordingError(f"frames.csv: sayı olmayan ya da eksik alan ({error})") from error
    packet, t_bridge, pts, t_pc, keyframe, size, width, height = table.T[: len(OLD_FRAMES_COLUMNS)]
    seq = table[:, -1].astype(np.int64) if header == FRAMES_COLUMNS else None
    if not np.array_equal(packet, np.arange(len(rows))):
        raise RecordingError("frames.csv: paket numaraları 0'dan başlayıp birer artmalı")
    if not np.isin(keyframe, (0, 1)).all():
        raise RecordingError("frames.csv: keyframe 0 ya da 1 olmalı")
    if (size <= 0).any():
        raise RecordingError("frames.csv: boş paket")
    if len(set(zip(width, height, strict=True))) > 1:
        raise RecordingError("frames.csv: çözünürlük kayıt içinde değişiyor")
    sizes = size.astype(np.int64)
    ends = np.cumsum(sizes)
    complete = int(np.searchsorted(ends, video_bytes, side="right"))  # dosyaya tam sığan paket sayısı
    total = int(ends[-1]) if len(rows) else 0
    if complete < len(rows):  # kayıt yazılırken kesilmiş
        warnings.append(f"video dosyası kısa: son {len(rows) - complete} paket atıldı")
    elif total < video_bytes:  # paket dosyaya yazılmış ama satırı yazılamamış
        warnings.append(f"video dosyasının sonundaki {video_bytes - total} bayt satırsız, atlandı")
    keep = slice(0, complete)
    if complete and not keyframe[0]:
        warnings.append("ilk paket I-kare değil: ilk I-kareye kadar görüntü çözülemez")
    backwards = int((np.diff(t_bridge[keep]) < 0).sum())
    if backwards:  # telefonun saati oturum ortasında geri ayarlanmış olabilir
        warnings.append(f"frames.csv: kare zamanı {backwards} kez geri gitti")
    return Packets(
        t_bridge=t_bridge[keep],
        pts=pts[keep],
        t_pc=t_pc[keep],
        keyframe=keyframe[keep] == 1,
        offset=(ends - sizes)[keep],
        size=sizes[keep],
        width=int(width[0]) if len(rows) else 0,
        height=int(height[0]) if len(rows) else 0,
        seq=None if seq is None else seq[keep],
    )
