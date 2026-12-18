"""Pilot uyarıları (Faz 6c; docs/bilesenler/UYARI.md): elle uçuşta pilota haritayı iyi çektirecek kısa öğütler.

Emniyet denetçisinden (kasif.safety) farkı: tehlike değil, haritanın kalitesi. Kalitesiz kare haritaya girmez (karar
0011); amaç onu sezip yeniden çektirmek. Benzetme: fotoğraf kursunda yanında duran hoca: "kıpırdama", "acele etme",
"şu köşeyi bir daha çek" der.

- **Yavaş dön:** kamera (gövde ya da gimbal) 30°/s'den hızlı dönüyor ya da son 2 s'de dönüş yüzünden kare reddedildi.
  Seçici bu kareleri almaz (kasif.selector.TURN_DPS); yavaş dönüş zincirin kopmasını da önler (31 Ekim'deki kopma).
- **Harita geride:** sırada 2'den çok anahtar kare var ya da en eskisi 1,5 s bekliyor: yavaşla, haritanın yetişmesini
  bekle. Emniyet denetçisi 2 s'de "yavaşla" der; bu öğüt ondan önce gelir.
- **Bu yöne yeniden bak:** zayıf, şüpheli ya da işlenemeyen bakışların yönü (Status.revisit): o yöne yavaşça yeniden
  bakılınca silinir (kasif.station.REVISIT_DEG).
- **Ölçek** (sahibinin kararı, 2026-12-17): ölçek ToF'la doğrulanmadıysa harita çizilmez (ilk bayrak, kasif.scale):
  "kamerayı yere eğ ve yavaşça dön" (ölçek birkaç anahtar karede doğrulanır; seçici bakış değişince kare alır).
  Doğrulandıktan sonra SCALE_STALE_MS boyunca ToF ölçümü kabul edilmediyse "ölçek tazelenmeli"; ToF yoksa (menzil
  dışı) söylenmez. Otonom kipte pilot kameraya dokunmamalı: otopilot yere kendisi bakar, öğüt yalnız
  bunu söyler; tazeleme öğüdü yok (her durağın aşağı bakışları tazeler)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from kasif import protocol
from kasif.evaluation import camera_rotation
from kasif.scale import TOF_RANGE_M
from kasif.selector import TURN_DPS
from kasif.station import Status

BACKLOG = 2  # sırada bundan çok anahtar kare varsa harita geride
BACKLOG_MS = 1500.0  # ... ya da en eskisi bu kadar bekliyorsa
RECENT_MS = 2000.0  # dönüş yüzünden reddedilen kare bu kadar süre "yavaş dön" dedirtir
MIN_GAP_MS = 50.0  # iki telemetri bundan yakınsa dönüş hızı ölçülmez (bölme gürültüsü)
MAX_GAP_MS = 500.0  # ... bundan uzaksa da (arada ne olduğu bilinmez)
SCALE_STALE_MS = 60000.0  # ölçek bu kadar süredir ToF'la tazelenmediyse "yere eğ" (sahibinin isteği, 2026-12-17:
# yere bakışlar çok sık olmasın; başlangıç değeri, veriyle iyileştirilir)
DIRECTIONS = ("kuzey", "kuzeydoğu", "doğu", "güneydoğu", "güney", "güneybatı", "batı", "kuzeybatı")


@dataclass(frozen=True)
class Advice:
    """Tek bir öğüt."""

    code: str  # "yavaş dön", "harita geride", "yeniden bak", "ölçek" ya da "ölçek eski"
    text: str  # pilota gösterilen cümle


class Advisor:
    """Durumdan öğütlere. Dönüş hızı için bir önceki telemetriyi, reddedilen kareler için sayacı hatırlar."""

    def __init__(self) -> None:
        self._previous: protocol.Telemetry | None = None
        self._turns = (0, -math.inf)  # (dönüş yüzünden reddedilen kare sayacı, son artışın anı)
        self.turn_dps = math.nan  # son ölçülen bakış dönüş hızı, °/s (arayüz gösterir)

    def advise(self, status: Status, autonomous: bool = False) -> list[Advice]:
        """Durumun öğütleri; autonomous: otopilot uçuruyor (ölçek öğüdü pilota iş vermez)."""
        out: list[Advice] = []
        turned = status.rejected.get("dönüş", 0)
        if turned > self._turns[0]:
            self._turns = (turned, status.t)
        rate = self._rate(status.telemetry)
        if not math.isnan(rate):
            self.turn_dps = rate
        if status.mapping != "açık":  # haritalama kapalı (pilotun düğmesi) ya da kalkış bitmedi: öğüt haritanın içindir
            return out
        if rate > TURN_DPS or status.t - self._turns[1] <= RECENT_MS:
            shown = f" ({self.turn_dps:.0f}°/s)" if not math.isnan(self.turn_dps) else ""
            out.append(
                Advice("yavaş dön", f"Yavaş dön{shown}: kamera 30°/s'den yavaş dönmeli, görüntü bulanıklaşıyor.")
            )
        if status.queue > BACKLOG or status.wait_ms > BACKLOG_MS:
            out.append(Advice("harita geride", "Harita geride: yavaşla, yetişmesini bekle."))
        if status.revisit:
            where = status.revisit[-1]
            out.append(
                Advice("yeniden bak", f"{compass(where).capitalize()} yönüne ({where:.0f}°) yavaşça yeniden bak.")
            )
        sample = status.telemetry
        tof = sample is not None and sample.tof is not None and 0.0 < sample.tof <= TOF_RANGE_M
        if not status.scale_ready:
            # elle: yere bakmak yetmez, seçici kare alsın diye bakış değişmeli (otopilot yere bakıp döner)
            who = "otopilot yere bakıyor" if autonomous else "kamerayı yere eğ ve yavaşça dön"
            out.append(Advice("ölçek", f"Ölçek bekleniyor: {who}; harita, ToF ölçeği doğrulayınca çizilir."))
        elif not autonomous and SCALE_STALE_MS < status.scale_age_ms < math.inf and tof:  # hiç ölçülmediyse ToF'suz
            age = status.scale_age_ms / 1000.0
            out.append(
                Advice(
                    "ölçek eski",
                    f"Bir an yere bak: ölçek {age:.0f} s'dir ToF'la doğrulanmadı. Zemini gören bir yerde kamerayı yere "
                    "eğ, harita doğru boyda kalsın.",
                )
            )
        return out

    def _rate(self, sample: protocol.Telemetry | None) -> float:
        """Kameranın bakış yönünün dönüş hızı, °/s: art arda iki telemetrideki gimbal yönleri arasındaki açı. Gimbalin
        açıları dünyaya göre (gövdenin dönüşünü de içerir); bilinmiyorsa nan."""
        previous, self._previous = self._previous, sample
        if previous is None or sample is None or previous.gimbal is None or sample.gimbal is None:
            return math.nan
        gap = sample.gimbal_t - previous.gimbal_t
        if not MIN_GAP_MS <= gap <= MAX_GAP_MS:
            return math.nan
        before = camera_rotation(previous.gimbal[1], previous.gimbal[2])[:, 2]
        after = camera_rotation(sample.gimbal[1], sample.gimbal[2])[:, 2]
        angle = math.degrees(math.acos(float(np.clip(before @ after, -1.0, 1.0))))
        return angle / gap * 1000.0


def compass(degrees: float) -> str:
    """Pusula açısının sekiz yönden adı: 0 kuzey, 90 doğu."""
    return DIRECTIONS[round(degrees % 360.0 / 45.0) % 8]
