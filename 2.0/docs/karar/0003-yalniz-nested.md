# 0003. Derinlik ve konum için yalnız DA3 Nested

- **Durum:** kabul, 2026-11-24
- **Bağlam:** 2026-11-24 kıyasında (1.0 kayıtları, dört model) Nested-Giant-Large-1.1 öne çıktı:
  - çok kareli tutarlılıkta en iyi (zemin dışında |ln| 0,018; yukarı bakışta 0,014);
  - metre cinsinden derinlik veriyor;
  - kamera dönüşünü 0,5° hatayla buluyor;
  - her karede zemin istemiyor.

  Bedeli: 3 karelik pencere 0,63 s sürüyor, 4,9 GB bellek istiyor ve lisansı CC BY-NC.
- **Karar:**
  - İlk aşamada derinlik ve konum için yalnız Nested kullanılır.
  - Motor bir arayüzün arkasına konur; ileride başka bir model takmak bir parça değişimi olur.
  - Geliştirme boyunca PyTorch kullanılır; sürüm TensorRT'ye çevrilir. Öneri: Faz 6 başında, böylece sistem testleri
    son motorla koşar.
- **Sonuçlar:**
  - (+) Tek, tutarlı bir derinlik ve konum kaynağı.
  - (−) Saniyede 1–1,5 anahtar kare: ilk aşamada "dur, bak, haritala, ilerle" uçuşu.
  - (−) Ticari üründe lisans yeniden değerlendirilmeli.
- **Güncelleme (2026-12-13, sahibinin kararı):** ticari hedef yok; Kâşif bir okul projesi, CC BY-NC ağırlıklar
  kullanılabilir. TensorRT Faz 6A'da denendi ([MOTOR](../bilesenler/MOTOR.md)): öneri PyTorch'un kalması; karar
  sahibinin sorusuyla bekliyor.
