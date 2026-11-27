"""Köprü ile yer istasyonunun ortak gizli anahtarını üretir (docs/bilesenler/KOPRU.md, kimlik doğrulama).

Anahtar bir kez üretilir ve iki git dışı dosyaya yazılır: kasif.local.toml ([bridge] key) ve
android_bridge/local.properties (BRIDGE_KEY). Ekrana yazılmaz. Sonra köprü yeniden derlenip telefona kurulur.

    python scripts/anahtar.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # kasif paketi kurulu değil; src'den okunur
from kasif import config


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir boruya yönlendirilse de Türkçe harfler bozulmasın
    try:
        config.create_bridge_key()
    except (OSError, ValueError) as error:
        print(f"anahtar üretilmedi: {error}")
        return 1
    print("anahtar yazıldı: kasif.local.toml ve android_bridge/local.properties. Köprüyü yeniden derleyip kurun.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
