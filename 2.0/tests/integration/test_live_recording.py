"""kasif.recorder canlı kaynakla: sahte köprüden gelen her şey kayda yazılır. Kareleri okuyan taraf hiç okumasa da kayıt
eksiksizdir; kayıttan oynatılan kareler canlıda görülenlerle aynıdır. Komut satırı da sahte köprüyle denenir."""

import time
from pathlib import Path

import numpy as np
import pytest

from kasif import config, live, recorder, recording, screen
from kasif.fake_bridge import FakeBridge
from kasif.live import LiveSource
from kasif.recorder import Recorder
from kasif.source import Frame, RecordingSource

pytestmark = pytest.mark.integration


def record(bridge: FakeBridge, folder: Path, retry_s: float = 1.0) -> tuple[Path, list[Frame]]:
    """Yayın bitene kadar kaydeder; kareler ancak kaynak kapandıktan sonra okunur (en yavaş okuyan)."""
    with Recorder(folder, {"host": "127.0.0.1", "port": bridge.control_port}) as rec:
        source = LiveSource("127.0.0.1", bridge.control_port, key=bridge.key, retry_s=retry_s, recorder=rec)
        assert bridge.finished.wait(10)
        time.sleep(0.3)  # son kareler de gelsin
        source.close()
        return rec.path, list(source)


def payloads(rec: recording.Recording) -> list[bytes]:
    return [payload for _, payload in rec.payloads()]


def seen(frames: list[Frame]) -> list[tuple[object, ...]]:
    return [(f.index, f.t, f.keyframe, f.usable, f.attitude, f.gimbal) for f in frames]


def test_recording_is_complete_even_if_nobody_reads(tmp_path: Path, encode_h264, recording_maker) -> None:
    original = recording.load(recording_maker(tmp_path / "asil", encode_h264(60), yaw=lambda t: t / 100))
    with FakeBridge(original) as bridge:
        path, live = record(bridge, tmp_path / "kayitlar")
    copy = recording.load(path)
    assert copy.warnings == []
    assert copy.meta["port"] == bridge.control_port
    # kareler birebir; köprünün damgaları kayıttaki aralıklarla (köprü tam ms damgalar)
    assert payloads(copy) == payloads(original)
    assert copy.packets is not None
    assert original.packets is not None
    assert np.abs(np.diff(copy.packets.t_bridge) - np.diff(original.packets.t_bridge)).max() <= 1
    assert list(copy.packets.keyframe) == list(original.packets.keyframe)
    assert copy.packets.seq is not None
    assert list(copy.packets.seq) == list(range(60))  # köprünün sıra numarası: köprü hiç kare atmadı
    # t_pc, karenin PC'ye vardığı an: PC saatine çevrilmiş köprü damgasına yakın. Sahte köprü kareyi kayıttaki anıyla
    # damgalar ama Windows'ta bekleme birkaç ms erken ya da geç biter; fark bu yüzden iki yönde de olabilir.
    delay = copy.packets.t_pc - (copy.packets.t_bridge - bridge.offset_ms)
    assert np.abs(delay).max() < 50
    # telemetri ve saat
    assert [s.attitude for s in copy.telemetry] == [s.attitude for s in original.telemetry]
    assert len(copy.clock.t_pc) >= 3  # yarım saniyede bir pong
    assert float(np.median(copy.clock.offset_ms)) == pytest.approx(bridge.offset_ms, abs=5)
    assert [event["type"] for event in copy.events] == ["challenge", "hello"]  # el sıkışma da kayıtta
    # kayıttan oynatılan kareler, canlıda görülenlerin aynısı
    assert [f.index for f in live] == list(range(60))
    assert seen(list(RecordingSource(copy))) == seen(live)


def test_recording_continues_after_reconnect(tmp_path: Path, encode_h264, recording_maker) -> None:
    """Wi-Fi paket 30'dan önce koptu. Kayıt aynı klasörde sürer; her bağlantının hello'su events.jsonl'da. Köprü yeni
    bağlantıya I-kareden başladığı için kayıttan oynatılan kareler bozuk değil."""
    original = recording.load(recording_maker(tmp_path / "asil", encode_h264(60)))
    with FakeBridge(original, cut={30}) as bridge:
        path, live = record(bridge, tmp_path / "kayitlar", retry_s=0.2)
    copy = recording.load(path)
    assert copy.warnings == []
    assert [event["type"] for event in copy.events] == ["challenge", "hello"] * 2
    assert copy.packets is not None
    assert len(copy.packets) == len(live)
    written, sent = payloads(copy), payloads(original)
    assert written[:30] == sent[:30]
    resumed = sent.index(written[30])  # kopmadan sonraki ilk kare
    assert copy.packets.keyframe[30]
    assert written[30:] == sent[resumed : resumed + len(written) - 30]
    replayed = list(RecordingSource(copy))
    assert all(f.usable for f in replayed)
    assert seen(replayed) == seen(live)


