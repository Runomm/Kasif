"""Sade arayüz (kasif.panel): üstten harita çizimi, durum satırları, emniyet şeridi; pencere (bağlantı satırı, sim
kipi, oda seçimi, otopilotun düğmeleri, klavye) ve komut satırı. Canlı hat yapay kayıtla ve sahte motorla çalışır
(test_station'daki gibi)."""

from __future__ import annotations

import ctypes
import dataclasses
import gc
import json
import math
import threading
import time
import tkinter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from kasif import config, panel, protocol, recording, replay, session, station
from kasif.advisor import Advice
from kasif.evaluation import camera_rotation
from kasif.fake_engine import FakeEngine
from kasif.live import Clock
from kasif.safety import Finding, Verdict, Watch
from kasif.sim import rooms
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
    sample = dataclasses.replace(protocol.telemetry(message), velocity=(0.3, 0.4, 0.0))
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


class FakeAutopilot:
    """Otopilotun yerine: başlatılınca bir şey uçurmaz, bırakılınca biter (pencerenin mantığı sınansın)."""

    def __init__(
        self, station: Any, watch: Any, link: Any, *, duration_s: float | None, mode: str, journal: Any, memory: Any
    ) -> None:
        self.duration_s, self.mode, self.journal, self.memory = duration_s, mode, journal, memory
        self.cut = False
        self.done = threading.Event()
        self.state = "tarama: bakış 1/25"
        self.result: str | None = None

    def start(self) -> FakeAutopilot:
        return self

    def stop(self) -> None:
        self.result = "durduruldu"
        self.done.set()


class FakeManual:
    """Klavyenin yerine: pencerenin ona ne dediğini kaydeder."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []
        self.pressed: set[str] = set()
        self.beats = 0

    def press(self, key: str) -> None:
        self.pressed.add(key)

    def release(self, key: str) -> None:
        self.pressed.discard(key)

    def clear(self) -> None:
        self.calls.append(("clear", None))
        self.pressed.clear()

    def beat(self) -> None:
        self.beats += 1

    def gimbal(self, step: float) -> None:
        self.calls.append(("gimbal", step))

    def takeoff(self) -> None:
        self.calls.append(("takeoff", None))

    def land(self) -> None:
        self.calls.append(("land", None))

    def unlock(self) -> None:
        self.calls.append(("unlock", None))

    def stop(self) -> str:
        self.calls.append(("stop", None))
        return "DUR: otopilot ve klavye bıraktı."

    def summary(self) -> str:
        return "Klavye: serbest"


@dataclasses.dataclass
class Key:
    """Tk'nin tuş olayının yerine."""

    keysym: str


class ReadyEngine(FakeEngine):
    """Başlamış sahte motor (Console'a start verilmez)."""


