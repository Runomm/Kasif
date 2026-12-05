"""Veri testi (docs/bilesenler/VERI_TESTI.md): diskteki bütün veri seti dizilerinde canlı katmanın penceresini gerçek
konuma göre ölçer. Sahibinin kararı (2026-12-03): testler önce veri setleriyle ve otomatik; uçuş yalnız veri yetmezse.

Faz 3'ün taban çizgisinin veri seti yarısı buradan çıkar: pencerenin yer ve yön hatası, Nested'in metrik ölçeği
(madde 3), komşu pencerelerin tutarlılığı. Pencere zinciri (madde 5) gelince zincirin konum hatası da eklenecek.

Diziler `veri_setleri/<küme>/<dizi>` klasörlerinde aranır. rgb.txt ve groundtruth.txt olan her klasör, TUM biçiminde
bir dizidir (kasif.tum): TUM RGB-D (`tum`) ve ETH3D SLAM (`eth3d`). Anahtar kareler gerçek pozdan, kalite testindeki
kuralla seçilir (bakış 15° ya da 0,3 m). Pencereler 2 kare paylaşır; ölçüler kalite testininkiler (kasif.quality).

Kullanım (2.0 klasöründe): .venv/Scripts/python scripts/veri_testi.py [--hizli] [--dizi AD ...] [--boy N ...]"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from kasif import config, evaluation, quality, tum
from kasif.engine import Engine

log = logging.getLogger(__name__)

SIZES = (3,)  # canlı katmanın penceresi (sahibinin kararı, 2026-12-02); arka plan katmanınınki 6 (--boy 6)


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
) -> tuple[dict[str, list[quality.Score]], dict[str, dict[str, float]]]:
    """Seçilen dizilerde (only: adında bunlardan biri geçenler; boşsa hepsi) her pencere boyunu ölçer. Sonuç: "dizi nN"
    → pencerelerin ölçüleri; ve dizi → kare sayısı, anahtar kare sayısı, süre (s), kamera bilgisi var mı (1/0)."""
    chosen = [(name, folder) for name, folder in find(root) if not only or any(o in name for o in only)]
    results: dict[str, list[quality.Score]] = {}
    info: dict[str, dict[str, float]] = {}
    if not chosen:
        log.warning("dizi bulunamadı: %s", root)
        return results, info
    engine = make_engine("bf16")
    try:
        for name, folder in chosen:
            sequence = tum.load(folder)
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
            for size in sizes:
                limit = quality.QUICK_LIMIT if quick else None
                results[f"{name} n{size}"] = quality.evaluate(engine, source, keys, size, limit=limit)
    finally:
        engine.close()
    return results, info


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Veri testi: bütün veri seti dizilerinde pencerenin doğruluğu")
    parser.add_argument("--hizli", action="store_true", help=f"her dizide en çok {quality.QUICK_LIMIT} pencere")
    parser.add_argument("--dizi", nargs="+", default=[], help="yalnız adında bunlardan biri geçen diziler")
    parser.add_argument("--boy", nargs="+", type=int, default=list(SIZES), help="pencere boyları (varsayılan 3)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    paths = config.load()
    data = paths.recordings.parent

    def make_engine(precision: str) -> Engine:
        from kasif.nested import NestedEngine  # ağır içe aktarma (torch): yalnız gerçek ölçümde

        return NestedEngine(paths.models, precision)

    results, info = run(make_engine, data / "veri_setleri", args.boy, args.hizli, args.dizi)
    out = data / "veri_testi" / datetime.now().strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    content = {"sequences": info, "results": quality.report(results)}
    (out / "sonuc.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(quality.table(results))
    print(f"\nsonuç: {out / 'sonuc.json'}")
    return 0
