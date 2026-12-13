"""Otomatik fark kalibrasyonu (Faz 6f; docs/bilesenler/FARK.md, "Faz 6: otomatik tarama").

Video ile telemetri arasındaki fark (kasif.lag) her uçuşta yeniden öğrenilir; öğrenmek için kameranın belirgin bir
dönüşü gerekir. Sahibinin kuralı (2026-11-27): her kalkıştan sonra gimbal bir kez aşağı yukarı oynatılır; uçarken fark
en geç 60 s'de bir yeniden ölçülür, mümkünse gimbal kullanılmadan. Faz 1'de pilot yapıyordu; Faz 6'da komutla:
- kalkıştan 2 s sonra (DJI "havada" der) gimbal şimdiki açısından 30° aşağı döner, 1,5 s sonra geri gelir. Köprü
  gimbali 1 s'de döndürür (~30°/s): tahmincinin dönüş eşiğinin (5°/s) üstünde, fark bu taramadan ölçülür. Kamera zaten
  dibe bakıyorsa (−90°'ye 30°'den yakın) tarama yukarı yapılır;
- fark 60 s'den eskiyse (tahmincinin stale'i) pilota hatırlatılır. Otonom gövde dönüşü (sanal çubukla kısa bir
  dönüş) sahibinin onayını bekliyor; burada yok.
Benzetme: saatini ayarlamak için radyodaki saat sinyalini dinlemek: kalkışta bir kez, sonra arada bir."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from kasif.advisor import Advice
from kasif.lag import LagEstimator
from kasif.station import Status

SETTLE_MS = 2000.0  # kalkıştan sonra drone'un oturması için beklenen süre
DROP_DEG = 30.0  # gimbalin taraması
HOLD_MS = 1500.0  # gimbal taramanın ucunda bu kadar kalır, sonra geri döner (köprü 1 s'de döndürür)
LOWEST_DEG, HIGHEST_DEG = -90.0, 20.0  # köprünün gimbal sınırları (KOPRU.md)

GROUND, SETTLING, MOVED, DONE = "yerde", "oturuyor", "taramada", "bitti"


class Sweep:
    """Kalkıştan sonra bir gimbal taraması; fark eskiyince hatırlatma. command: köprüye komut (LiveSource.command); lag:
    canlı kaynağın fark tahmincisini veren işlev. Bekçi (kasif.safety.Watch) her bakışta çağırır."""

    def __init__(
        self, command: Callable[[str, dict[str, Any]], object], lag: Callable[[], LagEstimator | None] = lambda: None
    ) -> None:
        self._command = command
        self._lag = lag
        self.state = GROUND
        self.sweeps = 0  # yapılan tarama
        self._since = -math.inf
        self._back = 0.0  # taramadan önceki gimbal açısı

    def __call__(self, status: Status) -> list[Advice]:
        sample = status.telemetry
        if sample is None or sample.flying is not True:
            self.state = GROUND  # indi (ya da bilinmiyor): sonraki kalkışta yeniden taranır
            return []
        now = status.t
        if self.state == GROUND:
            self.state, self._since = SETTLING, now
        elif self.state == SETTLING and now - self._since >= SETTLE_MS and sample.gimbal is not None:
            self._back = sample.gimbal[1]
            down = self._back - DROP_DEG
            target = down if down >= LOWEST_DEG else min(self._back + DROP_DEG, HIGHEST_DEG)
            self._command("gimbal", {"pitch": target})
            self.state, self._since = MOVED, now
            self.sweeps += 1
        elif self.state == MOVED and now - self._since >= HOLD_MS:
            self._command("gimbal", {"pitch": self._back})
            self.state = DONE
        lag = self._lag()
        if self.state == DONE and lag is not None and lag.stale:
            return [Advice("fark", "Fark 60 s'dir ölçülmedi: gövdeyle ya da gimballe yavaşça biraz dön.")]
        return []