def test_command_line(tmp_path: Path, encode_h264, recording_maker, monkeypatch, capsys) -> None:
    original = recording.load(recording_maker(tmp_path / "asil", encode_h264(60)))
    monkeypatch.setattr(config, "load", lambda: config.Paths(tmp_path / "modeller", tmp_path / "kayitlar"))
    with FakeBridge(original) as bridge:
        monkeypatch.setattr(config, "bridge_key", lambda: bridge.key)
        code = recorder.main(["127.0.0.1", "--port", str(bridge.control_port), "--seconds", "3.5"])
    assert code == 0
    (folder,) = (tmp_path / "kayitlar").iterdir()
    out = capsys.readouterr().out
    assert f"kayıt: {folder}" in out
    assert "3 s · bağlantı 1 · kare 60 (kullanılamayan 0)" in out
    assert "kayıt bitti: 60 kare" in out
    copy = recording.load(folder)
    assert copy.warnings == []
    assert payloads(copy) == payloads(original)


def test_command_line_stops_on_ctrl_c(tmp_path: Path, encode_h264, recording_maker, monkeypatch, capsys) -> None:
    original = recording.load(recording_maker(tmp_path / "asil", encode_h264(60)))
    monkeypatch.setattr(config, "load", lambda: config.Paths(tmp_path / "modeller", tmp_path / "kayitlar"))
    sleep, calls = time.sleep, []

    def sleep_then_ctrl_c(seconds: float) -> None:
        calls.append(seconds)
        if len(calls) == 2:
            raise KeyboardInterrupt
        sleep(seconds)

    monkeypatch.setattr(time, "sleep", sleep_then_ctrl_c)
    with FakeBridge(original) as bridge:
        monkeypatch.setattr(config, "bridge_key", lambda: bridge.key)
        code = recorder.main(["127.0.0.1", "--port", str(bridge.control_port)])
    assert code == 0
    out = capsys.readouterr().out
    assert out.count(" · bağlantı ") == 1  # bir durum satırı, sonra Ctrl+C
    assert "kayıt bitti:" in out


def test_desk_test_command_line(tmp_path: Path, encode_h264, recording_maker, monkeypatch, capsys) -> None:
    """--masa: önce ekran işareti (burada sahte: iki değişim); değişimler kayda girer, sonra kayıt sürer. Ekran
    işaretinde Ctrl+C'ye basılırsa kayıt da biter."""
    original = recording.load(recording_maker(tmp_path / "asil", encode_h264(60)))
    monkeypatch.setattr(config, "load", lambda: config.Paths(tmp_path / "modeller", tmp_path / "kayitlar"))

    def two_changes(record, status) -> bool:
        record(live.now_ms(), True)
        status()
        record(live.now_ms(), False)
        return False

    monkeypatch.setattr(screen, "flash", two_changes)
    with FakeBridge(original) as bridge:
        monkeypatch.setattr(config, "bridge_key", lambda: bridge.key)
        assert recorder.main(["127.0.0.1", "--port", str(bridge.control_port), "--seconds", "2", "--masa"]) == 0
    (folder,) = (tmp_path / "kayitlar").iterdir()
    out = capsys.readouterr().out
    assert "masa testi: kamera ekrana baksın" in out
    assert "ekran işareti bitti: gimbali birkaç kez aşağı yukarı oynatın" in out
    copy = recording.load(folder)
    assert copy.screen is not None
    assert copy.screen.bright.tolist() == [True, False]

    monkeypatch.setattr(screen, "flash", lambda record, status: True)  # Ctrl+C
    with FakeBridge(original) as bridge:
        monkeypatch.setattr(config, "bridge_key", lambda: bridge.key)
        assert recorder.main(["127.0.0.1", "--port", str(bridge.control_port), "--masa"]) == 0
    out = capsys.readouterr().out
    assert "ekran işareti bitti" not in out
    assert "kayıt bitti:" in out
