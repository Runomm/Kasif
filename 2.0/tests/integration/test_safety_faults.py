"""Emniyetin hata enjeksiyonu (KALITE, Emniyet: "her tetik hata enjeksiyonuyla denenmiş"). Bütün hat birlikte: kare
seçici, zincir, döngü kapama ve alt haritalar (kasif.station), emniyet bekçisi (kasif.safety.Watch); canlıda imzalı
sahte köprü (kasif.fake_bridge). Motor sahte: dönen gimballe tutarlı pozlar (tests/unit/test_station.py'deki uçuş).
Hata bilerek sokulur: görüntü kesilir, köprü kapanır, motor yavaşlar, motor kareyi yanlış döndürür. Her birinde ilk
"dur" kararı sokulan hatadan gelmeli; otonom kipte dur komutu yollanmalı."""

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from kasif import live, recording, replay, station
from kasif.engine import Result, Window
from kasif.evaluation import camera_rotation
from kasif.fake_bridge import FakeBridge
from kasif.fake_engine import FakeEngine
from kasif.live import LiveSource
from kasif.safety import AUTONOMOUS, Supervisor, Watch
from kasif.source import RecordingSource

pytestmark = pytest.mark.integration

DEG_PER_FRAME = 0.6  # 18°/s: seçicinin dönüş sınırının altında; ~0,8 s'de bir anahtar kare
PITCH = -30.0
HEIGHT = 1.5
Seen = list[tuple[str, tuple[tuple[str, str], ...]]]  # bekçinin kararları: düzey, (bulgunun düzeyi, kodu)


def pose(index: int) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3] = replay.NED_TO_UP @ camera_rotation(PITCH, DEG_PER_FRAME * index)
    out[:3, 3] = [0.0, 0.0, HEIGHT]
    return out


def turn_z(degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])


@pytest.fixture
def make_flight(tmp_path: Path, texture_frames: Any, encode_frames: Any, recording_maker: Any) -> Any:
    """frames karelik yapay uçuş (30 kare/s): kamera yerinde, gimbal 18°/s döner, 30° aşağı bakar."""

    def make(frames: int) -> recording.Recording:
        images = texture_frames([(2.0 * k, 0.0) for k in range(frames)])
        path = recording_maker(
            tmp_path / f"kayit_{frames}",
            encode_frames(images),
            yaw=lambda t: DEG_PER_FRAME * t * 30 / 1000,
            pitch=lambda t: PITCH,
            size=(images[0].shape[1], images[0].shape[0]),
        )
        return recording.load(path)

    return make


class Slow:
    """Sahte motor, her pencerede seconds bekler (ağır yük altındaki ekran kartı)."""

    def __init__(self, seconds: float) -> None:
        self.engine, self.seconds = FakeEngine(pose), seconds

    def run(self, window: Window) -> Result:
        time.sleep(self.seconds)
        return self.engine.run(window)

    def close(self) -> None:
        self.engine.close()


class Turning:
    """Sahte motor; from_index'ten sonraki bir karenin yerini bulurken onu 10° fazla döndürür: görüntünün dönüşü
    gimbale ve IMU'ya uymaz."""

    def __init__(self, from_index: int) -> None:
        self.engine, self.from_index = FakeEngine(pose), from_index

    def run(self, window: Window) -> Result:
        result = self.engine.run(window)
        if window.ids[-1] < self.from_index:
            return result
        poses = result.poses.copy()
        poses[-1, :3, :3] = turn_z(10.0) @ poses[-1, :3, :3]
        return Result(**{**result.__dict__, "poses": poses})

    def close(self) -> None:
        self.engine.close()


def watch_until(watch: Watch, done: Callable[[], bool], timeout_s: float) -> Seen:
    """Bekçinin kararlarını done() olana dek toplar."""
    seen: Seen = []
    end = time.monotonic() + timeout_s
    while True:
        if watch.latest is not None:
            verdict = watch.latest[1]
            seen.append((verdict.level, tuple((f.level, f.code) for f in verdict.findings)))
        if done():
            return seen
        assert time.monotonic() < end, f"zaman aşımı; son karar: {seen[-1:] or 'yok'}"
        time.sleep(0.02)


def healthy(watch: Watch, line: station.Station, mapped: int) -> Callable[[], bool]:
    """Hat çalışıyor: harita mapped kareyi işledi, karar "dur" değil. Başlangıçta, ilk kare ve telemetri gelmeden
    bekçinin "dur" demesi doğru (bilinmeyen durum güvenli değil); sokulan hata bu evreden sonra aranır."""

    def ok() -> bool:
        return watch.latest is not None and watch.latest[1].level != "dur" and line.status().mapped >= mapped

    return ok


def has(watch: Watch, level: str, code: str) -> Callable[[], bool]:
    def ok() -> bool:
        return watch.latest is not None and (level, code) in {(f.level, f.code) for f in watch.latest[1].findings}

    return ok


def first_stop(seen: Seen) -> tuple[tuple[str, str], ...]:
    return next(findings for level, findings in seen if level == "dur")


def collector() -> tuple[list[str], Callable[[str, dict[str, Any]], int]]:
    sent: list[str] = []

    def command(name: str, args: dict[str, Any]) -> int:
        sent.append(name)
        return len(sent)

    return sent, command


