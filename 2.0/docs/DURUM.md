# Durum

> Canlı dosya: her oturumun sonunda güncellenir. Son güncelleme: 2026-11-27, Claude (Opus 5.5).

## Özet

- **Faz 0 (Temel):** bitti; commit'lendi, `main`'e birleştirildi ve GitHub'a gönderildi.
- **Şu an:** Faz 1, kaynak ve kayıt. Alt plan ve durumu aşağıda, "Faz 1 işleri"nde.
- **1.0 yalnız arşiv:** 2.0 hiçbir şeyi 1.0'dan okumaz. Kayıtlar `2.0\data\kayitlar`'a, köprü kodu
  `2.0\android_bridge`'e kopyalandı.

## Git

- **Asıl klasör:** `C:\Projects\DroneHaritalama`, `main` dalında. `main`, 1.0 taşımasını (`8f3911e`) ve Faz 0
  commit'ini içeriyor; ikisi de GitHub'a gönderildi (2026-11-25). Kesin commit kimlikleri için `git log`.
- **Oturum çalışma kopyası:** `.claude\worktrees\peaceful-ptolemy-c9a182`, `claude/droneharitalama-devam-cbdb18` dalında.
  Faz 0 sonunda bu dal `main` ile aynıydı. Faz 1'in buraya kadarki işi (madde 1–9 ve masa testi araçları) bu dalda
  commit'lendi (2026-11-27, sahibinin isteğiyle); `main`'e birleştirilmedi. Bu dal GitHub'a hiç gönderilmedi.
  GitHub'da yalnız `main` ve 1.0 döneminden kalma `claude/desktop-hud-motor-camera` dalı var (2026-11-26'da
  denetlendi).
- **Kural:** yeni iş bir dalda commit'lenir ve sahibinin onayıyla `main`'e birleştirilir. Her push için ayrıca onay
  alınır.
- **Git dışı:** `2.0\.venv`, `2.0\models`, `2.0\data`, `2.0\kurulum.log` ve `2.0\kasif.local.toml`. Bunları 2.0'ın
  `.gitignore`'u ve yerel hariç tutma listesi dışarıda tutar.

## Fazlar

| Faz | Durum | Rapor |
|---|---|---|
| 0. Temel | Bitti; GitHub'da | [FAZ0.md](raporlar/FAZ0.md), [FAZ0.pdf](raporlar/FAZ0.pdf) |
| 1. Kaynak ve kayıt | Sürüyor | — |
| 2. Nested motoru | Bekliyor | — |
| 3. Konum | Bekliyor | — |
| 4. Harita (4a–4c) | Bekliyor | — |
| 5. Döngü kapama (5a–5b) | Bekliyor | — |
| 6. Sistem ve uçuş | Bekliyor | — |

## Faz 1 işleri

Çıkış ölçütü (PLAN): sözleşme testleri geçer; gecikme, kayıp ve saat eşitlemesi ölçülmüş; kalibrasyon raporu var.
KALITE ayrıca köprüde kimlik doğrulamasını istiyor; G1–G3 kapanmadan kapı geçmez.

1. [x] Köprü kodu `2.0/android_bridge`'e kopyalandı: git'in izlediği 20 dosya, birebir. `local.properties`
   (DJI anahtarı) git dışında; `android_bridge/.gitignore` ve yerel hariç tutma listesi onu dışarıda tutuyor.
2. [x] Köprü incelemesi: [KOPRU.md](bilesenler/KOPRU.md). İçinde iletişim sözleşmesi, 12 bulgu (G1–G3, K1–K9) ve
   kayıtlardan ön ölçümler var.
3. [x] PC tarafı sözleşme: `kasif.protocol` ve sözleşme testleri ([ILETISIM.md](bilesenler/ILETISIM.md)). Testler
   sabitleri ve video başlığının düzenini doğrudan köprünün `Protocol.kt` dosyasından okuyup karşılaştırıyor.
4. [x] Kayıt okuyucu: `kasif.recording` ve testleri ([KAYIT.md](bilesenler/KAYIT.md)). Paketler video dosyasından
   `frames.csv`'deki bayt sayılarıyla birebir ayrılıyor. 37 kaydın hepsi uyarısız okunuyor; 21 video kaydında her
   paket tam bir kare (her paketi tarayan `slow` testi).
