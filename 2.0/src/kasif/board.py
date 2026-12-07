"""Kalkış tahtası ölçü aleti olarak (docs/bilesenler/TAHTA.md; PLAN, "Ölçüm ve gerçek değer").

Tahta yerde ya da duvarda durur. Kamera onu görünce kameranın tahtaya göre yeri bulunur (calibration.place, solvePnP):
drone'un gerçek yer değişimi milimetrelerle ölçülür. Benzetme: yerdeki cetvel; GPS'in, DJI'ın hızlarının, barometrenin,
ToF'un ve zincirin söylediği cetvelle karşılaştırılır. 4 Aralık'ın dış mekân denemelerinde (C, D) tahta 4042 karenin
4008'inde bulundu, hata ortancası 0,21 px (DURUM, Faz 3 madde 2).

- sightings: her step'inci kullanılabilir karede tahta aranır; bulunursa Sighting (zaman, köşe sayısı, kameranın
  tahtaya göre yeri, o anın ToF'u ve barometresi).
- hover: bir aralıkta durmanın ölçüleri (yatay ve dikey oynama, ortalama yer).
- shift: iki aralığın ortalama yerleri arasındaki fark (başa dönüş, yükselme).
- tof_offset: ToF'un tahtaya dik uzaklıktan farkı (tahta yerdeyken ve kamera aşağı bakarken anlamlı).
Komut satırı: scripts/tahta_olc.py (scripts/tahta.py tahtayı baskıya hazırlar)."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass

import cv2
import numpy as np

from kasif import calibration, config, recording
from kasif.calibration import Place
from kasif.engine import Floats
from kasif.source import Frame, RecordingSource


@dataclass(frozen=True)
class Sighting:
    """Tahtanın göründüğü bir kare."""

    t: float  # s, ilk kareye göre
    index: int  # paket numarası
    corners: int  # bulunan köşe sayısı
    place: Place  # kameranın tahtaya göre yeri (mm, °, px)
    tof: float | None  # m
    altitude: float | None  # m, barometrik


@dataclass(frozen=True)
class Hover:
    """Bir aralıkta kameranın tahtaya göre oynaması, mm."""

    count: int  # tahtanın göründüğü kare
    horizontal_std: float  # tahta düzleminde: x ve y'nin standart sapmalarının bileşkesi
    horizontal_range: float  # x ve y aralıklarının bileşkesi (en uzak iki noktaya yakın)
    vertical_std: float  # tahtaya dik uzaklığın standart sapması
    vertical_range: float
    mean: tuple[float, float, float]  # ortalama yer: x, y, uzaklık


def sightings(frames: Iterable[Frame], matrix: Floats, distortion: Floats, step: int = 1) -> list[Sighting]:
    """Her step'inci kullanılabilir karede tahtayı arar; zaman ilk kareye göre (köprü saatinden, s)."""
    detector = cv2.aruco.CharucoDetector(calibration.board())
    found = []
    first: float | None = None
    for count, frame in enumerate(f for f in frames if f.usable and f.image is not None):
        first = frame.t if first is None else first
        if count % step:
            continue
        corners, ids = calibration.detect(np.asarray(cv2.cvtColor(frame.rgb(), cv2.COLOR_RGB2GRAY), np.uint8), detector)
        place = calibration.place(corners, ids, matrix, distortion)
        if place is not None:
            found.append(Sighting((frame.t - first) / 1000, frame.index, len(ids), place, frame.tof, frame.altitude))
    return found


def within(found: Sequence[Sighting], start: float, end: float) -> list[Sighting]:
    """[start, end) saniye aralığındakiler."""
    return [s for s in found if start <= s.t < end]


