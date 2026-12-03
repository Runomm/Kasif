"""kasif.lag: video ile telemetri arasındaki fark ve uçarken öğrenen tahminci. Değerleri bilinen sentetik kayıtlarla:
görüntü telemetriden bilerek geç gösterilir; tahminci farkı bulur, kaynak da açıları ona göre hesaplar."""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from kasif import lag, measure, protocol, recording
from kasif.source import Frame, RecordingSource

T0 = 1_700_000_000_000.0
FRAME_MS = 1000 / 30
SCALE = 3.0  # görüntü derece başına 3 piksel kayar


def window(lag_ms: float, r: float = 0.95) -> lag.LagWindow:
    return lag.LagWindow("pitch", 0.0, lag_ms, r, 60)


def sweeping(
    folder: Path,
    maker: Callable[..., Path],
    encode,
    texture,
    sweep,
    true_lag: float,
    axis: str = "pitch",
    broken_start: bool = False,
) -> Path:
    """Dokulu sahne; kamera taramayı (sweep) telemetriden true_lag ms geç gösterir. pitch: gimbal taraması, görüntü
    dikey kayar; yaw: gövde döner (yaw kuzeyden geçer), kamera önüne bakar, görüntü yatay kayar; spin: aynı dönüş,
    kamera tam aşağı bakar, görüntü döner. broken_start: ilk I-kare bozuk; ona dayanan kareler de sonraki I-kareye
    kadar kullanılamaz (zamanlama değişmez)."""
    times = [round(index * FRAME_MS) for index in range(300)]  # 10 s
    moves = [sweep(t - true_lag) - sweep(0) for t in times]  # karenin çekildiği andaki açı değişimi
    if axis == "pitch":
        packets = encode(texture([(0.0, SCALE * m) for m in moves]), gop=30)
    elif axis == "yaw":
        packets = encode(texture([(-SCALE * m, 0.0) for m in moves]), gop=30)
    else:  # sağa dönünce sahne ekranda saat yönünün tersine döner
        packets = encode(texture([(0.0, 0.0)] * len(moves), turns=moves), gop=30)
    if broken_start:
        packets[0] = b"\x00\x00\x00\x01\x09\xf0"  # yalnız erişim birimi ayracı: içinde kare yok
    if axis == "pitch":
        return maker(folder, packets, pitch=sweep, size=(320, 180))

    def heading(t: float) -> float:  # 165°'den 195°'ye döner: telemetride 180'den −180'e atlar
        return (205.0 + sweep(t) + 180.0) % 360.0 - 180.0

    down = -90.0 if axis == "spin" else 0.0
    return maker(folder, packets, yaw=heading, pitch=lambda t: down, size=(320, 180))


def replay(folder: Path, estimator: lag.LagEstimator | None = None) -> tuple[list[Frame], RecordingSource]:
    source = RecordingSource(recording.load(folder), estimator)
    return list(source), source


def test_window_is_accepted_if_strong_and_plausible() -> None:
    assert window(150.0).accepted
    assert not window(150.0, r=0.7).accepted  # zayıf ilişki
    assert not window(-50.0).accepted  # görüntü telemetriden önce gelemez
    assert not window(450.0).accepted


def test_estimate_is_the_median_of_recent_windows() -> None:
    """Tek bir yanlış ölçüm (300 ms) farkı kaydırmaz; fark değişirse tahmin son 5 pencereyi izler."""
    estimator = lag.LagEstimator()
    assert estimator.lag_ms == lag.INITIAL_MS
    estimator.add(window(100.0, r=0.5))
    assert estimator.lag_ms == lag.INITIAL_MS  # zayıf pencere kabul edilmez
    for value in (100.0, 100.0, 300.0, 100.0):
        estimator.add(window(value))
    assert estimator.lag_ms == 100.0
    for _ in range(5):
        estimator.add(window(160.0))
    assert estimator.lag_ms == 160.0
    assert len(estimator.windows) == 10


