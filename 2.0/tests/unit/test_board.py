"""Kalkış tahtası ölçü aleti olarak (kasif.board): kameranın tahtaya göre yeri yapay karelerde (tests/conftest.py,
BoardCamera: yeri bilinen kamera) bulunur; durma, yer değişimi ve ToF farkı bilinen sayılardan."""

import json
import math
from pathlib import Path
from types import SimpleNamespace

import av
import cv2
import numpy as np
import pytest

from kasif import board, config
from kasif.calibration import Place
from kasif.source import Frame


def frame(index: int, gray: np.ndarray, tof: float | None = None, usable: bool = True) -> Frame:
    rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    picture = av.VideoFrame.from_ndarray(rgb, format="rgb24") if usable else None
    return Frame(index, 1000.0 + 100.0 * index, False, usable, picture, None, (0.0, -90.0, 0.0), None, 1.5, tof)


def sighting(t: float, x: float, y: float, distance: float, tof: float | None = None) -> board.Sighting:
    return board.Sighting(t, int(t * 10), 40, Place(x, y, distance, 0.0, 0.2), tof, None)


def test_sightings_find_the_camera_on_the_board(board_camera) -> None:
    """Kamera tahtanın önünde bilinen yerlerde: 450 mm'de ortada, 10 mm sağda, 500 mm'de; görüntüsüz kare atlanır,
    zaman ilk kareye göre."""
    spots = [(0.0, 0.0, 450.0), (10.0, 0.0, 450.0), (0.0, 0.0, 500.0)]
    frames = [
        frame(k, board_camera.render(*board_camera.facing(*spot)), tof=spot[2] / 1000) for k, spot in enumerate(spots)
    ]
    frames.insert(1, frame(9, np.zeros((360, 640), np.uint8), usable=False))
    found = board.sightings(frames, board_camera.matrix, np.zeros(5))
    assert [s.index for s in found] == [0, 1, 2]
    assert [s.t for s in found] == pytest.approx([0.0, 0.1, 0.2])
    for s, (x, y, distance) in zip(found, spots, strict=True):
        assert s.place.x_mm == pytest.approx(x, abs=1.0)
        assert s.place.y_mm == pytest.approx(y, abs=1.0)
        assert s.place.distance_mm == pytest.approx(distance, abs=1.0)
        assert s.corners >= 20
    assert len(board.sightings(frames, board_camera.matrix, np.zeros(5), step=2)) == 2


def test_hover_shift_and_tof() -> None:
    """Durma: yatay ve dikey oynama; başa dönüş: ortalamaların farkı; ToF − tahta."""
    still = [sighting(0.0, 0.0, 0.0, 1000.0, 1.0), sighting(1.0, 3.0, 4.0, 1010.0, 1.1), sighting(2.0, 0.0, 0.0, 990.0)]
    summary = board.hover(still)
    assert summary.count == 3
    assert summary.horizontal_range == pytest.approx(5.0)
    assert summary.vertical_range == pytest.approx(20.0)
    assert summary.mean == pytest.approx((1.0, 4 / 3, 1000.0))
    later = [sighting(10.0, 20.0, 0.0, 1050.0), sighting(11.0, 22.0, 0.0, 1050.0)]
    assert board.shift(still, later) == pytest.approx((20.0, -4 / 3, 50.0))
    assert board.within(still + later, 0.5, 10.5) == still[1:] + later[:1]
    median, p90, count = board.tof_offset(still)
    assert count == 2
    assert median == pytest.approx(45.0)  # 0 ve 90 mm
    assert p90 == pytest.approx(81.0)
    assert math.isnan(board.tof_offset(later)[0])
    with pytest.raises(ValueError, match="en az iki"):
        board.hover(still[:1])


def test_main_reports_hover_and_return(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys, board_camera) -> None:
    """Komut satırı: kaydın karelerinde tahta; durma ve başa dönüş istenince yazılır; sonuç data/analiz/tahta'da."""
    spots = [(0.0, 0.0, 450.0), (2.0, 0.0, 452.0), (0.0, 0.0, 470.0), (1.0, 0.0, 470.0)]
    frames = [frame(9, np.zeros((360, 640), np.uint8), usable=False)]
    frames += [frame(k, board_camera.render(*board_camera.facing(*spot))) for k, spot in enumerate(spots)]
    rec = SimpleNamespace(events=[{"type": "hello", "drone_id": "test-01"}])
    monkeypatch.setattr(board.config, "load", lambda: config.Paths(tmp_path / "m", tmp_path / "data" / "kayitlar"))
    monkeypatch.setattr(board.recording, "load", lambda path: rec)
    monkeypatch.setattr(board, "RecordingSource", lambda r: iter(frames))
    monkeypatch.setattr(board.calibration, "find", lambda drone, size: tmp_path / f"{drone}_{size[0]}x{size[1]}.json")
    monkeypatch.setattr(board.calibration, "load", lambda path: (board_camera.matrix, np.zeros(5)))
    assert board.main(["kayit", "--durma", "0", "0.25", "--donus", "0", "0.15", "0.15", "1"]) == 0
    out = capsys.readouterr().out
    assert "tahta 4 karede" in out
    assert "durma (3 kare)" in out
    assert "başa dönüş" in out
    written = json.loads((tmp_path / "data" / "analiz" / "tahta" / "kayit.json").read_text(encoding="utf-8"))
    assert len(written["sightings"]) == 4
    assert written["shift_mm"][2] == pytest.approx(19.0, abs=1.0)
    monkeypatch.setattr(board.calibration, "find", lambda drone, size: None)
    assert board.main(["kayit"]) == 1
