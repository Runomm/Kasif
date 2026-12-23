"""Yer istasyonunun canlı hattı (kasif.station): yapay bir kayıt (dokulu kareler, dönen gimbal; kasif.replay'in
testindeki gibi) gerçek kare seçiciden, zincirden, döngü kapamadan ve alt haritalardan geçer. Motor sahte: kutu odanın
derinliğini gimbalin yönleriyle tutarlı pozlarla verir. Kamera odanın ortasında, zeminin 1,5 m üstünde döner."""

import dataclasses
import itertools
import json
import math
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from kasif import recording, replay, station
from kasif.engine import Result, Window
from kasif.engine_process import EngineError
from kasif.evaluation import camera_rotation
from kasif.fake_engine import FakeEngine
from kasif.mapping import FREE, UNKNOWN
from kasif.selector import Keyframe
from kasif.source import Frame, RecordingSource

FRAMES = 120
DEG_PER_FRAME = 0.6  # 18°/s: seçicinin dönüş sınırının altında
PITCH = -30.0
HEIGHT = 1.5


def pose(index: int) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3] = replay.NED_TO_UP @ camera_rotation(PITCH, DEG_PER_FRAME * index)
    out[:3, 3] = [0.0, 0.0, HEIGHT]
    return out


def make_flight(folder: Path, frames: int, texture: Any, encode: Any, maker: Any) -> recording.Recording:
    images = texture([(2.0 * k, 0.0) for k in range(frames)])
    path = maker(
        folder,
        encode(images),
        yaw=lambda t: DEG_PER_FRAME * t * 30 / 1000,
        pitch=lambda t: PITCH,
        size=(images[0].shape[1], images[0].shape[0]),
    )
    return recording.load(path)


@pytest.fixture
def flight(tmp_path: Path, texture_frames, encode_frames, recording_maker) -> recording.Recording:  # type: ignore[no-untyped-def]
    return make_flight(tmp_path / "kayit", FRAMES, texture_frames, encode_frames, recording_maker)


@pytest.fixture(scope="module")
def long_flight(tmp_path_factory, texture_frames, encode_frames, recording_maker) -> recording.Recording:  # type: ignore[no-untyped-def]
    """İki kat uzun uçuş: haritanın baştan başlaması daha çok anahtar kare ister."""
    folder = tmp_path_factory.mktemp("uzun") / "kayit"
    return make_flight(folder, 2 * FRAMES, texture_frames, encode_frames, recording_maker)


def keyframes(rec: recording.Recording, line: station.Station) -> list[Keyframe]:
    """Kareleri sıraya alır ama işlemez (harita iş parçacığı yokmuş gibi)."""
    keys = [key for frame in RecordingSource(rec) for key in line.push(frame)]
    return keys + line.finish()