def test_motion_windows() -> None:
    """Tarama: saniyede 5°'den hızlı ve en az 3 telemetri süren dönüş. Tek örneklik kıpırtı tarama değil. Kamera aşağı
    bakarken gövde dönüşü görüntüyü döndürür, kaydırmaz: yaw değil spin penceresi açılır. Kamera −30°'den yukarı
    bakınca aynı dönüş yaw olur."""
    t = np.arange(0.0, 3000.0, 100.0)
    pitch = np.full(len(t), -90.0)
    pitch[5] = -80.0  # kıpırtı
    pitch[15:25] = -90.0 + 2.0 * np.arange(1, 11)  # 1 s'de 20°: tarama
    pitch[25:] = -70.0
    yaw = np.arange(len(t)) * 3.0  # baştan sona 30°/s dönüş
    # tarama 1,4–2,4 s (türev komşu örneklerden); pencere iki yanda 1 s geniş
    assert lag.motion_windows(t, {"pitch": pitch, "yaw": yaw}) == [("pitch", 400.0, 3400.0), ("spin", -1000.0, 3900.0)]
    forward = np.full(len(t), -10.0)
    assert lag.motion_windows(t, {"pitch": forward, "yaw": yaw}) == [("yaw", -1000.0, 3900.0)]
    assert lag.motion_windows(t[:2], {"pitch": pitch[:2], "yaw": yaw[:2]}) == []


def test_spin_angle() -> None:
    """Tam aşağı bakarken dönüşün hepsi, önüne bakarken hiçbiri, 30° aşağıda yarısı görüntüyü döndürür."""
    yaw = np.array([0.0, 10.0, 20.0])
    assert lag.spin_angle(np.full(3, -90.0), yaw) == pytest.approx([0.0, 10.0, 20.0])
    assert lag.spin_angle(np.zeros(3), yaw) == pytest.approx([0.0, 0.0, 0.0])
    assert lag.spin_angle(np.full(3, -30.0), yaw) == pytest.approx([0.0, 5.0, 10.0])
    assert len(lag.spin_angle(np.empty(0), np.empty(0))) == 0


def test_learns_from_gimbal_sweeps(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep) -> None:
    """Gerçek fark 250 ms; tahminci 185'ten başlar. İlk tarama bitince farkı öğrenir; sonraki karelerin açısı doğru.
    İlk I-kare bozuk: ilk 30 kare kullanılamaz, tahminci onları atlar."""
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 250.0, broken_start=True)
    frames, source = replay(folder)
    assert source.lag.lag_ms == pytest.approx(250.0, abs=10)
    assert sum(w.accepted for w in source.lag.windows) >= 2

    def error(frame: Frame) -> float:  # karenin gimbal açısı ile gösterdiği gerçek açı arasındaki fark
        assert frame.gimbal is not None
        return abs(frame.gimbal[1] - sweep(frame.t - T0 - 250.0))

    moving = [f for f in frames if f.gimbal is not None and 1300 < f.t - T0 < 2500]
    learned = [f for f in frames if f.gimbal is not None and 5800 < f.t - T0 < 7500]
    assert min(error(f) for f in moving) > 1.0  # öğrenmeden önce: (250 − 185) ms × 20°/s ≈ 1,3°
    assert max(error(f) for f in learned) < 0.3  # öğrendikten sonra


def test_learns_from_turns(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep) -> None:
    """Gövde döner (yaw 180°'den geçer), kamera ileriye bakar; görüntü yatay kayar. Gerçek fark 160 ms."""
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 160.0, axis="yaw")
    _, source = replay(folder)
    assert {w.axis for w in source.lag.windows if w.accepted} == {"yaw"}
    assert source.lag.lag_ms == pytest.approx(160.0, abs=10)


def test_learns_from_turns_while_looking_down(
    tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep
) -> None:
    """Kamera tam aşağı bakarken gövde döner: görüntü kaymaz, kendi ortası çevresinde döner. Gimbal oynamadan da fark
    bulunur; gerçek kayıtlardaki gövde dönüşlerinin çoğu böyle. Gerçek fark 180 ms."""
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 180.0, axis="spin")
    _, source = replay(folder)
    assert {w.axis for w in source.lag.windows if w.accepted} == {"spin"}
    assert source.lag.lag_ms == pytest.approx(180.0, abs=10)


def test_every_takeoff_recalibrates(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep) -> None:
    """Sahibinin kararı (2026-11-27): her kalkışta fark yeniden ölçülür. İlk uçuşta gerçek fark 250 ms; 9–11. s yerde;
    ikinci uçuşta 100 ms. İkinci kalkıştan sonra ilk ölçüme kadar son bilinen fark (250) kullanılır ve "ölçülmedi"
    denir; ilk taramadan sonra fark 100 olur. Eski ölçümler bırakılmasaydı medyan 250'de kalırdı."""

    def true_lag(t: float) -> float:
        return 250.0 if t < 10_000 else 100.0

    times = [round(index * FRAME_MS) for index in range(600)]  # 20 s
    offsets = [(0.0, SCALE * (sweep(t - true_lag(t)) - sweep(0))) for t in times]
    packets = encode_frames(texture_frames(offsets), gop=30)
    folder = recording_maker(tmp_path, packets, pitch=sweep, flying=lambda t: not 9000 <= t < 11_000, size=(320, 180))
    source = RecordingSource(recording.load(folder))
    before = None
    for frame in source:
        if before is None and frame.t - T0 > 14_000:  # ikinci kalkıştan sonra, ilk tarama ölçülmeden önce
            before = (source.lag.lag_ms, source.lag.age_ms, source.lag.stale)
    assert before is not None
    assert before[0] == pytest.approx(250.0, abs=10)
    assert before[1:] == (None, True)
    assert source.lag.lag_ms == pytest.approx(100.0, abs=10)
    assert source.lag.age_ms is not None
    assert not source.lag.stale


