"""Veri testi (docs/bilesenler/VERI_TESTI.md): diskteki bütün veri seti dizilerinde canlı katmanın penceresini gerçek
konuma göre ölçer. Sahibinin kararı (2026-12-03): testler önce veri setleriyle ve otomatik; uçuş yalnız veri yetmezse.

Faz 3'ün taban çizgisinin veri seti yarısı buradan çıkar: pencerenin yer ve yön hatası, Nested'in metrik ölçeği
(madde 3), komşu pencerelerin tutarlılığı. Pencere zinciri (madde 5) gelince zincirin konum hatası da eklenecek.

Diziler `veri_setleri/<küme>/<dizi>` klasörlerinde aranır. rgb.txt ve groundtruth.txt olan her klasör, TUM biçiminde
bir dizidir (kasif.tum): TUM RGB-D (`tum`) ve ETH3D SLAM (`eth3d`). EuRoC MAV'ın dizileri (`euroc`) kendi biçiminde,
paketlerin içinde (kasif.euroc). TUM fr1 ve fr2'nin ve EuRoC'un kareleri bozulması giderilerek okunur. Anahtar kareler
gerçek pozdan, kalite testindeki kuralla seçilir (bakış 15° ya da 0,3 m). Pencereler 2 kare paylaşır; ölçüler kalite
testininkiler (kasif.quality).

Zincir (--zincir; kasif.chain): anahtar kareler sırayla canlı katmanın zincirine eklenir; kamera bilgisi verilir
(Nested'in odağı kırpılır). Telemetri gerçek yoldan üretilir: gimbalin yerine gerçek yön (kusursuz gimbal); yer
değişimi DJI'ınki gibi kaba, hız 10 Hz'te ve 0,1 m/s adımla, tümlevi alınarak. Dikey denetim yalnız EuRoC'ta
(gerçek konumu yerçekimine hizalı): barometre gerçek yükseklik artı dakikada 0,24 m kayma, ToF gerçek yükseklik
(zemin düz sayılır); ikisi de 0,1 m adımlı. Ölçüler: yolun konum hatası (ATE; her
parça kendi başına, katı ve ölçekli hizalamayla; ayrıca parça köprüleriyle tek parça), Nested'in ölçeği, 1 m'lik yolda
kayma, parça sayısı, sağlamlık denetimlerinin hükümleri; kare başına ortak kare farkı, yön farkı ve adımın hatası
(denetimlerin ayarı için).

Karartma (--karart; kasif.darkness): her dizi, ışığı doğrusal ışıkta 1; 0,5; ...; 0,03 katına kısılarak yeniden
ölçülür. Her katta anahtar karelerin parlaklığı da yazılır (kare seçicinin ölçüsüyle): bozulmanın başladığı kat,
seçicinin karanlık sınırını (selector.DARK_MEAN) verir.

Kullanım (2.0 klasöründe): .venv/Scripts/python scripts/veri_testi.py [--hizli] [--dizi AD ...] [--boy N ...]
[--karart karanlik|kazanc [--kat K ...]] [--zincir]"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import math
import sys
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from kasif import config, darkness, euroc, evaluation, quality, selector, tum
from kasif.chain import Chain, Clues, Placement
from kasif.engine import Engine, Floats, Image

log = logging.getLogger(__name__)

SIZES = (3,)  # canlı katmanın penceresi (sahibinin kararı, 2026-12-02); arka plan katmanınınki 6 (--boy 6)
BRIGHTNESS_SAMPLE = 50  # parlaklık en çok bu kadar anahtar karede (eşit aralıklı) ölçülür
QUICK_KEYS = 12  # --hizli --zincir: her dizide en çok bu kadar anahtar kare
MIN_SEGMENT = 3  # zincirin ölçüleri en az bu kadar karelik parçalardan (1–2 karelik parça kendiliğinden "doğru" oturur)
DRIFT_M = 1.0  # kayma bu uzunluktaki yolda ölçülür
TELEMETRY_HZ = 10.0  # üretilen telemetrinin sıklığı (DJI'ınki)
SPEED_STEP = 0.1  # m/s: DJI hızı bu adımla verir (DURUM, "Telemetrideki hız")
HEIGHT_STEP = 0.1  # m: barometre ve ToF bu adımla
BARO_DRIFT = 0.004  # m/s: barometrenin kayması (kayıtlarda dakikada 0,2–0,3 m)


def find(root: Path) -> list[tuple[str, Path]]:
    """root (veri_setleri) altındaki diziler: ("küme/dizi", klasör), ada göre sıralı. TUM'un uzun öneki atılır. EuRoC'un
    dizileri paketlerin içinde, birkaç klasör derinde (euroc/vicon_room1/V1_01_easy/V1_01_easy/mav0); macOS'un ekleri
    (__MACOSX) atlanır."""
    if not root.exists():
        return []
    found = []
    for kind in sorted(p for p in root.iterdir() if p.is_dir()):
        for folder in sorted(p for p in kind.iterdir() if p.is_dir()):
            if (folder / "rgb.txt").exists() and (folder / "groundtruth.txt").exists():
                found.append((f"{kind.name}/{folder.name.removeprefix('rgbd_dataset_')}", folder))
        for depth in ("*/", "*/*/", "*/*/*/"):
            for truth in sorted(kind.glob(depth + euroc.TRUTH)):
                folder = truth.parents[2]
                if "__MACOSX" not in folder.parts:
                    found.append((f"{kind.name}/{folder.name}", folder))
    return sorted(found)


def run(
    make_engine: Callable[[str], Engine],
    root: Path,
    sizes: Sequence[int] = SIZES,
    quick: bool = False,
    only: Sequence[str] = (),
    darken: str | None = None,
    factors: Sequence[float] = darkness.FACTORS,
) -> tuple[dict[str, list[quality.Score]], dict[str, dict[str, float]]]:
    """Seçilen dizilerde (only: adında bunlardan biri geçenler; boşsa hepsi) her pencere boyunu ölçer. Sonuç: "dizi nN"
    → pencerelerin ölçüleri; ve dizi → kare sayısı, anahtar kare sayısı, süre (s), kamera bilgisi var mı (1/0).
    darken (darkness.MODES) verilirse her dizi her katta ölçülür ("dizi kip kK nN"); dizinin bilgisine her katın
    parlaklığı eklenir ("brightness_kip_kK")."""
    chosen = [(name, folder) for name, folder in find(root) if not only or any(o in name for o in only)]
    results: dict[str, list[quality.Score]] = {}
    info: dict[str, dict[str, float]] = {}
    if not chosen:
        log.warning("dizi bulunamadı: %s", root)
        return results, info
    engine = make_engine("bf16")
    try:
        for name, folder in chosen:
            sequence, source, keys = _load(folder)
            info[name] = _info(sequence, keys)
            log.info("%s: %d kare, %d anahtar kare", name, len(source), len(keys))
            variants: list[tuple[str, quality.Source]] = [(name, source)]
            if darken is not None:
                variants = [(f"{name} {darken} k{f:g}", darkness.Darkened(source, f, darken)) for f in factors]
                for f, (_, variant) in zip(factors, variants, strict=True):
                    info[name][f"brightness_{darken}_k{f:g}"] = mean_brightness(variant, keys)
            for label, variant in variants:
                for size in sizes:
                    limit = quality.QUICK_LIMIT if quick else None
                    results[f"{label} n{size}"] = quality.evaluate(engine, variant, keys, size, limit=limit)
    finally:
        engine.close()
    return results, info


def chains(
    make_engine: Callable[[str], Engine], root: Path, quick: bool = False, only: Sequence[str] = ()
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, float]]]:
    """Seçilen dizilerde anahtar kareleri sırayla zincire ekler ve zinciri gerçek konuma göre ölçer (chain_score).
    Sonuç: dizi → ölçüler; ve dizi → bilgi (run'daki gibi)."""
    chosen = [(name, folder) for name, folder in find(root) if not only or any(o in name for o in only)]
    scores: dict[str, dict[str, Any]] = {}
    info: dict[str, dict[str, float]] = {}
    if not chosen:
        log.warning("dizi bulunamadı: %s", root)
        return scores, info
    engine = make_engine("bf16")
    try:
        for name, folder in chosen:
            sequence, source, keys = _load(folder)
            keys = keys[:QUICK_KEYS] if quick else keys
            info[name] = _info(sequence, keys)
            gravity = (folder / "mav0").is_dir()  # EuRoC: dünyanın z'si yukarı
            chain = Chain(engine, sequence.intrinsics, np.array([0.0, 0.0, 1.0]) if gravity else None)
            placements, truth, dark = [], [], 0
            moved = telemetry(sequence, [sequence.time(i) for i in keys])
            for i, shift in zip(keys, moved, strict=True):
                pose, image = source.pose(i), source.image(i)
                assert pose is not None  # anahtar kareler gerçek pozu bilinen karelerden
                if _brightness(image) < selector.DARK_MEAN:  # canlıda seçici karanlık kareyi almaz
                    dark += 1
                    continue
                altitude, tof = heights(pose, sequence.time(i) - sequence.time(keys[0])) if gravity else (None, None)
                placements.append(chain.add(i, image, Clues(pose[:3, :3], shift, altitude, tof)))
                truth.append(pose)
            scores[name] = chain_score(placements, truth, dark)
            log.info("%s: %d anahtar kare, %d parça", name, len(keys), chain.segments)
    finally:
        engine.close()
    return scores, info


def telemetry(sequence: tum.Sequence, times: Sequence[float]) -> list[Floats]:
    """Gerçek yoldan DJI'ınki gibi kaba yer değişimi, times anlarında (artan, s): hız TELEMETRY_HZ'te, her bileşen
    SPEED_STEP adımına yuvarlanır, tümlevi alınır. Gerçek konumun boşluğunda hız 0 sayılır."""
    if not times:
        return []
    ticks = np.arange(times[0], times[-1] + 2 / TELEMETRY_HZ, 1 / TELEMETRY_HZ)
    positions = [tum.pose_at(sequence.truth, t) for t in ticks]
    moved = [np.zeros(3)]
    for before, after in itertools.pairwise(positions):
        speed = np.zeros(3) if before is None or after is None else (after[:3, 3] - before[:3, 3]) * TELEMETRY_HZ
        moved.append(moved[-1] + np.round(speed / SPEED_STEP) * SPEED_STEP / TELEMETRY_HZ)
    return [moved[int((t - times[0]) * TELEMETRY_HZ + 1e-9)] for t in times]


def heights(pose: Floats, seconds: float) -> tuple[float, float]:
    """Gerçek pozdan barometre ve ToF (dünyanın z'si yukarı, zemin z = 0'da düz sayılır): barometre BARO_DRIFT kadar
    kayar; ikisi de HEIGHT_STEP adımına yuvarlanır. seconds: dizinin başından beri."""
    z = float(pose[2, 3])
    return _step(z + BARO_DRIFT * seconds), _step(z)


def _step(value: float) -> float:
    return round(value / HEIGHT_STEP) * HEIGHT_STEP


def chain_score(placements: list[Placement], truth: list[Floats], dark: int = 0) -> dict[str, Any]:
    """Zincirin gerçeğe göre ölçüleri. Parçalar köprüyle bağlanana kadar her parça kendi başına hizalanır; ölçüler en
    az MIN_SEGMENT karelik parçalardan: konum hatası (ATE, katı ve ölçekli hizalamayla), en büyük parçanın ölçeği,
    DRIFT_M'lik yolda kayma (yer %, yön °), yolun uzunluğu. Kare başına: parça, çapa sayısı, iki çapanın kestirim
    farkı, adımın hatası (en yeni çapaya göre göreli pozun gerçekten farkı) ve hizalanmış konum hatası; şüpheli
    olmayan karelerin konum hatası ayrıca (denetimler kötü kareyi ayırıyor mu). Köprülü yol
    (joined): parça köprüleriyle ilk parçanın koordinatına konan kareler tek seferde hizalanır. Hükümler: denetimlerin
    sonucu (kasif.chain). dark: zincire alınmayan karanlık anahtar karelerin sayısı (yalnız yazılır)."""
    known = {p.id: (p.pose, t) for p, t in zip(placements, truth, strict=True)}
    members: dict[int, list[int]] = defaultdict(list)
    for k, p in enumerate(placements):
        members[p.segment].append(k)
    frames: list[dict[str, Any]] = []
    for p, t in zip(placements, truth, strict=True):
        frame: dict[str, Any] = {"id": float(p.id), "segment": float(p.segment), "anchors": float(len(p.anchors))}
        frame |= {"spread_m": p.spread_m, "spread_deg": p.spread_deg, "turn_deg": p.turn_deg, "climb_m": p.climb_m}
        frame["seconds"] = math.nan
        frame |= {"verdict": p.verdict, "problems": p.problems, "blamed": p.blamed}
        frame |= {"step_m": math.nan, "step_deg": math.nan, "error_m": math.nan}
        if p.anchors:
            pose, true = known[p.anchors[-1]]
            step = np.linalg.inv(pose) @ p.pose
            true_step = np.linalg.inv(true) @ t
            frame["step_m"] = float(np.linalg.norm(step[:3, 3] - true_step[:3, 3]))
            frame["step_deg"] = evaluation.angle(step[:3, :3].T @ true_step[:3, :3])
        if p.result is not None:
            frame["seconds"] = p.result.seconds
        frames.append(frame)
    rigid: list[float] = []
    trusted: list[float] = []
    scaled: list[float] = []
    drift_m: list[float] = []
    drift_deg: list[float] = []
    path, scale, largest = 0.0, math.nan, 0
    for indices in members.values():
        if len(indices) < MIN_SEGMENT:
            continue
        estimate = np.stack([placements[k].pose for k in indices])
        true = np.stack([truth[k] for k in indices])
        errors, _ = evaluation.trajectory_errors(estimate[:, :3, 3], true[:, :3, 3], with_scale=False)
        errors_scaled, segment_scale = evaluation.trajectory_errors(estimate[:, :3, 3], true[:, :3, 3], True)
        for k, error in zip(indices, errors, strict=True):
            frames[k]["error_m"] = float(error)
            if placements[k].verdict != "şüpheli":
                trusted.append(float(error))
        rigid += [float(e) for e in errors]
        scaled += [float(e) for e in errors_scaled]
        position, rotation = evaluation.drift_errors(estimate, true, DRIFT_M)
        drift_m += [float(e) for e in position]
        drift_deg += [float(e) for e in rotation]
        path += float(np.linalg.norm(np.diff(true[:, :3, 3], axis=0), axis=1).sum())
        if len(indices) > largest:
            largest, scale = len(indices), segment_scale
    joined = [(p.joined, t) for p, t in zip(placements, truth, strict=True) if p.joined is not None]
    joined_errors: list[float] = []
    if len(joined) >= MIN_SEGMENT:
        estimate = np.stack([j[:3, 3] for j, _ in joined])
        true = np.stack([t[:3, 3] for _, t in joined])
        joined_errors = [float(e) for e in evaluation.trajectory_errors(estimate, true, with_scale=False)[0]]
    seconds = [f["seconds"] for f in frames if not math.isnan(f["seconds"])]
    verdicts = [p.verdict for p in placements]
    return {
        "keyframes": float(len(placements)),
        "dark": float(dark),
        "segments": float(len(members)),
        "orphans": float(sum(len(m) for m in members.values() if len(m) < MIN_SEGMENT)),
        "path_m": path,
        "ate_m": _rms(rigid),
        "ate_trusted_m": _rms(trusted),
        "ate_scaled_m": _rms(scaled),
        "scale": scale,
        "drift_pct": _median(drift_m),
        "drift_deg": _median(drift_deg),
        "joined": float(len(joined)),
        "ate_joined_m": _rms(joined_errors),
        "suspect": float(verdicts.count("şüpheli")),
        "remeasured": float(verdicts.count("yeniden ölçüldü")),
        "blamed": float(sum(p.blamed is not None for p in placements)),
        "seconds": _median(seconds),
        "frames": frames,
    }


CHAIN_COLUMNS = (
    ("keyframes", "kare", "{:.0f}", 1.0),
    ("dark", "karanlık", "{:.0f}", 1.0),
    ("segments", "parça", "{:.0f}", 1.0),
    ("orphans", "yalnız", "{:.0f}", 1.0),
    ("path_m", "yol m", "{:.1f}", 1.0),
    ("ate_m", "ATE cm", "{:.1f}", 100.0),
    ("ate_trusted_m", "güvenilir cm", "{:.1f}", 100.0),
    ("scale", "ölçek", "{:.3f}", 1.0),
    ("ate_scaled_m", "ölçekli cm", "{:.1f}", 100.0),
    ("drift_pct", "kayma %", "{:.1f}", 1.0),
    ("drift_deg", "kayma °", "{:.2f}", 1.0),
    ("ate_joined_m", "köprülü cm", "{:.1f}", 100.0),
    ("suspect", "şüpheli", "{:.0f}", 1.0),
    ("remeasured", "yeniden", "{:.0f}", 1.0),
    ("blamed", "suçlanan", "{:.0f}", 1.0),
    ("seconds", "süre s", "{:.2f}", 1.0),
)


def chain_table(scores: dict[str, dict[str, Any]]) -> str:
    """Ekrana basılan zincir tablosu."""
    width = max([20, *(len(name) + 1 for name in scores)])
    lines = ["dizi".ljust(width) + "".join(c[1].rjust(11) for c in CHAIN_COLUMNS)]
    for name, score in scores.items():
        cells = []
        for key, _, form, factor in CHAIN_COLUMNS:
            value = score[key] * factor
            cells.append(("—" if math.isnan(value) else form.format(value)).rjust(11))
        lines.append(name.ljust(width) + "".join(cells))
    return "\n".join(lines)


def _load(folder: Path) -> tuple[tum.Sequence, quality.TumSource, list[int]]:
    """Dizi (bozulması giderilmiş), kaynağı ve anahtar kareleri (gerçek pozdan, kalite testinin kuralıyla)."""
    sequence = euroc.load(folder) if (folder / "mav0").is_dir() else tum.load(folder, undistort=True)
    source = quality.TumSource(sequence)
    keys = evaluation.select_keyframes([source.pose(i) for i in range(len(source))], quality.STEP_DEG, quality.MOVE_M)
    return sequence, source, keys


def _info(sequence: tum.Sequence, keys: Sequence[int]) -> dict[str, float]:
    return {
        "frames": float(len(sequence.rgb)),
        "keyframes": float(len(keys)),
        "duration_s": sequence.rgb[-1][0] - sequence.rgb[0][0] if sequence.rgb else 0.0,
        "camera": float(sequence.intrinsics is not None),
    }


def _rms(values: Sequence[float]) -> float:
    return float(np.sqrt(np.mean(np.square(values)))) if len(values) else math.nan


def _median(values: Sequence[float]) -> float:
    return float(np.median(values)) if len(values) else math.nan


def mean_brightness(source: quality.Source, keys: Sequence[int]) -> float:
    """Anahtar karelerin ortalama parlaklığı (kare seçicinin ölçüsü, selector.brightness; 0–255). En çok
    BRIGHTNESS_SAMPLE kare, eşit aralıklı; anahtar kare yoksa nan."""
    sample = list(keys)[:: max(1, len(keys) // BRIGHTNESS_SAMPLE)]
    values = [_brightness(source.image(i)) for i in sample]
    return float(np.mean(values)) if values else math.nan


def _brightness(image: Image) -> float:
    """Renkli karenin parlaklığı, kare seçicinin ölçüsüyle (selector.brightness)."""
    return selector.brightness(np.asarray(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), np.uint8))


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Veri testi: bütün veri seti dizilerinde pencerenin doğruluğu")
    parser.add_argument("--hizli", action="store_true", help=f"her dizide en çok {quality.QUICK_LIMIT} pencere")
    parser.add_argument("--dizi", nargs="+", default=[], help="yalnız adında bunlardan biri geçen diziler")
    parser.add_argument("--boy", nargs="+", type=int, default=list(SIZES), help="pencere boyları (varsayılan 3)")
    parser.add_argument("--karart", choices=darkness.MODES, help="kareleri kararat: karanlik ya da kazanc (gürültülü)")
    parser.add_argument("--kat", nargs="+", type=float, default=list(darkness.FACTORS), help="ışığın katları")
    parser.add_argument("--zincir", action="store_true", help="pencereler yerine canlı katmanın zincirini ölç")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    paths = config.load()
    data = paths.recordings.parent

    def make_engine(precision: str) -> Engine:
        from kasif.nested import NestedEngine  # ağır içe aktarma (torch): yalnız gerçek ölçümde

        return NestedEngine(paths.models, precision)

    out = data / "veri_testi" / datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.zincir:
        scores, info = chains(make_engine, data / "veri_setleri", args.hizli, args.dizi)
        out.mkdir(parents=True, exist_ok=True)
        content = {"sequences": info, "chains": scores}
        (out / "zincir.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
        print(chain_table(scores))
        print(f"\nsonuç: {out / 'zincir.json'}")
        return 0
    results, info = run(make_engine, data / "veri_setleri", args.boy, args.hizli, args.dizi, args.karart, args.kat)
    out.mkdir(parents=True, exist_ok=True)
    content = {"sequences": info, "results": quality.report(results)}
    (out / "sonuc.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(quality.table(results))
    print(f"\nsonuç: {out / 'sonuc.json'}")
    return 0
