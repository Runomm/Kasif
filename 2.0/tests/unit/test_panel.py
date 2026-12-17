"""Sade arayüz (kasif.panel): üstten harita çizimi, durum satırları, emniyet şeridi, pencere ve komut satırı. Canlı hat
yapay kayıtla ve sahte motorla çalışır (test_station'daki gibi)."""

from __future__ import annotations

import dataclasses
import gc
import json
import math
import threading
import time
import tkinter
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from kasif import config, engine_process, panel, protocol, recording, replay, station
from kasif.advisor import Advice
from kasif.evaluation import camera_rotation
from kasif.fake_engine import FakeEngine
from kasif.safety import Finding, Verdict, Watch
from kasif.source import RecordingSource

FRAMES = 120
DEG_PER_FRAME = 0.6
PITCH = -30.0
HEIGHT = 1.5
SCALE = panel.MAP_SIZE[0] / (2 * panel.MAP_SPAN_M)  # piksel / m


def pose(index: int) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3] = replay.NED_TO_UP @ camera_rotation(PITCH, DEG_PER_FRAME * index)
    out[:3, 3] = [0.0, 0.0, HEIGHT]
    return out


def make_flight(folder: Path, texture_frames: Any, encode_frames: Any, recording_maker: Any) -> Path:
    images = texture_frames([(2.0 * k, 0.0) for k in range(FRAMES)])
    path: Path = recording_maker(
        folder,
        encode_frames(images),
        yaw=lambda t: DEG_PER_FRAME * t * 30 / 1000,
        pitch=lambda t: PITCH,
        size=(images[0].shape[1], images[0].shape[0]),
    )
    return path


def at(x: float, y: float) -> tuple[int, int]:
    """Haritadaki (doğu, kuzey) noktanın pikseli (satır, sütun); drone (0, 0)'da."""
    return round(panel.MAP_SIZE[1] / 2 - y * SCALE), round(panel.MAP_SIZE[0] / 2 + x * SCALE)


def test_overview_draws_layer_path_revisit_and_drone() -> None:
    wall = np.array([[x, 2.0, HEIGHT] for x in np.linspace(-1.0, 1.0, 21)])  # drone'un katmanında: açık
    floor = np.array([[1.0, -1.0, 0.0]])  # zemin, katmanın altında: koyu
    path = np.array([[0.0, -2.0, HEIGHT], [0.0, 0.0, HEIGHT]])
    image = panel.overview(np.vstack([wall, floor]), path, (0.0, 0.0, HEIGHT), 90.0, revisit=(0.0,))
    assert image.shape == (panel.MAP_SIZE[1], panel.MAP_SIZE[0], 3)
    assert tuple(image[at(0.0, 2.0)]) == (235, 235, 235)
    assert tuple(image[at(1.0, -1.0)]) == (90, 90, 90)
    north = image[at(0.0, 0.8)]  # yeniden bakılacak yön kuzey: sarı ışın
    assert north[2] > 200
    assert north[1] > 150
    assert north[0] < 80
    nose = image[at(0.3, 0.0)]  # drone doğuya bakıyor: yeşil üçgenin burnu sağda
    assert nose[1] > 150
    assert nose[0] < 120
    assert nose[2] < 120


def test_overview_without_position_centers_on_the_path() -> None:
    path = np.array([[5.0, 5.0, 1.0], [6.0, 5.0, 1.0]])
    image = panel.overview(np.array([[6.0, 7.0, 1.0]]), path, None, None)
    assert tuple(image[at(0.0, 2.0)]) == (235, 235, 235)  # nokta yolun sonundan 2 m kuzeyde
    empty = panel.overview(np.zeros((0, 3)), np.zeros((0, 3)), None, None)
    assert empty.shape == image.shape


def status(**changes: Any) -> station.Status:
    message = {"type": "telem", "t": 1000.0, "tof": 1.25, "alt": 1.4, "bat": 80.0, "vel": [0.3, 0.4, 0.0]}
    sample = protocol.telemetry(message)
    base = station.Status(
        t=1100.0,
        frames=300,
        keyframes=6,
        mapped=5,
        queue=1,
        frame_age_ms=40.0,
        telemetry_age_ms=100.0,
        map_age_ms=900.0,
        wait_ms=300.0,
        work_ms=950.0,
        parts_ms=(700.0, 200.0, 50.0),
        lost_ms=900.0,
        verdict="güvenilir",
        problems=(),
        revisit=(),
        segments=1,
        loops=2,
        weak=0,
        bridges=0,
        rejected={"dönüş": 3},
        engine_errors=0,
        scale=1.17,
        position=(0.0, 0.0, HEIGHT),
        heading_deg=0.0,
        telemetry=sample,
        finished=False,
        error=None,
    )
    return dataclasses.replace(base, **changes)


