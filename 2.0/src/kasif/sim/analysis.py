"""Hatanın analizi (Faz 7d; docs/bilesenler/SIMULASYON.md, "Hatanın analizi").

Simülasyonda gerçek bilinir. Koşunun sonunda her anahtar kare için istasyonun kestirdiği gerçekle karşılaştırılır ve o
anın koşulları yanına yazılır: dronun hızı, kameranın dönüşü ve eğimi, görülen yüzeyin uzaklığı, en yakın yüzey,
zincirin kareyi bağladığı çapadan beri yer ve yön değişimi. Kayıt koşunun klasöründe kalır (kareler.csv); birden çok
koşunun kaydı birlikte incelenir: hata hangi koşulla artıyor, hangisiyle azalıyor. Oranlar yalnız fikir verir;
kayıtlar tutulur ve analiz edilir (AGENTS, "Simülasyon").

Benzetme: uçağın kara kutusu ve kazadan sonraki inceleme. Her anahtar kare bir satır: o anın koşulları ve hatası.
İnceleme satırları bir koşula göre sıralayıp dört dilime böler ve hatanın hangi dilimde büyüdüğüne bakar."""

from __future__ import annotations

import csv
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from itertools import pairwise
from pathlib import Path

import numpy as np
import numpy.typing as npt
from scipy import stats

from kasif.chain import Placement
from kasif.engine import Floats, Floats32, processed_size, scale_intrinsics
from kasif.evaluation import angle, depth_errors
from kasif.mapping import MAX_DEPTH_M
from kasif.sim.scene import View

STREAM = (1280, 720)  # sanal köprünün yayın boyu
NEAR_M = 0.2  # derinliğin hatasında bundan yakın yüzey sayılmaz
DISTANCES_M = (0.5, 1.0, 2.0, 3.0, 4.0, MAX_DEPTH_M)  # derinliğin hatasının uzaklık dilimleri (harita 6 m'ye kadar)
MIN_PIXELS = 200  # bir uzaklık diliminde en az bu kadar piksel yoksa hata nan
PARTS = 4  # inceleme her koşulu bu kadar eşit sayılı dilime böler
MIN_PAIRS = 8  # sıra ilişkisi en az bu kadar kareyle hesaplanır
SKIPPED = "atlandı"  # köprü karesi: zincire girmedi, adımı yok
INTEGERS, TEXTS = ("id", "segment"), ("verdict",)  # kareler.csv'nin sayı olmayan ve tam sayı sütunları


@dataclass(frozen=True)
class Sample:
    """Bir anahtar kare: koşullar gerçekten, hatalar istasyonun kestirdiğinin gerçekten farkı; bilinmeyen nan."""

    id: int  # karenin paket numarası
    t_s: float  # ilk anahtar kareden beri, s
    segment: int  # zincirin parçası
    verdict: str  # zincirin hükmü
    speed_mps: float  # dronun hızı
    turn_dps: float  # kameranın dönüş hızı (yön ve gimbal birlikte)
    pitch_deg: float  # kameranın eğimi (+: yukarı)
    depth_m: float  # görülen yüzeyin uzaklığı: gerçek derinliğin ortancası
    near_m: float  # en yakın yüzey, her yönde
    step_m: float  # zincirin bu kareyi bağladığı en yeni çapadan beri gerçek yer değişimi
    step_deg: float  # ... gerçek yön değişimi
    step_error_m: float  # zincirin bu adımdaki yer hatası (çapanın kendi hatası karışmaz)
    step_error_deg: float  # ... yön hatası
    position_error_m: float  # poz grafiğinin son hâlinde yerin gerçeğe uzaklığı
    height_error_m: float  # ... yüksekliğin farkı (+: kestirilen yukarıda)
    look_error_deg: float  # ... yönelimin farkı
    depth_error: float  # derinliğin göreli mutlak hatası: ortalama |d − g| / g
    depth_ratio: float  # ortanca d / g: ölçeğin hatası
    shape_error: float  # ortanca orana göre düzeltilmiş göreli hata: şeklin hatası
    by_distance: tuple[float, ...]  # DISTANCES_M dilimlerinde göreli mutlak hata