5. [x] PyAV 19.0.2 kuruldu (kilit dosyasında) ve kod çözücü yazıldı: `kasif.decoder`
   ([COZUCU.md](bilesenler/COZUCU.md)). 111 922 paketin hepsi hemen tek kare veriyor; bekletme, hata ve B-kare yok;
   kare başına 2 ms. Kareler paketlere `pts` = paket numarası ile eşleniyor.
   - Bulgu: akışın ortasında bir P-kare kaybolursa FFmpeg sonraki kareleri hatasız ve işaretsiz, ama bozuk çözüyor.
     Kayıtlarda hiç olmamış (`frame_num` sayacı atlamıyor); risk drone ile kumanda arasındaki radyoda.
6. [x] Ortak kaynak, kayıp kare koruması ve sahte köprü: `kasif.source`, `kasif.live`, `kasif.h264`, `kasif.guard`,
   `kasif.fake_bridge` ([KAYNAK](bilesenler/KAYNAK.md), [KORUMA](bilesenler/KORUMA.md),
   [SAHTE_KOPRU](bilesenler/SAHTE_KOPRU.md)).
   - Kayıt ve canlı köprü aynı kare akışını veriyor. Her karede numara ve zaman, türü, kullanılabilir mi, o anki
     açılar ve görüntü var.
   - Koruma drone'un fişini (`frame_num`) okuyor:
     - fiş atlarsa ya da 0,5 s'den uzun boşluktan sonra I-kare gelmezse, sonraki I-kareye kadar kareler kullanılmıyor;
     - kayıplar sayılıyor ve günlüğe yazılıyor.
   - Sessiz bozulma drone'un kendi akışında gösterildi.
   - Canlı kaynak: 0,5 s'de bir ping (bekçi ve saat farkı), yeniden bağlanma. Bunlar sahte köprüyle hata
     enjeksiyonu yapılarak denendi.
   - Düzeltme: önceki belgelerde "P-kareden önceki en uzun boşluk 445 ms" yazıyordu; doğrusu 2,5 s. Boşluk kuralı bu
     yüzden bir kayıtta 26 kareyi gereksiz yere atıyor (%0,02). Güvenli yönde bir bedel; KORUMA.md'de yazılı.
7. [x] Kayıt cihazı: `kasif.recorder` ([KAYIT](bilesenler/KAYIT.md)). Komut: `scripts\kaydet.py <IP>` (`kasif`
   paketi sanal ortama kurulu değil; `python -m kasif...` çalışmaz).
   - 1.0'ın biçimini yazar; `clock.jsonl`'a her pong'un ham örneği girer, `meta.json`'da `writer: kasif 2.0`.
     `frames.csv`'de ek bir sütun var: köprünün sıra numarası (`seq`); okuyucu 1.0'ın sütunsuz kayıtlarını da okur.
   - Canlı kaynağın kontrol ve video iş parçacıkları aldıkları anda yazar; okuyan taraf hiç okumasa da kayıt eksiksiz
     (test). Her satır ve kare hemen teslim edilir; çökmede en çok son satır gider.
   - Disk dolarsa kayıt durur, canlı kaynak sürer. Yaz-oku testi: kayıttan oynatılan kareler canlıdakilerle aynı.