def test_status_lines_use_turkish_decimals() -> None:
    lines = panel.status_lines(status(), turn_dps=12.0)
    assert len(lines) == 5
    assert "telemetri 0,1 s" in lines[0]
    assert "batarya 80%" in lines[0]
    assert "ToF 1,25 m" in lines[1]
    assert "hız 0,5 m/s" in lines[1]
    assert "dönüş 12°/s" in lines[1]
    assert "5/6 anahtar kare" in lines[2]
    assert "zincir 0,7" in lines[2]
    assert "ölçek 1,17" in lines[3]
    assert "dönüş 3" in lines[4]
    unknown = panel.status_lines(status(telemetry=None, telemetry_age_ms=math.inf))
    assert "telemetri —" in unknown[0]


def test_banner_and_notes() -> None:
    calm = Verdict("tamam", (), None, None, True)
    assert panel.banner(calm) == ("TAMAM", panel.LEVEL_COLORS["tamam"])
    findings = (Finding("dur", "bağlantı", "Bağlantı koptu."), Finding("uyarı", "karanlık", "Karanlık."))
    verdict = Verdict("dur", findings, None, None, True)
    assert panel.banner(verdict) == ("DUR: Bağlantı koptu.", panel.LEVEL_COLORS["dur"])
    text = panel.notes(verdict, [Advice("yavaş dön", "Yavaş dön.")])
    assert text == "• Karanlık.\n→ Yavaş dön."


@pytest.fixture
def running(tmp_path: Path, texture_frames, encode_frames, recording_maker) -> Any:  # type: ignore[no-untyped-def]
    rec = recording.load(make_flight(tmp_path / "kayit", texture_frames, encode_frames, recording_maker))
    pace = station.Pace(speed=40.0)
    plain = station.Settings(carry=False)  # sentetik kayıtta ToF yok: ilk bayrağı beklemeden çizilsin
    line = station.Station(FakeEngine(pose), pace.now, station.RecordedTelemetry(rec, pace.now), settings=plain)
    runner = station.Runner(line, pace.frames(RecordingSource(rec))).start()
    assert runner.wait(timeout_s=60.0)
    watch = Watch(line)
    yield panel.Dashboard(line, watch)
    runner.stop()


def test_dashboard_view_from_a_running_station(running: panel.Dashboard) -> None:
    view = running.view()
    assert view.banner[0]
    assert len(view.lines) == 5
    assert view.preview is not None
    assert view.preview.shape == (panel.PREVIEW[1], panel.PREVIEW[0], 3)
    assert view.map.shape == (panel.MAP_SIZE[1], panel.MAP_SIZE[0], 3)
    assert int(view.map.max()) == 235  # haritada drone'un katmanında engel var
    points, path = running.station.overview()
    assert len(points) > 100
    assert len(path) == running.station.status().mapped
    again, _ = running.station.overview()
    assert again is points  # harita değişmedi: önbellekten


def test_window_builds_and_refreshes(running: panel.Dashboard, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pencere kurulur ve yenilenir; canlıda otopilotun satırı: düğmeler keşfi başlatır ve bırakır (sahte otopilot).
    Modülde tek Tk penceresi: kapatılıp yeniden açılan Tk bu bilgisayarda Tcl'yi bulamıyor."""
    monkeypatch.setattr(panel, "Autopilot", FakeAutopilot)
    running.pilot = panel.Pilot(running.station, running.watch, object())  # type: ignore[arg-type]
    try:
        root = tkinter.Tk()
    except tkinter.TclError as error:
        pytest.skip(f"pencere açılamıyor: {error}")
    root.withdraw()
    try:
        controls = panel.build(root, running)
        root.update()
        assert str(controls.banner["text"])
        assert str(controls.status["text"]).startswith("Otopilot: kapalı")
        assert "anahtar kare" in str(controls.status["text"])
        assert controls.start is not None
        assert controls.release is not None
        assert controls.said is not None
        controls.start.invoke()
        assert str(controls.said["text"]) == "Keşif başladı: 360 kipi, 5 dakika."
        controls.release.invoke()
        assert str(controls.said["text"]) == "Otopilot bırakıldı: kumanda yönetiyor."
    finally:
        root.destroy()
        gc.collect()  # Tk görüntüleri ana iş parçacığında silinsin (başka iş parçacığında Tk hata verir)


class FakeAutopilot:
    """Otopilotun yerine: başlatılınca bir şey uçurmaz, bırakılınca biter (pencerenin mantığı sınansın)."""

    def __init__(self, station: Any, watch: Any, link: Any, *, duration_s: float, mode: str, journal: Any) -> None:
        self.duration_s, self.mode, self.journal = duration_s, mode, journal
        self.done = threading.Event()
        self.state, self.result = "tarama: bakış 1/25", None

    def start(self) -> FakeAutopilot:
        return self

    def stop(self) -> None:
        self.result = "durduruldu"
        self.done.set()


def test_pilot_starts_and_releases_the_autopilot(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(panel, "Autopilot", FakeAutopilot)
    assert panel.Pilot(None, None, None).start("360", 5.0) == "Otopilot yalnız canlıda."  # type: ignore[arg-type]
    pilot = panel.Pilot(None, None, object(), tmp_path / "otopilot.jsonl")  # type: ignore[arg-type]
    assert pilot.summary() == "Otopilot: kapalı"
    assert pilot.stop() == "Otopilot uçmuyor."
    assert "0,5–30" in pilot.start("360", 45.0).replace(".", ",")
    assert pilot.start("curious", 2.5) == "Keşif başladı: curious kipi, 2.5 dakika."
    assert pilot.current is not None
    assert (pilot.current.duration_s, pilot.current.mode) == (150.0, "curious")  # type: ignore[attr-defined]
    assert pilot.flying
    assert pilot.summary() == "Otopilot: tarama: bakış 1/25"
    assert pilot.start("360", 5.0) == "Otopilot zaten uçuyor."
    assert pilot.stop() == "Otopilot bırakıldı: kumanda yönetiyor."
    assert not pilot.flying
    assert pilot.summary() == "Otopilot: durduruldu"


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        ([], "bir kayıt adı ya da --canli"),
        (["kayit", "--canli", "1.2.3.4"], "ikisi birden değil"),
        (["--canli", "1.2.3.4", "--olc"], "--olc yalnız kayıtla"),
        (["--canli", "1.2.3.4", "--ozet"], "--ozet yalnız kayıtla"),
    ],
)
def test_command_line_needs_exactly_one_source(argv: list[str], message: str, capsys: Any) -> None:
    with pytest.raises(SystemExit):
        panel.main(argv)
    assert message in capsys.readouterr().err


