"""Ekran kartı süreci (kasif.engine_process), sahte motorla: ayrı süreçte sonuç, motor hatasında süreç sürer, çökmede
ve takılmada yeniden başlar; kurulamayan motor ve geç hazır olan süreç hata verir. Ayrıca süreç içindeki döngü (_serve)
aynı süreçte, sahte bir boruyla sınanır."""

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pytest

from kasif import engine_process
from kasif.engine import Window
from kasif.engine_process import EngineError, EngineProcess, NestedSpec
from kasif.fake_engine import FakeSpec


def window(count: int = 2, first: int = 0) -> Window:
    """count karelik pencere; kimlikler first'ten başlar. Sahte motorun hataları kimlikle tetiklenir."""
    return Window([np.zeros((48, 64, 3), np.uint8)] * count, list(range(first, first + count)))


def test_runs_windows_in_a_separate_process() -> None:
    process = EngineProcess(FakeSpec(available=6.5))
    try:
        result = process.run(window(3))  # ilk run süreci başlatır
        assert result.ids == [0, 1, 2]
        assert result.depth.shape == (3, 378, 504)
        assert process.health.windows == 1
        assert process.health.restarts == 0
        assert process.health.available_gb == pytest.approx(6.5)
        assert process.health.start_s >= process.health.load_s >= 0
    finally:
        process.close()


def test_engine_error_keeps_the_process() -> None:
    process = EngineProcess(FakeSpec(fail_on=0))
    try:
        with pytest.raises(EngineError, match="motor hatası"):
            process.run(window())
        assert process.run(window(first=2)).ids == [2, 3]
        assert process.health.failures == 1
        assert process.health.restarts == 0
    finally:
        process.close()


def test_crash_and_hang_restart_the_process() -> None:
    crashing = EngineProcess(FakeSpec(crash_on=0))
    try:
        with pytest.raises(EngineError, match="öldü"):
            crashing.run(window())
        assert crashing.health.crashes == 1
        assert crashing.health.restarts == 1
        assert crashing.run(window(first=2)).ids == [2, 3]  # yeni süreç sonraki pencereyi işler
    finally:
        crashing.close()
    hanging = EngineProcess(FakeSpec(hang_on=0), timeout_s=1.0)
    try:
        with pytest.raises(EngineError, match="takıldı"):
            hanging.run(window())
        assert hanging.health.hangs == 1
        assert hanging.health.restarts == 1
        assert hanging.run(window(first=2)).ids == [2, 3]
    finally:
        hanging.close()


def test_dead_process_is_restarted_before_the_next_window() -> None:
    process = EngineProcess(FakeSpec())
    try:
        process.start()
        assert process._process is not None
        process._process.kill()
        process._process.join()
        assert process.run(window()).ids == [0, 1]
        assert process.health.crashes == 1
        assert process.health.restarts == 1
    finally:
        process.close()


def test_start_failures() -> None:
    with pytest.raises(EngineError, match="kurulamadı"):
        EngineProcess(FakeSpec(fail_build=True)).start()
    with pytest.raises(EngineError, match="hazır olmadı"):
        EngineProcess(FakeSpec(load_seconds=5.0), start_timeout_s=0.5).start()


def test_warmup_runs_before_ready_and_failed_warmup_means_not_ready() -> None:
    process = EngineProcess(FakeSpec(seconds_per_frame=0.05), warmup=engine_process.warmup_window(3, 48, 64))
    try:
        process.start()
        assert process.health.warmup_s >= 0.15  # 3 kare × 0,05 s
        assert process.run(window()).ids == [0, 1]
        assert process.health.windows == 1  # ısınma sayılmaz
    finally:
        process.close()
    with pytest.raises(EngineError, match="kurulamadı"):
        EngineProcess(FakeSpec(fail_on=-1), warmup=engine_process.warmup_window(2, 48, 64)).start()
    assert math.isnan(EngineProcess(FakeSpec()).health.warmup_s)


def test_warmup_window_has_the_drone_frame_size() -> None:
    warm = engine_process.warmup_window()
    assert len(warm.images) == 3
    assert warm.images[0].shape == (720, 1280, 3)
    assert warm.ids == [-3, -2, -1]


def test_close_twice_and_run_after_close() -> None:
    process = EngineProcess(FakeSpec())
    process.start()
    process.close()
    process.close()
    try:
        assert process.run(window()).ids == [0, 1]  # kapandıktan sonra yeniden başlar
        assert process.health.restarts == 0
    finally:
        process.close()


@dataclass
class FakeLink:
    """Süreç içindeki döngüyü aynı süreçte sınamak için boru: gelecek mesajlar sırayla verilir, yollananlar saklanır."""

    incoming: list[Any]
    sent: list[Any] = field(default_factory=list)

    def send(self, obj: Any) -> None:
        self.sent.append(obj)

    def recv(self) -> Any:
        if not self.incoming:
            raise EOFError
        return self.incoming.pop(0)

    def poll(self, timeout: float | None = None) -> bool:
        return bool(self.incoming)

    def close(self) -> None:
        pass


def test_serve_answers_requests_until_told_to_stop() -> None:
    link = FakeLink([window(), window(first=5), None, window()])
    engine_process._serve(FakeSpec(fail_on=5, available=7.0), link)
    kinds = [kind for kind, _ in link.sent]
    assert kinds == ["hazır", "sonuç", "hata"]  # None'dan sonrakine yanıt yok
    assert link.sent[0][1]["available_gb"] == 7.0
    assert math.isnan(link.sent[0][1]["warmup_s"])
    warmed = FakeLink([None])
    engine_process._serve(FakeSpec(seconds_per_frame=0.01), warmed, engine_process.warmup_window(2, 48, 64))
    assert warmed.sent[0][1]["warmup_s"] >= 0.02
    assert len(link.incoming) == 1


def test_serve_stops_when_the_parent_goes_away_and_reports_build_errors() -> None:
    link = FakeLink([window()])
    engine_process._serve(FakeSpec(), link)  # mesajlar bitince EOFError: döngü biter
    assert [kind for kind, _ in link.sent] == ["hazır", "sonuç"]
    broken = FakeLink([])
    engine_process._serve(FakeSpec(fail_build=True), broken)
    assert broken.sent[0][0] == "kurulamadı"
    assert "bilerek" in broken.sent[0][1]


def test_serve_without_memory_report() -> None:
    @dataclass(frozen=True)
    class Bare:
        def build(self) -> Any:
            return FakeSpec().build().__class__(lambda i: np.eye(4))

    link = FakeLink([None])
    engine_process._serve(Bare(), link)
    assert link.sent[0][0] == "hazır"  # FakeEngine available_gb verir; nan yalnız vermeyen motorda
    assert not math.isnan(link.sent[0][1]["available_gb"])


def test_nested_spec_is_picklable(tmp_path) -> None:
    import pickle

    spec = NestedSpec(tmp_path, "fp32")
    assert pickle.loads(pickle.dumps(spec)) == spec
