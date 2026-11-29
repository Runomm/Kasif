"""Kalibrasyon tahtasını baskıya hazırlar: A4 bir PDF, tahta gerçek ölçüsünde (docs/bilesenler/KALIBRASYON.md).

    python scripts/tahta.py

PDF, kayıt klasörünün yanına yazılır (data/tahta; git dışı). %100 ölçekle ("gerçek boyut") basılmalı: yazıcı sayfayı
sığdırmak için küçültürse kareler küçülür (1.0'da 30 mm, 28 mm çıkmıştı). Basınca 5 karenin uzunluğu yatayda ve
dikeyde cetvelle ölçülür; ikisi eşit olmalı (KALIBRASYON.md, "Nasıl yapılır")."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # kasif paketi kurulu değil; src'den okunur

from kasif import calibration, config  # noqa: E402

PAGE = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>Kâşif kalibrasyon tahtası</title>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  html, body {{ margin: 0; width: 210mm; height: 297mm; font-family: Arial, sans-serif; }}
  .note {{ position: absolute; top: 4mm; left: 15mm; width: 180mm; font-size: 7.5pt; line-height: 1.25; }}
  .board {{ position: absolute; top: 13.5mm; left: 15mm; width: {width}mm; height: {height}mm; overflow: visible; }}
  .scale {{ position: absolute; left: 6mm; top: 98.5mm; width: 2mm; height: 100mm; background: #000; }}
  .label {{ position: absolute; left: 1mm; top: 201mm; font-size: 6.5pt; }}
</style></head><body>
<div class="note">Kâşif kalibrasyon tahtası: {columns} × {rows} kare, kare {square:.0f} mm, ArUco DICT_5X5_100.
%100 ölçekle (gerçek boyut) basın; sonra 5 karenin uzunluğunu yatayda ve dikeyde cetvelle ölçün: ikisi de
{five:.0f} mm olmalı. Soldaki çizgi 100 mm.
Düz, sert bir kartona kabarcıksız yapıştırın.</div>
<svg class="board" viewBox="0 0 {width} {height}"><path d="{path}"/></svg>
<div class="scale"></div><div class="label">100 mm</div>
</body></html>
"""


def main() -> int:
    folder = config.load().recordings.parent / "tahta"
    folder.mkdir(parents=True, exist_ok=True)
    columns, rows = calibration.SQUARES
    square = calibration.SQUARE_MM
    # tahta resim değil çizim: tek bir yol, içinde her siyah dikdörtgen; 1 birim = 1 mm. Stildeki "overflow: visible"
    # gerekli: Edge kutuyu tam piksele yuvarlayıp çizimin sağ ve alt kenarını ~0,1 mm kırpıyordu.
    path = "".join(
        f"M{left:.4f} {top:.4f}H{right:.4f}V{bottom:.4f}H{left:.4f}Z"
        for left, top, right, bottom in calibration.board_rectangles()
    )
    page = PAGE.format(
        width=f"{columns * square:g}",
        height=f"{rows * square:g}",
        path=path,
        columns=columns,
        rows=rows,
        square=square,
        five=5 * square,
    )
    html = folder / "tahta.html"
    html.write_text(page, encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "pdf.py"), str(html), str(folder / "tahta.pdf")], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