@dataclass(frozen=True)
class Column:
    """İncelemenin bir sütunu: gösterilen değer (alan − shift) · scale."""

    field: str
    label: str
    unit: str
    scale: float = 1.0
    shift: float = 0.0

    def values(self, samples: Sequence[Sample]) -> Floats:
        raw = np.array([getattr(sample, self.field) for sample in samples], np.float64)
        return (raw - self.shift) * self.scale


FACTORS = (
    Column("speed_mps", "hız", "m/s"),
    Column("turn_dps", "dönüş", "°/s"),
    Column("pitch_deg", "eğim", "°"),
    Column("depth_m", "yüzeyin uzaklığı", "m"),
    Column("near_m", "en yakın yüzey", "m"),
    Column("step_m", "adımın boyu", "m"),
    Column("step_deg", "adımın açısı", "°"),
    Column("t_s", "zaman", "s"),
)
ERRORS = (
    Column("step_error_m", "adımın yer hatası", "cm", 100.0),
    Column("step_error_deg", "adımın yön hatası", "°"),
    Column("position_error_m", "yerin hatası", "cm", 100.0),
    Column("height_error_m", "yüksekliğin hatası (+: yukarıda)", "cm", 100.0),
    Column("look_error_deg", "yönelimin hatası", "°"),
    Column("depth_error", "derinliğin hatası", "%", 100.0),
    Column("depth_ratio", "ölçeğin hatası (oran − 1)", "%", 100.0, 1.0),
    Column("shape_error", "şeklin hatası", "%", 100.0),
)


def collect(
    placements: Sequence[Placement],
    poses: Mapping[int, Floats],
    truth: Mapping[int, Floats],
    times: Mapping[int, int],
    scene: View,
    camera: Floats,
    stream: tuple[int, int] = STREAM,
) -> list[Sample]:
    """Her anahtar kare için bir Sample. placements: istasyonun işlediği kareler, sırasıyla; poses: poz grafiğinin son
    hâli (istasyonun dünyası: eksenler KDA, başlangıç ilk karenin yeri); truth: köprü zamanı (ms) → gerçek poz
    (kameradan sahneye); times: paket numarası → köprü zamanı; camera: yayın boyundaki gerçek kamera bilgisi."""
    placed = [p for p in placements if times.get(p.id) in truth]
    root = next((p for p in placed if p.id in poses), None)
    offset = None if root is None else truth[times[root.id]][:3, 3] - poses[root.id][:3, 3]  # istasyon → sahne
    stamps = np.array(sorted(truth), np.int64)
    by_id = {p.id: p for p in placed}
    samples = []
    for placement in placed:
        true = truth[times[placement.id]]
        steps = (math.nan,) * 4
        anchor = by_id.get(placement.anchors[-1]) if placement.anchors else None  # zincirin bağladığı en yeni çapa
        if anchor is not None and placement.verdict != SKIPPED:
            steps = _step(anchor.pose, placement.pose, truth[times[anchor.id]], true)
        position = height = look = math.nan
        if offset is not None and placement.id in poses:
            pose = poses[placement.id]
            gap = pose[:3, 3] + offset - true[:3, 3]
            position, height = float(np.linalg.norm(gap)), float(-gap[2])  # KDA'da z aşağı
            look = angle(pose[:3, :3].T @ true[:3, :3])
        real, (absolute, ratio, shape, bands) = _depth(placement, true, scene, camera, stream)
        seen = real[real > 0]
        forward = true[:3, 2]  # kameranın bakış ekseni, KDA
        speed, turn = _motion(truth, stamps, times[placement.id])
        samples.append(
            Sample(
                id=placement.id,
                t_s=(times[placement.id] - times[placed[0].id]) / 1000.0,
                segment=placement.segment,
                verdict=placement.verdict,
                speed_mps=speed,
                turn_dps=turn,
                pitch_deg=math.degrees(math.asin(max(-1.0, min(1.0, -float(forward[2]))))),
                depth_m=float(np.median(seen)) if len(seen) else math.nan,
                near_m=scene.clearance(true[:3, 3]),
                step_m=steps[0],
                step_deg=steps[1],
                step_error_m=steps[2],
                step_error_deg=steps[3],
                position_error_m=position,
                height_error_m=height,
                look_error_deg=look,
                depth_error=absolute,
                depth_ratio=ratio,
                shape_error=shape,
                by_distance=bands,
            )
        )
    return samples


