"""Drone'un gerçek yatay hızı: DJI'ın kaba sözü ve yollanan çubuk (docs/bilesenler/HIZ.md).

DJI hızı iki yönden eksik söyler (dört uçuşta haritayla, iki uçuşta GPS'le ölçüldü; 2026-12-20):
- her bileşeni 0,1 m/s'lik basamağa, sıfıra doğru keser: 0,19 da 0,10 da "0,1" gelir, yavaş uçuşta yolun yarısı
  kaybolur;
- GPS yokken hızı alttaki kameradan kestirir ve %15 kısa bulur. Sanal çubuğu da aynı cetvelle izler: 0,2 istenince
  drone 0,23 gider.
Anahtar kareler arasında (1–3 s) yer bu hızın tümleviyle bulunur. Düzeltilmeden istasyon drone'u 18 cm (en çok 64 cm)
geride sanıyor, otopilot hedefini geçip duvara ve masalara fazla yaklaşıyordu.

Benzetme: yalnız tam lirayı söyleyen bir terazi. "1 lira" diyorsa gerçek 1 ile 2 arasındadır; ne kadar koyduğunu
biliyorsan (yolladığın çubuk) aradaki kuruşu da bilirsin, bilmiyorsan ortasını alırsın."""

from __future__ import annotations

import math
from collections import deque
from typing import Any

STEP_MPS = 0.1  # DJI'ın hız basamağı
INDOOR = 1.15  # GPS yokken gerçek hız ÷ DJI'ın hızı (haritayla; elle 1,14–1,15, otopilotta 1,16–1,19)
DELAY_MS = 200.0  # çubuğun yollanmasından drone'un ona uymaya başlamasına
SETTLE_MS = 200.0  # ... ve uyma süresi (zaman sabiti)
SILENCE_MS = 600.0  # bu kadar çubuk gelmezse drone durur (köprünün bekçisi 500 ms)

Pair = tuple[float, float]


def gain(message: dict[str, Any] | None) -> float:
    """Gerçek hız ÷ DJI'ın hızı: GPS varken 1, yokken INDOOR."""
    return 1.0 if message is None or message.get("gps") else INDOOR


class Steering:
    """Yollanan sanal çubuğun o anda drone'a yaptırdığı hız, DJI'ın cetveliyle (gövdede ileri, sağ; m/s)."""

    def __init__(self) -> None:
        self._sent: deque[tuple[float, Pair]] = deque()  # drone'a henüz ulaşmamış çubuklar (yollandığı an, çubuk)
        self._command: Pair = (0.0, 0.0)
        self._speed: Pair = (0.0, 0.0)
        self._t = self._last = -math.inf

    def sent(self, t: float, forward: float, right: float) -> None:
        """t: yollandığı an, ms (PC saati)."""
        self._sent.append((t, (forward, right)))

    def expected(self, message: dict[str, Any], t: float) -> Pair | None:
        """Telemetri mesajının geldiği anda (PC saati, ms) beklenen hız; sanal çubuk kapalıysa None (pilot uçuruyor)."""
        while self._sent and self._sent[0][0] <= t - DELAY_MS:
            self._last, command = self._sent.popleft()
            self._settle(self._last + DELAY_MS)
            self._command = command
        if t - self._last > SILENCE_MS:
            self._command = (0.0, 0.0)
        self._settle(t)
        state = message.get("vs")
        return self._speed if isinstance(state, dict) and state.get("on") is True else None

    def _settle(self, t: float) -> None:
        part = 1.0 if self._t == -math.inf else 1.0 - math.exp(-max(0.0, t - self._t) / SETTLE_MS)
        (forward, right), (to_forward, to_right) = self._speed, self._command
        self._speed = forward + part * (to_forward - forward), right + part * (to_right - right)
        self._t = max(self._t, t)


def true_speed(reading: Pair, yaw_deg: float, scale: float, steer: Pair | None = None) -> Pair:
    """DJI'ın okumasından (gövdenin kuzeyine göre kuzey, doğu) gerçek hız, aynı eksenlerde. Okuma gerçek değerin hangi
    basamakta olduğunu söyler; basamağın içini yollanan çubuk (steer; DJI'ın cetveliyle, gövdede ileri ve sağ), çubuk
    yoksa basamağın ortası. 0 okunup çubuk da yoksa 0."""
    if steer is None:
        north, east = (v + math.copysign(STEP_MPS / 2.0, v) if v else 0.0 for v in reading)
    else:
        (forward, right), yaw = steer, math.radians(yaw_deg)
        wanted = (
            forward * math.cos(yaw) - right * math.sin(yaw),
            forward * math.sin(yaw) + right * math.cos(yaw),
        )
        north, east = (
            min(max(want, v - STEP_MPS * (v <= 0.0)), v + STEP_MPS * (v >= 0.0))
            for want, v in zip(wanted, reading, strict=True)
        )
    return scale * north, scale * east
