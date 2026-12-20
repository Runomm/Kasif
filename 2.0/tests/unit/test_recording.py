"""kasif.recording: geçici klasörde kurulan sahte kayıtlarla okuma, hasar onarımı ve biçim hataları."""

import json
import re
from pathlib import Path

import pytest

from kasif import recording
from kasif.motion import INDOOR

HEADER = "packet,t_bridge,pts,t_pc,keyframe,bytes,width,height\n"


def chunk(index: int) -> bytes:
    """Sahte bir paket: Annex-B başlangıç kodu ve boyu pakete göre değişen içerik."""
    return b"\x00\x00\x00\x01" + bytes([index + 1]) * (index + 3)


def row(index: int, size: int, keyframe: bool, width: int = 1280, t_bridge: int | None = None) -> str:
    t = 1000 + 33 * index if t_bridge is None else t_bridge
    return f"{index},{t},{t + 40},{t + 220.5},{int(keyframe)},{size},{width},720\n"


def write_lines(path: Path, lines: list[object]) -> None:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


def make(folder: Path, video: str = "video.h264") -> list[bytes]:
    """Eksiksiz bir kayıt: 4 paket (0 ve 3 I-kare), 3 telemetri, 1 olay, 2 saat örneği."""
    (folder / "meta.json").write_text(json.dumps({"host": "10.0.0.2"}), encoding="utf-8")
    write_lines(
        folder / "telemetry.jsonl",
        [{"type": "telem", "t": 1000 + 100 * i, "att": [0, 0, i], "gimbal": [0, -30, i]} for i in range(3)],
    )
    write_lines(folder / "events.jsonl", [{"type": "ack", "id": 1, "ok": True, "err": None}])
    write_lines(
        folder / "clock.jsonl",
        [{"t_pc": 900.0, "offset_ms": None, "rtt_ms": None}, {"t_pc": 1900.0, "offset_ms": -210.5, "rtt_ms": 12.0}],
    )
    chunks = [chunk(i) for i in range(4)]
    rows = [row(i, len(c), i % 3 == 0) for i, c in enumerate(chunks)]
    (folder / "frames.csv").write_text(HEADER + "".join(rows), encoding="utf-8")
    (folder / video).write_bytes(b"".join(chunks))
    return chunks


def test_complete_recording(tmp_path: Path) -> None:
    chunks = make(tmp_path)
    rec = recording.load(tmp_path)
    assert rec.warnings == []
    assert rec.meta == {"host": "10.0.0.2"}
    assert [t.t for t in rec.telemetry] == [1000, 1100, 1200]
    assert rec.telemetry[2].gimbal == (0, -30, 2)
    assert rec.events == [{"type": "ack", "id": 1, "ok": True, "err": None}]
    assert rec.clock.offset_ms.tolist() == [-210.5]  # eşitlenmeden yazılan ilk örnek atlanır
    assert rec.codec == "h264"
    assert rec.packets is not None
    assert (len(rec.packets), rec.packets.width, rec.packets.height) == (4, 1280, 720)
    assert rec.packets.keyframe.tolist() == [True, False, False, True]
    assert rec.packets.t_bridge.tolist() == [1000, 1033, 1066, 1099]
    assert rec.packets.offset.tolist() == [0, 7, 15, 24]
    assert rec.packets.seq is None  # 1.0 kaydı: köprünün sıra numarası yok
    assert [payload for _, payload in rec.payloads()] == chunks


def test_sequence_numbers_of_a_2_0_recording(tmp_path: Path) -> None:
    """2.0'ın kayıt cihazı frames.csv'ye köprünün sıra numarasını da yazar. Son paket dosyaya sığmasa da sütun
    hizalı kalır."""
    chunks = make(tmp_path)
    rows = (tmp_path / "frames.csv").read_text(encoding="utf-8").splitlines()
    numbered = [rows[0] + ",seq"] + [f"{line},{40 + i}" for i, line in enumerate(rows[1:])]
    (tmp_path / "frames.csv").write_text("\n".join(numbered) + "\n", encoding="utf-8")
    (tmp_path / "video.h264").write_bytes(b"".join(chunks)[:-1])
    rec = recording.load(tmp_path)
    assert rec.packets is not None
    assert rec.packets.seq is not None
    assert rec.packets.seq.tolist() == [40, 41, 42]
    assert rec.warnings == ["video dosyası kısa: son 1 paket atıldı"]


