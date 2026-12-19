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
(gerçek konumu yerçekimine hizalı): barometre gerçek yükseklik artı dakikada 0,24 m kayma, ToF odanın lazer
taramasında altındaki ilk yüzeye (eşyanın üstünde eşya); ikisi de 0,1 m adımlı. --olcek ile zincir ToF'la ölçeği
düzeltir (kasif.scale). Ölçüler: yolun konum hatası (ATE; her
parça kendi başına, katı ve ölçekli hizalamayla; ayrıca parça köprüleriyle tek parça), Nested'in ölçeği, 1 m'lik yolda
kayma, parça sayısı, sağlamlık denetimlerinin hükümleri; kare başına ortak kare farkı, yön farkı ve adımın hatası
(denetimlerin ayarı için).

Döngü kapama (--dongu; Faz 5, kasif.loop): zincirin üstüne poz grafiği ve döngü kapama; aynı zincirle birkaç
"değişke" yan yana: döngüsüz (yalnız grafik) ve döngülü; --karsilastir ile doğrulamasız ve GNC'siz de (Map2SLAM'in
tablosunun karşılığı). Her değişkenin yolu gerçekle ölçülür (döngüden önce: köprülü yol; sonra: grafiğin yolu; aynı
karelerde), döngüleri sayılır (gerçeğe göre yanlış olanlar ayrıca). --harita ile her değişkenin alt haritalı haritası
(kasif.submaps) kurulur ve ölçülür.

Karartma (--karart; kasif.darkness): her dizi, ışığı doğrusal ışıkta 1; 0,5; ...; 0,03 katına kısılarak yeniden
ölçülür. Her katta anahtar karelerin parlaklığı da yazılır (kare seçicinin ölçüsüyle): bozulmanın başladığı kat,
seçicinin karanlık sınırını (selector.DARK_MEAN) verir.

Kullanım (2.0 klasöründe): .venv/Scripts/python scripts/veri_testi.py [--hizli] [--dizi AD ...] [--boy N ...]
[--karart karanlik|kazanc [--kat K ...]] [--zincir [--olcek [--capa]] [--tasima] [--harita] [--dongu [--karsilastir]]]
[--harita --boy 1 3 6]"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import logging
import math
import sys
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import cv2
import numpy as np

from kasif import config, darkness, euroc, evaluation, icl, quality, scale, selector, tum
from kasif.chain import Chain, Clues, Placement
from kasif.engine import Engine, Floats, Floats32, Image, Window, scale_intrinsics
from kasif.graph import LOOP
from kasif.loop import Loops, Settings
from kasif.scale import Anchor, Scale

