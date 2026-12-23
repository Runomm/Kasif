"""Otopilot, 360 kipi (kasif.autopilot): bakışların sırası, dönüş, gimbal, haritayı bekleme, emniyetle birlikte uçuş,
pilotun devralması, zincir koptuğunda geri bakış, yerden kalkış ve başladığı yere iniş."""

from __future__ import annotations

import itertools
import math
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from kasif import autopilot, planner
from kasif.autopilot import HOLD, TURN_DPS, TURN_LIMIT_DPS, Autopilot, views
from kasif.protocol import Telemetry
from kasif.safety import AUTONOMOUS, MANUAL, Finding, Thresholds, Verdict

STEP_S = 0.4  # sahte drone'da bir çubuk komutunun süresi
OFFSET_DEG = 77.0  # gövdenin yönü gimbalinkinden (haritanın eksenlerinden) bu kadar sapmış: ilk gerçek uçuştaki gibi


def telem(yaw: float = 0.0, pitch: float = 0.0, flying: bool | None = True, t: float = 0.0) -> Telemetry:
    return Telemetry(
        t=t,
        attitude=(0.0, 0.0, yaw + OFFSET_DEG),
        gimbal=(0.0, pitch, yaw),
        flying=flying,
        raw={},
        attitude_t=t,
        gimbal_t=t,
        sticks=(0.0, 0.0, 0.0, 0.0),
    )


class FakeDrone:
    """Köprü ve drone: her çubuk komutu STEP_S'lik dönüş uygular (test kısa sürsün); gimbal açıya hemen varır."""

    def __init__(self, yaw: float = 0.0, flying: bool | None = True, refuse: bool = False, gimbal: bool = True) -> None:
        self.last_telemetry: Telemetry | None = telem(yaw, flying=flying)
        self.acks: dict[int, dict[str, Any]] = {}
        self.sticks: list[tuple[float, float, float, float]] = []
        self.yaws: list[float] = []  # her çubuk komutundan sonra gövdenin yönü
        self.commands: list[tuple[str, dict[str, Any]]] = []
        self.refusal: tuple[float, str] | None = None
        self._refuse, self._gimbal = refuse, gimbal

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
        self.sticks.append((forward, right, up, yaw_rate))
        sample = self.last_telemetry
        assert sample is not None
        assert sample.gimbal is not None
        yaw = (sample.gimbal[2] + STEP_S * yaw_rate + 180.0) % 360.0 - 180.0
        self.last_telemetry = replace(
            sample, attitude=(0.0, 0.0, yaw + OFFSET_DEG), gimbal=(0.0, sample.gimbal[1], yaw)
        )
        self.yaws.append(yaw)
        return True

    def command(self, name: str, args: dict[str, Any]) -> int:
        self.commands.append((name, args))
        number = len(self.commands)
        self.acks[number] = {"ok": not (self._refuse and name == "vs_enable")}
        if name == "gimbal" and self._gimbal and self.last_telemetry is not None:
            assert self.last_telemetry.gimbal is not None
            self.last_telemetry = replace(
                self.last_telemetry, gimbal=(0.0, args["pitch"], self.last_telemetry.gimbal[2])
            )
        return number

    def names(self) -> list[str]:
        return [name for name, _ in self.commands]


@dataclass
class FakeStation:
    queue: int = 0
    heading_deg: float | None = None
    pitch_deg: float | None = None
    t: float = 0.0
    position: tuple[float, float, float] | None = None  # son bilinen yer (doğu, kuzey, yukarı)
    lost_ms: float = 0.0
    keyframes: int = 0
    requests: int = 0  # seçiciden istenen anahtar kare (istek hemen karşılanır: drone'un o anki bakışından)
    key_view: tuple[float, float, float] | None = None
    link: Any = None  # isteğin bakışı bu sahte köprünün telemetrisinden
    ready_at: int = 0  # ölçek bu kadar anahtar karede doğrulanır (ilk bayrak; kasif.scale)
    gap: Any = None  # nokta (doğu, kuzey, yukarı) → en yakın engel, m; yoksa engel yok
    verdict: str = "güvenilir"  # son bakışın hükmü
    mapping: str = "açık"
    error: str | None = None
    frame_age_ms: float = 0.0
    doubts: int = 0  # bu kadar istenen kareden sonra hüküm düzelir
    state: Any = None  # haritanın sorguları: yalnız planlayıcı çağırır
    lattice: Any = None
    closest: Any = None

    def clearance(self, points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        return np.array([math.inf if self.gap is None else self.gap(point) for point in points])

    def overview(self) -> tuple[np.ndarray, np.ndarray]:
        return np.zeros((0, 3)), np.array([self.position])

    def request_keyframe(self) -> None:
        self.requests += 1
        self.keyframes += 1
        self.doubts -= 1
        if self.doubts == 0:
            self.verdict = "güvenilir"
        if self.link is not None and self.link.last_telemetry is not None:
            _, pitch, yaw = (math.radians(v) for v in self.link.last_telemetry.gimbal)
            self.key_view = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch))

    def status(self) -> SimpleNamespace:
        return SimpleNamespace(
            t=self.t,
            keyframes=self.keyframes,
            queue=self.queue,
            heading_deg=self.heading_deg,
            pitch_deg=self.pitch_deg,
            key_view=self.key_view,
            position=self.position,
            lost_ms=self.lost_ms,
            scale_ready=self.keyframes >= self.ready_at,
            verdict=self.verdict,
            mapping=self.mapping,
            error=self.error,
            frame_age_ms=self.frame_age_ms,
        )


class Stubborn(FakeDrone):
    """Dönüş komutuna uymayan sahte drone: çubuğu kaydeder, yönü değişmez."""

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
        self.sticks.append((forward, right, up, yaw_rate))
        return True


class MovingDrone(FakeDrone):
    """Yer de değiştiren sahte drone: gövde ekseninde ileri, sağ ve yukarı hız, STEP_S'lik adımlarla; istasyon yerini
    anında bilir (station.position)."""

    def __init__(self, station: FakeStation) -> None:
        super().__init__()
        assert self.last_telemetry is not None
        self.last_telemetry = replace(self.last_telemetry, altitude=0.0)
        self.station = station
        self.east = self.north = self.up = 0.0
        self.forwards: list[float] = []
        station.position = (0.0, 0.0, 0.0)

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
        assert self.last_telemetry is not None
        assert self.last_telemetry.heading is not None
        yaw = math.radians(self.last_telemetry.heading)
        self.east += (forward * math.sin(yaw) + right * math.cos(yaw)) * STEP_S
        self.north += (forward * math.cos(yaw) - right * math.sin(yaw)) * STEP_S
        self.up += up * STEP_S
        self.last_telemetry = replace(self.last_telemetry, altitude=self.up)
        self.station.position = (self.east, self.north, self.up)
        self.forwards.append(forward)
        return super().stick(forward, right, up, yaw_rate)


class FakeWatch:
    def __init__(self) -> None:
        self.supervisor = SimpleNamespace(mode=MANUAL, limits=Thresholds())
        self.say("tamam")

    def say(self, level: str, *findings: Finding) -> None:
        self.latest = (None, Verdict(level, findings, None, None, True), [])


@pytest.fixture
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    """Testte beklemeler kısa."""
    monkeypatch.setattr(autopilot, "DWELL_S", 0.0)
    monkeypatch.setattr(autopilot, "AIM_S", 0.05)
    monkeypatch.setattr(autopilot, "RELINK_S", 0.2)
    monkeypatch.setattr(autopilot, "KEYFRAME_S", 0.05)
    monkeypatch.setattr(autopilot, "RAMP_MPS2", 1e9)  # rampa kendi testinde
    monkeypatch.setattr(autopilot, "RAMP_DPS2", 1e9)


def wait_until(condition: Any, timeout: float = 10.0) -> None:
    import time

    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "beklenen olmadı"
        time.sleep(0.005)


def test_views_are_a_serpentine_that_ends_where_it_began() -> None:
    """8 yön × 3 bakış, yılan düzeninde; ardışık iki bakışta ya yön ya eğim değişir; son bakış ilkinin tekrarı."""
    plan = views(10.0)
    assert len(plan) == 25
    assert plan[0] == plan[-1] == (10.0, -35.0)
    assert [pitch for _, pitch in plan[:6]] == [-35.0, 0.0, 20.0, 20.0, 0.0, -35.0]
    assert [heading for heading, _ in plan[:-1:3]] == [10.0 + 45.0 * k for k in range(8)]
    for (h1, p1), (h2, p2) in itertools.pairwise(plan):
        assert h1 == h2 or p1 == p2
    assert len(views(0.0, headings=1)) == 3  # tek yön: döngü yok


