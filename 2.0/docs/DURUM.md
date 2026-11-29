# Durum

> Canlı dosya: her oturumun sonunda güncellenir. Son güncelleme: 2026-11-29, Claude (Opus 5.5).

## Özet

- **Faz 0 (Temel):** bitti; commit'lendi, `main`'e birleştirildi ve GitHub'a gönderildi.
- **Şu an:** Faz 1 (kaynak ve kayıt) bitti: tam kapı geçti, rapor ve sunum hazır (2026-11-29). Kapanış, sahibinin
  isteğiyle bu dalda commit'lendi; `main`'e birleştirilmedi, push yok. Sıradaki faz: Faz 2 (Nested motoru). Kamera kalibrasyonunun çekimi ve
  raporu Faz 3'ün ilk işi (sahibinin kararı, 2026-11-29).
- **1.0 yalnız arşiv:** 2.0 hiçbir şeyi 1.0'dan okumaz. Kayıtlar `2.0\data\kayitlar`'a, köprü kodu
  `2.0\android_bridge`'e kopyalandı.

## Git

- **Asıl klasör:** `C:\Projects\DroneHaritalama`, `main` dalında. `main`, 1.0 taşımasını (`8f3911e`) ve Faz 0
  commit'ini içeriyor; ikisi de GitHub'a gönderildi (2026-11-25). Kesin commit kimlikleri için `git log`.
- **Oturum çalışma kopyası:** `.claude\worktrees\peaceful-ptolemy-c9a182`, `claude/droneharitalama-devam-cbdb18` dalında.
  Faz 0 sonunda bu dal `main` ile aynıydı. Faz 1'in buraya kadarki işi (madde 1–9 ve masa testi araçları) bu dalda
  commit'lendi ve sahibinin onayıyla asıl klasördeki `main`'e ileri sarılarak birleştirildi (2026-11-27, `3aee2fb`).
  Sonraki iş (komut yolu, otomatik masa testi, K1 ve köprü 2.0.1) ikinci commit'te (`c9f57d2`); o da sahibinin
  onayıyla `main`'e ileri sarılarak birleştirildi (2026-11-27). Telefondaki köprü 2.0.1 `main`'deki kodla aynı.
  Kalibrasyon aracı (madde 10) ve Faz 1 kapanışı (rapor, sunum, belge düzeltmeleri) 2026-11-29'da sahibinin isteğiyle
  bu dalda commit'lendi; `main`'e birleştirilmedi.
  Ne bu dal ne Faz 1'li `main` GitHub'a gönderildi.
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
| 1. Kaynak ve kayıt | Bitti (kapı 2026-11-29); dalda commit'li, `main`'de değil | [FAZ1.md](raporlar/FAZ1.md), [FAZ1.pdf](raporlar/FAZ1.pdf) |
| 2. Nested motoru | Bekliyor | — |
| 3. Konum | Bekliyor | — |
| 4. Harita (4a–4c) | Bekliyor | — |
| 5. Döngü kapama (5a–5b) | Bekliyor | — |
| 6. Sistem ve uçuş | Bekliyor | — |

## Faz 1 işleri

