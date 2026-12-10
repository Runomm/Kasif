"""Veri testi: bütün veri seti dizilerinde canlı katmanın penceresi (docs/bilesenler/VERI_TESTI.md).

python scripts/veri_testi.py                  # bütün diziler, 3 karelik pencere
python scripts/veri_testi.py --hizli          # her dizide birkaç pencere (deneme)
python scripts/veri_testi.py --dizi eth3d     # yalnız adında "eth3d" geçen diziler
python scripts/veri_testi.py --boy 3 6        # 3 ve 6 karelik pencereler
python scripts/veri_testi.py --zincir --olcek --dongu --harita  # zincir, döngü kapama ve alt haritalı harita"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.datasets import main

if __name__ == "__main__":
    sys.exit(main())