def test_turn_takes_the_short_way_within_the_limit() -> None:
    drone = FakeDrone(yaw=170.0)
    pilot = Autopilot(FakeStation(), FakeWatch(), drone)  # type: ignore[arg-type]
    for sticks in pilot._turn(-170.0):
        drone.stick(*sticks)
    rates = [yaw for *_, yaw in drone.sticks]
    assert rates
    assert all(0.0 < rate <= TURN_DPS for rate in rates)  # 170°'den −170°'ye kısa yol: saat yönünde 20°
    assert drone.last_telemetry is not None
    assert drone.last_telemetry.heading is not None
    assert abs((drone.last_telemetry.heading + 170.0 + 180.0) % 360.0 - 180.0) <= autopilot.HEADING_TOL_DEG


def test_turn_slows_down_then_waits_for_the_map() -> None:
    """Büyük dönüşte 15°'de bir kare gelir; harita geride kaldıkça dönüş yavaşlar, sonra bekler (Replica dairesinde
    harita 5 s geride kalıp "dur" verdiriyordu)."""
    station = FakeStation(queue=autopilot.QUEUE_MAX + 1)
    turn = Autopilot(station, FakeWatch(), FakeDrone())._turn(120.0)  # type: ignore[arg-type]
    assert next(turn) == (0.0, 0.0, 0.0, TURN_DPS / 2)
    station.queue = autopilot.QUEUE_MAX + 2
    assert next(turn) == HOLD
    station.queue = 0
    assert next(turn) == (0.0, 0.0, 0.0, TURN_DPS)


def test_turn_rate_can_be_lowered_but_not_beyond_the_limit() -> None:
    drone = FakeDrone(yaw=0.0)
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, turn_dps=10.0)  # type: ignore[arg-type]
    for sticks in pilot._turn(90.0):
        drone.stick(*sticks)
    assert max(yaw for *_, yaw in drone.sticks) == 10.0
    with pytest.raises(ValueError, match="dönüş hızı"):
        Autopilot(FakeStation(), FakeWatch(), drone, turn_dps=TURN_LIMIT_DPS + 1)  # type: ignore[arg-type]


def test_aim_sends_the_gimbal_once_and_waits(quick: None) -> None:
    drone = FakeDrone()
    pilot = Autopilot(FakeStation(), FakeWatch(), drone)  # type: ignore[arg-type]
    assert list(pilot._aim(0.0)) == []  # zaten o açıda: komut yok
    assert list(pilot._aim(-35.0)) == []  # komut gider, gimbal hemen varır
    assert drone.commands == [("gimbal", {"pitch": -35.0})]
    stuck = FakeDrone(gimbal=False)
    pilot = Autopilot(FakeStation(), FakeWatch(), stuck)  # type: ignore[arg-type]
    assert set(pilot._aim(20.0)) == {HOLD}  # varmayan gimbal AIM_S sonra beklenmez


def test_look_waits_until_the_map_catches_up(quick: None) -> None:
    drone = FakeDrone()
    station = FakeStation(queue=3, keyframes=4, link=drone)  # istenen kare hemen alınır
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    look = pilot._look()
    assert [next(look) for _ in range(5)] == [HOLD] * 5
    station.queue = autopilot.QUEUE_MAX
    assert list(look) == []


