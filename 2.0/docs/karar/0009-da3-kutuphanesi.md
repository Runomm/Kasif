# 0009. DA3 kütüphanesi: resmî kod, sabit sürüm, yalnız model parçası

- **Durum:** kabul, 2026-11-25
- **Bağlam:** DA3'ün paket tanımı modelin ihtiyacı olmayan ağır paketler istiyor: `xformers` (PyTorch'u
  değiştirebilir), `numpy<2`, `open3d`, `fastapi`, `pycolmap`, `evo`… 1.0'da bu paketler "taklit" modüllerle
  geçiştirilmişti.
- **Karar:**
  - DA3, resmî GitHub deposundan `3d835ec1a5802d64a8b8b15f817a1ab54809bfe4` sürümüne sabitlenip bağımlılıksız kurulur.
  - Yalnız modelin gerçekten kullandığı paketler ayrıca kurulur: torch, einops, addict, omegaconf, safetensors,
    OpenCV.
  - DA3'ün `api.py`'si (dışa aktarma ve görselleştirme zinciri) kullanılmaz; model parçası doğrudan kullanılır.
  - Gaussian Splatting (GS) parçası model yapılandırmasından çıkarılır. `evo` paketini yalnız o parça istiyor; böylece
    ne `evo` ne de `gsplat` gerekir.
  - Taklit paket yoktur. Ortam testi, model kodunun bu paketleri çekmediğini doğrular.
- **Sonuçlar:**
  - (+) Temiz ve tekrarlanabilir ortam (`requirements-lock.txt`).
  - (−) DA3 güncellenirse sürüm elle yükseltilir ve testler yeniden koşulur.
  - GS ileride istenirse bu karar yeniden açılır.
