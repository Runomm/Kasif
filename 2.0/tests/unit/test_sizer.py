"""Pencere boyunun seçicisi (kasif.sizer): belleğe sığan boy ve taşmada küçülme."""

import math

import numpy as np
import pytest

from kasif.engine import Window
from kasif.fake_engine import FakeEngine, Orbit
from kasif.sizer import WindowSizer


def test_fit_uses_the_measured_memory_rule() -> None:
    # 2026-12-01: yükledikten sonra 6,94 GB, ısındıktan sonra 6,49 GB kullanılabilir; 3,65 + 0,54 × kare
    assert WindowSizer(6).fit(6.94) == 5
    assert WindowSizer(6, margin_gb=0.0).fit(6.94) == 6
    assert WindowSizer(6).fit(6.49) == 4
    assert WindowSizer(6, margin_gb=0.0).fit(6.49) == 5
    assert WindowSizer(4).fit(20.0) == 4  # istenenden büyümez
    assert WindowSizer(6).fit(3.0) == 2  # hiç sığmıyorsa en küçük boy
    unknown = WindowSizer(6)
    assert unknown.fit(math.nan) == 6


def test_repeated_slow_windows_shrink_the_window() -> None:
    sizer = WindowSizer(6)
    assert sizer.observe(6, 1.25) == 6  # 0,21 s/kare: en iyi
    assert sizer.observe(6, 3.0) == 6  # bir yavaş pencere küçültmez
    assert sizer.observe(6, 1.26) == 6  # arada iyi pencere: sayaç sıfırlanır
    assert sizer.observe(6, 3.0) == 6
    assert sizer.observe(6, 2.9) == 5  # üst üste iki yavaş: taşma
    assert sizer.observe(5, 1.0) == 5


def test_overflowing_fake_engine_shrinks_to_what_fits() -> None:
    """Donanımsız: sahte kartta 6,94 GB var; seçicinin bellek modeline göre (taban + kare başına, paysız) 6 kare sığar.
    Sahte motor sığmayan pencereyi 3 kat yavaşlatır (taşma taklidi). 9 kareden başlayan seçici üst üste iki yavaş
    pencerede bir kare küçülür, 6'ya iner ve orada kalır: gereğinden çok küçülmez."""
    engine = FakeEngine(Orbit(), seconds_per_frame=0.01)
    fits = WindowSizer(20, margin_gb=0.0).fit(engine.available_gb())
    assert fits == 6
    engine.overflow_above = fits
    image = np.zeros((14, 504, 3), np.uint8)  # işlenen boy 504 × 14: sanal odanın derinliği süreye karışmasın

    def seconds(count: int) -> float:
        return engine.run(Window([image] * count, list(range(count)))).seconds

    sizer = WindowSizer(fits + 3, best=min(seconds(3) / 3 for _ in range(2)))
    seen = []
    for _ in range(10):
        size = sizer.size
        seen.append(size)
        sizer.observe(size, seconds(size))
    assert seen == [9, 9, 8, 8, 7, 7, 6, 6, 6, 6]


def test_window_does_not_shrink_below_the_minimum() -> None:
    sizer = WindowSizer(2, best=0.2)
    for _ in range(4):
        assert sizer.observe(2, 2.0) == 2
    with pytest.raises(ValueError, match="en az"):
        WindowSizer(1)
