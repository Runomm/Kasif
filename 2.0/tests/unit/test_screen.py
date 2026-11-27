"""kasif.screen: masa testinin ekran işareti. Tk yerine ekransız bir sahte pencere kullanılır; işleri sanal bir saatle
sırayla çalıştırır, böylece 60 saniyelik işaret testte anında biter."""

import signal
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from kasif import screen


class FakeTk:
    """Ekransız Tk: after() işleri sanal saatte, zamanı gelen sırayla çalışır; bekleme yok."""

    made: ClassVar[list["FakeTk"]] = []

    def __init__(self) -> None:
        self.now = 0
        self.jobs: dict[str, tuple[int, int, Callable[[], None]]] = {}
        self.delays: list[int] = []
        self.bindings: dict[str, Callable[..., None]] = {}
        self.options: dict[str, Any] = {}
        self.destroyed = False
        self._count = 0
        FakeTk.made.append(self)

    def title(self, text: str) -> None:
        self.options["title"] = text

    def attributes(self, name: str, value: bool) -> None:
        self.options[name] = value

    def configure(self, **options: Any) -> None:
        self.options.update(options)

    def update_idletasks(self) -> None:
        pass

    def after(self, ms: int, callback: Callable[[], None]) -> str:
        self._count += 1
        job = f"after#{self._count}"
        self.jobs[job] = (self.now + ms, self._count, callback)
        self.delays.append(ms)
        return job

    def after_cancel(self, job: str) -> None:
        self.jobs.pop(job, None)

    def bind(self, sequence: str, callback: Callable[..., None]) -> None:
        self.bindings[sequence] = callback

    def protocol(self, name: str, callback: Callable[[], None]) -> None:
        self.bindings[name] = callback

    def destroy(self) -> None:
        self.destroyed = True

    def mainloop(self) -> None:
        while self.jobs and not self.destroyed:
            job = min(self.jobs, key=lambda name: self.jobs[name][:2])
            self.now, _, callback = self.jobs.pop(job)
            callback()


@pytest.fixture
def window(monkeypatch: pytest.MonkeyPatch) -> Callable[[], FakeTk]:
    FakeTk.made = []
    monkeypatch.setattr(screen.tkinter, "Tk", FakeTk)
    return lambda: FakeTk.made[-1]


def test_flashes_for_the_given_time(window: Callable[[], FakeTk]) -> None:
    """10 s'lik işaret: tam ekran, siyahtan başlar; renk 0,8–1,2 s'de bir değişir, her değişim kaydedilir; durum
    satırı saniyede bir yazılır. Süre bitince pencere kapanır ve Ctrl+C eski işleyicisine döner."""
    original = signal.getsignal(signal.SIGINT)
    changes: list[tuple[float, bool]] = []
    ticks: list[int] = []
    assert screen.flash(lambda t, bright: changes.append((t, bright)), lambda: ticks.append(1), seconds=10.0) is False
    root = window()
    assert root.destroyed
    assert root.options["-fullscreen"] is True
    assert 8 <= len(changes) <= 13
    assert [bright for _, bright in changes] == [index % 2 == 0 for index in range(len(changes))]
    assert [t for t, _ in changes] == sorted(t for t, _ in changes)
    toggles = [delay for delay in root.delays if delay not in (screen.STATUS_MS, 10_000)]
    assert all(800 <= delay <= 1200 for delay in toggles)
    assert len(ticks) == 9  # 1., 2., … 9. saniyede; 10. saniyede pencere kapanır
    assert root.options["background"] == screen.COLORS[changes[-1][1]]
    assert signal.getsignal(signal.SIGINT) is original


def test_escape_ends_the_signal_early(window: Callable[[], FakeTk]) -> None:
    changes: list[tuple[float, bool]] = []

    def status() -> None:  # 3. saniyede Esc'ye basılır
        if window().now >= 3000:
            window().bindings["<Escape>"](None)

    assert screen.flash(lambda t, bright: changes.append((t, bright)), status) is False
    assert window().destroyed
    assert len(changes) <= 4


def test_ctrl_c_ends_the_signal_and_the_recording(window: Callable[[], FakeTk]) -> None:
    """Tk'nin döngüsü KeyboardInterrupt'ı yutar; Ctrl+C bir bayrak kaldırır, sonraki saniyede pencere kapanır ve
    çağırana "kayıt da bitsin" denir."""

    def status() -> None:
        if window().now >= 2000:
            signal.getsignal(signal.SIGINT)(signal.SIGINT, None)  # type: ignore[operator]

    assert screen.flash(lambda t, bright: None, status) is True
    assert window().destroyed
    assert window().now == 3000
