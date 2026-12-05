"""Veri testi (docs/bilesenler/VERI_TESTI.md): diskteki bütün veri seti dizilerinde canlı katmanın penceresini gerçek
konuma göre ölçer. Sahibinin kararı (2026-12-03): testler önce veri setleriyle ve otomatik; uçuş yalnız veri yetmezse.

Faz 3'ün taban çizgisinin veri seti yarısı buradan çıkar: pencerenin yer ve yön hatası, Nested'in metrik ölçeği
(madde 3), komşu pencerelerin tutarlılığı. Pencere zinciri (madde 5) gelince zincirin konum hatası da eklenecek.

Diziler `veri_setleri/<küme>/<dizi>` klasörlerinde aranır. rgb.txt ve groundtruth.txt olan her klasör, TUM biçiminde
bir dizidir (kasif.tum): TUM RGB-D (`tum`) ve ETH3D SLAM (`eth3d`). TUM fr1 ve fr2'nin kareleri bozulması giderilerek
okunur. Anahtar kareler gerçek pozdan, kalite testindeki kuralla seçilir (bakış 15° ya da 0,3 m). Pencereler 2 kare
paylaşır; ölçüler kalite testininkiler (kasif.quality).

Karartma (--karart; kasif.darkness): her dizi, ışığı doğrusal ışıkta 1; 0,5; ...; 0,03 katına kısılarak yeniden
ölçülür. Her katta anahtar karelerin parlaklığı da yazılır (kare seçicinin ölçüsüyle): bozulmanın başladığı kat,
seçicinin karanlık sınırını (selector.DARK_MEAN) verir.

Kullanım (2.0 klasöründe): .venv/Scripts/python scripts/veri_testi.py [--hizli] [--dizi AD ...] [--boy N ...]
[--karart karanlik|kazanc [--kat K ...]]"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from kasif import config, darkness, evaluation, quality, selector, tum
from kasif.engine import Engine

log = logging.getLogger(__name__)

SIZES = (3,)  # canlı katmanın penceresi (sahibinin kararı, 2026-12-02); arka plan katmanınınki 6 (--boy 6)
BRIGHTNESS_SAMPLE = 50  # parlaklık en çok bu kadar anahtar karede (eşit aralıklı) ölçülür


def find(root: Path) -> list[tuple[str, Path]]:
    """root (veri_setleri) altındaki diziler: ("küme/dizi", klasör), ada göre sıralı. TUM'un uzun öneki atılır."""
    if not root.exists():
        return []
    found = []
    for kind in sorted(p for p in root.iterdir() if p.is_dir()):
        for folder in sorted(p for p in kind.iterdir() if p.is_dir()):
            if (folder / "rgb.txt").exists() and (folder / "groundtruth.txt").exists():
                found.append((f"{kind.name}/{folder.name.removeprefix('rgbd_dataset_')}", folder))
    return found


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
            sequence = tum.load(folder, undistort=True)
            source = quality.TumSource(sequence)
            keys = evaluation.select_keyframes(
                [source.pose(i) for i in range(len(source))], quality.STEP_DEG, quality.MOVE_M
            )
            info[name] = {
                "frames": float(len(source)),
                "keyframes": float(len(keys)),
                "duration_s": sequence.rgb[-1][0] - sequence.rgb[0][0] if sequence.rgb else 0.0,
                "camera": float(sequence.intrinsics is not None),
            }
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


def mean_brightness(source: quality.Source, keys: Sequence[int]) -> float:
    """Anahtar karelerin ortalama parlaklığı (kare seçicinin ölçüsü, selector.brightness; 0–255). En çok
    BRIGHTNESS_SAMPLE kare, eşit aralıklı; anahtar kare yoksa nan."""
    sample = list(keys)[:: max(1, len(keys) // BRIGHTNESS_SAMPLE)]
    grays = (np.asarray(cv2.cvtColor(source.image(i), cv2.COLOR_RGB2GRAY), np.uint8) for i in sample)
    values = [selector.brightness(gray) for gray in grays]
    return float(np.mean(values)) if values else math.nan


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Veri testi: bütün veri seti dizilerinde pencerenin doğruluğu")
    parser.add_argument("--hizli", action="store_true", help=f"her dizide en çok {quality.QUICK_LIMIT} pencere")
    parser.add_argument("--dizi", nargs="+", default=[], help="yalnız adında bunlardan biri geçen diziler")
    parser.add_argument("--boy", nargs="+", type=int, default=list(SIZES), help="pencere boyları (varsayılan 3)")
    parser.add_argument("--karart", choices=darkness.MODES, help="kareleri kararat: karanlik ya da kazanc (gürültülü)")
    parser.add_argument("--kat", nargs="+", type=float, default=list(darkness.FACTORS), help="ışığın katları")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    paths = config.load()
    data = paths.recordings.parent

    def make_engine(precision: str) -> Engine:
        from kasif.nested import NestedEngine  # ağır içe aktarma (torch): yalnız gerçek ölçümde

        return NestedEngine(paths.models, precision)

    results, info = run(make_engine, data / "veri_setleri", args.boy, args.hizli, args.dizi, args.karart, args.kat)
    out = data / "veri_testi" / datetime.now().strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    content = {"sequences": info, "results": quality.report(results)}
    (out / "sonuc.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(quality.table(results))
    print(f"\nsonuç: {out / 'sonuc.json'}")
    return 0