if TYPE_CHECKING:
    from kasif.mapping import Map, Space
    from kasif.submaps import Atlas
    from kasif.visual import DataRecorder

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
REFERENCE_VOXEL_M = 0.02  # gerçek yüzeyin haritası: haritanınkinden ince küp
SCAN_SHRINK = 4  # EuRoC: taramadan derinlik bu kat küçük karede
MIN_RATIO_PIXELS = 100  # pencere haritası: ölçek oranı için karede en az bu kadar gerçek derinlikli piksel
WRONG_LOOP_M, WRONG_LOOP_DEG = 0.3, 5.0  # döngünün ölçümü gerçekten bundan çok ayrılıyorsa yanlış döngü
LOOPS = {"dongusuz": Settings(search=False), "dongulu": Settings()}  # --dongu'nun değişkenleri
WATCHED = "dongulu"  # --gorsel bu değişkenin haritasını kaydeder (canlıdaki ayar)
COMPARE = {"dogrulamasiz": Settings(verify=False), "gncsiz": Settings(robust=False)}  # --karsilastir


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
            if (folder / "associations.txt").exists() and any(folder.glob("*.gt.freiburg")):  # ICL-NUIM
                found.append((f"{kind.name}/{folder.name.removesuffix('_frei_png')}", folder))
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
    make_engine: Callable[[str], Engine],
    root: Path,
    quick: bool = False,
    only: Sequence[str] = (),
    tof: bool = False,
    out: Path | None = None,
    anchor: bool = False,
    loops: dict[str, Settings] | None = None,
    progress: Callable[[dict[str, dict[str, Any]], dict[str, dict[str, float]]], None] | None = None,
    carry: bool = False,
    watch: DataRecorder | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, float]]]:
    """Seçilen dizilerde anahtar kareleri sırayla zincire ekler ve zinciri gerçek konuma göre ölçer (chain_score).
    tof: zincir ToF'la ölçeği düzeltir (kasif.scale; yalnız EuRoC'ta, dünyanın yukarısı bilindiği için); ölçüye son
    ölçek ve ölçüm sayısı eklenir. anchor: ToF'la ölçeğe ek olarak yükseklik çapası (scale.Anchor). out: verilirse
    zincirden harita da kurulur (kasif.mapping), gerçek yüzeyle karşılaştırılır (map_scores) ve iki ağ out'a yazılır
    (<dizi>_harita.ply gerçeğe oturtulmuş, <dizi>_gercek.ply). loops: döngü kapamanın değişkenleri (ad → ayarlar);
    her biri aynı zincirle kendi poz grafiğini (ve out verilince alt haritalı haritasını) kurar; ölçüleri
    ölçülerin "loops" alanında, değişkenin adıyla (loop_score, map_scores). progress: her dizi bitince o ana kadarki
    sonuçlarla çağrılır (ara kayıt). carry: zincir ölçeği çapalardan taşır (kasif.scale; simülasyonun ayarının
    gerçek veride sınanması); EuRoC'ta ToF taşınan ölçeği düzeltir. watch: haritalama sürecinin kaydı (kasif.visual;
    döngülü değişkenin haritası; out ve loops ister). Sonuç: dizi → ölçüler; ve dizi → bilgi (run'daki gibi)."""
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
            ground = euroc.Ground.load(folder) if gravity and (folder / euroc.SCAN).is_file() else None
            measure = Scale(carry=carry) if (tof and gravity) or carry else None
            up = np.array([0.0, 0.0, 1.0]) if gravity else None
            chain = Chain(engine, sequence.intrinsics, up, measure, Anchor() if anchor and measure else None)
            built = None
            closers = {k: Loops(engine, sequence.intrinsics, up, measure, v) for k, v in (loops or {}).items()}
            atlases: dict[str, Atlas] = {}
            if out is not None:
                from kasif import mapping, submaps  # Open3D: yalnız harita istenince

                built = mapping.Map()
                atlases = {k: submaps.Atlas() for k in closers}
            placements, truth, dark = [], [], 0
            moved = telemetry(sequence, [sequence.time(i) for i in keys])
            watched = watch if WATCHED in atlases else None
            if watched is not None:
                assert sequence.intrinsics is not None  # veri setlerinin hepsinde kamera bilinir
                full = _size(source, keys)
                watched.begin(
                    name, sequence.intrinsics, full, functools.partial(_depth, sequence, source, full, ground)
                )
            for i, shift in zip(keys, moved, strict=True):
                pose, image = source.pose(i), source.image(i)
                assert pose is not None  # anahtar kareler gerçek pozu bilinen karelerden
                if _brightness(image) < selector.DARK_MEAN:  # canlıda seçici karanlık kareyi almaz
                    dark += 1
                    continue
                seconds = sequence.time(i) - sequence.time(keys[0])
                altitude, below = heights(pose, seconds, ground) if gravity else (None, None)
                clues = Clues(pose[:3, :3], shift, altitude, below)
                placements.append(chain.add(i, image, clues))
                truth.append(pose)
                if built is not None:
                    built.add(placements[-1])
                for kind, closer in closers.items():
                    changed = closer.add(placements[-1], image, clues, seconds)
                    if kind in atlases:
                        if changed:
                            atlases[kind].move(closer.poses)
                        atlases[kind].add(placements[-1], closer.poses)
                if watched is not None:
                    atlas = atlases[WATCHED]
                    watched.frame(i, image, pose, closers[WATCHED], atlas.obstacles(), atlas.frames, chain.segments)
            scores[name] = chain_score(placements, truth, dark)
            if measure is not None:
                scores[name] |= {"tof_scale": measure.value, "tof_samples": measure.count}
            scores[name]["loops"] = {kind: loop_score(closer, placements, truth) for kind, closer in closers.items()}
            if built is not None and out is not None:
                surface = reference(sequence, source, keys, ground)
                space = truth_map(sequence, source, keys, ground, built.voxel)  # boş ve engel için haritanın küpüyle
                scores[name] |= map_scores(built, placements, truth, surface, out, name, space)
                for kind, atlas in atlases.items():
                    poses = closers[kind].poses
                    found = map_scores(atlas, placements, truth, surface, out, f"{name}_{kind}", space, poses)
                    scores[name]["loops"][kind] |= found
                if watched is not None:
                    watched.end([p.id for p in placements], truth, closers[WATCHED], atlases[WATCHED], surface)
            log.info("%s: %d anahtar kare, %d parça", name, len(keys), chain.segments)
            if progress is not None:
                progress(scores, info)
    finally:
        engine.close()
    return scores, info


