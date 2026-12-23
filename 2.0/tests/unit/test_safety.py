"""Emniyet denetçisi (kasif.safety): her kural yapay bir durumla sınanır. Harita sorguları sahte: kuzeyde y = 1 m'de bir
duvar (doğu, kuzey, yukarı)."""

import dataclasses
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from kasif import protocol, safety
from kasif.mapping import FREE, OCCUPIED, UNKNOWN
from kasif.safety import AUTONOMOUS, Supervisor, Thresholds, Watch
from kasif.station import Status

T = 100_000.0


def telem(**fields: Any) -> protocol.Telemetry:
    message = {"type": "telem", "t": T - 50.0, "flying": True, "vel": [0.0, 0.0, 0.0], "bat": 80.0, "tof": 1.5}
    velocity = fields.pop("vel", None)  # gerçek hız: DJI'ın kaba okumasının düzeltilmesi test_motion'da
    sample = protocol.telemetry(message | fields)
    return sample if velocity is None else dataclasses.replace(sample, velocity=tuple(velocity))


def status(**changes: Any) -> Status:
    base = Status(
        t=T,
        frames=300,
        keyframes=5,
        mapped=5,
        queue=0,
        frame_age_ms=30.0,
        telemetry_age_ms=50.0,
        map_age_ms=600.0,
        wait_ms=0.0,
        work_ms=600.0,
        parts_ms=(500.0, 50.0, 50.0),
        lost_ms=0.0,
        verdict="güvenilir",
        problems=(),
        revisit=(),
        segments=1,
        loops=0,
        weak=0,
        bridges=0,
        rejected={},
        engine_errors=0,
        scale=1.0,
        position=(0.0, 0.0, 1.5),
        heading_deg=0.0,
        telemetry=telem(),
        finished=False,
        error=None,
    )
    return dataclasses.replace(base, **changes)


def wall_state(points: np.ndarray) -> np.ndarray:
    return np.where(np.asarray(points)[:, 1] >= 1.0, OCCUPIED, FREE).astype(np.int8)