def _step(estimate_a: Floats, estimate_b: Floats, true_a: Floats, true_b: Floats) -> tuple[float, float, float, float]:
    """Zincirin iki anahtar kare arasındaki adımı: gerçek yer ve yön değişimi; kestirilenin yer ve yön hatası."""
    estimate = np.linalg.inv(estimate_a) @ estimate_b
    real = np.linalg.inv(true_a) @ true_b
    return (
        float(np.linalg.norm(real[:3, 3])),
        angle(real[:3, :3]),
        float(np.linalg.norm(estimate[:3, 3] - real[:3, 3])),
        angle(estimate[:3, :3].T @ real[:3, :3]),
    )


def _motion(truth: Mapping[int, Floats], stamps: npt.NDArray[np.int64], t: int) -> tuple[float, float]:
    """Dronun hızı (m/s) ve kameranın dönüş hızı (°/s): karenin anından önceki ve sonraki gerçek pozlardan."""
    k = int(np.searchsorted(stamps, t))
    a, b = int(stamps[max(k - 1, 0)]), int(stamps[min(k + 1, len(stamps) - 1)])
    if b <= a:
        return math.nan, math.nan
    seconds = (b - a) / 1000.0
    first, second = truth[a], truth[b]
    distance = float(np.linalg.norm(second[:3, 3] - first[:3, 3]))
    return distance / seconds, angle(first[:3, :3].T @ second[:3, :3]) / seconds


def _depth(
    placement: Placement, true: Floats, scene: View, camera: Floats, stream: tuple[int, int]
) -> tuple[Floats32, tuple[float, float, float, tuple[float, ...]]]:
    """Gerçek derinlik (karenin gerçek pozundan, işlenen boyda) ve karenin derinliğinin hataları: göreli mutlak,
    ortanca oran, şekil, uzaklık dilimleri. Pencere sonucu yoksa (yeni parçanın ilk karesi) hatalar nan."""
    result = placement.result
    blank = (math.nan, math.nan, math.nan, (math.nan,) * (len(DISTANCES_M) - 1))
    if result is None or placement.id not in result.ids:
        size = processed_size(*stream)
        return scene.view(true, scale_intrinsics(camera, stream, size), size)[1], blank
    estimate = result.depth[result.ids.index(placement.id)]
    size = (estimate.shape[1], estimate.shape[0])
    real = scene.view(true, scale_intrinsics(camera, stream, size), size)[1]
    absolute, ratio, shape = depth_errors(estimate, real, NEAR_M, MAX_DEPTH_M)
    valid = (real > NEAR_M) & np.isfinite(estimate) & (estimate > 0)
    relative = np.abs(estimate - real) / np.maximum(real, NEAR_M)
    bands = []
    for low, high in pairwise(DISTANCES_M):
        inside = valid & (real >= low) & (real < high)
        bands.append(float(relative[inside].mean()) if int(inside.sum()) >= MIN_PIXELS else math.nan)
    return real, (absolute, ratio, shape, tuple(bands))


def bands() -> list[str]:
    """Uzaklık dilimlerinin adları: "0.5-1 m" gibi."""
    return [f"{low:g}-{high:g} m" for low, high in pairwise(DISTANCES_M)]


def write(samples: Sequence[Sample], path: Path) -> None:
    """Kayıt (CSV): her anahtar kare bir satır; uzaklık dilimleri ayrı sütunlar."""
    names = [f.name for f in fields(Sample) if f.name != "by_distance"]
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(names + [f"by_distance {band}" for band in bands()])
        for sample in samples:
            writer.writerow([getattr(sample, name) for name in names] + list(sample.by_distance))