def test_payloads_of_a_range(tmp_path: Path) -> None:
    """Paketler bir aralıktan da okunabilir: dosyada o paketin yerinden başlanır (ölçüm aracı böyle okur)."""
    chunks = make(tmp_path)
    rec = recording.load(tmp_path)
    assert list(rec.payloads(1, 3)) == [(1, chunks[1]), (2, chunks[2])]
    assert list(rec.payloads(3, 10)) == [(3, chunks[3])]  # aralık kayıttan uzunsa kayıtla biter
    assert list(rec.payloads(4)) == []


def test_hevc_video(tmp_path: Path) -> None:
    make(tmp_path, video="video.h265")
    assert recording.load(tmp_path).codec == "hevc"


def test_recording_without_video(tmp_path: Path) -> None:
    make(tmp_path)
    (tmp_path / "frames.csv").unlink()
    (tmp_path / "video.h264").unlink()
    rec = recording.load(tmp_path)
    assert (rec.video, rec.codec, rec.packets) == (None, None, None)
    assert list(rec.payloads()) == []
    assert len(rec.telemetry) == 3


def test_empty_folder(tmp_path: Path) -> None:
    rec = recording.load(tmp_path)
    assert (rec.meta, rec.telemetry, rec.events, rec.warnings) == ({}, [], [], [])
    assert len(rec.clock.t_pc) == 0


def test_header_only_frames_file(tmp_path: Path) -> None:
    (tmp_path / "frames.csv").write_text(HEADER, encoding="utf-8")
    (tmp_path / "video.h264").write_bytes(b"")
    rec = recording.load(tmp_path)
    assert rec.packets is not None
    assert (len(rec.packets), rec.warnings) == (0, [])


def test_short_video_drops_the_cut_packet(tmp_path: Path) -> None:
    chunks = make(tmp_path)
    video = tmp_path / "video.h264"
    video.write_bytes(video.read_bytes()[:-2])
    rec = recording.load(tmp_path)
    assert rec.warnings == ["video dosyası kısa: son 1 paket atıldı"]
    assert [payload for _, payload in rec.payloads()] == chunks[:3]


def test_extra_video_bytes_are_skipped(tmp_path: Path) -> None:
    make(tmp_path)
    with (tmp_path / "video.h264").open("ab") as file:
        file.write(chunk(9))
    rec = recording.load(tmp_path)
    assert rec.warnings == ["video dosyasının sonundaki 16 bayt satırsız, atlandı"]
    assert rec.packets is not None
    assert len(rec.packets) == 4


def test_half_written_last_line_is_skipped(tmp_path: Path) -> None:
    make(tmp_path)
    with (tmp_path / "telemetry.jsonl").open("a", encoding="utf-8") as file:
        file.write('{"type":"telem","t":13')
    rec = recording.load(tmp_path)
    assert rec.warnings == ["telemetry.jsonl:4: JSON nesnesi değil, atlandı"]
    assert len(rec.telemetry) == 3


@pytest.mark.parametrize(
    ("name", "line", "warning"),
    [
        ("telemetry.jsonl", {"type": "telem", "t": 1300, "att": [1, 2]}, "telemetry.jsonl:4: telem.att üç öğeli"),
        ("events.jsonl", {"name": "vs_state"}, "events.jsonl:2: 'type' alanı yok"),
        ("clock.jsonl", {"t_pc": "x", "offset_ms": 1, "rtt_ms": 2}, "clock.jsonl:3: t_pc sonlu bir sayı"),
    ],
)
def test_bad_line_is_skipped_and_reported(tmp_path: Path, name: str, line: object, warning: str) -> None:
    make(tmp_path)
    with (tmp_path / name).open("a", encoding="utf-8") as file:
        file.write(json.dumps(line) + "\n\n")  # boş satır sessizce atlanır
    warnings = recording.load(tmp_path).warnings
    assert len(warnings) == 1
    assert warnings[0].startswith(warning)


@pytest.mark.parametrize("text", ["[1]", "{"])
def test_meta_that_is_not_an_object(tmp_path: Path, text: str) -> None:
    (tmp_path / "meta.json").write_text(text, encoding="utf-8")
    rec = recording.load(tmp_path)
    assert (rec.meta, rec.warnings) == ({}, ["meta.json: JSON nesnesi değil, atlandı"])


def test_time_going_backwards_is_reported(tmp_path: Path) -> None:
    chunks = make(tmp_path)
    write_lines(tmp_path / "telemetry.jsonl", [{"type": "telem", "t": 2000}, {"type": "telem", "t": 1000}])
    rows = [row(i, len(c), i == 0, t_bridge=2000 - i) for i, c in enumerate(chunks)]
    (tmp_path / "frames.csv").write_text(HEADER + "".join(rows), encoding="utf-8")
    assert recording.load(tmp_path).warnings == [
        "telemetry.jsonl: köprü zamanı 1 kez geri gitti",
        "frames.csv: kare zamanı 3 kez geri gitti",
    ]