def test_runner_maps_a_recording_at_paced_speed(flight: recording.Recording, tmp_path: Path) -> None:
    pace = station.Pace(speed=40.0)  # 4 s'lik kayıt ~0,1 s'de
    plain = station.Settings(carry=False)  # sentetik kayıtta ToF yok: ilk bayrağı beklemeden çizilsin
    line = station.Station(FakeEngine(pose), pace.now, station.RecordedTelemetry(flight, pace.now), settings=plain)
    journal = tmp_path / "izleme.jsonl"
    runner = station.Runner(line, pace.frames(RecordingSource(flight)), journal).start()
    assert runner.wait(timeout_s=60.0)
    runner.stop()
    status = line.status()
    assert status.error is None
    assert status.finished
    assert status.keyframes >= 4
    assert status.mapped == status.keyframes
    assert status.queue == 0
    assert status.segments == 1
    assert status.verdict in station.TRUSTED
    assert status.telemetry is not None
    assert line.atlas.frames == status.mapped
    rows = [json.loads(row) for row in journal.read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["mapped"] == status.mapped
    assert rows[-1]["telemetry_t"] is not None
    summary = station.summarize(journal)
    assert summary.mapped == status.mapped
    assert summary.queue_max >= 0
    # Geride kalış makinenin o anki hızına bağlı (40 kat hızda oynatma saatinin 2 s'si gerçekte 50 ms; kapsam ölçümü
    # kodu yavaşlatınca harita yetişmeyebilir): sıfır olması beklenmez, özetin hesabı günlükle tutmalı.
    late = [row for row in rows if row["wait_ms"] is not None and row["wait_ms"] > 2000.0]
    assert summary.behind_s == pytest.approx(len(late) * station.JOURNAL_PERIOD_S)


def test_status_ages_follow_the_clock(flight: recording.Recording) -> None:
    now = [0.0]
    first = next(iter(flight.telemetry))
    line = station.Station(FakeEngine(pose), lambda: now[0], lambda: first)
    empty = line.status()
    assert math.isinf(empty.frame_age_ms)
    assert math.isinf(empty.map_age_ms)
    assert math.isinf(empty.lost_ms)
    assert empty.position is None
    assert empty.segments == 0
    keys = keyframes(flight, line)
    assert flight.packets is not None
    now[0] = float(flight.packets.t_bridge[-1]) + 250.0  # son kareden 250 ms sonra
    waiting = line.status()
    assert waiting.queue == len(keys)
    assert waiting.wait_ms == pytest.approx(now[0] - keys[0].frame.t)
    assert waiting.frame_age_ms == pytest.approx(250.0)
    assert waiting.telemetry_age_ms == pytest.approx(now[0] - first.t)
    line.process(keys[0])
    after = line.status()
    assert after.queue == len(keys) - 1
    assert after.map_age_ms == pytest.approx(now[0] - keys[0].frame.t)
    assert after.wait_ms == pytest.approx(now[0] - keys[1].frame.t)
    assert after.mapped == 1
    assert not math.isnan(after.work_ms)


def test_position_heading_and_clearance_are_in_east_north_up(flight: recording.Recording) -> None:
    line = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))  # ilk bayraksız
    assert math.isinf(float(line.clearance(np.zeros(3))[0]))  # harita boş
    for key in keyframes(flight, line):
        line.process(key)
    status = line.status()
    assert status.position is not None
    assert status.heading_deg is not None
    assert np.allclose(status.position, 0.0, atol=0.05)  # kamera ilk karenin yerinde döner
    last = line.placements[-1].id
    turned = (DEG_PER_FRAME * last) % 360.0
    # dünyanın yönleri ilk karenin gimbalinden: gimbal açısı karenin anına fark tahmincisinin ilk değeriyle eşlenir
    # (yapay kayıtta gerçek fark 0; 18°/s dönüşte ~3°)
    assert abs((status.heading_deg - turned + 180.0) % 360.0 - 180.0) < 5.0
    assert status.pitch_deg == pytest.approx(PITCH, abs=3.0)  # son bilinen karenin eğimi (otopilot oraya bakar)
    # 1 m önde, kameranın gördüğü boşlukta: 30° aşağı, kuzeyden 30° doğuya (doğu, kuzey, yukarı). En yakın engel
    # görülen boşluğun kıyısı (bilinmeyenin sınırı; kasif.mapping) ya da zemin. Yukarı ekseni ters çevrilseydi nokta
    # kameranın görmediği yukarıda kalırdı: bilinmeyen yer engel sayılır, uzaklık 0.
    ahead = np.array([0.433, 0.75, -0.5])
    inside, unseen = line.clearance(np.stack([ahead, ahead * np.array([1.0, 1.0, -1.0])]))
    assert 0.0 < inside < 1.0
    assert unseen == 0.0
    assert float(line.clearance(np.zeros(3))[0]) > 0.0  # kameranın kendi yeri: görülmedi ama drone orada, boş
    east, north, up = np.array([-0.4, 0.433, 0.9]), np.array([0.2, 0.75]), np.array([-1.4, -0.5, 0.5, 1.0])
    slab = line.lattice(east, north, up)  # (yukarı, kuzey, doğu)
    points = [[e, n, u] for u in up for n in north for e in east]
    assert slab.shape == (4, 2, 3)
    assert slab.reshape(-1).tolist() == line.state(np.array(points)).tolist()
    assert slab[1, 1, 1] == FREE  # önde
    assert slab[3, 1, 1] == UNKNOWN  # görülmemiş yukarı


