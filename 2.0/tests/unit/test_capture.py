"""kasif.capture: kayıt anahtarı (kayıt I-kareyle başlar, hello her kayda yazılır, kapalıyken hiçbir şey yazılmaz) ve
tahta denetimi (duran bakış, bölge ve eğiklik sayımı, kameranın tahtaya göre yeri). Tahta, yeri bilinen bozulmasız bir
kameradan çizilir (tests/conftest.py, BoardCamera); denetim o yeri bulmalı."""

import json
from pathlib import Path

import numpy as np
import pytest

from kasif import calibration, protocol, recording
from kasif.capture import BoardWatch, RecordingSwitch, height_line, positioning_line

T0 = 1_700_000_000_000


def header(payload: bytes, index: int, keyframe: bool) -> protocol.VideoHeader:
    t = T0 + 33 * index
    return protocol.VideoHeader(protocol.CODEC_H264, keyframe, 64, 48, t, t + 40, len(payload), seq=index)


def test_recording_starts_at_a_keyframe_and_carries_hello(tmp_path: Path, encode_h264) -> None:
    """Kayıt, bağlantıdan sonra açılır: hello önceden gelmişti, yine de kayda yazılır. Kayıt açılınca ilk I-kareye
    kadarki kareler atılır (çözülemezler). Kayıt kapalıyken gelen hiçbir şey yazılmaz."""
    packets = encode_h264(30)  # her 12 karede bir I-kare
    switch = RecordingSwitch()
    switch.message({"type": "hello", "role": "bridge", "drone_id": "mini3-01"}, T0 - 50.0)
    switch.packet(header(packets[0], 0, True), packets[0], T0)  # kayıt yok
    rec = switch.start(tmp_path, {"host": "10.0.0.2"})
    for index in range(3, 30):
        switch.packet(header(packets[index], index, index % 12 == 0), packets[index], T0 + 33 * index)
        if index % 10 == 0:
            switch.message({"type": "telem", "t": T0 + 33 * index, "gimbal": [0.0, -30.0, 0.0]}, T0 + 33 * index)
            switch.clock(protocol.ClockSample(T0 + 33 * index, -200.0, 12.0))
    assert switch.stop() is rec
    switch.packet(header(packets[24], 30, True), packets[24], T0 + 2000)  # kayıt bitti
    copy = recording.load(rec.path)
    assert copy.warnings == []
    assert copy.packets is not None
    assert len(copy.packets.size) == 18  # 12'den 29'a
    assert bool(copy.packets.keyframe[0])
    assert [event["drone_id"] for event in copy.events if event.get("type") == "hello"] == ["mini3-01"]
    assert len(copy.telemetry) == 2
    assert len(copy.clock.t_pc) == 2
    assert switch.stop() is None  # kayıt yokken bitirmek zararsız


def test_still_views_are_counted_by_region_and_tilt_while_recording(board_camera) -> None:
    """Aynı görüntü 100 ms arayla iki kez: ikincisi duruyor. Sayım yalnız kayıt sürerken; sağ kenarı geride bir tahta
    "sağ kenar" sayılır, ortası görüntünün ortasında."""
    watch = BoardWatch()
    image = board_camera.render(*board_camera.turned(35.0, 450.0))
    first = watch.look(image, 0.0, counting=True)
    assert len(first.ids) == 40
    assert not first.still  # karşılaştıracak önceki bakış yok
    assert watch.look(image, 100.0, counting=True).still
    assert watch.still == 1
    assert watch.cells[1, 1] == 1
    assert watch.cells.sum() == 1
    assert watch.tilts == {(-1, 0): 0, (1, 0): 1, (0, -1): 0, (0, 1): 0}
    assert watch.look(image, 200.0, counting=False).still
    assert watch.still == 1  # kayıt yokken sayılmaz
    watch.reset()
    assert (watch.still, int(watch.cells.sum()), sum(watch.tilts.values())) == (0, 0, 0)


def test_moving_or_late_views_are_not_still(board_camera) -> None:
    """Tahta 100 ms'de 5 mm (~5 px) kaydıysa duruyor sayılmaz; iki bakış arasında kareler kaybolduysa da (400 ms)."""
    watch = BoardWatch()
    rotation, translation = board_camera.facing(0.0, 0.0, 450.0)
    moved = board_camera.render(rotation, translation + np.array([5.0, 0.0, 0.0]))  # tahta 5 mm sağa
    watch.look(board_camera.render(rotation, translation), 0.0, counting=True)
    assert not watch.look(moved, 100.0, counting=True).still
    assert not watch.look(moved, 500.0, counting=True).still
    assert not watch.due(550.0)
    assert watch.due(600.0)
    assert watch.still == 0