Çıkış ölçütü (PLAN): sözleşme testleri geçer; gecikme, kayıp ve saat eşitlemesi ölçülmüş; kalibrasyon aracı
sentetik testlerle doğrulanmış. Kalibrasyon raporu 2026-11-29'da Faz 3'ün ilk işine taşındı (sahibinin kararı).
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
8. [x] Ölçüm aracı ve masa testi. **Araçlar ve iki masa testi bitti (2026-11-27).**
   - Masa testleri ([MASA](bilesenler/MASA.md)): kameradan köprüye p5 231 ms, iki seansta da; fark 105 ve 142 ms;
     telemetrinin kendi gecikmesi en çok 126 ve 88 ms. Değişen telemetri: K1 ("Sahibin kararını bekleyenler").
   - İkinci test tamamen otomatik: gimbal köprüye yollanan komutla düzlenip taranıyor (sahibinin isteği).
   - K1 düzeltildi ve doğrulandı (köprü 2.0.1 telefonda): üç otomatik masa testinde, köprü iki kez yeniden
     başlatılarak, fark 188, 182, 180 ms; aynı kayıtlar eski yöntemle 80, 155, 158 ms. `lag.INITIAL_MS` 185 ms.
   - Masa testi gimbalin her harekette hedefine vardığını telemetriden denetliyor. İlk denemede drone
     `GIMBAL_STUCK` bildirdi ve gimbal kımıldamadı; köprü yine "yaptım" demişti.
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
9. [x] Köprü düzeltmeleri: **kod yazıldı, derlendi, Kotlin testleri geçti (10/10); 2026-11-27'de telefona kuruldu
   ve drone'la masada denendi:** el sıkışma geçti; 30 s'de 893 kare, 300 telemetri; kayıp ve sıra boşluğu yok;
   köprüden PC'ye gecikme medyan 5 ms. Uçuşta ve bağlantı koparken gerçek köprüyle henüz denenmedi.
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
10. [x] Kamera kalibrasyon aracı ([KALIBRASYON.md](bilesenler/KALIBRASYON.md)), 2026-11-29: tahta
    (`scripts\tahta.py`; A4 PDF `data\tahta`, git dışı), `kasif.calibration`, `scripts\kalibre.py`. Sentetik
    testlerde bilinen kamera bulunuyor.
    - Gerçek kalibrasyon Faz 3'ün ilk işi (sahibinin kararı, 2026-11-29; aşağıda). Sırası:
      1. Sahibi tahtayı basar, 5 kareyi yatayda ve dikeyde ölçer (eşit olmalı), kartona yapıştırır.
      2. Çekim: drone masada, `kaydet.py --seconds 120`; tahta görüntünün her yerinde ve eğik tutulur.
      3. Kalibrasyon (`kalibre.py <kayıt> --yaz`) ve rapor (KALIBRASYON.md, "Sonuçlar").
11. [x] Faz 1 raporu, PDF sunumu ve kalite kapısı (2026-11-29).
    - Rapor: [FAZ1.md](raporlar/FAZ1.md). Sunum: [FAZ1.pdf](raporlar/FAZ1.pdf), 18 sayfa, 366 KB; kaynağı
      `docs/sunum/FAZ1.html`. Şemalar elle çizildi; resim yok.
    - Sahibinin isteği yerine getirildi: KAYNAK.md'deki "her karede şunlar var" tanımı ikisinde de var.
    - Tam kapı geçti: 249/249 test (211 birim, 38 entegrasyon; 3'ü yavaş, 1'i ekran kartlı), kapsam %99,32, ruff ve
      mypy temiz. Köprünün Kotlin testleri 2.0.1'in koduyla yeniden koşuldu: 10/10.
    - Faz sonu öz denetimi:
      - eskimiş belge cümleleri düzeltildi (KOPRU, SAHTE_KOPRU, FARK);
      - K5 değerlendirildi;
      - 65 Markdown dosyasında kırık bağlantı yok;
      - anahtarlar depoya girecek hiçbir dosyada yok;
      - 1.0 arşivinde üç harita resmi bulundu (aşağıda).

## Sahibin kararları (2026-11-29)

- **Kamera kalibrasyonunun çekimi ve raporu Faz 3'ün başına ertelendi.** Sahibinin koşulu: ertelemek ileride hata
  birikimine ya da işlerin baştan yapılmasına yol açmasın. Değerlendirme: açmıyor; gerekçeler PLAN'da
  ("Fazlar" tablosunun altında). Özetle:
  - Faz 2'nin ölçüleri (hız, bellek, toparlanma) kalibrasyona bağlı değil.
  - Hata, pencereler zincirlenince (Faz 3) birikir; kalibrasyon ondan önce yapılır.
  - Kayıtlar etkilenmez: kalibrasyon işlerken uygulanır.

  Buna bağlı olarak PLAN değişti:
  - Faz 1'in çıkış ölçütü artık "kalibrasyon aracı sentetik testlerle doğrulanmış".
  - Faz 2 motoru kamera bilgisini isteğe bağlı girdi olarak alacak; bütçesi iki durumda da ölçülecek.
  - Faz 3 kalibrasyonla başlıyor.
- **1.0'ın tahtasıyla devam edilmedi.** Başka bir tahta (5 × 7 kare, ~28 mm); araç ona ancak yalnız o tahtaya
  yarayan bir kodla uyardı. Düz olup olmadığı da bilinmiyor.
