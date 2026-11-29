"""Kamera kalibrasyonu: tahtanın çekildiği kayıttan iç parametreler ve bozulma (docs/bilesenler/KALIBRASYON.md).

python scripts/kalibre.py 20261129_153000_123         # özet ekrana
python scripts/kalibre.py 20261129_153000_123 --yaz   # kalibrasyon/ klasörüne de yazar"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.calibration import main

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir dosyaya yönlendirilse de Türkçe harfler bozulmasın
    sys.exit(main())
