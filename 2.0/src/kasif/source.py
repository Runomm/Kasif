"""Ortak kaynak: kayıttan ve canlı köprüden aynı kare akışı (docs/bilesenler/KAYNAK.md).

Sistemin geri kalanı yalnız Frame görür; karenin kayıttan mı canlı köprüden mi geldiğini bilmez. Benzetme: televizyonun
kaynak seçicisi. Görüntü antenden de gelse USB bellekten de gelse ekran onu aynı biçimde gösterir. İki kaynak da
paketleri ve telemetriyi aynı Assembler'dan geçirir; aralarındaki tek fark, bunların nereden geldiği."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, replace

import av
import numpy as np
import numpy.typing as npt

from kasif import h264, protocol, recording
from kasif.decoder import DecodeError, Decoder
from kasif.guard import Guard
from kasif.lag import LagEstimator
from kasif.limits import TelemetryGuard

Angles = tuple[float, float, float]
Values = tuple[float, ...]

TELEMETRY_GAP_MS = 250.0  # iki telemetri arası bundan uzunsa açı ara değerlenmez (normali 100 ms)
WAIT_MS = 500.0  # kare, kendinden sonraki telemetriyi akış zamanında en çok bu kadar bekler
KEEP_MS = 1000.0  # bundan eski telemetri atılır; geç gelen bir kare yine de ara değerlenebilsin


@dataclass(frozen=True)
class Frame:
    """Kaynağın verdiği kare: numarası ve zamanı, türü, o anki telemetri değerleri ve görüntünün kendisi. Telemetri
    değerleri karenin çekildiği ana (t − fark) ara değerlenmiştir; bilinmiyorsa None."""

    index: int  # paket numarası: kaynaktaki sırası
    t: float  # köprü saati, ms: karenin köprüye vardığı an
    keyframe: bool  # I-kare
    usable: bool  # kayıp kare korumasından geçti ve çözüldü; haritaya yalnız bunlar girer
    image: av.VideoFrame | None  # çözülmüş görüntü; kullanılamayan karede None
    attitude: Angles | None  # gövde roll, pitch, yaw; derece
    gimbal: Angles | None  # gimbal roll, pitch, yaw; derece
    velocity: Angles | None = None  # hız, m/s, kuzey-doğu-aşağı (kare seçicinin yer değiştirmesi için)
    altitude: float | None = None  # m, kalkış noktasına göre (barometrik)
    tof: float | None = None  # m, aşağıdaki ilk yüzeye; DJI ToF'u kullanmıyorsa None
    # Ara değerlenmez: karenin anından önceki son telemetrinin değeri (köprü 3.0.0; eski kayıtlarda None)
    sticks: tuple[float, float, float, float] | None = None  # kumanda çubukları (protocol.Telemetry.sticks)
    positioning: str | None = None  # DJI'ın konum kaynağı
    flying: bool | None = None  # drone havada mı (DJI'ın söylediği; canlı uçuşta haritalama yalnız havada)

    def rgb(self) -> npt.NDArray[np.uint8]:
        """Renkli görüntü (yükseklik × genişlik × 3). Çevirme ~1 ms sürer; yalnız kullanılacak kare çevrilir."""
        if self.image is None:
            raise ValueError(f"kare {self.index} kullanılamaz: görüntüsü yok")
        return np.asarray(self.image.to_ndarray(format="rgb24"), dtype=np.uint8)  # kopyalamaz; yalnız türü daraltır


def _wrap(angle: float) -> float:
    """Açıyı [-180, 180) aralığına getirir. 179° ile -179° arası 2°'dir, 358° değil."""
    return (angle + 180.0) % 360.0 - 180.0


def _bracket[T](moment: float, points: list[tuple[float, T]]) -> tuple[T, T, float] | None:
    """moment'ten önceki ve sonraki değer ve aradaki yeri (0: önceki, 1: sonraki). points: (an, değer), zaman sırasıyla.
    Biri yoksa ya da aralarında uzun boşluk varsa None."""
    before = after = None
    for point in points:
        if point[0] <= moment:
            before = point
        if point[0] >= moment:
            after = point
            break
    if before is None or after is None or after[0] - before[0] > TELEMETRY_GAP_MS:
        return None
    weight = (moment - before[0]) / (after[0] - before[0]) if after[0] > before[0] else 0.0
    return before[1], after[1], weight


