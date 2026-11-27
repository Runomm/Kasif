"""kasif.measure: ölçüm aracı, değerleri bilinen sentetik kayıtlarla. En önemlisi: görüntüye bilerek konan video ile
telemetri farkını araç gimbal taramasından geri bulur."""

import dataclasses
import json
import math
from pathlib import Path

import av
import numpy as np
import pytest

from kasif import config, lag, measure, recording
from kasif.decoder import DecodeError, Decoder

T0 = 1_700_000_000_000.0
FRAME_MS = 1000 / 30


def write_clock(folder: Path, rows: list[tuple[float, float, float]]) -> None:
    lines = [json.dumps({"t_pc": t, "offset_ms": offset, "rtt_ms": rtt}) for t, offset, rtt in rows]
    (folder / "clock.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_spread() -> None:
    result = measure.spread(np.arange(101, dtype=float))
    assert result == measure.Spread(count=101, median=50.0, p5=5.0, p95=95.0, max=100.0)
    assert measure.spread(np.empty(0)) is None


def test_clock_offset_drift_and_round_trip() -> None:
    """Saat farkı 2 dakikada milyonda 20 kayıyor. Gidiş-dönüşü uzun (30 ms) örnekler 10 ms yanlış; her 10 s'lik
    pencerede en kısa gidiş-dönüşlü örnek alındığı için kayma doğru bulunur."""
    t = np.arange(0.0, 120_000.0, 500.0)
    rtt = np.where(np.arange(len(t)) % 2 == 0, 10.0, 30.0)
    offset = 100.0 + 20e-6 * t + np.where(rtt > 10, 10.0, 0.0)
    clock = recording.Clock(t_pc=T0 + t, offset_ms=offset, rtt_ms=rtt)
    times, offsets = measure.clock_offsets(clock)
    assert len(times) == 12
    assert np.all(offsets == pytest.approx(100.0 + 20e-6 * (times - T0)))
    report = measure.measure_clock(clock)
    assert report.drift_ppm == pytest.approx(20.0, abs=0.01)
    assert report.rtt_ms is not None
    assert report.rtt_ms.median == 20.0
    short = recording.Clock(t_pc=T0 + t[:20], offset_ms=offset[:20], rtt_ms=rtt[:20])
    assert measure.measure_clock(short).drift_ppm is None  # 10 s kayma için yetmez


def test_latency_from_bridge_to_pc(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Köprü saati PC'ninkinden 1234,5 ms geride; kare PC'ye köprüden 8 ms sonra varıyor."""
    folder = recording_maker(tmp_path, encode_h264(30))
    frames = (folder / "frames.csv").read_text(encoding="utf-8").splitlines()
    rows = [frames[0]]
    for line in frames[1:]:  # t_pc = köprü damgası PC saatinde + 8
        fields = line.split(",")
        fields[3] = f"{float(fields[1]) + 1234.5 + 8:.1f}"
        rows.append(",".join(fields))
    (folder / "frames.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    write_clock(folder, [(T0 + k * 500.0, -1234.5, 10.0) for k in range(5)])
    latency = measure.measure_latency(recording.load(folder))
    assert latency is not None
    assert (latency.median, latency.max) == pytest.approx((8.0, 8.0))
    assert measure.measure_latency(recording.load(recording_maker(tmp_path / "saatsiz", encode_h264(3)))) is None


def test_timing(tmp_path: Path, encode_h264, recording_maker) -> None:
    """30 kare/s, her 12 karede bir I-kare, telemetri 10 Hz; kare 20'den önce akış 200 ms duraklıyor."""
    folder = recording_maker(tmp_path, encode_h264(40))
    lines = (folder / "frames.csv").read_text(encoding="utf-8").splitlines()
    for index in range(21, 41):  # başlık satırı 0; kare 20 ve sonrası 200 ms geç
        fields = lines[index].split(",")
        fields[1] = str(float(fields[1]) + 200)
        lines[index] = ",".join(fields)
    (folder / "frames.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    timing = measure.measure_timing(recording.load(folder))
    assert timing.frame_ms is not None
    assert timing.frame_ms.median == pytest.approx(33, abs=1)
    assert timing.telemetry_ms is not None
    assert timing.telemetry_ms.median == pytest.approx(100)
    assert timing.keyframe_every == 12
    assert (timing.long_intervals, timing.longest_ms) == (1, pytest.approx(233, abs=1))


def test_timing_without_video(tmp_path: Path, encode_h264, recording_maker) -> None:
    folder = recording_maker(tmp_path, encode_h264(2))
    (folder / "frames.csv").unlink()
    (folder / "video.h264").unlink()
    timing = measure.measure_timing(recording.load(folder))
    assert (timing.frame_ms, timing.keyframe_every, timing.long_intervals) == (None, None, 0)
    assert timing.telemetry_ms is not None


def test_losses(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Kare 5 yolda kayboldu: 6–11 kullanılamaz (kayıp kare koruması, çözmeden)."""
    packets = encode_h264(16)
    report = measure.measure_losses(recording.load(recording_maker(tmp_path, packets[:5] + packets[6:])))
    assert report is not None
    assert [(loss.reason, loss.frames) for loss in report.losses] == [("fiş atladı: 5 beklenirken 6", 6)]
    assert (report.unusable, report.bridge_dropped) == (6, None)  # 1.0 biçimi: sıra numarası yok


def test_unreadable_packet_is_a_loss(tmp_path: Path, encode_h264, recording_maker) -> None:
    packets = encode_h264(13)
    packets[3] = b"\x00\x00\x00\x01\x09\xf0"  # dilim yok
    report = measure.measure_losses(recording.load(recording_maker(tmp_path, packets)))
    assert report is not None
    assert report.losses[0].reason == "paket 3: pakette kare dilimi yok"


def test_bridge_dropped_frames(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Köprünün sıra numarası 5'ten 9'a atlıyor: 3 kare köprüde atıldı. Kare 20'den önce yeni bir bağlantı (hello)
    kuruldu; oradaki boşluk sayılmaz."""
    folder = recording_maker(tmp_path, encode_h264(30))
    lines = (folder / "frames.csv").read_text(encoding="utf-8").splitlines()
    seq = [*range(6), *range(9, 23), *range(500, 510)]
    numbered = [lines[0] + ",seq"] + [f"{line},{number}" for line, number in zip(lines[1:], seq, strict=True)]
    (folder / "frames.csv").write_text("\n".join(numbered) + "\n", encoding="utf-8")
    hello_at = T0 + round(19.5 * FRAME_MS) + 8  # kare 19 ile 20 arası, PC saati
    event = {"type": "hello", "role": "bridge", "proto": 2, "t_pc": hello_at}
    (folder / "events.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")
    report = measure.measure_losses(recording.load(folder))
    assert report is not None
    assert report.bridge_dropped == 3


def test_decoding(tmp_path: Path, encode_h264, recording_maker) -> None:
    packets = encode_h264(20)
    report = measure.measure_decoding(recording.load(recording_maker(tmp_path, packets)))
    assert report is not None
    assert (report.packets, report.single, report.errors) == (20, 20, 0)
    assert report.ms is not None
    broken = recording_maker(tmp_path / "bozuk", packets[1:])  # I-kare yok: P-kareler çözülemez
    report = measure.measure_decoding(recording.load(broken))
    assert report is not None
    assert report.errors > 0


def test_video_lag_from_gimbal_sweeps(tmp_path: Path, encode_frames, texture_frames, recording_maker, sweep) -> None:
    """Gimbal 20°/s ile aşağı yukarı tarar. Görüntü telemetriden 120 ms geç: t anında damgalanan kare, gimbalin
    t − 120 ms'deki açısını gösterir. Görüntü derece başına 3 piksel kayar (kamera yukarı dönünce sahne aşağı)."""
    true_lag, scale = 120.0, 3.0
    times = [round(index * FRAME_MS) for index in range(300)]  # 10 s
    offsets = [(0.0, scale * (sweep(t - true_lag) - sweep(0))) for t in times]
    packets = encode_frames(texture_frames(offsets), gop=30)
    folder = recording_maker(tmp_path, packets, pitch=sweep, size=(320, 180))
    report = measure.measure_lag(recording.load(folder))
    assert report is not None
    assert len(report.accepted) >= 3
    assert all(window.axis == "pitch" for window in report.windows)
    assert report.lag_ms == pytest.approx(true_lag, abs=10)
    assert report.focal_px == pytest.approx(scale * 180 / math.pi, rel=0.1)  # 320 piksel genişlikte, küçültmesiz


def test_video_lag_from_turns(tmp_path: Path, encode_frames, texture_frames, recording_maker, sweep) -> None:
    """Gövde ileriye bakarken (gimbal 0°) döner; görüntü yatay kayar, sağa dönünce sola. Fark yine bulunur."""
    true_lag, scale = 160.0, 3.0
    times = [round(index * FRAME_MS) for index in range(300)]
    offsets = [(-scale * (sweep(t - true_lag) - sweep(0)), 0.0) for t in times]
    packets = encode_frames(texture_frames(offsets), gop=30)
    folder = recording_maker(tmp_path, packets, yaw=sweep, pitch=lambda t: 0.0, size=(320, 180))
    report = measure.measure_lag(recording.load(folder))
    assert report is not None
    assert {window.axis for window in report.accepted} == {"yaw"}
    assert report.lag_ms == pytest.approx(true_lag, abs=10)
    assert report.focal_px is None  # odak yalnız gimbal taramalarından


def test_no_lag_without_motion_or_video(tmp_path: Path, encode_h264, recording_maker) -> None:
    folder = recording_maker(tmp_path, encode_h264(30))
    report = measure.measure_lag(recording.load(folder))
    assert report == measure.LagReport([], None, None, None, None)
    (folder / "frames.csv").unlink()
    (folder / "video.h264").unlink()
    assert measure.measure_lag(recording.load(folder)) is None


def test_no_lag_on_the_ground(tmp_path: Path, encode_frames, texture_frames, recording_maker, sweep) -> None:
    """Kaynaktaki gibi: drone yerdeyken geçen taramalar ölçülmez. Masa testinde ise drone masada kımıldamadan durur,
    yalnız gimbal oynar: o zaman yerdeki taramalar da sayılır."""
    offsets = [(0.0, 3.0 * (sweep(round(index * 1000 / 30) - 120.0) - sweep(0))) for index in range(300)]
    packets = encode_frames(texture_frames(offsets), gop=30)
    rec = recording.load(recording_maker(tmp_path, packets, pitch=sweep, flying=False, size=(320, 180)))
    assert measure.measure_lag(rec) == measure.LagReport([], None, None, None, None)
    desk = measure.measure_lag(rec, ground=True)
    assert desk is not None
    assert desk.lag_ms == pytest.approx(120.0, abs=10)


def test_static_scene_gives_no_accepted_window(
    tmp_path: Path, encode_frames, texture_frames, recording_maker, sweep
) -> None:
    """Telemetri tarama gösteriyor ama görüntü kımıldamıyor (ör. kamera kapalı): pencere kabul edilmez, fark yok."""
    packets = encode_frames(texture_frames([(0.0, 0.0)] * 200), gop=30)
    folder = recording_maker(tmp_path, packets, pitch=sweep, size=(320, 180))
    report = measure.measure_lag(recording.load(folder))
    assert report is not None
    assert report.accepted == []
    assert report.lag_ms is None


def test_frame_motions_edge_cases(
    tmp_path: Path, encode_h264, encode_frames, texture_frames, recording_maker, monkeypatch
) -> None:
    """Videosuz kayıt, videonun dışındaki pencere, birbirine benzemeyen kareler (faz ilişkisi zayıf, köşeler
    izlenemez) ve çözülemeyen I-kare hareket vermez; bozuk I-kareden sonra sonraki I-kareyle ölçme sürer."""
    flat = recording.load(recording_maker(tmp_path / "duz", encode_h264(30)))
    assert len(measure.frame_motions(flat, T0 + 5000, T0 + 6000)) == 0  # pencere videonun dışında
    rng = np.random.default_rng(1)
    noise = [np.repeat(rng.integers(0, 256, (180, 320, 1), dtype=np.uint8), 3, axis=2) for _ in range(10)]
    unrelated = recording.load(recording_maker(tmp_path / "gurultu", encode_frames(noise), size=(320, 180)))
    assert len(measure.frame_motions(unrelated, T0, T0 + 400)) == 0
    videoless = recording.load(recording_maker(tmp_path / "videosuz", encode_h264(2)))
    videoless = recording.Recording(**{**videoless.__dict__, "packets": None, "video": None, "codec": None})
    assert len(measure.frame_motions(videoless, T0, T0 + 100)) == 0
    keyless = recording.load(recording_maker(tmp_path / "ikaresiz", encode_h264(30)[1:]))  # I-kareyle başlamıyor
    assert len(measure.frame_motions(keyless, T0, T0 + 100)) == 0
    packets = encode_frames(texture_frames([(0.0, float(k)) for k in range(60)]), gop=30)
    damaged = recording.load(recording_maker(tmp_path / "bozuk", packets, size=(320, 180)))

    class BrokenFirstFrame(Decoder):  # ilk I-kare çözülemiyor; ona dayanan P-kareler de çözülemez
        def decode(self, index: int, payload: bytes) -> list[av.VideoFrame]:
            if index == 0:
                raise DecodeError("paket 0 çözülemedi")
            return super().decode(index, payload)

    monkeypatch.setattr(measure, "Decoder", BrokenFirstFrame)
    rows = measure.frame_motions(damaged, T0, T0 + 2000)
    assert len(rows) == 29  # yalnız ikinci I-kareden (30) sonraki çiftler
    assert rows[:, 3] == pytest.approx(1.0, abs=0.1)  # her karede 1 piksel aşağı
    assert rows[:, 4] == pytest.approx(0.0, abs=0.1)  # dönme yok


def test_markdown_shows_the_lag() -> None:
    report_lag = measure.LagReport(
        [lag.LagWindow("pitch", 0.0, 150.0, 0.95, 80), lag.LagWindow("yaw", 0.0, 170.0, 0.9, 60)],
        160.0,
        155.0,
        165.0,
        870.4,
    )
    timing = measure.TimingReport(None, None, None, 0, None)
    report = measure.Report("kayit", 10.0, 0, measure.ClockReport(None, None), None, timing, None, None, report_lag)
    assert "| kayit | — | — | 160 (155–165) | 2/2 (1 + 1 + 0) | 870 |" in measure.markdown([report])


def test_report_and_command_line(tmp_path: Path, encode_h264, recording_maker, monkeypatch, capsys) -> None:
    root = tmp_path / "kayitlar"
    recording_maker(root / "ornek", encode_h264(40))
    write_clock(root / "ornek", [(T0 + k * 10_000.0, 0.0, 9.0) for k in range(8)])
    (root / "videosuz").mkdir()
    monkeypatch.setattr(config, "load", lambda: config.Paths(tmp_path / "modeller", root))
    assert measure.main([]) == 0
    out = capsys.readouterr().out
    assert "| ornek | 2 | 40 | 8 / 8 / 8 | 9 | +0 |" in out
    assert "| ornek | 33 (33–34) | 100 (100–100) | 12 | 0 (34) | 0 (0) | — |" in out
    assert "| ornek | 40/40 (0 hata) |" in out
    assert "| videosuz | 0 | 0 | — | — | — |" in out
    assert measure.main(["--hizli", "ornek"]) == 0
    out = capsys.readouterr().out
    assert "| ornek | — | — | — | 0/0 (0 + 0 + 0) | — |" in out
    assert "videosuz" not in out


def desk_recording(folder: Path, maker, encode, latency: float, visible: bool = True) -> Path:
    """Masa testi kaydı: ekran 15 kez, 0,8–1,2 s arayla siyahla beyaz arasında değişir; kamera değişimi latency ms sonra
    köprüye ulaştırır. Köprünün saati PC'ninkiyle aynı; kare PC'ye köprüden 8 ms sonra varır. visible=False: kamera
    ekrana bakmıyor."""
    changes = T0 + 1000.0 + np.cumsum(np.random.default_rng(3).uniform(800.0, 1200.0, 15))
    count = int((changes[-1] - T0 + 1500.0) / FRAME_MS)
    images = []
    for index in range(count):
        captured = T0 + round(index * FRAME_MS) - latency  # karenin çekildiği an
        bright = visible and np.searchsorted(changes, captured, side="right") % 2 == 1
        images.append(np.full((48, 64, 3), 220 if bright else 30, np.uint8))
    folder = maker(folder, encode(images, gop=30))
    write_clock(folder, [(T0 + k * 1000.0, 0.0, 10.0) for k in range(int(count * FRAME_MS / 1000) + 2)])
    rows = [json.dumps({"t_pc": float(t), "bright": index % 2 == 0}) for index, t in enumerate(changes)]
    (folder / "screen.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return folder


def test_desk_test_latency(tmp_path: Path, encode_frames, recording_maker) -> None:
    """Kamera ekrandaki değişimi 180 ms sonra köprüye ulaştırıyor. Değişim bir karenin çekimi sırasında olursa ancak
    sonraki kare onu gösterir: ölçü 180–213 ms arasında. PC'ye varış 8 ms daha geç."""
    rec = recording.load(desk_recording(tmp_path, recording_maker, encode_frames, 180.0))
    report = measure.measure_screen(rec)
    assert report is not None
    assert (report.changes, report.seen) == (15, 15)
    assert report.to_bridge_ms is not None
    assert report.to_pc_ms is not None
    assert report.to_bridge_ms.p5 >= 180.0
    assert report.to_bridge_ms.max <= 180.0 + FRAME_MS + 1
    assert report.to_pc_ms.median == pytest.approx(report.to_bridge_ms.median + 8.0)


def test_desk_test_edge_cases(tmp_path: Path, encode_frames, recording_maker) -> None:
    """Kamera ekrana bakmıyorsa değişim görülmez; saat örneği yoksa yalnız PC'ye varış ölçülür; masa testi olmayan
    kayıtta ölçü yok."""
    hidden = recording.load(desk_recording(tmp_path / "gormuyor", recording_maker, encode_frames, 180.0, visible=False))
    assert measure.measure_screen(hidden) == measure.ScreenReport(15, 0, None, None)
    folder = desk_recording(tmp_path / "saatsiz", recording_maker, encode_frames, 180.0)
    (folder / "clock.jsonl").unlink()
    clockless = measure.measure_screen(recording.load(folder))
    assert clockless is not None
    assert (clockless.seen, clockless.to_bridge_ms) == (15, None)
    assert clockless.to_pc_ms is not None
    plain = recording.load(recording_maker(tmp_path / "duz", encode_frames([np.zeros((48, 64, 3), np.uint8)] * 3)))
    assert measure.measure_screen(plain) is None


def test_desk_test_survives_a_bad_frame_and_an_unseen_change(
    tmp_path: Path, encode_frames, recording_maker, monkeypatch
) -> None:
    """Çözülemeyen bir kare ölçümü bozmaz. Video bittikten sonraki değişim hiçbir karede görülmez; sayılır ama gecikme
    vermez."""
    folder = desk_recording(tmp_path, recording_maker, encode_frames, 180.0)
    with (folder / "screen.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps({"t_pc": T0 + 60_000.0, "bright": True}) + "\n")

    class OneBadFrame(Decoder):
        def decode(self, index: int, payload: bytes) -> list[av.VideoFrame]:
            if index == 40:
                raise DecodeError("paket 40 çözülemedi")
            return super().decode(index, payload)

    monkeypatch.setattr(measure, "Decoder", OneBadFrame)
    report = measure.measure_screen(recording.load(folder))
    assert report is not None
    assert (report.changes, report.seen) == (16, 15)


def test_markdown_shows_the_desk_test() -> None:
    """Masa testi tablosu yalnız masa testi kaydı varsa yazılır. Telemetrinin kendi gecikmesi en çok: kameradan
    köprüye gecikmenin p5'i − video ile telemetri arasındaki fark."""
    timing = measure.TimingReport(None, None, None, 0, None)
    difference = measure.LagReport([lag.LagWindow("pitch", 0.0, 120.0, 0.95, 80)], 120.0, 120.0, 120.0, None)
    to_bridge = measure.Spread(58, median=205.0, p5=190.0, p95=225.0, max=240.0)
    to_pc = measure.Spread(58, median=215.0, p5=199.0, p95=236.0, max=250.0)
    desk = measure.ScreenReport(60, 58, to_bridge, to_pc)
    clock = measure.ClockReport(None, None)
    report = measure.Report("masa", 90.0, 0, clock, None, timing, None, None, difference, desk)
    text = measure.markdown([report])
    assert "| masa | 60 (58) | 190 / 205 / 225 | 199 / 215 / 236 | 120 | 70 |" in text
    assert "## Masa testi" not in measure.markdown([dataclasses.replace(report, screen=None)])
