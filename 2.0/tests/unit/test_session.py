"""Oturum (kasif.session): pencereden otopilot (Pilot); Console'un kuralları (sim kipi tek yönlü, gerçek köprüye
bağlanılınca ya da bağlanılırken sim yok, bağlanamayınca sim yine seçilebilir, motorun arka planda yüklenmesi ve
hatası); USB (adb, adb forward); gerçek köprüye bağlanma (sanal köprü ve sahte motorla) ve kapanış."""

from __future__ import annotations

import ctypes
import shutil
import socket
import struct
import threading
import time
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import numpy as np
import pytest

from kasif import config, session
from kasif.autopilot import FULL
from kasif.fake_engine import FakeEngine
from kasif.sim import rooms, run
from kasif.sim.bridge import SimBridge
from kasif.sim.scene import MeshScene


def wait_for(condition: Callable[[], bool], timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "beklenen olmadı"
        time.sleep(0.01)


class FakeAutopilot:
    """Otopilotun yerine: başlatılınca bir şey uçurmaz, bırakılınca biter."""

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


class FakeSession:
    def __init__(self, title: str) -> None:
        self.title = title
        self.closed = 0

    def close(self) -> None:
        self.closed += 1


class ClosingEngine:
    """Console'un motoru: yalnız kapanışı izlenir."""

    def __init__(self) -> None:
        self.closed = 0

    def run(self, window: Any) -> Any:
        raise AssertionError("motor çağrılmamalı")

    def close(self) -> None:
        self.closed += 1


@pytest.fixture
def paths(tmp_path: Path) -> config.Paths:
    return config.Paths(models=tmp_path, recordings=tmp_path / "data" / "kayitlar")


@pytest.fixture(scope="module")
def box(box_room: rooms.Room) -> rooms.Site:
    return rooms.Site.open(box_room, Path("yok"))


class FakeStation:
    def __init__(self) -> None:
        self.mapping_on = False
        self.restarts = 0

    def set_mapping(self, on: bool) -> None:
        self.mapping_on = on

    def status(self) -> SimpleNamespace:
        return SimpleNamespace(restarts=self.restarts)


def test_pilot_scans_explores_and_releases(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(session, "Autopilot", FakeAutopilot)
    station = FakeStation()
    pilot = session.Pilot(station, None, object(), tmp_path / "otopilot.jsonl")  # type: ignore[arg-type]
    assert pilot.summary() == "Otopilot: kapalı"
    assert pilot.stop() == "Otopilot uçmuyor."
    assert "0,5–30" in pilot.launch("curious", 45.0).replace(".", ",")
    assert pilot.launch("curious", 2.5) == "Keşif başladı: Curious (ayrıntılı), 2.5 dakika."
    assert station.mapping_on  # otopilot haritalamak için uçar: haritalamayı açtı
    assert pilot.current is not None
    current = cast(FakeAutopilot, pilot.current)
    assert (current.duration_s, current.mode) == (150.0, "curious")
    assert pilot.flying
    assert pilot.summary() == "Otopilot: tarama: bakış 1/25"
    assert pilot.launch(FULL, 45.0) == "Otopilot zaten uçuyor."
    assert pilot.stop() == "Otopilot bırakıldı."
    assert not pilot.flying
    assert pilot.summary() == "Otopilot: durduruldu"
    assert pilot.launch(FULL, 45.0) == "Yerinde tarama başladı."  # süre kullanılmaz
    current = cast(FakeAutopilot, pilot.current)
    assert (current.duration_s, current.mode) == (None, FULL)


def test_exploration_remembers_the_map_and_resumes_after_a_lost_link(monkeypatch: pytest.MonkeyPatch) -> None:
    """Aynı haritada yeniden başlatılan keşif önceki bakışları hatırlar; eski başlangıcına yalnız bağlantının kestiği
    keşif döner. Yeni haritada hafıza boştur."""
    monkeypatch.setattr(session, "Autopilot", FakeAutopilot)
    station = FakeStation()
    pilot = session.Pilot(station, None, object())  # type: ignore[arg-type]

    def fly(mode: str = "curious") -> Any:
        pilot.stop()
        pilot.launch(mode, 5.0)
        return cast(FakeAutopilot, pilot.current)

    first = fly()
    first.memory.home, first.memory.attempts[(1, 2)] = (1.0, 2.0, 0.0), 2
    first.memory.launched = True  # kendisi kalkmıştı
    first.cut = True
    second = fly()
    assert second.memory.home == (1.0, 2.0, 0.0)
    assert second.memory.launched  # kaldığı yerden sürer, bitince yine kendisi iner
    third = fly()  # pilot bıraktı: yeni başlangıç, aynı harita
    assert third.memory.home is None
    assert not third.memory.launched  # havada başladı: inişi pilot yapar
    assert third.memory.attempts[(1, 2)] == 2
    station.restarts = 1
    assert not fly().memory.attempts


def test_sim_mode_is_one_way_and_a_room_change_closes_the_old_session(
    monkeypatch: pytest.MonkeyPatch, paths: config.Paths, box: rooms.Site
) -> None:
    built: list[tuple[Any, ...]] = []

    def station_session(engine: Any, site: rooms.Site, north: float, east: float, yaw: float, folder: Path) -> Any:
        built.append((site.room.key, north, east, yaw, folder))
        return FakeSession(f"SİMÜLASYON: {site.room.name}")

    monkeypatch.setattr(run, "station_session", station_session)
    console = session.Console(ClosingEngine(), paths)
    assert console.sim_refusal() is None
    assert console.start_sim(box, 0.5, 0.0, 90.0) == "Simülasyon: Kutu oda."
    wait_for(lambda: console.session is not None)
    assert console.sim_on
    assert console.said == "SİMÜLASYON: Kutu oda"
    key, north, east, yaw, folder = built[0]
    assert (key, north, east, yaw) == ("kutu", 0.5, 0.0, 90.0)
    assert folder.parent == paths.recordings.parent / "simulasyon" / "istasyon"
    assert folder.name.endswith("_kutu")
    assert console.connect("127.0.0.1", record=False).startswith("Sim kipinde")
    first: Any = console.session
    console.start_sim(box, 0.0, 0.0, 0.0)
    wait_for(lambda: console.session is not None and console.session is not first)
    assert first.closed == 1
    assert built[0][4] != built[1][4]  # her oturumun kendi klasörü
    engine = console.engine
    console.close()
    assert console.session is None
    assert engine.closed == 1  # type: ignore[attr-defined]


def test_real_bridge_rules(monkeypatch: pytest.MonkeyPatch, paths: config.Paths, box: rooms.Site) -> None:
    """Bağlanılırken ve bağlanınca sim açılamaz; bağlanamayınca (gerçek drone'a hiç bağlanılmadı) yine açılabilir."""
    monkeypatch.setattr(config, "bridge_key", lambda *args: bytes(32))
    calls: list[tuple[str, Path | None]] = []
    gate = threading.Event()

    def refused(engine: Any, host: str, key: bytes, recordings: Path | None, **options: Any) -> Any:
        calls.append((host, recordings))
        gate.wait(5.0)
        raise ConnectionError("köprü yok")

    monkeypatch.setattr(session, "connect", refused)
    console = session.Console(ClosingEngine(), paths)
    assert console.connect("10.0.0.5", record=False) == "Bağlanılıyor…"
    wait_for(lambda: bool(calls))
    refusal = console.sim_refusal()
    assert refusal is not None
    assert refusal.startswith("Gerçek köprüye bağlanıldı")
    assert console.connect("10.0.0.5", record=False) == "Zaten bağlı ya da bağlanılıyor."
    gate.set()
    wait_for(lambda: not console.working)
    assert console.said == "Olmadı: köprü yok"
    assert not console.real_used
    assert console.sim_refusal() is None
    assert calls == [("10.0.0.5", None)]
    monkeypatch.setattr(session, "connect", lambda *args, **options: FakeSession("canlı: 10.0.0.5"))
    console.connect("10.0.0.5", record=True)
    wait_for(lambda: console.session is not None)
    assert console.said == "canlı: 10.0.0.5"
    assert console.start_sim(box, 0.0, 0.0, 0.0).startswith("Gerçek köprüye bağlanıldı")
    assert not console.sim_on
    console.close()


def test_waiting_for_the_bridge_can_be_given_up(monkeypatch: pytest.MonkeyPatch, paths: config.Paths) -> None:
    """Adres yanlışsa iki dakika beklenmez: vazgeçilir ve yeniden bağlanılabilir. Boş kayıt kalmaz."""
    monkeypatch.setattr(config, "bridge_key", lambda *args: bytes(32))
    with socket.socket() as probe:  # boş bir kapı: dinleyen yok
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    real = session.connect
    monkeypatch.setattr(session, "connect", lambda *args, **options: real(*args, port=port, **options))
    console = session.Console(ClosingEngine(), paths)
    assert not console.connecting
    console.connect("127.0.0.1", record=True)
    wait_for(lambda: console.connecting)
    wait_for(lambda: console.busy is not None and "telefondan yanıt yok" in console.busy)  # neden, beklerken de
    began = time.monotonic()
    console.cancel()
    wait_for(lambda: not console.working)
    assert time.monotonic() - began < 5.0
    assert console.said.startswith("Olmadı: bağlanmaktan vazgeçildi; telefondan yanıt yok")
    assert not console.connecting
    assert list(paths.recordings.iterdir()) == []
    assert console.connect("127.0.0.1", record=False) == "Bağlanılıyor…"  # önceki vazgeçme yenisini kesmez
    time.sleep(0.2)
    assert console.connecting
    console.close()


def test_gateway_is_the_next_hop_of_the_default_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """Telefonun hotspot'unda varsayılan yolun sonraki durağı telefondur. Ağ yokken ve Windows dışında None."""

    class Table:
        def __init__(self, hop: str | None) -> None:
            self.hop, self.iphlpapi = hop, self

        def GetBestRoute(self, address: int, source: int, row: Any) -> int:  # noqa: N802 (Windows'un adı)
            if self.hop is None:
                return 1232  # ERROR_HOST_UNREACHABLE
            ctypes.cast(row, ctypes.POINTER(ctypes.c_uint32))[3] = struct.unpack("=L", socket.inet_aton(self.hop))[0]
            return 0

    monkeypatch.setattr(ctypes, "windll", Table("10.230.177.104"), raising=False)
    assert session.gateway() == "10.230.177.104"
    monkeypatch.setattr(ctypes, "windll", Table(None), raising=False)
    assert session.gateway() is None
    monkeypatch.delattr(ctypes, "windll")
    assert session.gateway() is None


def test_missing_key_and_missing_adb_are_told(monkeypatch: pytest.MonkeyPatch, paths: config.Paths) -> None:
    def no_key(*args: Any) -> bytes:
        raise ValueError("köprü anahtarı yok")

    monkeypatch.setattr(config, "bridge_key", no_key)
    console = session.Console(ClosingEngine(), paths)
    assert console.connect(None, record=False) == "Bağlanılmadı: köprü anahtarı yok"
    assert not console.real_used
    monkeypatch.setattr(config, "bridge_key", lambda *args: bytes(32))
    monkeypatch.setattr(session, "adb", lambda: None)
    console.connect(None, record=False)
    wait_for(lambda: not console.working)
    assert console.said.startswith("Olmadı: adb bulunamadı")
    console.close()


def test_engine_failure_is_told(monkeypatch: pytest.MonkeyPatch, paths: config.Paths, box: rooms.Site) -> None:
    def broken() -> None:
        raise RuntimeError("bellek yetmedi")

    def never(*args: Any) -> Any:
        raise AssertionError("motor yokken sim kurulmamalı")

    monkeypatch.setattr(run, "station_session", never)
    console = session.Console(ClosingEngine(), paths, start=broken)
    wait_for(lambda: console.engine_state != "Nested yükleniyor…")
    assert console.engine_state == "Nested yüklenemedi: bellek yetmedi"
    console.start_sim(box, 0.0, 0.0, 0.0)
    wait_for(lambda: not console.working)
    assert console.said == "Olmadı: Nested yüklenemedi: bellek yetmedi"
    assert console.session is None
    console.close()


def test_closing_while_the_engine_loads_stops_the_wait(paths: config.Paths) -> None:
    """Pencere Nested yüklenirken kapanırsa yüklenme kesilir; bekleyen iş beklemez."""
    loading = threading.Event()

    class SlowEngine(ClosingEngine):
        def close(self) -> None:
            super().close()
            loading.set()  # gerçek motorda süreç öldürülür, start hata verir

    def start() -> None:
        loading.wait(30.0)
        raise RuntimeError("motor kapatıldı")

    console = session.Console(SlowEngine(), paths, start=start)
    began = time.monotonic()
    console.close()
    assert time.monotonic() - began < 5.0
    assert console.engine.closed >= 1  # type: ignore[attr-defined]


def test_adb_is_found_and_usb_is_forwarded(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert session.adb() is None
    tool = tmp_path / "Android" / "Sdk" / "platform-tools" / "adb.exe"
    tool.parent.mkdir(parents=True)
    tool.write_bytes(b"")
    assert session.adb() == tool
    good = tmp_path / "adb_iyi.cmd"
    good.write_text("@exit /b 0\r\n", encoding="ascii")
    bad = tmp_path / "adb_kotu.cmd"
    bad.write_text("@echo error: no devices/emulators found 1>&2\r\n@exit /b 1\r\n", encoding="ascii")
    assert session.forward_usb(good) is None
    assert session.forward_usb(bad) == "error: no devices/emulators found"
    problem = session.forward_usb(tmp_path / "yok.exe")
    assert problem is not None
    assert problem.startswith("adb çalışmadı")


def flat(index: int) -> np.ndarray:
    return np.eye(4)


def test_connect_builds_the_session_and_close_stops_it(tmp_path: Path) -> None:
    """Gerçek köprüye bağlanma, sanal köprüyle ve sahte motorla: hat, bekçi (fark taramasıyla), otopilot ve klavye
    kurulur; kayıt istenince günlükler kaydın klasörüne yazılır."""
    with SimBridge(MeshScene.box(), np.array([0.0, 0.0, -1.2])) as bridge:
        line = session.connect(
            FakeEngine(flat), "127.0.0.1", bridge.key, tmp_path / "kayitlar", wait_s=5.0, port=bridge.control_port
        )
        try:
            assert line.title == "canlı: USB"
            assert line.pilot is not None
            assert line.manual is not None
            assert line.sweep is not None
            assert line.recorder is not None
            assert line.folder == line.recorder.path
            wait_for(lambda: line.station.status().telemetry is not None)
            commands = line.folder / "commands.jsonl"

            def driven() -> bool:
                assert line.manual is not None
                line.manual.beat()  # pencere yaşıyor: basılı tuş geçerli
                return commands.exists() and '"type":"stick"' in commands.read_text(encoding="utf-8")

            line.manual.press("Up")
            wait_for(driven)  # klavye köprüye gerçekten çubuk yollar; yollanan da kayıtta
            assert bridge.drone.virtual_stick
        finally:
            line.close()
        assert (line.folder / "meta.json").exists()
        assert (line.folder / "izleme.jsonl").exists()
        assert (line.folder / "elle.jsonl").exists()
        assert '"name":"vs_enable"' in commands.read_text(encoding="utf-8")
        assert not (line.folder / "harita.npz").exists()  # harita çizilmedi
        wait_for(lambda: not bridge.drone.virtual_stick)  # kapanınca klavye bıraktı


def test_the_last_map_is_kept_with_the_recording(tmp_path: Path) -> None:
    cubes, path = np.ones((3, 3)), np.zeros((2, 3))
    session.keep_map(cast(Any, SimpleNamespace(overview=lambda: (cubes, path))), tmp_path)
    with np.load(tmp_path / "harita.npz") as kept:
        assert np.array_equal(kept["engeller"], cubes)
        assert np.array_equal(kept["yol"], path)


def test_a_new_map_keeps_the_old_one(tmp_path: Path) -> None:
    """ "Yeni harita" eskisini silmez: günlüklerin klasörüne sırayla yazılır (ikinci gerçek uçuşun üç haritası
    silinmişti)."""
    calls: list[object] = []
    line = SimpleNamespace(
        overview=lambda: (np.ones((3, 3)), np.zeros((2, 3))),
        status=lambda: SimpleNamespace(restarts=len([c for c in calls if c == "yeni"])),
        renew=lambda: calls.append("yeni"),
        set_mapping=lambda on: calls.append(on),
    )
    flight = session.Session(cast(Any, line), cast(Any, None), cast(Any, None), folder=tmp_path)
    flight.renew()
    flight.renew()
    assert calls == ["yeni", True, "yeni", True]
    assert sorted(path.name for path in tmp_path.iterdir()) == ["harita_1.npz", "harita_2.npz"]


def test_connect_failure_leaves_no_empty_recording(tmp_path: Path) -> None:
    with socket.socket() as probe:  # boş bir kapı: dinleyen yok
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with pytest.raises(ConnectionError, match="bağlanılamadı"):
        session.connect(FakeEngine(flat), "127.0.0.1", bytes(32), tmp_path / "kayitlar", wait_s=0.6, port=port)
    assert list((tmp_path / "kayitlar").iterdir()) == []


def test_fresh_folders_never_collide(tmp_path: Path) -> None:
    first = session.fresh(tmp_path / "istasyon", "20261218_110339_725_kutu")
    second = session.fresh(tmp_path / "istasyon", "20261218_110339_725_kutu")
    assert first.is_dir()
    assert second.is_dir()
    assert second.name == "20261218_110339_725_kutu_2"