def test_position_follows_the_velocity_between_keyframes(flight: recording.Recording) -> None:
    """Harita kareyi geriden işler: son bilinen yere, o karenin anından beri DJI'ın hızıyla alınan yol eklenir (KDA:
    kuzey, doğu, aşağı). Durup kalkan drone'un yolu "hız × geçen süre" sayılmaz (ilk gerçek uçuşun hatası)."""
    line = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))
    keys = keyframes(flight, line)
    for key in keys:
        line.process(key)
    before = line.status()
    assert before.position is not None
    last = keys[-1].frame
    speeds = [(0.0, 0.0, 0.0)] * 100 + [(0.3, -0.1, 0.0)] * 10  # 10 s durur, 1 s gider
    for k, velocity in enumerate(speeds, 1):
        line.push(dataclasses.replace(last, t=line._last_frame_t + 100.0, index=last.index + k, velocity=velocity))
    now = line.status()
    assert now.position == pytest.approx(np.add(before.position, (-0.1, 0.3, 0.0)), abs=0.02)
    assert now.moved_m == pytest.approx(math.hypot(0.3, 0.1), abs=0.02)
    for k, altitude in enumerate((1.0, 0.9, 0.7), 1):  # DJI dikey hızı 0 söylerken alçalıyor: altimetre bilir
        moment = line._last_frame_t + 100.0
        line.push(
            dataclasses.replace(last, t=moment, index=last.index + 200 + k, velocity=(0.0, 0.0, 0.0), altitude=altitude)
        )
        if k == 1:
            now = line.status()
    assert now.position is not None
    assert line.status().position == pytest.approx(np.add(now.position, (0.0, 0.0, -0.3)), abs=1e-6)


def test_the_last_frame_knows_what_is_ahead(flight: recording.Recording) -> None:
    """Refleks: son karenin kendi derinliğinden, gidilen yönde ilk yüzeye uzaklık; haritadaki yere bakmaz. Alınan yol
    düşülür; kameranın bakmadığı yönde ve eski karede bilgi yok (sonsuz)."""
    first = next(frame for frame in RecordingSource(flight) if frame.usable)
    clock = [first.t]
    line = station.Station(FakeEngine(pose), lambda: clock[0])
    north = np.array([0.0, 0.3, 0.0])  # doğu, kuzey, yukarı
    assert math.isinf(line.ahead(north))
    camera = np.array([[380.0, 0.0, 252.0], [0.0, 380.0, 140.0], [0.0, 0.0, 1.0]])
    wall = np.full((1, 280, 504), 2.0, np.float32)  # kuzeyde, 2 m'de
    seen = Result([0], wall, wall, camera[None], np.eye(4)[None], (504, 280), 1.0, 0.0, 0.0)
    line.push(first)
    line._glance = station.Glance(first.t, station._glanced(seen, camera_rotation(0.0, 0.0)))
    assert line.ahead(north) == pytest.approx(2.0)
    assert math.isinf(line.ahead(-north))
    assert math.isinf(line.ahead(np.array([0.3, 0.0, 0.0])))
    for k in range(1, 11):  # 1 s kuzeye
        line.push(dataclasses.replace(first, t=first.t + 100.0 * k, index=first.index + k, velocity=(0.3, 0.0, 0.0)))
    assert line.ahead(north) == pytest.approx(1.7, abs=0.02)
    clock[0] = first.t + 60_000.0
    assert math.isinf(line.ahead(north))