8. [ ] Ölçüm aracı ve masa testi. **Kayıtlardan yapılan kısım ve masa testinin araçları bitti; masa testi drone'la
   yapılacak.**
   - Araç: `kasif.measure`, `scripts\olc.py` ([OLCUM](bilesenler/OLCUM.md)). Gecikme, titreşim, kayıp, saat kayması,
     çözme ve video–telemetri farkı; geçici betiklerin sayılarını yeniden üretiyor. Sonuçlar OLCUM.md'de.
   - Bulgu: kare, aynı anın telemetrisinden 95–190 ms geç damgalanıyor. Her seansın içinde tutarlı ve uçuş boyunca
     kaymıyor, seanstan seansa değişiyor; nedeni bilinmiyor.
   - Sahibinin istekleri (2026-11-27): uyarlanır çözüm hemen; her kalkışta kalibrasyon; uçarken en geç 60 s'de bir
     ölçüm, mümkünse gimbalsiz. Kaynak farkı uçarken öğreniyor: `kasif.lag` ([FARK](bilesenler/FARK.md)).
     - Kamera her döndüğünde o dönüşün farkı ölçülür: gimbal taraması, önüne bakarken gövde dönüşü (görüntü kayar),
       aşağı bakarken gövde dönüşü (görüntü döner; köşe izlemeyle, gimbalsiz). Yerdeki ölçümler dağınık çıktığı için
       yalnız uçarken.
     - Fark, bu uçuşta son 5 kabul edilen ölçümün medyanı. Her kalkışta yeniden öğrenilir; durum satırı o zaman
       "gimbali bir kez aşağı yukarı oynatın", son ölçüm 60 s'den eskiyse "dönüş gerekli" der.
     - Gerçek kayıtlarda: aşağı bakarken dönüşler 49 ölçüm ekledi, önceden ölçülemeyen üç seans ölçülüyor. Tahminci
       altı seansta ölçüm aracından en çok 5 ms, ikisinde 13–15 ms ayrı (seans içi saçılma kadar).
   - PC saati kesinleşti: Python 3.12'nin `time.time()`'ı Windows'ta 15,6 ms adımla ilerleyebiliyor; `live.now_ms`
     artık kesin sayaçla ilerliyor ([KAYNAK](bilesenler/KAYNAK.md)).
   - Masa testinin araçları hazır ([MASA](bilesenler/MASA.md)): `scripts\kaydet.py <IP> --masa` önce 60 s ekranı
     yanıp söndürür (kamera ekrana bakar), sonra gimbal taraması için kayıt sürer; `scripts\olc.py <kayıt>` kameradan
     köprüye ve PC'ye gecikmeyi, farkı ve telemetrinin kendi gecikmesinin üst sınırını yazar. Sentetik testte bilinen
     gecikme bir kare aralığı içinde bulunuyor.
   - Kalan: masa testi drone'la. Önce köprünün yeni sürümü telefona kurulmalı (madde 9). Köprü yeniden başlatılıp
     ikinci bir masa testi: telemetri gecikmesi seanslar arasında sabit mi?
9. [ ] Köprü düzeltmeleri: **kod yazıldı, derlendi (APK dahil), Kotlin testleri geçti (10/10); telefonda denenmedi.**
   Ayrıntı: [KOPRU.md](bilesenler/KOPRU.md), "Düzeltmeler".
   - Sözleşme sürüm 2. PC tarafı (`kasif.protocol`, `kasif.live`), sahte köprü ve testler birlikte güncellendi; PC
     artık 1.0'ın telefondaki köprüsüyle konuşmaz ("köprü güncellenmeli" der).
   - G3: RTSP kaldırıldı.
   - G1, G2: sorgu-yanıt (HMAC-SHA256), doğrulanmamış bağlantı yer tutamaz, video yalnız doğrulanmış adrese, yalnız
     yerel ağdan bağlantı (özel adres + aynı alt ağ; mobil veri /32 geçemez). Anahtar: `scripts\anahtar.py`.
     - Claude'un eklemesi: köprü de kanıtlar (hello'da). PC, anahtarı bilmeyen bir cihazın verisine güvenmez.
   - K7: her video istemcisinin kendi kuyruğu. K2, K3 (15 kare), K6, K8 (64 KB), K9 düzeltildi.
   - Kural 4: köprünün sıra numarası video başlığında; PC boşlukları sayar (`bridge_dropped`), kayıt `seq` sütununa
     yazar.
   - `ProtocolTest.kt` 10 teste çıktı; kimlik kanıtının örneği Python testiyle ortak. 2026-11-26'da hepsi geçti;
     derleyici uyarısı yok.
   - **Kalan (derleme günü, sahibiyle):** aşağıda, "Sahibin kararını bekleyenler".
10. [ ] Kamera kalibrasyonu: tahta basılır, bir karenin kenarı cetvelle ölçülür; kalibrasyon raporu.
11. [ ] Faz 1 raporu, PDF sunumu ve kalite kapısı. Sahibinin isteği: KAYNAK.md'deki "her karede şunlar var" tanımı
    rapora ve sunuma girecek.

## Sahibin kararları (2026-11-27)

- Video–telemetri farkı için uyarlanır çözüm hemen; Faz 3'ü bekletecek bir zorunluluk yoktu. Uygulandı (madde 8).
- Her kalkışta gimbal bir kez aşağı yukarı oynatılır, fark yeniden kalibre edilir. Uygulandı: tahminci her kalkışta
  yeniden öğrenir; durum satırı taramayı ister; şimdilik pilot yapar. Faz 6'da komutlarla otomatik ([PLAN](PLAN.md)).
