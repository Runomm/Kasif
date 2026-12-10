"""Döngü kapama gerçek Nested'le (kasif.loop; Faz 5'in kapısı): TUM fr1 room'da (oda çevresinde tur; 92 anahtar kare)
veri testinin zinciri, üstünde döngüsüz ve döngülü poz grafiği. Gerileme denetimi: 2026-12-10'un ölçümünde ATE 11,5
cm'den 8,0 cm'ye düştü, 8 döngü kuruldu, hiçbiri yanlış değildi (ölçümü gerçekten 30 cm ya da 5°'den çok ayrılan yok).
Veri seti diskte yoksa test atlanır."""

import pytest

from kasif import config, datasets
from kasif.engine import Engine
from kasif.nested import NestedEngine

pytestmark = [pytest.mark.integration, pytest.mark.gpu, pytest.mark.slow]

ATE_AFTER_M = 0.10  # ölçülen 8,0 cm'nin üstünde pay: Nested'in sonucu sürücüyle ve sayı duyarlığıyla biraz oynar


def test_loops_close_around_tum_room() -> None:
    root = config.load().recordings.parent / "veri_setleri"
    if not any(name == "tum/freiburg1_room" for name, _ in datasets.find(root)):
        pytest.skip("TUM fr1 room diskte yok")

    def make_engine(precision: str) -> Engine:
        return NestedEngine(config.load().models, precision)

    scores, _ = datasets.chains(make_engine, root, only=["freiburg1_room"], loops=datasets.LOOPS)
    found = scores["tum/freiburg1_room"]["loops"]
    plain, closed = found["dongusuz"], found["dongulu"]
    assert plain["loops"] == 0
    assert closed["loops"] >= 3
    assert closed["wrong"] == 0
    assert closed["ate_after_m"] < plain["ate_after_m"]
    assert closed["ate_after_m"] < ATE_AFTER_M