def test_loops_are_searched_after_the_frame_is_on_the_map(flight: recording.Recording) -> None:
    """Canlıda kare haritaya döngü aramasını beklemeden girer (place); arama boş vakitte (tidy), bir aday bir adım.
    Sonuç, aramayı hemen yapan process'inkiyle aynı."""
    quick = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))
    steady = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))
    for key, same in zip(keyframes(flight, quick), keyframes(flight, steady), strict=True):
        before = quick.status().mapped
        quick.place(key)
        assert quick.status().mapped == before + 1
        while quick.tidy():
            pass
        steady.process(same)
    assert quick.loops is not None
    assert steady.loops is not None
    assert not quick.loops.pending
    assert quick.loops.events == steady.loops.events or len(quick.loops.events) == len(steady.loops.events)
    assert quick.loops.poses.keys() == steady.loops.poses.keys()
    assert all(np.allclose(p, steady.loops.poses[i]) for i, p in quick.loops.poses.items())


class Failing(FakeEngine):
    """Belli bir karede motor süreci hata verir (EngineProcess'in EngineError'ı)."""

    failing: int = -1

    def run(self, window: Window) -> Result:
        if self.failing in window.ids:
            raise EngineError("sahte süreç: bilerek hata")
        return super().run(window)


def test_engine_error_skips_the_keyframe(flight: recording.Recording) -> None:
    engine = Failing(pose)
    line = station.Station(engine, lambda: 0.0)
    keys = keyframes(flight, line)
    engine.failing = keys[2].frame.index
    placed = [line.process(key) for key in keys]
    assert placed[2] is None
    assert all(p is not None for p in placed[:2])
    status = line.status()
    assert status.engine_errors >= 1
    assert status.queue == 0
    assert status.mapped == len(keys) - status.engine_errors


class Broken(FakeEngine):
    def run(self, window: Window) -> Result:
        raise ValueError("beklenmedik hata")


def test_unexpected_error_stops_the_map_and_is_reported(flight: recording.Recording) -> None:
    line = station.Station(Broken(pose), lambda: 0.0)
    runner = station.Runner(line, RecordingSource(flight)).start()
    assert runner.wait(timeout_s=30.0)
    runner.stop()
    status = line.status()
    assert status.error is not None
    assert "beklenmedik hata" in status.error
    assert "test_station.py:" in status.error  # günlükten nerede olduğu da bulunur
    assert not status.finished


def test_pace_holds_frames_until_their_time(flight: recording.Recording) -> None:
    pace = station.Pace(speed=4.0)
    assert pace.now() == -math.inf  # oynatma başlamadı
    start = time.perf_counter()
    frames = list(pace.frames(RecordingSource(flight)))
    elapsed = time.perf_counter() - start
    expected = (frames[-1].t - frames[0].t) / 1000.0 / 4.0  # 4 s'lik kayıt dört kat hızda ~1 s
    assert elapsed >= 0.9 * expected
    assert pace.now() >= frames[-1].t


def test_recorded_telemetry_follows_the_playback_clock(flight: recording.Recording) -> None:
    samples = list(flight.telemetry)
    now = [samples[0].t - 1.0]
    latest = station.RecordedTelemetry(flight, lambda: now[0])
    assert latest() is None
    now[0] = samples[3].t + 1.0
    assert latest() == samples[3]


def test_weak_and_failed_views_are_kept_for_revisit(flight: recording.Recording) -> None:
    engine = Failing(pose)
    line = station.Station(engine, lambda: 0.0)
    keys = keyframes(flight, line)
    line.process(keys[0])
    weak = dataclasses.replace(keys[1], weak=True)
    line.process(weak)
    first = station.heading(weak.view)
    assert line.status().revisit == (pytest.approx(first),)
    line.process(keys[2])  # güvenilir: yönü yakınsa (20°) yeniden bakılacak yön silinir
    after = station.heading(keys[2].view)
    near = abs((after - first + 180.0) % 360.0 - 180.0) <= station.REVISIT_DEG
    assert len(line.status().revisit) == (0 if near else 1)
    engine.failing = keys[3].frame.index
    line.process(keys[3])  # motor hata verdi: bu bakış da yeniden çekilmeli
    assert line.status().revisit[-1] == pytest.approx(station.heading(keys[3].view))