- Uçarken fark en geç 60 s'de bir yeniden ölçülür, mümkünse gimbalsiz (gimbal uçuşta haritalamaya lazım). Uygulandı:
  kamera aşağı bakarken gövde dönüşü de gimbalsiz ölçülüyor; son ölçüm 60 s'den eskiyse durum satırı uyarır. Faz
  6'da otonom uçuş o zaman kısa bir gövde dönüşü ekler.
- Sıra: önce masa testi araçları ve fark iyileştirmeleri; commit, köprünün telefona kurulması ve masa testi sonra.

## Sahibin kararları (2026-11-26)

- RTSP kaldırılacak; kaldırıldı (madde 9). Kimlik doğrulama önerisi onaylandı; uygulandı, telefonda denenmedi.
- Masa testine ve kalibrasyona takılana kadar öteki işlere devam edilecek.
- Kayıp kare koruması şart; uygulandı (madde 6).

## Sahibin kararını bekleyenler

- **Köprünün de kanıtlaması:** sahibinin onayladığı öneride yalnız PC kimliğini kanıtlıyordu. Claude, köprünün de
  kanıtlamasını ekledi: PC, anahtarı bilmeyen bir cihazın telemetrisine ve görüntüsüne güvenmesin. Sahibine bildirildi;
  itiraz ederse çıkarılır.