def read(path: Path) -> list[Sample]:
    """write'ın yazdığı kaydı okur."""
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    samples = []
    for row in rows:
        values: dict[str, object] = {}
        for f in fields(Sample):
            if f.name == "by_distance":
                values[f.name] = tuple(float(row[f"by_distance {band}"]) for band in bands())
            elif f.name in INTEGERS:
                values[f.name] = int(row[f.name])
            else:
                values[f.name] = row[f.name] if f.name in TEXTS else float(row[f.name])
        samples.append(Sample(**values))  # type: ignore[arg-type]
    return samples


def rho(factor: Floats, error: Floats) -> float:
    """Sıra ilişkisi (Spearman ρ, −1…1): + ise koşul büyüdükçe hata büyüyor. İkisi de bilinen en az MIN_PAIRS kare
    yoksa ya da biri hiç değişmiyorsa nan."""
    known = np.isfinite(factor) & np.isfinite(error)
    x, y = factor[known], error[known]
    if len(x) < MIN_PAIRS or np.ptp(x) == 0 or np.ptp(y) == 0:
        return math.nan
    return float(stats.spearmanr(x, y).statistic)


def report(samples: Sequence[Sample]) -> list[str]:
    """İnceleme (Markdown): hükümler; her hatanın her koşulla sıra ilişkisi; değişen her koşulun dilimlerinde hataların
    ortancası; derinliğin hatası gerçek uzaklığa göre."""
    verdicts = Counter(sample.verdict for sample in samples)
    lines = [
        f"{len(samples)} anahtar kare; hükümler: " + ", ".join(f"{name} {count}" for name, count in verdicts.items()),
        "",
        "Sıra ilişkisi (Spearman ρ): + ise koşul büyüdükçe hata büyüyor, − ise küçülüyor; |ρ| < 0.2 zayıf; boş: veri "
        "yetmedi.",
        "",
        "| hata | " + " | ".join(factor.label for factor in FACTORS) + " |",
        "|---" * (len(FACTORS) + 1) + "|",
    ]
    for error in ERRORS:
        cells = [_number(rho(factor.values(samples), error.values(samples)), "+.2f") for factor in FACTORS]
        lines.append(f"| {error.label} ({error.unit}) | " + " | ".join(cells) + " |")
    for factor in FACTORS:
        values = factor.values(samples)
        order = np.argsort(values[np.isfinite(values)], kind="stable")
        known = np.flatnonzero(np.isfinite(values))[order]
        if len(known) < PARTS or np.ptp(values[known]) == 0:  # bilinmeyen ya da hiç değişmeyen koşul
            continue
        lines += [
            "",
            f"**{factor.label} ({factor.unit})**: her dilimde hataların ortancası",
            "",
            "| dilim | kare | " + " | ".join(f"{error.label} ({error.unit})" for error in ERRORS) + " |",
            "|---" * (len(ERRORS) + 2) + "|",
        ]
        for part in np.array_split(known, PARTS):
            members = [samples[k] for k in part]
            cells = [_number(_median(error.values(members))) for error in ERRORS]
            span = f"{values[part].min():.2f}–{values[part].max():.2f}"
            lines.append(f"| {span} | {len(members)} | " + " | ".join(cells) + " |")
    table = np.array([sample.by_distance for sample in samples], np.float64).reshape(-1, len(DISTANCES_M) - 1)
    lines += [
        "",
        "**Derinliğin hatası gerçek uzaklığa göre** (anahtar karelerin ortancası, %; parantezde kare sayısı)",
        "",
        "| " + " | ".join(bands()) + " |",
        "|---" * len(bands()) + "|",
        "| "
        + " | ".join(f"{_number(100.0 * _median(column))} ({int(np.isfinite(column).sum())})" for column in table.T)
        + " |",
    ]
    return lines


def _median(values: Floats) -> float:
    known = values[np.isfinite(values)]
    return float(np.median(known)) if len(known) else math.nan


def _number(value: float, spec: str = ".1f") -> str:
    return "" if math.isnan(value) else format(value, spec)
