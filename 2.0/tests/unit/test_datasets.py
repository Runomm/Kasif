"""Veri testi (kasif.datasets): dizilerin bulunması, her dizide pencerelerin ölçülmesi ve sonucun yazılması. Diziler
conftest.make_tum_sequence'la yapay; motor sahte (kasif.fake_engine)."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from kasif import config, datasets, quality, tum
from kasif.engine import Engine
from kasif.fake_engine import FakeEngine, Orbit


def make_data(root: Path, tum_maker) -> None:
    """veri_setleri: bir TUM dizisi, bir ETH3D dizisi (derinliksiz, calibration.txt'li) ve yarım bir klasör."""
    tum_maker(root / "tum" / "rgbd_dataset_freiburg1_desk", frames=12)
    tum_maker(root / "eth3d" / "sofa_1", frames=12, depth=False, calibration=(726.3, 726.3, 354.6, 186.5))
    (root / "tum" / "yarim").mkdir()
    (root / "tum" / "yarim" / "rgb.txt").write_text("", encoding="utf-8")  # gerçek konum yok: dizi sayılmaz


def test_find_lists_sequences_by_set(tmp_path: Path, tum_maker) -> None:
    make_data(tmp_path, tum_maker)
    (tmp_path / "beni_oku.txt").write_text("klasör değil", encoding="utf-8")
    found = datasets.find(tmp_path)
    assert [name for name, _ in found] == ["eth3d/sofa_1", "tum/freiburg1_desk"]
    assert found[1][1] == tmp_path / "tum" / "rgbd_dataset_freiburg1_desk"
    assert datasets.find(tmp_path / "yok") == []


def test_run_measures_every_sequence(tmp_path: Path, tum_maker) -> None:
    """Her dizi ve her pencere boyu için pencereler ölçülür; derinliği olmayan dizide derinlik ölçüsü yok, gerçek
    konum varsa yer hatası var. Hızlı denemede pencere sayısı sınırlı; dizi seçilebilir."""
    make_data(tmp_path, tum_maker)
    built: list[str] = []

    def make_engine(precision: str) -> Engine:
        built.append(precision)
        return FakeEngine(Orbit())

    results, info = datasets.run(make_engine, tmp_path, sizes=(3, 4))
    assert built == ["bf16"]
    assert set(results) == {"eth3d/sofa_1 n3", "eth3d/sofa_1 n4", "tum/freiburg1_desk n3", "tum/freiburg1_desk n4"}
    assert info["eth3d/sofa_1"]["frames"] == 12
    assert info["eth3d/sofa_1"]["camera"] == 1.0
    assert info["tum/freiburg1_desk"]["duration_s"] == pytest.approx(1.1)
    assert info["tum/freiburg1_desk"]["keyframes"] >= 3
    tum_summary = quality.summarize(results["tum/freiburg1_desk n3"])
    eth3d_summary = quality.summarize(results["eth3d/sofa_1 n3"])
    assert tum_summary["windows"] >= 1
    assert not math.isnan(tum_summary["depth_rel"])
    assert math.isnan(eth3d_summary["depth_rel"])
    assert not math.isnan(eth3d_summary["position_m"])
    quick, _ = datasets.run(make_engine, tmp_path, quick=True, only=["eth3d"])
    assert set(quick) == {"eth3d/sofa_1 n3"}
    assert len(quick["eth3d/sofa_1 n3"]) <= quality.QUICK_LIMIT


def test_run_darkens_every_sequence_at_every_factor(tmp_path: Path, tum_maker) -> None:
    """--karart: her dizi her katta ölçülür; dizinin bilgisinde her katın parlaklığı (seçicinin ölçüsü) var ve ışık
    kısıldıkça azalır."""
    make_data(tmp_path, tum_maker)

    def make_engine(precision: str) -> Engine:
        return FakeEngine(Orbit())

    results, info = datasets.run(make_engine, tmp_path, only=["tum"], darken="karanlik", factors=(1.0, 0.25))
    assert set(results) == {"tum/freiburg1_desk karanlik k1 n3", "tum/freiburg1_desk karanlik k0.25 n3"}
    sequence = info["tum/freiburg1_desk"]
    assert 0 < sequence["brightness_karanlik_k0.25"] < sequence["brightness_karanlik_k1"]
    assert not math.isnan(quality.summarize(results["tum/freiburg1_desk karanlik k0.25 n3"])["depth_rel"])


def test_run_without_data_does_not_start_the_engine(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    def make_engine(precision: str) -> Engine:
        raise AssertionError("motor kurulmamalı")

    assert datasets.run(make_engine, tmp_path / "yok") == ({}, {})
    assert "dizi bulunamadı" in caplog.text


def test_main_writes_the_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(datasets.config, "load", lambda: config.Paths(tmp_path / "m", tmp_path / "data" / "kayitlar"))
    calls: list[tuple[object, ...]] = []
    score = quality.Score(ids=[0, 1, 2], seconds=0.5, peak_gb=4.0, scale=1.0, position_m=0.02)

    def fake_run(make_engine, root, sizes, quick, only, darken, factors):
        calls.append((root, tuple(sizes), quick, tuple(only), darken, tuple(factors)))
        return {"tum/freiburg1_desk n3": [score]}, {"tum/freiburg1_desk": {"frames": 12.0}}

    monkeypatch.setattr(datasets, "run", fake_run)
    argv = ["--hizli", "--dizi", "tum", "--boy", "3", "6", "--karart", "kazanc", "--kat", "0.5", "0.25"]
    assert datasets.main(argv) == 0
    assert calls == [(tmp_path / "data" / "veri_setleri", (3, 6), True, ("tum",), "kazanc", (0.5, 0.25))]
    written = list((tmp_path / "data" / "veri_testi").glob("*/sonuc.json"))
    assert len(written) == 1
    content = json.loads(written[0].read_text(encoding="utf-8"))
    assert content["sequences"]["tum/freiburg1_desk"]["frames"] == 12.0
    assert content["results"]["tum/freiburg1_desk n3"]["summary"]["position_m"] == pytest.approx(0.02)
    assert "tum/freiburg1_desk n3" in capsys.readouterr().out


def test_chains_follow_the_true_path(tmp_path: Path, tum_maker) -> None:
    """Sahte motor dizinin gerçek pozlarını verirse zincir yolu kesin bulur: konum hatası ve kayma 0, ölçek 1, tek
    parça. Kare başına: çapa sayısı, ortak kare farkı, adımın hatası."""
    folder = tum_maker(tmp_path / "tum" / "rgbd_dataset_freiburg3_uzun", frames=30, depth=False)
    tum_maker(tmp_path / "eth3d" / "sofa_1", frames=12, depth=False, calibration=(726.3, 726.3, 354.6, 186.5))
    truth = tum.load(folder)

    def make_engine(precision: str) -> Engine:
        return FakeEngine(lambda i: truth.pose(i))

    scores, info = datasets.chains(make_engine, tmp_path, only=["tum"])
    assert set(scores) == set(info) == {"tum/freiburg3_uzun"}
    score = scores["tum/freiburg3_uzun"]
    assert score["keyframes"] == info["tum/freiburg3_uzun"]["keyframes"] >= 8
    assert score["dark"] == 0
    assert score["segments"] == 1
    assert score["orphans"] == 0
    assert score["path_m"] > 2.0
    assert score["ate_m"] == pytest.approx(0.0, abs=1e-9)
    assert score["scale"] == pytest.approx(1.0)
    assert score["drift_pct"] == pytest.approx(0.0, abs=1e-6)
    frames = score["frames"]
    assert len(frames) == score["keyframes"]
    assert frames[0]["anchors"] == 0
    assert math.isnan(frames[0]["step_m"])
    assert frames[1]["anchors"] == 1
    assert frames[2]["anchors"] == 2
    assert frames[2]["spread_m"] == pytest.approx(0.0, abs=1e-9)
    assert frames[2]["step_m"] == pytest.approx(0.0, abs=1e-9)
    quick, _ = datasets.chains(make_engine, tmp_path, quick=True, only=["tum"])
    assert quick["tum/freiburg3_uzun"]["keyframes"] <= datasets.QUICK_KEYS
    assert "tum/freiburg3_uzun" in datasets.chain_table(scores)


def test_dark_keyframes_stay_out_of_the_chain(tmp_path: Path, tum_maker, monkeypatch: pytest.MonkeyPatch) -> None:
    """Canlıda seçici karanlık kareyi almaz: veri testinin zinciri de almaz, sayar."""
    tum_maker(tmp_path / "tum" / "rgbd_dataset_freiburg3_uzun", frames=12, depth=False)
    monkeypatch.setattr(datasets.selector, "DARK_MEAN", 255.0)
    scores, info = datasets.chains(lambda precision: FakeEngine(Orbit()), tmp_path)
    score = scores["tum/freiburg3_uzun"]
    assert score["keyframes"] == 0
    assert score["dark"] == info["tum/freiburg3_uzun"]["keyframes"] > 0


def test_chain_score_skips_short_segments() -> None:
    """1–2 karelik parça kendiliğinden doğru oturur: ölçülere girmez, "yalnız" sayılır."""
    from kasif.chain import Placement

    eye = np.eye(4)
    nan = math.nan
    placements = [Placement(i, eye, i, [], nan, nan, nan, nan, [], "yeni parça", None, None, None) for i in range(3)]
    score = datasets.chain_score(placements, [eye, eye, eye])
    assert score["segments"] == 3
    assert score["orphans"] == 3
    assert math.isnan(score["ate_m"])
    assert math.isnan(score["scale"])
    assert math.isnan(score["drift_pct"])
    assert "—" in datasets.chain_table({"bos": score})


def test_main_measures_the_chain(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(datasets.config, "load", lambda: config.Paths(tmp_path / "m", tmp_path / "data" / "kayitlar"))
    calls: list[tuple[object, ...]] = []
    score = datasets.chain_score([], [])

    def fake_chains(make_engine, root, quick, only):
        calls.append((root, quick, tuple(only)))
        return {"tum/freiburg1_desk": score}, {"tum/freiburg1_desk": {"frames": 12.0}}

    monkeypatch.setattr(datasets, "chains", fake_chains)
    assert datasets.main(["--zincir", "--hizli", "--dizi", "tum"]) == 0
    assert calls == [(tmp_path / "data" / "veri_setleri", True, ("tum",))]
    written = list((tmp_path / "data" / "veri_testi").glob("*/zincir.json"))
    assert len(written) == 1
    content = json.loads(written[0].read_text(encoding="utf-8"))
    assert content["sequences"]["tum/freiburg1_desk"]["frames"] == 12.0
    assert content["chains"]["tum/freiburg1_desk"]["keyframes"] == 0
    assert "tum/freiburg1_desk" in capsys.readouterr().out
