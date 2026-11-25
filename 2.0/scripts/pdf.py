"""HTML sunumu PDF'e çevirir. Edge'in başsız (ekransız) yazdırması kullanılır; ek paket gerekmez (docs/karar/0010).
python scripts/pdf.py docs/sunum/FAZ0.html docs/raporlar/FAZ0.pdf"""

import subprocess
import sys
from pathlib import Path

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")  # bu bilgisayardaki yol


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    if not EDGE.exists():
        print(f"Edge bulunamadı: {EDGE}. Bu dosyadaki EDGE yolunu bu bilgisayara göre güncelleyin.")
        return 1
    source, target = (Path(arg).resolve() for arg in sys.argv[1:])
    command = [str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={target}"]
    subprocess.run([*command, source.as_uri()], check=True, capture_output=True)
    print(f"{target} ({target.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
