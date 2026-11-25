# 0007. Android köprü korunur ama baştan sona incelenir

- **Durum:** kabul, 2026-11-25
- **Bağlam:** Köprünün tek işi drone ile yer istasyonu arasında veri taşımak. Yeniden yazmak risk getirir, kazanç
  getirmez. Kalite standardı ise onu incelemeden kabul etmeye izin vermez.
- **Karar:**
  - Köprü kodu Faz 1'de 2.0'a kopyalanır; inceleme ve değişiklikler bu kopyada yapılır, 1.0'daki kod arşiv olarak
    kalır. DJI uygulama anahtarı (`local.properties`) git dışında kalır.
  - Köprü baştan sona incelenir: kod, mesaj biçimi, hata durumları, gecikme, titreşim, paket kaybı ve saat
    eşitlemesi.
  - Bulgular düzeltilir; "köprü değişmez" kesin bir kural değildir.
  - Sözleşme testleri yazılır.
- **Şimdiden bilinen bulgular (1.0 kodu):**
  - Komut (9000) ve video (9001) bağlantıları bütün ağ arayüzlerini dinliyor ve kimlik doğrulaması yok. Aynı ağa giren
    herkes drone'a komut gönderebilir.
  - RTSP video sunucusu varsayılan "admin/admin" ile açılıyor.
- **Sonuçlar:**
  - (+) Bilgi güvenliği ve emniyet açıkları kapanır.
  - (−) Köprüde değişiklik, telefon uygulamasının yeniden derlenmesini gerektirir.