def reference(
    sequence: tum.Sequence, source: quality.TumSource, keys: Sequence[int], ground: euroc.Ground | None = None
) -> Floats | None:
    """Gerçek yüzey: anahtar karelerin gerçek derinliği gerçek yerleriyle REFERENCE_VOXEL_M'lik haritaya işlenir;
    yüzeyin noktaları. Derinlik Kinect'ten (TUM), sentetik (ICL-NUIM) ya da EuRoC'ta odanın lazer taramasından
    (mapping.scan_depth; kare SCAN_SHRINK kat küçültülerek, piksele birkaç nokta düşsün). Derinlik yoksa None."""
    built = truth_map(sequence, source, keys, ground, REFERENCE_VOXEL_M)
    return None if built is None else built.points()


def truth_map(
    sequence: tum.Sequence,
    source: quality.TumSource,
    keys: Sequence[int],
    ground: euroc.Ground | None = None,
    voxel: float = REFERENCE_VOXEL_M,
) -> Map | None:
    """Gerçek derinlikle ve gerçek yerlerle kurulan harita (yüzeyi, boşu ve bilinmeyeniyle); derinlik yoksa None."""
    from kasif import mapping

    built = mapping.Map(voxel=voxel)
    full = _size(source, keys)
    for i in keys:
        measured = true_depth(sequence, source, i, full, ground)
        if measured is not None:  # yakınında derinlik ölçümü olmayan kare atlanır (TUM: DEPTH_MATCH_S)
            built.integrate(*measured, _pose(source, i))
    return built if built.frames else None


