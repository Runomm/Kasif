"""kasif.capture sahte köprüyle: köprü, önünde tahta duran bir kameranın sentetik kaydını yayınlar. Çekim, tahtayı
görür, kaydı açıp kapatır (kayıt I-kareyle başlar, hello'yu taşır), gimbal komutunu yollar ve kalibrasyon dosyası
varsa kameranın yerini gösterir. Pencere gizli açılır, düğmelerine test basar. Komut satırı sahte pencereyle denenir:
bir süreçte ikinci bir Tk kimi zaman açılamıyor (2026-12-03'te bir kez, ttk.tcl okunurken)."""

import json
import time
import tkinter
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from kasif import calibration, capture, config, recording
from kasif.capture import Capture, build
from kasif.fake_bridge import FakeBridge

pytestmark = pytest.mark.integration


def board_recording(folder: Path, board_camera, encode_frames, recording_maker) -> recording.Recording:
    """3 s'lik kayıt: tahta 450 mm önde, kamera tahtaya dik bakıyor, hiç kımıldamıyor."""
    image = board_camera.render(*board_camera.facing(0.0, 0.0, 450.0))
    frames = [np.repeat(image[:, :, None], 3, axis=2)] * 90
    return recording.load(recording_maker(folder, encode_frames(frames, gop=15), size=board_camera.size))


def wait_for(condition: Callable[[], bool], timeout: float = 5.0, step: Callable[[], object] = lambda: None) -> None:
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "zaman aşımı"
        step()
        time.sleep(0.02)


