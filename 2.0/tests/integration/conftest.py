"""Entegrasyon testlerinin ortak parçaları."""

import pytest

from kasif import config, recording


@pytest.fixture(scope="session")
def recordings() -> list[recording.Recording]:
    """Git dışındaki bütün kayıtlar (ayar: paths.recordings). Klasör yoksa bu testler atlanır."""
    root = config.load().recordings
    if not root.is_dir():
        pytest.skip(f"kayıt klasörü yok: {root}")
    return [recording.load(folder) for folder in sorted(root.iterdir()) if folder.is_dir()]
