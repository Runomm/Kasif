"""Yer istasyonu (docs/bilesenler/ISTASYON.md, ARAYUZ.md): canlı hat, emniyet denetçisi, pilot uyarıları ve pencere.
Kendi kayıtlarımızdan çıkan günlükler data/analiz/istasyon/'ya yazılır (depo dışında: gizlilik).

python scripts/istasyon.py                                # uçuş: pencere açılır; sim kipi ya da köprü oradan seçilir
python scripts/istasyon.py 20261031_000429_514            # kayıt gerçek hızda, pencereyle (drone'suz deneme)
python scripts/istasyon.py 20261031_000429_514 --olc      # ölçüm: pencere yok; ekran kartı yetişiyor mu
python scripts/istasyon.py 20261031_000429_514 --hiz 2    # iki kat hızda (ekran kartını zorlar)
python scripts/istasyon.py --canli 192.168.43.1 --kaydet  # canlı: telefondaki köprüye bağlanır, uçuşu kaydeder"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.panel import main

if __name__ == "__main__":
    sys.exit(main())
