"""Simülasyonda uçtan uca koşu (kasif.sim.run): sanal köprü, yer istasyonu (ideal algı), emniyet bekçisi ve otopilot
aynı süreçte; bir durakta tarama. Kutu odada ideal algıyla harita gerçek yüzeyin üstünde olmalı."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from kasif.sim import analysis, rooms, run
from kasif.sim.scene import MeshScene

START = np.array([0.0, 0.0, -1.2])  # KDA: kutu odanın ortası, yerden 1,2 m
PARKED = np.array([0.0, 0.0, -rooms.PARKED_M])  # ... ve yerde


def test_one_heading_scan_maps_the_room(tmp_path: Path) -> None:
    report = run.scan(MeshScene.box(4.0, 5.0, 2.6), START, headings=1, folder=tmp_path, timeout_s=60.0)
    assert report.result == "bitti"
    assert report.views == 3
    assert report.segments == 1  # zincir kopmadı
    assert report.keyframes >= 3
    assert report.mapped == report.keyframes
    assert (report.collisions, report.stops, report.engine_errors) == (0, 0, 0)
    assert report.error_cm is not None
    assert report.error_cm[0] < 1.0  # ideal algı: harita gerçek yüzeyde (TSDF'in payı kadar)
    for name in ("gercek.jsonl", "izleme.jsonl", "emniyet.jsonl", "otopilot.jsonl"):
        assert (tmp_path / name).exists()
    samples = analysis.read(tmp_path / "kareler.csv")  # her anahtar karenin hatası ve koşulları
    assert len(samples) == report.mapped
    assert max(sample.position_error_m for sample in samples) < 0.05  # ideal algı; ölçek ToF'la (0,1 m'lik adım)
    assert all(sample.depth_error < 0.05 for sample in samples if not np.isnan(sample.depth_error))
    assert "bitti" in report.lines()[0]
    assert report.coverage  # kapsama eğrisi: otopilotun başında ilk ölçüm
    assert report.area_m2 is not None
    assert report.area_m2 >= report.coverage[0][1]


def test_from_the_ground_and_back(tmp_path: Path) -> None:
    """Drone yerde: otopilot kaldırır, tarar, indirir (sahibinin isteği, 2026-12-23). Harita inerken de çalışır: yere
    ~24 cm kala zemin bulucusu çöküyor, harita duruyordu."""
    report = run.scan(MeshScene.box(4.0, 5.0, 2.6), PARKED, headings=1, folder=tmp_path, timeout_s=90.0, grounded=True)
    assert report.result == "bitti, indi"
    assert report.segments == 1
    assert (report.collisions, report.stops, report.engine_errors) == (0, 0, 0)
    assert report.error_cm is not None
    assert report.error_cm[0] < 5.0  # DJI'ın 0,1 m adımlı ToF'u kalkışta ölçeği birkaç cm kaydırabiliyor
    journal = (tmp_path / "otopilot.jsonl").read_text(encoding="utf-8").splitlines()
    events = [json.loads(line)["event"] for line in journal]
    assert events[:2] == ["kalkış", "havada"]
    assert events[-2:] == ["iniş", "son"]


@pytest.mark.slow
def test_full_scan_keeps_the_chain_and_closes_a_loop(tmp_path: Path) -> None:
    """24 bakış ve ilk bakışa dönüş (~1 dk): zincir tek parça, son bakışta döngü kapanır."""
    report = run.scan(MeshScene.box(4.0, 5.0, 2.6), START, folder=tmp_path, timeout_s=300.0)
    assert report.result == "bitti"
    assert report.views == 25
    assert report.segments == 1
    assert report.loops >= 1
    assert report.collisions == 0


@pytest.mark.slow
def test_exploration_returns_home_when_no_stop_fits_the_time(tmp_path: Path, two_rooms: rooms.Room) -> None:
    """İki oda, 150 s: ilk taramadan (~65 s) sonra hiçbir durağa gidip tarayıp dönmeye süre yetmez. Artan kısa sürede
    yalnız yüzey turunun yakın bakışları yapılır; drone bütçesi dolmadan başlangıca döner (~2 dk)."""
    scene, start = two_rooms.make(Path("yok")), np.array(two_rooms.start)
    report = run.fly(scene, start, duration_s=150.0, folder=tmp_path, timeout_s=400.0)
    assert report.result == "bitti: başlangıca dönüldü"
    assert report.places == 1
    assert report.seconds < 150.0
    assert report.path_m < 5.0
    assert report.collisions == 0
    assert report.area_m2 is not None
    assert report.area_m2 > 15.0
    journal = (tmp_path / "otopilot.jsonl").read_text(encoding="utf-8").splitlines()
    events = [json.loads(line)["event"] for line in journal]
    assert "durak" not in events
    assert set(events[events.index("tarama") :]) <= {"tarama", "bakış", "bakılmış yer", "yüzey", "dönüş", "son"}
    assert events[-2:] == ["dönüş", "son"]


@pytest.mark.slow
def test_curious_exploration_looks_at_a_frontier_and_returns(tmp_path: Path, two_rooms: rooms.Room) -> None:
    """Curious kipi, iki oda, 200 s: ilk taramadan sonra bir sınır kümesine gidip bakar ya da süre yetmezse kalır; her
    durumda başlangıca döner, çarpışma yok (~2–3 dk)."""
    scene, start = two_rooms.make(Path("yok")), np.array(two_rooms.start)
    report = run.fly(scene, start, duration_s=200.0, mode="curious", folder=tmp_path, timeout_s=500.0)
    assert report.result == "bitti: başlangıca dönüldü"
    assert report.places >= 1
    assert report.collisions == 0
    journal = (tmp_path / "otopilot.jsonl").read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in journal]
    assert [event["event"] for event in events[:2]] == ["ölçek bakışı", "ölçek"]  # ilk bayrak (kasif.autopilot._settle)
    assert events[1]["ready"]
    assert next(event for event in events if event["event"] == "keşif")["mode"] == "curious"
    looks = [event for event in events if event["event"] == "bakış noktası"]
    assert report.places == 1 + len(looks)
