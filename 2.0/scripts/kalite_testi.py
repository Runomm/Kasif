"""Faz 2'nin kalite testi: pencere boyu, duyarlık, adım ve kamera bilgisi (docs/bilesenler/KALITE_TESTI.md).

python scripts/kalite_testi.py           # bütün yapılandırmalar (~15 dakika)
python scripts/kalite_testi.py --hizli   # her yapılandırmada birkaç pencere (deneme)
python scripts/kalite_testi.py --fp32    # fp32 karşılaştırması da (yavaş)"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.quality import main

if __name__ == "__main__":
    sys.exit(main())
