"""Kâşif 2.0: drone kamerasından derinlik, konum ve harita çıkaran yer istasyonu.

Plan ve mimari: docs/PLAN.md · kararlar: docs/karar/ · kalite hedefleri: docs/KALITE.md · terimler: docs/SOZLUK.md"""

import os

# Numpy'ın doğrusal cebiri (OpenBLAS) bu bilgisayarda çok iş parçacığıyla ~25 kat yavaş: poz grafiğinin 600 × 600'lük
# çözümü varsayılan 24 iş parçacığıyla 207 ms, tek iş parçacığıyla 8 ms (2026-12-11 ölçümü; ISTASYON.md). Ayar numpy
# yüklenmeden okunur; dışarıdan verilmişse dokunulmaz. Nested'in süreci torch'un kendi kitaplığını kullanır, etkilenmez.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
