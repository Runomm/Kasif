"""Hatanın analizi (kasif.sim.analysis): her anahtar karenin koşulları ve hataları gerçekle; kayıt; inceleme."""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from kasif.chain import Placement
from kasif.engine import Floats, Window
from kasif.sim.analysis import ERRORS, FACTORS, MIN_PAIRS, Sample, collect, read, report, rho, write
from kasif.sim.bridge import CAMERA
from kasif.sim.drone import Drone
from kasif.sim.scene import MeshScene
from kasif.sim.truth import TruthEngine


def _camera(north: float, yaw_deg: float) -> Floats:
    """1,2 m yükseklikte, verilen kuzey konumunda ve yönde kameranın gerçek pozu (kameradan dünyaya, KDA)."""
    drone = Drone(np.array([north, 0.0, -1.2]))
    drone.yaw_deg = yaw_deg
    return drone.camera()


def _placement(
    index: int, pose: Floats, verdict: str, result: object = None, anchors: list[int] | None = None
) -> Placement:
    nan = math.nan
    links = anchors or []
    return Placement(index, pose, 0, links, nan, nan, nan, nan, [], verdict, None, pose, result)  # type: ignore[arg-type]


def test_collect_compares_each_keyframe_with_the_truth() -> None:
    room = MeshScene.box(4.0, 5.0, 2.6)
    first, second = _camera(0.0, 0.0), _camera(0.5, 30.0)  # 0,5 m kuzeye gidip 30° döndü
    truth = {900: first, 1000: first, 1100: first, 1500: second}  # köprü zamanı (ms) → gerçek poz
    truth |= {1400: _camera(0.45, 30.0), 1600: _camera(0.55, 30.0)}  # ikinci karenin çevresinde 0,5 m/s
    times = {7: 1000, 8: 1500}
    engine = TruthEngine(room, {7: first, 8: second}.__getitem__, CAMERA)
    window = engine.run(Window([np.zeros((720, 1280, 3), np.uint8)] * 2, [7, 8]))
    result = replace(window, depth=window.depth * 1.1)  # derinlik %10 uzun: ölçeğin hatası
    step = np.linalg.inv(first) @ second
    step[:3, 3] += (0.1, 0.0, 0.0)  # zincir adımı 10 cm yanlış ölçtü
    station_first, station_second = first.copy(), second.copy()  # istasyonun dünyası: ilk karenin yeri başlangıç
    station_first[:3, 3] = 0.0
    station_second[:3, 3] = second[:3, 3] - first[:3, 3] + (0.0, 0.0, -0.05)  # 5 cm yukarıda (KDA'da z aşağı)
    placements = [_placement(7, np.eye(4), "yeni parça"), _placement(8, step, "güvenilir", result, [7])]
    samples = collect(placements, {7: station_first, 8: station_second}, truth, times, room, CAMERA)

    assert [s.id for s in samples] == [7, 8]
    start, moved = samples
    assert start.t_s == 0.0
    assert moved.t_s == pytest.approx(0.5)
    assert (start.speed_mps, start.turn_dps) == (0.0, 0.0)
    assert moved.speed_mps == pytest.approx(0.5)
    assert moved.turn_dps == pytest.approx(0.0, abs=1e-6)
    assert start.pitch_deg == pytest.approx(0.0, abs=1e-9)
    assert start.near_m == pytest.approx(1.2, abs=0.01)  # en yakın yüzey zemin
    assert 1.0 < start.depth_m < 4.0
    assert math.isnan(start.step_m)
    assert math.isnan(start.depth_error)  # yeni parçanın ilk karesi: adımı ve sonucu yok
    assert moved.step_m == pytest.approx(0.5)
    assert moved.step_deg == pytest.approx(30.0)
    assert moved.step_error_m == pytest.approx(0.1)
    assert moved.step_error_deg == pytest.approx(0.0, abs=1e-6)
    assert start.position_error_m == pytest.approx(0.0, abs=1e-9)
    assert moved.position_error_m == pytest.approx(0.05)
    assert moved.height_error_m == pytest.approx(0.05)
    assert moved.look_error_deg == pytest.approx(0.0, abs=1e-6)
    assert moved.depth_ratio == pytest.approx(1.1, abs=1e-4)
    assert moved.depth_error == pytest.approx(0.1, abs=1e-4)
    assert moved.shape_error == pytest.approx(0.0, abs=1e-4)
    bands = np.array(moved.by_distance)
    assert np.isfinite(bands).any()
    np.testing.assert_allclose(bands[np.isfinite(bands)], 0.1, atol=1e-4)