def window_maps(
    make_engine: Callable[[str], Engine],
    root: Path,
    sizes: Sequence[int] = SIZES,
    quick: bool = False,
    only: Sequence[str] = (),
    out: Path | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, float]]]:
    """Pencere boyunun haritaya etkisi, tek değişkenle (Hatırlatmalar: "pencere 3 yerine 6 olunca harita daha ayrıntılı
    mı?"). Yer gerçek: her anahtar karenin derinliği, kendisiyle biten n karelik pencereden (önceki n − 1 anahtar kare)
    Nested'le bulunur ve gerçek yeriyle haritaya işlenir. Nested'in genel ölçek hatası (canlıda ToF'un düzelttiği) her
    boyda ayrı ve gerçek derinlikle giderilir: kare başına gerçek/Nested oranlarının ortancalarının ortancası;
    pencereden pencereye ölçek oynaması kalır. Bütün boylarda aynı kareler işlenir (ilk max(sizes) − 1 anahtar kare
    yalnız pencereye girer; gerçek yüzey de işlenen karelerden). Ayrıca "dizi n0": gerçek derinlikle aynı küp boyunda
    kurulan harita (ulaşılabilecek en iyi).
    Gerçek derinliği olmayan dizi atlanır. Sonuç: "dizi nN" → harita ölçüleri (mapping.compare, kare sayısı, ölçek);
    ve dizi → bilgi. out verilirse ağlar oraya (<dizi>_nN.ply)."""
    from kasif import mapping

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
            ground = euroc.Ground.load(folder) if (folder / euroc.SCAN).is_file() else None
            full, used = _size(source, keys), keys[max(sizes) - 1 :]
            surface = reference(sequence, source, used, ground)
            if surface is None:
                log.info("%s: gerçek derinlik yok, atlandı", name)
                continue
            info[name] = _info(sequence, keys)
            maps: dict[int, mapping.Map] = {0: mapping.Map()}
            kept = set()  # gerçek derinliği olan kareler: her boyda yalnız onlar işlenir
            for i in used:
                measured = true_depth(sequence, source, i, full, ground)
                if measured is not None:
                    maps[0].integrate(*measured, _pose(source, i))
                    kept.add(i)
            factors = {0: 1.0}
            for size in sizes:
                frames, ratios = [], []
                for j in range(max(sizes) - 1, len(keys)):
                    if keys[j] not in kept:
                        continue
                    window = list(keys[j - size + 1 : j + 1])
                    result = engine.run(Window([source.image(i) for i in window], window, sequence.intrinsics))
                    depth, intrinsics = result.depth[-1], result.intrinsics[-1]
                    measured = true_depth(sequence, source, keys[j], full, ground, result.size)
                    if measured is not None:
                        valid = (measured[0] > 0) & (depth > 0)
                        if valid.sum() >= MIN_RATIO_PIXELS:
                            ratios.append(float(np.median(measured[0][valid] / depth[valid])))
                    frames.append((depth, intrinsics, _pose(source, keys[j])))
                factors[size] = float(np.median(ratios)) if ratios else 1.0
                maps[size] = mapping.Map()
                for depth, intrinsics, pose in frames:
                    maps[size].integrate(depth * np.float32(factors[size]), intrinsics, pose)
            for size, built in maps.items():
                label = f"{name} n{size}"
                scores[label] = mapping.compare(built.points(), surface) | {
                    "frames": built.frames,
                    "scale": factors[size],
                }
                if out is not None:
                    out.mkdir(parents=True, exist_ok=True)
                    mapping.save(built.mesh(), out / f"{name.replace('/', '_')}_n{size}.ply")
            log.info("%s: %d anahtar kare, boylar %s", name, len(used), list(sizes))
    finally:
        engine.close()
    return scores, info


