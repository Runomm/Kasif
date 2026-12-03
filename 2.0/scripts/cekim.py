"""Çekim penceresi: köprüye bağlanır; gimbal düğmeleri, kayıt ve tahta denetimi (docs/bilesenler/CEKIM.md).

python scripts/cekim.py 192.168.43.1   # telefonun IP adresi; pencere kapanınca biter"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.capture import main

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir boruya yönlendirilse de Türkçe harfler bozulmasın
    sys.exit(main())