- **1.0 arşivindeki üç oda haritası diskte kalsın, GitHub'dan silinsin.** Dosyalar `1.0/docs/img/` altında:
  `harita3b_bant.png`, `harita3b_egik.png`, `ucus_1029_kusbakisi.png` (renkli voksel haritaları).
  - Bu dalda depodan çıkarıldılar (`git rm --cached`); dosyalar diskte duruyor.
  - Kök `.gitignore`, `1.0/docs/img/` klasörünü dışarıda tutuyor.
  - GitHub'dan silmenin yolu sahibine soruldu ("Sahibin kararını bekleyenler").

## Sahibin kararları (2026-11-27)

- Video–telemetri farkı için uyarlanır çözüm hemen; Faz 3'ü bekletecek bir zorunluluk yoktu. Uygulandı (madde 8).
- Her kalkışta gimbal bir kez aşağı yukarı oynatılır, fark yeniden kalibre edilir. Uygulandı: tahminci her kalkışta
  yeniden öğrenir; durum satırı taramayı ister; şimdilik pilot yapar. Faz 6'da komutlarla otomatik ([PLAN](PLAN.md)).
- Uçarken fark en geç 60 s'de bir yeniden ölçülür, mümkünse gimbalsiz (gimbal uçuşta haritalamaya lazım). Uygulandı:
  kamera aşağı bakarken gövde dönüşü de gimbalsiz ölçülüyor; son ölçüm 60 s'den eskiyse durum satırı uyarır. Faz
  6'da otonom uçuş o zaman kısa bir gövde dönüşü ekler.
- Sıra: önce masa testi araçları ve fark iyileştirmeleri; commit, köprünün telefona kurulması ve masa testi sonra.
- Testlerde insan eli olabildiğince az olsun. Uygulandı: masa testinde gimbali köprüye yollanan komut oynatıyor. Komut
  kanalı köprüde 1.0'dan beri vardı; 2.0'da yalnız kimliğini kanıtlamış bağlantıdan kabul ediliyor.
- K1 düzeltilsin: köprü açıları DJI'dan geldikleri anla yollasın. Yapıldı ve telefonda doğrulandı (köprü 2.0.1).
- Kablosuz adb açılsın (testlerde insan eli azalsın). Açıldı: telefon `10.230.177.104:5555` (erişim noktası;
  adres değişebilir). Telefon yeniden başlayınca kapanır; açmak için telefon USB'deyken `adb tcpip 5555`. Köprüyü
  yeniden başlatmak: `adb shell am force-stop com.droneharitalama.bridge`, sonra
  `adb shell monkey -p com.droneharitalama.bridge -c android.intent.category.LAUNCHER 1`.
- Her mesajın imzalanması sonraya: Faz 6'nın ilk işi; ilk uçuş komutundan (kalkış, çubuk) önce kapı şartı. Komutlar
  köprüde var ama el sıkışmadan sonraki mesajlar tek tek imzalanmıyor; masadaki gimbal için önemsiz.

## Sahibin kararları (2026-11-26)

- RTSP kaldırılacak; kaldırıldı (madde 9). Kimlik doğrulama önerisi onaylandı; uygulandı, 2026-11-27'de gerçek
  köprüde geçti.
- Masa testine ve kalibrasyona takılana kadar öteki işlere devam edilecek.
- Kayıp kare koruması şart; uygulandı (madde 6).

## Sahibin kararını bekleyenler

- **`main`'e birleştirme ve push:** Faz 1 kapanışı bu dalda commit'li (2026-11-29). `main`'e birleştirme ve
  GitHub'a gönderme ayrıca sahibinin onayını ister.
