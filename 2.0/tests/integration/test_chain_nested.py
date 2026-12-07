"""Pencere zinciri gerçek Nested'le (kasif.chain; Faz 3'ün kapısı): veri testinin zinciri TUM fr1 desk'in ilk 12
anahtar karesinde. Gerileme denetimi: 2026-12-07'nin ölçümünde bu bölümde 2,6 m'lik yolda ATE 7,3 cm, ölçek 1,11,
hiçbir kare şüpheli değildi (2026-12-06'da 6,3 cm ve 1,09'du; fark TUM fr1'in bozulması giderilirken piksellerin kare
yapılmasından). Veri seti diskte yoksa (data/veri_setleri/tum) test atlanır."""

import pytest

from kasif import config, datasets
from kasif.engine import Engine
from kasif.nested import NestedEngine

pytestmark = [pytest.mark.integration, pytest.mark.gpu, pytest.mark.slow]

ATE_M = 0.10  # ölçülen 6,3 cm'nin üstünde pay: Nested'in sonucu sürücüyle ve sayı duyarlığıyla biraz oynar


def test_chain_follows_tum_desk() -> None:
    root = config.load().recordings.parent / "veri_setleri"
    if not any(name == "tum/freiburg1_desk" for name, _ in datasets.find(root)):
        pytest.skip("TUM fr1 desk diskte yok")

    def make_engine(precision: str) -> Engine:
        return NestedEngine(config.load().models, precision)

    scores, _ = datasets.chains(make_engine, root, quick=True, only=["freiburg1_desk"])
    score = scores["tum/freiburg1_desk"]
    assert score["keyframes"] == datasets.QUICK_KEYS
    assert score["segments"] == 1
    assert score["ate_m"] < ATE_M
    assert 0.9 < score["scale"] < 1.2
    assert score["suspect"] == 0
