"""Kayıttan harita (Faz 4a; docs/bilesenler/HARITA.md): bir uçuş kaydı canlıdaki sırayla işlenir. Kare seçici
(canlı ya da kayıttan kipi, karar 0011) → pencere zinciri (ToF'la ölçek) → harita.

Kayıttan işlerken seçici gevşek olabilir (risk yok, drone yerde); sonucu insan gözü denetler: odanın ortasında duvar
var mı, boşluk kalmış mı. Harita yerçekimine göre doğrultulur: zincirin ilk parçasının yönleri gimbale oturtulur;
haritanın x'i doğu, y'si kuzey, z'si yukarı (KDA'dan; sağ elli), başlangıç
ilk karenin kamerası.

Kendi kayıtlarımızın haritası depoya ve belgelere girmez (gizlilik); scripts/harita.py data/analiz/harita/'ya yazar."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from kasif import calibration, config, recording
from kasif.chain import UP_NED, Chain, Placement, clues
from kasif.engine import Engine, Floats, scale_intrinsics
from kasif.evaluation import align_rotations, camera_rotation
from kasif.mapping import Map, moved, save, save_points, transformed
from kasif.recording import Recording
from kasif.scale import Scale
from kasif.selector import LIVE, REPLAY, Keyframe, Limits, Selector
from kasif.source import RecordingSource

NED_TO_UP = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])  # KDA → (doğu, kuzey, yukarı)


@dataclass(frozen=True)
class Survey:
    """Kayıttan haritanın sonucu."""

    map: Map
    placements: list[Placement]
    weak: int  # zayıf anahtar kare
    rejected: dict[str, int]  # seçicinin reddettikleri, nedene göre
    scale: float  # ToF'la bulunan son ölçek (ToF'suzsa 1)
    samples: int  # ölçeğin ortancasındaki ölçüm
    upright: Floats  # 4 × 4: haritadan doğrultulmuş haritaya (z yukarı); gimbale oturtulamadıysa birim

    @property
    def verdicts(self) -> dict[str, int]:
        return dict(Counter(p.verdict for p in self.placements))


def survey(
    rec: Recording,
    engine: Engine,
    limits: Limits,
    camera: Floats | None = None,
    camera_size: tuple[int, int] = (1280, 720),
    tof: bool = True,
    colors: bool = True,
) -> Survey:
    """Kaydı işler. camera: kameranın 3 × 3 bilgisi (camera_size boyunda; Nested'in odağı ona göre kırpılır); tof:
    ToF'la ölçek; colors: harita karelerin renkleriyle (yalnız görmek için; ölçüye girmez)."""
    selector = Selector(limits)
    measure = Scale() if tof else None
    built = Map()
    chain: Chain | None = None
    placements: list[Placement] = []
    pairs: list[tuple[Floats, Floats]] = []  # ilk parça: (zincirdeki yön, gimbalin yönü)
    weak = 0
    for key in _keyframes(selector, rec):
        image = key.frame.rgb()
        if chain is None:
            size = (image.shape[1], image.shape[0])
            intrinsics = None if camera is None else scale_intrinsics(camera, camera_size, size)
            chain = Chain(engine, intrinsics, np.array(UP_NED), measure)
        placement = chain.add(key.frame.index, image, clues(key), weak=key.weak)
        if placement.result is not None:
            selector.distance_m = float(np.median(placement.result.depth[-1]))  # seçicinin "yakına bakma" nedeni
        built.add(placement, image if colors else None, weak=key.weak)
        placements.append(placement)
        weak += key.weak
        gimbal = key.frame.gimbal
        if placement.joined is not None and placement.verdict != "şüpheli" and gimbal is not None:
            pairs.append((placement.joined[:3, :3], camera_rotation(gimbal[1], gimbal[2])))
    upright = np.eye(4)
    if len(pairs) >= 2:
        to_ned, _ = align_rotations([own for own, _ in pairs], [gimbal for _, gimbal in pairs])
        upright[:3, :3] = NED_TO_UP @ to_ned
    return Survey(
        built,
        placements,
        weak,
        dict(selector.rejected),
        measure.value if measure is not None else 1.0,
        measure.count if measure is not None else 0,
        upright,
    )


def _keyframes(selector: Selector, rec: Recording) -> Iterator[Keyframe]:
    for frame in RecordingSource(rec):
        yield from selector.push(frame)
    yield from selector.finish()


def main(argv: list[str] | None = None) -> int:
    """scripts/harita.py'nin komut satırı."""
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Kayıttan harita: kare seçici, zincir ve harita")
    parser.add_argument("kayit", nargs="?", help="kaydın adı (data/kayitlar altındaki klasör)")
    parser.add_argument("--kip", choices=("canli", "kayit"), default="canli", help="kare seçicinin kipi (karar 0011)")
    parser.add_argument("--tofsuz", action="store_true", help="ToF'la ölçek düzeltmesi olmadan (karşılaştırma için)")
    parser.add_argument("--goster", action="store_true", help="bitince haritayı pencerede göster")
    parser.add_argument("--ac", type=Path, help="yazılmış bir haritayı (PLY) göster")
    args = parser.parse_args(argv)
    if args.ac is not None:
        show(args.ac)
        return 0
    if args.kayit is None:
        parser.error("kaydın adı ya da --ac gerekli")
    paths = config.load()
    rec = recording.load(paths.recordings / args.kayit)
    hello = rec.meta.get("hello") or next((e for e in rec.events if e.get("type") == "hello"), {})
    size = (1280, 720)
    found = calibration.find(hello.get("drone_id"), size)
    camera = None if found is None else calibration.load(found)[0]

    from kasif.nested import NestedEngine  # ağır içe aktarma (torch)

    engine = NestedEngine(paths.models, "bf16")
    try:
        limits = REPLAY if args.kip == "kayit" else LIVE
        result = survey(rec, engine, limits, camera, size, tof=not args.tofsuz)
    finally:
        engine.close()
    out = paths.recordings.parent / "analiz" / "harita"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{args.kayit}_{args.kip}{'_tofsuz' if args.tofsuz else ''}"
    mesh = moved(result.map.mesh(), result.upright)
    save(mesh, out / f"{stem}.ply")
    yellow = transformed(result.map.weak_points(), result.upright)
    if len(yellow):
        save_points(yellow, out / f"{stem}_sari.ply")  # yalnız zayıf karelerin gördüğü yüzey: yeniden çekilmeli
    summary = {
        "keyframes": len(result.placements),
        "weak": result.weak,
        "verdicts": result.verdicts,
        "rejected": result.rejected,
        "segments": len({p.segment for p in result.placements}),
        "map_frames": result.map.frames,
        "map_blocks": result.map.blocks,
        "scale": result.scale,
        "scale_samples": result.samples,
        "yellow_points": len(yellow),
        "camera": None if found is None else found.name,
    }
    (out / f"{stem}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    print(f"harita: {out / f'{stem}.ply'}")
    if args.goster:
        show(out / f"{stem}.ply")
    return 0


def show(path: Path) -> None:
    """Haritayı Open3D'nin penceresinde gösterir: fareyle döndürülür (sol tuş), kaydırılır (orta ya da Ctrl), yakınlaşır
    (tekerlek)."""
    import open3d as o3d

    mesh = o3d.io.read_triangle_mesh(str(path))
    mesh.compute_vertex_normals()
    o3d.visualization.draw_geometries([mesh], window_name=f"Kâşif haritası: {path.name}", mesh_show_back_face=True)