def test_first_packet_not_keyframe_is_reported(tmp_path: Path) -> None:
    chunks = make(tmp_path)
    rows = [row(i, len(c), False) for i, c in enumerate(chunks)]
    (tmp_path / "frames.csv").write_text(HEADER + "".join(rows), encoding="utf-8")
    assert recording.load(tmp_path).warnings == ["ilk paket I-kare değil: ilk I-kareye kadar görüntü çözülemez"]


@pytest.mark.parametrize(
    ("frames", "error"),
    [
        ("packet,t_bridge\n0,1\n", "başlığı beklenenden farklı"),
        (HEADER + row(1, 7, True), "paket numaraları"),
        (HEADER + row(0, 7, True).replace(",1,7,", ",2,7,"), "keyframe 0 ya da 1"),
        (HEADER + row(0, 0, True), "boş paket"),
        (HEADER + row(0, 7, True) + row(1, 8, False, width=1920), "çözünürlük"),
        (HEADER + row(0, 7, True).replace("1280", "x"), "sayı olmayan"),
        (HEADER + "0,1,2\n", "sayı olmayan ya da eksik"),
    ],
)
def test_frames_file_that_breaks_the_format(tmp_path: Path, frames: str, error: str) -> None:
    make(tmp_path)
    (tmp_path / "frames.csv").write_text(frames, encoding="utf-8")
    with pytest.raises(recording.RecordingError, match=re.escape(error)):
        recording.load(tmp_path)


def test_video_without_frames_file(tmp_path: Path) -> None:
    make(tmp_path)
    (tmp_path / "frames.csv").unlink()
    with pytest.raises(recording.RecordingError, match=re.escape("frames.csv yok")):
        recording.load(tmp_path)


@pytest.mark.parametrize("extra", ["video.h265", None])
def test_frames_file_needs_exactly_one_video(tmp_path: Path, extra: str | None) -> None:
    make(tmp_path)
    if extra:
        (tmp_path / extra).write_bytes(b"")
    else:
        (tmp_path / "video.h264").unlink()
    with pytest.raises(recording.RecordingError, match=re.escape("tek bir video dosyası")):
        recording.load(tmp_path)


def test_screen_changes_of_a_desk_test(tmp_path: Path) -> None:
    """Masa testi kaydında ekran işaretinin değişimleri okunur; bozuk satır atlanır ve bildirilir. Masa testi olmayan
    kayıtta screen yok."""
    assert recording.load(tmp_path).screen is None
    lines = [
        {"t_pc": 1000.5, "bright": True},
        {"t_pc": 2001.0, "bright": False},
        {"t_pc": "yanlış", "bright": True},
        {"t_pc": 3000.0, "bright": 1},
    ]
    (tmp_path / "screen.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    rec = recording.load(tmp_path)
    assert rec.screen is not None
    assert rec.screen.t_pc.tolist() == [1000.5, 2001.0]
    assert rec.screen.bright.tolist() == [True, False]
    assert len(rec.warnings) == 2
    assert rec.warnings[0].startswith("screen.jsonl:3: ")
    assert rec.warnings[1] == "screen.jsonl:4: bright mantıksal olmalı, atlandı"


def test_the_recorded_sticks_refine_the_speed(tmp_path: Path) -> None:
    """Kayıttaki sanal çubuklar (commands.jsonl) DJI'ın kaba hızını canlıdaki gibi inceltir (kasif.motion)."""
    make(tmp_path)
    moving = {"type": "telem", "t": 2000, "t_pc": 2000.0, "att": [0, 0, 0], "gimbal": [0, 0, 0], "vel": [0.1, 0, 0]}
    write_lines(tmp_path / "telemetry.jsonl", [moving | {"vs": {"on": on}, "t": 2000 + on} for on in (False, True)])
    sticks = [{"type": "stick", "fwd": 0.19, "right": 0.0, "t_pc": 100.0 * k} for k in range(20)]
    write_lines(tmp_path / "commands.jsonl", [{"type": "cmd", "name": "gimbal", "t_pc": 0.0}, *sticks])
    by_hand, flown = (sample.velocity for sample in recording.load(tmp_path).telemetry)
    assert by_hand == pytest.approx((0.15 * INDOOR, 0.0, 0.0))
    assert flown == pytest.approx((0.19 * INDOOR, 0.0, 0.0), abs=1e-3)