def test_watch_records_every_keyframe_with_the_station_pose(flight: recording.Recording) -> None:
    """Görselleştirmenin kaydı (ölçümde --gorsel): her işlenen anahtar karede kareyle, istasyonun o anki pozuyla ve
    haritasıyla çağrılır."""
    calls: list[tuple[int, bool, int]] = []
    watch = SimpleNamespace(
        frame=lambda index, image, pose, closer, obstacles, frames, segments: calls.append(
            (index, bool(np.isfinite(pose).all()), frames)
        )
    )
    line = station.Station(FakeEngine(pose), lambda: 0.0)
    line.watch = watch  # type: ignore[assignment]
    for key in keyframes(flight, line):
        line.process(key)
    assert [c[0] for c in calls] == [p.id for p in line.placements]
    assert all(known for _, known, _ in calls)  # kopmasız uçuş: her karenin pozu biliniyor
    assert [c[2] for c in calls] == sorted(c[2] for c in calls)  # harita büyüyor


def test_heading_is_a_compass_angle() -> None:
    assert station.heading(np.array([0.0, 1.0, 0.0])) == pytest.approx(90.0)  # doğu
    assert station.heading(np.array([0.8, 0.0, 0.6])) == pytest.approx(0.0)  # kuzey, aşağı eğik
    assert station.heading(np.array([0.0, -1.0, 0.0])) == pytest.approx(270.0)  # batı


def test_repeated_playback_shifts_frames_and_telemetry(flight: recording.Recording) -> None:
    """Uzun oynatma: kayıt art arda verilir; her turda karelerin anı bir tur, numaraları paket sayısı kadar ileri
    kayar. Telemetri şimdiki turun örneğini, anı o tura kaydırılmış olarak verir."""
    turn = station.period(flight)
    assert flight.packets is not None
    count = len(flight.packets.t_bridge)
    frames = list(station.repeated(flight, 3, turn))
    assert len(frames) == 3 * count
    assert [f.index for f in frames] == list(range(3 * count))
    assert frames[count].t == pytest.approx(frames[0].t + turn)
    assert frames[2 * count + 5].t == pytest.approx(frames[5].t + 2 * turn)
    assert all(b.t > a.t for a, b in itertools.pairwise(frames))
    samples = list(flight.telemetry)
    now = [samples[3].t + 1.0 + 2 * turn]
    latest = station.RecordedTelemetry(flight, lambda: now[0], turn)
    sample = latest()
    assert sample is not None
    assert sample.t == pytest.approx(samples[3].t + 2 * turn)
    assert sample.attitude == samples[3].attitude


def test_scale_is_carried_unless_turned_off() -> None:
    """Ölçeğin çapalardan taşınması canlı hatta da açık (sahibinin kararı, 2026-12-17); ayarla kapanır."""
    line = station.Station(FakeEngine(pose), lambda: 0.0)
    plain = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))
    assert line.scale is not None
    assert line.scale.carry
    assert plain.scale is not None
    assert not plain.scale.carry


def test_replay_uses_the_scale_only_with_tof(flight: recording.Recording) -> None:
    """Ölçüm kipi ToF'suz eski kayıtta ölçeği (ve ilk bayrağı) kullanmaz: ilk anahtar kareler de haritaya girer."""
    assert not station.recorded_tof(flight)  # yapay kayıtta ToF yok
    sample = next(iter(flight.telemetry))
    with_tof = SimpleNamespace(telemetry=[dataclasses.replace(sample, tof=0.0), dataclasses.replace(sample, tof=1.2)])
    assert station.recorded_tof(with_tof)  # type: ignore[arg-type]
    on_ground = SimpleNamespace(telemetry=[dataclasses.replace(sample, tof=0.0)])
    assert not station.recorded_tof(on_ground)  # type: ignore[arg-type]


