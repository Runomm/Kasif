"""Drone'un gerçek hızı (kasif.motion): DJI'ın basamaklı ve kısa okuması, yollanan çubuğun beklenen etkisi."""

from __future__ import annotations

import math

import numpy as np
import pytest

from kasif.motion import DELAY_MS, INDOOR, SETTLE_MS, SILENCE_MS, STEP_MPS, Steering, gain, true_speed

ON = {"vs": {"on": True}}


def dji(north: float, east: float) -> tuple[float, float]:
    """DJI'ın odada söylediği: kısa cetvel, her bileşen sıfıra doğru kesik."""
    cut = [math.trunc(v / INDOOR / STEP_MPS) * STEP_MPS for v in (north, east)]
    return cut[0], cut[1]


def test_gps_decides_the_ruler() -> None:
    assert gain({"gps": None}) == gain({}) == INDOOR
    assert gain({"gps": {"lat": 1.0}}) == gain(None) == 1.0


def test_without_the_stick_the_middle_of_the_step_is_taken() -> None:
    assert true_speed((0.2, -0.1), 30.0, 1.0) == pytest.approx((0.25, -0.15))
    assert true_speed((0.0, 0.0), 30.0, INDOOR) == (0.0, 0.0)


def test_the_stick_finds_the_speed_inside_the_step() -> None:
    """0,2 m/s her yöne: okuma yalnız 0 ve 0,1 der, çubukla hız ve yön tam bulunur."""
    for yaw in range(0, 360, 10):
        nose = math.radians(yaw)
        true = 0.2 * math.cos(nose), 0.2 * math.sin(nose)
        assert true_speed(dji(*true), yaw, INDOOR, (0.2 / INDOOR, 0.0)) == pytest.approx(true, abs=1e-6)


def test_the_reading_limits_the_stick() -> None:
    """Drone komuta uymuyorsa (rüzgâr, engel) okumaya inanılır: kestirim okunan basamağın dışına çıkmaz."""
    assert true_speed((0.0, 0.0), 0.0, 1.0, (0.5, 0.0)) == (STEP_MPS, 0.0)
    assert true_speed((-0.3, 0.2), 0.0, 1.0, (0.2, 0.0)) == pytest.approx((-0.3, 0.2))


def test_the_stick_works_after_a_delay_and_settles() -> None:
    steering = Steering()
    for t in np.arange(0.0, 2000.0, 100.0):
        steering.sent(float(t), 0.2, -0.1)
    assert steering.expected(ON, DELAY_MS - 1.0) == (0.0, 0.0)
    late = steering.expected(ON, DELAY_MS + SETTLE_MS)
    assert late is not None
    assert late[0] == pytest.approx(0.2 * (1 - math.exp(-1)), rel=0.01)
    assert steering.expected(ON, 1900.0) == pytest.approx((0.2, -0.1), abs=1e-3)
    assert steering.expected({"vs": {"on": False}}, 1950.0) is None  # pilot uçuruyor
    stopped = steering.expected(ON, 1900.0 + SILENCE_MS + 10 * SETTLE_MS)
    assert stopped == pytest.approx((0.0, 0.0), abs=1e-3)  # çubuk kesildi: köprünün bekçisi drone'u durdurdu
