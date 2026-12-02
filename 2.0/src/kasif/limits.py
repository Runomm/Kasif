"""Telemetrinin fiziksel sınırları (docs/bilesenler/SINIRLAR.md; karar 0011).

Bozuk bir değer (köprüde, radyoda ya da DJI'da bozulmuş) haritayı ve emniyeti bozabilir. İki tür sınır var:
- mutlak: değer hiç olamayacak yerde; ör. yer hızı 30 m/s'den büyük (Mini 3 en çok 16 m/s uçar, 10,7 m/s'lik rüzgâr
  arkadan eserse yere göre ~27 m/s'yi bulabilir);
- sıçrama: değer fiziğin izin verdiğinden hızlı değişmiş; ör. 0,1 s'de 0'dan 10 m/s'ye. Bozuk değerlerin çoğu mutlak
  sınırın içinde kalır; onları bu sınır yakalar.
Ayrıca köprünün zamanı yalnız ileri gider.

Sınırı aşan örnek bütünüyle atılır ve günlüğe yazılır; sıçrama, son kabul edilen örneğe göre ölçülür. Aynı alan kısa
sürede tekrar tekrar sınırı aşarsa o alan güvenilmez sayılır ve uyarı verilir; aşmalar biterse yeniden güvenilir olur.
İstasyon çökmez. Yükseklik eksi olabilir: barometrik yükseklik kalkış noktasına göredir (çatıdan kalkışta eksi)."""

from __future__ import annotations

import logging
import math
from collections import deque
from dataclasses import dataclass, field

from kasif import protocol

log = logging.getLogger(__name__)

# Mutlak sınırlar: alan → (en küçük, en büyük)
ABSOLUTE = {
    "speed": (0.0, 30.0),  # yer hızı (yatay), m/s
    "vertical_speed": (-10.0, 10.0),  # m/s; Mini 3 en çok 5 m/s çıkar, 3,5 m/s iner; pay bırakıldı
    "altitude": (-500.0, 3000.0),  # m, kalkış noktasına göre; eksi olabilir
    "tof": (0.0, 15.0),  # m; ToF'un menzili ~8 m
    "battery": (0.0, 100.0),  # %
    "roll": (-180.0, 180.0),  # gövde, derece
    "pitch": (-180.0, 180.0),
    "yaw": (-180.0, 180.0),
    "gimbal_pitch": (-135.0, 90.0),  # gimbalin mekanik aralığı geniş tutuldu
    "gimbal_yaw": (-180.0, 180.0),
}
# Sıçrama sınırları: alan → (en büyük değişim hızı, birim/s; ölçüm adımı payı). Pay, DJI'ın yuvarlamasından gelen
# tek adımlık oynamanın sıçrama sayılmamasını sağlar (hız 0,1 m/s, yükseklik 0,1 m adımla gelir).
RATES = {
    "speed": (20.0, 0.2),  # 20 m/s²: Mini 3'ün sert frenden de hızlı
    "vertical_speed": (20.0, 0.2),
    "altitude": (15.0, 0.2),  # m/s
    "battery": (5.0, 1.0),  # %/s; pil saniyede birkaç puan düşmez
    "roll": (720.0, 1.0),  # derece/s; DJI'ın en hızlı dönüşünün birkaç katı
    "pitch": (720.0, 1.0),
    "yaw": (720.0, 1.0),
    "gimbal_pitch": (720.0, 1.0),
    "gimbal_yaw": (720.0, 1.0),
}
ANGLES = {"roll", "pitch", "yaw", "gimbal_pitch", "gimbal_yaw"}  # 360° atlaması sıçrama sayılmaz
# ToF'un sıçraması bozulma değil: drone bir eşyanın üstüne gelince değer bir anda değişir (karar 0011, üç tanık).
REPEAT = 3  # bir alan bu kadar kez ...
REPEAT_MS = 10_000.0  # ... bu süre içinde sınırı aşarsa güvenilmez sayılır
# Zaman bundan çok geri giderse bozulma değil, telefonun saatinin ayarlanmasıdır: örnek kabul edilir, sıçrama denetimi
# o örnekte yapılmaz. Daha az geri giden ya da aynı zamanlı örnek, yinelenen ya da sırası karışmış mesajdır; atılır.
CLOCK_RESET_MS = 1000.0


@dataclass(frozen=True)
class Violation:
    """Bir sınır aşması."""

    field: str
    kind: str  # "mutlak", "sıçrama" ya da "zaman"
    value: float
    limit: float  # aşılan sınır (sıçramada izin verilen en büyük değişim)
    t: float  # köprü zamanı, ms