@pytest.fixture
def running(tmp_path: Path, texture_frames, encode_frames, recording_maker) -> Any:  # type: ignore[no-untyped-def]
    """Yapay kayıtla çalışan bir hat; pencerenin arkasında (Console) oturumu olarak."""
    rec = recording.load(make_flight(tmp_path / "kayit", texture_frames, encode_frames, recording_maker))
    pace = station.Pace(speed=40.0)
    plain = station.Settings(carry=False)  # sentetik kayıtta ToF yok: ilk bayrağı beklemeden çizilsin
    line = station.Station(FakeEngine(pose), pace.now, station.RecordedTelemetry(rec, pace.now), settings=plain)
    runner = station.Runner(line, pace.frames(RecordingSource(rec))).start()
    assert runner.wait(timeout_s=60.0)
    console = session.Console(ReadyEngine(pose), config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar"))
    console.session = session.Session(line, runner, Watch(line), title="kayıt: deneme")
    yield panel.Dashboard(console)
    runner.stop()


@pytest.fixture(scope="module")
def tk_root() -> Any:
    """Modülde tek Tk: kapatılıp yeniden açılan Tk bu bilgisayarda Tcl'yi bulamıyor. Testler içine pencere açar."""
    try:
        root = tkinter.Tk()
    except tkinter.TclError as error:
        pytest.skip(f"pencere açılamıyor: {error}")
    root.withdraw()
    yield root
    root.destroy()
    gc.collect()  # Tk görüntüleri ana iş parçacığında silinsin (başka iş parçacığında Tk hata verir)


def settle(widget: tkinter.Misc, seconds: float = 0.25) -> None:
    """Pencerenin yenilenmesi (200 ms'de bir) en az bir kez çalışsın."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        widget.update()
        time.sleep(0.02)


def test_dashboard_view_from_a_running_station(running: panel.Dashboard) -> None:
    view = running.view()
    assert view.banner[0]
    assert len(view.lines) == 5  # kayıtta otopilot ve klavye yok
    picture = running.picture()
    assert picture is not None
    assert picture.shape == (panel.PREVIEW[1], panel.PREVIEW[0], 3)
    assert view.map.shape == (panel.MAP_SIZE[1], panel.MAP_SIZE[0], 3)
    assert int(view.map.max()) == 235  # haritada drone'un katmanında engel var
    line = running.console.session
    assert line is not None
    points, path = line.station.overview()
    assert len(points) > 100
    assert len(path) == line.station.status().mapped
    again, _ = line.station.overview()
    assert again is points  # harita değişmedi: aynı vitrin


def descendants(widget: Any) -> list[Any]:
    """Pencere parçasının içindeki bütün parçalar."""
    return [w for child in widget.winfo_children() for w in (child, *descendants(child))]


@pytest.mark.parametrize(("way", "told"), [("10.0.0.1", True), (None, True), ("192.168.43.1", False)])
def test_leaving_the_phones_network_is_told(
    running: panel.Dashboard, monkeypatch: pytest.MonkeyPatch, way: str | None, told: bool
) -> None:
    """Telemetri kesilince iki neden ayrılır: dizüstü başka ağa geçti (kapısı telefon değil) ya da ağ tıkandı."""
    line = running.console.session
    assert line is not None
    line.link = SimpleNamespace(host="192.168.43.1", clock=SimpleNamespace(weak=False))  # type: ignore[assignment]
    monkeypatch.setattr(panel, "gateway", lambda: way)
    status, verdict, advice = line.watch.check()
    line.watch.latest = dataclasses.replace(status, telemetry_age_ms=3000.0), verdict, advice
    assert (panel.LEFT_LINK in running.view().notes) is told
    line.link = None


def test_a_weak_link_is_told_before_it_breaks(running: panel.Dashboard) -> None:
    """Pingler gecikmeye başlayınca (10 s'de üçü 200 ms'den geç) pilot uyarılır. 19 Aralık'ın dört uçuşunda sağlam
    bağlantıda hiç uyarmadı, zayıf olanda ilk kopmadan 84 s önce uyardı."""
    line = running.console.session
    assert line is not None
    clock = Clock()
    line.link = SimpleNamespace(host="127.0.0.1", clock=clock)  # type: ignore[assignment]
    clock.samples.extend(protocol.ClockSample(k * 500.0, 0.0, rtt) for k, rtt in enumerate([15.0] * 18 + [900.0] * 2))
    assert panel.WEAK_LINK not in running.view().notes
    clock.samples.append(protocol.ClockSample(10_000.0, 0.0, 400.0))
    assert panel.WEAK_LINK in running.view().notes


def test_picture_is_given_once_per_frame(running: panel.Dashboard) -> None:
    """Görüntü yalnız yeni kare gelince çizilir."""
    line = running.console.session
    assert line is not None
    assert line.runner.wait(30.0)  # kayıt bitti: yeni kare yok
    running.picture()
    assert running.picture() is None


def test_picture_really_reaches_the_screen(tk_root: Any) -> None:
    """Windows'un doğrudan çizimi: resmin pikselleri pencerede doğru renkte ve yerde (satırlar ters dönmemiş, kırmızı
    ile mavi karışmamış). Pencere testte bir an görünür."""
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        pytest.skip("yalnız Windows'ta")
    top = tkinter.Toplevel(tk_root)
    try:
        blank = tkinter.PhotoImage(master=top, width=64, height=48)
        area = tkinter.Label(top, image=blank, borderwidth=0, highlightthickness=0)
        area.pack()
        top.update()
        image = np.zeros((48, 64, 3), np.uint8)
        image[:24] = (200, 30, 10)  # üst yarı mavi (BGR)
        image[24:, 32:] = (10, 40, 220)  # sağ alt çeyrek kırmızı
        panel.Picture(area).show(image)
        context = windll.user32.GetDC(area.winfo_id())
        seen = [windll.gdi32.GetPixel(context, x, y) for x, y in ((5, 5), (60, 44), (5, 44))]
        windll.user32.ReleaseDC(area.winfo_id(), context)
    finally:
        top.destroy()
    if seen[0] == -1:
        pytest.skip("pencere ekranda değil")
    colors = [(value >> 16 & 255, value >> 8 & 255, value & 255) for value in seen]  # COLORREF: 0x00BBGGRR
    assert colors == [(200, 30, 10), (10, 40, 220), (0, 0, 0)]


def test_asks_before_the_autopilot_takes_off(
    running: panel.Dashboard, tk_root: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Drone yerdeyken "Başlat" kalkış demektir: pencere bunu söyleyip onay ister (havadayken sormaz: önceki test)."""
    monkeypatch.setattr(session, "Autopilot", FakeAutopilot)
    line = running.console.session
    assert line is not None
    line.pilot = session.Pilot(line.station, line.watch, object())  # type: ignore[arg-type]
    status = line.station.status()
    assert status.telemetry is not None
    parked = dataclasses.replace(status, telemetry=dataclasses.replace(status.telemetry, flying=False))
    monkeypatch.setattr(line.station, "status", lambda: parked)
    asked: list[str] = []
    answers = [False, True]
    top = tkinter.Toplevel(tk_root)
    top.withdraw()

    def confirm(root: Any, title: str, question: str) -> bool:
        asked.append(question)
        return answers.pop(0)

    try:
        controls = panel.build(top, running, confirm=confirm)
        controls.start.invoke()  # onay: hayır
        assert line.pilot.current is None
        controls.start.invoke()  # onay: evet
        assert line.pilot.flying
        assert asked == [panel.LAUNCH_QUESTION] * 2
    finally:
        top.destroy()