def test_place_of_a_known_camera(board_camera) -> None:
    """Kamera tahtanın ortasından 20 mm sağda, 10 mm yukarıda, 450 mm önünde, dik bakıyor: yarım milimetre içinde
    bulunur. 35° eğik bakışta açı ve yer de (karar 0008'in beklentisi: 1 m'den 0,5–1 cm ve 0,5°)."""
    watch = BoardWatch()
    image = board_camera.render(*board_camera.facing(20.0, -10.0, 450.0))
    assert watch.look(image, 0.0, counting=False).place is None  # kalibrasyon yok
    watch.camera = (board_camera.matrix, np.zeros(5))
    place = watch.look(image, 100.0, counting=False).place
    assert place is not None
    assert place.x_mm == pytest.approx(20.0, abs=1.0)
    assert place.y_mm == pytest.approx(-10.0, abs=1.0)
    assert place.distance_mm == pytest.approx(450.0, abs=1.0)
    assert place.angle_deg < 0.5
    assert place.error_px < 0.2
    tilted = watch.look(board_camera.render(*board_camera.turned(35.0, 450.0)), 200.0, counting=False).place
    assert tilted is not None
    assert tilted.angle_deg == pytest.approx(35.0, abs=0.5)
    assert tilted.x_mm == pytest.approx(-450.0 * np.sin(np.radians(35.0)), abs=2.0)  # kamera tahtanın solunda kalır
    assert tilted.distance_mm == pytest.approx(450.0 * np.cos(np.radians(35.0)), abs=2.0)
    blank = np.full((board_camera.size[1], board_camera.size[0]), 110, np.uint8)
    assert watch.look(blank, 300.0, counting=False).place is None  # tahta yok


def test_calibration_file_is_found_by_drone_and_size(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calibration, "FOLDER", tmp_path)
    path = calibration.file_for(calibration.drone_name("mini3/01"), (1280, 720))
    assert path == tmp_path / "mini3_01_1280x720.json"
    assert calibration.drone_name(None) == "drone"
    assert calibration.find("mini3/01", (1280, 720)) is None  # dosya yok: motor Nested'in kamerasıyla çalışır
    content = {"fx": 963.0, "fy": 961.1, "cx": 642.4, "cy": 370.7, "distortion": [0.035, 0.012, 0.0018, 0.0001, -0.08]}
    path.write_text(json.dumps(content), encoding="utf-8")
    assert calibration.find("mini3/01", (1280, 720)) == path
    assert calibration.find("mini3/01", (640, 480)) is None  # başka boyun kalibrasyonu yok
    matrix, distortion = calibration.load(path)
    assert matrix.tolist() == [[963.0, 0.0, 642.4], [0.0, 961.1, 370.7], [0.0, 0.0, 1.0]]
    assert distortion.tolist() == content["distortion"]


def test_height_line_shows_tof_and_barometer() -> None:
    """Uçuşta yüksekliği ayarlamak için ToF ve barometrik yükseklik; DJI ToF'u kullanmıyorsa ya da telemetri yoksa bunu
    yazar."""
    both = protocol.telemetry({"type": "telem", "t": T0, "alt": 1.43, "tof": 1.2})
    assert height_line(both) == "Yükseklik: ToF 1,2 m · barometre 1,4 m (kalkışa göre)"
    without = protocol.telemetry({"type": "telem", "t": T0, "alt": -0.3, "tof": None})
    assert height_line(without) == "Yükseklik: ToF yok · barometre -0,3 m (kalkışa göre)"
    assert height_line(None) == "Yükseklik: telemetri yok"


def test_positioning_line_shows_mode_and_satellites() -> None:
    """Dışarıdaki ölçümün hangi kipte yapıldığı: uçuş kipi, uydu sayısı ve GPS sinyali; bilinmeyen değer "?"."""
    sample = protocol.telemetry({"type": "telem", "t": T0, "mode": "Tripod", "sats": 29, "gps_level": 5})
    assert positioning_line(sample) == "Konumlama: kip Tripod · 29 uydu · GPS sinyali 5"
    bare = protocol.telemetry({"type": "telem", "t": T0})
    assert positioning_line(bare) == "Konumlama: kip ? · ? uydu · GPS sinyali ?"
    assert positioning_line(None) == "Konumlama: telemetri yok"
