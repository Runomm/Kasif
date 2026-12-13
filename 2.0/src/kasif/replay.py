"""Kayıttan harita (Faz 4a, 5; docs/bilesenler/HARITA.md, DONGU.md): bir uçuş kaydı canlıdaki sırayla işlenir. Kare
seçici (canlı ya da kayıttan kipi, karar 0011) → pencere zinciri (ToF'la ölçek) → poz grafiği ve döngü kapama
(kasif.loop) → alt haritalı harita (kasif.submaps). Döngü kapanınca alt haritalar yeni yerlerine kaydırılır.

Kayıttan işlerken seçici gevşek olabilir (risk yok, drone yerde); sonucu insan gözü denetler: odanın ortasında duvar
var mı, boşluk kalmış mı. Canlının dönüş sınırını aşan kare (hızlı dönüşte çekilmiş) köprü karesidir: zinciri bağlar,
haritaya çizilmez (kasif.chain, "Köprü karesi"; sahibinin kararı, 2026-12-10). Harita yerçekimine göre doğrultulur:
poz grafiğinin dünyası ilk anahtar karenin kamerası, yönleri gimbalin (KDA); haritanın x'i doğu, y'si kuzey, z'si
yukarı (sağ elli), başlangıç ilk karenin kamerası. Döngüsüz (loops=None) Faz 4'teki gibi tek parça harita: zincirin ilk
parçasının yönleri gimbale oturtulur.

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
from kasif.loop import Loops, Settings
from kasif.mapping import Map, moved, save, save_points, transformed
from kasif.recording import Recording
from kasif.scale import Scale
from kasif.selector import LIVE, REPLAY, Keyframe, Limits, Selector
from kasif.source import RecordingSource
from kasif.submaps import Atlas

NED_TO_UP = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])  # KDA → (doğu, kuzey, yukarı)


@dataclass(frozen=True)
class Survey:
    """Kayıttan haritanın sonucu."""

    map: Map | Atlas
    placements: list[Placement]
    weak: int  # zayıf anahtar kare
    bridges: int  # köprü karesi: hızlı dönüşte çekilmiş; zinciri bağlar, haritaya çizilmez
    rejected: dict[str, int]  # seçicinin reddettikleri, nedene göre
    scale: float  # ToF'la bulunan son ölçek (ToF'suzsa 1)
    samples: int  # ölçeğin ortancasındaki ölçüm
    upright: Floats  # 4 × 4: haritadan doğrultulmuş haritaya (z yukarı); gimbale oturtulamadıysa birim
    loops: Loops | None = None  # poz grafiği ve döngüler (döngüsüzde None)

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
    loops: Settings | None = None,
) -> Survey:
    """Kaydı işler. camera: kameranın 3 × 3 bilgisi (camera_size boyunda; Nested'in odağı ona göre kırpılır); tof:
    ToF'la ölçek; colors: harita karelerin renkleriyle (yalnız görmek için; ölçüye girmez); loops: poz grafiği ve
    döngü kapamanın ayarları (alt haritalı harita); None: Faz 4'teki tek parça harita."""
    selector = Selector(limits)
    measure = Scale() if tof else None
    built: Map | Atlas = Map() if loops is None else Atlas()
    chain: Chain | None = None
    closer: Loops | None = None
    placements: list[Placement] = []
    pairs: list[tuple[Floats, Floats]] = []  # ilk parça: (zincirdeki yön, gimbalin yönü)
    weak = bridges = 0
    for key in _keyframes(selector, rec):
        image = key.frame.rgb()
        if chain is None:
            size = (image.shape[1], image.shape[0])
            intrinsics = None if camera is None else scale_intrinsics(camera, camera_size, size)
            chain = Chain(engine, intrinsics, np.array(UP_NED), measure)
            if loops is not None:
                closer = Loops(engine, intrinsics, np.array(UP_NED), measure, loops)
        bridge = key.turn_dps > LIVE.turn_dps  # canlı kip bu kareyi almazdı
        seen = clues(key)
        placement = chain.add(key.frame.index, image, seen, weak=key.weak, bridge=bridge)
        if placement.result is not None:
            selector.distance_m = float(np.median(placement.result.depth[-1]))  # seçicinin "yakına bakma" nedeni
        picture = image if colors else None
        if isinstance(built, Atlas) and closer is not None:
            if closer.add(placement, image, seen, key.frame.t / 1000, weak=key.weak, bridge=bridge):
                built.move(closer.poses)
            built.add(placement, closer.poses, picture, weak=key.weak, draw=not bridge)
        elif isinstance(built, Map):
            built.add(placement, picture, weak=key.weak, draw=not bridge)
        placements.append(placement)
        weak += key.weak
        bridges += bridge
        gimbal = key.frame.gimbal
        if placement.joined is not None and placement.verdict != "şüpheli" and gimbal is not None:
            pairs.append((placement.joined[:3, :3], camera_rotation(gimbal[1], gimbal[2])))
    upright = np.eye(4)
    if closer is not None:
        upright[:3, :3] = NED_TO_UP  # poz grafiğinin dünyası KDA
    elif len(pairs) >= 2:
        to_ned, _ = align_rotations([own for own, _ in pairs], [gimbal for _, gimbal in pairs])
        upright[:3, :3] = NED_TO_UP @ to_ned
    return Survey(
        built,
        placements,
        weak,
        bridges,
        dict(selector.rejected),
        measure.value if measure is not None else 1.0,
        measure.count if measure is not None else 0,
        upright,
        closer,
    )


def recorded_camera(rec: Recording, size: tuple[int, int] = (1280, 720)) -> tuple[Floats | None, Path | None]:
    """Kaydı çeken dronun kalibrasyonu (köprünün hello'sundaki drone_id'den): 3 × 3 kamera bilgisi ve dosyası; yoksa
    (None, None)."""
    hello = rec.meta.get("hello") or next((e for e in rec.events if e.get("type") == "hello"), {})
    found = calibration.find(hello.get("drone_id"), size)
    return (None, None) if found is None else (calibration.load(found)[0], found)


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
    parser.add_argument("--dongusuz", action="store_true", help="döngü kapamasız (Faz 4'teki tek parça harita)")
    parser.add_argument("--capasiz", action="store_true", help="yükseklik çapası olmadan (karşılaştırma için)")
    parser.add_argument("--pusula", action="store_true", help="yön çapası (DJI'ın pusulası; deneme)")
    parser.add_argument("--egim", action="store_true", help="eğim çapası (yerçekimi; öneri)")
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
    size = (1280, 720)
    camera, found = recorded_camera(rec, size)

    from kasif.nested import NestedEngine  # ağır içe aktarma (torch)

    engine = NestedEngine(paths.models, "bf16")
    try:
        limits = REPLAY if args.kip == "kayit" else LIVE
        settings = None if args.dongusuz else Settings(height=not args.capasiz, yaw=args.pusula, tilt=args.egim)
        result = survey(rec, engine, limits, camera, size, tof=not args.tofsuz, loops=settings)
    finally:
        engine.close()
    out = paths.recordings.parent / "analiz" / "harita"
    out.mkdir(parents=True, exist_ok=True)
    flags = {"_tofsuz": args.tofsuz, "_dongusuz": args.dongusuz, "_capasiz": args.capasiz, "_pusula": args.pusula}
    stem = args.kayit + "_" + args.kip + "".join(name for name, on in (flags | {"_egim": args.egim}).items() if on)
    mesh = moved(result.map.mesh(), result.upright)
    save(mesh, out / f"{stem}.ply")
    yellow = transformed(result.map.weak_points(), result.upright)
    if len(yellow):
        save_points(yellow, out / f"{stem}_sari.ply")  # yalnız zayıf karelerin gördüğü yüzey: yeniden çekilmeli
    summary = {
        "keyframes": len(result.placements),
        "weak": result.weak,
        "bridges": result.bridges,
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
    if result.loops is not None and isinstance(result.map, Atlas):
        events = [e.verdict for e in result.loops.events]
        kept = [e for e in result.loops.graph.edges if e.kind == "döngü" and e.weight > 0]
        summary |= {
            "submaps": len(result.map.submaps),
            "nodes": len(result.loops.poses),
            "loops": len(kept),
            "loop_pairs": [[e.a, e.b] for e in kept],
            "loop_verdicts": dict(Counter(events)),
            "heights": len(result.loops.graph.heights),
            "floor_m": result.loops.graph.floor,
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
