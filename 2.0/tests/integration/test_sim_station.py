"""İstasyonun sim kipi (kasif.sim.run.station_session; docs/SIM_ISTASYONU.md): drone odanın seçilen noktasında yerde
başlar; klavyeyle kalkar ve ileri uçar; harita ideal algıyla çizilir; oturum kapanınca günlükler ve anahtar karelerin
hataları yazılır, sanal köprü kapanır. Ekran kartı gerekmez."""

from __future__ import annotations

import csv
import time
from collections.abc import Callable
from pathlib import Path

from kasif.sim import rooms, run


def wait_for(condition: Callable[[], bool], timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "beklenen olmadı"
        time.sleep(0.05)


def test_keyboard_flight_in_the_box_room(tmp_path: Path) -> None:
    site = rooms.Site.open(rooms.find("kutu"), Path("yok"))
    folder = tmp_path / "oturum"
    line = run.station_session(None, site, -1.0, 0.0, 0.0, folder)
    assert line.sim is not None
    assert line.manual is not None
    assert line.title == "SİMÜLASYON: Kutu oda"
    bridge = line.sim.bridge
    try:
        assert not bridge.drone.flying  # yerde, motorlar kapalı
        line.manual.takeoff()
        wait_for(lambda: bridge.drone.flying and bridge.drone.climb_to is None, 20.0)
        start = bridge.drone.position.copy()
        line.manual.press("Up")
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            line.manual.beat()  # pencere yaşıyor
            time.sleep(0.05)
        line.manual.release("Up")
        assert bridge.drone.position[0] - start[0] > 0.3  # burun kuzeyde: kuzeye gitti
        wait_for(lambda: line.station.status().mapped >= 2, 60.0)  # fark taraması yere bakar, ölçek doğrulanır
    finally:
        line.close()
    assert bridge.collisions == 0
    for name in ("gercek.jsonl", "izleme.jsonl", "emniyet.jsonl", "elle.jsonl", "kareler.csv"):
        assert (folder / name).exists(), name
    with (folder / "kareler.csv").open(encoding="utf-8") as handle:
        assert len(list(csv.DictReader(handle))) >= 2
    assert not bridge.connected
