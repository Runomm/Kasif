"""Uçarken öğrenen tahminci gerçek bir kayıtta: kayıt baştan sona kaynaktan geçer. Tahmincinin vardığı fark, ölçüm
aracının bütün kayıttan bulduğuna yakın ve başlangıç değerinden (INITIAL_MS) uzak. Görüntüler yalnız bellekte
işlenir."""

import pytest

from kasif import lag, measure, recording
from kasif.source import RecordingSource

pytestmark = [pytest.mark.integration, pytest.mark.slow]

NAME = "20261101_160904_329"  # 1 Kasım: 5 gimbal taraması ve 11 aşağı bakarken dönüş, fark ~100 ms


def test_estimator_learns_the_session_lag(recordings: list[recording.Recording]) -> None:
    """Tahminci son 5 ölçümün, ölçüm aracı bütün ölçümlerin medyanını alır; ikisi seans içindeki saçılma (çeyrekler
    arası 15–25 ms) kadar ayrı olabilir."""
    rec = next((r for r in recordings if r.path.name == NAME), None)
    if rec is None:
        pytest.skip(f"kayıt yok: {NAME}")
    source = RecordingSource(rec)
    for _ in source:
        pass
    offline = measure.measure_lag(rec)
    assert offline is not None
    assert offline.lag_ms is not None
    accepted = [window for window in source.lag.windows if window.accepted]
    assert {window.axis for window in accepted} == {"pitch", "spin"}  # gimbal taraması ve gimbalsiz dönüş
    assert len(accepted) >= 10
    assert source.lag.lag_ms == pytest.approx(offline.lag_ms, abs=20)
    assert abs(source.lag.lag_ms - lag.INITIAL_MS) > 25  # gerçekten öğrendi
