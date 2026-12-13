"""Otomatik fark kalibrasyonu (kasif.sweep): kalkıştan sonra bir gimbal taraması, fark eskiyince hatırlatma."""

import dataclasses
from types import SimpleNamespace
from typing import Any

from kasif import protocol
from kasif.station import Status
from kasif.sweep import DONE, GROUND, MOVED, SETTLING, Sweep


def telem(t: float, flying: bool | None, pitch: float | None = -30.0) -> protocol.Telemetry:
    message: dict[str, Any] = {"type": "telem", "t": t, "flying": flying}
    if pitch is not None:
        message["gimbal"] = [0.0, pitch, 10.0]
    return protocol.telemetry(message)


def at(t: float, flying: bool | None = True, pitch: float | None = -30.0) -> Status:
    base = Status(
        t=t,
        frames=0,
        keyframes=0,
        mapped=0,
        queue=0,
        frame_age_ms=0.0,
        telemetry_age_ms=0.0,
        map_age_ms=0.0,
        wait_ms=0.0,
        work_ms=0.0,
        parts_ms=(0.0, 0.0, 0.0),
        lost_ms=0.0,
        verdict=None,
        problems=(),
        revisit=(),
        segments=0,
        loops=0,
        weak=0,
        bridges=0,
        rejected={},
        engine_errors=0,
        scale=1.0,
        position=None,
        heading_deg=None,
        telemetry=telem(t, flying, pitch),
        finished=False,
        error=None,
    )
    return dataclasses.replace(base)


def recorder() -> tuple[list[tuple[str, dict[str, Any]]], Any]:
    sent: list[tuple[str, dict[str, Any]]] = []
    return sent, lambda name, args: sent.append((name, args))


def test_one_gimbal_sweep_after_each_takeoff() -> None:
    sent, command = recorder()
    sweep = Sweep(command)
    assert sweep(at(0.0, flying=False)) == []
    assert sweep.state == GROUND
    sweep(at(1000.0))  # kalktı
    sweep(at(2500.0))
    assert sweep.state == SETTLING
    assert sent == []
    sweep(at(3100.0))  # 2 s oturdu: 30° aşağı
    assert sweep.state == MOVED
    assert sent == [("gimbal", {"pitch": -60.0})]
    sweep(at(4000.0))
    sweep(at(4700.0))  # 1,5 s aşağıda: geri
    assert sweep.state == DONE
    assert sent[-1] == ("gimbal", {"pitch": -30.0})
    sweep(at(9000.0))
    assert len(sent) == 2  # uçuş boyunca bir kez
    sweep(at(10_000.0, flying=False))  # indi
    sweep(at(11_000.0))
    sweep(at(13_100.0))
    assert sweep.sweeps == 2


def test_sweep_goes_up_when_the_camera_already_looks_down() -> None:
    sent, command = recorder()
    sweep = Sweep(command)
    sweep(at(0.0, pitch=-80.0))
    sweep(at(2100.0, pitch=-80.0))
    assert sent == [("gimbal", {"pitch": -50.0})]


def test_sweep_waits_for_the_gimbal_angle() -> None:
    sent, command = recorder()
    sweep = Sweep(command)
    sweep(at(0.0, pitch=None))
    sweep(at(5000.0, pitch=None))
    assert sent == []
    assert sweep.state == SETTLING


def test_stale_lag_is_reminded_after_the_sweep() -> None:
    lag = SimpleNamespace(stale=True)
    _, command = recorder()
    sweep = Sweep(command, lambda: lag)  # type: ignore[arg-type,return-value]
    for t in (0.0, 2100.0):
        assert sweep(at(t)) == []  # tarama bitmeden hatırlatılmaz
    advice = sweep(at(3700.0))
    assert [a.code for a in advice] == ["fark"]
    lag.stale = False
    assert sweep(at(3800.0)) == []