def test_idle_view_tells_what_to_do(tmp_path: Path) -> None:
    console = session.Console(ReadyEngine(pose), config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar"))
    view = panel.Dashboard(console).view()
    assert view.banner == ("BAĞLI DEĞİL", panel.IDLE_COLOR)
    assert "sim kipini" in view.notes
    assert view.lines == ["Nested hazır"]
    assert panel.Dashboard(console).picture() is None
    console.busy = "köprü bekleniyor: USB"
    assert panel.Dashboard(console).view().notes == "köprü bekleniyor: USB"


def test_sim_tag_marks_the_preview() -> None:
    image = np.full((panel.PREVIEW[1], panel.PREVIEW[0], 3), 90, np.uint8)
    tagged = panel.sim_tag(image)
    assert tuple(tagged[30, 4]) == (154, 27, 106)  # mor köşe
    assert int(tagged[:34, :172].max()) == 255  # beyaz yazı
    assert np.array_equal(image[100:], tagged[100:])
    assert int(image.max()) == 90  # asıl görüntü bozulmaz


def test_window_builds_refreshes_and_routes_buttons_and_keys(
    running: panel.Dashboard, tk_root: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pencere kurulur ve yenilenir; otopilotun düğmeleri (sahte otopilot); tuşlar klavyeye gider: hareket, tekrarsız
    gimbal, onaylı kalkış ve iniş, Boşluk (DUR; yazı alanında da), odak kaybı."""
    monkeypatch.setattr(session, "Autopilot", FakeAutopilot)
    line = running.console.session
    assert line is not None
    line.pilot = session.Pilot(line.station, line.watch, object())  # type: ignore[arg-type]
    hand = FakeManual()
    line.manual = hand  # type: ignore[assignment]
    answers = [False, True, False, True, True, True]
    top = tkinter.Toplevel(tk_root)
    top.withdraw()
    try:
        controls = panel.build(top, running, confirm=lambda root, title, question: answers.pop(0))
        settle(top)
        assert str(controls.banner["text"])
        text = str(controls.status["text"])
        assert text.startswith("Otopilot: kapalı\nKlavye: serbest")
        assert "anahtar kare" in text
        assert hand.beats >= 1  # pencere yaşıyor
        assert str(controls.mapping["text"]) == "Haritalamayı durdur"  # kayıtta haritalama açık başlar
        controls.mapping.invoke()
        assert str(controls.said["text"]) == "Haritalama durdu: harita olduğu gibi kalır."
        assert not line.station.mapping_on
        settle(top)
        assert str(controls.mapping["text"]) == "Haritalamaya başla"
        controls.start.invoke()  # ilk kip yerinde tarama; otopilot haritalamayı da açar
        assert str(controls.said["text"]) == "Yerinde tarama başladı."
        assert line.station.mapping_on
        controls.renew.invoke()
        assert str(controls.said["text"]).startswith("Önce otopilotu bırak")
        controls.release.invoke()
        assert str(controls.said["text"]) == "Otopilot bırakıldı."
        controls.renew.invoke()  # onay: hayır
        assert line.station.status().restarts == 0
        controls.renew.invoke()  # onay: evet
        assert str(controls.said["text"]) == "Yeni harita buradan başlıyor."
        assert line.station.status().restarts == 1
        assert not len(line.station.overview()[0])
        controls.renew.invoke()  # harita boş: sorulmaz
        assert line.station.status().restarts == 2
        for name, says in (("Curious (ayrıntılı)", "eksik kalan her yeri"), ("Brave (uzağa)", "en uzağa götüren")):
            choices = [w for w in descendants(top) if w.winfo_class() == "Radiobutton" and w["text"] == name]
            choices[0].invoke()  # kip seçilince altında ne yapacağı yazar
            assert any(says in str(w["text"]) for w in descendants(top) if w.winfo_class() == "Label")
            controls.start.invoke()
            assert str(controls.said["text"]) == f"Keşif başladı: {name}, 5 dakika."
            controls.release.invoke()
        keys = controls.keys
        assert keys.press(Key("Up")) == "break"
        assert hand.pressed == {"Up"}
        hand.pressed.clear()  # kumanda devraldı: klavye tuşları unuttu
        assert keys.press(Key("Up")) == "break"  # basılı kalan tuşun tekrarı yeni basış değil
        assert hand.pressed == set()
        keys.release(Key("Up"))
        keys.press(Key("Up"))
        assert hand.pressed == {"Up"}
        keys.release(Key("Up"))
        assert hand.pressed == set()
        keys.press(Key("R"))  # Caps Lock'ta da aynı tuş
        keys.press(Key("r"))  # basılı tutmanın tekrarı: gimbal bir kez
        keys.release(Key("r"))
        keys.press(Key("f"))
        keys.press(Key("t"))  # onay: hayır
        keys.release(Key("t"))
        keys.press(Key("t"))  # onay: evet
        keys.press(Key("l"))  # onay: evet
        keys.press(Key("u"))  # onay: evet
        assert keys.press(Key("x")) is None  # uçuş tuşu değil
        done = [("gimbal", 10.0), ("gimbal", -10.0), ("takeoff", None), ("land", None), ("unlock", None)]
        assert hand.calls == done
        assert keys.press(Key("space")) == "break"
        assert hand.calls[-1] == ("stop", None)
        assert str(controls.said["text"]).startswith("DUR")
        keys.forget(Key("??"))
        assert hand.calls[-1] == ("clear", None)
        monkeypatch.setattr(panel, "_typing", lambda root: True)  # IP ya da süre yazılıyor
        assert keys.press(Key("Up")) is None
        assert hand.pressed == set()
        assert keys.press(Key("space")) == "break"  # Boşluk yazı alanında da DUR
        assert hand.calls[-1] == ("stop", None)
        assert str(controls.sim["state"]) == "normal"
        running.console.real_used = True  # gerçek köprüye bağlanıldı
        settle(top)
        assert str(controls.sim["state"]) == "disabled"
        assert str(controls.connect["state"]) == "disabled"  # oturum var: yeniden bağlanılmaz
    finally:
        top.destroy()
        gc.collect()  # Tk görüntüleri ana iş parçacığında silinsin (başka iş parçacığında Tk hata verir)


def test_connection_bar_offers_the_phone_and_lets_go(
    tk_root: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Wi-Fi önde gelir; adres alanı ağın kapısını (hotspot'ta telefon) izler, elle yazılana dokunmaz. Bağlanırken
    düğme "Vazgeç" olur."""
    found: list[str | None] = [None]
    monkeypatch.setattr(panel, "gateway", lambda: found[0])
    console = session.Console(ReadyEngine(pose), config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar"))
    asked: list[str | None] = []

    def connect(host: str | None, record: bool) -> str:
        asked.append(host)
        return "Bağlanılıyor…"

    monkeypatch.setattr(console, "connect", connect)
    top = tkinter.Toplevel(tk_root)
    top.withdraw()
    try:
        controls = panel.build(top, panel.Dashboard(console))
        bar = controls.connect.master
        (address,) = (w for w in bar.winfo_children() if isinstance(w, tkinter.Entry))
        settle(top, 0.15)
        assert address.get() == panel.WIFI_IP  # ağ yok
        found[0] = "10.230.177.104"  # telefonun hotspot'una bağlanıldı
        settle(top)
        assert address.get() == "10.230.177.104"
        controls.connect.invoke()
        assert asked == ["10.230.177.104"]  # Wi-Fi: USB'nin None'ı değil
        address.delete(0, "end")
        address.insert(0, "10.0.0.7")  # pilot elle yazdı
        found[0] = "10.96.1.2"
        settle(top)
        assert address.get() == "10.0.0.7"
        given_up: list[bool] = []
        monkeypatch.setattr(session.Console, "connecting", property(lambda self: True))
        monkeypatch.setattr(console, "cancel", lambda: given_up.append(True))
        settle(top)
        assert str(controls.connect["text"]) == "Vazgeç"
        controls.connect.invoke()
        assert given_up == [True]
        assert len(asked) == 1
    finally:
        top.destroy()
        gc.collect()


def test_room_dialog_checks_the_point_and_starts_the_sim(
    tk_root: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, box_room: rooms.Room
) -> None:
    """Oda seçimi: veri seti olmayan oda kapalı; seçilen odanın planı çizilir, önerilen nokta uygun; duvar dibi
    reddedilir ("Başla" kapanır); sürükleyince burun döner; "Başla" simi seçilen yerde ve yönde açar."""
    console = session.Console(ReadyEngine(pose), config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar"))
    started: list[tuple[Any, ...]] = []

    def start_sim(site: rooms.Site, north: float, east: float, yaw: float) -> str:
        started.append((site, north, east, yaw))
        return ""

    monkeypatch.setattr(console, "start_sim", start_sim)
    monkeypatch.setattr(rooms, "ROOMS", (*rooms.ROOMS, box_room))  # boyu bilinen oda: hangi piksel duvar dibi, belli
    chooser = panel.choose_room(tk_root, console, Path("yok"))
    try:
        assert str(chooser.cards["icl"]["state"]) == "disabled"  # veri seti yok
        assert str(chooser.begin["state"]) == "disabled"
        chooser.cards["kutu"].invoke()
        chooser.window.update()
        assert str(chooser.begin["state"]) == "normal"  # önerilen nokta uygun
        plan = rooms.Site.open(box_room, Path("yok")).plan(panel.PLAN_SIZE)
        chooser.click(*plan.pixel(0.0, 1.9))  # doğu duvarının dibi
        assert str(chooser.begin["state"]) == "disabled"
        assert str(chooser.info["text"]).startswith("Duvara ya da eşyaya")
        x, y = plan.pixel(0.5, 0.0)
        chooser.click(x, y)
        chooser.drag(x + 5, y)  # kısa sürükleme: burun dönmez
        assert "burun 0°" in str(chooser.info["text"])
        chooser.drag(x + 40, y)  # doğuya sürükle: burun doğuda
        assert str(chooser.begin["state"]) == "normal"
        assert "burun 90°" in str(chooser.info["text"])
        chooser.begin.invoke()
        assert len(started) == 1
        chosen, north, east, yaw = started[0]
        assert chosen.room.key == "kutu"
        assert north == pytest.approx(0.5, abs=0.05)
        assert east == pytest.approx(0.0, abs=0.05)
        assert yaw == pytest.approx(90.0)
        assert not chooser.window.winfo_exists()
    finally:
        if chooser.window.winfo_exists():
            chooser.window.destroy()
        gc.collect()


class FakeLive:
    """3B çizicinin yerine (ekran kartı gerekmez): bir görüntü verir, bakış komutlarını kaydeder."""

    def __init__(self, session: Any, size: tuple[int, int]) -> None:
        self.session, self.size = session, size
        self.image: np.ndarray | None = np.full((size[1], size[0], 3), 200, np.uint8)
        self.error: str | None = None
        self.calls: list[tuple[str, Any]] = []
        self.closed = False

    def start(self) -> FakeLive:
        return self

    def rotate(self, dx: float, dy: float) -> None:
        self.calls.append(("rotate", (dx, dy)))

    def pan(self, dx: float, dy: float) -> None:
        self.calls.append(("pan", (dx, dy)))

    def zoom(self, steps: float) -> None:
        self.calls.append(("zoom", steps))

    def reset(self) -> None:
        self.calls.append(("reset", None))

    def close(self) -> None:
        self.closed = True


def test_3d_map_window_follows_the_session_and_the_mouse(running: panel.Dashboard, tk_root: Any) -> None:
    """3B pencere: oturumun haritasını gösterir; fare bakışı çevirir; oturum değişince yeni çizici kurulur, kapanınca
    çizici durur; oturum yokken ve çizici hata verince yazı gösterir."""
    console = running.console
    made: list[FakeLive] = []

    def factory(session: Any, size: tuple[int, int]) -> FakeLive:
        made.append(FakeLive(session, size))
        return made[-1]

    keys = panel.Keys(lambda event: None, lambda event: None, lambda event: None)
    window = panel.Map3DWindow(tk_root, console, size=(320, 180), live=factory, keys=keys)
    try:
        window.window.withdraw()
        assert {"<Key>", "<KeyRelease>", "<FocusOut>"} <= set(window.window.bind())  # öndeyken de uçurur, Boşluk DUR
        assert len(made) == 1
        assert made[0].session is console.session
        assert str(window.label["image"])  # görüntü gösteriliyor
        window.press(10, 10)
        window.motion(30, 5)
        window.motion(40, 15, pan=True)
        window.wheel(240)
        window.reset()
        assert made[0].calls == [("rotate", (20, -5)), ("pan", (10, 10)), ("zoom", 2.0), ("reset", None)]
        first = console.session
        console.session = None  # oturum kapandı (ör. oda değişiyor)
        window.tick()
        assert made[0].closed
        assert str(window.label["text"]).startswith("Bağlı değil")
        console.session = first
        window.tick()
        assert len(made) == 2  # yeni oturumun çizicisi
        made[1].error = "3B çizici kurulamadı: ekran kartı yok"
        window.tick()
        assert str(window.label["text"]) == "3B çizici kurulamadı: ekran kartı yok"
        window.close()
        assert made[1].closed
        assert not window.window.winfo_exists()
    finally:
        if window.window.winfo_exists():
            window.window.destroy()
        gc.collect()


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["kayit", "--canli", "1.2.3.4"], "ikisi birden değil"),
        (["--olc"], "--olc yalnız kayıtla"),
        (["--canli", "1.2.3.4", "--ozet"], "--ozet yalnız kayıtla"),
    ],
)
def test_command_line_refuses_mixed_sources(argv: list[str], message: str, capsys: Any) -> None:
    with pytest.raises(SystemExit):
        panel.main(argv)
    assert message in capsys.readouterr().err


def test_run_opens_the_window_and_plays_a_recording(
    tmp_path: Path, texture_frames: Any, encode_frames: Any, recording_maker: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_flight(tmp_path / "kayitlar" / "ucus", texture_frames, encode_frames, recording_maker)
    paths = config.Paths(models=tmp_path, recordings=tmp_path / "kayitlar")
    monkeypatch.setattr(config, "load", lambda *args: paths)
    seen: dict[str, Any] = {}

    def fake_window(dashboard: panel.Dashboard, close: Any) -> None:
        deadline = time.monotonic() + 30.0
        while time.monotonic() < deadline:
            line = dashboard.console.session
            if line is not None and line.station.status().mapped >= 2:
                break
            time.sleep(0.05)
        seen["view"] = dashboard.view()
        seen["title"] = None if dashboard.console.session is None else dashboard.console.session.title
        close()

    assert panel.run("ucus", None, 40.0, False, open_window=fake_window, engine=ReadyEngine(pose)) == 0
    assert seen["title"] == "kayıt: ucus"
    assert seen["view"].map.shape == (panel.MAP_SIZE[1], panel.MAP_SIZE[0], 3)
    assert seen["view"].banner[0] != "BAĞLI DEĞİL"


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
