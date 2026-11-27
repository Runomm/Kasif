"""Kayıp kare koruması: yolda bir kare kaybolunca, ardından gelen ve sessizce bozuk çözülecek kareleri ayırır
(docs/bilesenler/KORUMA.md).

Her P-kare bir öncekine dayanır; biri kaybolursa sonrakiler yanlış temele kurulur ve çözücü bunu fark etmez. Koruma
drone'un fişine (frame_num) bakar: fiş bir artmadıysa ya da araya uzun bir boşluk girdiyse, sonraki I-kareye kadar
gelen kareler haritaya girmez. Atılan kareler sayılır ve günlüğe yazılır."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from kasif.h264 import Picture

# Fiş 16'da başa sardığı için tam 16 karelik bir kayıp fişten görünmez; o kayıp en az 16 × 33 = 533 ms'lik boşluk
# bırakır. Sınır bundan küçük olmalı. Bedeli: kare kaybolmadan akış duraklarsa da tetiklenir. Kayıtlarda bu, bir
# kayıttaki iki duraklamada 26 kare boşa atılması demek (111 922 karenin %0,02'si).
GAP_MS = 500.0

log = logging.getLogger(__name__)


@dataclass
class Loss:
    """Bir kayıp: görüldüğü an, nedeni ve sonraki I-kareye kadar kullanılmayan kare sayısı."""

    t: float  # köprü saati, ms: kaybın görüldüğü kare
    reason: str
    frames: int = 0


class Guard:
    def __init__(self) -> None:
        self.losses: list[Loss] = []
        self.dropped = 0  # kullanılmayan kare sayısı, bütün kayıplarda
        self._expected: int | None = None  # sıradaki fiş; None: I-kare bekleniyor
        self._reason = "akışın başında I-kare yok"  # açılacak kaybın nedeni
        self._last_t: float | None = None
        self._open: Loss | None = None

    def check(self, t: float, picture: Picture) -> bool:
        """Kare haritada kullanılabilir mi? t: karenin köprü zamanı (ms), picture: fişi. Kareler geliş sırasıyla
        verilir."""
        gap = t - self._last_t if self._last_t is not None else 0.0
        self._last_t = t
        if picture.idr:  # zincir yeniden başlıyor: önceki kayıp burada biter
            self._close()
            self._expected = (picture.frame_num + 1) % picture.max_frame_num
            return True
        if self._expected is not None:
            if gap > GAP_MS:
                self._reason = f"{gap:.0f} ms boşluk ve ardından I-kare değil"
            elif picture.frame_num != self._expected:
                self._reason = f"fiş atladı: {self._expected} beklenirken {picture.frame_num}"
            else:
                if picture.reference:
                    self._expected = (picture.frame_num + 1) % picture.max_frame_num
                return True
        self._drop(t)
        return False

    def fail(self, t: float, reason: str) -> None:
        """Kare fişine bakılmadan kullanılamaz sayılır, örneğin okunamadı ya da çözülemedi. Sonraki kareler de ona
        dayandığı için I-kare beklenir."""
        self._last_t = t
        if self._expected is not None:
            self._reason = reason
        self._drop(t)

    def _drop(self, t: float) -> None:
        self._expected = None
        if self._open is None:
            self._open = Loss(t, self._reason)
            self.losses.append(self._open)
            log.warning("kayıp kare: %s; sonraki I-kareye kadar kareler kullanılmayacak", self._reason)
        self._open.frames += 1
        self.dropped += 1

    def _close(self) -> None:
        if self._open is not None:
            log.info("kayıp bitti: %d kare kullanılmadı (%s)", self._open.frames, self._open.reason)
        self._open = None
