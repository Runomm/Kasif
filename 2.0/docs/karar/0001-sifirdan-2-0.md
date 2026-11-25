# 0001. 2.0 sıfırdan yazılır, 1.0'a dokunulmaz

- **Durum:** kabul, 2026-11-24
- **Bağlam:** 1.0, zamanla biriken kurallar yüzünden zor anlaşılır hale geldi (düz duvar hayaletleri, VO körlüğü için
  yamalar). Sahibi, her parçası belgelenmiş ve standarda göre test edilmiş temiz bir sistem istiyor.
- **Karar:**
  - Bütün eski sistem `1.0/` klasörüne taşındı (commit `8f3911e`); yeni sistem `2.0/` altında sıfırdan yazılır.
  - 1.0 yalnız arşivdir; 2.0 hiçbir şeyi oradan okumaz.
  - Kayıtlar 2.0'a kopyalanır (`2.0/data/kayitlar`); köprü kodu Faz 1'de kopyalanır.
  - 1.0'ın testlerine ve ölçümlerine güvenilmez.
  - Yeniden ölçüm 1.0'daki bir değeri doğrularsa o değer kullanılır. 1.0'ın bilinen hataları 2.0'ın test senaryosu
    olur.
- **Sonuçlar:**
  - (+) Temiz mimari; her parça açıklanabilir.
  - (−) Bağlantı, kayıt ve arayüz gibi parçalar yeniden yazılır; zaman alır.