def hover(found: Sequence[Sighting]) -> Hover:
    """Kameranın tahtaya göre oynaması; en az iki görüş gerekir."""
    if len(found) < 2:
        raise ValueError("durma için en az iki görüş gerekir")
    x, y, d = (np.array([getattr(s.place, name) for s in found]) for name in ("x_mm", "y_mm", "distance_mm"))
    return Hover(
        len(found),
        float(np.hypot(x.std(), y.std())),
        float(np.hypot(np.ptp(x), np.ptp(y))),
        float(d.std()),
        float(np.ptp(d)),
        (float(x.mean()), float(y.mean()), float(d.mean())),
    )


def shift(before: Sequence[Sighting], after: Sequence[Sighting]) -> tuple[float, float, float]:
    """İki aralığın ortalama yerleri arasındaki fark (x, y, uzaklık; mm): başa dönüşte yer değişimi."""
    first, second = hover(before).mean, hover(after).mean
    dx, dy, dd = (b - a for a, b in zip(first, second, strict=True))
    return dx, dy, dd


def tof_offset(found: Sequence[Sighting]) -> tuple[float, float, int]:
    """ToF − tahtaya dik uzaklık: ortanca ve |fark|'ın p90'ı (mm), karşılaştırılan kare sayısı. ToF yoksa nan."""
    both = [s.tof * 1000 - s.place.distance_mm for s in found if s.tof is not None]
    if not both:
        return math.nan, math.nan, 0
    return float(np.median(both)), float(np.percentile(np.abs(both), 90)), len(both)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Kayıttaki karelerde kameranın tahtaya göre yeri")
    parser.add_argument("kayit", help="kaydın adı (kayıtlar klasöründe)")
    parser.add_argument("--adim", type=int, default=1, help="her N'inci kullanılabilir kare")
    parser.add_argument("--durma", nargs=2, type=float, metavar=("BAŞLA", "BİTİR"), help="durma aralığı, s")
    parser.add_argument("--donus", nargs=4, type=float, metavar=("B1", "S1", "B2", "S2"), help="başta ve sonda, s")
    args = parser.parse_args(argv)
    paths = config.load()
    rec = recording.load(paths.recordings / args.kayit)
    stream = iter(RecordingSource(rec))
    head: list[Frame] = []  # ilk görüntülü kareye kadar (görüntünün boyu kalibrasyonu seçer); kareler belleğe alınmaz
    for frame in stream:
        head.append(frame)
        if frame.image is not None:
            break
    image = head[-1].image if head else None
    hello = next((e for e in rec.events if e.get("type") == "hello"), {})
    found_file = None if image is None else calibration.find(hello.get("drone_id"), (image.width, image.height))
    if found_file is None:
        print("kalibrasyon dosyası ya da görüntü yok")
        return 1
    matrix, distortion = calibration.load(found_file)
    found = sightings(itertools.chain(head, stream), matrix, distortion, args.adim)
    errors = [s.place.error_px for s in found]
    print(f"tahta {len(found)} karede; hata ortancası {np.median(errors) if errors else math.nan:.2f} px")
    report: dict[str, object] = {"sightings": [asdict(s) for s in found]}
    if found:
        median, p90, count = tof_offset(found)
        print(f"ToF − tahta: ortanca {median / 10:+.1f} cm, |fark| p90 {p90 / 10:.1f} cm ({count} kare)")
    if args.durma:
        still = hover(within(found, *args.durma))
        print(
            f"durma ({still.count} kare): yatay std {still.horizontal_std / 10:.1f} cm, aralık "
            f"{still.horizontal_range / 10:.1f} cm; dikey std {still.vertical_std / 10:.1f} cm, aralık "
            f"{still.vertical_range / 10:.1f} cm"
        )
        report["hover"] = asdict(still)
    if args.donus:
        dx, dy, dd = shift(within(found, *args.donus[:2]), within(found, *args.donus[2:]))
        print(f"başa dönüş: tahta düzleminde {math.hypot(dx, dy) / 10:.1f} cm, uzaklıkta {dd / 10:+.1f} cm")
        report["shift_mm"] = [dx, dy, dd]
    out = paths.recordings.parent / "analiz" / "tahta"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.kayit}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"sonuç: {out / (args.kayit + '.json')}")
    return 0
