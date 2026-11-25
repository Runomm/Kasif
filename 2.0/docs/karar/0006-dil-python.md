# 0006. Dil: Python 3.12

- **Durum:** kabul, 2026-11-25
- **Bağlam:** Sahibi en yüksek performans için Rust'ı sordu. Sunumda kodun her yerinin açıklanabilmesi isteniyor.
- **Karar:**
  - Yer istasyonu Python 3.12 ile yazılır; `mypy --strict` tip denetimi uygulanır.
  - Ölçüm bir CPU darboğazı gösterirse sıra şöyledir: önce NumPy ya da PyTorch, sonra Numba, en son yalnız o parça
    Rust (PyO3).
  - Android köprü Kotlin'de kalır.
- **Gerekçe:**
  - Süreyi Nested harcıyor ve Nested ekran kartında çalışıyor. Ölçüldü: CUDA grafı %10, bf16 başlık %10–30 kazandırdı;
    yani süre gerçek GPU hesabı ve dil değiştirmek onu kısaltmaz.
  - DA3, PyTorch ve diğer kütüphaneler Python'da.
  - Python en kolay okunan seçenek.
- **Sonuçlar:**
  - (+) Tek dil; okunur kod.
  - (−) CPU'da sıkı döngüler yavaş kalabilir; ölçümle yakalanır.
