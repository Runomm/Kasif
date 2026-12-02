"""Pencere boyunun seçicisi (kasif.sizer): belleğe sığan boy ve taşmada küçülme."""

import math

import pytest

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


def test_window_does_not_shrink_below_the_minimum() -> None:
    sizer = WindowSizer(2, best=0.2)
    for _ in range(4):
        assert sizer.observe(2, 2.0) == 2
    with pytest.raises(ValueError, match="en az"):
        WindowSizer(1)