def test_map_waits_for_the_scale(flight: recording.Recording) -> None:
    """İlk bayrak (sahibinin kararı, 2026-12-17): taşınan ölçek ToF'la doğrulanmadan harita çizilmez; zincir ve konum
    sürer. Doğrulanınca sonraki kareler çizilir, öncekiler hiç çizilmez (yanlış boyda olabilirlerdi)."""
    line = station.Station(FakeEngine(pose), lambda: 0.0)
    assert line.scale is not None
    keys = keyframes(flight, line)
    for key in keys[:2]:
        line.process(key)
    status = line.status()
    assert not status.scale_ready
    assert status.mapped == 2
    assert line.atlas.frames == 0
    line.scale.ready = True  # ToF'un üç ölçümü taşınan ölçeği tuttu (kasif.scale; burada elle)
    for key in keys[2:]:
        line.process(key)
    status = line.status()
    assert status.scale_ready
    assert line.atlas.frames == len(keys) - 2
    assert math.isinf(status.scale_age_ms)  # sentetik kayıtta ToF yok


def test_live_engine_does_not_patch_a_broken_chain(flight: recording.Recording) -> None:
    """Canlı motorda parça köprüsü yok (sahibinin kararı, 2026-12-13): kopan zincirin yeni parçası bir döngüyle
    bağlanana kadar haritaya girmez. Kesintisiz uçuşta harita durmaz."""
    assert not station.Settings().loops.bridge
    line = station.Station(FakeEngine(pose), lambda: 0.0)
    assert not line.status().paused
    for key in keyframes(flight, line):
        line.process(key)
    assert line.status().segments == 1
    assert not line.status().paused


def turned(key: Keyframe, degrees: float) -> Keyframe:
    """Anahtar karenin aynısı, gimbali degrees kadar başka yöne bakarken."""
    gimbal = key.frame.gimbal
    assert gimbal is not None
    frame = dataclasses.replace(key.frame, gimbal=(gimbal[0], gimbal[1], gimbal[2] + degrees))
    return dataclasses.replace(key, frame=frame, view=camera_rotation(gimbal[1], gimbal[2] + degrees)[:, 2])


def test_map_starts_over_when_the_chain_breaks_before_anything_is_drawn(long_flight: recording.Recording) -> None:
    """Ölçek doğrulanmadan (harita boşken) kopan zincir uçuşun geri kalanını bekletmez: harita kopan kareyle baştan
    başlar. Çizilmiş harita ise korunur: yeni parça bağlanana kadar durur (sahibinin kararı, 2026-12-13)."""
    line = station.Station(FakeEngine(pose), lambda: 0.0)
    keys = keyframes(long_flight, line)
    assert len(keys) >= 6
    for key in keys[:2]:
        line.process(key)
    old = line.scale
    beyond = [turned(key, 90.0) for key in keys[2:]]  # kamera birden başka yere baktı: sıçrama, yeni parça
    line.process(beyond[0])
    status = line.status()
    assert (status.restarts, status.segments, status.paused) == (1, 1, False)
    assert status.mapped == 3  # işlenen kare sayısı geri gitmez
    assert status.position is not None  # yeni haritanın ilk karesi
    assert [p.id for p in line.placements] == [beyond[0].frame.index]
    assert line.scale is not old  # ilk bayrak da baştan
    assert line.scale is not None
    line.scale.ready = True
    for key in beyond[1:-1]:
        line.process(key)
    drawn = line.atlas.frames
    assert drawn > 0
    line.process(turned(keys[-1], -90.0))
    status = line.status()
    assert (status.restarts, status.segments, status.paused) == (1, 2, True)
    assert line.atlas.frames == drawn


