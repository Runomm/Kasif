"""Karelerden video (kasif.visual.video; docs/bilesenler/GORSEL.md): sunum için.

python scripts/video.py ../data/simulasyon/kosular/<an>/gorsel3b ../data/sunum_video/kesif_3b.mp4 --hiz 12
python scripts/video.py <klasör> <çıktı.mp4> --desen "tur_*.png" --hiz 6 --tekrar 2"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.visual import video


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Karelerden video (MP4, H.264)")
    parser.add_argument("klasor", type=Path, help="karelerin klasörü (sırayla adlanmış PNG'ler)")
    parser.add_argument("cikti", type=Path, help="video dosyası (.mp4)")
    parser.add_argument("--hiz", type=float, default=10.0, help="saniyede kare")
    parser.add_argument("--tekrar", type=int, default=1, help="kareler kaç kez art arda")
    parser.add_argument("--desen", default="*.png", help="karelerin adı (glob)")
    args = parser.parse_args()
    frames = sorted(args.klasor.glob(args.desen))
    if not frames:
        print(f"kare yok: {args.klasor / args.desen}")
        return 1
    count = video(frames, args.cikti, args.hiz, args.tekrar)
    print(f"{args.cikti}: {count} kare, {count / args.hiz:.1f} s, {args.cikti.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
