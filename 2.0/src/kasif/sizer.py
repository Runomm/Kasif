"""Pencere boyunu belleğe ve süreye göre seçmek (docs/bilesenler/MOTOR.md; DURUM, pencere boyu ölçümü).

Bu laptopta sınır hesap değil, bellek. 504 × 280'lik karelerde PyTorch'un tuttuğu bellek ≈ 3,65 GB + kare başına
0,54 GB (2026-12-01 ölçümü; 8 kareye kadar geçerli). Isınmış motorda kullanılabilir bellek 6,49 GB: 5 kare sığar. Kart
dolunca Windows fazlasını sistem belleğine taşır: pencere bozulmaz ama yavaşlar; ekranı ekran kartı sürerken 6–7
karede kare başına %10–20, 8 karede 1,7 kat, daha büyükte düzensizce 2–4 kat. İki kural:
- Başlarken: kullanılabilir belleğe (motorun tuttuğu + kartta boş kalan) sığan en büyük boy seçilir; öteki uygulamalar
  için pay bırakılır, istenen boydan büyük olmaz.
- Çalışırken: kare başına süre, görülen en iyi sürenin slow katını strikes pencere üst üste aşarsa taşma sayılır;
  pencere bir kare küçülür ve uyarı verilir. Benzetme: tıka basa dolu bir çantaya zorla bir şey daha sokmak yerine bir
  eşyayı çıkarmak.
Pencere kendiliğinden büyümez: taşmanın nedeni (öteki uygulamalar) geçince boy, yeni bir başlangıçla geri gelir."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

log = logging.getLogger(__name__)

BASE_GB = 3.65  # 504 × 280'de, model dahil tutulan bellek ≈ BASE_GB + kare × FRAME_GB
FRAME_GB = 0.54
MARGIN_GB = 0.5  # öteki uygulamalar (ekran, tarayıcı) için bırakılan pay
SLOW = 1.3  # kare başına süre en iyinin bu katını aşarsa yavaş sayılır. Ölçüm (2026-12-01, uçuş kareleri): taşmadan
# büyürken kare başına süre en çok %5–10 artıyor (3 kare 0,19 s, 6 kare 0,20 s); taşınca 1,5–4 kat (8 kare 0,29 s)
STRIKES = 2  # bu kadar pencere üst üste yavaşsa taşma sayılır: tek bir yavaş pencere küçültmez
MINIMUM = 2  # pencere bundan küçülmez: tek karede poz yok


@dataclass
class WindowSizer:
    """Pencere boyunun seçicisi; size istenen ve şu anki boy."""

    size: int
    minimum: int = MINIMUM
    base_gb: float = BASE_GB
    frame_gb: float = FRAME_GB
    margin_gb: float = MARGIN_GB
    slow: float = SLOW
    strikes: int = STRIKES
    best: float = math.inf  # görülen en iyi kare başına süre, s; bilinen bir beklenen süreyle başlatılabilir
    _strikes: int = 0

    def __post_init__(self) -> None:
        if self.size < self.minimum:
            raise ValueError(f"pencere en az {self.minimum} kare olmalı")

    def fit(self, available_gb: float) -> int:
        """Boyu kullanılabilir belleğe göre sınırlar; bilinmiyorsa (nan) dokunmaz. Sığan yoksa en küçük boy."""
        if math.isnan(available_gb):
            return self.size
        room = math.floor((available_gb - self.margin_gb - self.base_gb) / self.frame_gb)
        fitted = max(self.minimum, min(self.size, room))
        if fitted < self.size:
            log.warning("pencere %d karelik istendi; %.2f GB belleğe %d kare sığıyor", self.size, available_gb, fitted)
        self.size = fitted
        return fitted

    def observe(self, frames: int, seconds: float) -> int:
        """Bir pencerenin süresini değerlendirir; taşma sayılırsa boyu bir küçültür. Yeni boyu döndürür."""
        per_frame = seconds / frames
        if per_frame > self.slow * self.best:
            self._strikes += 1
        else:
            self._strikes = 0
            self.best = min(self.best, per_frame)
        if self._strikes >= self.strikes and self.size > self.minimum:
            log.warning(
                "bellek taşıyor: kare başına %.2f s (en iyi %.2f s); pencere %d → %d kare",
                per_frame,
                self.best,
                self.size,
                self.size - 1,
            )
            self.size -= 1
            self._strikes = 0
        return self.size