def _at(moment: float, points: list[tuple[float, Angles | None]]) -> Angles | None:
    """Bir açının moment'teki değeri: önceki ve sonraki değerin arasında doğrusal ara değer (kuzeyden geçerken de)."""
    found = _bracket(moment, points)
    return None if found is None else _between(*found)


def _linear(moment: float, points: list[tuple[float, Values | None]]) -> Values | None:
    """Açı olmayan değerlerin (hız, yükseklik, ToF) moment'teki değeri: doğrusal ara değer."""
    found = _bracket(moment, points)
    if found is None:
        return None
    before, after, weight = found
    if before is None or after is None:
        return None
    return tuple(a + weight * (b - a) for a, b in zip(before, after, strict=True))


def _between(before: Angles | None, after: Angles | None, weight: float) -> Angles | None:
    """İki açı üçlüsü arasında doğrusal ara değer; weight 0'da before, 1'de after."""
    if before is None or after is None:
        return None
    roll, pitch, yaw = (_wrap(a + weight * _wrap(b - a)) for a, b in zip(before, after, strict=True))
    return roll, pitch, yaw


class Assembler:
    """Paketleri ve telemetriyi geliş sırasıyla alır; kareleri, o anki açılarıyla birlikte verir.

    Telemetri saniyede 10, kare 30 kez gelir. Bir karenin açısı, çekildiği andan önceki ve sonraki açı değerinin
    arasından hesaplanır. Açılar, değerin köprüye vardığı ana yerleşir (protocol.placed, K1). Çekildiği an: damgası −
    video ile telemetri arasındaki fark. Farkı lag (LagEstimator) uçarken öğrenir. Kare, çekildiği andan sonraki değer
    gelene kadar bekletilir; fark yüzünden çoğu zaman o değer çoktan gelmiştir."""

    def __init__(self, lag: LagEstimator | None = None) -> None:
        self.lag = LagEstimator() if lag is None else lag
        self.guard = Guard()
        self.limits = TelemetryGuard()  # telemetrinin fiziksel sınırları (SINIRLAR.md): aşan örnek atılır
        self._parser = h264.Parser()
        self._decoder = Decoder("h264")
        self._telemetry: deque[protocol.Telemetry] = deque()  # açıların anları zamandaki yerleri (placed)
        self._arrived: tuple[float | None, float | None] = (None, None)  # son tutum ve gimbal değerinin geldiği an
        self._pending: deque[Frame] = deque()
        self._now = -math.inf  # akışta görülen en yeni köprü zamanı, ms

    def packet(self, index: int, t: float, payload: bytes, codec: int = protocol.CODEC_H264) -> list[Frame]:
        """Bir video paketi (t: köprü zamanı, ms). Fişi denetlenir; kullanılabilirse çözülür. H.264 dışındaki kodekte
        fiş denetlenemez; kare kullanılmaz."""
        keyframe, image = False, None
        try:
            if codec != protocol.CODEC_H264:
                raise h264.ParseError(f"kodek {codec}: fiş yalnız H.264'te okunabiliyor")
            picture = self._parser.picture(payload)
        except h264.ParseError as error:
            self.guard.fail(t, f"paket {index}: {error}")
        else:
            keyframe = picture.idr
            if self.guard.check(t, picture):
                image = self._decode(index, t, payload)
        self.lag.frame(t, image)
        return self._add(Frame(index, t, keyframe, image is not None, image, None, None))

    def telemetry(self, sample: protocol.Telemetry) -> list[Frame]:
        if not self.limits.check(sample).accepted:
            return []  # bozuk örnek hiçbir yere girmez; bekçi günlüğe yazdı
        attitude_t = protocol.placed(sample.attitude_t, sample.t, self._arrived[0])
        gimbal_t = protocol.placed(sample.gimbal_t, sample.t, self._arrived[1])
        self._arrived = (sample.attitude_t, sample.gimbal_t)
        self._telemetry.append(replace(sample, attitude_t=attitude_t, gimbal_t=gimbal_t))
        self.lag.telemetry(sample)
        self._now = max(self._now, sample.t)
        return self._ready()

    def finish(self) -> list[Frame]:
        """Akış bitti: bekleyen kareler, sonraki telemetri gelmemiş olsa da verilir."""
        frames = [self._complete(frame) for frame in self._pending]
        self._pending.clear()
        return frames

    def _decode(self, index: int, t: float, payload: bytes) -> av.VideoFrame | None:
        try:
            frames = self._decoder.decode(index, payload)
        except DecodeError as error:
            self.guard.fail(t, str(error))
            return None
        # Drone'un akışında her paket hemen kendi karesini verir (COZUCU.md); vermezse akış beklenmedik biçimde
        if [frame.pts for frame in frames] != [index]:
            self.guard.fail(t, f"paket {index} tek kare vermedi ({len(frames)} kare)")
            return None
        return frames[0]

    def _add(self, frame: Frame) -> list[Frame]:
        self._pending.append(frame)
        self._now = max(self._now, frame.t)
        return self._ready()

    def _ready(self) -> list[Frame]:
        """Sonraki açı değerleri gelmiş ya da beklemesi dolmuş kareler, sırayla."""
        last = self._telemetry[-1] if self._telemetry else None
        latest = -math.inf if last is None else min(last.attitude_t, last.gimbal_t)
        ready = []
        while self._pending and (
            self._pending[0].t - self.lag.lag_ms <= latest or self._pending[0].t < self._now - WAIT_MS
        ):
            ready.append(self._complete(self._pending.popleft()))
        horizon = min(self._pending[0].t - self.lag.lag_ms if self._pending else math.inf, self._now - KEEP_MS)
        while len(self._telemetry) > 1 and self._telemetry[1].t <= horizon:
            self._telemetry.popleft()  # en eskisi kalır: sonraki karelerin "önceki" telemetrisi olabilir
        return ready

    def _complete(self, frame: Frame) -> Frame:
        """Karenin çekildiği andaki telemetri: tutum ve gimbal kendi anlarına göre (K1), öteki değerler mesajın anına
        göre ara değerlenir."""
        moment, samples = frame.t - self.lag.lag_ms, self._telemetry
        attitude = _at(moment, [(s.attitude_t, s.attitude) for s in samples])
        gimbal = _at(moment, [(s.gimbal_t, s.gimbal) for s in samples])
        velocity = _linear(moment, [(s.t, s.velocity) for s in samples])
        altitude = _linear(moment, [(s.t, None if s.altitude is None else (s.altitude,)) for s in samples])
        tof = _linear(moment, [(s.t, None if s.tof is None else (s.tof,)) for s in samples])
        latest = next((s for s in reversed(samples) if s.t <= moment), None)
        return replace(
            frame,
            attitude=attitude,
            gimbal=gimbal,
            velocity=None if velocity is None else (velocity[0], velocity[1], velocity[2]),
            altitude=None if altitude is None else altitude[0],
            tof=None if tof is None else tof[0],
            sticks=None if latest is None else latest.sticks,
            positioning=None if latest is None else latest.positioning,
            flying=None if latest is None else latest.flying,
        )


