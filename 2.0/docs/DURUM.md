# Durum

> Canlı dosya: her oturumun sonunda güncellenir. Son güncelleme: 2026-11-25, Claude (Opus 5.5).

## Özet

- **Faz 0 (Temel):** bitti; commit'lendi, `main`'e birleştirildi ve GitHub'a gönderildi.
- **Sıradaki:** Faz 1, kaynak ve kayıt.
- **1.0 yalnız arşiv:** 2.0 hiçbir şeyi 1.0'dan okumaz. Kayıtlar `2.0\data\kayitlar`'a kopyalandı; köprü kodu Faz 1'de
  kopyalanacak.

## Git

- **Asıl klasör:** `C:\Projects\DroneHaritalama`, `main` dalında. `main`, 1.0 taşımasını (`8f3911e`) ve Faz 0
  commit'ini içeriyor; ikisi de GitHub'a gönderildi (2026-11-25). Kesin commit kimlikleri için `git log`.
- **Oturum çalışma kopyası:** `.claude\worktrees\peaceful-ptolemy-c9a182`, `claude/droneharitalama-devam-cbdb18` dalında.
  Faz 0 sonunda bu dal `main` ile aynı.
- **Kural:** yeni iş bir dalda commit'lenir ve sahibinin onayıyla `main`'e birleştirilir. Her push için ayrıca onay
  alınır.
- **Git dışı:** `2.0\.venv`, `2.0\models`, `2.0\data`, `2.0\kurulum.log` ve `2.0\kasif.local.toml`. Bunları 2.0'ın
  `.gitignore`'u ve yerel hariç tutma listesi dışarıda tutar.

## Fazlar

| Faz | Durum | Rapor |
|---|---|---|
| 0. Temel | Bitti; GitHub'da | [FAZ0.md](raporlar/FAZ0.md), [FAZ0.pdf](raporlar/FAZ0.pdf) |
| 1. Kaynak ve kayıt | Sırada | — |
| 2. Nested motoru | Bekliyor | — |
| 3. Konum | Bekliyor | — |
| 4. Harita (4a–4c) | Bekliyor | — |
| 5. Döngü kapama (5a–5b) | Bekliyor | — |
| 6. Sistem ve uçuş | Bekliyor | — |

## Faz 1 işleri

- [ ] Köprü kodunun 2.0'a kopyalanması. DJI uygulama anahtarı (`local.properties`) git dışında kalır.
- [ ] Köprünün baştan sona incelenmesi: kod, mesaj biçimi, hata durumları. Bilinen bulgular: kimlik doğrulamasız
  9000 ve 9001 bağlantıları, admin/admin RTSP ([karar 0007](karar/0007-kopru-incelemesi.md)).
- [ ] Kayıt biçimini (`2.0\data\kayitlar`) okuyan kaynak ve canlı köprü kaynağı; ikisi aynı arayüzle.
- [ ] Zaman hizalama; gecikme, titreşim ve paket kaybı ölçümü.
- [ ] Kamera kalibrasyonunun yeniden yapılması.
- [ ] PyAV'ın ortama eklenmesi (ilk kullanılacağı yer).
- [ ] Faz 1 raporu (Markdown) ve PDF sunumu.

## Sahibin kararını bekleyenler

Şu an yok. Faz 1'e başlamak için sahibinin onayı beklenir.

## Hatırlatmalar

- Tahta basılırken bir karenin kenarı cetvelle ölçülecek. 1.0'da 30 mm tasarlanmış, yazıcı 28 mm basmıştı.
- Faz 3: cetvel ya da mezura gerekecek. Veri setleri (TUM RGB-D, EuRoC, TartanAir V2) indirilmeden önce boyutlarıyla
  onay alınacak.
- TensorRT dönüşümü: önerilen zaman Faz 6'nın başı. DA3'ün `@torch.jit.script` işlevi (`affine_inverse`) dışa
  aktarmayı zorlayabilir; o zaman düz bir Python sürümüyle değiştirilir.
- İnce engel testi (sopa, kablo): test aşamasının ölçütlerinden biri olacak.
- Eski oturum klasörü `1.0\.claude\worktrees\droneharitalama-devam-cbdb18` arşiv olarak kalıyor; silinmeyecek.
  Sahibinin kuralı: 1.0'ın içindeki bir kopya, orijinalinin birebir aynısıysa silinir; farkı varsa arşiv olarak kalır.
  Bu kopyada başka yerde bulunmayan üç şey var:
  - 1.0'ın güncel devir notu (`docs\DEVIR.md`, §5.2 derinlik modeli kıyası dahil);
  - `.scratch` altındaki üç araç klasörü (`3b-yeniden-tasarim`, `doppler-navigasyon`, `temizlik`);
  - farklı tarihli bir bilgi grafiği.

  İçinde boşa düşmüş bir junction (`ground_station\models`) olduğu için klasörde özyinelemeli silme komutu
  çalıştırılmaz.

## Oturum günlüğü

| Tarih | Model | Ne yapıldı |
|---|---|---|
| 2026-11-24 | Claude (Opus 5.5) | Derinlik modeli kıyası (1.0'ın DEVIR.md'si, §5.2); 1.0 ve 2.0 ayrımı; plan, mimari şemaları, haritalama karşılaştırması, kararlar. |
| 2026-11-25 | Claude (Opus 5.5) | 1.0 taşıması commit'lendi (`8f3911e`). Faz 0: iskelet, sanal ortam, Nested ağırlığı, belgeler, kalite kapısı. AGENTS.md, CLAUDE.md, DURUM.md eklendi. Kayıtlar 2.0'a kopyalandı. Rapor biçimine karar verildi (Markdown ve PDF sunum); Faz 0 PDF sunumu hazırlandı. Faz sonu öz denetimi: ayar okuyucuya iki hata denetimi ve iki test, kökte README. Faz 0 commit'lendi, `main`'e birleştirildi, GitHub'a gönderildi. |
