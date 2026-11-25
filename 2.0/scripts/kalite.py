"""Kalite kapısı: stil (ruff), biçim (ruff format), tip denetimi (mypy --strict) ve testler (pytest + kapsam).

Bir faz bu kapıyı geçmeden bitmiş sayılmaz (docs/KALITE.md).
    python scripts/kalite.py           # hepsi: GPU'lu ve yavaş testler dahil
    python scripts/kalite.py --hizli   # GPU istemeyen ve yavaş olmayan testler"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # çıktı bir boruya yönlendirilse de Türkçe harfler bozulmasın
    marks = ["-m", "not gpu and not slow"] if "--hizli" in sys.argv[1:] else []
    steps = [
        ("stil", ["ruff", "check", "."]),
        ("biçim", ["ruff", "format", "--check", "."]),
        ("tip", ["mypy"]),
        ("test", ["pytest", "--cov", "--cov-report=term-missing", *marks]),
    ]
    failed = []
    for name, args in steps:
        print(f"== {name}: {' '.join(args)}", flush=True)
        if subprocess.run([sys.executable, "-m", *args], cwd=ROOT).returncode != 0:
            failed.append(name)
    print("KAPI GEÇTİ" if not failed else "KAPI KALDI: " + ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
