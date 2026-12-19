"""Veri testi (kasif.datasets): dizilerin bulunması, her dizide pencerelerin ölçülmesi ve sonucun yazılması. Diziler
conftest.make_tum_sequence'la yapay; motor sahte (kasif.fake_engine)."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from kasif import config, datasets, quality, tum, visual
from kasif.engine import Engine, scale_intrinsics
from kasif.fake_engine import FakeEngine, Orbit, Room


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


def test_chains_build_a_map(tmp_path: Path, tum_maker) -> None:
    """Haritayla: zincirin karelerinden harita kurulur; gerçek derinliği olan dizide gerçek yüzey de kurulur, ikisi katı
    ve ölçekli oturtmayla karşılaştırılır, ağlar yazılır. Derinliği olmayan dizide (ETH3D'nin tek kameralısı) yalnız
    haritanın büyüklüğü."""
    tum_maker(tmp_path / "veri" / "tum" / "rgbd_dataset_freiburg3_uzun", frames=13, size=(160, 120))
    tum_maker(tmp_path / "veri" / "eth3d" / "sofa_1", frames=13, depth=False, calibration=(726.3, 726.3, 354.6, 186.5))
    truth = {name: tum.load(f) for name, f in datasets.find(tmp_path / "veri")}

    def make_engine(precision: str) -> Engine:
        return FakeEngine(lambda i: truth["tum/freiburg3_uzun"].pose(i))

    out = tmp_path / "cikti"
    scores, _ = datasets.chains(make_engine, tmp_path / "veri", out=out)
    score = scores["tum/freiburg3_uzun"]
    assert score["map_frames"] >= datasets.MIN_SEGMENT
    assert score["map_blocks"] > 0
    assert set(score["map_se3"]) == set(score["map_sim3"]) == {c[0] for c in datasets.MAP_COLUMNS} | {"f"}
    assert (out / "tum_freiburg3_uzun_harita.ply").exists()
    assert (out / "tum_freiburg3_uzun_gercek.ply").exists()
    assert "map_se3" not in scores["eth3d/sofa_1"]
    assert scores["eth3d/sofa_1"]["map_frames"] > 0
    assert "tum/freiburg3_uzun se3" in datasets.map_table(scores)


def test_window_maps_compare_sizes_on_true_poses(tmp_path: Path, tum_maker, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pencere haritası: her boyda aynı kareler, gerçek yerle; "n0" gerçek derinlikle. Gerçek derinlik burada sahte
    motorunkiyle aynı (kutu oda): ölçek 1, harita gerçek yüzeyin üstünde. Derinliği olmayan dizi atlanır."""
    folder = tum_maker(tmp_path / "veri" / "tum" / "rgbd_dataset_freiburg3_uzun", frames=13, size=(160, 120))
    tum_maker(tmp_path / "veri" / "eth3d" / "sofa_1", frames=13, depth=False, calibration=(726.3, 726.3, 354.6, 186.5))
    truth = tum.load(folder)
    missing = datasets._load(folder)[2][-1]  # son anahtar karenin yakınında derinlik yok: atlanır

    def room_depth(sequence, source, index, full, ground=None, size=None):  # type: ignore[no-untyped-def]
        if source.sequence.depth == [] or index == missing:
            return None
        size = size or full
        camera = scale_intrinsics(sequence.intrinsics, full, size)
        return Room().depth(source.pose(index), camera, size), camera

    monkeypatch.setattr(datasets, "true_depth", room_depth)
    out = tmp_path / "cikti"
    scores, info = datasets.window_maps(
        lambda precision: FakeEngine(lambda i: truth.pose(i)), tmp_path / "veri", (1, 2), out=out
    )
    assert set(scores) == {"tum/freiburg3_uzun n0", "tum/freiburg3_uzun n1", "tum/freiburg3_uzun n2"}
    assert set(info) == {"tum/freiburg3_uzun"}
    assert {score["frames"] for score in scores.values()} == {len(datasets._load(folder)[2]) - 2}  # her boyda aynı
    for size in (1, 2):
        score = scores[f"tum/freiburg3_uzun n{size}"]
        assert score["scale"] == pytest.approx(1.0)
        assert score["accuracy_m"] < 0.01
        assert score["recall"] > 0.9
    assert (out / "tum_freiburg3_uzun_n2.ply").exists()
    assert "tum/freiburg3_uzun n1" in datasets.map_table(scores)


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

    def fake_chains(make_engine, root, quick, only, tof, out, anchor, loops, progress, carry, watch):
        calls.append((root, quick, tuple(only), tof, out, anchor, loops, carry, watch))
        progress({"yarim": score}, {})  # ara kayıt: dizi bitince
        return {"tum/freiburg1_desk": score}, {"tum/freiburg1_desk": {"frames": 12.0}}

    monkeypatch.setattr(datasets, "chains", fake_chains)
    assert datasets.main(["--zincir", "--hizli", "--dizi", "tum"]) == 0
    assert calls == [(tmp_path / "data" / "veri_setleri", True, ("tum",), False, None, False, None, False, None)]
    written = list((tmp_path / "data" / "veri_testi").glob("*/zincir.json"))
    assert len(written) == 1
    content = json.loads(written[0].read_text(encoding="utf-8"))
    assert content["sequences"]["tum/freiburg1_desk"]["frames"] == 12.0
    assert content["chains"]["tum/freiburg1_desk"]["keyframes"] == 0
    assert "tum/freiburg1_desk" in capsys.readouterr().out


def test_main_records_the_mapping_with_gorsel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """--gorsel döngüyü ve haritayı da açar, kaydı zincire verir; kaydı biten her dizinin kareleri çizilir."""
    monkeypatch.setattr(datasets.config, "load", lambda: config.Paths(tmp_path / "m", tmp_path / "data" / "kayitlar"))
    seen: dict[str, object] = {}

    def fake_chains(make_engine, root, quick, only, tof, out, anchor, loops, progress, carry, watch):
        seen.update(out=out, loops=loops, watch=watch)
        (watch.folder / "tum_deneme").mkdir(parents=True)
        (watch.folder / "tum_deneme" / "son.npz").write_bytes(b"")
        return {}, {}

    drawn: list[tuple[Path, str]] = []
    monkeypatch.setattr(datasets, "chains", fake_chains)
    monkeypatch.setattr(visual, "render_data", lambda folder, out, name: drawn.append((out, name)) or 3)
    assert datasets.main(["--zincir", "--gorsel", "--dizi", "tum"]) == 0
    assert seen["out"] is not None
    assert seen["loops"] == datasets.LOOPS
    assert isinstance(seen["watch"], visual.DataRecorder)
    assert [name for _, name in drawn] == ["tum_deneme"]


class Watcher:
    """Haritalama sürecinin kaydının yerine: çağrıları yazar."""

    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []

    def begin(self, name, camera, size, depth) -> None:
        self.calls.append(("begin", name, size, depth(0, (16, 12)) is not None))

    def frame(self, index, image, truth, closer, obstacles, frames, segments) -> None:
        self.calls.append(("frame", index, segments, frames))

    def end(self, indices, truth, closer, atlas, surface) -> None:
        self.calls.append(("end", len(indices), len(truth), surface is not None))


def test_chains_feed_the_mapping_record(tmp_path: Path, tum_maker) -> None:
    """Zincir kayda döngülü değişkenin haritasını verir: dizinin başında, her anahtar karede ve sonunda (gerçek
    yüzeyle)."""
    tum_maker(tmp_path / "veri" / "tum" / "rgbd_dataset_freiburg3_uzun", frames=13, size=(160, 120))
    truth = tum.load(datasets.find(tmp_path / "veri")[0][1])
    watcher = Watcher()
    datasets.chains(
        lambda precision: FakeEngine(truth.pose),
        tmp_path / "veri",
        out=tmp_path / "cikti",
        loops=datasets.LOOPS,
        watch=watcher,  # type: ignore[arg-type]
    )
    frames = [c for c in watcher.calls if c[0] == "frame"]
    assert watcher.calls[0] == ("begin", "tum/freiburg3_uzun", (160, 120), True)
    assert len(frames) >= datasets.MIN_SEGMENT
    assert [c[3] for c in frames] == sorted(c[3] for c in frames)  # harita büyüyor
    assert watcher.calls[-1] == ("end", len(frames), len(frames), True)


def test_chains_with_loop_variants(tmp_path: Path, tum_maker) -> None:
    """Döngü değişkenleri aynı zincirle: her biri kendi poz grafiğini ve alt haritalı haritasını kurar; döngüsüzde
    döngü yok, yolun hatası önce ve sonra aynı; ölçüler tabloya ve harita tablosuna girer."""
    tum_maker(tmp_path / "veri" / "tum" / "rgbd_dataset_freiburg3_uzun", frames=13, size=(160, 120))
    truth = tum.load(datasets.find(tmp_path / "veri")[0][1])

    def make_engine(precision: str) -> Engine:
        return FakeEngine(truth.pose)

    variants = datasets.LOOPS | datasets.COMPARE
    scores, _ = datasets.chains(make_engine, tmp_path / "veri", out=tmp_path / "cikti", loops=variants)
    found = scores["tum/freiburg3_uzun"]["loops"]
    assert set(found) == set(variants)
    plain = found["dongusuz"]
    assert plain["loops"] == 0
    assert plain["ate_after_m"] == pytest.approx(plain["ate_before_m"], abs=1e-6)
    assert plain["map_frames"] >= datasets.MIN_SEGMENT
    assert set(plain["map_se3"]) == {c[0] for c in datasets.MAP_COLUMNS} | {"f"}
    assert "tum/freiburg3_uzun dongulu" in datasets.loop_table(scores)
    assert "tum/freiburg3_uzun dongusuz se3" in datasets.map_table(scores)


def test_loop_score_counts_wrong_loops() -> None:
    """Grafikte kalan döngünün ölçümü gerçekten 0,3 m'den çok ayrılıyorsa yanlış sayılır; GNC'nin attığı sayılmaz."""
    from kasif.chain import Placement
    from kasif.graph import LOOP, information

    eye = np.eye(4)
    nan = math.nan
    placements = [Placement(i, eye, 0, [], nan, nan, nan, nan, [], "güvenilir", None, eye, None) for i in range(4)]
    truth = [eye.copy() for _ in range(4)]
    closer = datasets.Loops(FakeEngine(Orbit()))
    for p in placements:
        closer.graph.add(p.id, eye)
    for a in range(3):
        closer.graph.link(a, a + 1, eye, information(0.02, 0.5))
    shifted = eye.copy()
    shifted[0, 3] = 0.5
    closer.graph.link(0, 3, shifted, information(0.03, 1.0), LOOP)
    closer.graph.link(1, 3, eye, information(0.03, 1.0), LOOP).weight = 0.0
    score = datasets.loop_score(closer, placements, truth)
    assert score["loops"] == 1
    assert score["rejected"] == 1
    assert score["wrong"] == 1
    assert score["loop_error_m"] == pytest.approx(0.5)


def test_true_depth_from_a_scan(tmp_path: Path, tum_maker) -> None:
    """EuRoC'taki gibi gerçek derinlik taramadan: kameranın 3 m önündeki düzlem, kare SCAN_SHRINK kat küçük; Kinect
    derinliği kendi boyunda, istenirse başka boyda."""
    folder = tum_maker(tmp_path / "tum" / "rgbd_dataset_freiburg3_uzun", frames=13, size=(160, 120))
    sequence, source, keys = datasets._load(folder)
    pose = source.pose(keys[0])
    grid = np.arange(-3.0, 3.0, 0.01)
    xs, ys = np.meshgrid(grid, grid)
    plane = np.column_stack([xs.ravel(), ys.ravel(), np.full(xs.size, 3.0)]) @ pose[:3, :3].T + pose[:3, 3]

    class Scan:
        points = plane

    full = datasets._size(source, keys)
    depth, camera = datasets.true_depth(sequence, source, keys[0], full, Scan())  # type: ignore[arg-type]
    assert depth.shape == (full[1] // datasets.SCAN_SHRINK, full[0] // datasets.SCAN_SHRINK)
    assert float(np.median(depth[depth > 0])) == pytest.approx(3.0, abs=0.01)
    assert camera[0, 0] == pytest.approx(sequence.intrinsics[0, 0] / datasets.SCAN_SHRINK)
    kinect, _ = datasets.true_depth(sequence, source, keys[0], full, size=(80, 60))
    assert kinect.shape == (60, 80)