def test_renew_leaves_the_old_map_and_starts_from_here(long_flight: recording.Recording) -> None:
    """ "Yeni harita" düğmesi: eski harita bırakılır; sıradaki eski kareler yenisine girmez; ilk iyi kare yeni haritanın
    ilk karesidir."""
    line = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(carry=False))
    frames = list(RecordingSource(long_flight))
    before = [key for frame in frames[:FRAMES] for key in line.push(frame)]
    for key in before[:-1]:
        line.process(key)
    assert line.atlas.frames > 0
    line.renew()
    status = line.status()
    assert (status.restarts, status.segments, status.position) == (1, 0, None)
    assert not len(line.overview()[0])
    assert line.process(before[-1]) is None  # sırada bekleyen eski kare
    assert line.status().queue == 0
    after = [key for frame in frames[FRAMES:] for key in line.push(frame)]
    assert after[0].reason == "ilk"
    for key in after:
        line.process(key)
    status = line.status()
    assert status.segments == 1
    assert status.mapped == len(before) - 1 + len(after)
    assert line.placements[0].id == after[0].frame.index
    assert line.atlas.frames == len(after)


def test_renew_drops_the_keyframe_being_processed(flight: recording.Recording) -> None:
    """Motor bir pencereyi hesaplarken "Yeni harita"ya basılırsa o pencerenin sonucu yeni haritaya girmez."""
    asked: list[station.Station] = []

    class Interrupted(FakeEngine):
        def run(self, window: Window) -> Result:
            for target in asked:
                target.renew()
            asked.clear()
            return super().run(window)

    line = station.Station(Interrupted(pose), lambda: 0.0, settings=station.Settings(carry=False))
    keys = keyframes(flight, line)
    line.process(keys[0])
    asked.append(line)
    assert line.process(keys[1]) is None
    status = line.status()
    assert (status.restarts, status.segments, status.queue) == (1, 0, len(keys) - 2)
    assert line.placements == []


def test_mapping_switch_starts_and_stops_the_keyframes(flight: recording.Recording) -> None:
    """Haritalamanın düğmesi (sahibinin isteği, 2026-12-18): kapalıyken anahtar kare yok; açılınca ilk iyi kare anahtar
    kare olur; durunca yine yok."""
    frames = list(RecordingSource(flight))
    plain = station.Settings(mapping=False, carry=False)
    line = station.Station(FakeEngine(pose), lambda: 0.0, settings=plain)
    assert [key for frame in frames[:40] for key in line.push(frame)] == []
    assert line.status().mapping == "kapalı"
    assert not line.mapping_on
    line.set_mapping(True)
    keys = [key for frame in frames[40:80] for key in line.push(frame)]
    assert keys
    assert keys[0].reason == "ilk"
    assert line.status().mapping == "açık"
    line.set_mapping(False)
    assert [key for frame in frames[80:] for key in line.push(frame)] == []
    assert line.status().mapping == "kapalı"


def test_live_flight_maps_only_in_the_air(flight: recording.Recording) -> None:
    """Yer koruması (canlı uçuşta): yerdeki, kalkıştaki (yükselirken) ve alçaktaki kareler anahtar kare olmaz; drone
    yerden 0,5 m yükselip havada durunca harita başlar, inince yine bekler (2026-12-18: yedi sim oturumunun hepsinde
    zincir yerdeki kareyle başlayıp kalkıştan sonra koptu)."""
    frames = list(RecordingSource(flight))
    line = station.Station(FakeEngine(pose), lambda: 0.0, settings=station.Settings(airborne=True, carry=False))

    def at(frame: Frame, flying: bool, tof: float, climb: float = 0.0) -> Frame:
        return dataclasses.replace(frame, flying=flying, tof=tof, velocity=(0.0, 0.0, -climb))

    parked = [at(f, False, 0.0) for f in frames[:20]]
    rising = [at(f, True, 0.3 + 0.04 * k, climb=0.5) for k, f in enumerate(frames[20:40])]
    low = [at(f, True, 0.3) for f in frames[40:50]]  # havada duruyor ama alçak
    hover = [at(f, True, 1.2) for f in frames[50:90]]
    landed = [at(f, False, 0.0) for f in frames[90:]]
    assert [key for frame in parked + rising + low for key in line.push(frame)] == []
    assert line.status().mapping == "bekliyor"
    assert [key for frame in hover for key in line.push(frame)]
    assert line.status().mapping == "açık"
    assert [key for frame in landed for key in line.push(frame)] == []
    assert line.status().mapping == "bekliyor"
