"""Faz 2'nin kalite testi (docs/bilesenler/KALITE_TESTI.md; karar 0011).

Pencere boyunun, duyarlığın, anahtar kare adımının, kare seçicinin (yalnız yavaş dönüşte kare) ve kamera bilgisinin
Nested'in doğruluğunu nasıl değiştirdiğini ölçer; "ikiz" bulgusunu sınar (bulanık kare, penceresinde aynı yere bakan
bir kare varsa zararsız mı?). Motor arayüzünü kullanır: gerçek Nested'le ölçer, sahte motorla test edilir.

Veri:
- TUM RGB-D fr1/desk ve fr1/360: gerçek konum ve derinlik ölçülmüş; doğruluk doğrudan ölçülür.
- 31 Ekim uçuşunun anahtar kareleri (oda taraması denemesinin önbelleği): gerçek konum yok; tutarlılık ölçülür: yön
  gimbalin açısıyla, dikey hareket barometrik yükseklikle, ortak kareler komşu pencereyle.

Kullanım (2.0 klasöründe): .venv/Scripts/python scripts/kalite_testi.py [--hizli] [--fp32]"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from kasif import calibration, config, evaluation, recording, tum
from kasif.engine import Engine, Floats, Floats32, Image, Result, Window, scale_intrinsics

log = logging.getLogger(__name__)

SIZES = (3, 4, 6, 8)  # denenen pencere boyları
SHARED = 2  # komşu pencereler 2 kare paylaşır (karar 0011)
STEP_DEG, MOVE_M = 15.0, 0.3  # anahtar kare: bakış 15° döndüğünde ya da kamera 0,3 m gittiğinde
STEPS = (25.0, 40.0)  # fr1/360'ta ayrıca denenen bakış adımları
BLUR_DEG_S = 30.0  # bundan hızlı dönerken çekilen kare bulanık sayılır (karar 0011'in eşiği)
TWIN_DEG = 20.0  # penceresinde bakışı bundan yakın bir kare olan kare "ikizli" sayılır
SPEED_SPAN_S = 0.05  # dönüş hızı, karenin bu kadar öncesiyle sonrası arasındaki açıdan
HEIGHT_SPAN_MS = 500.0  # telemetrideki yükseklik, karenin ±0,5 s çevresinin ortalaması (0,1 m adımı yumuşatır)
TUM_SEQUENCES = {"masa": "rgbd_dataset_freiburg1_desk", "360": "rgbd_dataset_freiburg1_360"}
FLIGHT = "20261031_000429_514"  # oda taraması denemesinin uçuşu
CACHE = Path("nested_deneme/1031_oda/onbellek.npz")  # kayıtlar klasörünün üstüne göre
MINI3 = ("mini3-01", (1280, 720))  # uçuşun drone'u ve kayıttaki görüntü boyu: kalibrasyon dosyası bunlarla bulunur.
# 31 Ekim kaydında drone adı yok (eski köprü); drone aynı.
QUICK_LIMIT = 4  # --hizli: her yapılandırmada en çok bu kadar pencere


class Source(Protocol):
    """Kalite testinin karesi ve gerçek değeri. Bilinmeyen değer None."""

    def __len__(self) -> int: ...

    def image(self, index: int) -> Image: ...

    def pose(self, index: int) -> Floats | None:
        """Gerçek poz (kameradan dünyaya)."""
        ...

    def depth_image(self, index: int) -> Floats32 | None:
        """Ölçülmüş derinlik, metre."""
        ...

    def attitude(self, index: int) -> Floats | None:
        """Telemetriden kameranın yönü (3 × 3, kameradan KDA'ya)."""
        ...

    def height(self, index: int) -> float | None:
        """Telemetriden yükseklik, m."""
        ...

    def speed(self, index: int) -> float | None:
        """Bakışın dönüş hızı, °/s."""
        ...


@dataclass(frozen=True)
class TumSource:
    """TUM dizisini Source olarak sunar."""

    sequence: tum.Sequence

    def __len__(self) -> int:
        return len(self.sequence.rgb)

    def image(self, index: int) -> Image:
        return self.sequence.image(index)

    def pose(self, index: int) -> Floats | None:
        return self.sequence.pose(index)

    def depth_image(self, index: int) -> Floats32 | None:
        return self.sequence.depth_image(index)

    def attitude(self, index: int) -> Floats | None:
        return None

    def height(self, index: int) -> float | None:
        return None

    def speed(self, index: int) -> float | None:
        t = self.sequence.time(index)
        before = tum.pose_at(self.sequence.truth, t - SPEED_SPAN_S)
        after = tum.pose_at(self.sequence.truth, t + SPEED_SPAN_S)
        if before is None or after is None:
            return None
        return evaluation.look_angle(before, after) / (2 * SPEED_SPAN_S)


@dataclass(frozen=True)
class FlightSource:
    """Bir uçuşun anahtar kareleri ve her karenin anındaki telemetri değerleri."""

    images: Sequence[Image]
    attitudes: list[Floats | None]
    heights: list[float | None]
    speeds: list[float | None]

    def __len__(self) -> int:
        return len(self.images)

    def image(self, index: int) -> Image:
        return self.images[index]

    def pose(self, index: int) -> Floats | None:
        return None

    def depth_image(self, index: int) -> Floats32 | None:
        return None

    def attitude(self, index: int) -> Floats | None:
        return self.attitudes[index]

    def height(self, index: int) -> float | None:
        return self.heights[index]

    def speed(self, index: int) -> float | None:
        return self.speeds[index]


def flight_source(images: Sequence[Image], times: Sequence[float], session: recording.Recording) -> FlightSource:
    """Anahtar karelerin anlarından (telemetri saati, ms) yön, yükseklik ve dönüş hızı. Gimbal yaw'ı açılarak (360°
    atlamaları giderilerek) kestirilir."""
    samples = sorted((s for s in session.telemetry if s.gimbal is not None), key=lambda s: s.t)
    t = np.array([s.t for s in samples])
    pitch = np.array([s.gimbal[1] for s in samples if s.gimbal is not None])
    yaw = np.degrees(np.unwrap(np.radians([s.gimbal[2] for s in samples if s.gimbal is not None])))
    altitudes = [(s.t, _number(s.raw.get("alt"))) for s in session.telemetry]
    alt_t = np.array([a for a, b in altitudes if b is not None])
    alt_v = np.array([b for _, b in altitudes if b is not None])

    def look(moment: float) -> Floats:
        return evaluation.camera_rotation(float(np.interp(moment, t, pitch)), float(np.interp(moment, t, yaw)))

    attitudes: list[Floats | None] = []
    heights: list[float | None] = []
    speeds: list[float | None] = []
    span = SPEED_SPAN_S * 1000
    for moment in times:
        inside = len(t) > 0 and t[0] <= moment <= t[-1]
        attitudes.append(look(moment) if inside else None)
        speeds.append(
            evaluation.angle(look(moment - span).T @ look(moment + span)) / (2 * SPEED_SPAN_S) if inside else None
        )
        near = np.abs(alt_t - moment) <= HEIGHT_SPAN_MS if len(alt_t) else np.zeros(0, bool)
        heights.append(float(alt_v[near].mean()) if near.any() else None)
    return FlightSource(images, attitudes, heights, speeds)


@dataclass(frozen=True)
class Score:
    """Bir pencerenin ölçüleri. Uygulanamayan ölçü nan."""

    ids: list[int]
    seconds: float
    peak_gb: float
    scale: float  # motorun metrik ölçek çarpanı
    position_m: float = math.nan  # gerçeğe göre: karelerin ilk kareye göre yer hatası, ortalama
    rotation_deg: float = math.nan  # gerçeğe göre: yön hatası, ortalama
    step_m: float = math.nan  # gerçeğe göre: ardışık iki kare arasındaki hareketin yer hatası, ortalama
    step_deg: float = math.nan  # ... ve yön hatası
    best_scale: float = math.nan  # yer değişimlerini gerçeğe oturtan ölçek; 1 = motorun ölçeği doğru
    depth_rel: float = math.nan  # göreli mutlak derinlik hatası, karelerin ortalaması
    depth_ratio: float = math.nan  # ortanca derinlik oranı (kestirim / ölçüm)
    depth_shape: float = math.nan  # oran düzeltildikten sonraki göreli derinlik hatası
    thickness_m: float = math.nan  # duvar kalınlığı: kareler aynı yüzeyi ne kadar ayrı yere koyuyor (gerçeksiz)
    focal_px: float = math.nan  # kullanılan odak uzaklığı (işlenen boyda, piksel): Nested'in bulduğu ya da verilen
    gimbal_deg: float = math.nan  # telemetriye göre: ortak dönmeyle hizalandıktan sonra kalan yön farkı, ortalama
    vertical_m: float = math.nan  # dikey hareketin barometrik yükseklikten farkı, ortalama
    consistency_m: float = math.nan  # önceki pencereyle ortak iki karenin göreli poz farkı: yer
    consistency_deg: float = math.nan  # ... ve yön
    frames: list[dict[str, float]] = field(default_factory=list)  # kare başına: hız, en yakın bakış, hata


def evaluate(
    engine: Engine,
    source: Source,
    keyframes: list[int],
    size: int,
    shared: int = SHARED,
    intrinsics: Floats | None = None,
    limit: int | None = None,
) -> list[Score]:
    """Anahtar kareleri size boyunda, shared kare paylaşan pencerelerle motordan geçirir ve her pencereyi ölçer."""
    scores: list[Score] = []
    previous: Result | None = None
    for positions in evaluation.windows(len(keyframes), size, shared)[:limit]:
        ids = [keyframes[p] for p in positions]
        result = engine.run(Window([source.image(i) for i in ids], ids, intrinsics))
        scores.append(score(source, result, previous))
        previous = result
    return scores


def score(source: Source, result: Result, previous: Result | None) -> Score:
    """Bir pencerenin ölçüleri: gerçek değer varsa doğruluk, telemetri varsa tutarlılık, ikisinde de ortak kareler."""
    ids, n = result.ids, len(result.ids)
    values: dict[str, float] = {}
    frames: list[dict[str, float]] = []
    for k, i in enumerate(ids):
        others = [evaluation.look_angle(result.poses[k], result.poses[j]) for j in range(n) if j != k]
        speed = source.speed(i)
        nearest = min(others, default=math.nan)
        frames.append({"id": i, "speed": math.nan if speed is None else speed, "nearest": nearest})
    truth = [source.pose(i) for i in ids]
    if all(p is not None for p in truth):
        true = np.stack([p for p in truth if p is not None])
        position, rotation = evaluation.relative_errors(result.poses, true)
        steps_m, steps_deg = evaluation.step_errors(result.poses, true)
        values |= {
            "position_m": float(position[1:].mean()),
            "rotation_deg": float(rotation[1:].mean()),
            "step_m": float(steps_m.mean()),
            "step_deg": float(steps_deg.mean()),
            "best_scale": evaluation.best_scale(result.poses, true),
        }
        for k in range(n):
            frames[k] |= {"position": float(position[k]), "rotation": float(rotation[k])}
        depth = [_depth(result.depth[k], source.depth_image(i)) for k, i in enumerate(ids)]
        depth = [d for d in depth if not math.isnan(d[0])]
        if depth:
            values |= {name: float(np.mean([d[j] for d in depth])) for j, name in enumerate(_DEPTH)}
    attitudes = [source.attitude(i) for i in ids]
    if all(a is not None for a in attitudes):
        references = [a for a in attitudes if a is not None]
        align, residuals = evaluation.align_rotations(list(result.poses[:, :3, :3]), references)
        values["gimbal_deg"] = float(residuals.mean())
        for k in range(n):
            frames[k]["gimbal"] = float(residuals[k])
        heights = [source.height(i) for i in ids]
        if all(h is not None for h in heights):
            up = -(result.poses[:, :3, 3] @ align.T)[:, 2]  # KDA'da aşağı artı; yukarı = −z
            measured = np.array([h for h in heights if h is not None])
            values["vertical_m"] = float(np.abs((up - up[0]) - (measured - measured[0]))[1:].mean())
    if previous is not None:
        values["consistency_m"], values["consistency_deg"] = evaluation.shared_consistency(
            previous.poses, previous.ids, result.poses, result.ids
        )
    values["thickness_m"] = evaluation.thickness(result.depth, result.intrinsics, result.poses)
    values["focal_px"] = float(result.intrinsics[:, 0, 0].mean())
    return Score(ids, result.seconds, result.peak_gb, result.scale, frames=frames, **values)


_DEPTH = ("depth_rel", "depth_ratio", "depth_shape")


def _depth(predicted: Floats32, measured: Floats32 | None) -> tuple[float, float, float]:
    return (math.nan, math.nan, math.nan) if measured is None else evaluation.depth_errors(predicted, measured)


SUMMED = (
    "position_m",
    "rotation_deg",
    "step_m",
    "step_deg",
    "best_scale",
    "depth_rel",
    "depth_ratio",
    "depth_shape",
    "thickness_m",
    "focal_px",
    "gimbal_deg",
    "vertical_m",
    "consistency_m",
    "consistency_deg",
    "scale",
)


def summarize(scores: list[Score]) -> dict[str, float]:
    """Pencerelerin ortancaları; süre için ayrıca p95 ve en çok bellek."""
    out: dict[str, float] = {"windows": float(len(scores))}
    for name in SUMMED:
        values = [getattr(s, name) for s in scores if not math.isnan(getattr(s, name))]
        out[name] = float(np.median(values)) if values else math.nan
    seconds = [s.seconds for s in scores]
    out["seconds_p95"] = float(np.percentile(seconds, 95)) if seconds else math.nan
    out["peak_gb"] = max((s.peak_gb for s in scores), default=math.nan)
    return out


def twins(scores: list[Score], blur: float = BLUR_DEG_S, twin: float = TWIN_DEG) -> dict[str, dict[str, float]]:
    """İkiz bulgusu: karelerin (pencerenin ilk karesi dışında) hatası, üç grupta: net, bulanık ve ikizli (penceresinde
    bakışı twin dereceden yakın bir kare var), bulanık ve tek. Hata ölçüsü gerçek varsa yer ve yön hatası, yoksa gimbale
    göre kalan yön farkı. Bir kare birden çok pencerede sayılabilir."""
    groups: dict[str, list[dict[str, float]]] = {"net": [], "bulanık, ikizli": [], "bulanık, tek": []}
    for s in scores:
        for frame in s.frames[1:]:
            speed = frame["speed"]
            if math.isnan(speed):
                continue
            name = "net" if speed < blur else "bulanık, ikizli" if frame["nearest"] < twin else "bulanık, tek"
            groups[name].append(frame)
    out: dict[str, dict[str, float]] = {}
    for name, frames in groups.items():
        row = {"count": float(len(frames))}
        for key in ("position", "rotation", "gimbal"):
            values = [f[key] for f in frames if key in f]
            row[key] = float(np.median(values)) if values else math.nan
        out[name] = row
    return out


def report(results: dict[str, list[Score]]) -> dict[str, Any]:
    """JSON'a yazılacak sonuç: her yapılandırmanın özeti, ikiz grupları ve pencereleri."""
    return {
        name: {"summary": summarize(scores), "twins": twins(scores), "scores": [asdict(s) for s in scores]}
        for name, scores in results.items()
    }


def table(results: dict[str, list[Score]]) -> str:
    """Ekrana basılan özet tablo."""
    columns = (
        ("windows", "pencere", "{:.0f}"),
        ("position_m", "yer cm", "{:.1f}", 100),
        ("rotation_deg", "yön °", "{:.2f}"),
        ("step_m", "adım cm", "{:.1f}", 100),
        ("step_deg", "adım °", "{:.2f}"),
        ("best_scale", "ölçek", "{:.3f}"),
        ("depth_rel", "derinlik", "{:.3f}"),
        ("depth_shape", "şekil", "{:.3f}"),
        ("thickness_m", "kalın cm", "{:.1f}", 100),
        ("gimbal_deg", "gimbal °", "{:.2f}"),
        ("vertical_m", "dikey cm", "{:.1f}", 100),
        ("consistency_m", "ortak cm", "{:.1f}", 100),
        ("consistency_deg", "ortak °", "{:.2f}"),
        ("focal_px", "odak px", "{:.0f}"),
        ("seconds_p95", "süre p95", "{:.2f}"),
        ("peak_gb", "GB", "{:.2f}"),
    )
    width = max([20, *(len(name) + 1 for name in results)])  # veri testinin dizi adları uzun
    lines = ["yapılandırma".ljust(width) + "".join(c[1].rjust(10) for c in columns)]
    for name, scores in results.items():
        summary = summarize(scores)
        cells = []
        for column in columns:
            value = summary[column[0]] * (column[3] if len(column) > 3 else 1)
            cells.append(("—" if math.isnan(value) else column[2].format(value)).rjust(10))
        lines.append(name.ljust(width) + "".join(cells))
    return "\n".join(lines)


def run_all(
    make_engine: Callable[[str], Engine], data: Path, quick: bool = False, fp32: bool = False
) -> dict[str, list[Score]]:
    """Bütün yapılandırmalar: TUM'da pencere boyları, kamera bilgisi, kare seçici ("yavaş": yalnız bakış 30°/s'den
    yavaş dönerken çekilmiş kareler; sürekli yavaş dönüşün taklidi), bakış adımları; uçuşta pencere boyları ve Mini 3'ün
    kalibrasyonuyla 3 kare; istenirse fp32 karşılaştırması. make_engine(duyarlık) motoru kurar."""
    limit = QUICK_LIMIT if quick else None
    results: dict[str, list[Score]] = {}
    engine = make_engine("bf16")
    sources: dict[str, tuple[TumSource, list[int]]] = {}
    for short, folder in TUM_SEQUENCES.items():
        path = data / "veri_setleri" / "tum" / folder
        if not path.exists():
            log.warning("TUM dizisi yok, atlandı: %s", path)
            continue
        source = TumSource(tum.load(path))
        poses = [source.pose(i) for i in range(len(source))]
        keys = evaluation.select_keyframes(poses, STEP_DEG, MOVE_M)
        sources[short] = (source, keys)
        log.info("%s: %d kare, %d anahtar kare", short, len(source), len(keys))
        for size in SIZES:
            results[f"{short} n{size}"] = evaluate(engine, source, keys, size, limit=limit)
        camera = source.sequence.intrinsics
        results[f"{short} n6 kamera"] = evaluate(engine, source, keys, 6, intrinsics=camera, limit=limit)
        calm = [p if (v := source.speed(i)) is not None and v < BLUR_DEG_S else None for i, p in enumerate(poses)]
        slow = evaluation.select_keyframes(calm, STEP_DEG, MOVE_M)
        log.info("%s: yavaş dönüşte %d anahtar kare", short, len(slow))
        results[f"{short} n4 yavaş"] = evaluate(engine, source, slow, 4, limit=limit)
        if short == "360":
            for step in STEPS:
                spaced = evaluation.select_keyframes(poses, step, MOVE_M)
                results[f"{short} n6 adım{step:.0f}"] = evaluate(engine, source, spaced, 6, limit=limit)
    cache = data / CACHE
    session = data / "kayitlar" / FLIGHT
    if cache.exists() and session.exists():
        stored = np.load(cache)
        flight = flight_source(list(stored["rgb"]), [float(t) for t in stored["meta"][:, 1]], recording.load(session))
        keys = list(range(len(flight)))
        for size in SIZES:
            results[f"uçuş n{size}"] = evaluate(engine, flight, keys, size, limit=limit)
        found = calibration.find(*MINI3)
        if found is not None:  # önbellekteki kareler küçültülmüş: kamera onların boyuna çevrilir
            height, width = flight.image(0).shape[:2]
            camera = scale_intrinsics(calibration.load(found)[0], MINI3[1], (width, height))
            results["uçuş n3 kamera"] = evaluate(engine, flight, keys, 3, intrinsics=camera, limit=limit)
    else:
        log.warning("uçuşun önbelleği ya da kaydı yok, atlandı: %s", cache)
    engine.close()
    if fp32 and "masa" in sources:
        engine = make_engine("fp32")
        source, keys = sources["masa"]
        for size in (3, 4):
            results[f"masa n{size} fp32"] = evaluate(engine, source, keys, size, limit=limit or 12)
        engine.close()
    return results


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Faz 2'nin kalite testi: pencere boyu, duyarlık, adım, kamera bilgisi")
    parser.add_argument("--hizli", action="store_true", help=f"her yapılandırmada en çok {QUICK_LIMIT} pencere")
    parser.add_argument("--fp32", action="store_true", help="fp32 karşılaştırması (yavaş: ağırlık kartı taşırır)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    paths = config.load()
    data = paths.recordings.parent
    out = data / "kalite_testi" / datetime.now().strftime("%Y%m%d_%H%M%S")

    def make_engine(precision: str) -> Engine:
        from kasif.nested import NestedEngine  # ağır içe aktarma (torch): yalnız gerçek ölçümde

        return NestedEngine(paths.models, precision)

    results = run_all(make_engine, data, quick=args.hizli, fp32=args.fp32)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sonuc.json").write_text(json.dumps(report(results), ensure_ascii=False, indent=1), encoding="utf-8")
    print(table(results))
    print(f"\nsonuç: {out / 'sonuc.json'}")
    return 0


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        return None
    return float(value)