def test_stale_after_a_minute_without_a_turn(
    tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep
) -> None:
    """Sahibinin kuralı: uçarken fark en geç 60 s'de bir yeniden ölçülmeli. Son ölçümden 60 s sonra hâlâ dönüş yoksa
    fark "eski" sayılır; drone yerdeyse sayılmaz."""
    _, source = replay(sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 250.0))
    estimator = source.lag
    measured = estimator.measured_ms
    assert measured is not None
    assert not estimator.stale

    def hover(after: float, flying: bool = True) -> None:  # dönmeden duran drone'un telemetrisi
        message = {"type": "telem", "t": measured + after, "gimbal": [0.0, -40.0, 0.0], "flying": flying}
        estimator.telemetry(protocol.telemetry(message))

    hover(59_000.0)
    assert not estimator.stale
    hover(61_000.0)
    assert estimator.stale
    assert estimator.age_ms == pytest.approx(61_000.0)
    hover(62_000.0, flying=False)
    assert not estimator.stale  # yerde


def test_video_ahead_of_telemetry_is_rejected(
    tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep
) -> None:
    """Görüntü telemetriden 100 ms önce dönüyor: olamaz, demek ki ölçüm yanlış. Pencere ölçülür ama kabul edilmez."""
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, -100.0)
    _, source = replay(folder)
    assert [w.lag_ms for w in source.lag.windows] == pytest.approx([-100.0] * len(source.lag.windows), abs=10)
    assert source.lag.windows
    assert source.lag.lag_ms == lag.INITIAL_MS


def test_does_not_learn_on_the_ground(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep) -> None:
    """Drone yerdeyken (ör. elde taşınırken) görüntünün kayması gimbal açısına bağlı değil; pencere ölçülmez. Kayıtlarda
    yerdeki pencereler dağınık çıktı (15–210 ms)."""
    times = [round(index * FRAME_MS) for index in range(300)]
    offsets = [(0.0, SCALE * (sweep(t - 250.0) - sweep(0))) for t in times]
    packets = encode_frames(texture_frames(offsets), gop=30)
    _, source = replay(recording_maker(tmp_path, packets, pitch=sweep, flying=False, size=(320, 180)))
    assert (source.lag.lag_ms, source.lag.windows) == (lag.INITIAL_MS, [])


def test_static_scene_keeps_the_initial_lag(
    tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep
) -> None:
    """Telemetri tarama gösteriyor ama görüntü kımıldamıyor: pencere kabul edilmez, fark değişmez."""
    packets = encode_frames(texture_frames([(0.0, 0.0)] * 200), gop=30)
    _, source = replay(recording_maker(tmp_path, packets, pitch=sweep, size=(320, 180)))
    assert not any(w.accepted for w in source.lag.windows)
    assert source.lag.lag_ms == lag.INITIAL_MS


def test_fixed_lag_does_not_learn(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep) -> None:
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 250.0)
    _, source = replay(folder, lag.LagEstimator(90.0, learn=False))
    assert (source.lag.lag_ms, source.lag.windows) == (90.0, [])


def test_telemetry_going_back_in_time_is_skipped() -> None:
    """Aynı ya da geri giden damgalı telemetri türevi bozardı; atlanır, açısız telemetri de. Değerin geldiği an (K1)
    geri giderse de açı geçmişine eklenmez."""
    estimator = lag.LagEstimator()
    for t, pitch in ((0.0, -40.0), (100.0, -38.0), (100.0, 0.0), (50.0, 0.0), (200.0, -36.0)):
        estimator.telemetry(protocol.telemetry({"type": "telem", "t": t, "gimbal": [0.0, pitch, 0.0]}))
    estimator.telemetry(protocol.telemetry({"type": "telem", "t": 300.0}))
    assert estimator.lag_ms == lag.INITIAL_MS
    assert estimator.windows == []
    stamped = lag.LagEstimator()
    for t, arrived in ((100.0, 100.0), (200.0, 50.0)):
        message = {"type": "telem", "t": t, "gimbal": [0.0, -40.0, 0.0], "gimbal_t": arrived}
        stamped.telemetry(protocol.telemetry(message))
    assert len(stamped._telemetry) == 1