class StartedEngine(FakeEngine):
    def start(self) -> None:
        pass


def test_run_wires_recording_station_watch_and_window(
    tmp_path: Path, texture_frames: Any, encode_frames: Any, recording_maker: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_flight(tmp_path / "kayitlar" / "ucus", texture_frames, encode_frames, recording_maker)
    paths = config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar")
    monkeypatch.setattr(config, "load", lambda *args: paths)
    monkeypatch.setattr(engine_process, "EngineProcess", lambda spec: StartedEngine(pose))
    seen: dict[str, Any] = {}

    def fake_window(dashboard: panel.Dashboard, close: Any) -> None:
        deadline = time.monotonic() + 30.0
        while dashboard.station.status().mapped < 2 and time.monotonic() < deadline:
            time.sleep(0.05)
        seen["view"] = dashboard.view()
        close()

    assert panel.run("ucus", None, 40.0, False, open_window=fake_window) == 0
    assert seen["view"].map.shape == (panel.MAP_SIZE[1], panel.MAP_SIZE[0], 3)


def test_review_sums_up_a_live_flight(
    tmp_path: Path,
    texture_frames: Any,
    encode_frames: Any,
    recording_maker: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: Any,
) -> None:
    """Uçuştan sonraki özet: hattın günlüğünden kararlar ve tutmayan denetimler, emniyetin günlüğünden düzeylerde geçen
    süre (son karar hattın son satırına dek sürer), telemetride çubukların ve konum kaynağının payı."""
    folder = make_flight(tmp_path / "kayitlar" / "ucus", texture_frames, encode_frames, recording_maker)
    path = folder / "telemetry.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows[:10]:
        row |= {"rc": [0.0, 0.0, 0.0, 0.0], "pos_src": "MVO"}
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    base = {
        "frames": 0,
        "keyframes": 0,
        "queue": 0,
        "wait_ms": 0.0,
        "work_ms": 900.0,
        "map_age_ms": 100.0,
        "rejected": {},
        "verdict": "güvenilir",
        "problems": [],
    }
    status = [
        base | {"t": 0.0, "mapped": 0},
        base | {"t": 500.0, "mapped": 1},
        base | {"t": 1000.0, "mapped": 2, "verdict": "şüpheli", "problems": ["hız", "yatay"]},
        base | {"t": 4000.0, "mapped": 2},
    ]
    (folder / "izleme.jsonl").write_text("".join(json.dumps(row) + "\n" for row in status), encoding="utf-8")
    verdicts = [
        {"t": 0.0, "level": "tamam", "findings": [], "advice": [], "command": None, "stops": 0},
        {
            "t": 1000.0,
            "level": "dur",
            "findings": [["dur", "görüntü", "…"], ["uyarı", "konum", "…"]],
            "advice": [],
            "command": None,
            "stops": 0,
        },
        {"t": 2500.0, "level": "tamam", "findings": [], "advice": [], "command": None, "stops": 0},
    ]
    (folder / "emniyet.jsonl").write_text("".join(json.dumps(r) + "\n" for r in verdicts), encoding="utf-8")
    out = panel.review(folder)
    assert out["kararlar"] == {"güvenilir": 1, "şüpheli": 1}
    assert out["denetim"] == {"hız": 1, "yatay": 1}
    assert out["emniyet_s"] == {"tamam": 2.5, "dur": 1.5}
    assert out["bulgu_s"] == {"dur: görüntü": 1.5, "uyarı: konum": 1.5}
    assert out["dur_komutu"] == 0
    assert out["telemetri"]["çubuklu"] == 10
    assert out["telemetri"]["konum_kaynağı"] == {"MVO": 10}
    monkeypatch.setattr(config, "load", lambda *args: config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar"))
    assert panel.main(["ucus", "--ozet"]) == 0
    assert json.loads(capsys.readouterr().out)["denetim"] == {"hız": 1, "yatay": 1}
