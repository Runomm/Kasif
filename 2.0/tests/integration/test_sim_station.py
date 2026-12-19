"""İstasyonun sim kipi (kasif.sim.run.station_session; docs/SIM_ISTASYONU.md): drone odanın seçilen noktasında yerde
başlar; haritalama yerde başlatılınca kalkış bitmeyi bekler; klavyeyle kalkar ve ileri uçar; zincir tek parça kalır;
harita ideal algıyla çizilir; oturum kapanınca günlükler ve anahtar karelerin hataları yazılır, sanal köprü kapanır.
Ekran kartı gerekmez."""

from __future__ import annotations

import csv
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from kasif.sim import rooms, run


def wait_for(condition: Callable[[], bool], timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "beklenen olmadı"
        time.sleep(0.05)


def test_keyboard_flight_in_the_box_room(tmp_path: Path, box_room: rooms.Room) -> None:
    site = rooms.Site.open(box_room, Path("yok"))
    folder = tmp_path / "oturum"
    line = run.station_session(None, site, -1.0, 0.0, 0.0, folder)
    assert line.sim is not None
    assert line.manual is not None
    assert line.title == "SİMÜLASYON: Kutu oda"
    bridge = line.sim.bridge
    try:
        assert not bridge.drone.flying  # yerde, motorlar kapalı
        assert line.station.status().mapping == "kapalı"  # canlı uçuşta pilot başlatır
        line.station.set_mapping(True)  # yerde basıldı: kalkış bitince başlar
        wait_for(lambda: line.station.status().mapping == "bekliyor", 5.0)
        line.manual.takeoff()
        wait_for(lambda: bridge.drone.flying and bridge.drone.climb_to is None, 20.0)
        wait_for(lambda: line.station.status().mapping == "açık", 5.0)
        start = bridge.drone.position.copy()
        line.manual.press("Up")
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            line.manual.beat()  # pencere yaşıyor
            time.sleep(0.05)
        line.manual.release("Up")
        assert bridge.drone.position[0] - start[0] > 0.3  # burun kuzeyde: kuzeye gitti
        for _ in range(4):  # F'ye art arda dört kez: kamera yere eğilir (-40°); klavye komutları 1 s arayla yollar
            line.manual.gimbal(-10.0)  # ölçek ToF'la doğrulanmadan harita çizilmez (ilk bayrak)
        line.manual.press("d")  # öğüdün dediği gibi yavaşça dön: seçici yere bakan birkaç kare alsın
        deadline = time.monotonic() + 30.0
        while not line.station.status().scale_ready:
            assert time.monotonic() < deadline, "ölçek doğrulanmadı"
            line.manual.beat()
            time.sleep(0.05)
        deadline = time.monotonic() + 30.0
        while not len(line.station.overview()[0]):  # doğrulandıktan sonraki kareler haritaya girer: dönmeyi sürdür
            status = line.station.status()
            assert time.monotonic() < deadline, f"harita çizilmedi: {status.mapped} kare, {status.segments} parça"
            line.manual.beat()
            time.sleep(0.05)
        line.manual.release("d")
        scorecard = line.card
        assert scorecard is not None
        wait_for(lambda: "hücrelerin yüzeye uzaklığı" in scorecard(), 15.0)  # karne 5 s'de bir ölçer
        card = scorecard()
        assert card.startswith("Karne: süre ")
        assert "çarpışma 0" in card
        assert "zincir kopması 0" in card
        assert line.station.status().segments == 1  # yerdeki ve kalkıştaki kareler zinciri koparmadı (2026-12-18)
    finally:
        line.close()
    assert bridge.collisions == 0
    for name in ("gercek.jsonl", "izleme.jsonl", "emniyet.jsonl", "elle.jsonl", "kareler.csv"):
        assert (folder / name).exists(), name
    with (folder / "kareler.csv").open(encoding="utf-8") as handle:
        assert len(list(csv.DictReader(handle))) >= 2
    assert not bridge.connected


@pytest.mark.gpu
def test_live_3d_map_draws_the_room_and_the_map(tmp_path: Path, box_room: rooms.Room) -> None:
    """Canlı 3B harita (kasif.view3d.Live) ayrı bir süreçte Filament'le çizer: oda, harita, koni; bakış hemen döner."""
    from kasif.view3d import Live

    site = rooms.Site.open(box_room, Path("yok"))
    line = run.station_session(None, site, 0.0, 0.0, 0.0, tmp_path / "oturum")
    live = Live(line, size=(480, 270), period_s=0.2).start()
    try:
        wait_for(lambda: live.image is not None or live.error is not None, 30.0)
        assert live.error is None
        first = live.image
        assert first is not None
        assert first.shape == (270, 480, 3)
        assert float(first.mean()) > 5.0  # siyah değil
        wait_for(lambda: live.image is live.image, 1.0)  # açılışın çizimleri bitti
        first = live.image
        live.rotate(200.0, 0.0)
        wait_for(lambda: live.image is not first, 1.0)
        assert live.image is not None
        assert not np.array_equal(live.image, first)  # bakış döndü
        live.zoom(3.0)
        live.reset()
    finally:
        live.close()
        line.close()