def test_stale_first_angle_is_skipped() -> None:
    """Bağlanınca ilk telemetride gimbal açısının anı geçmişten (20 s) eski olabilir: gimbal uzun süredir kımıldamıyor.
    Bu açı geçmişe girmez; eskiden geçmiş boşalıyor ve tahminci çöküyordu (IndexError, 2026-12-03). Sonraki
    telemetride aynı değer mesajın anına yerleşir ve geçmişe girer."""
    estimator = lag.LagEstimator()
    old = 100_000.0 - lag.HISTORY_MS - 5_000.0
    for t in (100_000.0, 100_100.0):
        message = {"type": "telem", "t": t, "gimbal": [0.0, -40.0, 0.0], "gimbal_t": old}
        estimator.telemetry(protocol.telemetry(message))
    assert [row[0] for row in estimator._telemetry] == [100_100.0]


def test_history_is_bounded(tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep, monkeypatch) -> None:
    """Uzun uçuşta bellek büyümez: yalnız son 20 s tutulur (testte 4 s). Bir tarama penceresi (3,5 s) yine sığar."""
    monkeypatch.setattr(lag, "HISTORY_MS", 4000.0)
    folder = sweeping(tmp_path, recording_maker, encode_frames, texture_frames, sweep, 250.0)
    _, source = replay(folder)
    assert source.lag.lag_ms == pytest.approx(250.0, abs=10)
    assert len(source.lag._rows) <= 122  # 4 s'de 120 kare aralığı; iki uç dahil
    assert len(source.lag._telemetry) <= 41


def test_rotation_needs_trackable_corners(texture_frames) -> None:
    """Köşesi olmayan kareden ya da köşeleri sonraki karede bulunamayan çiftten dönme çıkmaz."""
    scene = texture_frames([(0.0, 0.0)])[0][:, :, 0]
    flat = np.full_like(scene, 128)
    assert lag.image_rotation(flat, scene) is None  # köşe yok
    assert lag.image_rotation(scene, flat) is None  # köşeler sonraki karede yok
    assert lag.image_rotation(scene, scene) == pytest.approx(0.0, abs=0.01)


def test_rotation_when_tracking_is_lost(texture_frames, monkeypatch) -> None:
    """İzleme noktaların çoğunu kaybederse (ör. kare bir anda karardı) dönme yazılmaz; iki noktadan azıyla dönme
    uydurmak OpenCV'de hata verirdi."""
    scene = texture_frames([(0.0, 0.0)])[0][:, :, 0]

    def lost(previous, current, points, moved):  # hiçbir nokta bulunamadı
        return points, np.zeros((len(points), 1), np.uint8), np.zeros((len(points), 1), np.float32)

    monkeypatch.setattr(lag.cv2, "calcOpticalFlowPyrLK", lost)
    assert lag.image_rotation(scene, scene) is None


def test_lag_is_measured_from_the_moment_the_value_arrived(
    tmp_path: Path, recording_maker, encode_frames, texture_frames, sweep
) -> None:
    """K1: görüntü 250 ms geç; telemetrideki değer de mesajdan 100 ms önce gelmiş (gerçekte 0–100 ms). Köprü değerin
    anını yollarsa fark ona göre ölçülür: 250 ms, hep aynı. Damgasız eski köprüde 150 ms çıkardı: bayatlık farka karışır
    ve seanstan seansa değişir (2026-11-27 masa testleri). Kaynak da ölçüm aracı da aynı sonucu bulur. (Bayatlık 100 ms:
    değerler taramanın köşelerine denk gelsin; yoksa doğrusal ara değer köşeleri keser, testte birkaç ms sapma olur.)"""
    times = [round(index * FRAME_MS) for index in range(300)]
    packets = encode_frames(texture_frames([(0.0, SCALE * (sweep(t - 250.0) - sweep(0))) for t in times]), gop=30)
    for stamped, expected in ((True, 250.0), (False, 150.0)):
        folder = recording_maker(
            tmp_path / str(stamped), packets, pitch=sweep, stale_ms=100.0, stamped=stamped, size=(320, 180)
        )
        _, source = replay(folder)
        assert source.lag.lag_ms == pytest.approx(expected, abs=10)
        offline = measure.measure_lag(recording.load(folder))
        assert offline is not None
        assert offline.lag_ms == pytest.approx(expected, abs=10)
