"""Sanal köprü (kasif.sim.bridge): yer istasyonunun canlı kaynağı ona gerçek köprüye bağlanır gibi bağlanır (sözleşme
3); komutlar ve sanal çubuk dronu yönetir; köprünün bekçileri; çarpışma; gerçek değerlerin günlüğü."""

from __future__ import annotations

import json
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from kasif import calibration
from kasif.live import LiveSource
from kasif.sim import bridge as bridge_module
from kasif.sim.bridge import CAMERA, SimBridge
from kasif.sim.drone import PARKED_M, TAKEOFF_M
from kasif.sim.scene import MeshScene

START = np.array([0.0, 0.0, -1.2])  # KDA: kutu odanın ortası, yerden 1,2 m
KOTLIN = "android_bridge/app/src/main/java/com/droneharitalama/bridge"
PROTOCOL_KT = Path(__file__).resolve().parents[2] / KOTLIN / "Protocol.kt"


def wait_for(condition: Callable[[], bool], timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "beklenen olmadı"
        time.sleep(0.02)


def fly(source: LiveSource, command: tuple[float, float, float, float], seconds: float) -> None:
    """Otopilot gibi: stick'i saniyede 20 kez yollar."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        source.stick(*command)
        time.sleep(0.05)


@pytest.fixture(scope="module")
def room() -> MeshScene:
    return MeshScene.box(4.0, 5.0, 2.6)


def test_station_receives_video_and_telemetry(room: MeshScene, tmp_path: Path) -> None:
    log = tmp_path / "gercek.jsonl"
    with (
        SimBridge(room, START, log=log) as bridge,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source,
    ):
        stopper = threading.Timer(15.0, source.close)  # kare gelmezse test asılı kalmasın
        stopper.start()
        frames = []
        for frame in source:
            frames.append(frame)
            if len(frames) == 4:
                break
        stopper.cancel()
        assert len(frames) == 4
        assert frames[0].rgb().shape == (720, 1280, 3)
        assert frames[0].rgb().std() > 5.0  # desenli oda görünüyor
        sample = source.last_telemetry
        assert sample is not None
        assert sample.tof == pytest.approx(1.2)
        assert sample.flying is True
        assert bridge.connections == 1
        camera, _ = calibration.for_hello(source.hello)  # istasyon kamerayı hello'daki addan bulur (kalibrasyon/sanal)
        assert camera is not None
        np.testing.assert_allclose(camera, CAMERA)
    states = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert any("pos" in state for state in states)


def test_commands_and_the_virtual_stick_fly_the_drone(room: MeshScene) -> None:
    with SimBridge(room, START) as bridge, LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
        assert source.wait_connected(5.0)
        number = source.command("gimbal", {"pitch": -30.0})
        assert number is not None
        wait_for(lambda: number in source.acks)
        wait_for(lambda: source.last_telemetry is not None and abs(source.last_telemetry.gimbal[1] + 30.0) < 0.5)
        unknown = source.command("photo", {})
        assert unknown is not None
        wait_for(lambda: unknown in source.acks)
        assert not source.acks[unknown]["ok"]
        idle = bridge.drone.position.copy()
        fly(source, (0.5, 0.0, 0.0, 0.0), 1.0)  # sanal çubuk kapalı: etkisiz
        assert bridge.drone.position == pytest.approx(idle, abs=1e-6)
        source.command("vs_enable", {})
        wait_for(lambda: bridge.drone.virtual_stick)
        fly(source, (0.5, 0.0, 0.0, 0.0), 2.0)
        moved = bridge.drone.position - idle
        assert 0.5 < moved[0] < 1.1  # ~0,5 m/s × 2 s, gecikmeyle
        assert abs(moved[1]) < 0.01
        wait_for(lambda: float(np.linalg.norm(bridge.drone.velocity)) < 0.01, timeout=3.0)  # stick kesildi: durur
        assert bridge.collisions == 0


def test_a_frozen_program_does_not_throw_the_drone_forward(room: MeshScene) -> None:
    """Program 3 s donarsa sanal drone kaçırdığı adımları sonradan koşmaz: gerçek drone çubuk kesilince 0,5 s'de
    dururdu. Önceden donma boyunca komutla uçmuş gibi bir anda ileri atılıyordu (şato, 2026-12-19: 1,8 m)."""
    with SimBridge(room, START) as bridge, LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
        assert source.wait_connected(5.0)
        source.command("vs_enable", {})
        wait_for(lambda: bridge.drone.virtual_stick)
        fly(source, (0.4, 0.0, 0.0, 0.0), 1.0)
        with bridge._physics:
            before = bridge.drone.position.copy()
            time.sleep(3.0)
        fly(source, (0.4, 0.0, 0.0, 0.0), 0.5)
        assert float(np.linalg.norm(bridge.drone.position - before)) < 0.6  # 0,5 s borç + 0,5 s uçuş: ~0,4 m


def test_a_short_drop_keeps_the_virtual_stick(room: MeshScene) -> None:
    """Ağ kısa süre kopunca drone havada durur, sanal çubuk açık kalır: yeniden bağlanan istasyon kaldığı yerden sürer.
    Süre köprününkiyle aynı (Protocol.kt); 1 s iken 19 Aralık'ın uçuşlarında otopilot sekiz kez bitmişti."""
    found = re.search(r"RELEASE_TIMEOUT_MS = (\d+)L", PROTOCOL_KT.read_text(encoding="utf-8"))
    assert found is not None
    assert int(found.group(1)) == 1000.0 * bridge_module.RELEASE_S
    with SimBridge(room, START) as bridge:
        with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
            assert source.wait_connected(5.0)
            source.command("vs_enable", {})
            wait_for(lambda: bridge.drone.virtual_stick)
            fly(source, (0.3, 0.0, 0.0, 0.0), 0.5)
        time.sleep(1.5)  # kopuk
        assert float(np.linalg.norm(bridge.drone.velocity)) < 0.02
        with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
            assert source.wait_connected(5.0)
            before = bridge.drone.position.copy()
            fly(source, (0.3, 0.0, 0.0, 0.0), 1.0)  # yeniden açmadan
            assert float(np.linalg.norm(bridge.drone.position - before)) > 0.1


def test_watchdog_releases_the_virtual_stick_when_the_station_is_gone(
    room: MeshScene, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bridge_module, "RELEASE_S", 1.0)
    with SimBridge(room, START) as bridge:
        with LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source:
            assert source.wait_connected(5.0)
            source.command("vs_enable", {})
            wait_for(lambda: bridge.drone.virtual_stick)
        wait_for(lambda: not bridge.drone.virtual_stick, timeout=4.0)


def test_drone_on_the_ground_takes_off_and_lands_without_collision(room: MeshScene) -> None:
    """İstasyonun sim kipindeki gibi yerde başlayan drone: çubukla kalkmaz; kalkış komutuyla 1,2 m'ye çıkar, iniş
    komutuyla iner. Kalkışta ve inişte alttaki zemin çarpma sayılmaz."""
    with (
        SimBridge(room, np.array([0.0, 0.0, -PARKED_M]), flying=False) as bridge,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source,
    ):
        assert source.wait_connected(5.0)
        source.command("vs_enable", {})
        wait_for(lambda: bridge.drone.virtual_stick)
        fly(source, (0.0, 0.0, 1.0, 0.0), 0.5)
        assert bridge.drone.position[2] == pytest.approx(-PARKED_M)
        wait_for(lambda: source.last_telemetry is not None and source.last_telemetry.flying is False)
        source.command("takeoff", {})
        wait_for(lambda: bridge.drone.flying and bridge.drone.climb_to is None, timeout=12.0)
        assert -bridge.drone.position[2] == pytest.approx(TAKEOFF_M, abs=0.05)
        source.command("land", {})
        wait_for(lambda: not bridge.drone.flying, timeout=12.0)
        assert bridge.collisions == 0


def test_drone_stops_at_a_wall(room: MeshScene) -> None:
    """Doğu duvarına (2 m) doğru uçan drone duvarın 0,15 m yakınında durdurulur; çarpışma sayılır."""
    with (
        SimBridge(room, START, yaw_deg=90.0) as bridge,
        LiveSource("127.0.0.1", bridge.control_port, key=bridge.key) as source,
    ):
        assert source.wait_connected(5.0)
        source.command("vs_enable", {})
        wait_for(lambda: bridge.drone.virtual_stick)
        fly(source, (1.5, 0.0, 0.0, 0.0), 3.0)
        assert bridge.collisions >= 1
        assert bridge.drone.position[1] < 2.0 - 0.14