class RecordingSource:
    """Kayıttaki kareler, canlı köprüden gelmiş gibi: paketler ve telemetri köprü zamanı sırasıyla işlenir. Bir kez
    okunur (dosya gibi)."""

    def __init__(self, rec: recording.Recording, lag: LagEstimator | None = None) -> None:
        """lag: video ile telemetri arasındaki farkın tahmincisi; verilmezse uçarken öğrenen bir tane kurulur."""
        if rec.packets is None:
            raise ValueError(f"{rec.path.name}: kayıtta video yok")
        if rec.codec != "h264":
            raise ValueError(f"{rec.path.name}: kayıp kare koruması yalnız H.264 akışında var, kayıt {rec.codec}")
        self._assembler = Assembler(lag)
        self.guard = self._assembler.guard
        self.lag = self._assembler.lag
        self._frames = self._replay(rec, rec.packets)

    def __iter__(self) -> Iterator[Frame]:
        return self._frames

    def _replay(self, rec: recording.Recording, packets: recording.Packets) -> Iterator[Frame]:
        assembler = self._assembler
        telemetry = iter(rec.telemetry)
        sample = next(telemetry, None)
        for index, payload in rec.payloads():
            t = float(packets.t_bridge[index])
            while sample is not None and sample.t <= t:
                yield from assembler.telemetry(sample)
                sample = next(telemetry, None)
            yield from assembler.packet(index, t, payload)
        while sample is not None:
            yield from assembler.telemetry(sample)
            sample = next(telemetry, None)
        yield from assembler.finish()
