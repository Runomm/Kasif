"""Kalite testi (kasif.quality), sahte motorla: kusursuz motorda bütün hatalar sıfır çıkmalı; uçuş tarafı telemetriden
yön, yükseklik ve dönüş hızını doğru çıkarmalı; özet, ikiz grupları ve tablo doğru kurulmalı."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest

from kasif import config, evaluation, quality, recording, tum
from kasif.engine import Engine, Floats
from kasif.fake_engine import FakeEngine, Orbit, Room

ENU_TO_NED = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])  # x doğu, y kuzey, z yukarı → KDA


def climbing(index: int) -> Floats:
    """Orbit gibi döner, her karede 5 cm yükselir."""
    pose = Orbit()(index)
    pose[2, 3] += 0.05 * index
    return pose


@dataclass
class TruthSource:
    """Gerçek değeri sahte motorla aynı sanal odadan gelen kaynak (TUM'un yerine)."""

    count: int = 12
    size: tuple[int, int] = (64, 48)  # genişlik, yükseklik

    def __len__(self) -> int:
        return self.count

    def image(self, index: int) -> np.ndarray:
        return np.zeros((self.size[1], self.size[0], 3), np.uint8)

    def intrinsics(self) -> Floats:
        width, height = self.size
        focal = 0.75 * width  # sahte motorun varsayılan odağıyla aynı görüş açısı
        return np.array([[focal, 0.0, width / 2], [0.0, focal, height / 2], [0.0, 0.0, 1.0]])

    def pose(self, index: int) -> Floats | None:
        return Orbit()(index)

    def depth_image(self, index: int) -> np.ndarray | None:
        return Room().depth(Orbit()(index), self.intrinsics(), self.size)

    def attitude(self, index: int) -> Floats | None:
        return None

    def height(self, index: int) -> float | None:
        return None

    def speed(self, index: int) -> float | None:
        return 40.0 if index % 4 == 1 else 5.0  # her dördüncü kare bulanık sayılsın


def test_perfect_engine_has_no_error_against_truth() -> None:
    scores = quality.evaluate(FakeEngine(Orbit()), TruthSource(), list(range(12)), size=4, shared=2)
    assert [s.ids for s in scores] == [[0, 1, 2, 3], [2, 3, 4, 5], [4, 5, 6, 7], [6, 7, 8, 9], [8, 9, 10, 11]]
    for s in scores:
        assert s.position_m == pytest.approx(0.0, abs=1e-9)
        assert s.rotation_deg == pytest.approx(0.0, abs=1e-4)
        assert s.best_scale == pytest.approx(1.0)
        assert s.depth_ratio == pytest.approx(1.0, abs=0.02)  # yalnız çözünürlük farkı
        assert s.depth_rel < 0.05
        assert s.step_m == pytest.approx(0.0, abs=1e-9)
        assert s.thickness_m < 0.01
        assert s.focal_px == pytest.approx(0.75 * 504)
        assert math.isnan(s.gimbal_deg)
    assert math.isnan(scores[0].consistency_m)  # ilk pencerenin öncülü yok
    assert scores[1].consistency_m == pytest.approx(0.0, abs=1e-9)
    # yörünge her karede 15° döner, ama kamera 20° aşağı baktığından bakış ekseni arccos(cos²20·cos15 + sin²20) döner
    tilt, turn = np.radians(20.0), np.radians(15.0)
    step = np.degrees(np.arccos(np.cos(tilt) ** 2 * np.cos(turn) + np.sin(tilt) ** 2))
    assert scores[0].frames[1]["speed"] == 40.0
    assert scores[0].frames[1]["nearest"] == pytest.approx(step)
    assert len(quality.evaluate(FakeEngine(Orbit()), TruthSource(), list(range(12)), size=4, limit=2)) == 2


def test_flight_metrics_agree_with_matching_telemetry() -> None:
    poses = [climbing(i) for i in range(6)]
    flight = quality.FlightSource(
        images=[np.zeros((48, 64, 3), np.uint8)] * 6,
        attitudes=[ENU_TO_NED @ p[:3, :3] for p in poses],
        heights=[float(p[2, 3]) for p in poses],
        speeds=[10.0] * 6,
    )
    assert len(flight) == 6
    assert flight.pose(0) is None
    assert flight.depth_image(0) is None
    scores = quality.evaluate(FakeEngine(climbing), flight, list(range(6)), size=4, shared=2)
    for s in scores:
        assert s.gimbal_deg == pytest.approx(0.0, abs=1e-4)
        assert s.vertical_m == pytest.approx(0.0, abs=1e-9)
        assert math.isnan(s.position_m)
    wrong = quality.FlightSource(flight.images, flight.attitudes, [1.5] * 6, flight.speeds)  # yükseklik değişmiyor
    assert quality.evaluate(FakeEngine(climbing), wrong, list(range(6)), size=4)[0].vertical_m > 0.05


def test_flight_source_reads_telemetry(tmp_path: Path, recording_maker, encode_h264) -> None:
    t0 = 1_700_000_000_000.0
    folder = recording_maker(
        tmp_path / "kayit", encode_h264(60), t0=t0, yaw=lambda t: 30.0 * t / 1000, pitch=lambda t: -20.0
    )
    lines = (folder / "telemetry.jsonl").read_text(encoding="utf-8").splitlines()
    with_alt = [json.dumps(json.loads(line) | {"alt": 1.0 + (json.loads(line)["t"] - t0) / 10_000}) for line in lines]
    (folder / "telemetry.jsonl").write_text("\n".join(with_alt) + "\n", encoding="utf-8")
    session = recording.load(folder)
    source = quality.flight_source([np.zeros((4, 4, 3), np.uint8)] * 2, [t0 + 1000.0, t0 + 1e9], session)
    attitude = source.attitude(0)
    assert attitude is not None
    assert np.allclose(attitude, evaluation.camera_rotation(-20.0, 30.0), atol=1e-3)
    assert source.speed(0) == pytest.approx(30.0, abs=0.5)  # 30°/s dönüş
    assert source.height(0) == pytest.approx(1.1, abs=0.01)
    assert source.attitude(1) is None
    assert source.speed(1) is None
    assert source.height(1) is None


def make_score(ids: list[int], frames: list[dict[str, float]], **values: float) -> quality.Score:
    return quality.Score(ids, 1.0, 5.0, 1.0, frames=frames, **values)


def test_twins_groups_blurred_frames() -> None:
    frames = [
        {"speed": 5.0, "nearest": 10.0, "position": 9.0},  # ilk kare: sayılmaz
        {"speed": 5.0, "nearest": 30.0, "position": 0.01},
        {"speed": 50.0, "nearest": 10.0, "position": 0.02},
        {"speed": 50.0, "nearest": 35.0, "position": 0.5},
        {"speed": math.nan, "nearest": 35.0, "position": 0.5},  # hızı bilinmiyor: sayılmaz
    ]
    groups = quality.twins([make_score([0, 1, 2, 3, 4], frames)])
    assert groups["net"] == {
        "count": 1.0,
        "position": 0.01,
        "rotation": pytest.approx(math.nan, nan_ok=True),
        "gimbal": pytest.approx(math.nan, nan_ok=True),
    }
    assert groups["bulanık, ikizli"]["position"] == 0.02
    assert groups["bulanık, tek"]["position"] == 0.5


def test_summary_report_and_table() -> None:
    scores = [make_score([0, 1], [], position_m=0.02), make_score([1, 2], [], position_m=0.04)]
    summary = quality.summarize(scores)
    assert summary["windows"] == 2.0
    assert summary["position_m"] == pytest.approx(0.03)
    assert math.isnan(summary["gimbal_deg"])
    assert summary["peak_gb"] == 5.0
    assert summary["seconds_p95"] == pytest.approx(1.0)
    report = quality.report({"masa n2": scores})
    assert set(report["masa n2"]) == {"summary", "twins", "scores"}
    text = quality.table({"masa n2": scores})
    assert "masa n2" in text
    assert "3.0" in text
    assert "—" in text


def test_run_all_covers_every_configuration(tmp_path: Path, recording_maker, encode_h264, tum_maker) -> None:
    data = tmp_path / "data"
    for name in quality.TUM_SEQUENCES.values():
        tum_maker(data / "veri_setleri" / "tum" / name, frames=12)
    cache = data / quality.CACHE
    cache.parent.mkdir(parents=True)
    t0 = 1_700_000_000_000.0
    meta = np.array([[i, t0 + 500.0 * i] for i in range(5)])
    np.savez(cache, rgb=np.zeros((5, 8, 12, 3), np.uint8), meta=meta)
    recording_maker(data / "kayitlar" / quality.FLIGHT, encode_h264(90), t0=t0)
    built: list[str] = []

    def make_engine(precision: str) -> Engine:
        built.append(precision)
        sequence = tum.load(data / "veri_setleri" / "tum" / quality.TUM_SEQUENCES["masa"])
        return FakeEngine(lambda i: sequence.pose(i) if sequence.pose(i) is not None else np.eye(4))

    results = quality.run_all(make_engine, data, quick=True, fp32=True)
    assert built == ["bf16", "fp32"]
    expected = {
        "masa n3",
        "masa n6 kamera",
        "masa n4 yavaş",
        "360 n6 adım40",
        "uçuş n3",
        "uçuş n3 kamera",  # Mini 3'ün kalibrasyonu (depodaki kalibrasyon/mini3-01_1280x720.json)
        "masa n3 fp32",
        "masa n4 fp32",
    }
    assert expected <= set(results)
    slow = [frame["speed"] for score in results["masa n4 yavaş"] for frame in score.frames]
    assert slow  # yapay dizide kamera optik ekseni çevresinde döner: bakış yönü değişmez, her kare yavaş
    assert max(slow) < quality.BLUR_DEG_S
    assert all(len(scores) <= quality.QUICK_LIMIT for scores in results.values())


def test_run_all_skips_missing_data(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    results = quality.run_all(lambda precision: FakeEngine(Orbit()), tmp_path, fp32=True)
    assert results == {}
    assert "atlandı" in caplog.text


def test_main_writes_the_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(quality.config, "load", lambda: config.Paths(tmp_path / "m", tmp_path / "data" / "kayitlar"))
    monkeypatch.setattr(
        quality, "run_all", lambda make_engine, data, quick, fp32: {"masa n3": [make_score([0, 1, 2], [])]}
    )
    assert quality.main(["--hizli"]) == 0
    written = list((tmp_path / "data" / "kalite_testi").glob("*/sonuc.json"))
    assert len(written) == 1
    assert "masa n3" in json.loads(written[0].read_text(encoding="utf-8"))
    assert "masa n3" in capsys.readouterr().out
