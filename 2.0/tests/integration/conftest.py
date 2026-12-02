"""Entegrasyon testlerinin ortak parçaları."""

import pytest

from kasif import config, quality, recording
from kasif.engine import Image
from kasif.source import RecordingSource


@pytest.fixture(scope="session")
def recordings() -> list[recording.Recording]:
    """Git dışındaki bütün kayıtlar (ayar: paths.recordings). Klasör yoksa bu testler atlanır."""
    root = config.load().recordings
    if not root.is_dir():
        pytest.skip(f"kayıt klasörü yok: {root}")
    return [recording.load(folder) for folder in sorted(root.iterdir()) if folder.is_dir()]


@pytest.fixture(scope="session")
def flight_frames() -> list[Image]:
    """31 Ekim oda uçuşundan 60 kare, 15 karede bir (0,5 s arayla), 1280 × 720 RGB: motorun testleri için. Kayıt yoksa
    test atlanır."""
    folder = config.load().recordings / quality.FLIGHT
    if not folder.is_dir():
        pytest.skip(f"uçuş kaydı yok: {folder}")
    picked: list[Image] = []
    for frame in RecordingSource(recording.load(folder)):
        if frame.usable and frame.index % 15 == 0:
            picked.append(frame.rgb())
            if len(picked) == 60:
                break
    return picked