def test_capture_records_watches_and_places(
    tmp_path: Path, board_camera, encode_frames, recording_maker, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(calibration, "FOLDER", tmp_path / "kalibrasyon")
    calibration.FOLDER.mkdir()
    k = board_camera.matrix
    content = {"fx": k[0, 0], "fy": k[1, 1], "cx": k[0, 2], "cy": k[1, 2], "distortion": [0.0] * 5}
    (calibration.FOLDER / "sahte_640x360.json").write_text(json.dumps(content), encoding="utf-8")
    rec = board_recording(tmp_path / "asil", board_camera, encode_frames, recording_maker)
    with FakeBridge(rec) as bridge:
        session = Capture("127.0.0.1", bridge.control_port, bridge.key, tmp_path / "kayitlar")
        try:
            assert session.status()[5] == "Tahta: görüntü bekleniyor"
            wait_for(lambda: session.view is not None and len(session.view[1].ids) == 40)
            path = session.start()
            session.gimbal(20.0)
            assert session.last_command is not None
            number = session.last_command[1]
            recorder = session.switch.recorder
            assert recorder is not None
            # kayıt ilk I-kareyi bekler (sentetik akışta yarım saniyede bir)
            wait_for(lambda: number in session.source.acks and session.watch.still >= 3 and len(session.places) > 0)
            wait_for(lambda: recorder.counts["packets"] > 0)
            recording_lines = session.status()
            session.reset_zero()
            session.stop()
            lines = session.status()
            picture = session.picture()
        finally:
            session.close()
    assert lines[0] == "Köprü: bağlı (127.0.0.1)"
    assert lines[1].endswith("son komut +20°: kabul edildi")
    assert lines[2] == "Yükseklik: ToF yok · barometre yok (kalkışa göre)"  # yapay kayıtta ikisi de yok
    assert lines[3] == "Konumlama: kip ? · ? uydu · GPS sinyali ?"
    assert recording_lines[4].startswith("KAYIT · ")
    assert recording_lines[6].startswith("Eğik (geride kalan): sol kenar – · sağ kenar – · üst kenar – · alt kenar –")
    assert lines[4].startswith(f"Kayıt bitti: {path.name}")
    assert lines[5].startswith("Tahta: 40 köşe")
    assert lines[6].startswith("Konum: X +0,0 · Y +0,0 · uzaklık 45,0 cm")
    assert lines[6].endswith("Sıfıra göre: ΔX +0,0 · ΔY +0,0 · Δuzaklık +0,0 cm")
    assert session.calibration_file == calibration.FOLDER / "sahte_640x360.json"
    assert session.watch.cells[1, 1] >= 3  # tahta görüntünün ortasında
    assert picture is not None
    assert picture.shape == (capture.PREVIEW[1], capture.PREVIEW[0], 3)
    copy = recording.load(path)
    assert copy.warnings == []
    assert copy.packets is not None
    assert bool(copy.packets.keyframe[0])
    sent = [json.loads(line) for line in (path / "commands.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(row["name"], row["args"]) for row in sent] == [("gimbal", {"pitch": 20.0})]
    assert [event["drone_id"] for event in copy.events if event.get("type") == "hello"] == ["sahte"]


def test_without_calibration_the_place_is_not_shown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Köprü yokken: bağlanıyor, gimbal komutu yollanamaz, kalibrasyon aranmadı."""
    monkeypatch.setattr(calibration, "FOLDER", tmp_path / "kalibrasyon")
    session = Capture("127.0.0.1", 1, bytes(32), tmp_path / "kayitlar")
    try:
        session.gimbal(0.0)
        lines = session.status()
    finally:
        session.close()
    assert lines[0].startswith("Köprü: bağlanıyor (127.0.0.1)")
    assert lines[1] == "Gimbal: bilinmiyor · son komut +0°: yollanamadı (köprü bağlı değil)"
    assert lines[2] == "Yükseklik: telemetri yok"
    assert lines[3] == "Konumlama: telemetri yok"
    assert lines[4] == "Kayıt: yok"
    assert lines[6] == "Konum: kalibrasyon dosyası aranmadı; kameranın tahtaya göre yeri gösterilmiyor"
    assert session.picture() is None


def test_window_buttons(tmp_path: Path, board_camera, encode_frames, recording_maker) -> None:
    """Gizli pencere: düğmelere test basar; durum satırı ve düğmelerin hâli değişir."""
    try:
        root = tkinter.Tk()
    except tkinter.TclError as error:
        pytest.skip(f"pencere açılamıyor: {error}")
    root.withdraw()
    rec = board_recording(tmp_path / "asil", board_camera, encode_frames, recording_maker)
    with FakeBridge(rec) as bridge:
        session = Capture("127.0.0.1", bridge.control_port, bridge.key, tmp_path / "kayitlar")
        try:
            controls = build(root, session)
            wait_for(lambda: session.view is not None, step=root.update)
            controls.start.invoke()
            assert str(controls.start["state"]) == "disabled"
            controls.gimbal[3].invoke()
            wait_for(lambda: session.watch.still >= 2, step=root.update)
            controls.zero.invoke()
            controls.stop.invoke()
            wait_for(lambda: "Kayıt bitti" in str(controls.status["text"]), step=root.update)
            assert str(controls.start["state"]) == "normal"
            assert str(controls.stop["state"]) == "disabled"
            assert session.last_command is not None
            assert session.last_command[0] == -90.0
        finally:
            session.close()
            root.destroy()


class ClosedWindow:
    """tkinter.Tk'nin yerine: mainloop, kullanıcı kapatma düğmesine basmış gibi kapatma işleyicisini çağırır."""

    def __init__(self) -> None:
        self.handlers: dict[str, Callable[[], None]] = {}
        self.destroyed = False

    def protocol(self, name: str, handler: Callable[[], None]) -> None:
        self.handlers[name] = handler

    def mainloop(self) -> None:
        self.handlers["WM_DELETE_WINDOW"]()

    def destroy(self) -> None:
        self.destroyed = True


def test_command_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """main anahtarı okur, köprüye bağlanır ve pencereyi açar; kayıtlar ayardaki klasöre yazılır. Kayıt sürerken pencere
    kapatılırsa kayıt biter, pencere yok olur, bağlantı kapanır. Anahtar yoksa pencere hiç açılmaz."""
    windows: list[ClosedWindow] = []
    sessions: list[Capture] = []

    def opened() -> ClosedWindow:
        windows.append(ClosedWindow())
        return windows[-1]

    def filled(root: ClosedWindow, session: Capture) -> None:
        sessions.append(session)
        session.start()

    monkeypatch.setattr(capture.tk, "Tk", opened)
    monkeypatch.setattr(capture, "build", filled)
    monkeypatch.setattr(config, "load", lambda: SimpleNamespace(recordings=tmp_path / "kayitlar"))
    monkeypatch.setattr(config, "bridge_key", lambda: bytes(32))
    assert capture.main(["127.0.0.1", "--port", "1"]) == 0
    assert windows[0].destroyed
    assert sessions[0].switch.recorder is None
    assert (sessions[0].finished or "").startswith("Kayıt bitti: ")
    assert len(list((tmp_path / "kayitlar").iterdir())) == 1

    def missing() -> bytes:
        raise ValueError("köprü anahtarı yok")

    monkeypatch.setattr(config, "bridge_key", missing)
    assert capture.main(["127.0.0.1"]) == 1
    assert len(windows) == 1
