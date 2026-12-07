"""Kayıttaki karelerde kameranın kalkış tahtasına göre yeri (docs/bilesenler/TAHTA.md).

python scripts/tahta_olc.py 20261204_164540_115 --adim 2 --durma 0 80
python scripts/tahta_olc.py 20261204_165344_682 --adim 2 --donus 0 28 190 211"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.board import main

if __name__ == "__main__":
    sys.exit(main())
