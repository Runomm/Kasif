"""kasif.recorder: kayıt cihazının yazdığını kayıt okuyucu birebir geri okur. Çökme, disk hatası ve biçim değişikliği
kaydı bozmaz; canlı kaynağa hata yansımaz."""

import errno
import json
import re
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from kasif import config, protocol, recorder, recording
from kasif.recorder import VIDEO_FILES, WRITER, Recorder, _status

T0 = 1_700_000_000_000


def header(
    payload: bytes, index: int, keyframe: bool, codec: int = protocol.CODEC_H264, size: tuple[int, int] = (64, 48)
) -> protocol.VideoHeader:
    t = T0 + 33 * index
    return protocol.VideoHeader(codec, keyframe, *size, t, t + 40, len(payload), seq=index + 100)


def telem(i: int) -> dict[str, Any]:
    return {"type": "telem", "t": T0 + 100 * i, "att": [1.0, 2.0, float(i)], "gimbal": [0.0, -30.0, float(i)]}


def fill(recorder: Recorder, packets: list[bytes]) -> None:
    """Köprüden gelir gibi, karışık sırayla: hello, her 3 karede bir telemetri, her 15 karede bir saat örneği, kareler
    (her 12 karede bir I-kare) ve sonda bir günlük satırı."""
    recorder.message({"type": "hello", "role": "bridge", "proto": 2, "drone_id": "mini3-01"}, T0 - 50.0)
    for index, payload in enumerate(packets):
        if index % 3 == 0:
            recorder.message(telem(index // 3), T0 + 100 * (index // 3) + 7.5)
        if index % 15 == 0:
            recorder.clock(protocol.ClockSample(T0 + 33 * index + 0.5, -208.6682129, 13.3515625))
        recorder.packet(header(payload, index, index % 12 == 0), payload, T0 + 33 * index + 210.5)
    recorder.message({"type": "log", "msg": "köprü: deneme"}, T0 + 5000.0)


class FullDisk:
    """Disk doldu: her yazma ve kapatma hata verir."""

    def write(self, data: bytes) -> int:
        raise OSError(errno.ENOSPC, "diskte yer kalmadı")

    def flush(self) -> None:
        pass

    def close(self) -> None:
        raise OSError(errno.ENOSPC, "diskte yer kalmadı")


def test_written_recording_reads_back_exactly(tmp_path: Path, encode_h264) -> None:
    packets = encode_h264(30)
    with Recorder(tmp_path, {"host": "10.0.0.2", "port": 9000}) as recorder:
        fill(recorder, packets)
    assert recorder.path.parent == tmp_path
    assert re.fullmatch(r"\d{8}_\d{6}_\d{3}", recorder.path.name)  # 1.0'daki gibi: tarih_saat_ms
    assert recorder.counts == {"telemetry": 10, "events": 2, "clock": 2, "packets": 30, "skipped": 0}
    rec = recording.load(recorder.path)
    assert rec.warnings == []
    assert rec.meta["host"] == "10.0.0.2"
    assert rec.meta["port"] == 9000
    assert rec.meta["writer"] == WRITER
    assert "started" in rec.meta
    # kareler: baytlar birebir; satırlarda köprünün başlığı ve PC'ye varış anı
    assert rec.codec == "h264"
    assert [payload for _, payload in rec.payloads()] == packets
    assert rec.packets is not None
    assert list(rec.packets.t_bridge) == [T0 + 33 * i for i in range(30)]
    assert list(rec.packets.pts) == [T0 + 33 * i + 40 for i in range(30)]
    assert list(rec.packets.t_pc) == [T0 + 33 * i + 210.5 for i in range(30)]
    assert list(rec.packets.keyframe) == [i % 12 == 0 for i in range(30)]
    assert (rec.packets.width, rec.packets.height) == (64, 48)
    assert rec.packets.seq is not None
    assert list(rec.packets.seq) == [100 + i for i in range(30)]  # köprünün sıra numarası
    # telemetri olduğu gibi, yanında PC'ye varış anı; öteki mesajlar olaylarda
    assert [sample.raw for sample in rec.telemetry] == [{**telem(i), "t_pc": T0 + 100 * i + 7.5} for i in range(10)]
    assert [event["type"] for event in rec.events] == ["hello", "log"]
    assert rec.events[1]["msg"] == "köprü: deneme"
    # saat: her pong'un ham örneği
    assert list(rec.clock.t_pc) == [T0 + 0.5, T0 + 495.5]
    assert list(rec.clock.offset_ms) == [-208.668, -208.668]
    assert list(rec.clock.rtt_ms) == [13.352, 13.352]


def test_commands_to_the_bridge_are_recorded(tmp_path: Path) -> None:
    """Yollanan komut ve çubuk, yollandığı anla. Dosya ilk komutta açılır; kapandıktan sonra yazılmaz."""
    with Recorder(tmp_path, {}) as recorder:
        path = recorder.path / "commands.jsonl"
        assert not path.exists()
        recorder.sent(protocol.command(7, "vs_enable", {}), T0 + 0.26)
        recorder.sent(protocol.stick(8, 0.3, 0.0, 0.0, -20.0), T0 + 100.0)
    recorder.sent(protocol.command(9, "land", {}), T0 + 200.0)
    assert [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] == [
        {"type": "cmd", "id": 7, "name": "vs_enable", "args": {}, "t_pc": T0 + 0.3},
        {"type": "stick", "seq": 8, "fwd": 0.3, "right": 0.0, "up": 0.0, "yaw_rate": -20.0, "t_pc": T0 + 100.0},
    ]
    assert recording.load(recorder.path).warnings == []  # okuyucu dosyaya takılmaz


def test_h265_video(tmp_path: Path) -> None:
    payload = b"\x00\x00\x00\x01\x40\x01" + bytes(20)
    with Recorder(tmp_path, {}) as recorder:
        recorder.packet(header(payload, 0, True, protocol.CODEC_H265), payload, T0)
    rec = recording.load(recorder.path)
    assert rec.video is not None
    assert rec.video.name == "video.h265"
    assert rec.codec == "hevc"
    assert set(VIDEO_FILES.values()) == set(recording.VIDEO_CODECS)  # yazıcı ve okuyucu aynı dosya adlarını bilir


def test_frames_of_another_format_are_not_written(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Okuyucu tek kodekli, tek çözünürlüklü video ister. Biçimi ilk kareden farklı kareler yazılmaz ve sayılır."""
    payload = b"\x00\x00\x00\x01\x65" + bytes(10)
    with Recorder(tmp_path, {}) as recorder:
        recorder.packet(header(payload, 0, True), payload, T0)
        recorder.packet(header(payload, 1, True, size=(1280, 720)), payload, T0 + 33)
        recorder.packet(header(payload, 2, True, protocol.CODEC_H265), payload, T0 + 66)
        recorder.packet(header(payload, 3, False), payload, T0 + 99)
    assert recorder.counts["packets"] == 2
    assert recorder.counts["skipped"] == 2
    assert len([r for r in caplog.records if "değişen kareler" in r.message]) == 1  # bir kez uyarılır
    rec = recording.load(recorder.path)
    assert rec.warnings == []
    assert rec.packets is not None
    assert list(rec.packets.t_bridge) == [T0, T0 + 99]


def test_recording_is_readable_before_close(tmp_path: Path, encode_h264) -> None:
    """Program çökerse close çağrılmaz. Her satır ve kare yazılınca teslim edildiği için kayıt yine eksiksiz okunur."""
    packets = encode_h264(30)
    recorder = Recorder(tmp_path, {})
    fill(recorder, packets)
    rec = recording.load(recorder.path)
    assert rec.warnings == []
    assert [payload for _, payload in rec.payloads()] == packets
    assert len(rec.telemetry) == 10
    assert len(rec.events) == 2
    assert len(rec.clock.t_pc) == 2
    recorder.close()


def test_disk_error_stops_recording_but_not_the_caller(
    tmp_path: Path, encode_h264, caplog: pytest.LogCaptureFixture
) -> None:
    """Disk 12. karede doldu. Kayıt durur ve günlüğe yazılır; çağırana hata yansımaz. Yazılmış olan okunabilir."""
    packets = encode_h264(30)
    recorder = Recorder(tmp_path, {})
    fill(recorder, packets[:12])
    recorder._files["video"].close()
    recorder._files["video"] = FullDisk()
    for index in range(12, 30):
        recorder.packet(header(packets[index], index, index % 12 == 0), packets[index], T0)
    recorder.message(telem(99), T0)
    recorder.clock(protocol.ClockSample(T0, -208.0, 13.0))
    recorder.close()
    assert recorder.error == "[Errno 28] diskte yer kalmadı"
    assert "kayıt durdu" in caplog.text
    assert recorder.counts["packets"] == 12
    rec = recording.load(recorder.path)
    assert rec.warnings == []
    assert [payload for _, payload in rec.payloads()] == packets[:12]
    assert len(rec.telemetry) == 4


def test_video_file_cannot_be_opened(tmp_path: Path) -> None:
    payload = b"\x00\x00\x00\x01\x65" + bytes(10)
    recorder = Recorder(tmp_path, {})
    (recorder.path / "video.h264").mkdir()  # dosyanın yerinde bir klasör var: açılamaz
    recorder.packet(header(payload, 0, True), payload, T0)
    recorder.close()
    assert recorder.error is not None
    assert recorder.counts["packets"] == 0


def test_writes_after_close_are_ignored(tmp_path: Path) -> None:
    payload = b"\x00\x00\x00\x01\x65" + bytes(10)
    recorder = Recorder(tmp_path, {})
    recorder.close()
    recorder.packet(header(payload, 0, True), payload, T0)
    recorder.message(telem(0), T0)
    recorder.clock(protocol.ClockSample(T0, -208.0, 13.0))
    assert recorder.counts == dict.fromkeys(recorder.counts, 0)
    assert recorder.error is None
    assert recording.load(recorder.path).packets is None


def test_existing_recording_is_not_overwritten(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: 1_790_000_000.5)  # iki kayıt aynı ms'de başlıyor
    with Recorder(tmp_path, {}) as first, pytest.raises(FileExistsError):
        Recorder(tmp_path, {})
    assert first.path.name.endswith("_500")


def test_command_line_without_a_key(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Anahtar yoksa kısa bir mesajla çıkılır; kayıt klasörü açılmaz."""

    def no_key() -> bytes:
        raise ValueError("köprü anahtarı yok: kasif.local.toml'da [bridge] key olmalı; scripts/anahtar.py üretir")

    monkeypatch.setattr(config, "bridge_key", no_key)
    monkeypatch.setattr(config, "load", lambda: pytest.fail("kayıt klasörü açılmamalıydı"))
    assert recorder.main(["127.0.0.1"]) == 1
    assert "kayıt başlamadı: köprü anahtarı yok" in capsys.readouterr().out


def test_status_line() -> None:
    source: Any = SimpleNamespace(
        clock=SimpleNamespace(offset_ms=-208.67),
        connections=2,
        guard=SimpleNamespace(dropped=9),
        lag=SimpleNamespace(lag_ms=160.0, age_ms=12_400.0, flying=True, stale=False),
    )
    recorder: Any = SimpleNamespace(counts={"packets": 300, "telemetry": 100}, error=None)
    line = (
        "10 s · bağlantı 2 · kare 300 (kullanılamayan 9) · telemetri 100 · saat farkı -208,7 ms · "
        "video–telemetri farkı 160 ms (12 s önce ölçüldü)"
    )
    assert _status(10.2, source, recorder) == line
    source.clock.offset_ms = None
    recorder.error = "[Errno 28] diskte yer kalmadı"
    assert _status(10.2, source, recorder).endswith(
        "saat farkı yok · video–telemetri farkı 160 ms (12 s önce ölçüldü) · KAYIT DURDU: [Errno 28] diskte yer kalmadı"
    )


def test_lag_note_follows_the_owners_rules() -> None:
    """Sahibinin kuralları: her kalkıştan sonra gimbal taraması; uçarken fark en geç 60 s'de bir ölçülür."""

    def note(age_ms: float | None, flying: bool, stale: bool) -> str:
        estimator: Any = SimpleNamespace(age_ms=age_ms, flying=flying, stale=stale)
        return recorder._lag_note(estimator)

    assert note(None, False, False) == "henüz ölçülmedi"
    assert note(None, True, True) == "ölçülmedi: gimbali bir kez aşağı yukarı oynatın"
    assert note(75_000.0, True, True) == "75 s önce ölçüldü: dönüş gerekli"
    assert note(75_000.0, False, False) == "75 s önce ölçüldü"


def test_screen_changes_are_written(tmp_path: Path) -> None:
    """Masa testinde ekran işaretinin değişimleri screen.jsonl'a yazılır, okuyucu onları geri okur; kayıt kapanınca
    yazılmaz. Masa testi olmayan kayıtta dosya hiç açılmaz."""
    with Recorder(tmp_path / "duz", {}) as plain:
        pass
    assert not (plain.path / "screen.jsonl").exists()
    with Recorder(tmp_path / "masa", {}) as desk:
        desk.screen(T0 + 1000.04, True)
        desk.screen(T0 + 2000.0, False)
    desk.screen(T0 + 3000.0, True)  # kapandıktan sonra
    copy = recording.load(desk.path)
    assert copy.screen is not None
    assert copy.screen.t_pc.tolist() == [T0 + 1000.0, T0 + 2000.0]
    assert copy.screen.bright.tolist() == [True, False]


def test_screen_file_cannot_be_opened(tmp_path: Path) -> None:
    desk = Recorder(tmp_path, {})
    (desk.path / "screen.jsonl").mkdir()  # dosyanın yerinde bir klasör var: açılamaz
    desk.screen(T0, True)
    desk.close()
    assert desk.error is not None


def test_drone_status_in_the_warning() -> None:
    """Masa testinin uyarısına drone'un o anki durum mesajı eklenir (telemetrinin status alanı); yoksa hiçbir şey."""

    def source_with(status: object) -> Any:
        sample = protocol.telemetry({"type": "telem", "t": 1.0, "status": status})
        return SimpleNamespace(last_telemetry=sample)

    stuck = {"name": "GIMBAL_STUCK", "level": "WARNING", "text": "Gimbal Motor Overloaded"}
    assert recorder._drone_status(source_with(stuck)) == ". Drone'un durumu: GIMBAL_STUCK (Gimbal Motor Overloaded)"
    assert recorder._drone_status(source_with(None)) == ""
    assert recorder._drone_status(SimpleNamespace(last_telemetry=None)) == ""
