"""Pilot uyarıları (kasif.advisor): yavaş dön, harita geride, bu yöne yeniden bak, ölçek (yere eğ)."""

import dataclasses
from typing import Any

from kasif import protocol
from kasif.advisor import Advisor, compass
from kasif.station import Status

T = 50_000.0


def telem(t: float, yaw: float, pitch: float = -30.0) -> protocol.Telemetry:
    return protocol.telemetry({"type": "telem", "t": t, "gimbal": [0.0, pitch, yaw], "flying": True})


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
        telemetry=None,
        finished=False,
        error=None,
    )
    return dataclasses.replace(base, **changes)


def codes(advice: list[Any]) -> list[str]:
    return [a.code for a in advice]


def test_fast_view_turn_says_turn_slowly() -> None:
    advisor = Advisor()  # kamera ufka bakıyor (pitch 0): bakışın dönüşü yaw'ın dönüşüne eşit
    assert advisor.advise(status(telemetry=telem(T, yaw=0.0, pitch=0.0))) == []
    fast = advisor.advise(status(telemetry=telem(T + 100.0, yaw=5.0, pitch=0.0)))  # 50°/s
    assert codes(fast) == ["yavaş dön"]
    assert "(50°/s)" in fast[0].text
    assert advisor.advise(status(telemetry=telem(T + 200.0, yaw=7.0, pitch=0.0))) == []  # 20°/s


def test_looking_down_the_same_yaw_turn_moves_the_view_less() -> None:
    advisor = Advisor()  # 30° aşağı bakarken 5°'lik yaw bakışı 5 × cos 30° ≈ 4,3° döndürür
    advisor.advise(status(telemetry=telem(T, yaw=0.0)))
    advisor.advise(status(telemetry=telem(T + 100.0, yaw=5.0)))
    assert 42.0 < advisor.turn_dps < 44.0


def test_gimbal_pitch_counts_as_turning() -> None:
    advisor = Advisor()
    advisor.advise(status(telemetry=telem(T, yaw=0.0, pitch=-30.0)))
    assert codes(advisor.advise(status(telemetry=telem(T + 100.0, yaw=0.0, pitch=-35.0)))) == ["yavaş dön"]


def test_rejected_turn_frames_keep_the_advice_for_two_seconds() -> None:
    advisor = Advisor()
    advisor.advise(status(rejected={"dönüş": 4}))  # önceden sayılmış: yeni değil ama ilk görüş
    assert codes(advisor.advise(status(t=T + 100.0, rejected={"dönüş": 5}))) == ["yavaş dön"]
    assert codes(advisor.advise(status(t=T + 1900.0, rejected={"dönüş": 5}))) == ["yavaş dön"]
    assert advisor.advise(status(t=T + 2200.0, rejected={"dönüş": 5})) == []


def test_backlog_says_the_map_is_behind() -> None:
    advisor = Advisor()
    assert codes(advisor.advise(status(queue=3))) == ["harita geride"]
    assert codes(advisor.advise(status(queue=1, wait_ms=2000.0))) == ["harita geride"]
    assert advisor.advise(status(queue=1, wait_ms=500.0)) == []


def test_revisit_names_the_latest_direction() -> None:
    advice = Advisor().advise(status(revisit=(200.0, 45.0)))
    assert codes(advice) == ["yeniden bak"]
    assert advice[0].text.startswith("Kuzeydoğu yönüne (45°)")


def test_scale_asks_to_look_down() -> None:
    """İlk bayrak (sahibinin kararı, 2026-12-17): ölçek doğrulanmadıysa "kamerayı yere eğ". Doğrulandıktan sonra ToF'un
    son kabul edilen ölçümü 60 s'den eskiyse ve ToF zemini görüyorsa "ölçek tazelenmeli"; ToF yoksa ya da hiç
    ölçülmediyse (ToF'suz çalışma) söylenmez."""
    tof = dataclasses.replace(telem(T, 0.0), tof=1.2)
    advisor = Advisor()
    assert codes(advisor.advise(status(scale_ready=False))) == ["ölçek"]
    assert advisor.advise(status(telemetry=tof, scale_age_ms=30_000.0)) == []
    stale = advisor.advise(status(telemetry=tof, scale_age_ms=61_000.0))
    assert codes(stale) == ["ölçek eski"]
    assert stale[0].text.startswith("Bir an yere bak: ölçek 61 s'dir ToF'la doğrulanmadı.")  # ne, neden, ne zamandır
    assert advisor.advise(status(telemetry=telem(T, 0.0), scale_age_ms=61_000.0)) == []  # ToF yok
    assert advisor.advise(status(telemetry=tof)) == []  # hiç ölçülmedi


def test_scale_advice_leaves_the_camera_to_the_autopilot() -> None:
    """Otonom kipte pilot kameraya dokunmamalı: öğüt otopilotun yere baktığını söyler; tazeleme öğüdü yok (her
    durağın aşağı bakışları tazeler)."""
    tof = dataclasses.replace(telem(T, 0.0), tof=1.2)
    advisor = Advisor()
    waiting = advisor.advise(status(scale_ready=False), autonomous=True)
    assert codes(waiting) == ["ölçek"]
    assert "otopilot yere bakıyor" in waiting[0].text
    assert "kamerayı" not in waiting[0].text
    assert advisor.advise(status(telemetry=tof, scale_age_ms=61_000.0), autonomous=True) == []


def test_compass_names() -> None:
    assert [compass(d) for d in (0.0, 44.0, 90.0, 180.0, 225.0, 315.0, 359.0, -90.0)] == [
        "kuzey",
        "kuzeydoğu",
        "doğu",
        "güney",
        "güneybatı",
        "kuzeybatı",
        "kuzey",
        "batı",
    ]


def test_no_map_advice_while_mapping_is_off() -> None:
    """Haritalama kapalıyken öğüt yok: öğütler haritanın içindir (ölçek, harita geride, yeniden bak)."""
    advisor = Advisor()
    assert codes(advisor.advise(status(mapping="kapalı", scale_ready=False, queue=9))) == []
    assert codes(advisor.advise(status(mapping="açık", scale_ready=False))) == ["ölçek"]
