"""Son haritayı Gaussian splatting'le çizer (kasif.splat; docs/bilesenler/GORSEL.md).

python scripts/splat.py ../data/veri_testi/<an>/gorsel/<dizi>             # 7000 adım
python scripts/splat.py ../data/veri_testi/<an>/gorsel/<dizi> --adim 3000  # daha kısa

Önce veri testinin görselleştirme kaydı gerekir: python scripts/veri_testi.py --zincir --gorsel --dizi <dizi>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.splat import main

if __name__ == "__main__":
    sys.exit(main())