- **Saat eşitlemesi:** sahibinin görüşü: "saat kaymasından etkilenen bileşen yoksa yarım saniyede bir sormaya gerek
  yok". Ona sunulan gerekçe:
  - Ping köprünün bekçisi için zaten şart; saat farkı ona eklenen tek bir sayı.
  - Saat farkını kullanacak bileşenler var: kayıt cihazı, ölçüm aracı, gecikme telafisi (KAYNAK.md'de listeli).

  Sahibi aksini söylemezse böyle kalıyor.
- **Masa testi ve kalibrasyon (madde 8 ve 10):** acil değil. Yalnız Faz 1'i kapatmak bunları bekliyor. Sahibi drone
  yanındayken yapacak. Köprünün yeni sürümünü telefona kurmak için de telefon, video denemesi için drone ve kumanda
  gerekir; ikisi aynı güne konabilir.
- **Derleme günü (madde 9'un kalanı), sırayla:**
  1. Bu dal commit'lenip asıl klasördeki dala birleştirilir (sahibinin onayıyla). Commit yapıldı (2026-11-27);
     birleştirme bekliyor.
  2. `2.0\android_bridge\local.properties` yok: 1.0'daki dosya (DJI anahtarı, `sdk.dir`) oraya kopyalanır. Dosya
     yazdırılmaz, commit'lenmez.
  3. `2.0` klasöründe `.venv\Scripts\python scripts\anahtar.py`: anahtarı iki git dışı dosyaya yazar.
  4. [x] Gradle bağımlılıkları indirildi (2026-11-26, sahibinin onayıyla): 378 MB, `~\.gradle` önbelleğinde. Kaynak
     Google Maven ve Maven Central. Android SDK'da gereken parçalar zaten vardı.
  5. [x] Derleme denendi (çalışma kopyasında, anahtarsız): Kotlin testleri 10/10 geçti, APK derlendi. O APK anahtarsız;
     kurulmaz. Gerçek APK 1–3. adımlardan sonra asıl klasörde derlenir (`gradlew assembleDebug`, önbellekten, ~20 s) ve
     telefona kurulur.
  6. Drone'la: `scripts\kaydet.py <telefonun IP'si>`; el sıkışma, video ve sıra numarası gerçek köprüde denenir.

## Hatırlatmalar

- Tahta basılırken bir karenin kenarı cetvelle ölçülecek. 1.0'da 30 mm tasarlanmış, yazıcı 28 mm basmıştı.
- Faz 3: cetvel ya da mezura gerekecek. Veri setleri (TUM RGB-D, EuRoC, TartanAir V2) indirilmeden önce boyutlarıyla
  onay alınacak.
- TensorRT dönüşümü: önerilen zaman Faz 6'nın başı. DA3'ün `@torch.jit.script` işlevi (`affine_inverse`) dışa
  aktarmayı zorlayabilir; o zaman düz bir Python sürümüyle değiştirilir.
- İnce engel testi (sopa, kablo): test aşamasının ölçütlerinden biri olacak.
- Gecikme telafisi (sahibinin önerisi) PLAN.md'ye eklendi. Kameradan karar anına kadar ~1 s; telafi otonom uçuş için
  şart. Karenin yaşı = telemetrinin kendi gecikmesi (masa testi) + o uçuşun farkı ([MASA](bilesenler/MASA.md)).
- 60 kare/s fikri: Mini 3'ün canlı görüntüsü DJI'ın belirtimine göre 720p/30. Kamera SD karta 60 kare/s çekebiliyor
  ama canlı aktarım 30. Net kare seçimi zaten planda (kare seçici: netlik + yeni bakış); 30 kare/s'den saniyede 1–2 kare
  seçilecek.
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
| 2026-11-25 | Claude (Opus 5.5) | Faz 1 başladı. Köprü 2.0'a kopyalandı ve incelendi: KOPRU.md'de sözleşme, 12 bulgu ve kayıtlardan ön ölçümler var. `kasif.protocol` ve `kasif.recording` testleriyle yazıldı; `paths.recordings` ayarı eklendi; sözlüğe 13 terim girdi. Video anlamındaki "anahtar kare" için "I-kare" terimine geçildi. Tam kapı geçti (69 test, kapsam %100). Commit yok. Sıradaki: PyAV onayı, sonra madde 5. |
| 2026-11-26 | Claude (Opus 5.5) | Sahibinin onayıyla PyAV 19.0.2 kuruldu. Kod çözücü (`kasif.decoder`) yazıldı ve bütün kayıtlarda ölçüldü: her paket hemen tek kare, bekletme ve hata yok, 2 ms. Sessiz bozulma riski bulundu ve `frame_num` ile kayıtlarda olmadığı gösterildi. 1.0'ın "düşük gecikme" bayrağı sınandı, etkisiz; kullanılmadı. Kapı geçti (78 test, kapsam %100). Commit yok. Sıradaki: madde 6. |
| 2026-11-26 | Claude (Opus 5.5) | Sahibinin soruları yanıtlandı: RTSP, kimlik doğrulama, I/P-kare, sessiz bozulma, saat kayması, kaynak tasarımı; iki açıklama şeması çizildi. Kararlar ve açık sorular buraya yazıldı. Sahibi kayıp kareye karşı korumayı şart koştu. Yanlışlıkla çalıştığı söylenen `/create-pr` iz bırakmamış: commit, push ve PR yok. Kod değişmedi. |
| 2026-11-26 | Claude (Opus 5.5) | Sahibinin kararları: RTSP kaldırılacak, kimlik doğrulama onaylandı, masa testine takılana kadar devam. Madde 6 bitti: fiş okuyucu (`kasif.h264`), kayıp kare koruması (`kasif.guard`), ortak kaynak (`kasif.source`), canlı kaynak (`kasif.live`), sahte köprü (`kasif.fake_bridge`); belgeleri KAYNAK, KORUMA, SAHTE_KOPRU. Sessiz bozulma drone'un kendi akışında gösterildi. 16 karelik gizli kayıp boşluk kuralıyla yakalanıyor (%99,96). Yanlış bir sayı düzeltildi: P-kareden önceki en uzun boşluk 445 ms değil, 2,5 s. Gecikme telafisi PLAN'a eklendi. Kapı geçti (136 test, kapsam %99). Commit yok. Sıradaki: madde 7 (kayıt cihazı), sonra 9'un kodu. |
| 2026-11-26 | Claude (Opus 5.5) | Madde 7 bitti: kayıt cihazı (`kasif.recorder`, `scripts\kaydet.py`); kayıt canlı kaynağın alıcı iş parçacıklarında yazılıyor, yaz-oku testi geçiyor. Madde 9'un kodu yazıldı: sözleşme sürüm 2 (iki yönlü HMAC sorgu-yanıt, yalnız yerel ağ, video yalnız doğrulanmış adrese, köprünün sıra numarası), RTSP kaldırıldı, K2/K3/K6/K7/K8/K9; PC tarafı, sahte köprü, belgeler birlikte. Anahtar üretici `scripts\anahtar.py`. Kotlin derlenmedi ve testleri çalıştırılmadı (Gradle bağımlılıkları yok; indirme onayı derleme gününe). Tam kapı geçti (181 test, yavaş ve GPU dahil); son küçük değişiklikten sonra hızlı kapı da geçti (179 test); kapsam %99. Commit yok. Sıradaki: derleme günü (yukarıdaki liste) ya da madde 8'in kayıtlardan yapılabilen kısmı. |
| 2026-11-26 | Claude (Opus 5.5) | Sahibinin kararı: köprünün kurulumu ve denemesi drone gününe ertelendi. Madde 8'in kayıtlardan yapılan kısmı bitti: ölçüm aracı (`kasif.measure`, `scripts\olc.py`) gecikme, titreşim, kayıp, saat kayması, çözme ve video–telemetri farkını ölçüyor; sonuçlar OLCUM.md'de. Bulgu: kare, aynı anın telemetrisinden 95–185 ms geç damgalanıyor (seansa göre değişiyor); kaynak açıları artık damga − 140 ms'den alıyor. `Recording.payloads` bir aralıktan okuyabiliyor; test yardımcılarına dokulu kayan sahne eklendi. Gradle indirmesinin boyutu ölçüldü (~350–450 MB). Tam kapı geçti (201 test, yavaş ve GPU dahil; kapsam %99). Commit yok. Sıradaki: Kotlin derlemesi için indirme onayı ya da masa testine hazırlık. |
| 2026-11-26 | Claude (Opus 5.5) | Sahibinin onayıyla Gradle bağımlılıkları indirildi (378 MB; Google Maven, Maven Central). Köprü çalışma kopyasında derlendi: Kotlin derleyicisi uyarısız, `ProtocolTest.kt` 10/10, anahtarsız APK derlendi (kurulmaz). JDK 25 ve AGP 8.13.1 birlikte çalışıyor. Commit yok. Sıradaki: masa testine hazırlık ya da drone günü (DURUM'daki liste, 1–3 ve 6. adımlar). |
| 2026-11-27 | Claude (Opus 5.5) | Sahibinin isteği: video–telemetri farkı için uyarlanır çözüm hemen (Faz 3'ü bekleten bir zorunluluk yoktu). `kasif.lag` yazıldı: kaynak farkı uçarken, kamera her döndüğünde öğreniyor (son 5 kabul edilen ölçümün medyanı; kabul: r ≥ 0,8 ve 0–400 ms; yalnız drone havadayken: 5 Kasım kaydında inişten sonraki dağınık ölçümler tahmini 160'tan 80 ms'ye çekiyordu, `flying` kuralıyla düzeldi). Ölçüm aracı aynı hesabı kullanıyor. Gerçek kayıtlar kaynaktan oynatıldı: tahminci her seansta ölçüm aracıyla aynı farka varıyor (FARK.md). Kayıt cihazının durum satırı güncel farkı gösteriyor. Masa testine öneri ve kalkıştan sonra gimbal taraması önerisi yazıldı. Tam kapı geçti (214 test, yavaş ve GPU dahil; kapsam %99). Commit yok. Sıradaki: masa testine hazırlık (drone gerekmez) ya da commit. |
| 2026-11-27 | Claude (Opus 5.5) | Sahibinin kararları: her kalkışta fark kalibrasyonu; uçarken en geç 60 s'de bir ölçüm, mümkünse gimbalsiz; önce araçlar, commit ve köprü kurulumu sonra. Kayıtlarda bulundu: gövde dönüşlerinin çoğu kamera aşağı bakarken yapılmış ve kullanılamıyordu. `kasif.lag`: köşe izlemeyle görüntünün dönmesi ölçülüyor (aşağı bakarken dönüş, gimbalsiz; Fourier–Mellin denendi, zayıf çıktı); her kalkışta yeniden öğrenme; 60 s kuralı. Gerçek kayıtlarda 49 ölçüm eklendi, önceden ölçülemeyen üç seans ölçülüyor; fark uçuş içinde kaymıyor. Yanlış bir sonuç düzeltildi: 5 Kasım 15:56 kaydı 1.0'ın benzetimi; oradaki ~10 ms gerçek uçuş farkı değil, aralık 95–190 ms. PC saati kesin sayaca bağlandı (`time.time()` 15,6 ms adımla ilerleyebiliyordu). Masa testi araçları: `kasif.screen` (ekran işareti), `kaydet.py --masa`, `screen.jsonl`, ölçüm aracında masa testi tablosu; MASA.md. Tam kapı geçti (230 test, yavaş ve GPU dahil); sonra eklenen üç testle hızlı kapı da geçti: toplam 233 test, kapsam %99. Sahibinin isteğiyle bu dalda commit'lendi; `main`'e birleştirilmedi, push yok. Sıradaki: `main`'e birleştirme ve köprünün telefona kurulması (sahibinin onayıyla), sonra masa testi. |
