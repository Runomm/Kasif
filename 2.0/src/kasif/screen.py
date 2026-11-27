"""Masa testinin ekran işareti (docs/bilesenler/MASA.md).

Tam ekran bir pencere siyah ile beyaz arasında rastgele aralıklarla değişir; her değişimin anı PC saatiyle kaydedilir.
Drone'un kamerası ekrana bakar. Değişimi gösteren ilk kare ne kadar sonra gelirse kameradan PC'ye gecikme odur
(kasif.measure.measure_screen). Benzetme: bir videoya ışığı yakıp söndürdüğün anı not edip ışığın kayıtta ne zaman
yandığına bakmak. Değişimler saniyede birden seyrek; ışığa duyarlı kişiler için önerilen sınır (3 Hz) çok altında."""

from __future__ import annotations

import random
import signal
import tkinter
from collections.abc import Callable
from types import FrameType

from kasif import live

FLASH_S = 60.0  # ekranın yanıp söndüğü süre: ~60 değişim
INTERVAL_MS = (800, 1200)  # iki değişim arası; rastgele, kare saatine kilitlenmesin. Gecikme bundan kısa olmalı.
STATUS_MS = 1000  # durum satırı aralığı
COLORS = {False: "black", True: "white"}


def flash(record: Callable[[float, bool], None], status: Callable[[], None], seconds: float = FLASH_S) -> bool:
    """Ekranı seconds boyunca yanıp söndürür. record(an, beyaz mı) her değişimde, status() saniyede bir çağrılır. Esc
    ya da pencereyi kapatmak işareti erken bitirir. Döndürür: Ctrl+C'ye basıldı mı (o zaman kayıt da bitmeli)."""
    root = tkinter.Tk()
    root.title("Kâşif masa testi")
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)
    root.configure(background=COLORS[False], cursor="none")
    bright, interrupted = False, False
    jobs: list[str] = []
    rng = random.Random()

    def stop() -> None:
        for job in jobs:
            root.after_cancel(job)
        root.destroy()

    def toggle() -> None:
        nonlocal bright
        bright = not bright
        root.configure(background=COLORS[bright])
        root.update_idletasks()  # renk hemen boyansın; an ondan sonra alınır
        record(live.now_ms(), bright)
        jobs.append(root.after(rng.randint(*INTERVAL_MS), toggle))

    def tick() -> None:
        if interrupted:
            stop()
            return
        status()
        jobs.append(root.after(STATUS_MS, tick))

    def interrupt(signum: int, frame: FrameType | None) -> None:
        nonlocal interrupted  # Tk'nin döngüsü KeyboardInterrupt'ı yutar; bir sonraki tick pencereyi kapatır
        interrupted = True

    previous = signal.signal(signal.SIGINT, interrupt)
    try:
        root.bind("<Escape>", lambda event: stop())
        root.protocol("WM_DELETE_WINDOW", stop)
        jobs.append(root.after(rng.randint(*INTERVAL_MS), toggle))
        jobs.append(root.after(STATUS_MS, tick))
        jobs.append(root.after(round(seconds * 1000), stop))
        root.mainloop()
    finally:
        signal.signal(signal.SIGINT, previous)
    return interrupted
