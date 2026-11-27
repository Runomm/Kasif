"""Uçuş kaydı: köprüye bağlanır ve aldığı her şeyi paths.recordings altına yazar (docs/bilesenler/KAYIT.md).

python scripts/kaydet.py 192.168.43.1               # telefonun IP adresi; Ctrl+C ile durur
python scripts/kaydet.py 192.168.43.1 --seconds 60  # 60 s sonra durur"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif.recorder import main

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir boruya yönlendirilse de Türkçe harfler bozulmasın
    sys.exit(main())