@dataclass(frozen=True)
class Verdict:
    """Bir örneğin sonucu."""

    accepted: bool
    violations: tuple[Violation, ...]
    untrusted: frozenset[str]  # şu an güvenilmez sayılan alanlar


def values(sample: protocol.Telemetry) -> dict[str, float]:
    """Örnekteki sınırı olan alanlar; bilinmeyen alan yok sayılır."""
    out: dict[str, float] = {}
    if sample.velocity is not None:
        north, east, down = sample.velocity
        out["speed"] = math.hypot(north, east)
        out["vertical_speed"] = down
    for name, value in (("altitude", sample.altitude), ("tof", sample.tof), ("battery", sample.battery)):
        if value is not None:
            out[name] = value
    if sample.attitude is not None:
        out["roll"], out["pitch"], out["yaw"] = sample.attitude
    if sample.gimbal is not None:
        out["gimbal_pitch"], out["gimbal_yaw"] = sample.gimbal[1], sample.gimbal[2]
    return out


@dataclass
class TelemetryGuard:
    """Telemetrinin bekçisi: her örneği sınırlarla denetler, aşanı atar, tekrarlayanı güvenilmez sayar."""

    repeat: int = REPEAT
    repeat_ms: float = REPEAT_MS
    rejected: int = 0  # atılan örnek sayısı
    _last_t: float | None = None
    _last: dict[str, float] = field(default_factory=dict)  # son kabul edilen değerler
    _recent: dict[str, deque[float]] = field(default_factory=dict)  # alan → son aşmaların zamanları
    _untrusted: set[str] = field(default_factory=set)

    def check(self, sample: protocol.Telemetry) -> Verdict:
        found: list[Violation] = []
        t = sample.t
        if self._last_t is not None and t <= self._last_t:
            if self._last_t - t > CLOCK_RESET_MS:
                log.warning(
                    "telemetri: köprünün saati %.1f s geri ayarlandı; sıçrama denetimi yeniden başlıyor",
                    (self._last_t - t) / 1000,
                )
                self._last_t = None
                self._last.clear()
            else:
                found.append(Violation("t", "zaman", t, self._last_t, t))
        current = values(sample)
        dt = (t - self._last_t) / 1000.0 if self._last_t is not None else None
        for name, value in current.items():
            low, high = ABSOLUTE[name]
            if not low <= value <= high:
                found.append(Violation(name, "mutlak", value, high if value > high else low, t))
                continue
            if dt is None or dt <= 0 or name not in RATES or name not in self._last:
                continue
            rate, step = RATES[name]
            change = value - self._last[name]
            if name in ANGLES:
                change = (change + 180.0) % 360.0 - 180.0
            allowed = rate * dt + step
            if abs(change) > allowed:
                found.append(Violation(name, "sıçrama", value, allowed, t))
        self._forget(t)
        if found:
            self.rejected += 1
            for violation in found:
                self._remember(violation)
            log.info("telemetri örneği atıldı (t=%.0f): %s", t, "; ".join(_describe(v) for v in found))
        else:
            self._last_t = t
            self._last.update(current)
        return Verdict(not found, tuple(found), frozenset(self._untrusted))

    def _remember(self, violation: Violation) -> None:
        times = self._recent.setdefault(violation.field, deque())
        times.append(violation.t)
        if len(times) >= self.repeat and violation.field not in self._untrusted:
            self._untrusted.add(violation.field)
            log.warning(
                "telemetri: %s güvenilmez (%.0f s içinde %d aşma)", violation.field, self.repeat_ms / 1000, len(times)
            )

    def _forget(self, t: float) -> None:
        """repeat_ms'den eski aşmaları unutur; aşması kalmayan alan yeniden güvenilir olur."""
        for name, times in self._recent.items():
            while times and times[0] < t - self.repeat_ms:
                times.popleft()
            if not times and name in self._untrusted:
                self._untrusted.discard(name)
                log.warning("telemetri: %s yeniden güvenilir", name)


def _describe(violation: Violation) -> str:
    if violation.kind == "zaman":
        return f"zaman geri gitti ({violation.value:.0f} ≤ {violation.limit:.0f})"
    if violation.kind == "mutlak":
        return f"{violation.field} = {violation.value:g}, sınır {violation.limit:g}"
    return f"{violation.field} sıçradı ({violation.value:g}; izin {violation.limit:.2f})"
