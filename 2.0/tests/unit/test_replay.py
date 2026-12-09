"""Kayıttan harita (kasif.replay): yapay bir kayıt (dokulu kareler, dönen gimbal) gerçek kare seçiciden, zincirden ve
haritadan geçer. Motor sahte: kutu odanın derinliğini, gimbalin yönleriyle tutarlı pozlarla verir. Harita yerçekimine
göre doğrultulunca zemin ilk kameranın 1,5 m altında yatay durmalı."""

import json
from pathlib import Path

import numpy as np
import pytest

from kasif import config, recording, replay
from kasif.evaluation import camera_rotation
from kasif.fake_engine import FakeEngine
from kasif.selector import LIVE, REPLAY

FRAMES = 120
DEG_PER_FRAME = 0.6  # 18°/s, 30 kare/s: seçicinin dönüş sınırının (30°/s) altında
PITCH = -30.0
HEIGHT = 1.5


def pose(index: int) -> np.ndarray:
    """Kameranın kutu odadaki pozu: odanın ortasında HEIGHT'ta, gimbalin yönüyle (KDA'dan odanın z'si yukarı
    eksenine replay.NED_TO_UP)."""
    out = np.eye(4)
    out[:3, :3] = replay.NED_TO_UP @ camera_rotation(PITCH, DEG_PER_FRAME * index)
    out[:3, 3] = [0.0, 0.0, HEIGHT]
    return out


def record(folder: Path, texture_frames, encode_frames, recording_maker) -> Path:  # type: ignore[no-untyped-def]
    """Yapay uçuş kaydı: dokulu kareler, gimbal 18°/s dönüyor, 30° aşağı bakıyor."""
    images = texture_frames([(2.0 * k, 0.0) for k in range(FRAMES)])
    path: Path = recording_maker(
        folder,
        encode_frames(images),
        yaw=lambda t: DEG_PER_FRAME * t * 30 / 1000,
        pitch=lambda t: PITCH,
        size=(images[0].shape[1], images[0].shape[0]),
    )
    return path


@pytest.fixture
def flight(tmp_path: Path, texture_frames, encode_frames, recording_maker) -> recording.Recording:
    return recording.load(record(tmp_path / "kayit", texture_frames, encode_frames, recording_maker))


@pytest.mark.parametrize("limits", [LIVE, REPLAY])
def test_survey_builds_an_upright_map(flight: recording.Recording, limits) -> None:
    result = replay.survey(flight, FakeEngine(pose), limits, tof=False)
    assert len(result.placements) >= 4
    assert result.map.frames == len(result.placements)
    assert result.verdicts.get("şüpheli", 0) == 0
    assert result.scale == 1.0
    assert result.samples == 0
    points = replay.moved(result.map.mesh(), result.upright).vertices
    heights = np.asarray(points)[:, 2]
    floor = heights[heights < -1.0]
    assert floor.size > 1000
    assert float(np.median(floor)) == pytest.approx(-HEIGHT, abs=0.02)


def test_command_line_writes_and_shows_the_map(
    tmp_path: Path, texture_frames, encode_frames, recording_maker, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    """Komut satırı: haritayı ve özetini data/analiz/harita'ya yazar, istenince gösterir; --ac yazılmış haritayı açar;
    kayıt adı da --ac de yoksa hata."""
    recordings = tmp_path / "data" / "kayitlar"
    record(recordings / "ucus", texture_frames, encode_frames, recording_maker)
    shown: list[Path] = []
    monkeypatch.setattr(replay.config, "load", lambda: config.Paths(tmp_path / "modeller", recordings))
    monkeypatch.setattr("kasif.nested.NestedEngine", lambda models, precision: FakeEngine(pose))
    monkeypatch.setattr(replay, "show", shown.append)
    assert replay.main(["ucus", "--kip", "kayit", "--tofsuz", "--goster"]) == 0
    out = tmp_path / "data" / "analiz" / "harita"
    summary = json.loads((out / "ucus_kayit_tofsuz.json").read_text(encoding="utf-8"))
    assert summary["keyframes"] >= 4
    assert summary["map_frames"] == summary["keyframes"]
    assert summary["camera"] is None  # yapay kaydın kalibrasyonu yok
    assert shown == [out / "ucus_kayit_tofsuz.ply"]
    assert "ucus_kayit_tofsuz.ply" in capsys.readouterr().out
    assert replay.main(["--ac", str(out / "ucus_kayit_tofsuz.ply")]) == 0
    assert shown[-1] == out / "ucus_kayit_tofsuz.ply"
    with pytest.raises(SystemExit):
        replay.main([])
