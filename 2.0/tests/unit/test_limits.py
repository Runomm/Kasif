"""Telemetri sınırları (kasif.limits): mutlak ve sıçrama sınırları, zaman, tekrarlayan aşmada güvenilmezlik."""

import math
from typing import Any

import pytest

from kasif import protocol
from kasif.limits import TelemetryGuard, values


def sample(t: float, **fields: Any) -> protocol.Telemetry:
    return protocol.telemetry({"type": "telem", "t": t, **fields})


def test_values_extracts_the_limited_fields() -> None:
    fields = {"alt": -2.0, "tof": 1.5, "bat": 80, "att": [1, 2, 3], "gimbal": [0, -30, 90], "gps": {"lat": 1.0}}
    got = values(sample(0, vel=[3.0, 4.0, -1.0], **fields))
    assert got == {
        "speed": pytest.approx(math.hypot(3.05, 4.05)),  # basamağın ortası (kasif.motion)
        "vertical_speed": -1.0,
        "altitude": -2.0,
        "tof": 1.5,
        "battery": 80.0,
        "roll": 1.0,
        "pitch": 2.0,
        "yaw": 3.0,
        "gimbal_pitch": -30.0,
        "gimbal_yaw": 90.0,
    }
    assert values(sample(0)) == {}


def test_impossible_value_is_rejected_and_negative_altitude_is_fine() -> None:
    guard = TelemetryGuard()
    assert guard.check(sample(0, vel=[0, 0, 0], alt=-12.0)).accepted  # çatıdan kalkış: eksi yükseklik normal
    verdict = guard.check(sample(100, vel=[40.0, 0, 0]))  # 40 m/s yer hızı
    assert not verdict.accepted
    assert verdict.violations[0].field == "speed"
    assert verdict.violations[0].kind == "mutlak"
    assert not guard.check(sample(200, alt=-942.0)).accepted  # kayıtta görülen bozuk değer
    assert guard.rejected == 2


def test_jump_is_measured_against_the_last_accepted_sample() -> None:
    guard = TelemetryGuard()
    assert guard.check(sample(0, vel=[0, 0, 0])).accepted
    jump = guard.check(sample(100, vel=[10.0, 0, 0]))  # 0,1 s'de 0'dan 10 m/s'ye
    assert not jump.accepted
    assert jump.violations[0].kind == "sıçrama"
    assert guard.check(sample(200, vel=[0.1, 0, 0])).accepted  # tek adımlık oynama sıçrama değil
    assert guard.check(sample(3200, vel=[10.0, 0, 0])).accepted  # 3 s'de 10 m/s'ye: mümkün


def test_angles_wrap_and_tof_may_jump() -> None:
    guard = TelemetryGuard()
    assert guard.check(sample(0, att=[0, 0, 179.0], tof=1.6)).accepted
    assert guard.check(sample(100, att=[0, 0, -179.0], tof=0.9)).accepted  # 2° dönüş; ToF eşyanın üstünde
    assert not guard.check(sample(200, att=[0, 0, 60.0])).accepted  # 0,1 s'de 120°


def test_time_goes_forward_unless_the_clock_was_reset() -> None:
    guard = TelemetryGuard()
    assert guard.check(sample(5000, vel=[0, 0, 0])).accepted
    late = guard.check(sample(5000, vel=[0, 0, 0]))  # yinelenen mesaj
    assert not late.accepted
    assert late.violations[0].kind == "zaman"
    assert not guard.check(sample(4500)).accepted  # biraz geri: sırası karışmış
    assert guard.check(sample(1000, vel=[5.0, 0, 0])).accepted  # 4 s geri: saat ayarlandı, sıçrama denetimi sıfırlanır


def test_repeated_violations_make_a_field_untrusted_until_they_stop() -> None:
    guard = TelemetryGuard(repeat=3, repeat_ms=1000.0)
    guard.check(sample(0, vel=[0, 0, 0]))
    for t in (100, 200):
        assert guard.check(sample(t, vel=[50.0, 0, 0])).untrusted == frozenset()
    assert guard.check(sample(300, vel=[50.0, 0, 0])).untrusted == {"speed"}
    assert guard.check(sample(400, vel=[0, 0, 0])).untrusted == {"speed"}  # aşmalar henüz eski değil
    assert guard.check(sample(1500, vel=[0, 0, 0])).untrusted == frozenset()  # 1 s aşma yok: yeniden güvenilir


@pytest.mark.parametrize(
    ("fields", "name"),
    [
        ({"vel": [0, 0, 12.0]}, "vertical_speed"),
        ({"tof": -0.5}, "tof"),
        ({"bat": 120}, "battery"),
        ({"gimbal": [0, -150.0, 0]}, "gimbal_pitch"),
    ],
)
def test_absolute_limits(fields: dict[str, Any], name: str) -> None:
    verdict = TelemetryGuard().check(sample(0, **fields))
    assert not verdict.accepted
    assert verdict.violations[0].field == name
