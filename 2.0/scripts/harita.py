"""Kayıttan harita (docs/bilesenler/HARITA.md, DONGU.md): bir uçuş kaydını kare seçici, zincir, poz grafiği ve döngü
kapama, alt haritalı haritadan geçirir; haritayı data/analiz/harita/'ya yazar (kendi kayıtlarımızın haritası depoya
girmez: gizlilik).

python scripts/harita.py 20261204_165344_682                  # seçici canlı kipte, ToF'la ölçek, döngü kapama
python scripts/harita.py 20261204_165344_682 --kip kayit      # seçici kayıttan kipinde (gevşek)
python scripts/harita.py 20261204_165344_682 --tofsuz         # ToF'la ölçek olmadan (karşılaştırma)
python scripts/harita.py 20261204_165344_682 --dongusuz       # döngü kapamasız: Faz 4'teki tek parça harita
python scripts/harita.py 20261204_165344_682 --pusula --egim  # yön ve eğim çapası (deneme; --capasiz: yüksekliksiz)
python scripts/harita.py 20261204_165344_682 --goster         # bitince haritayı göster
python scripts/harita.py --ac data/analiz/harita/<dosya>.ply  # yazılmış haritayı göster"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.replay import main

if __name__ == "__main__":
    sys.exit(main())
