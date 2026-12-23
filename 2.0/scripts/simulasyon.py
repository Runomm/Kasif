"""Simülasyon (docs/bilesenler/SIMULASYON.md): sanal köprüyü başlatır; yer istasyonu ona gerçek köprüye bağlanır gibi
bağlanır.

python scripts/simulasyon.py                    # ICL-NUIM oturma odası, 9000 ve 9001 kapılarında
python scripts/simulasyon.py --sahne sato       # şato salonu (odalar: kasif.sim.rooms)
python scripts/istasyon.py --canli 127.0.0.1    # ikinci pencerede: istasyon sanal köprüye bağlanır
python scripts/simulasyon.py --tarama          # aynı süreçte istasyon (Nested) ve otopilot: bir durakta 360 tarama
python scripts/simulasyon.py --tarama --ideal  # ideal algıyla (gerçek derinlik ve konum; ekran kartı gerekmez)
python scripts/simulasyon.py --kesif 10 --sahne replica --ideal  # 10 dakikalık keşif (360 kipi), Replica dairesinde
python scripts/simulasyon.py --kesif 10 --sahne replica --ideal --kip curious  # FUEL'in katmanlarıyla
python scripts/simulasyon.py --tarama --donus 10  # dönüşü yavaş tarama (hatanın dönüşle değişimi için)
python scripts/simulasyon.py --analiz            # bütün koşuların anahtar kare kayıtları birlikte incelenir
python scripts/simulasyon.py --analiz 20261214_101500 20261214_102300  # yalnız verilen koşular

ICL sahnesi ilk çalıştırmada veri setinden hazırlanır (data/simulasyon/icl_oturma_odasi). Gerçek değerlerin günlüğü:
data/simulasyon/kosular/<an>/gercek.jsonl; otopilotlu koşuda anahtar karelerin kaydı kareler.csv, incelemesi
data/simulasyon/analiz.md (kasif.sim.analysis). Köprü anahtarı kasif.local.toml'dan okunur, yazdırılmaz."""

import argparse
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif import config, protocol
from kasif.autopilot import BRAVE, CURIOUS, FULL, HEADINGS, TURN_DPS
from kasif.sim import analysis, rooms, run
from kasif.sim.bridge import SimBridge
from kasif.sim.scene import MeshScene

REPORT_S = 5.0  # durum satırının aralığı


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sanal köprü: simülasyondaki drone'u köprü gibi yayınlar.")
    parser.add_argument("--sahne", choices=[room.key for room in rooms.ROOMS], default="icl", help="çizilen sahne")
    parser.add_argument("--fps", type=int, default=10, help="video, kare/s")
    parser.add_argument("--gecikme", type=float, default=120.0, help="görüntünün telemetriden gecikmesi, ms")
    parser.add_argument("--adres", default="127.0.0.1", help="dinlenen adres")
    parser.add_argument("--tarama", action="store_true", help="aynı süreçte istasyon ve otopilotla bir 360 tarama")
    parser.add_argument("--ideal", action="store_true", help="taramada Nested yerine gerçek derinlik ve konum")
    parser.add_argument("--yon", type=int, default=HEADINGS, help="taramadaki yön sayısı")
    parser.add_argument("--kesif", type=float, metavar="DAKİKA", help="aynı süreçte keşif, verilen sürede")
    parser.add_argument("--kip", choices=(FULL, CURIOUS, BRAVE), default=FULL, help="keşfin kipi")
    parser.add_argument("--yerden", action="store_true", help="drone yerde başlar: otopilot kalkar, bitince iner")
    parser.add_argument("--donus", type=float, default=TURN_DPS, help="otopilotun en yüksek dönüş hızı, °/s (≤ 30)")
    parser.add_argument("--analiz", nargs="*", metavar="KOŞU", help="koşuların kayıtlarını incele (verilmezse hepsi)")
    parser.add_argument("--gorsel", action="store_true", help="taramada ya da keşifte görselleştirmeyi kaydet ve çiz")
    parser.add_argument("--ciz", metavar="KOŞU", help="bir koşunun görselleştirme kaydından kareleri yeniden çiz")
    parser.add_argument(
        "--ciz3b", metavar="KOŞU", help="bir koşunun kaydından üç boyutlu kareler (sahnesi --sahne'yle)"
    )
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # --help de Türkçe yazar (boruya da)
    args = parser.parse_args(argv)
    paths = config.load()
    data = paths.recordings.parent
    if args.analiz is not None:
        return _analyse(data / "simulasyon", args.analiz)
    if args.ciz is not None:
        return _draw(data / "simulasyon" / "kosular" / args.ciz)
    room = rooms.find(args.sahne)
    try:
        site = rooms.Site.open(room, data)
    except ValueError as error:
        print(f"sahne kurulamadı: {error}")
        return 1
    scene, start = site.scene, room.start  # havada, odanın önerilen noktasında
    if args.yerden:
        start = tuple(site.parked(*room.start[:2]).tolist())
    if args.ciz3b is not None:
        return _draw3d(data / "simulasyon" / "kosular" / args.ciz3b, scene)
    folder = data / "simulasyon" / "kosular" / datetime.now().strftime("%Y%m%d_%H%M%S")
    folder.mkdir(parents=True)
    if args.tarama or args.kesif is not None:
        return _fly(scene, start, args, paths.models, folder)
    try:
        key = config.bridge_key()
    except ValueError as error:
        print(f"başlatılmadı: {error}")
        return 1
    ports = (protocol.CONTROL_PORT, protocol.VIDEO_PORT)
    with SimBridge(
        scene,
        np.array(start),
        key=key,
        host=args.adres,
        ports=ports,
        fps=args.fps,
        lag_ms=args.gecikme,
        log=folder / "gercek.jsonl",
    ) as bridge:
        print(f"sanal köprü hazır: {args.adres}:{protocol.CONTROL_PORT}, sahne {args.sahne}; günlük {folder}")
        print(f"istasyon: python scripts/istasyon.py --canli {args.adres}  (durdurmak için Ctrl+C)")
        try:
            while True:
                time.sleep(REPORT_S)
                drone = bridge.drone
                where = ", ".join(f"{v:.2f}" for v in drone.position)
                print(
                    f"bağlı {'evet' if bridge.connected else 'hayır'} · kare {bridge.frames} · konum ({where}) · "
                    f"yön {drone.yaw_deg:.0f}° · gimbal {drone.gimbal_deg:.0f}° · çarpışma {bridge.collisions}",
                    flush=True,
                )
        except KeyboardInterrupt:
            pass
    return 0


