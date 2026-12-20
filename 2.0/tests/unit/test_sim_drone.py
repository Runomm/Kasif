"""Sanal drone (kasif.sim.drone): sanal çubuğa tepki, bekçi, gimbal, kalkış ve iniş, telemetri, kameranın pozu."""

from __future__ import annotations

import math

import numpy as np
import pytest

from kasif import protocol
from kasif.motion import INDOOR
from kasif.sim import drone as sim

DT = 1 / 30


def fly(d: sim.Drone, seconds: float, command: tuple[float, float, float, float] | None, below: float = 1.2) -> None:
    """seconds boyunca 30 Hz adım; command verildiyse her adımda yeniden yollanır (otopilot gibi)."""
    t = 0.0
    for _ in range(round(seconds / DT)):
        if command is not None:
            d.stick(*command, now=t)
        d.step(DT, t, below)
        t += DT


def test_hovers_without_a_command() -> None:
    d = sim.Drone(np.array([0.0, 0.0, -1.2]))
    d.virtual_stick = True
    fly(d, 2.0, None)
    assert d.position == pytest.approx([0.0, 0.0, -1.2])


def test_forward_command_moves_along_the_heading_with_a_lag() -> None:
    """1 m/s ileri, 3 s: birinci dereceden gecikme yüzünden yol 3 − 0,35 ≈ 2,65 m (DJI'ın kısa cetveliyle; gerçekte
    INDOOR katı). Yön 90° (doğu)."""
    north = sim.Drone(np.zeros(3))
    north.virtual_stick = True
    fly(north, 3.0, (1.0, 0.0, 0.0, 0.0))
    assert north.position[0] == pytest.approx(INDOOR * (3.0 - sim.RESPONSE_S), abs=0.03)
    east = sim.Drone(np.zeros(3), yaw_deg=90.0)
    east.virtual_stick = True
    fly(east, 3.0, (1.0, 0.0, 0.0, 0.0))
    assert east.position[1] == pytest.approx(INDOOR * (3.0 - sim.RESPONSE_S), abs=0.03)
    assert abs(east.position[0]) < 1e-9


def test_the_start_given_is_not_moved() -> None:
    """Drone kendi konumunu kopyalar: verilen başlangıç dizisi uçarken değişmez (önceden değişiyordu; simülasyonun
    raporu haritayı drone'un son yerine göre ölçüyordu, 2026-12-16)."""
    start = np.array([1.0, 2.0, -1.2])
    d = sim.Drone(start)
    d.virtual_stick = True
    fly(d, 2.0, (1.0, 0.0, 0.0, 0.0))
    assert d.position[0] > 1.5
    assert start.tolist() == [1.0, 2.0, -1.2]


def test_commands_are_clamped_and_need_the_virtual_stick() -> None:
    fast = sim.Drone(np.zeros(3))
    fast.virtual_stick = True
    fly(fast, 4.0, (9.0, 0.0, 5.0, 0.0))
    assert fast.velocity[0] == pytest.approx(INDOOR * sim.MAX_HORIZONTAL_MPS, abs=0.01)
    assert -fast.velocity[2] == pytest.approx(sim.MAX_VERTICAL_MPS, abs=0.01)
    turning = sim.Drone(np.zeros(3))
    turning.virtual_stick = True
    fly(turning, 2.0, (0.0, 0.0, 0.0, 200.0))
    assert turning.yaw_rate == pytest.approx(sim.MAX_YAW_RATE_DPS, abs=0.1)
    idle = sim.Drone(np.zeros(3))  # sanal çubuk kapalı: komut etkisiz
    fly(idle, 2.0, (1.0, 0.0, 0.0, 0.0))
    assert idle.position == pytest.approx([0.0, 0.0, 0.0])


def test_old_stick_means_hover() -> None:
    """Köprünün bekçisi: 0,5 s yeni stick gelmezse drone yavaşlayıp durur."""
    d = sim.Drone(np.zeros(3))
    d.virtual_stick = True
    d.stick(1.0, 0.0, 0.0, 0.0, now=0.0)
    t = 0.0
    for _ in range(round(3.0 / DT)):
        d.step(DT, t, 1.2)
        t += DT
    assert abs(d.velocity[0]) < 0.01
    assert 0.4 < d.position[0] < 0.9  # ~0,5 s ileri, sonra durdu


def test_gimbal_turns_in_a_second_within_the_bridge_limits() -> None:
    """Gerçek köprü gibi: her açı değişimi GIMBAL_S sürer; hız açıyla değişir."""
    d = sim.Drone(np.zeros(3))
    d.aim(-45.0)
    fly(d, 0.2, None)
    assert d.gimbal_deg == pytest.approx(-45.0 * 0.2 / sim.GIMBAL_S, abs=1.0)
    fly(d, 1.0, None)
    assert d.gimbal_deg == pytest.approx(-45.0)
    d.aim(40.0)
    fly(d, 2.0, None)
    assert d.gimbal_deg == pytest.approx(sim.GIMBAL_MAX_DEG)


