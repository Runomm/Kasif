"""Ölçüm aracı: kayıtlardan bağlantı ve zamanlama ölçüleri (docs/bilesenler/OLCUM.md).

python scripts/olc.py                       # bütün kayıtlar; rapor ekrana (Markdown)
python scripts/olc.py --hizli               # bütün kareleri çözme ölçüsü atlanır
python scripts/olc.py 20261105_204347_039   # yalnız bu kayıt"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.measure import main

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir dosyaya yönlendirilse de Türkçe harfler bozulmasın
    sys.exit(main())