def test_the_step_is_measured_from_the_anchor() -> None:
    room = MeshScene.box(4.0, 5.0, 2.6)
    first, middle, last = _camera(0.0, 0.0), _camera(0.0, 20.0), _camera(0.0, 40.0)  # yerinde dönüş
    truth, times = {1000: first, 1100: middle, 1200: last}, {7: 1000, 8: 1100, 9: 1200}
    wrong = np.linalg.inv(first) @ middle
    wrong[:3, 3] += (0.3, 0.0, 0.0)  # şüpheli kare 30 cm yanlış yerde; çapa olmadı
    placements = [
        _placement(7, np.eye(4), "yeni parça"),
        _placement(8, wrong, "şüpheli", anchors=[7]),
        _placement(9, np.linalg.inv(first) @ last, "güvenilir", anchors=[7]),  # çapası ilk kare: doğru yerde
    ]
    samples = collect(placements, {}, truth, times, room, CAMERA)
    assert samples[1].step_error_m == pytest.approx(0.3)
    assert samples[2].step_error_m == pytest.approx(0.0, abs=1e-9)  # şüpheli karenin hatası karışmıyor
    assert samples[2].step_deg == pytest.approx(40.0)
    assert math.isnan(samples[2].position_error_m)  # poz grafiği yok


def _sample(**values: Any) -> Sample:
    nan = math.nan
    base = Sample(0, 0.0, 0, "güvenilir", *(nan,) * 15, (nan,) * 5)
    return replace(base, **values)


def test_the_record_is_written_and_read_back(tmp_path: Path) -> None:
    samples = [
        _sample(id=3, t_s=1.5, turn_dps=12.0, step_error_m=0.02),
        replace(_sample(id=4, depth_error=0.07), verdict="şüpheli", by_distance=(0.05, math.nan, 0.1, 0.2, 0.3)),
    ]
    path = tmp_path / "kareler.csv"
    write(samples, path)
    assert repr(read(path)) == repr(samples)  # nan'lar da yerinde


def test_rank_relation_needs_enough_varying_keyframes() -> None:
    rising = np.arange(MIN_PAIRS, dtype=np.float64)
    assert rho(rising, rising**2) == pytest.approx(1.0)
    assert rho(rising, -rising) == pytest.approx(-1.0)
    assert math.isnan(rho(rising[:-1], rising[:-1]))  # kare az
    assert math.isnan(rho(rising, np.ones_like(rising)))  # hata hiç değişmiyor
    with_unknown = rising.copy()
    with_unknown[0] = math.nan
    assert math.isnan(rho(with_unknown, rising))  # bilinen çift MIN_PAIRS'ten az


def test_the_report_shows_what_the_error_grows_with() -> None:
    noise = np.random.default_rng(1).normal(0.0, 0.001, 20)
    samples = [_sample(id=k, turn_dps=float(k), near_m=1.0, step_error_m=0.01 * k + noise[k]) for k in range(20)]
    lines = report(samples)
    assert not any(line.startswith("**en yakın yüzey") for line in lines)  # hiç değişmeyen koşulun dilimi yok
    assert lines[0].startswith("20 anahtar kare; hükümler: güvenilir 20")
    step_row = next(line for line in lines if line.startswith(f"| {ERRORS[0].label} (cm) |"))
    cells = [cell.strip() for cell in step_row.strip("|").split("|")][1:]
    turn = [factor.field for factor in FACTORS].index("turn_dps")
    assert float(cells[turn]) > 0.9  # hata dönüşle büyüyor
    assert cells[0] == ""  # hız bilinmiyor: boş
    first = lines.index(next(line for line in lines if line.startswith("**dönüş")))
    parts = lines[first + 4 : first + 8]
    errors = [float(part.split("|")[3]) for part in parts]
    assert errors == sorted(errors)
    assert errors[-1] > 5 * errors[0]  # dilimlerde hata dönüşle artıyor
    assert lines[-1].count("(0)") == 5  # derinlik bilinmiyor: uzaklık dilimleri boş