def true_depth(
    sequence: tum.Sequence,
    source: quality.TumSource,
    index: int,
    full: tuple[int, int],
    ground: euroc.Ground | None = None,
    size: tuple[int, int] | None = None,
) -> tuple[Floats32, Floats] | None:
    """Karenin gerçek derinliği ve o boydaki kamerası: Kinect ya da sentetik derinlik; EuRoC'ta odanın taramasından
    (mapping.scan_depth). full: karenin kendi boyu (genişlik, yükseklik). size verilirse o boyda (en yakın piksel),
    yoksa kendi boyunda (EuRoC'ta SCAN_SHRINK kat küçük: piksele birkaç tarama noktası düşsün). Derinlik yoksa None."""
    from kasif import mapping

    intrinsics = sequence.intrinsics
    assert intrinsics is not None  # veri setlerinin hepsinde kamera bilinir
    if size is None:
        size = (full[0] // SCAN_SHRINK, full[1] // SCAN_SHRINK) if ground is not None else full
    camera = scale_intrinsics(intrinsics, full, size)
    if ground is not None:
        return mapping.scan_depth(ground.points, camera, _pose(source, index), size), camera
    depth = source.depth_image(index)
    if depth is None:
        return None
    if size != full:
        depth = np.asarray(cv2.resize(depth, size, interpolation=cv2.INTER_NEAREST), dtype=np.float32)
    return depth, camera


def _depth(
    sequence: tum.Sequence,
    source: quality.TumSource,
    full: tuple[int, int],
    ground: euroc.Ground | None,
    index: int,
    size: tuple[int, int],
) -> Floats32 | None:
    """Karenin gerçek derinliği size boyunda (görselleştirmenin gizleme sınaması); yoksa None."""
    measured = true_depth(sequence, source, index, full, ground, size)
    return None if measured is None else measured[0]


def _size(source: quality.TumSource, keys: Sequence[int]) -> tuple[int, int]:
    """Dizinin karelerinin boyu (genişlik, yükseklik)."""
    height, width = source.image(keys[0]).shape[:2]
    return width, height


def _pose(source: quality.TumSource, index: int) -> Floats:
    pose = source.pose(index)
    assert pose is not None  # anahtar kareler gerçek pozu bilinen karelerden
    return pose


def map_scores(
    built: Map | Atlas,
    placements: list[Placement],
    truth: list[Floats],
    surface: Floats | None,
    out: Path,
    name: str,
    space: Map | None = None,
    poses: dict[int, Floats] | None = None,
) -> dict[str, Any]:
    """Zincirden kurulan haritanın ölçüleri. Harita gerçeğe, haritaya giren karelerin yolu üzerinden oturtulur: katı
    (map_se3: Nested'in ölçek hatası da hataya girer) ve ölçekli (map_sim3: yalnız şekil). Gerçek yüzey yoksa yalnız
    haritanın büyüklüğü yazılır. Ağlar out'a: gerçeğe ölçekli oturtulmuş harita ve gerçek yüzey. space (gerçek
    derinlikle, haritanın küpüyle kurulmuş harita) verilirse boş alan (space_se3, space_sim3; mapping.compare_space) ve
    engel mesafesi (clear_se3, clear_sim3; mapping.compare_clearance) de ölçülür. poses: haritanın koordinatında
    karelerin yeri (alt haritalı haritada poz grafiğinin pozları); verilmezse köprülü yol (joined)."""
    from kasif import mapping

    if poses is None:
        mapped = [(p.joined, t) for p, t in zip(placements, truth, strict=True) if _mapped(p) and p.joined is not None]
    else:
        mapped = [(poses[p.id], t) for p, t in zip(placements, truth, strict=True) if _mapped(p) and p.id in poses]
    score: dict[str, Any] = {"map_frames": built.frames, "map_blocks": built.blocks}
    points = built.points()
    if surface is None or len(mapped) < MIN_SEGMENT:
        return score
    estimate = np.array([joined[:3, 3] for joined, _ in mapped])
    goal = np.array([t[:3, 3] for _, t in mapped])
    stem = name.replace("/", "_")
    out.mkdir(parents=True, exist_ok=True)
    for kind, with_scale in (("se3", False), ("sim3", True)):
        rotation, shift, factor = evaluation.umeyama(estimate, goal, with_scale)
        transform = np.eye(4)
        transform[:3, :3], transform[:3, 3] = factor * rotation, shift
        score[f"map_{kind}"] = mapping.compare(mapping.transformed(points, transform), surface)
        if space is not None:
            to_ours = np.linalg.inv(transform)
            queried: Space = built
            score[f"space_{kind}"] = mapping.compare_space(queried, space, to_ours)
            score[f"clear_{kind}"] = mapping.compare_clearance(built, space, to_ours)
        if with_scale:
            mapping.save(mapping.moved(built.mesh(), transform), out / f"{stem}_harita.ply")
    mapping.save_points(surface, out / f"{stem}_gercek.ply")
    return score


def loop_score(closer: Loops, placements: list[Placement], truth: list[Floats]) -> dict[str, Any]:
    """Döngü kapamanın ölçüleri. Yolun konum hatası (ATE, katı hizalama) aynı karelerde iki kez: döngüden önce (köprülü
    yol, joined) ve sonra (poz grafiği); ölçekli hizalamayla da; kameraların yön hatasının ortancası (aynı hizalamayla:
    ATE yalnız yeri ölçer, yön hatası haritanın duvarlarını kaydırır). Döngüler: grafikte kalan ve GNC'nin attığı;
    kalanlardan ölçümü gerçekten WRONG_LOOP_M ya da WRONG_LOOP_DEG'den çok ayrılanlar (yanlış döngü); ölçümün
    gerçekten farkının ortancası ve döngü döngü listesi (m, °). Adayların doğrulama hükümleri ve doğrulamanın toplam
    süresi."""
    true = {p.id: t for p, t in zip(placements, truth, strict=True)}
    joined = {p.id: p.joined for p in placements if p.joined is not None}
    poses = closer.poses
    ids = [i for i in poses if i in true and i in joined]
    nan = math.nan
    score: dict[str, Any] = {"nodes": float(len(ids)), "ate_before_m": nan, "ate_after_m": nan}
    score |= {"ate_before_scaled_m": nan, "ate_after_scaled_m": nan, "turn_before_deg": nan, "turn_after_deg": nan}
    if len(ids) >= MIN_SEGMENT:
        goal = np.stack([true[i][:3, 3] for i in ids])
        for when, found in (("before", joined), ("after", poses)):
            estimate = np.stack([found[i][:3, 3] for i in ids])
            score[f"ate_{when}_m"] = _rms(list(evaluation.trajectory_errors(estimate, goal, False)[0]))
            score[f"ate_{when}_scaled_m"] = _rms(list(evaluation.trajectory_errors(estimate, goal, True)[0]))
            rotation, _, _ = evaluation.umeyama(estimate, goal, False)  # yerlerle hizalama: yön hatası da onunla
            turns = [evaluation.angle((rotation @ found[i][:3, :3]).T @ true[i][:3, :3]) for i in ids]
            score[f"turn_{when}_deg"] = _median(turns)
    edges = [e for e in closer.graph.edges if e.kind == LOOP]
    kept = [e for e in edges if e.weight > 0]
    errors = []
    for edge in kept:
        real = np.linalg.inv(true[edge.a]) @ true[edge.b]
        errors.append(
            (
                float(np.linalg.norm(edge.measured[:3, 3] - real[:3, 3])),
                evaluation.angle(edge.measured[:3, :3].T @ real[:3, :3]),
            )
        )
    verdicts: dict[str, int] = defaultdict(int)
    for event in closer.events:
        verdicts[event.verdict] += 1
    score |= {
        "loops": float(len(kept)),
        "rejected": float(len(edges) - len(kept)),
        "wrong": float(sum(m > WRONG_LOOP_M or d > WRONG_LOOP_DEG for m, d in errors)),
        "loop_error_m": _median([m for m, _ in errors]),
        "loop_error_deg": _median([d for _, d in errors]),
        "loop_errors": [[round(m, 3), round(d, 2)] for m, d in errors],  # her döngünün ölçümünün gerçekten farkı
        "verdicts": dict(verdicts),
        "verify_s": float(sum(e.seconds for e in closer.events)),
    }
    return score


def _mapped(placement: Placement) -> bool:
    """Kare haritaya girdi mi (mapping.Map.add'in kuralı): şüpheli değil, köprülü ve derinliği var (parçanın ilk
    karesi de çapa olduğu pencereden girer)."""
    return placement.verdict != "şüpheli" and placement.joined is not None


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


def heights(pose: Floats, seconds: float, ground: euroc.Ground | None = None) -> tuple[float, float | None]:
    """Gerçek pozdan barometre ve ToF (dünyanın z'si yukarı): barometre BARO_DRIFT kadar kayar. ToF algılayıcıdan
    (kameranın TOF_OFFSET_M altı) altındaki ilk yüzeye: yüzey taramadan (ground; eşyanın üstünde eşya), tarama yoksa
    zemin z = 0'da düz sayılır; altında yüzey yoksa ya da menzil dışındaysa None. İkisi de HEIGHT_STEP adımına
    yuvarlanır. seconds: dizinin başından beri."""
    z = float(pose[2, 3])
    surface = 0.0 if ground is None else ground.below(pose[:3, 3])
    tof = None if surface is None else z - scale.TOF_OFFSET_M - surface
    return _step(z + BARO_DRIFT * seconds), None if tof is None or tof > scale.TOF_RANGE_M else _step(tof)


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


MAP_COLUMNS = (
    ("accuracy_m", "doğruluk cm", "{:.1f}", 100.0),
    ("accuracy_median_m", "ortanca cm", "{:.1f}", 100.0),
    ("completion_m", "tamlık cm", "{:.1f}", 100.0),
    ("precision", "kesinlik %", "{:.0f}", 100.0),
    ("recall", "tamlık %", "{:.0f}", 100.0),
    ("f", "F %", "{:.0f}", 100.0),
)


LOOP_COLUMNS = (
    ("nodes", "düğüm", "{:.0f}", 1.0),
    ("ate_before_m", "önce cm", "{:.1f}", 100.0),
    ("ate_after_m", "sonra cm", "{:.1f}", 100.0),
    ("ate_after_scaled_m", "ölçekli cm", "{:.1f}", 100.0),
    ("turn_before_deg", "yön önce °", "{:.2f}", 1.0),
    ("turn_after_deg", "yön sonra °", "{:.2f}", 1.0),
    ("loops", "döngü", "{:.0f}", 1.0),
    ("rejected", "atılan", "{:.0f}", 1.0),
    ("wrong", "yanlış", "{:.0f}", 1.0),
    ("loop_error_m", "döngü cm", "{:.1f}", 100.0),
    ("verify_s", "doğrulama s", "{:.0f}", 1.0),
)


def loop_table(scores: dict[str, dict[str, Any]]) -> str:
    """Ekrana basılan döngü tablosu: dizi ve değişken başına bir satır."""
    rows = {f"{name} {kind}": score for name, s in scores.items() for kind, score in s.get("loops", {}).items()}
    width = max([24, *(len(name) + 1 for name in rows)])
    lines = ["dizi".ljust(width) + "".join(c[1].rjust(12) for c in LOOP_COLUMNS)]
    for name, measured in rows.items():
        cells = []
        for key, _, form, factor in LOOP_COLUMNS:
            value = measured[key] * factor
            cells.append(("—" if math.isnan(value) else form.format(value)).rjust(12))
        lines.append(name.ljust(width) + "".join(cells))
    return "\n".join(lines)


def map_table(scores: dict[str, dict[str, Any]]) -> str:
    """Ekrana basılan harita tablosu. Zincirin ölçülerinde her dizi katı (se3) ve ölçekli (sim3) oturtmayla; pencere
    haritasının ölçülerinde ("dizi nN" → ölçüler) satır başına bir boy."""
    rows: dict[str, dict[str, float]] = {}
    for name, score in scores.items():
        if "accuracy_m" in score:
            rows[name] = score
        for label, found in [(name, score)] + [(f"{name} {k}", v) for k, v in score.get("loops", {}).items()]:
            for kind in ("se3", "sim3"):
                if f"map_{kind}" in found:
                    rows[f"{label} {kind}"] = found[f"map_{kind}"]
    width = max([24, *(len(name) + 1 for name in rows)])
    lines = ["dizi".ljust(width) + "".join(c[1].rjust(13) for c in MAP_COLUMNS)]
    for name, measured in rows.items():
        cells = []
        for key, _, form, factor in MAP_COLUMNS:
            value = measured[key] * factor
            cells.append(("—" if math.isnan(value) else form.format(value)).rjust(13))
        lines.append(name.ljust(width) + "".join(cells))
    return "\n".join(lines)


def _load(folder: Path) -> tuple[tum.Sequence, quality.TumSource, list[int]]:
    """Dizi (bozulması giderilmiş), kaynağı ve anahtar kareleri (gerçek pozdan, kalite testinin kuralıyla)."""
    if (folder / "mav0").is_dir():
        sequence = euroc.load(folder)
    elif (folder / "associations.txt").exists():
        sequence = icl.load(folder)
    else:
        sequence = tum.load(folder, undistort=True)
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
    parser.add_argument("--olcek", action="store_true", help="zincirde ToF'la ölçek düzeltmesi (yalnız EuRoC)")
    parser.add_argument("--capa", action="store_true", help="--olcek'e ek olarak yükseklik çapası")
    parser.add_argument("--tasima", action="store_true", help="zincirde ölçeği çapalardan taşı (simülasyonun ayarı)")
    parser.add_argument("--dongu", action="store_true", help="--zincir'e ek olarak döngü kapama: döngüsüz ve döngülü")
    parser.add_argument("--karsilastir", action="store_true", help="--dongu'ya ek olarak doğrulamasız ve GNC'siz")
    parser.add_argument(
        "--gorsel",
        action="store_true",
        help="--zincir'de haritalama sürecini kaydet ve çiz (--dongu ve --harita'yı da açar; kasif.visual)",
    )
    parser.add_argument(
        "--harita",
        action="store_true",
        help="harita kur, gerçek yüzeyle karşılaştır: --zincir ile zincirden; yalnız --harita'yla gerçek yerden ve "
        "--boy'daki pencere boylarıyla",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    paths = config.load()
    data = paths.recordings.parent

    def make_engine(precision: str) -> Engine:
        from kasif.nested import NestedEngine  # ağır içe aktarma (torch): yalnız gerçek ölçümde

        return NestedEngine(paths.models, precision)

    out = data / "veri_testi" / datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.gorsel:
        args.dongu = args.harita = True
    if args.zincir:
        from kasif import visual

        watch = visual.DataRecorder(out / "gorsel") if args.gorsel else None
        maps = out if args.harita else None
        variants = (LOOPS | (COMPARE if args.karsilastir else {})) if args.dongu else None

        def write(scores: dict[str, dict[str, Any]], info: dict[str, dict[str, float]]) -> None:
            out.mkdir(parents=True, exist_ok=True)
            content = {"sequences": info, "chains": scores}
            (out / "zincir.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")

        scores, info = chains(
            make_engine,
            data / "veri_setleri",
            args.hizli,
            args.dizi,
            args.olcek,
            maps,
            args.capa,
            variants,
            write,
            carry=args.tasima,
            watch=watch,
        )
        write(scores, info)
        if watch is not None:
            for folder in sorted(p for p in watch.folder.iterdir() if (p / "son.npz").exists()):
                print(f"{visual.render_data(folder, folder / 'kareler', folder.name)} kare: {folder / 'kareler'}")
        print(chain_table(scores))
        if args.dongu:
            print("\n" + loop_table(scores))
        if args.harita:
            print("\n" + map_table(scores))
        print(f"\nsonuç: {out / 'zincir.json'}")
        return 0
    if args.harita:
        scores, info = window_maps(make_engine, data / "veri_setleri", args.boy, args.hizli, args.dizi, out)
        out.mkdir(parents=True, exist_ok=True)
        content = {"sequences": info, "maps": scores}
        (out / "harita.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
        print(map_table(scores))
        print(f"\nsonuç: {out / 'harita.json'}")
        return 0
    results, info = run(make_engine, data / "veri_setleri", args.boy, args.hizli, args.dizi, args.karart, args.kat)
    out.mkdir(parents=True, exist_ok=True)
    content = {"sequences": info, "results": quality.report(results)}
    (out / "sonuc.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(quality.table(results))
    print(f"\nsonuç: {out / 'sonuc.json'}")
    return 0
