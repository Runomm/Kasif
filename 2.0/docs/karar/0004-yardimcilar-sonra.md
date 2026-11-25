# 0004. Yardımcı algılayıcılar çekirdekten sonra gelir

- **Durum:** kabul, 2026-11-25
- **Bağlam:** Sahibi önce çekirdeği sağlamlaştırmak istiyor: derinlik, konum, harita ve döngü kapama. Yardımcılar
  çıkarılmıyor; son üründe yer alacaklar.
- **Karar:**
  - **IMU:** gerektiğinde, koşulsuz güvenmeden kullanılır.
    - Eğim (yerçekimi) güvenilir, pusula zayıftır.
    - Her uçuşta Nested'in dönüşüyle karşılaştırılır; fark büyürse "IMU şüpheli" uyarısı verilir.
    - Uçuş öncesinde pusula kalibrasyonu, uçuş sonunda tutarlılık raporu.
  - **VO:** ana konum kaynağı değil, hızlı yardımcı. Nested'in 0,6 saniyelik aralarını doldurur; desenli zemin
    göründüğünde çalışır.
  - **GRNS (uydu görüntüsü):** açık havada ve yeterli irtifada; IMU kullanımı oturduktan sonra eklenir.
  - **Kalkış tahtası:** sisteme girdi olarak son üründe kullanılır. Geliştirmede yalnız ölçü aletidir
    ([0008](0008-olcum-ve-gercek-deger.md)).
  - **Street View / Mapillary ile yer tanıma:** fikir olarak not edildi.
- **Sonuçlar:**
  - (+) Kaymanın ham değeri, yardımcılar olmadan ölçülebilir.
  - (−) VO ve Nested ikisi de kameraya baktığı için karanlıkta, bulanık karede ve desensiz yüzeyde birlikte düşer.
    Bağımsız güvence IMU'dan gelir.