def test_sinks_by_itself_at_the_edge_of_furniture_like_the_real_one() -> None:
    """Masanın üstünden zemine geçen gerçek drone 2 s'de 20–30 cm alçaldı, DJI'ın dikey hızı 0 gösterdi."""
    d = sim.Drone(np.array([0.0, 0.0, -1.4]))
    fly(d, 1.0, None, below=0.65)
    assert d.position[2] == pytest.approx(-1.4)
    fly(d, 5.0, None, below=1.4)
    assert d.position[2] == pytest.approx(-1.4 + sim.SINK_MPS * sim.SINK_S, abs=0.02)
    assert d.telemetry(0.0, 1.2)["vel"][2] == 0.0


def test_outdoors_the_speed_ruler_is_right() -> None:
    """GPS varken DJI'ın cetveli doğru (kasif.motion): 0,5 m/s istenince 0,5 gider; telemetri GPS'i söyler."""
    d = sim.Drone(np.zeros(3), gps=True)
    d.virtual_stick = True
    fly(d, 5.0, (0.5, 0.0, 0.0, 0.0))
    assert d.velocity[0] == pytest.approx(0.5, abs=0.01)
    assert d.telemetry(0.0, 1.2)["gps"]
    assert not sim.Drone(np.zeros(3)).telemetry(0.0, 1.2)["gps"]


def test_landing_and_takeoff_follow_the_ground_below() -> None:
    d = sim.Drone(np.array([0.0, 0.0, -1.2]))
    d.land()
    t = 0.0
    while d.flying and t < 10.0:
        d.step(DT, t, -float(d.position[2]))  # zemin z = 0'da
        t += DT
    assert not d.flying
    assert -d.position[2] < 0.06
    d.takeoff()
    for _ in range(round(6.0 / DT)):
        d.step(DT, t, -float(d.position[2]))
        t += DT
    assert -d.position[2] == pytest.approx(sim.TAKEOFF_M, abs=0.03)
    assert d.climb_to is None


def test_telemetry_is_a_valid_bridge_message() -> None:
    """Sözleşme: köprünün telem mesajı gibi; protocol.telemetry onu kabul eder. Hız ve yükseklik 0,1 adımlı; ToF
    menzil dışında yok. Gövdenin kuzeyi gimbalinkinden ayrı (gerçek drone'daki gibi)."""
    d = sim.Drone(np.array([0.0, 0.0, -1.2]), yaw_deg=30.0)
    d.virtual_stick = True
    fly(d, 1.0, (0.5, 0.0, 0.0, 10.0))
    message = d.telemetry(1234.0, below=1.23)
    sample = protocol.telemetry(message)
    assert sample.t == 1234.0
    assert sample.heading == pytest.approx(d.yaw_deg, abs=0.01)  # haritanın yönü gimbalden
    assert sample.attitude is not None
    assert sample.attitude[2] == pytest.approx(d.yaw_deg + sim.BODY_NORTH_DEG, abs=0.01)  # gövdenin kuzeyi ayrı
    assert all(round(v * 10) == pytest.approx(v * 10) for v in message["vel"])
    assert sample.velocity is not None
    assert np.allclose(sample.velocity, d.velocity, atol=0.08)  # okununca haritanın eksenlerinde (0,1'lik adım kadar)
    assert sample.tof == pytest.approx(1.2)
    assert sample.altitude == pytest.approx(0.0)
    assert d.telemetry(0.0, below=9.0)["tof"] is None
    assert d.telemetry(0.0, below=1.27)["tof"] == pytest.approx(1.2)  # algılayıcı kameranın 2,3 cm altında


def test_camera_axes_follow_heading_and_gimbal() -> None:
    d = sim.Drone(np.array([1.0, 2.0, -1.0]), yaw_deg=90.0)
    pose = d.camera()
    assert pose[:3, 2] == pytest.approx([0.0, 1.0, 0.0], abs=1e-9)  # ileri: doğu
    assert pose[:3, 0] == pytest.approx([-1.0, 0.0, 0.0], abs=1e-9)  # sağ: güney
    assert pose[:3, 3] == pytest.approx([1.0, 2.0, -1.0])
    d.gimbal_deg = -90.0
    assert d.camera()[:3, 2] == pytest.approx([0.0, 0.0, 1.0], abs=1e-9)  # dik aşağı
    assert math.isclose(np.linalg.det(d.camera()[:3, :3]), 1.0)
