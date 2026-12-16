"""kasif.selector: anahtar kare seçimi (karar 0011). Sentetik kareler: 30 kare/s; bakış gimbalin açılarından; görüntü
dokulu (net), bulanık ya da düz (düz duvar)."""

import json
import math
from pathlib import Path
from typing import Any

import av
import cv2
import numpy as np
import pytest

from kasif import recording
from kasif.selector import (
    CLIMB_M,
    DARK_MEAN,
    LIVE,
    MOVE_M,
    REPLAY,
    SILENCE_MS,
    STEP_DEG,
    TURN_DPS,
    Selector,
    brightness,
    sharpness,
)
from kasif.source import Frame, RecordingSource

FPS = 30.0
TEXTURE = np.random.default_rng(0).integers(0, 256, (180, 320, 3), dtype=np.uint8)
BLURRED = cv2.GaussianBlur(TEXTURE, (0, 0), 4)
FLAT = np.full((180, 320, 3), 128, np.uint8)
DARK = (TEXTURE // 40).astype(np.uint8)  # dokulu ama ortalaması ~3: ışık sönmüş
DIM = (TEXTURE // 6).astype(np.uint8)  # ortalaması ~21: canlıda karanlık sayılır, kayıttan işlerken değil


def frame(
    i: int,
    yaw: float,
    image: np.ndarray = TEXTURE,
    pitch: float = 0.0,
    velocity: tuple[float, float, float] | None = (0.0, 0.0, 0.0),
    altitude: float | None = 1.0,
    tof: float | None = None,
    usable: bool = True,
    angles: bool = True,
) -> Frame:
    picture = av.VideoFrame.from_ndarray(image, format="rgb24") if usable else None
    gimbal = (0.0, pitch, yaw) if angles else None
    return Frame(i, i * 1000 / FPS, False, usable, picture, None, gimbal, velocity, altitude, tof)


def run(frames: list[Frame], selector: Selector | None = None) -> tuple[list, Selector]:
    selector = Selector() if selector is None else selector
    keys = [key for f in frames for key in selector.push(f)]
    return keys + selector.finish(), selector


def turning(seconds: float, yaw, **kwargs) -> list[Frame]:
    return [frame(i, yaw(i / FPS), **kwargs) for i in range(int(seconds * FPS))]


def test_slow_turn_gives_a_keyframe_every_15_degrees() -> None:
    """Bakış 10°/s döner: her 15°'de bir anahtar kare. Kareler aynı netlikte; vakit gelince ilk iyi kare alınır."""
    keys, selector = run(turning(9.0, lambda s: 10.0 * s))
    assert [k.reason for k in keys] == ["ilk"] + ["bakış"] * 5
    assert all(STEP_DEG <= k.step_deg < STEP_DEG + 1 for k in keys[1:])
    assert all(k.turn_dps == pytest.approx(10.0, rel=0.01) and not k.weak for k in keys)
    assert sum(selector.rejected.values()) == 0


def test_fast_turn_is_rejected_and_the_first_good_frame_after_it_is_taken() -> None:
    """2–3,5 s arası bakış 60°/s döner. Dönüşteki kareler reddedilir; yerine dönüş bitip 0,15 s geçince gelen ilk iyi
    kare alınır. Bakış sıçraması (90°) anahtar karede yazılıdır; pencere kurulurken kullanılır."""
    keys, selector = run(turning(6.0, lambda s: 0.0 if s < 2 else min(90.0, 60.0 * (s - 2))))
    first, second = keys
    assert (first.frame.t, first.step_deg) == (0.0, 0.0)
    assert second.frame.t / 1000 == pytest.approx(3.5 + 0.15, abs=1 / FPS)
    assert second.step_deg == pytest.approx(90.0)
    assert (second.turn_dps, second.weak, second.reason) == (0.0, False, "bakış")
    assert selector.rejected["dönüş"] > 0


def test_tilt_is_the_gimbal_pitch_rate() -> None:
    """Eğilme hızı yalnız gimbalin eğiminin değişimi (zincir, gimbal eğilirken zemini ölçmez: kasif.chain.TILT_DPS).
    Gimbal 1–2,5 s arası 0°'den −30°'ye 20°/s iner, 3. saniyeden sonra bakış 10°/s döner: inişte seçilen anahtar karenin
    eğilme hızı 20°/s; dönüşte seçilenlerinki 0, dönüş hızları 10°/s × cos 30°."""
    frames = [
        frame(i, 10.0 * max(0.0, i / FPS - 3.0), pitch=-20.0 * min(1.5, max(0.0, i / FPS - 1.0)))
        for i in range(int(7.0 * FPS))
    ]
    keys, _ = run(frames)
    assert [k.reason for k in keys] == ["ilk", "bakış", "bakış", "bakış", "bakış"]
    assert [k.tilt_dps for k in keys] == pytest.approx([0.0, 20.0, 0.0, 0.0, 0.0])
    assert all(k.turn_dps == pytest.approx(10.0 * math.cos(math.radians(30.0))) for k in keys[2:])


def test_replay_limits_take_fast_turn_and_dim_frames() -> None:
    """Kayıttan işlerken (REPLAY) sınırlar gevşek: 60°/s'lik dönüşte de her 15°'de bir anahtar kare alınır (canlıda
    dönüş bitene kadar hiç alınmaz); loş kare (parlaklık ~21) alınır, gerçekten karanlık kare (~3) yine alınmaz."""
    yaw = lambda s: 0.0 if s < 2 else min(90.0, 60.0 * (s - 2))  # noqa: E731
    live, _ = run(turning(6.0, yaw))
    replay, selector = run(turning(6.0, yaw), Selector(REPLAY))
    assert len(live) == 2
    assert len(replay) >= 6  # 0°, sonra dönüşte 15°'de bir
    assert max(k.turn_dps for k in replay) > 30.0
    assert selector.rejected["dönüş"] == 0
    dim, selector = run([frame(i, 0.0, image=DIM) for i in range(int(FPS))], Selector(REPLAY))
    assert len(dim) == 1
    assert brightness(cv2.cvtColor(DIM, cv2.COLOR_RGB2GRAY)) < DARK_MEAN  # canlıda karanlık
    dark, selector = run([frame(i, 0.0, image=DARK) for i in range(int(FPS))], Selector(REPLAY))
    assert dark == []
    assert selector.rejected["karanlık"] > 0


def test_long_fast_turn_gives_a_weak_keyframe_after_two_seconds() -> None:
    """Bakış 1. saniyeden sonra hep 60°/s döner. Vakit 15°'de gelir; 2 s iyi kare gelmeyince eldekilerin en iyisi
    zayıf anahtar kare olur (asla susmama)."""
    keys, _ = run(turning(4.5, lambda s: 0.0 if s < 1 else 60.0 * (s - 1)))
    weak = [k for k in keys if k.weak]
    assert weak
    assert all(k.turn_dps > TURN_DPS for k in weak)
    due = 1 + STEP_DEG / 60.0  # vaktin geldiği an, s
    assert due - 1 / FPS <= weak[0].frame.t / 1000 <= due + SILENCE_MS / 1000
    assert all(k.turn_dps <= TURN_DPS for k in keys if not k.weak)


def test_frames_without_angles_or_image_are_never_taken() -> None:
    """Açıları bilinmeyen (telemetri kesildi) ve kullanılamayan (kayıp) kareler anahtar kare olamaz."""
    frames = [frame(i, 10.0 * i / FPS, angles=not 30 <= i < 60, usable=not 90 <= i < 100) for i in range(150)]
    keys, selector = run(frames)
    taken = {k.frame.index for k in keys}
    assert not taken & set(range(30, 60))
    assert not taken & set(range(90, 100))
    assert selector.rejected["telemetri yok"] >= 30
    assert selector.rejected["kullanılamaz"] == 10


def test_low_sharpness_without_a_cause_is_accepted() -> None:
    """Düz duvar: netlik düşük ama yakın sahne ya da hızlı gidiş yok; kare kabul edilir (karar 0011)."""
    frames = [frame(i, 10.0 * i / FPS, image=TEXTURE if i < 100 else FLAT) for i in range(int(9 * FPS))]
    keys, _ = run(frames)
    wall = [k for k in keys if k.frame.index >= 100]
    assert wall
    assert not any(k.weak for k in wall)
    assert all(k.sharpness < 1 for k in wall)


@pytest.mark.parametrize(
    ("distance", "speed", "cause"),
    [(0.3, 0.0, "yakın"), (1.0, 1.0, "yakında hızlı"), (2.0, None, None)],
)
def test_low_sharpness_near_or_fast_nearby_is_rejected(distance: float, speed: float | None, cause: str | None) -> None:
    """Bulanık kare: sahne 0,5 m'den yakınsa ya da yakında hızlı gidiliyorsa (1 m'de 1 m/s, bakışta 57°/s) reddedilir;
    reddedilenin yerine iyi kare gelmezse 2 s sonra zayıf kare alınır. 2 m'de, hız bilinmiyorken nedeni yok: kabul."""
    selector = Selector()
    selector.distance_m = distance
    velocity = None if speed is None else (speed, 0.0, 0.0)
    frames = [
        frame(i, 10.0 * i / FPS, image=TEXTURE if i < 100 else BLURRED, velocity=velocity) for i in range(int(9 * FPS))
    ]
    keys, selector = run(frames, selector)
    blurred = [k for k in keys if k.frame.index >= 100]
    assert blurred
    if cause is None:
        assert not any(k.weak for k in blurred)
        assert sum(selector.rejected.values()) == 0
    else:
        assert all(k.weak for k in blurred)
        assert selector.rejected[cause] > 0


def test_tof_gives_the_distance_when_looking_down() -> None:
    """Kamera dümdüz aşağı bakıyor ve uzaklık bilinmiyor: zemine uzaklık ToF'tan (0,3 m) bulunur, bulanık kare
    reddedilir. Drone yükseldikçe (0,25 m/s) vakit gelir."""
    frames = [
        frame(
            i,
            0.0,
            image=TEXTURE if i < 120 else BLURRED,
            pitch=-90.0,
            velocity=None,
            altitude=1.0 + 0.25 * i / FPS,
            tof=0.3,
        )
        for i in range(int(8 * FPS))
    ]
    keys, selector = run(frames)
    assert {k.reason for k in keys} == {"ilk", "dikey"}
    assert selector.rejected["yakın"] > 0


def test_translation_and_climb_bring_the_time() -> None:
    """Bakış dönmeden yer değiştirme: yatayda 0,4 m'de (0,5 m/s ile 0,8 s), dikeyde 0,3 m'de (0,5 m/s ile 0,6 s). Kare
    aralığı yüzünden eşik en çok iki kare geç aşılır."""

    def gaps(keys: list) -> np.ndarray:
        return np.diff([k.frame.t / 1000 for k in keys])

    keys, _ = run([frame(i, 0.0, velocity=(0.5, 0.0, 0.0)) for i in range(int(3 * FPS))])
    assert [k.reason for k in keys] == ["ilk", "yatay", "yatay", "yatay"]
    assert all(MOVE_M / 0.5 - 1e-9 <= gap <= MOVE_M / 0.5 + 2 / FPS for gap in gaps(keys))
    for k in keys:  # kaba yer değişimi (zincirin parça köprüsü için): kuzeye hızın tümlevi
        np.testing.assert_allclose(k.moved, [0.5 * k.frame.t / 1000, 0.0, 0.0], atol=1e-9)
    keys, _ = run([frame(i, 0.0, velocity=None, altitude=1.0 + 0.5 * i / FPS) for i in range(int(2 * FPS))])
    assert [k.reason for k in keys] == ["ilk", "dikey", "dikey", "dikey"]
    assert all(CLIMB_M / 0.5 - 1e-9 <= gap <= CLIMB_M / 0.5 + 2 / FPS for gap in gaps(keys))
    for k in keys:  # dikey barometreden; KDA'da yukarı eksi
        np.testing.assert_allclose(k.moved, [0.0, 0.0, -0.5 * k.frame.t / 1000], atol=1e-9)
    keys, _ = run([frame(i, 0.0, velocity=None, altitude=None) for i in range(int(FPS))])
    np.testing.assert_allclose(keys[0].moved, [0.0, 0.0, 0.0])  # yükseklik bilinmiyorsa dikey 0


def test_the_sharpest_good_frame_of_the_settle_window_is_taken() -> None:
    """Vakit gelince 0,4 s'lik bekleyişteki iyi karelerin en neti alınır: her 5 kareden biri net, öbürleri bulanık."""
    images = [cv2.GaussianBlur(TEXTURE, (0, 0), 0.5 + n) for n in range(5)]
    keys, _ = run([frame(i, 10.0 * i / FPS, image=images[i % 5]) for i in range(int(9 * FPS))])
    assert len(keys) == 6
    assert all(k.frame.index % 5 == 0 for k in keys)


def test_sharpness_needs_an_image() -> None:
    with pytest.raises(ValueError, match="görüntüsü yok"):
        sharpness(frame(0, 0.0, usable=False))
    assert sharpness(frame(0, 0.0)) > sharpness(frame(0, 0.0, image=BLURRED)) > sharpness(frame(0, 0.0, image=FLAT))


def test_dark_frames_are_rejected_and_never_sent_as_weak_keyframes() -> None:
    """Işık 1–5 s arası söner. Karanlık kareler reddedilir; 2 s geçse de zayıf anahtar kare olarak gitmez (içinde bilgi
    yok, Nested'e gitse bozuk poz döner). Işık gelince ilk iyi kare alınır."""
    frames = [frame(i, 10.0 * i / FPS, image=DARK if 1.0 <= i / FPS < 5.0 else TEXTURE) for i in range(int(6 * FPS))]
    keys, selector = run(frames)
    assert [k.frame.t / 1000 >= 5.0 for k in keys] == [False, True]
    assert not any(k.weak for k in keys)
    assert selector.rejected["karanlık"] > 0


def test_brightness_is_the_mean_of_the_small_gray_image() -> None:
    assert brightness(np.zeros((180, 320), np.uint8)) == 0.0
    assert brightness(np.full((720, 1280), 128, np.uint8)) == pytest.approx(128.0)
    assert brightness(cv2.cvtColor(DARK, cv2.COLOR_RGB2GRAY)) < DARK_MEAN


def test_selector_tracks_since_when_dji_holds_position(
    tmp_path: Path, texture_frames: Any, encode_frames: Any, recording_maker: Any
) -> None:
    """Köprü 3.0.0'ın telemetrisi: konum kaynağı görüş (MVO), 1,0–1,4 s arası sağ çubuk ileri, 3,4 s'den sonra konum
    kaynağı yok. Anahtar kare, konumun ne zamandan beri güvenilir olduğunu ve dronun ne zamandan beri tutulduğunu taşır
    (zincirin hız ve yatay denetimleri; kasif.chain)."""
    images = texture_frames([(2.0 * k, 0.0) for k in range(120)])
    folder = recording_maker(
        tmp_path / "kayit",
        encode_frames(images),
        yaw=lambda t: 0.6 * t * 30 / 1000,  # 18°/s: ~0,8 s'de bir anahtar kare
        size=(images[0].shape[1], images[0].shape[0]),
    )
    path = folder / "telemetry.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    t0 = rows[0]["t"] + 500.0  # kayıt telemetriyi karelerden 0,5 s önce başlatır
    for row in rows:
        moment = row["t"] - t0
        row["pos_src"] = "MVO" if moment < 3400 else "NONE"
        row["rc"] = [0.0, 0.0, 0.0, 0.6 if 1000 <= moment < 1400 else 0.0]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    selector = Selector(LIVE)
    keys = [key for frame in RecordingSource(recording.load(folder)) for key in selector.push(frame)]
    keys += selector.finish()
    assert keys[0].held_since == keys[0].steady_since == t0  # ilk kareden (t0) beri
    later = [key for key in keys if 1800 < key.frame.t - t0 < 3300]
    assert later
    for key in later:
        assert key.steady_since == t0  # konum kaynağı başından beri güvenilir
        assert key.held_since - t0 >= 1400  # çubuk bırakıldıktan sonra yeniden başladı
    for key in keys:
        if key.frame.t - t0 > 3800:
            assert math.isinf(key.steady_since)
            assert math.isinf(key.held_since)


def test_a_requested_keyframe_is_taken_without_a_new_view() -> None:
    """Otopilot planlı bir bakışta ister (request): bakış değişmese de sıradaki iyi kare anahtar kare olur; istek bir
    kez karşılanır."""
    selector = Selector()
    still = [frame(i, 0.0) for i in range(60)]  # 2 s kımıldamadan
    keys = [key for f in still[:30] for key in selector.push(f)]
    assert [k.reason for k in keys] == ["ilk"]
    selector.request()
    keys = [key for f in still[30:] for key in selector.push(f)] + selector.finish()
    assert [k.reason for k in keys] == ["istek"]
    assert keys[0].step_deg == pytest.approx(0.0)