def wall_clearance(points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
    return np.clip(1.0 - np.asarray(points)[:, 1], 0.0, None)


def codes(verdict: Any) -> dict[str, str]:
    return {finding.code: finding.level for finding in verdict.findings}


def test_quiet_flight_is_fine() -> None:
    verdict = Supervisor().check(status(), wall_clearance, wall_state)
    assert verdict.level == "tamam"
    assert verdict.findings == ()
    assert verdict.command is None
    assert verdict.descend


def test_link_loss_warns_then_stops_and_only_autonomy_commands() -> None:
    assert codes(Supervisor().check(status(telemetry_age_ms=800.0))) == {"bağlantı": "uyarı"}
    manual = Supervisor().check(status(telemetry_age_ms=2000.0))
    assert manual.level == "dur"
    assert manual.command is None  # elle uçuşta pilot karar verir
    autonomous = Supervisor(AUTONOMOUS).check(status(telemetry_age_ms=2000.0))
    assert autonomous.command == "stop"


def test_video_gaps_and_map_backlog() -> None:
    assert codes(Supervisor().check(status(frame_age_ms=1500.0))) == {"görüntü": "uyarı"}
    assert codes(Supervisor().check(status(frame_age_ms=4000.0))) == {"görüntü": "dur"}
    slow = Supervisor(AUTONOMOUS).check(status(wait_ms=2500.0))
    assert codes(slow) == {"harita geride": "yavaşla"}
    assert slow.speed_mps == 0.3
    assert codes(Supervisor().check(status(wait_ms=6000.0))) == {"harita geride": "dur"}


def test_reflex_stops_for_what_the_last_frame_saw() -> None:
    """Refleks haritaya bakmaz: son karenin gidilen yönde gördüğü yüzey, durma yolu (0,2 m/s'de 21 cm) düşülünce
    eşiklerden yakınsa yavaşla ya da dur. Yer yanlış sanılsa ya da hiç bilinmese de işler; duran drone'da susar."""
    north = telem(vel=[0.2, 0.0, 0.0])

    def judge(seen: float, **changes: Any) -> dict[str, str]:
        asked: list[np.ndarray] = []

        def ahead(velocity: np.ndarray) -> float:
            asked.append(velocity)
            return seen

        verdict = Supervisor(AUTONOMOUS).check(status(**({"telemetry": north} | changes)), ahead=ahead)
        assert all(velocity == pytest.approx([0.0, 0.2, 0.0]) for velocity in asked)  # doğu, kuzey, yukarı
        return codes(verdict)

    assert judge(1.0) == {}
    assert judge(math.inf) == {}
    assert judge(0.6) == {"engel": "yavaşla"}
    assert judge(0.4) == {"engel": "dur"}
    assert judge(0.4, position=None)["engel"] == "dur"
    assert judge(0.4, telemetry=telem()) == {}


def test_drift_since_the_last_known_position() -> None:
    """Konum, alınan yolla eskir. Uzun süre durduktan sonra kalkan drone'un yolu o anki hızla geçen sürenin çarpımı
    değildir (ilk gerçek uçuşun hatası): 30 s durup 0,3 m/s'yle kalkınca kural işlemez."""
    assert codes(Supervisor().check(status(moved_m=1.5))) == {"konum": "yavaşla"}
    assert codes(Supervisor().check(status(moved_m=2.5))) == {"konum": "dur"}
    north = telem(vel=[0.3, 0.0, 0.0])
    assert codes(Supervisor().check(status(telemetry=north, moved_m=0.03, lost_ms=30_000.0))) == {}
    assert codes(Supervisor().check(status(moved_m=None, lost_ms=6000.0))) == {"konum": "uyarı"}


def test_unknown_position_and_stopped_map() -> None:
    assert codes(Supervisor().check(status(position=None))) == {"konum": "uyarı"}
    assert codes(Supervisor(AUTONOMOUS).check(status(position=None))) == {"konum": "dur"}
    assert codes(Supervisor().check(status(mapped=0, position=None))) == {}  # kalkışın ilk anları
    assert codes(Supervisor().check(status(segments=0, position=None))) == {}  # pilot yeni harita başlattı
    stopped = Supervisor().check(status(error="RuntimeError: x"))
    assert stopped.level == "dur"
    assert "konum" in codes(stopped)


def test_on_the_ground_only_link_and_battery_count() -> None:
    ground = telem(flying=False, bat=15.0)
    verdict = Supervisor().check(status(telemetry=ground, wait_ms=9000.0, frame_age_ms=9000.0, position=None))
    assert codes(verdict) == {"batarya": "uyarı"}
    assert codes(Supervisor().check(status(telemetry=telem(bat=8.0)))) == {"batarya": "dur"}


def test_dark_frames_and_engine_errors_are_shown_for_two_seconds() -> None:
    supervisor = Supervisor()
    assert codes(supervisor.check(status(rejected={"karanlık": 0}))) == {}
    assert codes(supervisor.check(status(rejected={"karanlık": 3}, engine_errors=1))) == {
        "karanlık": "uyarı",
        "motor": "uyarı",
    }
    later = status(t=T + 2500.0, rejected={"karanlık": 3}, engine_errors=1, telemetry=telem(t=T + 2450.0))
    assert codes(supervisor.check(later)) == {}


def test_imu_suspicion_after_two_of_three_turn_failures() -> None:
    for mode, level in (("elle", "uyarı"), (AUTONOMOUS, "dur")):
        supervisor = Supervisor(mode)
        supervisor.check(status(mapped=1, problems=("yön",)))
        assert "imu" not in codes(supervisor.check(status(mapped=2)))
        assert codes(supervisor.check(status(mapped=3, problems=("yön",)))) == {"imu": level}


def test_low_tof_forbids_descent_only_when_autonomous() -> None:
    low = status(telemetry=telem(tof=0.45))
    manual = Supervisor().check(low)
    assert codes(manual) == {"alçak": "uyarı"}
    assert manual.descend
    assert not Supervisor(AUTONOMOUS).check(low).descend


def test_obstacles_on_the_stopping_path() -> None:
    fast = status(telemetry=telem(vel=[1.0, 0.0, 0.0]))  # kuzeye 1 m/s: durma yolu 1,33 m, duvar 1 m'de
    assert codes(Supervisor().check(fast, wall_clearance, wall_state)) == {"engel": "dur"}
    slow = status(telemetry=telem(vel=[0.3, 0.0, 0.0]))  # durma yolu ~0,33 m: en yakın engel ~0,6 m
    assert codes(Supervisor().check(slow, wall_clearance, wall_state)) == {}
    near = status(position=(0.0, 0.7, 1.5))
    assert codes(Supervisor().check(near, wall_clearance, wall_state)) == {"engel": "yavaşla"}
    touching = status(position=(0.0, 0.85, 1.5))
    assert codes(Supervisor().check(touching, wall_clearance, wall_state)) == {"engel": "dur"}


def test_moving_into_unknown_space_warns() -> None:
    def state(points: np.ndarray) -> np.ndarray:
        return np.where(np.asarray(points)[:, 1] >= 0.3, UNKNOWN, FREE).astype(np.int8)

    def clearance(points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        return np.full(len(points), 2.0)

    moving = status(telemetry=telem(vel=[0.5, 0.0, 0.0]))
    assert codes(Supervisor().check(moving, clearance, state)) == {"bilinmeyen": "uyarı"}


def test_unseen_space_counts_only_where_the_drone_goes() -> None:
    """Kamera yalnız önünü görür: yerinde dönen drone gördüğü bölgenin kıyısında durur. Durulan yerde yalnız dolu küpler
    engel sayılır; durma yolunun ilerisinde kıyı da."""

    def clearance(points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        return np.full(len(points), 0.03 if shore else 0.9)  # kıyı 3 cm'de, dolu küp 0,9 m'de

    def state(points: np.ndarray) -> np.ndarray:
        return np.full(len(points), FREE, np.int8)

    hovering = status(telemetry=telem(vel=[0.0, 0.0, 0.0]))
    assert codes(Supervisor(AUTONOMOUS).check(hovering, clearance, state)) == {}
    moving = status(telemetry=telem(vel=[0.5, 0.0, 0.0]))
    verdict = Supervisor(AUTONOMOUS).check(moving, clearance, state)
    assert codes(verdict) == {"engel": "dur"}
    assert [f.text for f in verdict.findings] == ["Görülmemiş yer 0.03 m'de: dur."]  # pilot 3 cm'de engel sanmasın


def test_unseen_space_on_the_way_counts_only_in_the_flight_band() -> None:
    """Giderken kamera önün üstünü görmez: yolda bilinmeyenin kıyısı yalnız uçuş yüksekliğinin ±shore_band_m'sinde
    sorulur (OPTI'nin inip çıkmasına pay; sahibinin şartı, 2026-12-14). Durulan yerde yine yalnız dolu küpler."""
    asked: list[tuple[bool, float | None]] = []

    def clearance(points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        asked.append((shore, band))
        return np.full(len(points), 0.9)

    def state(points: np.ndarray) -> np.ndarray:
        return np.full(len(points), FREE, np.int8)

    moving = status(telemetry=telem(vel=[0.5, 0.0, 0.0]))
    Supervisor(AUTONOMOUS).check(moving, clearance, state)
    assert set(asked) == {(True, Thresholds().shore_band_m), (False, None)}
    assert Thresholds().shore_band_m == 0.3


def test_climbing_does_not_stop_for_the_unseen_above() -> None:
    """Kamera tam üstünü görmez: yükselirken üstteki görülmemiş yer durdurmaz, tavan ve avize (dolu küp) durdurur. Aynı
    anda yatay da gidiyorsa görülmemiş yere drone'un şimdiki yüksekliğinde bakılır."""
    heights: list[float] = []

    def clearance(points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        if shore:
            heights.extend(points[:, 2].tolist())
        ceiling = 2.4 - points[:, 2]
        return np.minimum(ceiling, 0.03) if shore else ceiling

    def state(points: np.ndarray) -> np.ndarray:
        return np.full(len(points), FREE, np.int8)

    def check(up: float, velocity: list[float]) -> dict[str, str]:
        moment = status(position=(0.0, 0.0, up), telemetry=telem(vel=velocity))
        return codes(Supervisor(AUTONOMOUS).check(moment, clearance, state))

    assert check(1.5, [0.0, 0.0, -0.2]) == {}
    assert check(1.9, [0.0, 0.0, -0.2]) == {"engel": "dur"}
    assert check(1.5, [0.2, 0.0, -0.2]) == {"engel": "dur"}
    assert set(heights) == {1.5, 1.9}


def test_doubtful_last_view_and_ordering() -> None:
    verdict = Supervisor().check(status(verdict="şüpheli", telemetry_age_ms=2000.0))
    assert [f.level for f in verdict.findings] == ["dur", "uyarı"]
    assert codes(verdict) == {"bağlantı": "dur", "güven": "uyarı"}


class Line:
    """Canlı hattın yerine: durumu ve harita sorgularını verir (bekçinin testleri için)."""

    def __init__(self, now: Status, broken: bool = False) -> None:
        self.now, self.broken = now, broken

    def status(self) -> Status:
        return self.now

    def clearance(self, points: np.ndarray, shore: bool = True, band: float | None = None) -> np.ndarray:
        if self.broken:
            raise RuntimeError("harita okunamadı")
        return wall_clearance(points)

    def state(self, points: np.ndarray) -> np.ndarray:
        return wall_state(points)

    def ahead(self, velocity: np.ndarray) -> float:
        return math.inf


def test_watch_sends_one_stop_per_danger_when_autonomous() -> None:
    sent: list[str] = []
    line = Line(status(telemetry_age_ms=2000.0))
    watch = Watch(line, Supervisor(AUTONOMOUS), command=lambda name, args: sent.append(name) or len(sent))  # type: ignore[arg-type,func-returns-value]
    watch.check()
    watch.check()
    assert sent == ["stop"]  # tehlike sürerken yeniden yollanmaz
    line.now = status()
    assert watch.check()[1].level == "tamam"
    line.now = status(telemetry_age_ms=2000.0)
    watch.check()
    assert sent == ["stop", "stop"]
    assert watch.stops == 2


def test_watch_in_manual_flight_only_shows() -> None:
    sent: list[str] = []
    line = Line(status(telemetry_age_ms=2000.0))
    watch = Watch(line, command=lambda name, args: sent.append(name) or len(sent))  # type: ignore[arg-type,func-returns-value]
    assert watch.check()[1].level == "dur"
    assert sent == []


def test_watch_that_cannot_look_says_stop() -> None:
    sent: list[str] = []
    line = Line(status(), broken=True)
    watch = Watch(line, Supervisor(AUTONOMOUS), command=lambda name, args: sent.append(name) or len(sent))  # type: ignore[arg-type,func-returns-value]
    _, verdict, _ = watch.check()
    assert verdict.level == "dur"
    assert verdict.findings[0].code == "denetçi"
    assert watch.error is not None
    assert sent == ["stop"]


def test_watch_runs_in_its_own_thread() -> None:
    watch = Watch(Line(status()), period_s=0.01).start()  # type: ignore[arg-type]
    deadline = time.monotonic() + 5.0
    while watch.latest is None and time.monotonic() < deadline:
        time.sleep(0.01)
    watch.stop()
    assert watch.latest is not None
    assert watch.latest[1].level == "tamam"


def test_watch_adds_the_helpers_advice() -> None:
    from kasif.advisor import Advice

    watch = Watch(Line(status()), helpers=[lambda now: [Advice("fark", "Fark eskidi.")]])  # type: ignore[arg-type]
    assert [a.code for a in watch.check()[2]] == ["fark"]


def test_watch_tells_the_advisor_the_mode() -> None:
    """Otonom kipte ölçek öğüdü pilota kamerayı eğdirmez (otopilot yere kendisi bakar)."""
    watch = Watch(Line(status(scale_ready=False)))  # type: ignore[arg-type]
    assert "kamerayı yere eğ ve yavaşça dön" in watch.check()[2][0].text
    watch.supervisor.mode = AUTONOMOUS
    assert "otopilot yere bakıyor" in watch.check()[2][0].text


def test_watch_retries_a_stop_the_bridge_could_not_take(monkeypatch: pytest.MonkeyPatch) -> None:
    """Köprü bağlı değilken dur komutu yollanamaz (LiveSource.command None döndürür). Tehlike sürerken bağlantı dönünce
    yeniden denenir; bir kez gidince tehlike sürdükçe yinelenmez."""
    monkeypatch.setattr(safety, "RETRY_S", 0.0)
    sent: list[str] = []
    linked = False

    def command(name: str, args: dict[str, Any]) -> int | None:
        if not linked:
            return None
        sent.append(name)
        return len(sent)

    watch = Watch(Line(status(telemetry_age_ms=2000.0)), Supervisor(AUTONOMOUS), command=command)  # type: ignore[arg-type]
    watch.check()
    assert (sent, watch.stops) == ([], 0)
    linked = True
    watch.check()
    watch.check()
    assert (sent, watch.stops) == (["stop"], 1)


def test_watch_journal_writes_a_line_when_the_verdict_changes(tmp_path: Path) -> None:
    """Karar günlüğü: karar, bulgular ya da öğütler değiştikçe bir satır; aynı karar yinelenmez."""
    journal = tmp_path / "emniyet.jsonl"
    line = Line(status())
    watch = Watch(line, journal=journal)  # type: ignore[arg-type]
    watch.check()
    watch.check()
    line.now = status(telemetry_age_ms=2000.0)
    watch.check()
    watch.check()
    line.now = status()
    watch.check()
    rows = [json.loads(row) for row in journal.read_text(encoding="utf-8").splitlines()]
    assert [row["level"] for row in rows] == ["tamam", "dur", "tamam"]
    assert rows[1]["findings"][0][:2] == ["dur", "bağlantı"]
    assert rows[1]["command"] is None  # elle uçuşta komut yok


def test_broken_chain_pauses_the_map() -> None:
    """Zincir koptu (canlı motor): harita yeniden bağlanana kadar durur; elle uyarı, otonomda dur."""
    broken = status(paused=True)
    assert codes(Supervisor().check(broken)) == {"zincir": "uyarı"}
    assert codes(Supervisor(AUTONOMOUS).check(broken))["zincir"] == "dur"


@pytest.mark.parametrize(
    ("state", "start"), [("kapalı", "Haritalama kapalı"), ("bekliyor", "Haritalama kalkış bitince")]
)
def test_mapping_off_is_one_warning_instead_of_map_rules(state: str, start: str) -> None:
    """Haritalama kapalıyken (pilotun düğmesi; kalkış bitmeden de) harita, konum ve engel kuralları işlemez: konum
    çok eski ve engel dibinde olsa da tek bir uyarı."""
    lost = status(mapping=state, lost_ms=60_000.0, queue=9, wait_ms=9_000.0)
    verdict = Supervisor().check(lost, wall_clearance, wall_state)
    assert codes(verdict) == {"harita kapalı": "uyarı"}
    assert verdict.findings[0].text.startswith(start)