def live_line(bridge: FakeBridge, engine: Any) -> tuple[LiveSource, station.Station, station.Runner]:
    """Canlı hat, arayüzdeki gibi (kasif.panel.run): zaman köprünün saatiyle, telemetri canlı kaynaktan."""
    source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key)
    clock = source.clock

    def now() -> float:
        offset = clock.offset_ms
        return live.now_ms() + (offset if offset is not None else 0.0)

    line = station.Station(engine, now, lambda: source.last_telemetry)
    return source, line, station.Runner(line, source).start()


def test_lost_video_stops_the_autonomous_drone_through_the_bridge(make_flight: Any) -> None:
    """Görüntü 3. saniyede kesilir (radyoda kaybolur), telemetri sürer. Bekçi önce uyarır (1 s), sonra "dur" der
    (3 s); dur komutu imzalı bağlantıdan köprüye gider ve köprü onaylar."""
    rec = make_flight(240)
    bridge = FakeBridge(rec, drop=range(90, 240))
    source, line, runner = live_line(bridge, FakeEngine(pose))
    watch = Watch(line, Supervisor(AUTONOMOUS), command=source.command).start()
    try:
        watch_until(watch, healthy(watch, line, mapped=2), timeout_s=10.0)
        before = watch.stops
        seen = watch_until(watch, lambda: watch.stops > before, timeout_s=10.0)
        stop = [c for c in bridge.commands if c.get("name") == "stop"][-1]
        end = time.monotonic() + 3.0
        while stop["id"] not in source.acks and time.monotonic() < end:
            time.sleep(0.02)
    finally:
        watch.stop()
        source.close()
        runner.stop()
        bridge.close()
    assert ("dur", "görüntü") in first_stop(seen)
    assert any(("uyarı", "görüntü") in findings for level, findings in seen if level != "dur")  # önce uyarı
    assert source.acks[stop["id"]]["ok"] is True
    assert watch.stops == before + 1  # tehlike sürerken yinelenmez
    assert bridge.bad_signatures == 0


def test_closed_bridge_stops_but_the_stop_waits_for_the_link(make_flight: Any) -> None:
    """Köprü kapanır (telefondaki uygulama çöktü ya da Wi-Fi gitti). 1,5 s sonra "dur: bağlantı koptu". Komut
    yollanamaz; bekçi onu yollanmış saymaz (bağlantı dönerse yeniden dener; tests/unit/test_safety.py). Kopuklukta
    drone'u köprünün kendi bekçisi durdurur (KOPRU.md)."""
    rec = make_flight(240)
    bridge = FakeBridge(rec)
    source, line, runner = live_line(bridge, FakeEngine(pose))
    watch = Watch(line, Supervisor(AUTONOMOUS), command=source.command).start()
    try:
        watch_until(watch, healthy(watch, line, mapped=2), timeout_s=10.0)
        before = watch.stops
        bridge.close()
        seen = watch_until(watch, has(watch, "dur", "bağlantı"), timeout_s=5.0)
        unsent = source.command("stop", {})
    finally:
        watch.stop()
        source.close()
        runner.stop()
        bridge.close()
    assert ("dur", "bağlantı") in first_stop(seen)
    assert unsent is None
    assert watch.stops == before


def test_map_falling_behind_slows_then_stops(make_flight: Any) -> None:
    """Motor yavaşlar (her pencere oynatma saatinde 3,2 s; anahtar kare ~0,8 s'de bir gelir): harita geride kalır.
    2 s'de "yavaşla" (otonomda hız sınırı 0,3 m/s), 5 s'de "dur". Kayıt 8× hızda oynatılır."""
    rec = make_flight(240)
    pace = station.Pace(speed=8.0)
    line = station.Station(Slow(0.4), pace.now, station.RecordedTelemetry(rec, pace.now))
    runner = station.Runner(line, pace.frames(RecordingSource(rec))).start()
    sent, command = collector()
    watch = Watch(line, Supervisor(AUTONOMOUS), command=command, period_s=0.02).start()
    try:
        early = watch_until(watch, healthy(watch, line, mapped=1), timeout_s=10.0)
        before = len(sent)
        seen = watch_until(watch, lambda: len(sent) > before, timeout_s=20.0)
    finally:
        watch.stop()
        runner.stop()
    assert ("dur", "harita geride") in first_stop(seen)
    slowed = [level == "yavaşla" and ("yavaşla", "harita geride") in findings for level, findings in early + seen]
    assert any(slowed)


def test_image_turning_against_the_imu_stops(make_flight: Any) -> None:
    """Motor 45. kareden sonra yeni kareleri 10° yanlış döndürür. Zincirin yön denetimi tutmaz; son üç anahtar karenin
    ikisinde böyle olunca IMU şüpheli: otonomda "dur"."""
    rec = make_flight(150)
    pace = station.Pace(speed=4.0)
    line = station.Station(Turning(45), pace.now, station.RecordedTelemetry(rec, pace.now))
    runner = station.Runner(line, pace.frames(RecordingSource(rec))).start()
    sent, command = collector()
    watch = Watch(line, Supervisor(AUTONOMOUS), command=command, period_s=0.02).start()
    try:
        watch_until(watch, healthy(watch, line, mapped=1), timeout_s=10.0)
        before = len(sent)
        seen = watch_until(watch, lambda: len(sent) > before, timeout_s=20.0)
    finally:
        watch.stop()
        runner.stop()
    assert ("dur", "imu") in first_stop(seen)