def test_look_asks_for_a_keyframe_unless_the_last_one_is_from_this_view(
    quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Son anahtar kare bu bakıştan değilse (iki bakışın arasında, gimbal dönerken alınmış) otopilot ister; bu
    bakıştansa istemez. Kare sayısı değil karenin bakışı ölçülür: seçici kareye ~0,7 s geriden karar verir."""
    monkeypatch.setattr(autopilot, "DWELL_S", 0.05)
    drone = FakeDrone()  # kuzeye, düz bakıyor
    station = FakeStation(keyframes=1, link=drone)
    up = math.radians(12.0)
    station.key_view = (math.cos(up), 0.0, -math.sin(up))  # son kare 12° yukarıdan: gimbal dönerken alınmış
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    assert set(pilot._look()) <= {HOLD}
    assert station.requests == 1
    assert set(pilot._look()) <= {HOLD}
    assert station.requests == 1  # son kare artık bu bakıştan


def test_scan_flies_every_view_then_hands_back_control(quick: None) -> None:
    drone, watch = FakeDrone(), FakeWatch()
    pilot = Autopilot(FakeStation(), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(20.0)
    assert pilot.result == "bitti"
    assert pilot.views_done == 25
    names = drone.names()
    assert names[0] == "vs_enable"
    assert names[-1] == "vs_disable"
    assert names.count("gimbal") == 17  # ilk yönde üç, sonrakilerde iki eğim değişimi; yönler arası eğim aynı
    assert max(abs(yaw) for *_, yaw in drone.sticks) <= TURN_DPS
    assert all(sticks[:3] == (0.0, 0.0, 0.0) for sticks in drone.sticks)  # yalnız dönüş: durak yerinde
    assert drone.sticks[-1] == HOLD
    assert watch.supervisor.mode == MANUAL
    assert pilot.scale_looks == 0  # ölçek zaten doğrulanmış: ölçek bakışı yok


def test_scale_look_comes_before_the_scan(quick: None) -> None:
    """İlk bayrak (sahibinin kararı, 2026-12-17): ölçek ToF'la doğrulanmadıysa harita çizilmez. Otopilot önce aşağı
    bakıp taramanın yönlerinde döner; ölçek hazır olunca (burada üçüncü anahtar karede) taramaya geçer."""
    drone, watch = FakeDrone(), FakeWatch()
    station = FakeStation(ready_at=3)  # her bakışta bir anahtar kare
    pilot = Autopilot(station, watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(20.0)
    assert pilot.result == "bitti"
    assert pilot.scale_looks == 3
    assert pilot.views_done == 25
    assert drone.commands[1] == ("gimbal", {"pitch": -35.0})  # sanal çubuktan sonra ilk iş: yere bak
    assert station.requests >= 3


@pytest.mark.parametrize("tof", [1.2, None])
def test_unconfirmed_scale_with_tof_hands_back_control(quick: None, tof: float | None) -> None:
    """Ölçek bir turda doğrulanmazsa: ToF zemini okuyorsa görev başlamaz, otopilot nedeniyle bırakır (harita
    çizilmeden tarama anlamsız); ToF yoksa tarama başlar (ölçek ToF'suz hazır olur)."""
    drone, watch = FakeDrone(), FakeWatch()
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, tof=tof)
    station = FakeStation(ready_at=1000)  # ölçek hiç doğrulanmaz
    pilot = Autopilot(station, watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(20.0)
    assert pilot.scale_looks == autopilot.HEADINGS
    if tof is None:
        assert pilot.result == "bitti"
        assert pilot.views_done == 25
    else:
        assert pilot.result is not None
        assert pilot.result.startswith("ölçek doğrulanamadı")
        assert pilot.views_done == 0
        assert drone.names()[-1] == "vs_disable"


def test_turn_gives_up_when_the_drone_does_not_turn() -> None:
    """Drone dönüş komutuna uymuyor: dönüş, kalan açının en yüksek hızla süresinin 2 katı + TURN_SLACK_S'lik etkin
    sürede bitmezse StuckError; otopilot nedeniyle bırakır, sanal çubuk kapanır."""
    drone = Stubborn()
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, period_s=1.0)  # type: ignore[arg-type]

    def turn() -> None:
        for sticks in pilot._turn(90.0):
            drone.stick(*sticks)

    with pytest.raises(autopilot.StuckError, match="dönüş bitmedi"):
        turn()
    assert len(drone.sticks) == math.floor(90.0 / TURN_DPS * 2.0 + autopilot.TURN_SLACK_S)  # adım 1 s


def test_stuck_hands_back_control(monkeypatch: pytest.MonkeyPatch) -> None:
    drone = FakeDrone()
    pilot = Autopilot(FakeStation(), FakeWatch(), drone)  # type: ignore[arg-type]

    def stuck(self: Autopilot) -> None:
        raise autopilot.StuckError("dönüş bitmedi")

    monkeypatch.setattr(Autopilot, "_fly", stuck)
    pilot.start()
    assert pilot.done.wait(5.0)
    assert pilot.result == "bırakıldı: dönüş bitmedi"
    assert drone.names()[-1] == "vs_disable"


def test_danger_and_stale_telemetry_hold_the_drone(quick: None) -> None:
    """ "dur" (zincir dışı) ve eski telemetri: çubuk sıfır, tarama ilerlemez; düzelince sürer."""
    drone, watch, station = FakeDrone(), FakeWatch(), FakeStation()
    watch.say("dur", Finding("dur", "engel", "Engel 0,20 m'de: dur."))
    pilot = Autopilot(station, watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    wait_until(lambda: len(drone.sticks) > 20)
    assert set(drone.sticks) == {HOLD}
    assert pilot.state == "durdu: engel"
    assert pilot.views_done == 0
    station.t = 5000.0  # telemetri 5 s eski
    watch.say("tamam")
    count = len(drone.sticks)
    wait_until(lambda: len(drone.sticks) > count + 20)
    assert set(drone.sticks[count:]) == {HOLD}
    station.t = 0.0
    assert pilot.done.wait(20.0)
    assert pilot.result == "bitti"


def test_a_stop_that_does_not_clear_hands_over_to_the_pilot(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Düzelmeyen "dur" (12a): STOP_S'den sonra otopilot bırakır, pilot devralır."""
    monkeypatch.setattr(autopilot, "STOP_S", 0.2)
    drone, watch = FakeDrone(), FakeWatch()
    watch.say("dur", Finding("dur", "engel", "Engel 0,20 m'de: dur."))
    pilot = Autopilot(FakeStation(), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(10.0)
    assert pilot.result == "emniyet durdurdu: engel"
    assert set(drone.sticks) == {HOLD}
    assert drone.names()[-1] == "vs_disable"


def test_imu_probe_looks_down_and_sweeps(quick: None) -> None:
    """12b: IMU sınaması gimbali aşağıya (−35°) indirir, yönü yarı hızda ±SWEEP_DEG gezdirir, her bakışta kare alır."""
    drone = FakeDrone(yaw=90.0)
    station = FakeStation(link=drone)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    for sticks in pilot._probe((90.0, 20.0)):
        drone.stick(*sticks)
    pitches = [args["pitch"] for name, args in drone.commands if name == "gimbal"]
    assert pitches == [autopilot.PROBE_PITCH]
    tolerance = autopilot.HEADING_TOL_DEG + 1.0
    assert max(drone.yaws) == pytest.approx(90.0 + autopilot.SWEEP_DEG, abs=tolerance)
    assert min(drone.yaws) == pytest.approx(90.0 - autopilot.SWEEP_DEG, abs=tolerance)
    assert max(abs(yaw) for *_, yaw in drone.sticks) <= TURN_DPS / 2
    assert station.requests >= 1  # her bakışta kare (sahte drone'da gimbal gövdeyle dönmediği için bir istek yetiyor)
    assert pilot.probes == 1


def test_after_the_probe_the_ceiling_is_relooked_lower_once(quick: None) -> None:
    """Sınama geçince son tavan bakışına +10°'de bir kez yeniden bakılır, sonra alarmdan önceki bakışa dönülür. Aynı
    tavanda alarm yinelenirse o tavan atlanır (sahibinin kararı, 2026-12-16)."""
    drone = FakeDrone()
    pilot = Autopilot(FakeStation(link=drone), FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._ceiling = (90.0, 20.0)
    for sticks in pilot._resume((0.0, -35.0)):
        drone.stick(*sticks)
    pitches = [args["pitch"] for name, args in drone.commands if name == "gimbal"]
    assert pitches == [autopilot.RELOOK_PITCH, -12.5, -35.0]  # 45°'lik iniş yarı yolda da bakar
    assert max(drone.yaws) == pytest.approx(90.0, abs=autopilot.HEADING_TOL_DEG + 1.0)
    assert drone.yaws[-1] == pytest.approx(0.0, abs=autopilot.HEADING_TOL_DEG + 1.0)
    drone.commands.clear()
    drone.last_telemetry = telem(yaw=30.0, pitch=0.0)
    for sticks in pilot._resume((30.0, 0.0)):  # aynı tavan: atlanır
        drone.stick(*sticks)
    assert [name for name, _ in drone.commands] == []  # yeniden bakış yok, zaten alarmdan önceki bakışta


def test_imu_alarm_that_clears_resumes_the_scan(quick: None) -> None:
    """IMU alarmı: otopilot beklemez, sınar; aşağı bakışın kareleri alarmı kaldırınca tarama kaldığı yerden sürer."""
    drone, watch = FakeDrone(), FakeWatch()
    watch.say("dur", Finding("dur", "imu", "IMU şüpheli."))
    pilot = Autopilot(FakeStation(link=drone), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    wait_until(lambda: ("gimbal", {"pitch": autopilot.PROBE_PITCH}) in drone.commands)
    watch.say("tamam")  # yeni kareler yön denetimini geçti
    assert pilot.done.wait(20.0)
    assert pilot.result == "bitti"
    assert pilot.views_done == 25
    assert pilot.probes == 1


def test_imu_alarm_that_persists_hands_over(quick: None) -> None:
    """Aşağı bakışta da yön tutmuyorsa IMU bozuk sayılır: sınamadan sonra otopilot bırakır (12a)."""
    drone, watch = FakeDrone(), FakeWatch()
    watch.say("dur", Finding("dur", "imu", "IMU şüpheli."))
    pilot = Autopilot(FakeStation(link=drone), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(20.0)
    assert pilot.result == "emniyet durdurdu: imu (aşağı bakışta da tutmadı)"
    assert pilot.probes == 1
    assert any(sticks != HOLD for sticks in drone.sticks)  # sınamada döndü
    assert drone.names()[-1] == "vs_disable"


def test_pilot_takes_over_at_once(quick: None) -> None:
    drone, watch = FakeDrone(), FakeWatch()
    pilot = Autopilot(FakeStation(queue=5), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    wait_until(lambda: watch.supervisor.mode == AUTONOMOUS)
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, sticks=(0.0, 0.0, 0.5, 0.0))
    assert pilot.done.wait(5.0)
    assert pilot.result == "pilot çubuklara dokundu"
    assert drone.names()[-1] == "vs_disable"
    assert watch.supervisor.mode == MANUAL


def test_without_the_remote_sticks_it_does_not_start(quick: None) -> None:
    """Kumandanın çubukları telemetride yoksa pilotun devralması görülmez: sanal çubuk hiç açılmaz."""
    drone = FakeDrone()
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, sticks=None)
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(5.0)
    assert pilot.result == f"başlamadı: {autopilot.BLIND}"
    assert "vs_enable" not in drone.names()


def test_broken_chain_sweeps_the_last_known_view_then_the_first(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Zincir koptu: önce son bilinen bakışa (yön ve eğim), sonra taramanın ilk bakışına yarı hızda döner; her birinde
    yönü ±SWEEP_DEG gezdirir (seçici yeni kare alsın, döngü aransın)."""
    monkeypatch.setattr(autopilot, "RELINK_S", 60.0)
    drone = FakeDrone()
    pilot = Autopilot(FakeStation(link=drone), FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._first = (0.0, -35.0)
    relink = pilot._relink(SimpleNamespace(heading_deg=90.0, pitch_deg=-10.0))  # type: ignore[arg-type]
    for _ in range(200):
        drone.stick(*next(relink))
    pitches = [args["pitch"] for name, args in drone.commands if name == "gimbal"]
    assert pitches[:2] == [-10.0, -35.0]
    tolerance = autopilot.HEADING_TOL_DEG + 1.0
    assert max(drone.yaws) == pytest.approx(90.0 + autopilot.SWEEP_DEG, abs=tolerance)
    assert min(drone.yaws) == pytest.approx(-autopilot.SWEEP_DEG, abs=tolerance)
    assert max(abs(yaw) for *_, yaw in drone.sticks) <= TURN_DPS / 2
    assert pilot.relinks == 1


def test_broken_chain_gives_up_after_the_relink_time(quick: None) -> None:
    drone, watch = FakeDrone(), FakeWatch()
    watch.say("dur", Finding("dur", "zincir", "Zincir koptu."))
    pilot = Autopilot(FakeStation(heading_deg=90.0, pitch_deg=-10.0), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    assert pilot.done.wait(10.0)
    assert pilot.result == "zincir bağlanamadı"
    assert pilot.relinks == 1
    assert drone.names()[-1] == "vs_disable"


def test_relinked_chain_resumes_the_scan(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(autopilot, "RELINK_S", 5.0)
    drone, watch = FakeDrone(), FakeWatch()
    watch.say("dur", Finding("dur", "zincir", "Zincir koptu."))
    pilot = Autopilot(FakeStation(heading_deg=0.0, pitch_deg=0.0), watch, drone, period_s=0.001)  # type: ignore[arg-type]
    pilot.start()
    wait_until(lambda: pilot.relinks == 1)
    watch.say("tamam")  # döngü kapama zinciri bağladı
    assert pilot.done.wait(20.0)
    assert pilot.result == "bitti"
    assert pilot.views_done == 25


def test_slow_halves_the_turn_and_caps_the_speed() -> None:
    slow = Verdict("yavaşla", (), None, 0.3, True)
    assert autopilot._slow((0.4, 0.0, 0.0, 20.0), slow) == pytest.approx((0.3, 0.0, 0.0, 10.0))
    assert autopilot._slow((0.4, 0.0, 0.0, 20.0), Verdict("uyarı", (), None, None, True)) == (0.4, 0.0, 0.0, 20.0)


@pytest.mark.parametrize(
    ("drone", "result"),
    [
        (FakeDrone(flying=None), "drone uçmuyor ya da telemetri yok"),
        (FakeDrone(refuse=True), "sanal çubuk açılamadı: köprü reddetti"),
    ],
)
def test_does_not_fly_without_telemetry_or_the_virtual_stick(drone: FakeDrone, result: str) -> None:
    watch = FakeWatch()
    pilot = Autopilot(FakeStation(), watch, drone).start()  # type: ignore[arg-type]
    assert pilot.done.wait(5.0)
    assert pilot.result == result
    assert pilot.views_done == 0
    assert watch.supervisor.mode == MANUAL


class Parked(FakeDrone):
    """Yerde duran sahte drone: "takeoff" komutuyla 1,2 m'ye çıkar, "land" ile iner. refusal: DJI kalkışa bu nedenle
    izin vermez; lands: iniş komutundan sonra telemetrinin değişen alanları."""

    def __init__(self, refusal: str | None = None, **lands: Any) -> None:
        super().__init__(flying=False)
        self._why, self._lands = refusal, lands or {"flying": False}
        self._set(altitude=0.0, tof=None)

    def _set(self, **fields: Any) -> None:
        assert self.last_telemetry is not None
        self.last_telemetry = replace(self.last_telemetry, **fields)

    def command(self, name: str, args: dict[str, Any]) -> int:
        number = super().command(name, args)
        if name == "takeoff" and self._why is None:
            self._set(flying=True, altitude=1.2, tof=1.2)
        elif name == "takeoff":
            self.acks[number] = {"ok": False, "err": "REQUEST_HANDLER_NOT_FOUND"}
            self.refusal = (0.0, self._why)
        elif name == "land":
            self._set(**self._lands)
        return number


@pytest.fixture
def lift(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Testte kalkıştan sonraki bekleme kısa."""
    monkeypatch.setattr(autopilot, "SWEEP_S", 0.05)


def test_takes_off_scans_and_lands_where_it_started(lift: None) -> None:
    """Drone yerdeyken başlatılan otopilot kalkar, haritalama başlayınca taramaya geçer, bitince iner: iniş komutundan
    önce sanal çubuk kapanır (sürekli giden sıfır çubuk inişi durdurabilir)."""
    drone, watch = Parked(), FakeWatch()
    station = FakeStation(link=drone, mapping="bekliyor")
    pilot = Autopilot(station, watch, drone, headings=2, period_s=0.005).start()  # type: ignore[arg-type]
    wait_until(lambda: "takeoff" in drone.names())
    time.sleep(0.2)
    assert "vs_enable" not in drone.names()  # drone havada ama daha durulmadı: haritalama başlamadı
    assert watch.supervisor.mode == MANUAL
    station.mapping = "açık"
    assert pilot.done.wait(10.0)
    assert pilot.result == "bitti, indi"
    assert pilot.views_done == 7
    names = [name for name in drone.names() if name != "gimbal"]
    assert names == ["takeoff", "vs_enable", "vs_disable", "land", "vs_disable"]
    assert watch.supervisor.mode == MANUAL


BATTERY = Finding("dur", "batarya", "Batarya çok az.")


@pytest.mark.parametrize(
    ("station", "findings", "stick", "result"),
    [
        (FakeStation(), (BATTERY,), 0.0, "kalkmadı: Batarya çok az."),
        (FakeStation(frame_age_ms=4000.0), (), 0.0, "kalkmadı: görüntü gelmiyor"),
        (FakeStation(error="motor çöktü"), (), 0.0, "kalkmadı: harita durdu (motor çöktü)"),
        (FakeStation(), (), 0.5, "kalkmadı: kumandanın çubuğu itili"),
    ],
)
def test_stays_on_the_ground_when_something_is_wrong(
    station: FakeStation, findings: tuple[Finding, ...], stick: float, result: str
) -> None:
    drone, watch = Parked(), FakeWatch()
    drone._set(sticks=(0.0, stick, 0.0, 0.0))
    watch.say("dur" if findings else "tamam", *findings)
    pilot = Autopilot(station, watch, drone).start()  # type: ignore[arg-type]
    assert pilot.done.wait(5.0)
    assert pilot.result == result
    assert "takeoff" not in drone.names()


def test_names_why_dji_refused_the_takeoff(lift: None) -> None:
    """DJI'ın reddi pilotun anlayacağı sözle; GPS'siz kalkışa izin (U) pilotun kararı, otopilot istemez."""
    drone = Parked(refusal="BACKUP_COMMUNICATE_FAIL")
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, period_s=0.005).start()  # type: ignore[arg-type]
    assert pilot.done.wait(5.0)
    assert pilot.result == "kalkmadı: GPS zayıf. İç mekânda U ile GPS'siz kalkışa izin ver."
    assert drone.names() == ["takeoff", "vs_disable"]


def test_lets_go_when_the_pilot_touches_the_sticks_during_takeoff(lift: None) -> None:
    drone = Parked()
    station = FakeStation(mapping="bekliyor")
    pilot = Autopilot(station, FakeWatch(), drone, period_s=0.005).start()  # type: ignore[arg-type]
    wait_until(lambda: "takeoff" in drone.names())
    drone._set(sticks=(0.0, 0.5, 0.0, 0.0))
    assert pilot.done.wait(5.0)
    assert pilot.result == "pilot çubuklara dokundu"
    assert "vs_enable" not in drone.names()
    assert not pilot.memory.launched  # pilot sürdürüyor: sonraki görev kendiliğinden inmez


@pytest.mark.parametrize(
    ("launched", "at_start", "tof", "result"),
    [
        (False, True, 1.5, "bitti"),  # havada başlatıldı: inişi pilot yapar
        (True, False, 1.5, "bitti"),  # başlangıca dönemedi
        (True, True, 0.8, "bitti; altında zemin görünmüyor, inişi sen yap (L)"),  # altında eşya var
        (True, True, None, "bitti; altında zemin görünmüyor, inişi sen yap (L)"),
        (True, True, 1.5, "bitti, indi"),
    ],
)
def test_lands_only_where_it_took_off_and_over_the_floor(
    quick: None, launched: bool, at_start: bool, tof: float | None, result: str
) -> None:
    drone = Parked()
    drone._set(flying=True, altitude=1.5, tof=tof)
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, period_s=0.005)  # type: ignore[arg-type]
    pilot.memory.launched, pilot._at_start, pilot._ground = launched, at_start, 0.0
    pilot._land()
    assert pilot.result == result
    assert ("land" in drone.names()) == (result == "bitti, indi")


@pytest.mark.parametrize(
    ("lands", "halt", "result"),
    [
        ({"raw": {"land_confirm": True}}, False, "DJI onay istiyor, altı uygunsa L'ye bas"),
        ({"sticks": (0.0, 0.5, 0.0, 0.0)}, False, "pilot çubuklara dokundu"),
        ({"altitude": 0.9}, True, "DJI sürdürüyor, kesmek için kumandada gazı yukarı it"),
        ({"altitude": 0.9}, False, "0 s'de inmedi"),
    ],
)
def test_leaves_an_unfinished_landing_to_the_pilot(
    quick: None, monkeypatch: pytest.MonkeyPatch, lands: dict[str, Any], halt: bool, result: str
) -> None:
    """DJI zemini inişe uygun bulmazsa otopilot onaylamaz; pilot dokunursa, DUR'a basarsa ya da süre dolarsa bırakır."""
    monkeypatch.setattr(autopilot, "LAND_S", 0.1)
    drone = Parked(**lands)
    drone._set(flying=True, altitude=1.5, tof=1.5)
    pilot = Autopilot(FakeStation(), FakeWatch(), drone, period_s=0.005)  # type: ignore[arg-type]
    pilot.memory.launched, pilot._ground = True, 0.0
    if halt:
        pilot._halt.set()
    pilot._land()
    assert pilot.result == f"bitti; iniş bitmedi: {result}"
    assert "land_confirm" not in drone.names()


def test_lets_go_when_dji_closes_the_virtual_stick(quick: None) -> None:
    """Pilot kumandada Duraklat'a basar: DJI sanal çubuğu kapatır, telemetri söyler; otopilot boşuna komut yollamayı
    sürdürmez, bırakır. Açılışın hemen ardından gelen eski "kapalı" örneğine aldanmaz (DROP_GRACE_S)."""

    class Paused(FakeDrone):
        def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
            done = super().stick(forward, right, up, yaw_rate)
            assert self.last_telemetry is not None
            self.last_telemetry = replace(self.last_telemetry, raw={"vs": {"on": False}})
            return done

    drone, watch = Paused(), FakeWatch()
    began = time.monotonic()
    pilot = Autopilot(FakeStation(queue=5), watch, drone, period_s=0.01).start()  # type: ignore[arg-type]
    assert pilot.done.wait(autopilot.DROP_GRACE_S + 5.0)
    assert time.monotonic() - began >= autopilot.DROP_GRACE_S
    assert pilot.result == "DJI sanal çubuğu kapattı (kumandada Duraklat?)"
    assert drone.names()[-1] == "vs_disable"
    assert watch.supervisor.mode == MANUAL


def test_a_lost_link_is_told_apart_from_the_pause_button(quick: None) -> None:
    """Telemetri kesilip sanal çubuk kapalı dönerse çubuğu pilot değil köprünün bekçisi kapatmıştır: otopilot bunu
    söyler ve keşfin sürdürülebileceğini işaretler (cut). Kısa takılmadan sonra çubuk açıksa uçuş sürer."""
    station, drone, watch = FakeStation(queue=5), FakeDrone(), FakeWatch()
    pilot = Autopilot(station, watch, drone, period_s=0.005).start()  # type: ignore[arg-type]
    wait_until(lambda: watch.supervisor.mode == AUTONOMOUS)
    time.sleep(autopilot.DROP_GRACE_S + 0.1)
    station.t = 5000.0  # telemetri 5 s'dir gelmiyor
    time.sleep(0.05)
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, t=5000.0, raw={"vs": {"on": True}})  # kısa takılma
    time.sleep(0.05)
    assert not pilot.done.is_set()
    station.t = 15000.0
    time.sleep(0.05)
    drone.last_telemetry = replace(drone.last_telemetry, t=15000.0, raw={"vs": {"on": False}})
    assert pilot.done.wait(5.0)
    assert pilot.result == autopilot.CUT
    assert pilot.cut


def test_answers_tell_why_a_command_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Komutun yanıtı: olduysa None, olmadıysa DJI'ın metninden kısa neden; köprü susarsa ya da bağlı değilse o."""
    link = FakeDrone()
    dji = "ErrorImp{errorType='CORE', errorCode='SYSTEM_ERROR', innerCode='StartTakeoff:-7', description='null'}"
    link.acks |= {1: {"ok": True}, 2: {"ok": False, "err": dji}, 3: {"ok": False, "err": "bilinmeyen komut: x"}}
    assert [autopilot.answer(link, n) for n in (1, 2, 3)] == [None, "StartTakeoff:-7", "bilinmeyen komut: x"]
    assert autopilot.answer(link, 9, wait_s=0.01) == "köprü yanıt vermedi"
    assert autopilot.answer(link, None) == "köprü bağlı değil"
    assert autopilot.reason("ErrorImp{innerCode='y', description='RC in sport mode'}") == "RC in sport mode"


def test_speed_changes_on_a_ramp() -> None:
    """Gaz bir anda verilmez ve kesilmez: hız 0,1 s'lik adımda en çok 0,02 m/s, dönüş en çok 4°/s değişir."""
    pilot = Autopilot(FakeStation(), FakeWatch(), FakeDrone())  # type: ignore[arg-type]
    cruise = (autopilot.CRUISE_MPS, 0.0, 0.0, 20.0)
    for count in range(1, 12):
        pilot._sent = pilot._ease(cruise)
        assert pilot._sent[0] == pytest.approx(min(0.02 * count, autopilot.CRUISE_MPS))
        assert pilot._sent[3] == pytest.approx(min(4.0 * count, 20.0))
    assert pilot._ease(HOLD)[0] == pytest.approx(autopilot.CRUISE_MPS - 0.02)


def test_danger_cuts_the_speed_at_once(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Emniyetin "dur"unda hız rampayla değil bir anda kesilir."""
    monkeypatch.setattr(autopilot, "RAMP_DPS2", 100.0)  # 0,01 s'lik adımda 1°/s
    drone, watch = FakeDrone(), FakeWatch()
    pilot = Autopilot(FakeStation(), watch, drone, period_s=0.01).start()  # type: ignore[arg-type]
    wait_until(lambda: any(yaw >= 5.0 for *_, yaw in drone.sticks))
    watch.say("dur", Finding("dur", "bağlantı", ""))
    count = len(drone.sticks)
    wait_until(lambda: HOLD in drone.sticks[count:])
    after = [yaw for *_, yaw in drone.sticks[count:]]
    assert after.index(0.0) <= 2  # en çok yoldaki iki komut
    pilot.stop()


def test_go_faces_each_waypoint_then_flies_to_it() -> None:
    station = FakeStation()
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    for sticks in pilot._go([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0)]):
        drone.stick(*sticks)
    assert math.dist((drone.east, drone.north), (1.0, 1.0)) <= autopilot.ARRIVE_M
    assert max(drone.forwards) == autopilot.CRUISE_MPS  # sabit seyir hızı
    assert ("gimbal", {"pitch": autopilot.TRAVEL_PITCH}) in drone.commands
    first_move = next(k for k, forward in enumerate(drone.forwards) if forward > 0)
    assert first_move >= 5  # önce yerinde dönüş: doğuya 90°, adımda 8°; yöne 15°'den yakınken ilerlenir
    assert 0.0 in drone.forwards[first_move:]  # ikinci yol noktasında yeniden yerinde dönüş


def test_go_does_not_turn_back_to_a_waypoint_it_passed() -> None:
    """Yer geç düzelir: drone yol noktasını 0,4 m geçip 0,2 m yanına kaymış bulunur. Noktaya dönmeden sonraki parçaya
    geçer; burnu yol çizgisinden en çok biraz sapar (ikinci gerçek uçuşta bir noktanın çevresinde dönmüştü)."""
    station = FakeStation()
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    jumped = False
    for sticks in pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 3.0, 0.0)]):
        drone.stick(*sticks)
        if not jumped and drone.north > 0.6:
            drone.north, drone.east, jumped = 1.4, 0.2, True
    assert jumped
    assert drone.north == pytest.approx(3.0, abs=autopilot.ARRIVE_M + 0.01)
    assert abs(drone.east) < 0.1  # çizgiye geri süzüldü
    assert max(abs(yaw) for yaw in drone.yaws) < 45.0  # hiç geri dönmedi


def outcome(steps: Iterator[tuple[float, float, float, float]], drone: FakeDrone) -> Any:
    """Üretecin çubuklarını drone'a yollar, sonucunu döndürür."""
    while True:
        try:
            drone.stick(*next(steps))
        except StopIteration as end:
            return end.value


def test_go_takes_the_height_of_each_leg_before_flying_it() -> None:
    """Planlayıcı her yol parçasının yüksekliğini de söyler: drone durduğu yerde çıkar ya da iner, sonra gider. Fark,
    planın anındaki yüksekliğe (ilk nokta) göredir: haritanın dikey kayması drone'u kaydırmaz."""
    station = FakeStation()
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._base, line = 0.0, []
    for sticks in pilot._go([(0.0, 0.0, 0.3), (0.0, 1.0, 0.9), (0.0, 2.0, 0.9), (0.0, 2.0, 0.5)]):
        drone.stick(*sticks)
        line.append((drone.north, drone.up))
        assert sticks[0] == 0.0 or sticks[2] == 0.0
        assert abs(sticks[2]) <= autopilot.LEVEL_MPS
    assert all(up == pytest.approx(0.6, abs=autopilot.LEVEL_TOL_M) for north, up in line if 0.0 < north < 1.8)
    assert line[-1] == pytest.approx((2.0, 0.2), abs=autopilot.ARRIVE_M)
    assert pilot._base == pytest.approx(0.2)


def test_a_height_it_cannot_reach_ends_the_leg(quick: None) -> None:
    """Drone istenen yüksekliğe çıkamıyorsa yol bırakılır, bulunduğu yükseklik tutulur. Altimetre yoksa yükseklik
    ölçülemez, hiç değiştirilmez."""
    drone = FakeDrone()  # dikey çubuğa uymuyor
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, altitude=0.0)
    pilot = Autopilot(FakeStation(position=(0.0, 0.0, 0.0)), FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._base = 0.0
    assert outcome(pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.1)]), drone) is False
    assert max(up for _, _, up, _ in drone.sticks) > 0.0
    assert pilot._base == 0.0
    drone.last_telemetry, sent = replace(drone.last_telemetry, altitude=None), len(drone.sticks)
    assert outcome(pilot._shift(0.5), drone) is False
    assert len(drone.sticks) == sent


def test_danger_stops_a_climb_where_it_is(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Yükselirken "dur" gelirse (üstte avize) drone istenen yüksekliğe değil, bulunduğu yüksekliğe tutunur; tehlike
    kalkınca sürer. Emniyet alçalmaya izin vermiyorsa inmez."""
    station = FakeStation()
    drone, watch = MovingDrone(station), FakeWatch()
    pilot = Autopilot(station, watch, drone, period_s=0.01)  # type: ignore[arg-type]
    monkeypatch.setattr(pilot, "_mission", lambda plan: itertools.chain([HOLD], pilot._shift(2.0)))
    pilot.start()
    wait_until(lambda: drone.up > 0.5)
    watch.say("dur", Finding("dur", "engel", ""))
    time.sleep(0.1)
    height = drone.up
    time.sleep(0.2)
    assert height < 1.5
    assert drone.up == pytest.approx(height, abs=0.1)
    watch.say("tamam")
    wait_until(pilot.done.is_set)
    assert drone.up == pytest.approx(2.0, abs=0.1)
    down = Autopilot(station, watch, drone, period_s=0.01)  # type: ignore[arg-type]
    monkeypatch.setattr(down, "_mission", lambda plan: itertools.chain([HOLD], down._shift(-0.1)))
    watch.latest = (None, replace(watch.latest[1], descend=False), [])
    down.start()
    wait_until(down.done.is_set)
    assert drone.up == pytest.approx(2.0, abs=0.1)


def test_go_slows_down_then_waits_for_the_map() -> None:
    """Harita geride kaldıkça yavaşlar; iki kare daha birikince durur, yetişince sürer."""
    station = FakeStation(queue=autopilot.QUEUE_MAX + 1)
    assert Autopilot(station, FakeWatch(), FakeDrone())._pace() == 0.5  # type: ignore[arg-type]
    station.queue = autopilot.QUEUE_MAX + 2
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    go = pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])  # kuzeye: zaten o yöne bakıyor
    for _ in range(5):
        drone.stick(*next(go))
    assert (drone.east, drone.north) == (0.0, 0.0)
    station.queue = 0
    for sticks in go:
        drone.stick(*sticks)
    assert math.dist((drone.east, drone.north), (0.0, 1.0)) <= autopilot.ARRIVE_M


def test_go_does_not_fly_on_a_doubtful_place(quick: None) -> None:
    """Son bakışın yeri tutmadıysa (şüpheli) drone gitmez: durup aynı yere yeniden bakar, yer bulununca sürer.
    DOUBTS bakışta da bulunmazsa yol bırakılır (şatoda yeri 2,9 m yanlış sanılan drone duvarın dibine gitmişti)."""
    station = FakeStation(verdict="şüpheli", doubts=2)
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    go = pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    for sticks in go:
        if station.verdict == "şüpheli":
            assert sticks == HOLD
        drone.stick(*sticks)
    assert station.requests == 2
    assert math.dist((drone.east, drone.north), (0.0, 1.0)) <= autopilot.ARRIVE_M
    lost = FakeStation(verdict="şüpheli", doubts=99)
    pilot = Autopilot(lost, FakeWatch(), MovingDrone(lost))  # type: ignore[arg-type]
    go = pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    arrived = None
    while arrived is None:
        try:
            assert next(go)[0] == 0.0
        except StopIteration as end:
            arrived = end.value
    assert arrived is False
    assert lost.requests == autopilot.DOUBTS


def test_detail_tour_looks_down_and_ahead_until_nothing_is_missing(
    quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Yüzey turu: her eksiğe iki eğimle (aşağı, düz) bakılır; DETAIL_LOOKS kez bakılan hücre planlayıcıya "denendi"
    diye gider; yolu kapalı bakış noktası bir daha istenmez; eksik kalmayınca tur biter. Zemin bilinmiyorsa tur yok."""
    station = FakeStation(position=(0.0, 0.0, 0.0))
    station.link = drone = MovingDrone(station)
    look = planner.Look((0.0, 0.0, 0.0), 90.0, 0.0, 1.0, 0.0, [(0.0, 0.0, 0.0)], 1)
    asked: list[tuple[float, set[planner.Cell], tuple[planner.Point, ...]]] = []

    def next_detail(queries, here, home, floor, heading, remaining, tried, refused):
        asked.append((floor, set(tried), refused))
        return (look, {(1, 2)}) if len(asked) < 4 else None

    monkeypatch.setattr(planner, "next_detail", next_detail)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]

    def tour() -> None:
        for sticks in pilot._detail(time.monotonic() + 600.0, (0.0, 0.0, 0.0), []):
            drone.stick(*sticks)

    tour()
    assert asked == []  # ToF yok: zemin bilinmiyor
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, tof=1.2)
    pilot._climb(drone.last_telemetry, descend=True)
    blocked = iter([False])
    go = pilot._go
    monkeypatch.setattr(pilot, "_go", lambda path: go(path) if next(blocked, True) else closed())

    def closed() -> Iterator[tuple[float, float, float, float]]:
        yield HOLD
        return False

    tour()
    assert [floor for floor, _, _ in asked] == pytest.approx([-1.2] * 4)
    assert [tried for _, tried, _ in asked] == [set(), set(), set(), {(1, 2)}]
    assert asked[1][2] == ((0.0, 0.0),)  # yolu kapanan nokta
    pitches = [args["pitch"] for name, args in drone.commands if name == "gimbal"]
    assert [p for p in pitches if p != autopilot.TRAVEL_PITCH] == [autopilot.DETAIL_PITCH, 0.0] * 2
    assert pilot.details == 2


def test_scan_stops_when_it_is_time_to_return(quick: None) -> None:
    """Keşifte taramanın ortasında kalan süre başlangıca dönüşe yetmiyorsa tarama kesilir (planlayıcı sonra dönüşe
    geçer): başlangıç 10 m uzakta, dönüş 1,5 × 10 ÷ 0,2 + 30 = 105 s, kalan 60 s."""
    drone = FakeDrone()
    station = FakeStation(position=(10.0, 0.0, 0.0), link=drone)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._home = (0.0, 0.0, 0.0)
    pilot._deadline = time.monotonic() + 60.0
    assert pilot._overdue()
    assert list(pilot._scan(views(0.0))) == []
    assert pilot.views_done == 0
    pilot._deadline = time.monotonic() + 120.0  # 105 s'ye yetiyor
    assert not pilot._overdue()


def test_restarted_exploration_looks_only_where_the_map_is_empty(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keşfin ilk taramasında haritada görülmüş yere bakan bakış atlanır; çoğu yapılan turda sondaki, turu kapatan bakış
    yine yapılır. Pilotun istediği taramada hiçbir bakış atlanmaz."""
    drone = FakeDrone()
    station = FakeStation(position=(0.0, 0.0, 0.0), link=drone)
    looked: set[tuple[float, float]] = set()

    def unseen(state: Any, here: Any, heading: float, pitch: float) -> float:
        new = heading < 100.0 and (heading, pitch) not in looked
        looked.add((heading, pitch))
        return float(new)

    monkeypatch.setattr(planner, "unseen", unseen)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]

    def scan(skip: bool) -> tuple[bool, int]:
        go = pilot._scan(views(0.0), skip)
        while True:
            try:
                drone.stick(*next(go))
            except StopIteration as end:
                return end.value, pilot.views_done

    assert scan(skip=True) == (True, 10)  # 0°, 45°, 90°: üçer bakış ve turu kapatan; gerisi biliniyor
    assert scan(skip=True) == (False, 0)  # hepsi biliniyor: hiç bakılmaz, çevreye bakılmış sayılmaz
    assert scan(skip=False) == (True, 25)


def test_a_big_tilt_stops_halfway(quick: None) -> None:
    """Eğim 45°'den çok değişince zincir kopar: gimbal yarı yolda durur, oradan da kare alınır (şatoda +20° bakıştan
    doğrudan −35°'ye inen kamera zinciri koparmıştı, 2026-12-20)."""
    drone = FakeDrone()
    station = FakeStation(link=drone)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    for pitch in (20.0, -35.0):
        for sticks in pilot._aim(pitch):
            drone.stick(*sticks)
    assert [args["pitch"] for _, args in drone.commands] == [20.0, -7.5, -35.0]
    assert station.requests == 1


def test_outdoors_it_does_not_look_at_the_sky(quick: None) -> None:
    """GPS varsa açık alan: +20°'de yalnız gök var, zincir orada kopuyordu (bahçe, 2026-12-20). Yukarı bakış atlanır,
    "düz" bakışta ufuk görüntünün üstünde kalır."""
    drone = FakeDrone()
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, raw={"gps": [0.0, 0.0, 14.0]})
    pilot = Autopilot(FakeStation(link=drone), FakeWatch(), drone).start()  # type: ignore[arg-type]
    wait_until(pilot.done.is_set)
    assert pilot.result == "bitti"
    assert pilot.views_done == 17  # 8 yön × 2 eğim ve turu kapatan
    assert {args["pitch"] for name, args in drone.commands if name == "gimbal"} == {-35.0, -10.0}
    assert pilot._flat == -10.0


@pytest.mark.parametrize(
    ("seen", "outdoors", "drop"), [(False, True, True), (True, True, False), (False, False, False)]
)
def test_outdoors_it_goes_down_to_the_height_it_has_seen(quick: None, seen: bool, outdoors: bool, drop: bool) -> None:
    """Açık alanda yukarı bakılmaz: drone'un hemen üstü görülmedi, altı görüldü. Taramadan sonra bant kadar (0,3 m)
    alçalır; üstü biliniyorsa ya da odadaysa alçalmaz."""
    kind = autopilot.UNKNOWN + (0 if not seen else 1)
    drone = FakeDrone()
    station = FakeStation(position=(0.0, 0.0, 0.0), state=lambda points: np.full(len(points), kind), link=drone)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    pilot._base, height = 0.0, 0.0
    assert drone.last_telemetry is not None
    drone.last_telemetry = replace(drone.last_telemetry, altitude=height)
    if outdoors:
        pilot._pitches = autopilot.OUTDOOR_PITCHES
    for _ in pilot._lower():
        height = max(height - 0.02, -0.3)
        assert drone.last_telemetry is not None
        drone.last_telemetry = replace(drone.last_telemetry, altitude=height)
    assert pilot._base == (-planner.BAND_M if drop else 0.0)
    assert (height < -0.1) is drop
    assert station.requests >= int(drop)  # yeni yüksekliğin karesi
    assert drop or station.requests == 0


def held(
    surface: Callable[[float], float],
    seconds: float = 12.0,
    sink: tuple[float, float] = (0.0, 0.0),
    drift: float = 0.0,
    descend: bool = True,
) -> list[float]:
    """Otopilotun tuttuğu drone'un yüksekliği (zeminin başı 0; drone 1,4 m'de başlar), 0,1 s'de bir. surface: o anda
    altındaki yüzey; sink: drone'un kendiliğinden 0,15 m/s alçaldığı aralık, s; drift: altimetrenin kayması, m/s.
    Altimetre (0,4 m kaymış başlar) ve ToF 0,1 m'lik basamaklarla okur."""
    drone = FakeDrone()
    pilot = Autopilot(FakeStation(), FakeWatch(), drone)  # type: ignore[arg-type]
    z, rows = 1.4, []
    for k in range(round(10 * seconds)):
        t = k / 10
        assert drone.last_telemetry is not None
        sample = replace(drone.last_telemetry, altitude=round(z + 0.4 + drift * t, 1), tof=round(z - surface(t), 1))
        z += 0.1 * (pilot._climb(sample, descend) - (0.15 if sink[0] <= t < sink[1] else 0.0))
        rows.append(z)
    return rows


def test_climbs_back_when_the_drone_sinks_by_itself() -> None:
    """Masa kenarında DJI drone'u 20–50 cm alçaltıp öyle bıraktı, sahibi iki kez devraldı (2026-12-19): otopilot
    başladığı yüksekliğe geri çıkar."""
    rows = held(lambda t: 0.0, sink=(2.0, 4.0))
    assert min(rows) > 1.4 - 0.25  # tutmasaydı 0,30 aşağıda kalırdı
    assert rows[-1] == pytest.approx(1.4, abs=0.11)  # altimetrenin basamağı


def test_the_height_above_the_ground_is_kept() -> None:
    """Yokuşta drone zeminle birlikte çıkar ve iner; altına giren masa ve önündeki uçurum yüksekliğini değiştirmez;
    altimetre kaysa da (gerçek uçuşta 14 dakikada 0,4 m) yerden yüksekliği aynı kalır. Emniyet izin vermezse inmez."""
    up = held(lambda t: min(0.02 * t, 1.0), seconds=70.0)  # 0,2 m/s'le %10 yokuş
    assert up[-1] == pytest.approx(2.4, abs=0.15)
    down = held(lambda t: -min(0.02 * t, 1.0), seconds=70.0)
    assert down[-1] == pytest.approx(0.4, abs=0.15)
    assert min(held(lambda t: -min(0.02 * t, 1.0), seconds=70.0, descend=False)) > 1.35
    table = held(lambda t: 0.75 if 4.0 <= t < 9.0 else 0.0)
    assert max(abs(z - 1.4) for z in table) < 0.1
    cliff = held(lambda t: -2.0 if t > 4.0 else 0.0)
    assert max(abs(z - 1.4) for z in cliff) < 0.1
    drifted = held(lambda t: 0.0, seconds=840.0, drift=0.4 / 840.0)
    assert max(abs(z - 1.4) for z in drifted) < 0.15


def test_crossing_a_table_keeps_the_height() -> None:
    """Planlayıcı artık masanın üstünden geçiyor (sahibinin gözlemi, 2026-12-20). ToF'un izi kenarı 2 s'de geçer
    (yüzey yavaşça yükselir, yokuş gibi), öbür kenarda DJI drone'u kendiliğinden 0,3 m alçaltır: drone yine başladığı
    yükseklikte kalır, masanın üstünden geçerken aradaki boşluk 0,6 m'den az olmaz."""

    def table(t: float) -> float:  # 3–5 s'de yükselen kenar, 5 s masa, 10–12 s'de inen kenar
        return 0.75 * min(max(t - 3.0, 0.0), 2.0, max(12.0 - t, 0.0)) / 2.0

    rows = held(table, seconds=25.0, sink=(10.0, 12.0))
    assert min(rows) > 1.4 - 0.2
    assert max(rows) < 1.4 + 0.2
    assert min(z - table(k / 10) for k, z in enumerate(rows) if table(k / 10) > 0.7) > 0.6
    assert rows[-1] == pytest.approx(1.4, abs=0.11)


def test_brave_only_drafts_the_map(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Brave en uzağa götüren açıklığı seçer (planner.next_far, dar pay); yüzey turu yapmadan başlangıca döner."""
    drone = FakeDrone()
    station = FakeStation(position=(0.0, 0.0, 0.0), link=drone)
    asked: list[planner.Margins] = []
    look = planner.Look((0.0, 0.0, 0.0), 0.0, 0.0, 5.0, 1.0, [(0.0, 0.0, 0.0)], 1)
    looks = [look, None]
    grid = SimpleNamespace(cell_of=lambda point: (0, 0))
    monkeypatch.setattr(planner, "survey", lambda *args, margins, **more: asked.append(margins) or grid)
    monkeypatch.setattr(planner, "visible", lambda *args: set())
    monkeypatch.setattr(planner, "unseen", lambda *args: 0.0)
    monkeypatch.setattr(planner, "next_far", lambda *args, **more: looks.pop(0))
    monkeypatch.setattr(planner, "route", lambda grid, here, goal, shut: [(*here, 0.0)])
    pilot = Autopilot(station, FakeWatch(), drone, duration_s=300.0, mode=autopilot.BRAVE)  # type: ignore[arg-type]
    monkeypatch.setattr(pilot, "_detail", lambda *args: pytest.fail("brave'de yüzey turu yok"))
    for sticks in pilot._explore(views(0.0), 300.0):
        drone.stick(*sticks)
    assert set(asked) == {planner.BOLD}
    assert pilot.stops == 2
    assert pilot._outcome == "bitti: başlangıca dönüldü"


@pytest.mark.parametrize(
    ("launched", "height", "steps"),
    [(True, 0.6, ["tarama", 0.6, "tarama"]), (True, 1.1, ["tarama"]), (False, 0.6, ["tarama"])],
)
def test_a_low_takeoff_is_finished_after_the_first_scan(
    quick: None, monkeypatch: pytest.MonkeyPatch, launched: bool, height: float, steps: list[Any]
) -> None:
    """DJI drone'u 0,6 m'de bırakırsa eşyaların arasında kalır, keşif ilk taramadan sonra yer bulamayıp bitiyordu (ICL,
    2026-12-23). Tarama yine kalktığı yükseklikten; sonra 1,2 m'ye çıkıp bir kez daha bakar. Pilot kaldırdıysa
    çıkmaz: üstünün açık olduğu ona sorulmadı."""
    drone, watch = FakeDrone(), FakeWatch()
    station = FakeStation(position=(0.0, 0.0, 0.0), link=drone)
    pilot = Autopilot(station, watch, drone, duration_s=300.0, mode=autopilot.CURIOUS)  # type: ignore[arg-type]
    done: list[Any] = []

    def step(name: Any) -> Iterator[tuple[float, float, float, float]]:
        done.append(name)
        return iter(())

    grid = SimpleNamespace(cell_of=lambda point: (0, 0))
    monkeypatch.setattr(planner, "survey", lambda *args, **more: grid)
    monkeypatch.setattr(planner, "next_look", lambda *args, **more: None)
    monkeypatch.setattr(planner, "route", lambda grid, here, goal, shut: [(*here, 0.0)])
    monkeypatch.setattr(pilot, "_scan", lambda plan, skip: step("tarama"))
    monkeypatch.setattr(pilot, "_shift", lambda change: step(round(change, 2)))
    monkeypatch.setattr(pilot, "_detail", lambda *args: iter(()))
    pilot.memory.launched, pilot._base, pilot._ground = launched, 3.0 + height, 3.0
    for sticks in pilot._explore(views(0.0), 300.0):
        drone.stick(*sticks)
    assert done == steps


def test_the_way_home_is_planned_again_when_it_is_blocked(quick: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dönerken yol kapanınca drone orada bitirmez (köyde başlangıca 10 m kala bitirmişti, 2026-12-20): kapanan yeri
    atlayan yeni bir yol ister."""
    station = FakeStation(gap=lambda point: math.hypot(point[0], point[1] - 1.5))  # yolun ortasında direk
    drone = MovingDrone(station)
    station.link = drone
    asked: list[list[planner.Point]] = []

    def route(grid: Any, here: planner.Point, goal: planner.Point, shut: list[planner.Point]) -> list[planner.Place]:
        asked.append(list(shut))
        points = [here, (1.0, 1.5), goal] if shut else [here, goal]
        return [(*point, 0.0) for point in points]

    monkeypatch.setattr(planner, "survey", lambda *args, **more: SimpleNamespace(cell_of=lambda point: (0, 0)))
    monkeypatch.setattr(planner, "visible", lambda *args: set())
    monkeypatch.setattr(planner, "unseen", lambda *args: 0.0)
    monkeypatch.setattr(planner, "next_far", lambda *args, **more: None)
    monkeypatch.setattr(planner, "route", route)
    pilot = Autopilot(station, FakeWatch(), drone, duration_s=300.0, mode=autopilot.BRAVE)  # type: ignore[arg-type]
    pilot.memory.home = (0.0, 3.0, 0.0)
    for sticks in pilot._explore(views(0.0), 300.0):
        drone.stick(*sticks)
    assert len(asked) == 2
    assert asked[0] == []
    assert math.dist(asked[1][0], (0.0, 1.5)) < 0.5  # direğin önü
    assert pilot._outcome == "bitti: başlangıca dönüldü"


def test_go_turns_back_before_a_blocked_road(quick: None) -> None:
    """Yoldaki engel otopilotu hiç gitmeden durdurur ve yeniden planlatır (ilk gerçek uçuşta giderken "dur" gelip
    durunca kalkıyor, drone engele dur-kalk yaklaşıyordu). Engelin dibinden uzaklaşmak serbest."""
    station = FakeStation(gap=lambda point: abs(0.5 - point[1]))  # duvar 0,5 m kuzeyde
    drone = MovingDrone(station)
    pilot = Autopilot(station, FakeWatch(), drone)  # type: ignore[arg-type]
    station.link = drone  # taze bakışın karesi hemen alınır
    go = pilot._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    arrived = None
    while arrived is None:
        try:
            drone.stick(*next(go))
        except StopIteration as end:
            arrived = end.value
    assert arrived is False
    assert drone.north == 0.0
    assert station.requests == 1  # vazgeçmeden önce o yöne bir kez taze baktı
    station.position = (0.0, 0.2, 0.0)  # duvara 0,3 m
    assert pilot._blocked((0.0, 0.2, 0.0), (0.0, 1.0))
    assert not pilot._blocked((0.0, 0.2, 0.0), (0.0, -1.0))


def test_almost_there_counts_as_arrived_when_the_rest_is_blocked(quick: None) -> None:
    """Brave bilinmeyenin dibine gider; son 30 cm'si kapalı çıkıyordu (Replica, 2026-12-20). Bakılacak yer zaten önünde:
    varılmış sayılır, yol reddedilmez."""
    station = FakeStation(gap=lambda point: abs(1.3 - point[1]))  # yol 1 m, duvar 1,3 m kuzeyde
    drone = MovingDrone(station)
    station.link = drone
    go = Autopilot(station, FakeWatch(), drone)._go([(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])  # type: ignore[arg-type]
    arrived = None
    while arrived is None:
        try:
            drone.stick(*next(go))
        except StopIteration as end:
            arrived = end.value
    assert arrived is True
    assert 1.0 - autopilot.END_M <= drone.north < 1.0


def test_retreats_the_way_it_came_when_stopped_by_an_obstacle(quick: None) -> None:
    """Engel yüzünden "dur": burnunu çevirmeden, geçtiği yoldan yavaşça geri çekilir; tehlike kalkınca durur."""
    station = FakeStation()
    drone, watch = MovingDrone(station), FakeWatch()
    pilot = Autopilot(station, watch, drone)  # type: ignore[arg-type]
    for k in range(8):  # kuzeye 0,7 m gitmiş
        station.position = (0.0, 0.1 * k, 0.0)
        pilot._remember()
    drone.north = 0.7
    for sticks in itertools.islice(pilot._retreat(), 40):
        drone.stick(*sticks)
    moves = [sticks for sticks in drone.sticks if sticks != HOLD]
    assert moves
    assert all(
        forward == pytest.approx(-autopilot.RETREAT_MPS) and turn == 0.0 and abs(right) < 1e-9
        for forward, right, _, turn in moves
    )
    assert drone.north <= 2 * autopilot.TRAIL_M + 1e-6  # yolun başına döndü


def test_planning_does_not_stop_the_sticks() -> None:
    """Uzun hesap ayrı iş parçacığında: bu sırada üreteç durma komutu verir, sonunda hesabın sonucunu döndürür."""
    steps: list[tuple[float, float, float, float]] = []

    def run() -> Any:
        think = autopilot._think(lambda: time.sleep(0.05) or "yol")  # type: ignore[func-returns-value]
        while True:
            try:
                steps.append(next(think))
            except StopIteration as end:
                return end.value

    assert run() == "yol"
    assert set(steps) == {HOLD}
