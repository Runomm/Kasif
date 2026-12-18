"""Klavyeyle uçuş (kasif.manual): tuşlar → sanal çubuk; ilk tuşta sanal çubuk, bırakınca sıfır; DUR; kumandanın
devralması; donan pencere; eski telemetri; otopilotu bırakma; gimbal, kalkış ve iniş; günlük. Sahte köprü ve sahte
otopilotla."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from kasif import manual, protocol
from kasif.autopilot import HOLD, SPEED_MPS, TURN_DPS

NOW_MS = 10_000.0


class FakeLink:
    """Köprünün yerine: komutları ve çubukları sırayla kaydeder; komutlara (ack_s sonra) yanıt verir."""

    def __init__(self, ok: bool = True, ack_s: float = 0.0) -> None:
        self.ok, self.ack_s = ok, ack_s
        self.sent: list[tuple[str, Any]] = []  # ("cmd", ad) ya da ("stick", çubuk)
        self.acks: dict[int, dict[str, Any]] = {}
        self.last_telemetry: protocol.Telemetry | None = telemetry()
        self._number = 0
        self._lock = threading.Lock()

    def command(self, name: str, args: dict[str, Any]) -> int:
        with self._lock:
            self._number += 1
            number = self._number
            self.sent.append(("cmd", name))
        answer = {"ok": self.ok, "err": None if self.ok else "olmadı"}
        if self.ack_s:
            threading.Timer(self.ack_s, lambda: self.acks.__setitem__(number, answer)).start()
        else:
            self.acks[number] = answer
        return number

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool:
        with self._lock:
            self.sent.append(("stick", (forward, right, up, yaw_rate)))
        return True

    def commands(self) -> list[str]:
        with self._lock:
            return [value for kind, value in self.sent if kind == "cmd"]

    def sticks(self) -> list[tuple[float, float, float, float]]:
        with self._lock:
            return [value for kind, value in self.sent if kind == "stick"]


class FakePilot:
    def __init__(self, flying: bool = False) -> None:
        self.flying = flying
        self.stops = 0

    def stop(self) -> str:
        self.flying = False
        self.stops += 1
        return "Otopilot bırakıldı."


def telemetry(**fields: Any) -> protocol.Telemetry:
    message = {"type": "telem", "t": NOW_MS, "gimbal": [0.0, -30.0, 0.0], "rc": [0.0, 0.0, 0.0, 0.0]} | fields
    return protocol.telemetry(message)


def wait_for(condition: Callable[[], bool], timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "beklenen olmadı"
        time.sleep(0.005)


@pytest.fixture
def make(tmp_path: Path) -> Any:
    made: list[manual.Manual] = []

    def build(link: FakeLink, pilot: FakePilot | None = None, clock: Callable[[], float] = time.monotonic) -> Any:
        hand = manual.Manual(link, pilot, lambda: NOW_MS, tmp_path / "elle.jsonl", period_s=0.01, clock=clock)
        made.append(hand.start())
        return hand

    yield build
    for hand in made:
        hand.close()


def test_sticks_follow_mode_2_and_opposite_keys_cancel() -> None:
    assert manual.sticks({"Up"}) == (SPEED_MPS, 0.0, 0.0, 0.0)
    assert manual.sticks({"Left", "w", "d"}) == (0.0, -SPEED_MPS, manual.CLIMB_MPS, TURN_DPS)
    assert manual.sticks({"Up", "Down", "a"}) == (0.0, 0.0, 0.0, -TURN_DPS)
    assert manual.sticks(set()) == HOLD
    assert manual.key_name("W") == "w"
    assert manual.key_name("Up") == "Up"


def test_first_key_enables_the_virtual_stick_and_release_holds(make: Any) -> None:
    link = FakeLink()
    hand = make(link)
    hand.press("Up")
    hand.press("q")  # uçuş tuşu değil: yok sayılır
    wait_for(lambda: (SPEED_MPS, 0.0, 0.0, 0.0) in link.sticks())
    assert link.commands() == ["vs_enable"]
    assert hand.holding
    hand.release("Up")
    count = len(link.sticks())
    wait_for(lambda: len(link.sticks()) > count + 2)
    assert link.sticks()[-1] == HOLD  # bırakınca havada durur, sanal çubuk açık kalır
    assert link.commands() == ["vs_enable"]


def test_space_stops_everything_at_once(make: Any) -> None:
    link, pilot = FakeLink(), FakePilot(flying=True)
    hand = make(link, pilot)
    said = hand.stop()
    assert said.startswith("DUR")
    assert link.sent[:2] == [("stick", HOLD), ("cmd", "vs_disable")]  # beklemeden
    wait_for(lambda: pilot.stops == 1)
    assert not hand.holding


def test_remote_stick_takes_over_from_the_keyboard(make: Any) -> None:
    link = FakeLink()
    hand = make(link)
    hand.press("w")
    wait_for(lambda: hand.holding)
    link.last_telemetry = telemetry(rc=[0.0, 0.4, 0.0, 0.0])  # pilot kumandanın çubuğunu itti
    wait_for(lambda: not hand.holding)
    assert link.commands()[-1] == "vs_disable"
    assert hand.said.startswith("Kumanda devraldı")
    count = len(link.sent)
    time.sleep(0.1)
    assert len(link.sent) == count  # kumanda itiliyken klavye bir şey yollamaz


def test_a_frozen_window_releases_the_keys(make: Any) -> None:
    now = [0.0]
    link = FakeLink()
    hand = make(link, clock=lambda: now[0])
    hand.press("Up")
    wait_for(lambda: (SPEED_MPS, 0.0, 0.0, 0.0) in link.sticks())
    now[0] = manual.BEAT_S + 0.1  # pencere yenilenmiyor (beat gelmedi)
    count = len(link.sticks())
    wait_for(lambda: len(link.sticks()) > count + 2)
    assert link.sticks()[-1] == HOLD
    hand.beat()  # pencere yeniden yaşıyor: tuş hâlâ basılı
    wait_for(lambda: link.sticks()[-1] == (SPEED_MPS, 0.0, 0.0, 0.0))


def test_lost_focus_forgets_the_keys(make: Any) -> None:
    link = FakeLink()
    hand = make(link)
    hand.press("Right")
    wait_for(lambda: (0.0, SPEED_MPS, 0.0, 0.0) in link.sticks())
    hand.clear()
    wait_for(lambda: link.sticks()[-1] == HOLD)


def test_stale_telemetry_holds_the_drone(make: Any) -> None:
    link = FakeLink()
    link.last_telemetry = telemetry(t=NOW_MS - 2000.0)
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: hand.said.startswith("Telemetri"))
    assert set(link.sticks()) == {HOLD}


def test_a_flight_key_releases_the_autopilot(make: Any) -> None:
    link, pilot = FakeLink(), FakePilot(flying=True)
    hand = make(link, pilot)
    time.sleep(0.05)
    assert link.sent == []  # otopilot uçarken ve tuş yokken klavye çubuğa karışmaz
    hand.press("a")
    wait_for(lambda: (0.0, 0.0, 0.0, -TURN_DPS) in link.sticks())
    assert pilot.stops == 1
    assert hand.said == "Otopilot bırakıldı: klavye devraldı."


def test_gimbal_steps_from_the_telemetry_and_stays_in_range(make: Any) -> None:
    link, pilot = FakeLink(), FakePilot(flying=True)
    hand = make(link, pilot)
    hand.gimbal(manual.GIMBAL_STEP_DEG)
    wait_for(lambda: hand.said == "Gimbal -20°.")  # ileti komuttan sonra yazılır
    assert link.commands() == ["gimbal"]
    assert pilot.stops == 1  # gimbal pilotun elidir: otopilot bırakır
    for _ in range(6):
        hand.gimbal(manual.GIMBAL_STEP_DEG)
    wait_for(lambda: hand.said == "Gimbal 20°.", timeout=10.0)  # basışlar sırayla, 1 s arayla


def test_quick_gimbal_presses_are_spaced_out(make: Any) -> None:
    """Art arda basışlar sıraya girer: gimbal komutları en az GIMBAL_GAP_S arayla (gimbal 30°/s'yi aşmasın)."""
    now = [0.0]
    link = FakeLink()
    hand = make(link, clock=lambda: now[0])
    for _ in range(3):
        hand.gimbal(-manual.GIMBAL_STEP_DEG)
    wait_for(lambda: link.commands() == ["gimbal"])
    time.sleep(0.1)
    assert link.commands() == ["gimbal"]  # ikincisi sırada bekliyor
    now[0] += manual.GIMBAL_GAP_S
    hand.beat()
    wait_for(lambda: link.commands() == ["gimbal", "gimbal"])
    hand.stop()  # DUR sırayı siler
    now[0] += manual.GIMBAL_GAP_S
    time.sleep(0.1)
    assert link.commands() == ["gimbal", "gimbal", "vs_disable"]


def test_takeoff_and_landing_with_confirmation(make: Any) -> None:
    link = FakeLink()
    hand = make(link)
    hand.takeoff()
    wait_for(lambda: link.commands() == ["takeoff"])
    hand.land()
    wait_for(lambda: link.commands() == ["takeoff", "land"])
    link.last_telemetry = telemetry(land_confirm=True)  # drone yere yakın, onay istiyor
    hand.land()
    wait_for(lambda: hand.said == "İniş onaylandı.")  # ileti komuttan sonra yazılır
    assert link.commands()[-1] == "land_confirm"


def test_refused_command_is_told(make: Any) -> None:
    link = FakeLink(ok=False)
    hand = make(link)
    hand.takeoff()
    wait_for(lambda: hand.said == "takeoff olmadı: olmadı")


def test_stop_during_enabling_wins(make: Any) -> None:
    """Sanal çubuk açılırken DUR gelirse açılan çubuk kapatılır, hareket yollanmaz."""
    link = FakeLink(ack_s=0.3)
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: link.commands() == ["vs_enable"])
    hand.stop()
    time.sleep(0.5)
    assert link.commands() == ["vs_enable", "vs_disable", "vs_disable"]
    assert (SPEED_MPS, 0.0, 0.0, 0.0) not in link.sticks()
    assert not hand.holding


def test_close_releases_and_the_journal_tells_the_story(make: Any, tmp_path: Path) -> None:
    link = FakeLink()
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: hand.holding)
    hand.close()
    assert link.sent[-2:] == [("stick", HOLD), ("cmd", "vs_disable")]
    events = [json.loads(line)["event"] for line in (tmp_path / "elle.jsonl").read_text(encoding="utf-8").splitlines()]
    assert events == ["sanal çubuk açıldı"]
    assert hand.summary().startswith("Klavye: serbest")
