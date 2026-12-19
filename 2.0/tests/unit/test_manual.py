"""Klavyeyle uçuş (kasif.manual): tuşlar → sanal çubuk; ilk tuşta sanal çubuk, bırakınca sıfır; DUR; kumandanın
devralması; DJI'ın sanal çubuğu kapatması; donan pencere; eski telemetri; otopilotu bırakma; gimbal, kalkış, iniş ve
GPS'siz kalkış izni; DJI'ın kalkışı reddetmesi; günlük. Sahte köprü ve sahte otopilotla."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from kasif import autopilot, manual, protocol
from kasif.autopilot import DROP_GRACE_S, HOLD, TURN_DPS
from kasif.manual import SPEED_MPS

NOW_MS = 10_000.0


class FakeLink:
    """Köprünün yerine: komutları ve çubukları sırayla kaydeder; komutlara (ack_s sonra) yanıt verir."""

    def __init__(self, ok: bool = True, ack_s: float = 0.0) -> None:
        self.ok, self.ack_s = ok, ack_s
        self.sent: list[tuple[str, Any]] = []  # ("cmd", ad) ya da ("stick", çubuk)
        self.acks: dict[int, dict[str, Any]] = {}
        self.last_telemetry: protocol.Telemetry | None = telemetry()
        self.refusal: tuple[float, str] | None = None
        self.args: list[dict[str, Any]] = []  # komutların argümanları, sırayla
        self.error: str = "olmadı"
        self._number = 0
        self._lock = threading.Lock()

    def command(self, name: str, args: dict[str, Any]) -> int:
        with self._lock:
            self._number += 1
            number = self._number
            self.sent.append(("cmd", name))
            self.args.append(args)
        answer = {"ok": self.ok, "err": None if self.ok else self.error}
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


def test_without_the_remote_sticks_the_keyboard_does_not_drive(make: Any) -> None:
    """Kumandanın çubukları telemetride yoksa pilotun devralması görülmez: sanal çubuk açılmaz. Gelince açılır."""
    link = FakeLink()
    link.last_telemetry = telemetry(rc=None)
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: autopilot.BLIND in hand.said)
    assert link.commands() == []
    link.last_telemetry = telemetry()
    wait_for(lambda: hand.holding)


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


def test_a_key_held_under_the_remote_does_not_take_the_drone_back(make: Any) -> None:
    """Kumandanın çubuğu itiliyken basılan (ya da basılı kalan) tuş unutulur: çubuk ortalanınca klavye kendiliğinden
    devralmaz, tuşa yeniden basılır."""
    link = FakeLink()
    hand = make(link)
    link.last_telemetry = telemetry(rc=[0.0, 0.0, 0.0, -0.5])
    hand.press("Up")
    wait_for(lambda: hand.said.startswith("Kumandanın çubuğu itili"))
    link.last_telemetry = telemetry()  # çubuk ortada
    time.sleep(0.05)
    assert link.sent == []
    hand.press("Up")
    wait_for(lambda: hand.holding)


def test_dji_closing_the_virtual_stick_releases_the_keyboard(make: Any) -> None:
    """Pilot kumandada Duraklat'a basar (DJI sanal çubuğu kapatır; telemetride vs.on: false): klavye bırakır, yeniden
    basınca yeniden açar. Açılışın hemen ardından gelen eski örneğe aldanmaz."""
    now = [0.0]
    link = FakeLink()
    hand = make(link, clock=lambda: now[0])
    link.last_telemetry = telemetry(vs={"on": False})  # komuttan önce yola çıkmış örnek
    hand.press("Up")
    wait_for(lambda: (SPEED_MPS, 0.0, 0.0, 0.0) in link.sticks())
    assert hand.holding
    link.last_telemetry = telemetry(vs={"on": True})
    now[0] = DROP_GRACE_S + 0.1
    hand.beat()
    time.sleep(0.05)
    assert hand.holding
    link.last_telemetry = telemetry(vs={"on": False})
    wait_for(lambda: not hand.holding)
    assert hand.said.startswith("DJI sanal çubuğu kapattı")
    count = len(link.sticks())
    time.sleep(0.05)
    assert len(link.sticks()) == count  # basılı tuş unutuldu: kendiliğinden yeniden açmaz
    link.last_telemetry = telemetry(vs={"on": True})
    hand.press("Up")
    wait_for(lambda: hand.holding)
    assert link.commands() == ["vs_enable", "vs_enable"]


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


def test_gimbal_follows_the_telemetry_after_a_pause(make: Any) -> None:
    """Son basıştan sonra gimbali başkası çevirdiyse (kumandanın tekerleği, otopilot) yeni basış oradan sürer, eski
    hedefe sıçramaz."""
    now = [0.0]
    link = FakeLink()
    hand = make(link, clock=lambda: now[0])
    hand.gimbal(-manual.GIMBAL_STEP_DEG)  # -30 → -40
    wait_for(lambda: hand.said == "Gimbal -40°.")
    link.last_telemetry = telemetry(gimbal=[0.0, -70.0, 0.0])
    now[0] += manual.GIMBAL_FRESH_S + 0.1
    hand.gimbal(-manual.GIMBAL_STEP_DEG)
    wait_for(lambda: hand.said == "Gimbal -80°.")


def test_landing_does_not_wait_for_queued_gimbal_presses(make: Any) -> None:
    """Sırada gimbal basışları varken iniş hemen gider; sanal çubuk açıksa önce kapanır, basılı tuşlar ve sıra
    unutulur (sıfır çubuk inişi durdurmasın)."""
    now = [0.0]
    link = FakeLink()
    hand = make(link, clock=lambda: now[0])
    hand.press("Up")
    wait_for(lambda: hand.holding)
    for _ in range(3):
        hand.gimbal(-manual.GIMBAL_STEP_DEG)
    wait_for(lambda: link.commands() == ["vs_enable", "gimbal"])
    hand.land()
    wait_for(lambda: link.commands() == ["vs_enable", "gimbal", "vs_disable", "land"])
    assert not hand.holding
    now[0] += manual.GIMBAL_GAP_S
    hand.beat()
    time.sleep(0.1)
    assert link.commands() == ["vs_enable", "gimbal", "vs_disable", "land"]  # ne gimbal ne de yeniden çubuk


def test_stop_wins_over_a_landing_still_waiting(make: Any) -> None:
    """İniş, sanal çubuğun kapanmasını beklerken DUR gelirse iniş yollanmaz."""
    link = FakeLink()
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: hand.holding)
    link.ack_s = 0.3  # köprü geç yanıtlar
    hand.land()
    wait_for(lambda: link.commands() == ["vs_enable", "vs_disable"])
    hand.stop()
    time.sleep(0.5)
    assert link.commands() == ["vs_enable", "vs_disable", "vs_disable"]


def test_landing_takes_over_from_the_autopilot(make: Any) -> None:
    link, pilot = FakeLink(), FakePilot(flying=True)
    hand = make(link, pilot)
    hand.land()
    wait_for(lambda: link.commands() == ["vs_disable", "land"])
    assert pilot.stops == 1


def test_takeoff_without_gps_is_unlocked_by_the_pilot(make: Any) -> None:
    """DJI kalkışı reddeder: neden ayrı bir olayda gelir ve pilota yapılacak şeyle söylenir (klavye kurulmadan önce
    gelmiş olsa da); U kilidi açar. Havadayken gelen motor olayı kalkış reddi sayılmaz."""
    link = FakeLink(ok=False)
    link.error = "ErrorImp{errorType='CORE', errorCode='SYSTEM_ERROR', innerCode='StartTakeoff:-7', description='null'}"
    link.refusal = (NOW_MS, "ATTITUDE_ABNORMAL")
    hand = make(link)
    wait_for(lambda: hand.said.startswith("DJI kalkışa izin vermiyor: drone eğik"))
    hand.takeoff()
    wait_for(lambda: hand.said == "Kalkış olmadı: StartTakeoff:-7.")
    link.refusal = (NOW_MS, "BACKUP_COMMUNICATE_FAIL")
    wait_for(lambda: hand.said.startswith("DJI kalkışa izin vermiyor: GPS zayıf."))
    link.ok = True
    hand.unlock()
    wait_for(lambda: hand.said.startswith("GPS'siz kalkışa izin verildi"))
    assert link.commands() == ["takeoff", "nogps_lock"]
    assert link.args[-1] == {"enabled": False}
    link.refusal = (NOW_MS, "BİLİNMEYEN_NEDEN")
    wait_for(lambda: hand.said == "DJI kalkışa izin vermiyor: BİLİNMEYEN_NEDEN")
    link.last_telemetry = telemetry(flying=True)
    link.refusal = (NOW_MS, "MOTOR_STUCK")
    time.sleep(0.05)
    assert hand.said == "DJI kalkışa izin vermiyor: BİLİNMEYEN_NEDEN"


def test_refused_virtual_stick_tells_why(make: Any) -> None:
    link = FakeLink(ok=False)
    link.error = "ErrorImp{errorType='CORE', errorCode='X', innerCode='Y', description='RC in sport mode', hint=''}"
    hand = make(link)
    hand.press("Up")
    wait_for(lambda: hand.said == "Sanal çubuk açılamadı: RC in sport mode.")
    assert not hand.holding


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
    wait_for(lambda: hand.said == "Kalkış olmadı: olmadı.")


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