- **GitHub'dan silmenin yolu (1.0'daki oda haritaları):** depo gizli (anonim istek 404); resimleri yalnız depoya
  erişimi olan görebilir. İki yol:
  - **Son hâlden silmek:** dal `main`'e birleştirilip GitHub'a gönderilir. Resimler GitHub'ın dosya görünümünden
    kalkar, geçmişte kalır. Bu gönderimle Faz 1'in commit'leri de gider.
  - **Geçmişten de silmek:** geçmiş yeniden yazılır, `main` zorla gönderilir. 28 Ekim'den beri bütün commit kimlikleri
    değişir; belgelerdeki commit kimlikleri güncellenir. Geçmişte üç oda mozaiği daha var (`docs/img/harita_I1.jpg`,
    `harita_I4.jpg`, `engel_I2.jpg`; 28–29 Ekim'de eklenip ertesi gün çıkarılmış); bu yol onları da siler.
  - **Birleştirirken dikkat:** git, asıl klasördeki `main`'i ileri sararken bu üç dosyayı diskten de siler. Önce
    yedeklenir, birleştirmeden sonra geri konur (git dışı kalırlar).

- **Köprünün de kanıtlaması:** sahibinin onayladığı öneride yalnız PC kimliğini kanıtlıyordu. Claude, köprünün de
  kanıtlamasını ekledi: PC, anahtarı bilmeyen bir cihazın telemetrisine ve görüntüsüne güvenmesin. Sahibine bildirildi;
  itiraz ederse çıkarılır.

- **Saat eşitlemesi:** sahibinin görüşü: "saat kaymasından etkilenen bileşen yoksa yarım saniyede bir sormaya gerek
  yok". Ona sunulan gerekçe:
  - Ping köprünün bekçisi için zaten şart; saat farkı ona eklenen tek bir sayı.
  - Saat farkını kullanacak bileşenler var: kayıt cihazı, ölçüm aracı, gecikme telafisi (KAYNAK.md'de listeli).

  Sahibi aksini söylemezse böyle kalıyor.
- **Derleme günü (madde 9'un kalanı), sırayla:**
  1. [x] Dal commit'lendi ve asıl klasördeki `main`'e birleştirildi (2026-11-27, sahibinin onayıyla).
  2. [x] `2.0\android_bridge\local.properties`: 1.0'daki dosya (DJI anahtarı, `sdk.dir`) asıl klasöre kopyalandı.
     Yazdırılmadı; git dışında.
  3. [x] Asıl klasörün `2.0`'ında `scripts\anahtar.py` çalıştı: anahtar `kasif.local.toml` ve `local.properties`'te
     (ikisi de git dışı). 2026-11-27'de çalışma kopyasının `kasif.local.toml`'una da kopyalandı (git dışı):
     commit'lenmemiş kod canlı köprüyle oradan denendi.
  4. [x] Gradle bağımlılıkları indirildi (2026-11-26, sahibinin onayıyla): 378 MB, `~\.gradle` önbelleğinde. Kaynak
     Google Maven ve Maven Central. Android SDK'da gereken parçalar zaten vardı.
  5. [x] Derleme denendi (çalışma kopyasında, anahtarsız): Kotlin testleri 10/10 geçti, APK derlendi. O APK anahtarsız;
     kurulmaz. Gerçek APK 1–3. adımlardan sonra asıl klasörde derlenir (`gradlew assembleDebug`, önbellekten, ~20 s) ve
     telefona kurulur.
  6. [x] Asıl klasörde derlendi (`gradlew assembleDebug --offline`, 50 s; Kotlin testleri 10/10; APK 165 MB) ve
     POCO X3 Pro'ya (Android 13) `adb install -r` ile kuruldu: 1.0'ın köprüsünün (0.1.0) yerine 2.0.0.
  7. [x] Drone'la canlı deneme (2026-11-27, kayıt `20261127_190126_408`): geçti. Telefonla laptop aynı alt ağda
     olmalı: laptop telefonun erişim noktasına bağlanır (telefon 10.230.177.104 idi; adres değişebilir, ağ geçidine
     bakılır). Windows Wi-Fi bilgisini konum izni olmadan vermiyor; laptop erişim noktasına elle bağlanır.
  8. [x] Masa testleri: `20261127_190713_817` (gimbal elle) ve `20261127_192157_389` (otomatik; köprü yeniden
     başlatıldıktan sonra, `scripts\kaydet.py <IP> --masa`).

## Hatırlatmalar

- Tahta basılırken bir karenin kenarı cetvelle ölçülecek. 1.0'da 30 mm tasarlanmış, yazıcı 28 mm basmıştı.
- Faz 3: cetvel ya da mezura gerekecek. Veri setleri (TUM RGB-D, EuRoC, TartanAir V2) indirilmeden önce boyutlarıyla
  onay alınacak.
- TensorRT dönüşümü: önerilen zaman Faz 6'nın başı. DA3'ün `@torch.jit.script` işlevi (`affine_inverse`) dışa
  aktarmayı zorlayabilir; o zaman düz bir Python sürümüyle değiştirilir.
- İnce engel testi (sopa, kablo): test aşamasının ölçütlerinden biri olacak.
- **Nested denemesi (2026-11-29; Faz 2 öncesi, ürün kodu değil):**
  - Nested ilk kez 2.0'ın ortamında çalıştı; taklit paket gerekmedi.
  - Kayıt: 31 Ekim uçuşu, drone'un 90° döndüğü 10 saniyeden 6 kare (322,5–332,5 s), tek pencerede.
  - Hız ve bellek: pencere 1,3 s; en çok 5,33 GB (ana gövdeler bf16); model 14,5 s'de yükleniyor.
  - Konum: modelin bulduğu dönüş 0 / 11,7 / 31,2 / 51,5 / 71,9 / 88,4°; telemetride 0 / 10,9 / 30,6 / 51,0 /
    71,7 / 89,4°.
  - Odak: 952–957 px (1280 genişlikte). OLCUM'un aynı kayıttaki gimbal ölçümü 885 px.
  - Derinlik: düz duvarda pürüzsüz; kanepeler ve 5,5 m'deki karşı duvar ayrışıyor.
  - Dosyalar depo dışında, `2.0\data\nested_deneme\` (oda görüntüsü içerir):
    - betik `nested_deneme.py` ve görüntüleyici şablonu;
    - `1031_donus\`: `kareler.png` (görüntü | derinlik), `bulut.html` (döndürülebilen 3B nokta bulutu),
      `sonuc.json`.
    - Yeniden çalıştırmak (asıl `2.0` klasöründe):
      `.venv\Scripts\python data\nested_deneme\nested_deneme.py src data\kayitlar\20261031_000429_514
      data\nested_deneme\1031_donus 322.5 332.5 6` (tek satır; sayılar: başlangıç ve bitiş saniyesi, kare sayısı).
  - Faz 2 için bulgular:
    - Ağırlık dosyasında yardımcı ışın başlığının üç katmanı yok (`output_conv2_aux.{1,2,3}.2`); DA3'ün kendi
      yükleyicisi `strict=False` kullanıyor. O çıktı kamera çözücüsü varken atılıyor. Faz 2'nin yükleyicisi yalnız bu
      anahtarların eksik olmasına izin vermeli.
    - DA3'ün ön işleyicisi PIL ve torchvision istiyor; ikisi de kurulu değil. Ön işleme Faz 2'de zaten GPU'da yazılacak.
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
| 2026-11-27 | Claude (Opus 5.5) | Sahibinin onayıyla derleme günü: dal `main`'e ileri sarılarak birleştirildi (`3aee2fb`, asıl klasör; push yok); 1.0'ın `local.properties`'i kopyalandı; köprü anahtarı üretildi (yalnız asıl klasörde); APK asıl klasörde derlendi (Kotlin 10/10) ve POCO X3 Pro'ya kuruldu (köprü 2.0.0). Canlı deneme ve masa testi bekliyor: telefonla laptop aynı ağda değildi. Sahibinin soruları yanıtlandı: otomatik taramanın anlamı, gimbalsiz ölçüm. Commit yok (bu DURUM güncellemesi çalışma kopyasında). |
| 2026-11-27 | Claude (Opus 5.5) | Köprü 2.0.0 gerçek drone'la denendi (POCO X3 Pro, masada): el sıkışma geçti; kayıp, sıra boşluğu yok; köprüden PC'ye 5 ms. İlk masa testi: kameradan köprüye p5 231 / medyan 255 ms, fark 105 ms (masada 9 temiz gimbal taraması), telemetrinin kendi gecikmesi ≤ 126 ms. Sahibinin sorusu yanıtlandı: görüntüden ölçülen dönme IMU'nun yerine geçmiyor, yalnız zamanlamayı ölçüyor. Commit yok. Sıradaki: köprü yeniden başlatılarak ikinci masa testi, sonra kalibrasyon (madde 10). |
| 2026-11-27 | Claude (Opus 5.5) | Sahibinin isteği: testlerde insan eli olmasın. PC artık köprüye komut yollayabiliyor (`protocol.command`, `LiveSource.command`, yanıtlar `acks`'te; bağlantı koparsa bekleyen komut atılır); `kaydet.py --masa` tamamen otomatik: gimbal düzlenir, ekran işareti, 4 tarama. Köprüde komut 1.0'dan beri varmış; önceki "komut kanalı yok" sözü yanlıştı. Köprü yeniden başlatılıp ikinci masa testi otomatik yapıldı: 9 komutun hepsi yapıldı; görüntünün gecikmesi aynı (p5 231 ms), fark 105 → 142 ms, telemetri gecikmesi 126 → 88 ms. Seanstan seansa değişen telemetrinin bayatlığı (K1); düzeltilmesi önerildi. Commit yok. |
| 2026-11-27 | Claude (Opus 5.5) | Sahibinin kararları: K1 düzeltilsin; mesaj imzası Faz 6'nın ilk işi (ilk uçuş komutundan önce kapı şartı). K1: köprü 2.0.1 tutum ve gimbal açısını DJI'dan geldikleri anla (`att_t`, `gimbal_t`) yolluyor; PC'de kaynak, fark tahmincisi ve ölçüm aracı açıyı o ana yerleştiriyor (`protocol.placed`; yenilenmeyen değer mesajın anına). Sentetik testte 100 ms bayat değerle fark 250 ms (damgasız 150). APK çalışma kopyasında derlendi (`local.properties` oraya da kopyalandı, git dışı); telefona kurulmadı. Commit yok. |
| 2026-11-27 | Claude (Opus 5.5) | Köprü 2.0.1 telefona kuruldu; sahibinin onayıyla kablosuz adb açıldı. İlk üç otomatik masa testinde drone `GIMBAL_STUCK` bildirdi, gimbal kımıldamadı (köprü yine "yaptım" dedi): masa testine gimbal hareket denetimi eklendi (telemetriden, drone'un durumuyla). Sahibi gimbali düzeltti; üç test yinelendi, köprü aralarda kablosuz adb ile yeniden başlatıldı. K1 doğrulandı: fark 188, 182, 180 ms (eski yöntemle aynı kayıtlar 80, 155, 158); görüntünün gecikmesi beş seansta p5 230–238 ms; telemetrinin gecikmesi en çok ~50 ms; DJI değeri yalnız değişince yolluyor. `lag.INITIAL_MS` 185 ms. Sahibinin isteğiyle commit'lendi (`c9f57d2`) ve onayıyla `main`'e birleştirildi; push yok. Sıradaki: kamera kalibrasyonu (madde 10). |
| 2026-11-29 | Claude (Opus 5.5) | Kamera kalibrasyonu (madde 10) başladı. Eski tahta yok; yenisi tasarlandı: ChArUco 6 × 9 kare, 30 mm, `DICT_5X5_100`, A4 PDF (`scripts\tahta.py`). `kasif.calibration` ve `scripts\kalibre.py`: duran kareler (100 ms'de ≤ 1,5 px), bölge × eğim seçimi (≤ 40 görünüm), OpenCV kalibrasyonu, her 5. görünüm doğrulamaya. Bulgu: tahtanın gerçek boyu iç parametreleri değiştirmez; ölçülen kare boyu girdisi çıkarıldı, cetvel iki yönün eşit basıldığını denetler (boy Faz 3'te gerekecek). OpenCV 5.1 köşe numaralarını düz dizi veriyor; biçim sabitlendi. 5 sentetik test: bilinen kamera bulunuyor (odak %0,1 içinde, bozulma farkı ≤ 0,7 px, hata 0,13 px). KALIBRASYON.md; README, SOZLUK, PLAN güncellendi. Hızlı kapı geçti (245 test, kapsam %99). Commit yok. Sıradaki: sahibi tahtayı basar, iki yönde ölçer, kartona yapıştırır; çekim; kalibrasyon raporu. |
| 2026-11-29 | Claude (Opus 5.5) | Sahibi PDF'te tahtanın üstünde ince beyaz çizgiler gördü. PDF'teki resim PNG ile piksel piksel aynıydı, PNG temizdi. Tahta yine de resimden çizime (vektör) geçti: `calibration.board_rectangles()` siyah yerleri mm'de 423 dikdörtgen olarak verir, `tahta.py` bunları tek bir SVG yolu olarak koyar (PNG kalktı); yazıcı yeniden örneklemez, boy tam çıkar. Edge'in SVG kutusunu piksele yuvarlayıp ~0,1 mm kırpması `overflow: visible` ile önlendi. PDF denetlendi: resim yok, tek doldurma, konumlar 0,0001 mm içinde, 180 mm → 179,999 mm; 420 KB → 37 KB. Test: çizim OpenCV'nin tahtasıyla kenarlarda ≤ 2 px (0,25 mm) aynı, köşeler yerinde. Çizgiler çizimde de Edge'de çıktı: 1 px, eşit aralıklı (334 px), tahtanın kenarlarıyla ilgisiz. Bunlar görüntüleyicinin döşeme sınırları, dosyada yoklar; "çizime geçince gider" tahminim yanlıştı. Kâğıtta çıkıp çıkmadıklarına sahibi bakacak. Basılacak dosya: `data\tahta\tahta.pdf`. Commit yok. |
| 2026-11-29 | Claude (Opus 5.5) | Sahibi yeni tahtayı basamadı; 1.0'ın tahtasıyla devam etmeyi ya da ertelemeyi önerdi ve bir an önce çalışan bir şey görmek istedi. Claude ertelemeyi önerdi: çekim Faz 3'ün başına; sahibinin onayı bekleniyor. Nested ilk kez 2.0'ın ortamında, gerçek bir uçuşta denendi (deneme betiği, depo dışında: `data\nested_deneme`). 31 Ekim'deki 90°'lik dönüşten 6 kare: pencere 1,3 s, en çok 5,33 GB; dönüş telemetriyle ~1° içinde; odak 952–957 px; derinlik ve 3B nokta bulutu sahibinin ekranında açıldı. Bulgu: ağırlıkta yardımcı ışın başlığının üç katmanı eksik, yükleyici buna izin vermeli. Depodaki kod değişmedi (yalnız DURUM.md). Commit yok. Sıradaki: sahibi onaylarsa PLAN'daki değişiklik, sonra madde 11 (Faz 1 raporu, sunum, kapı). |
| 2026-11-29 | Claude (Opus 5.5) | Sahibinin kararı: kalibrasyon ileride hata biriktirmeyecek ve işleri baştan yaptırmayacaksa Faz 3'ün başına ertelensin, Faz 1 kapansın. Değerlendirme: biriktirmiyor (Faz 2'nin ölçüleri kalibrasyona bağlı değil; hata pencere zinciriyle, Faz 3'te başlar; kayıtlar etkilenmez; Faz 2 motoru kamera bilgisini isteğe bağlı alacak). PLAN, KALIBRASYON ve DURUM buna göre güncellendi. Faz 1 kapandı: rapor (FAZ1.md), 18 sayfalık PDF sunum, tam kapı geçti (249 test, kapsam %99,32), Kotlin 10/10. Öz denetimde KOPRU, SAHTE_KOPRU ve FARK'taki eskimiş cümleler düzeltildi, K5 değerlendirildi; 1.0 arşivinde üç harita resmi bulundu (karar sahibinin). Commit yok. Sıradaki: sahibinin isteğiyle commit ve `main`'e birleştirme, sonra Faz 2. |
| 2026-11-29 | Claude (Opus 5.5) | Sahibinin isteğiyle Faz 1 kapanışı bu dalda commit'lendi (`2086e58`). Sahibinin kararı: 1.0'daki üç oda haritası diskte kalsın, GitHub'dan silinsin. Depodan çıkarıldılar, kök `.gitignore`'a eklendi; dosyalar diskte (SHA-256 aynı). Depo gizli (anonim istek 404). GitHub'daki `main` geçmişinde üç oda mozaiği daha bulundu. Silmenin yolu (yalnız son hâl ya da geçmişle birlikte) sahibine soruldu. `main`'e birleştirme ve push yok. |