def _fly(
    scene: MeshScene, start: tuple[float, float, float], args: argparse.Namespace, models: Path, folder: Path
) -> int:
    """Sanal köprü, istasyon, emniyet bekçisi ve otopilot bu süreçte: bir 360 tarama ya da keşif, sonunda özet."""
    engine = None
    if not args.ideal:
        from kasif.engine_process import EngineProcess, NestedSpec  # ekran kartı süreci yalnız burada açılır

        engine = EngineProcess(NestedSpec(models))
        engine.start()
    try:
        duration = None if args.kesif is None else args.kesif * 60.0
        report = run.fly(
            scene,
            np.array(start),
            engine,
            duration_s=duration,
            mode=args.kip,
            headings=args.yon,
            folder=folder,
            fps=args.fps,
            lag_ms=args.gecikme,
            timeout_s=900.0 if duration is None else duration + 600.0,
            turn_dps=args.donus,
            visual=args.gorsel,
            gps=rooms.find(args.sahne).outdoor,
            grounded=args.yerden,
        )
    finally:
        if engine is not None:
            engine.close()
    task = "tarama" if args.kesif is None else f"{args.kesif:g} dakikalık keşif ({args.kip} kipi)"
    perception = "ideal" if args.ideal else "Nested"
    lines = [f"sahne {args.sahne}, algı {perception}, {task}, {args.yon} yön, dönüş {args.donus:g}°/s", *report.lines()]
    (folder / "ozet.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    curve = ["saniye,bilinen_alan_m2", *(f"{t:.1f},{a:.2f}" for t, a in report.coverage)]
    (folder / "kapsama.csv").write_text("\n".join(curve) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"günlükler: {folder}")
    if args.gorsel:
        _draw(folder)
    return 0 if report.result is not None and report.result.startswith("bitti") else 1


def _draw(run: Path) -> int:
    """Koşunun görselleştirme kaydından (kayit/) iki panelli kareler (gorsel/): drone'un gözü ve kuş bakışı."""
    from kasif.sim import visual

    if not (run / "kayit" / "meta.json").exists():
        print(f"görselleştirme kaydı yok: {run}")
        return 1
    count = visual.render_all(run / "kayit", run / "gorsel")
    print(f"{count} kare: {run / 'gorsel'}")
    return 0 if count else 1


def _draw3d(run: Path, scene: MeshScene) -> int:
    """Koşunun görselleştirme kaydından üç boyutlu kareler (gorsel3b/; FUEL'in Rviz görüntüsü gibi)."""
    from kasif.sim import visual

    if not (run / "kayit" / "meta.json").exists():
        print(f"görselleştirme kaydı yok: {run}")
        return 1
    count = visual.render_3d(run / "kayit", scene, run / "gorsel3b")
    print(f"{count} kare: {run / 'gorsel3b'}")
    return 0 if count else 1


def _analyse(folder: Path, names: list[str]) -> int:
    """Koşuların anahtar kare kayıtları (kareler.csv) algıya göre gruplanıp birlikte incelenir; inceleme ekrana ve
    folder/analiz.md'ye yazılır. names boşsa kaydı olan bütün koşular."""
    runs = folder / "kosular"
    chosen = [runs / name for name in names] or sorted(path.parent for path in runs.glob("*/kareler.csv"))
    groups: dict[str, list[tuple[Path, str]]] = {}
    for run_folder in chosen:
        if not (run_folder / "kareler.csv").exists():
            print(f"kayıt yok, atlandı: {run_folder.name}")
            continue
        summary = run_folder / "ozet.txt"
        title = summary.read_text(encoding="utf-8").splitlines()[0] if summary.exists() else "özet yok"
        found = re.search(r"algı ([^,]+)", title)
        groups.setdefault(found.group(1) if found else "bilinmiyor", []).append((run_folder, title))
    if not groups:
        print("incelenecek kayıt yok")
        return 1
    lines = ["# Simülasyonda hatanın analizi", ""]
    for perception, members in groups.items():
        samples = [sample for run_folder, _ in members for sample in analysis.read(run_folder / "kareler.csv")]
        lines += [f"## Algı: {perception}", "", *(f"- {path.name}: {title}" for path, title in members), ""]
        lines += [*analysis.report(samples), ""]
    text = "\n".join(lines)
    print(text)
    (folder / "analiz.md").write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
