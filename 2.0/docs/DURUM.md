# Durum

> Canlı dosya: her oturumun sonunda güncellenir. Son güncelleme: 2026-12-03, Claude (Opus 5.5).

## Özet

- **Faz 0 (Temel):** bitti; commit'lendi, `main`'e birleştirildi ve GitHub'a gönderildi.
- **Faz 1 (Kaynak ve kayıt):** bitti (2026-11-29): tam kapı geçti, rapor ve sunum hazır. Commit'lendi, `main`'e
  birleştirildi ve GitHub'a gönderildi.
- **Faz 2 (Nested motoru):** bitti (2026-12-01): tam kapı geçti (319/319 test, kapsam %99,11),
  rapor ve sunum hazır ([FAZ2.md](raporlar/FAZ2.md), [FAZ2.pdf](raporlar/FAZ2.pdf)). 2026-12-02'de sahibinin
  isteğiyle commit'lendi (`84e4ef4`); onayıyla `main`'e ileri sarılarak birleştirildi ve GitHub'a gönderildi.
- **Sahibin kararları (2026-12-02):** canlı katmanın penceresi 3 kare; bakış sıçramasına karşı önlemler (karar 0011,
  PLAN'ın Faz 3'ü). Ayrıntı: "Sahibin kararları (2026-12-02)".
- **Sahibin kararları (2026-12-03):** kalibrasyon yeniden çekildi (kâğıt düz bir yüzeye bantlı, drone elde);
  kullanılmayan altı kayıt silindi; çekim penceresi testleriyle depoya alındı; madde 2'nin fiziksel denemeleri
  ertelendi; gerçek bir haritalama uçuşu istendi (acil değil). Ayrıntı: "Sahibin kararları (2026-12-03)".
- **Sahibin kararını bekleyenler** (ayrıntı aşağıda, "Sahibin kararını bekleyenler"):
  - dayanıklılık deneyinin iki önerisi;
  - köprünün gimbal sınırı: yukarı en çok +20°; yükseltilsin mi (şimdilik gerek yok).
- **Faz 3 (konum):** başladı (2026-12-02). Kare seçici (madde 4) ve kamera kalibrasyonu (madde 1) bitti.
  - Kalibrasyon 2026-12-03'te yeniden çekildi: kâğıt düz bir yüzeye bantlı, drone elde, iki kayıt. Odak 963,0 px,
    hata 0,18 px, tahta düz; bozulma küçük (kenarda ~7 px). Dosya `kalibrasyon\mini3-01_1280x720.json`, kapı geçti.
  - 2 Aralık çekimi geçersizdi (bükük karton); 1.0'ın 28 Ekim kaydı bugünküyle 1 px içinde.
  - Çekim penceresi testleriyle depoya alındı (`kasif.capture`, `scripts\cekim.py`, [CEKIM](bilesenler/CEKIM.md)).
  - Sıradaki: madde 2'nin fiziksel denemeleri ertelendi (sahibinin vakti yok); pencere hazır. O zamana dek madde 6
    (kamera bilgisi Nested'e) ve madde 5 (pencere zinciri); madde 2'nin ölçüm bileşeni denemelerden önce yazılabilir.
- **1.0 yalnız arşiv:** 2.0 hiçbir şeyi 1.0'dan okumaz. Kayıtlar `2.0\data\kayitlar`'a, köprü kodu
  `2.0\android_bridge`'e kopyalandı.

## Git

- **Asıl klasör:** `C:\Projects\DroneHaritalama`, `main` dalında. `main`, 1.0 taşımasını (`8f3911e`), Faz 0'ı ve
  Faz 1'i içeriyor; hepsi GitHub'a gönderildi (son gönderim 2026-11-29). Faz 2–5 kararları (`a5c5f89`) 2026-12-01'de
  GitHub'a gönderildi. Kesin commit kimlikleri için `git log`.
- **Oturum çalışma kopyası:** `.claude\worktrees\peaceful-ptolemy-c9a182`, `claude/droneharitalama-devam-cbdb18` dalında.
  Faz 0 sonunda bu dal `main` ile aynıydı. Faz 1'in buraya kadarki işi (madde 1–9 ve masa testi araçları) bu dalda
  commit'lendi ve sahibinin onayıyla asıl klasördeki `main`'e ileri sarılarak birleştirildi (2026-11-27, `3aee2fb`).
  Sonraki iş (komut yolu, otomatik masa testi, K1 ve köprü 2.0.1) ikinci commit'te (`c9f57d2`); o da sahibinin
  onayıyla `main`'e ileri sarılarak birleştirildi (2026-11-27). Telefondaki köprü 2.0.1 `main`'deki kodla aynı.
  Kalibrasyon aracı (madde 10), Faz 1 kapanışı (rapor, sunum, belge düzeltmeleri) ve 1.0'daki üç oda haritasının
  depodan çıkarılması 2026-11-29'da sahibinin isteğiyle bu dalda commit'lendi. Sahibinin onayıyla `main`'e ileri
  sarılarak birleştirildi ve `main` GitHub'a gönderildi (2026-11-29). Faz 2–5 tasarım kararları, ToF kuralı ve alt
  kamera denemesinin bulguları (yalnız belgeler) 2026-12-01'de sahibinin isteğiyle bu dalda commit'lendi
  (`a5c5f89`) ve sahibinin onayıyla `main`'e ileri sarılarak birleştirildi. Dal ile `main` aynı; `main` sahibinin onayıyla
  GitHub'a gönderildi (2026-12-01).
  Faz 2'nin bütün işi (2026-11-30 – 12-02) 2026-12-02'de sahibinin isteğiyle bu dalda tek commit'te toplandı
  (`84e4ef4`). Sahibinin onayıyla asıl klasördeki `main`'e ileri sarılarak birleştirildi ve GitHub'a gönderildi
  (`a5c5f89..84e4ef4`); dal, `main` ve GitHub aynı.
  Faz 3'ün buraya kadarki işi bu dalda iki commit'te, ikisi de sahibinin isteğiyle (2026-12-03): `534bd70` (kare
  seçici, kalibrasyon, lag düzeltmesi) ve çekim penceresi. İkisi de `main`'e birleştirilmedi, GitHub'a gönderilmedi.
  GitHub'da yalnız `main` ve 1.0 döneminden kalma `claude/desktop-hud-motor-camera` dalı var (2026-11-29'da
  denetlendi).
- **Kural:** yeni iş bir dalda commit'lenir ve sahibinin onayıyla `main`'e birleştirilir. Her push için ayrıca onay
  alınır.
- **Git dışı:** `2.0\.venv`, `2.0\models`, `2.0\data`, `2.0\kurulum.log` ve `2.0\kasif.local.toml`. Bunları 2.0'ın
  `.gitignore`'u ve yerel hariç tutma listesi dışarıda tutar.

## Fazlar

| Faz | Durum | Rapor |
|---|---|---|
| 0. Temel | Bitti; GitHub'da | [FAZ0.md](raporlar/FAZ0.md), [FAZ0.pdf](raporlar/FAZ0.pdf) |
| 1. Kaynak ve kayıt | Bitti; GitHub'da | [FAZ1.md](raporlar/FAZ1.md), [FAZ1.pdf](raporlar/FAZ1.pdf) |
| 2. Nested motoru | Bitti (2026-12-01); `main`'e birleştirildi ve GitHub'a gönderildi (2026-12-02, `84e4ef4`) | [FAZ2.md](raporlar/FAZ2.md), [FAZ2.pdf](raporlar/FAZ2.pdf) |
| 3. Konum | Başladı (2026-12-02); kare seçici ve kalibrasyon bitti (2026-12-03) | — |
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

## Faz 2 işleri

Çıkış ölçütü (PLAN): kalite testi raporlanmış; hız ve bellek bütçesi tutar, kamera bilgisiyle de bilgisiz de; bellek
taşmasında toparlanır. KALITE: 3 karelik pencere p95 ≤ 0,7 s; en yüksek bellek ≤ 7 GB; motor çökünce ≤ 10 s'de
yeniden başlama. Hepsi tuttu; ayrıntı [FAZ2.md](raporlar/FAZ2.md).

1. [x] Kalite testi: `kasif.tum`, `kasif.evaluation`, `kasif.quality`, `scripts\kalite_testi.py`
   ([KALITE_TESTI](bilesenler/KALITE_TESTI.md)). İki tam çalışma, sonuçları git dışında:
   `data\kalite_testi\20261201_125854` (temiz; süreler buradan) ve `20261201_132041` (yeni ölçülerle; süreleri
   geçersiz, aynı anda başka iş çalıştı). Bulgular:
   - pencere boyu: adım hatası düz; derinlik büyük pencerede biraz iyi. Duvar kalınlığı, gimbal ve ortak kare farkı
     boylar arasında karşılaştırılamaz: ilk özet "büyük pencerede artıyor" diyordu, yanlıştı; 12-02'de düzeltildi
     (madde 9);
   - bf16 ile fp32 aynı; fp32 karta sığmıyor;
   - kamera bilgisi TUM'da zararlı (varsayılan kapalı);
   - Nested'in metrik ölçeği %5–10 kısa (ToF'la düzeltme, Faz 3);
   - adım 15° kalıyor; yalnız yavaş kareler masada daha iyi, 360'ta seyrek;
   - k55 yeniden üretildi; ortak kare denetimi yakalıyor (olağan 0,24°, hatalı 6–131°).
2. [x] Motor arayüzü ve Nested motoru: `kasif.engine`, `kasif.nested` ([MOTOR](bilesenler/MOTOR.md)). Ön ve son
   işleme ekran kartında; kamera bilgisi isteğe bağlı; yükleme 9,6 s'den 4,4 s'ye (boş parametre + atama; sonuç eskisiyle
   aynı, sınandı). "Eksik" 6 ağırlık ortak bir LayerNorm'un takma adları çıktı.
3. [x] Ekran kartı süreci: `kasif.engine_process`. Çökme ve takılmada yeniden başlama (6,5 s, ısınma dahil); ısınma
   (ilk pencere 1,27 s → 0,61 s); sağlık sayaçları.
4. [x] Pencere boyu seçici: `kasif.sizer`. Isınmış motorda 6,49 GB → 4 kare (paysız 5); taşmada küçülme (eşik 1,3 kat).
5. [x] Sahte motor: `kasif.fake_engine` (sanal kutu oda; hatalar kare kimliğiyle tetikleniyor).
6. [x] Telemetri sınırları: `kasif.limits`, `protocol` (hız, yükseklik, ToF, pil), Assembler
   ([SINIRLAR](bilesenler/SINIRLAR.md)). Kayıtlarda 46 116 örnekte 37 atma: 31'i simülatör, 6'sı kaza anı.
7. [x] Belgeler: MOTOR, KALITE_TESTI, SINIRLAR yazıldı; ILETISIM, KAYNAK, SOZLUK, README güncellendi.
8. [x] Kapı, rapor ve sunum (2026-12-01): tam kapı geçti, 319/319 test (275 birim, 44
   entegrasyon; GPU'lu ve yavaşlar dahil), kapsam %99,11, 4 dk 54 s. Rapor [FAZ2.md](raporlar/FAZ2.md), sunum
   [FAZ2.pdf](raporlar/FAZ2.pdf) (kaynağı `docs/sunum/FAZ2.html`; şemalar çizim, resim yok). Bağlantılar ve
   anahtar taraması temiz.
9. [x] Canlı katman deneyi (2026-12-02, sahibinin "3, 4 ve 6 arasında fark yok mu?" sorusu üzerine). Her pencere
   tek yeni kare ekler, öncekiler çapa; masa 30, 360 65, uçuş 97 en yeni kare. Sonuçlar:
   - 3 kare yeni kareyi 4 ve 6 kare kadar iyi ya da daha iyi yerleştiriyor: yön hatası 360'ta 0,83° (0,97°, 0,94°),
     uçuşta 0,64° (0,69°, 0,87°), p ≤ 0,013; masada fark yok;
   - son adım her boyda aynı; derinlikteki küçük kazanç anlamlı değil;
   - k55 her boyda bozuldu; çapa farkı yakaladı. Yeni karenin kendi hatasını gimbal denetimi görüyor.

   Öneri 3 kare. Tek seferlik deney; betik ve sonuç `data\kalite_testi\20261202_155008_canli` (git dışı). KALITE_TESTI,
   FAZ2.md, sunum (FAZ2.pdf yeniden üretildi, 15 sayfa) ve SOZLUK güncellendi. Kod değişmedi; kapı sonucu geçerli.
10. [x] Kötü kareye dayanıklılık (2026-12-02, sahibinin "kötü veride hangisi dayanıklı?" sorusu üzerine; benzetmesi
    savaştan dönen uçaklar).
    - Gerçek kötü kareler: uçuşta dönerken seçilmiş beş anahtar kare (k13, k50, k55, k56, k101), seçiciden kaçtı ve
      yakalandı durumlarıyla; sezme, birini çıkar, dayanak kare değişimi.
    - Yapay bulanıklık: 1 064 pencerede bir kare k55 kadar bulanık.
    - Sonuçlar:
      - bulanıklık tek başına zararsız (1 064'te 1); asıl tehlike büyük bakış sıçraması (50–87°) ve sıçramadan sonraki
        bir karenin dayanak seçilmesi;
      - çöküşlerin (5°'den büyük) hepsi her boyda sezildi; 3 kare, kare kaçınca en az zarar gördü (en kötü 4,7°;
        4 kare 28,9°, 6 kare 14,2°);
      - birini çıkar hiçbir pencereyi bozmadı; dayanağı değiştirmek genel kural değil;
      - kareyi atıp yerine kare koymamak pencereyi bozabiliyor.

    Öneri 3 kare değişmedi. Betik ve sonuç `data\kalite_testi\20261202_162141_dayaniklilik` (git dışı).
    KALITE_TESTI, FAZ2.md, sunum (FAZ2.pdf, 16 sayfa), SOZLUK güncellendi. Kod değişmedi.
11. [x] Bakış sıçramasına karşı önlem (2026-12-02, sahibinin sorusu üzerine).
    - 331 uçuş penceresinde çöküşlerin hepsi, 25°'den büyük adım ile 45°'den geniş kapsamın birlikte olduğu
      pencerelerde.
    - Sıçrama kuralı ekran kartında denendi: çapalar son 3 kareden ve yeni kareye 45°'den yakın; yoksa 2 kare ya da
      yeni parça. Devreye girdiği 9 durumda çöküşlerin hepsi kalktı (en çok 2,8°); öteki pencereler değişmez.
    - Uzak geçmişten (bakışa göre) çapa pencereyi ters çevirdi (177–179°).

    Betik ve sonuç `data\kalite_testi\20261202_173242_sicrama` (git dışı). Sahibi önlemleri onayladı (2026-12-02);
    karar 0011'e ve PLAN'ın Faz 3'üne yazıldı.

## Faz 3 işleri

Başladı: 2026-12-02 (sahibinin onayıyla). Çıkış ölçütü (PLAN): kalibrasyon raporu; başa dönüş hatası ve veri
setlerinde konum hatası ölçülmüş (taban çizgisi). Sıra:

1. [x] **Kamera kalibrasyonu (çekim ve rapor)**: bitti (2026-12-03), tam kapı geçti (334 test, kapsam %99,12).
   - Çekim: kâğıt düz bir yüzeye bantlı, drone elde; gimbal PC'deki pencereden. Kayıtlar `20261203_144650_834` (yakın)
     ve `20261203_145752_099` (uzak).
   - Sonuç: 83 + 20 doğrulama görünümü (5072 duran kareden), kapsama %92, hata 0,18 px, doğrulama 0,19 px; odak
     963,0 / 961,1 px (±1,0), merkez (642, 371), yatay görüş 66,6°, kenarda ~7 px bozulma. Dosya
     `kalibrasyon\mini3-01_1280x720.json` (depoya girer; commit sahibinin isteğiyle).
   - Sınamalar: tahta düz (en çok 0,21 mm); odak modele duyarsız (961–966 px); uzaklık odağı değiştirmiyor (yakın
     962,4, uzak 962,7 px); 1.0'ın kaydıyla 0,5 px fark; uçuş kenarları kalibrasyonla düzleşiyor. 27 Kasım'ın ekran
     kenarları daha zayıf bozulma istiyor; açık soru.
   - Kayıt 2 tek başına zayıf (iki sütuna köşe düşmedi, "üst kenar" eğikliği yok). 1,3 m'de eğik tahta zor sezildi;
     −45° zordu (sahibinin deneyimi). Dersler KALIBRASYON'da, "Bilinen sınırlar".
   - Önceki geçmiş (2 Aralık'ın geçersiz çekimi ve 1.0'ın kaydı) aşağıda. Ayrıntı:
   [KALIBRASYON](bilesenler/KALIBRASYON.md), "Sonuçlar".
   - 2 Aralık çekimi (`20261202_195451_861` yakından, `20261202_200827_024` uzaktan ve eğik) geçersiz: karton tahta
     ~3 mm bükükmüş (ortası köşelerine göre kabarık). Tahta düz kabul edilince sahte bir yastık bozulması (kenarda
     ~31 px) ve %9 uzun bir odak (1043,5 px) çıktı; hata yine 0,39 px'ti. Kalibrasyon dosyası depodan çıkarıldı
     (`data\kalibrasyon_gecersiz\`, git dışı).
   - Nasıl anlaşıldı: çekül denemesi. Başka kayıtlardaki gerçekte düz kenarlar (27 Kasım'da ekran çerçevesi, 31 Ekim
     ve 5 Kasım uçuşlarında oda kenarları) düzeltmesiz hâlde düz; kalibrasyonla düzeltilince büküldüler. Tahtanın
     biçimi serbest bırakılınca (`cv2.calibrateCameraRO`) kubbe doğrudan göründü, hata 0,39'dan 0,23 px'e indi.
   - Düzeltilmiş tahmin (aynı kayıtlardan, kavis hesaba katılarak): odak 954–956 px (bozulma modeline göre 929–956),
     yatay görüş açısı ~67°, bozulma küçük (kenarda 2–9 px). Nested'in uçuştaki tahminiyle (952–957 px) uyumlu.
   - 2 Aralık'taki "iyi, tekrar gerekmiyor" değerlendirmesi yanlıştı: doğrulama ve yeniden örnekleme her görünümde
     aynı olan hatayı (bükük tahta) göremez.
   - Geçerli kalanlar: seçim grup başına 5 görünüm, birden çok kayıt (`kalibre.py <kayıt> <kayıt>`), bozulmayı hesaba
     katan görüş açısı; 6 test.
   - 1.0'ın 28 Ekim kaydı (`20261028_174449_299`; 1.0'ın A4 tahtası, 5 × 7 kare, kare 28 mm; sahibinin önerisi,
     2026-12-03). 2.0'ın aracıyla, tahtanın tanımı geçici bir betikte değiştirilerek yeniden hesaplandı:
     - tahta düz (en çok 0,45 mm);
     - hata 0,29 px, doğrulamada 0,30 px;
     - odak 963,5 ± 3,6 px (tahtanın biçimiyle 966,7), yatay görüş 66,5°;
     - 2 Aralık'ın düzeltilmiş tahminiyle ve Nested'le %1 içinde. Kare 30 mm sanılsa da iç parametreler aynı.

     Ayrıntı: KALIBRASYON, "Sonuçlar". Betik depo dışında (oturumun geçici klasörü); sayılar belgede.
   - Sıradaki: yeni çekim (sahibinin kararı, 2026-12-03). Senaryo KALIBRASYON'da ("Nasıl yapılır"): iki kayıt, yakın
     (0,7 m, 13 duruş) ve uzak (1,3 m, 13 duruş ve isteğe bağlı 2 m); kâğıt düz bir yüzeye bantlı, drone elde, dikey
     eğiklik PC'deki düğmelerle. Çekim penceresi (sahibinin isteği, 2026-12-03; geçici araç, depo dışında:
     `data\araclar\kalibrasyon_kaydi.py`): beş düğme (gimbal +45°, 0°, −45°; kaydı başlat, bitir), canlı önizleme,
     3 × 3 ızgara, duran tahta ve eğiklik göstergesi. Kayıt `kasif.recorder` biçiminde, I-kareyle başlar; sahte
     köprüyle sınandı; aynı gün testleriyle depoya alındı ([CEKIM](bilesenler/CEKIM.md)). Önceki plan: Claude
     kaydı sahibinin sözüyle başlatıp durdurur. Sonra:
     - kalibrasyon;
     - tahtanın düzlüğü (tahta serbest kalibrasyon);
     - odağın modele duyarlılığı, yakın ve uzak kaydın ayrı odağı;
     - çekül denemesi ve 1.0'ın sayılarıyla karşılaştırma;
     - iyiyse `--yaz`.
   - Tahta ölçüldü (sahibi, 2026-12-02): 100 mm'lik çizgi 100 mm, kare 30 mm, 5 kare yatayda ve dikeyde 150 mm.
   - Çekim sırasında köprüde takılı bir süreç bağlantıyı kabul etmiyordu; kablosuz adb ile yeniden başlatıldı.
2. [ ] **Kalkış tahtası ölçü aleti olarak** (PLAN, "Ölçüm ve gerçek değer"): tahtanın kameraya göre duruşunu ölçen
   bileşen; dört doğrulama testi (baskı ölçeği; tekrarlanabilirlik ≤ 3 mm; 10 cm'lik bilinen kaydırmalar ±5 mm;
   menzil). Cetvel ya da mezura gerekir. Sonra DJI'ın konum tutması (tahtanın üstünde 1 dakika).
   - Fiziksel denemelerin planı (2026-12-03, sahibinin isteğiyle düzenek hazırken):
     - **Deneme 1, kaydırma:** drone masada, kamera duvardaki tahtaya ~1 m. 10 s durağan; cetvel boyunca 10 cm
       adımlarla yana (0–40 cm) ve geri; tahtaya doğru 10 cm adımlarla (1,0 → 0,6 m) ve geri.
     - **Deneme 2, menzil:** drone elde; 0,5 m'den 0,25 m adımlarla 2,5 m'ye kadar geri.
     - **Deneme 3, aşağı bakış** (isteğe bağlı): tahta yerde, gimbal −90°; 0,5–2,0 m yükseklik.
     - Baskı ölçeği cetvelle yeniden ölçülür.
     - **Ertelendi** (sahibinin vakti yok, 2026-12-03); çekim penceresi hazır.
   - Çekim penceresine eklendi: −90° düğmesi; kalibrasyonla hesaplanan canlı konum (X, Y, uzaklık, açı, hata);
     "Konumu sıfırla" ve ona göre kayma. Yalnız yol göstermek için; asıl ölçüm kayıttan.
   - Pencere testleriyle depoya alındı (2026-12-03; 5 birim, 4 entegrasyon testi; [CEKIM](bilesenler/CEKIM.md)).
     Yukarı düğmesi artık +20°: köprü yukarıyı +20°'de sınırlıyor (`DroneLink.kt`). 3 Aralık kayıtlarında gimbal
     −47° ile +20° arasında; düğmedeki +45° yanıltıcıydı. KALIBRASYON düzeltildi.
   - Sonra (Claude): tahtanın duruşunu ölçen bileşen (testleri ve belgesiyle), kayıtların çözümlemesi, dört
     denemenin raporu. DJI'ın konum tutması ve madde 3 (ölçek, ToF) uçuş ister; sahibinin kararı.
3. [ ] **Tahtayla ölçek testi:** Nested'in metrik ölçeği tahtaya göre (Faz 2'de TUM'da %5–10 kısa); ToF'la ölçek
   düzeltmesinin sınanması (karar 0011).
4. [x] **Kare seçici** (karar 0011), 2026-12-02: `kasif.selector` ([SECICI](bilesenler/SECICI.md)), 12 test.
   - Kural: 30°/s (±0,15 s), vakit 15° / yatay 0,4 m / dikey 0,3 m, ilk iyi kareden 0,4 s içinde en net, zayıf kare
     (2 s), netlik düşükse fiziksel neden (0,5 m'den yakın, yakında hızlı).
   - Kaynağın karelerine hız, yükseklik ve ToF eklendi (seçici yer değiştirmeyi onlardan buluyor; KAYNAK).
   - 31 Ekim uçuşunda: 101 anahtar kare (eski seçim 102), dönerken alınan 0 (eskisi 5), zayıf 0; adım ortancası
     15,3°, 45°'yi aşan 2 adım (iki hızlı dönüş; sıçrama kuralı pencerede). Kaynakla kare başına 5 ms.
   - Açık: netlik eşiği (`SHARP_RATIO`) TUM ve kendi kayıtlarımızla ayarlanacak; sahnenin uzaklığı pencere
     zincirinden verilecek (madde 5).
   - Karar 0011'deki "15° / 0,4 m / 0,3 m" Claude'un 30 Kasım'daki eşik tablosundan; uzunlukların yönü hiçbir yerde
     yazılmamıştı. 2026-12-02'de karar 0011'de netleştirildi: yatayda 0,4 m, dikeyde 0,3 m.
5. [ ] **Pencere zinciri ve sağlamlık:** canlı katman (3 kare, sıçrama kuralı), arka plan (6 kare, sıçramada bölme),
   ortak kare denetimi, birini çıkar, hız / dikey / yatay / yön denetimleri, yeni parça ve telemetri köprüsü, poz
   grafiği.
6. [ ] **Kamera bilgisi yeniden:** Mini 3'ün kalibrasyonuyla (Faz 2'de TUM'un kalibrasyonu zararlıydı).
   - Bozulma düzeltmesi (PLAN'daki "tek olası ek iş") büyük olasılıkla gerekmiyor: düzeltilmiş tahminle bozulma
     küçük, Nested'in 504 px'lik girişinde kenarda 1–3,5 px. Temiz çekimden sonra kesinleşir. 2 Aralık'taki "büyük"
     sonucu bükük tahtadan çıkmıştı (madde 1).
   - Karelerin motora gidişi incelendi (2026-12-03): düzeltme gerekirse pencere kurulmadan önce ana süreçte yapılır;
     motorun arayüzü değişmez.
7. [ ] **Köprü karesi denemesi** ve sıçrama eşiklerinin (25°, 45°, son 3 kare) veri setleri ve yeni uçuşlarla
   yeniden ölçülmesi.
8. [ ] **IMU** (koşullu).
9. [ ] **Veri setleri:** TUM RGB-D'den başka diziler, EuRoC MAV, TartanAir V2. İndirmeden önce boyutlarıyla onay.
10. [ ] **Taban çizgisi:** kendi uçuşumuzda başa dönüş hatası (tahtayla) ve veri setlerinde konum hatası.
11. [ ] **Faz 3 raporu, PDF sunumu ve kalite kapısı.**

## Sahibin kararları (2026-12-03)

- **Kalibrasyon yeni çekimle.** Üç yol karşılaştırıldı (sayılar KALIBRASYON'da, "Sonuçlar"); sahibi yeni çekimi
  seçti. Senaryo: KALIBRASYON, "Nasıl yapılır".
  - **Yöntem (sahibinin önerisi):** 1.0'daki gibi kâğıt düz bir yüzeye (kapı, dolap, ayna, pürüzsüz duvar)
    bantlanır, drone elde gezdirilir. 1.0'ın duvar tahtası düz ölçüldü (en çok 0,45 mm). Gimbal kamerayı düz tuttuğu
    için dikey eğiklik gimbal tekerleğiyle verilir; 1.0'da gimbal −53° ile +56° arasında eğdirilmişti. Tahta görüntüde
    yan yatırılamaz; gerekmiyor.
  - Kalkış tahtası (madde 2) ayrıca düşünülecek: kâğıt düz bir zemine bantlanabilir ya da sert bir levhaya
    yapıştırılır.
  - **1.0'ın 28 Ekim kaydı:** tahta düz; odak 960–964 px ve bozulma modeline duyarsız. Küçük A4 tahta, yalnız
    yakından (~0,5 m). Resmî dosya için araca tahta seçeneği gerekirdi.
  - **2 Aralık kayıtları:** sonuç (1043 px) geçersiz, kayıtlar değil. Kubbe iki kayıtta aynı (~2 mm); biçimi hesaba
    katınca odak 955–966 px. Araç bunu yapamıyor; yöntemin kendi payı ~%1.
  - **Yeni çekim:** en temiz; araç olduğu gibi çalışır. Sert tahta kalkış tahtası için zaten gerekiyor.
  - Bozulmadaki ayrılığı (tahtalar kenarda 8–14 px, düz kenarlar 2–3 px diyor) hiçbir yol büyük olasılıkla çözmez;
    bozulma her durumda küçük.
  - Sahibinin "5 m" isteği: tahta ~1,5 m'den uzakta okunmuyor (işaret hücresi 2 m'de ~1,5 px). 2 m isteğe bağlı
    denenir.
- **Kullanılmayan altı kayıt silindi** (sahibinin onayıyla; Geri Dönüşüm Kutusu'na taşındı, toplam ~124 MB):
  2 Aralık'ın yarım denemeleri `20261202_200250_731`, `_200534_208`, `_200727_565` ve 3 Aralık'ın kısa denemeleri
  `20261203_143312_385`, `_143337_002`, `_144530_338`. Kalan: iki kalibrasyon kaydı (3 Aralık), 2 Aralık'ın iki
  kaydı (bükük tahtanın kanıtı) ve `20261202_195329_024` (kayıp kare korumasının gerçek örneği; testler biliyor).
- **Çekim penceresi depoya** ("testleriyle depoya al"): `kasif.capture` ve `scripts/cekim.py`; 5 birim ve 4
  entegrasyon testi (sahte köprüyle), belgesi [CEKIM](bilesenler/CEKIM.md). Geçici araç
  (`data\araclar\kalibrasyon_kaydi.py`) artık gereksiz; depo dışında duruyor.
- **Madde 2'nin fiziksel denemeleri ertelendi:** sahibinin şu an vakti yok.
- **Gerçek bir haritalama uçuşu** (1.0'daki gibi elle tutulur): yakında isteniyor; acil değil, öncelik her zaman
  kalite. Sahibi yakında dersin hocasıyla görüşecek; önce raporlardan çalışacak.
- **Pencere boyu ve haritanın ayrıntısı** (sahibinin sorusu): "Hatırlatmalar"da; Faz 4a'da ölçülecek.

## Sahibin kararları (2026-12-02)

- **Canlı katmanın penceresi 3 kare.** Sahibinin sözü: "Evet, 3 kare."
  - Dayanağı: kalite testi, canlı katman düzeni ve kötü kare deneyleri ([KALITE_TESTI](bilesenler/KALITE_TESTI.md)).
  - Karar 0011, FAZ2.md, KALITE_TESTI, SOZLUK ve sunum güncellendi.
  - Karar 0011'e göre ölçek testinden (Faz 3) sonra gerekirse yeniden bakılır.
- **Bakış sıçramasına karşı önlemler.** Sahibinin sözü: "Evet, yaz." Karar 0011'e ve PLAN'ın Faz 3'üne yazıldı:
  - kaynakta önleme: otonomda gimbal de 15°'lik adımlarla çevrilir, elle uçuşta uyarı;
  - canlı katmanda sıçrama kuralı;
  - arka plan penceresi sıçramada bölünür;
  - yeni parça ve telemetri köprüsü;
  - köprü karesi Faz 3'te denenecek; "zayıf kare bağlantı karesi olamaz" kuralı ölçülmeden değişmez.

  Eşikler tek uçuştan; Faz 3'te yeniden ölçülür.

## Sahibin kararları (2026-12-01)

- **ToF haritalamada da kullanılabilir.** Sahibinin sözü: "orada biraz abartıya kaçmışız … gerekirse tof'u da
  haritalamada kullan, yer yüksekliğini en yüksek güvenilirlikle kayma yaşamadan ölçen sensörümüz o". AGENTS.md'deki
  kural, PLAN, SOZLUK, karar 0008 ve 0011 güncellendi.
  - Claude'un eklediği sınırlar: ToF tam altındaki ilk yüzeyi ölçer. 31 Ekim'de drone eşyanın üstündeyken ToF
    0,9 m, barometre 1,6 m dedi; 1.0'ın notlarında da eşyanın üstünde ToF 0,90 m, gerçek 1,70 m (yeniden
    ölçülmedi). Telemetride 0,1 m adımla geliyor. Menzil ~8 m (sahibi ve 1.0 notu; ilk yazılan ~5 m
    düzeltildi). DJI Mini 3'te ToF için ayrı bir sayı yayımlamıyor; sayfasındaki 0,5–10 m alt görüş sisteminin konum
    tutma aralığı. Bizim verimizle sınanmadı. Menzil dışında ve ToF'suz platformda sistem onsuz çalışır.
  - Canlıda kullanım: asıl işi ölçek düzeltmesi (sahibinin önerisi); son geçerli ölçümlerin ortancası, yalnız altta
    zemin varken. Claude'un iki ek önerisi de onaylandı: yükseklik çapası (zemin z = 0) ve emniyet (alttaki boşluk).
    Dikey denetimde de tanık.
  - DJI'ın kendi refleksleri (sahibinin gözlemi): zemine çok yaklaşınca alçalmayı durdurur, çubuk aşağı itilmeye
    devam ederse iner; altında aniden bir cisim belirince yalnız yükselir, yatay kımıldamaz. DJI'ın iniş onayı
    yüksekliği drone'dan okundu: 0,5 m (`ConfirmLandingHeight`); yükselme refleksinin eşiği de büyük olasılıkla bu. Sonuçları karar 0011'de (emniyet): otonomda zemine yakın sürekli alçalma
    komutu yok, en düşük yükseklik refleks eşiğinin üstünde; refleksle gelen dikey hareket hata sayılmaz. Otonom
    komutla (virtual stick) da çalışıp çalışmadıkları Faz 6'da sınanır.
  - Ölçüm yöntemi: ToF girdi olunca doğruluk ToF'la ölçülmez; geliştirmede aynı kayıt ToF'lu ve ToF'suz işlenip
    karşılaştırılır. Canlıda ToF geçerliyse hep kullanılır.
- Geçmiş: 2026-10-30'da (1.0) sahibi haritalamayı ToF'tan ayırmıştı. Gerekçeler: menzil, eşyanın üstünü ölçmesi,
  her platformda bulunmaması. Yeni karar bu üç sınırı koruyarak ToF'u yeniden kullanıma açıyor.

## Sahibin kararları (2026-11-30)

- **Faz 2–5 tasarım kararları:** oda taraması denemesinden çıkan dersler dört turda tartışıldı. Kararlar
  [karar 0011](karar/0011-kare-secimi-ve-saglamlik.md)'de; PLAN'a "Kare seçimi ve sağlamlık" bölümü eklendi, fazlar
  tablosu, harita, döngü kapama ve ölçüm bölümleri güncellendi. Özet:
  - kare seçici: dönüş 30°/s, yakınlık 0,5 m, susma 2 s; netlik düşükse fiziksel neden aranır; zayıf kare sarı;
    kaliteli görüntü yoksa yeniden çekim, iki denemede olmazsa "taranamadı";
  - sağlamlık denetimleri: ortak kare (büyük sıçrama; sahibinin önerisi), hız, dikey (Nested, barometre, ToF; üç
    tanıktan ikisi), yatay (yalnız duruş bilinince), yön; telemetri sınırları (yükseklik eksi olabilir);
  - pencere 6 kare, 2–3 ortak, üç katman; NVIDIA ayarı varsayılan kalır (taşmaya izin verir);
  - otonom taramada 15°'de bir durma; adım boyu kalite testiyle seçilir;
  - Faz 2'nin ilk işi kalite testi (kayıtlar ve TUM RGB-D); Faz 3'ün ilk işi kalibrasyon ve tahtayla ölçek testi.
- **ToF'un yeri:** 2026-12-01'de değişti; bkz. "Sahibin kararları (2026-12-01)".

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
  - Yol (sahibinin kararı): yalnız son hâlden. Resimler GitHub'ın dosya görünümünden kalktı. Eski commit'lerde
    duruyorlar; orada üç oda mozaiği daha var (`docs/img/harita_I1.jpg`, `harita_I4.jpg`, `engel_I2.jpg`; 28–29
    Ekim). Depo gizli: yalnız erişimi olan görebilir. Depo bir gün herkese açılacaksa geçmişten silmek yeniden
    düşünülür (geçmiş yeniden yazılır, commit kimlikleri değişir).
  - `main` ileri sarılırken git dosyaları asıl klasörden de siliyordu; önce yedeklendiler, sonra geri kondular.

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

- **Dayanıklılık deneyinin iki önerisi (madde 10):** sezme eşiği pencere boyuna göre (6 karede sabit 2° dar); sezilen
  pencerede önce birini çıkar, suçlu yeni kareyse yeni kare haritaya girmez.
- **Köprünün gimbal sınırı (soru):** köprü gimbali −90…+20°'ye sınırlıyor (`DroneLink.kt`, 1.0'dan gelen sınır;
  1.0'ın kalibrasyon çekiminde gimbal +56°'ye çıkmıştı). Kalibrasyon +20°'yle yetti; kalkış tahtası denemeleri 0°
  ve −90° istiyor. Yukarı bakan çekimler gerekirse sınır yükseltilir; köprü yeniden derlenip telefona kurulur.
  Şimdilik gerek yok.
- **Uçuşta ekran kartını kullanan uygulamalar (öneri):** hareketli duvar kâğıdı (Wallpaper Engine) ve tarayıcı
  kartı kullanınca Nested'in süreleri ±%50 oynuyor; uçuşta kapalı olmalı.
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

- **Pencere boyu ve haritanın ayrıntısı** (sahibinin sorusu, 2026-12-03): Faz 2'de 3, 4, 6 ve 8 karelik pencereler
  konumda neredeyse aynıydı; haritada da öyle mi, harita kare sayısıyla ayrıntılanmaz mı? Canlıda sahibinin ölçütü:
  seyir, engelden kaçış ve rota için yeterli mi. Claude'un yanıtı:
  - Haritanın ayrıntısını pencere boyu değil, küp boyu, görüntünün çözünürlüğü (Nested'in girişi 504 px), uzaklık
    ve bir yerin kaç kez, kaç açıdan görüldüğü belirler. Harita bütün anahtar karelerden birikir; pencere, her
    karenin derinliği ve yeri bulunurken birlikte bakılan kare sayısı.
  - Doğruluğa küçük bir etkisi olabilir: kalite testinde derinlik hatası büyük pencerede biraz düşük (masada
    %7,2'den %5,9'a); canlı düzende bu kazanç anlamlı çıkmadı (FAZ2). Rastgele gürültüyü harita zaten ortalar;
    ölçek hatasını (Nested yolu %5–10 kısa buluyor) pencere değil ToF ve tahta düzeltir.
  - Canlıda gecikme önemli: 3 kare 0,59 s, 6 kare 1,23 s; 1 m/s'de drone o arada 0,6 m'ye karşı 1,2 m yol alır.
    Arka plan katmanı (6 kare) haritayı sonradan iyileştirir (karar 0011).
  - Ölçülecek (Faz 4a): TUM'da aynı dizinin haritası 3 ve 6 karelik pencereyle kurulur, Kinect'in derinliğiyle
    karşılaştırılır: yüzey hatası, eksik yüzey, ince cisimler, hayalet küpler. Faz 4c'de engel uzaklığının (ESDF)
    hatası da. Fark seyir için önemsizse canlı katman 3 karede kalır.
- **Kalibrasyonun yeniden çekimi:** tek seferlik hatırlatma (`kasif-kalibrasyon-hatirlatma`) 3 Aralık'ta çalıştı ve
  kapandı; kalibrasyon aynı gün çekildi (Faz 3, madde 1).
- **TUM görselleri** (2026-12-03, sahibinin isteğiyle; ürün kodu değil, harita değil). `data\tum_gorsel\` (git dışı):
  - `tum_<masa|360>_veri.mp4`: dizinin kendisi, gerçek hızında (renkli kare, Kinect derinliği, kuşbakışı gerçek yol;
    anahtar kareler turuncu).
  - `tum_<masa|360>_nested.mp4`: Nested'in anahtar karelerdeki derinliği (3 karelik pencere), Kinect'le farkı ve
    kendi adımları uç uca eklenmiş "zincir". `tum_<masa|360>_3b.html`: üç nokta bulutlu 3B önizleme (Kinect + gerçek
    konum, Nested + gerçek konum, Nested + zincir).
  - Araç aynı klasörde (`tum_gorsel.py`; `veri`, `nested`, `cikti` adımları), sayılar `ozet.json`'da.
  - Derinlik sonuçları Faz 2'nin 3 karelik sonuçlarıyla aynı (masa: göreli hata %7,1, oran 0,95, şekil %3,5; 360:
    %10,1, 0,93, %4,3). Düzeltmesiz zincir: masada 8,8 m yolda sonda 0,09 m, en çok 0,15 m kaydı; 360'ta 6,0 m yolda
    0,15 m ve 0,22 m. Zincirin ölçeği 1,06–1,07, yani Nested yolu %6–7 kısa buluyor. Bu kayma ölçüsü değil, yalnız
    gösterim: pozların ölçümü Faz 3'ün taban çizgisinde (madde 10).
- **Tahta hazır** (2026-11-30, sahibinin bildirimi). Faz 2 bitince Faz 3 kalibrasyon ve ölçek testiyle başlar; ilk iş
  bir karenin kenarını cetvelle ölçmek (5 kare, iki yönde). 1.0'da 30 mm tasarlanmış, yazıcı 28 mm basmıştı.
- Faz 3: cetvel ya da mezura gerekecek. Veri setleri (TUM RGB-D, EuRoC, TartanAir V2) indirilmeden önce boyutlarıyla
  onay alınacak.
  - TUM RGB-D dizilerinin ortalama dönüş hızı (sitesinden, 2026-11-30): fr1/xyz 8,9°/s, fr1/desk 23,3, fr1/desk2
    29,3, fr1/room 29,9, fr1/360 41,6, fr1/rpy 50,1. Her biri 0,36–0,83 GB (cvg.cit.tum.de). Dönüş eşiğini ayarlamaya
    uygun: gerçek kamera, görüntüyü satır satır okuyor, konumu ölçülmüş.
  - TartanAir V2'nin görüntülerinde hareket bulanıklığı ve gürültü yok (onu kullanan 2026 tarihli bir çalışmaya göre,
    arXiv 2603.21785). Bulanıklık eşikleri onunla ayarlanamaz; geometri kararlarına (adım, pencere) yarar.
  - İndirilenler (2026-11-30, sahibinin onayıyla): `data\veri_setleri\tum\` (git dışı), arşiv olarak; 2026-12-01'de
    kalite testi için aynı klasöre açıldı.
    - `rgbd_dataset_freiburg1_desk.tgz`: 344 011 403 bayt; 613 RGB ve 595 derinlik görüntüsü; SHA-256
      `e983d6830916e66dc4a46a71368046b149b283de87769690e7aa4e0b9483530c`.
    - `rgbd_dataset_freiburg1_360.tgz`: 417 954 230 bayt; 756 RGB ve 755 derinlik görüntüsü; SHA-256
      `c4a4d631a2b23042df3de184bcc39267de251c4a78d65c7afca76805831a4e97`.
    - Kaynak `https://cvg.cit.tum.de/rgbd/dataset/freiburg1/<ad>.tgz`; TUM'un `webshare.cvg.cit.tum.de`'sine
      yönlendiriyor. ~3 MB/s, toplam ~4 dakika. gzip bütünlüğü tamam; içerikte mutlak yol ya da `..` yok. Her
      arşivde `rgb.txt`, `depth.txt`, `groundtruth.txt` ve `accelerometer.txt` var.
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
- **Pencere boyu ölçümü (2026-11-30, bu laptop, 504 × 280):**
  - İlk ölçüm sırasında sahibi bilgisayarı güç tasarrufuna almıştı; ölçüm yinelendi. Yinelenen ölçüm prizde,
    "En iyi performans" kipinde: kart hep en yüksek saat hızındaydı (2580–2595 MHz), güç ve ısı sınırına takılmadı.
  - Her boy iki geçişte ölçüldü, önce artan sonra azalan sırayla (5 çalıştırmanın ortancası); kartın gücü aynı anda
    `nvidia-smi` ile kaydedildi. Ayrılan: o anda kullanılan bellek; tutulan: PyTorch'un karttan alıp elinde tuttuğu.

  | Kare | Süre (artan / azalan) | Kare başına | Ayrılan / tutulan | Kartın gücü |
  |---|---|---|---|---|
  | 2 | 0,40 / 0,40 s | 0,20 s | 4,13 / 4,66 GB | 78 W |
  | 4 | 0,80 / 0,79 s | 0,20 s | 4,73 / 5,80 GB | 80–82 W |
  | 6 | 1,28 / 1,22 s | 0,20–0,21 s | 5,33 / 6,88 GB | 78–81 W |
  | 7 | 2,01 / 1,51 s | 0,22–0,29 s | 5,63 / 7,43 GB | 69–81 W |
  | 8 | 3,49 / 2,48 s | 0,31–0,44 s | 5,93 / 7,96 GB | 44–60 W |
  | 10 | 7,76 / 5,18 s | 0,52–0,78 s | 6,06 / 8,25 GB | 29–32 W |
  | 12 | 9,04 / 4,89 s | 0,41–0,75 s | 6,20 / 8,36 GB | 30–55 W |
  | 16 | 10,42 / 10,96 s | 0,65–0,69 s | 6,49 / 8,42 GB | 31–32 W |

  - Yavaşlama güç kipinden değil, bellek taşmasından (doğrulandı):
    - Kartta 8 GB var; boştayken başka uygulamalar 1,3 GB kullanıyor. 6 karede kart doluyor, yavaşlama 7 karede
      başlıyor (büyük olasılıkla önce PyTorch'un boş tuttuğu bölümler taşınıyor; bu zararsız).
    - Taşınca Windows fazlasını sistem belleğine koyuyor, kart veriyi PCIe üzerinden bekliyor. Kanıtı: 10–16 karede
      kart %100 meşgul görünürken gücü ~80 W'tan ~30 W'a düşüyor; hesap yapmıyor, bekliyor.
    - Taşmanın bedeli düzensiz: aynı boy iki geçişte 2 kata varan farkla sürdü (12 kare: 9,04 ve 4,89 s). Canlıda en
      tehlikelisi bu.
  - Hesabın kendisi kare sayısıyla doğru orantılı (~0,2 s/kare); bu laptopta sınır hesap değil, bellek.
  - Küçük pencereler ilk ölçümden %7–10 hızlı (6 kare: 1,38 s → 1,22–1,28 s); bu farkı güç kipi açıklayabilir.
  - Uçuşta yer istasyonunun görüntüsü ve 3B görünümü de kartın belleğini kullanacak; sınır 6 karenin altına inebilir.
  - Faz 2'de denenecek:
    - ayrılan ile tutulan arasındaki fark (8 karede 2 GB; PyTorch belleği parçalıyor);
    - ana gövde dışındaki katmanların da bf16'ya çevrilmesi;
    - motorun başlarken boş belleğe göre pencere boyu seçmesi; kare başına süre beklenenin çok üstüne çıkarsa
      taşmayı sezip pencereyi küçültmesi;
    - NVIDIA Denetim Masası'ndaki "CUDA - Sysmem Fallback Policy" varsayılan kalıyor, taşmaya izin veriyor (sahibinin
      kararı, 2026-11-30): uçuş sonrası katmanın büyük penceresi yavaş da olsa çalışır. Taşmayı motor kendisi sezer.
  - Betik `data\nested_deneme\pencere_olcum.py`; sonuçlar ve kartın kaydı `data\nested_deneme\pencere_olcum\`.
- **Telemetrideki hız DJI'dan 0,1 m/s adımla geliyor** (köprü yuvarlamıyor; `DroneLink.kt` değeri olduğu gibi
  yolluyor).
  - 31 Ekim uçuşunda yalnız 7 farklı değer var; uçarken örneklerin %83'ü tam 0.
  - Bu yüzden yavaş hareket görünmez, hızın tümlevi yer değiştirmeyi eksik ölçer.
  - Büyük tutarsızlığı yakalamaya yeter (1,75 m'ye karşı 0,11 m), ölçeği sınamaya yetmez.
  - Zamanla büyüyen kaba aralık işe yaramaz: k50–k55 penceresi 117 s; "her saniye ±0,05 m" ±5,9 m eder ve 1,75 m'yi
    kabul eder. DJI'ın konum tutması (±0,3 m) aralığı ancak drone'un gerçekten durduğu biliniyorsa sınırlar: hız 0
    okunurken de drone kımıldayabiliyor (aşağıda, "Dikey hareket").
  - 0 okunan hız "±0,05 m/s" demek değil: ~0,07 m/s'lik bir tırmanış da 0 okundu; büyük olasılıkla ±0,1 m/s.
  - Köprü uçuş kipini okuyor (`KeyFlightModeString`; bu uçuşta `OPTI`, görüntüyle konum tutma); kumanda çubuklarının
    konumunu ve pozlama süresini okumuyor.
  - Barometrik yükseklik kalkış noktasına göre (sahibinin uyarısı: çatıdan kalkışta eksi olur) ve zamanla kayıyor:
    kayıtlarda ToF sabitken yükseklik dakikada 0,2–0,3 m'ye kadar kaydı (28 Ekim 21:28'de 90 s'de 0,3 m; 22:51'de
    2 dakikada 0,5 m; 29 Ekim'de 2,5 dakikada 0,5 m; 31 Ekim'de 12 dakika boyunca ±0,2 m). Kısa aralıktaki farkı
    güvenilir, uzun aralıkta payı büyür. Eksi yükseklik kayıtlarda da var (28 Ekim, −1,1 m'ye kadar).
  - ToF'un menzili ~8 m (sahibi ve 1.0 notu; 2026-12-01'de ~5 m'den düzeltildi). DJI Mini 3'te ToF için ayrı bir sayı
    yayımlamıyor. Köprü DJI'ın "ToF kullanılıyor" bilgisini (`KeyIsUltrasonicUsed`) okuyor. Kayıtlarda drone hiç
    3,6 m'nin üstüne çıkmadı (ToF en çok 4,2 m); menzil bizim verimizle sınanmadı.
  - ToF kızılötesi ışıkla ölçer (uçuş süresi: ışığın gidip dönmesi). DJI'ın kitindeki adı (`KeyUltrasonicHeight`)
    eski drone'lardaki ses dalgalı (sonar) algılayıcıdan kalma.
  - DJI Mini 3 teknik verileri (dji.com/mini-3/specs): konum tutma yatayda ±0,3 m (görüntüyle) ya da ±1,5 m (GNSS),
    dikeyde ±0,1 m (görüntüyle); en yüksek yatay hız 16 m/s; rüzgâr dayanımı 10,7 m/s; odak sabit, 1 m–sonsuz.
    Alt görüş sistemi (görüntüyle konum tutma) 0,5–10 m yükseklikte; desenli, yansıtıcılığı %20'nin üstünde bir
    yüzey ve 15 lux'ün üstünde ışık ister (sahibinin aktardığı DJI verisi, 2026-12-01).
- **Dikey hareket (2026-11-30; 31 Ekim uçuşu, k50–k57):** k50→k54'te Nested'in bulduğu 0,28–0,31 m gerçek bir hareket.
  - k53 ile k54 arasında (396–401 s) drone ~0,26 m yükseldi: barometrik yükseklik 1,4 → 1,7 m, ToF 1,3 → 1,6 m. Hız
    bu sırada da [0, 0, 0] (tırmanış ~0,07 m/s). Uçuş kipi baştan sona `OPTI`.
  - Nested'in dönüşleri gimbal açılarına hizalandı (uyum 0,2–1,1°), yer değişimi yatay ve dikey diye ayrıldı:
    k50→k54 yatay 0,13 m, yukarı +0,25 m; k52→k54 yatay 0,02 m, yukarı +0,27 m (yükseklik +0,26 m, ToF +0,30 m).
    Nested tırmanışı doğru karede buluyor: k51–k53'te 0, k54'te +0,25 m.
  - Eski karşılaştırma (`tartisma_olcum.py`) Nested'in üç boyutlu hareketini telemetrinin yalnız yatayıyla
    kıyaslıyordu. Sahibinin ilk turdaki sezgisi doğruydu: hareketi hız görmedi, Nested gördü; yükseklik ve ToF
    Nested'i doğruluyor. (Oda taramasındaki %25–60'lık karşılaştırma yatayla yatayı kıyaslıyor; o geçerli.)
  - k55'in hatası yatay: k50→k55 yatay 1,74 m, yukarı +0,22 m (yükseklik +0,30 m). k55 yerine k56–k57: yatay 0,39 m
    (telemetrinin yatayı 0,45 m), yukarı +0,34 m.
  - Ders: dikey her pencerede yükseklik ve ToF ile denetlenebilir; yatayda hızın 0 okunması duruşu kanıtlamaz.
  - Betik `data\nested_deneme\yon_olcum.py`; asıl `2.0` klasöründe tek satır: `.venv\Scripts\python
    data\nested_deneme\yon_olcum.py src data\kayitlar\20261031_000429_514 data\nested_deneme\1031_oda\onbellek.npz`.
- **Alt kamera denemesi (2026-12-01; kapandı, sonuç olumsuz):** Mini 3'ün altında, ana kameradan ayrı bir alt görüş
  kamerası ve kızılötesi algılayıcı (ToF) var. Köprünün kullandığı MSDK 5.18'de "görüş yardımı"
  (`ICameraStreamManager.enableVisionAssist`, 5.12.0'dan beri) engel algılayıcısının görüntüsünü açıyor. Bilinmeyenler:
  Mini 3'te çalışıp çalışmadığı, görüntünün ayrı mı yoksa ana görüntünün köşesine gömülü mü geldiği. Alt kamera
  açılırsa zeminden yatay hareket ölçülebilir ("yatay cetvel yok" sorunu) ve sahibinin planladığı aşağı bakan
  kameranın işini görebilir.
  - **Sahibi onayladı (2026-12-01): "elinden geleni yap".** MSDK 5.18'in arayüzü Gradle önbelleğindeki jar'dan
    (`javap`) çıkarıldı: `enableVisionAssist`, `setVisionAssistViewDirection(VisionAssistDirection.DOWN)`,
    `VisionAssistStatusListener` (desteklenen yönler), `AvailableCameraUpdatedListener` ve ayrı bir akış türü
    `ComponentIndexType.VISION_ASSIST` var. `PerceptionManager`'ın `ObstacleData.getDownwardObstacleDistance()`'ı köprü
    zaten okuyor (`down_vis`).
  - **Deneme kodu yazıldı, commit yok:** `android_bridge/.../VisionAssistProbe.kt`; ekranda "ALT KAMERA DENEMESİ"
    düğmesi ve durum satırı (`activity_main.xml`, `strings.xml`, `MainActivity.kt`). Uçuş komutu vermez. ~20 s'de:
    kameraları ve görüş yardımının durumunu dinler, ana kameradan bir kare saklar, görüş yardımını açar, yönü aşağı
    çevirir, `VISION_ASSIST`'ten ham paket ve kare toplar, ana kameradan bir kare daha saklar (gömülü mü?), görüş
    yardımını kapatır. APK çalışma kopyasında derlendi (2026-12-01 12:13, Kotlin testleri 10/10); telefona kurulmadı.
  - **Sıradaki adım:** sahibi laptopu telefonun erişim noktasına bağlar, telefonda kablosuz hata ayıklamayı açar,
    drone'u ve kumandayı masada açar (uçuş yok), köprüyü açar. `adb` ile kurulur (`adb install -r
    app/build/outputs/apk/debug/app-debug.apk`), düğmeye basılır. Sonuç: logcat (`adb logcat -s VisionAssistProbe`)
    ve telefonda `/sdcard/Android/data/com.droneharitalama.bridge/files/alt_kamera/<an>/` (`rapor.txt`,
    `ana_once.jpg`, `ana_sonra.jpg`, `alt_*.jpg`; oda görüntüsü içerir, depo dışında kalır). Kablosuz adb olmazsa:
    USB ile kur, kumandayla dene, USB ile dosyaları al.
  - **İlk sonuç (2026-12-01 12:21 ve 12:22, iki deneme, aynı): Mini 3 görüş yardımını desteklemiyor.** Kullanılabilir
    kameralar yalnız `[LEFT_OR_MAIN]`; desteklenen yönler `[]`; açma isteği `REQUEST_HANDLER_NOT_FOUND`
    (`FLIGHTASSISTANT.AssistantVideoEnabled:-1`), yani drone'un yazılımında bu isteği karşılayan bir işleyici yok. Yön
    `PARAM_INVALID`; `VISION_ASSIST`'ten 0 paket, 0 kare; ana görüntü değişmedi (1280×720). Kurulum USB ile yapıldı
    (kablosuz adb telefonu bulamadı). Dosyalar `2.0\data\alt_kamera\` (git dışı).
  - **İkinci deneme hazırlandı:** DJI'ın kitinde görüntü veren başka anahtar yok; ama alttaki görüş sisteminin durum
    anahtarları var. Deneme bunları da okuyor: görüş yardımı desteği (`KeyAssistantVideoSettable`), konum tutma
    kalitesi (`KeyVisionPositioningLevel`, `KeyFusionPositioningLevel`, `KeyIsWithoutVisionPosition`), aşağı kaçınma
    (`KeyDownwardsAvoidanceDistance`, sahibinin gözlediği refleks eşiği olabilir), iniş koruması, ToF'un önünün
    kapalı olması (`KeyToFOcclusionWarning`), `PerceptionInfo` (aşağı uyarı ve fren mesafesi).
  - **İkinci sonuç (2026-12-01 12:28, iki deneme, aynı; drone masada, motorlar kapalı):** DJI'ın kendi bayrakları da
    olumsuz: `IsAssistantLiveSupport: false`, `IsVisionAssistedPositioningSupport: false`. Alttaki kameranın görüntüsü
    resmî yolla alınamaz. Resmî olmayan yollar (DJI'ın iç haberleşmesi, drone yazılımını kurcalamak) önerilmedi:
    drone'u bozma riski, DJI'ın kullanım koşulları, sahibinin "DJI Fly decompile edilmez" kuralı. Okunanlar:
    - `ConfirmLandingHeight: 0.5`, `LandingProtectionEnabled: true`: DJI 0,5 m'de iniş onayı istiyor; sahibinin
      gözlediği eşikle aynı. Köprü iniş onayını zaten yolluyor (`land_confirm`).
    - `PerceptionInfo`: aşağı engelden kaçınma açık (tür `BRAKE`), görüntüyle konum tutma açık; uyarı ve fren
      mesafeleri 0,0 (Mini 3 bildirmiyor). `ObstacleData` boş; 1.0 uçuşlarında da `down_vis` hep boştu.
    - `UltrasonicHeight: 1`: DJI ToF'u tam sayı desimetre veriyor; telemetrideki 0,1 m adımın nedeni bu (köprü
      yuvarlamıyor, `/10.0` ile metreye çeviriyor). Masada `IsUltrasonicUsed: false`.
    - `PositioningDataSource: NONE`, `IsVisionSensorUsed: false` (yerde). Uçuşta "DJI görüntüyle mi konum tutuyor"
      sorusunu yanıtlayabilirler; yatay denetimin koşulu için aday, uçuşta sınanmalı.
    - Mini 3'te yok (`REQUEST_HANDLER_NOT_FOUND`): görüş yardımı ayarı, aşağı kaçınma mesafesi ve açma, iniş koruma
      türü, ToF'un önü kapalı uyarısı, yere yakın ipucu, görüntüyle ve birleşik konum tutma seviyesi, görüntüsüz konum.
    - Yerde zaman aşımı (uçuşta yanıt verebilir): iniş korumasının durumu, görüş algılama durumu, görüş sistemi
      uyarısı, drone'un konum kaynağı, alt yardımcı ışık.
    - B planı (Faz 3'te konuşulacak): ana kamera aşağı bakabiliyor (gimbal −90°); taramanın arasında kısa süre aşağı
      bakıp zeminin kaymasını ToF'la ölçekleyerek yatay hareket ölçülebilir.
  - **Temizlik (sahibinin onayıyla, 12:33):** deneme kodu köprüden çıkarıldı; yedeği
    `2.0\data\alt_kamera\deneme_kodu\` (`VisionAssistProbe.kt` ve köprüdeki değişikliğin diff'i). Temiz köprü
    yeniden derlendi (Kotlin testleri 10/10, APK'da deneme kodundan iz yok) ve telefona USB ile kuruldu.
    Telefondaki deneme çıktıları (`files/alt_kamera/`) duruyor; kopyaları `2.0\data\alt_kamera\`.
  - **Faz 3'e not:** yatay denetim yazılırken köprünün telemetrisine kumanda çubuklarıyla birlikte
    `PositioningDataSource` ve `IsVisionSensorUsed` eklenir ve uçuşta sınanır.
- **Sıçrama denetimi (2026-11-30; sahibinin önerisi: "büyük sıçramalara dikkat"):** pencereler 2–3 kare paylaşınca
  hatalı kare iki pencerede farklı yere düşüyor.
  - [50..55] ile [53..58] üç kare paylaşıyor. Gimbal açılarına hizalanıp k54'e göre okununca k53 ve k54 iki pencerede
    1 cm içinde aynı yerde, k55 1,48 m farklı yerde. Üç ortak kareden ikisi tutuyor; suçlu k55.
  - Sağlam durumda ([53..58] ile [52, 53, 54, 56, 57, 58]) ortak kareler 7–8 cm içinde.
  - [53..58]'de k55 doğru yerde (k54'ten 0,43 m; dönüşte kameranın çizdiği çember dahil): aynı yere bakan k56
    orada. "İkiz" bulgusuyla uyumlu.
  - Hız sınırı k55'i yakalamazdı: k54 ile k55 arasında 71 s var; 1,8 m saniyede ~2,6 cm eder.
  - Betik `data\nested_deneme\sicrama_olcum.py`; `yon_olcum.py` ile aynı argümanlar.
- **Bulanık kare incelemesi (2026-11-30; 31 Ekim uçuşu, k49–k57):**
  - k50 en bulanık anahtar kare (netlik 17; bakış 86°/s aşağı inerken) ama zararsız: penceresindeki k53 ve k54 aynı
    kanepeye net bakıyor. k55 daha az bulanık (99; 40°/s sola dönerken) ama zincirin suçlusu: penceresinde o yöne
    bakan başka kare yok (en yakını 35° ötede). k56 da dönerken çekilmiş (36°/s); onunla kurulan pencerede k57 aynı
    yere net bakıyor, sonuç tutarlı. Üç örnekte belirleyen bulanıklığın derecesi değil, aynı yere bakan net bir
    "ikiz"in olup olmadığı. Faz 2'de bütün pencerelerde sınanacak.
  - Netlik ölçüsü (Laplace varyansı) kenar sayar: keskin düz duvarlar k36, k86, k94'ün netliği 21–29; çok bulanık
    k50'ninki 17, bulanık k55'inki 99 (aynı ölçekte, küçük görüntüden).
  - Netlik dönüşte güvenilmez: tam boy görüntüde k55'ten önceki 3 s (kamera neredeyse duruyor) 110–150, dönüşün
    içindeki bulanık kareler (30°/s üstü) 116–191 puan aldı; dağınık sehpa puanı yukarı çekiyor. k50'de ise netlik belirgin düştü
    (150 → 15–49). Ayıran yalnız dönüş hızı: k55 40°/s, düz duvarlar 0°/s.
  - Seçici iki kareyi de dönüşün ortasında aldı: 15°'lik eşik dönerken aşıldı, sonraki 0,4 s de dönüşün içindeydi.
    Seçilen andan 0,5–1 s sonra net kare vardı (k50'nin çevresi 23 → 690; k55'inki 152 → 891).
  - 102 anahtar karenin 5'i 20°/s'den hızlı dönerken seçilmiş (k13, k50, k55, k56, k101), 24'ü 10°/s'den hızlı.
    20–30°/s arasında hiç yok: beşi de 30°/s'nin üstünde (32–87°/s), yani 20 ve 30°/s eşikleri aynı kareleri yakalar.
    ~10°/s'de dönerken seçilenler net (düz duvar k94 dışında 112–523).
  - Görüntüler (oda görüntüsü; depo dışında) `data\nested_deneme\1031_oda\bulanik\`; betikler
    `data\nested_deneme\bulanik_inceleme.py` ve `duz_duvar.py`.
- **Tam oda taraması denemesi (2026-11-29; sahibinin isteği, ürün kodu değil):**
  - Kayıt: 31 Ekim uçuşu, 722 s, 21 660 kare.
  - Yöntem:
    - Anahtar kare: bakış 15° döndüğünde ya da drone 0,4 m yer değiştirdiğinde, sonraki 0,4 s'nin en net karesi.
      Sonuç: 102 anahtar kare.
    - 21 Nested penceresi; her pencere 6 kare, ardışık pencereler bir kareyi paylaşır.
    - Pozlar ortak kare üzerinden zincirlendi; bulut 3 cm'lik küplerle seyreltildi.
  - Süre, toplam 198 s:
    - kod çözme, koruma, fark tahmini ve seçim 156 s (kare başına 7,2 ms; canlıda 33 ms'lik kare aralığının ~%22'si);
    - model yükleme 12–16 s;
    - Nested 25,8 s: pencere medyan 1,26 s, en çok 5,32 GB. Ekran kartı uçuşun %3,6'sında meşgul olurdu;
    - birleştirme 2 s.
  - Doğruluk:
    - yön, gimbal yaw'ıyla 2,4° içinde (medyan 0,6°);
    - ortak karede iki pencerenin derinlik oranı 0,92–1,12;
    - kameranın zeminden yüksekliği ToF'tan ~0,15 m fazla, yani ~%10 ölçek sapması. 213–232 s'deki 0,8–0,9 m fark
      ölçüm hatası değil: drone mobilyanın üstündeydi, ToF mobilyaya ölçtü;
    - yer değiştirme: tek bir yanlış pencere haritayı ikiye böldü (aşağıda, "Ortadaki duvar"). Onun dışında pencere
      hareketleri telemetrinin hız tümlevinden ~%25–60 fazla. Telemetri hızı 0,1 m/s adımla geldiği için bu fark
      ölçeği sınamaz (yukarıda); ölçek sorusu Faz 3'te tahtayla kesinleşir.
  - **Ortadaki duvar (sahibinin sorusu: aynadan mı?):** ayna değil, tek bir yanlış pencere.
    - Yatağın arkasındaki duvar (273–281 s) ile kanepenin arkasındaki duvar (627–637 s) aynı uzun duvar. Kamera iki
      kez de aynı yöne bakıyor (gimbal yaw 116° ve 118°) ve duvarı doğrudan görüyor; haritada 1,4 m ayrı çıktılar.
    - Neden, k50–k55 penceresi (354–471 s): telemetriye göre drone 0,11 m kımıldadı, Nested 1,73 m hareket buldu.
      - Penceredeki altı kare zayıftı: ikisi dönerken çekilmiş bulanık kare, biri dümdüz aşağı bakış. Aralarında büyük
        açı sıçramaları var ve iki dakikaya yayılmışlar.
      - Bulanık son kare sonraki pencerenin bağlantı karesiydi; hata sonraki her şeye taşındı.
    - Doğrulama: yalnız o pencerenin hareketi telemetriyle değiştirildi.
      - Duvara dik bakan karede (k94) iki kopya arasındaki fark 1,43 m'den 0,27 m'ye indi.
      - Oda tek parça oldu: 7,8 × 5,7 m yerine 7,8 × 4,6 m.
    - Kare kare deneme (2026-11-30): suçlu tek bir kare, k55. 471 s'de, drone 35° dönerken çekilmiş, bulanık.
      - Altı kareyle hareket 1,75 m çıkıyor; k55 çıkarılınca 0,28–0,31 m (gerçek bir tırmanış: "Dikey hareket").
      - Öteki bulanık kare (k50) çıkarılınca sonuç değişmiyor.
      - k55 yerine k56 ve k57 konunca 0,52 m (yatay 0,39 m; telemetrinin yatayı 0,45 m).
      - k55, Nested'in ölçek çarpanını da bozuyor: 1,28 → 1,47–1,59.
    - Faz 2–5 için dersler sahibiyle tartışılıyor ("Sahibin kararını bekleyenler").
    - Ayna ayrı bir tehlike: 1.0'da ayna kapaklı dolabın ardında sahte zemin çıkmıştı. Bu taramada aynanın etkisi
      ayrıca aranmadı.
  - Gerçek uçuş için:
    - anahtar kare en çok 1,2/s geldi (5 s içinde), aralıkların medyanı 2,7 s;
    - 3 karelik pencere 0,59–0,63 s (2026-11-30'da iki kez ölçüldü), saniyede ~1,6 kareye yetişir;
    - bir engelin haritaya girmesi ~1,3–2 s; bu yüzden "dur, bak, haritala, ilerle" uçuşu.
  - Dosyalar: `data\nested_deneme\oda_tarama.py`, `oda_sablon.html` ve `1031_oda\` (`bulut.html`, `ustten.png`,
    `duvarlar.png`, `tani.csv`, `sonuc.json`; oda görüntüsü içerir, depo dışında). İnceleme betikleri
    (`ayna_inceleme.py`, `duzeltilmis.py`) ve düzeltilmiş görünüm `data\nested_deneme\1031_oda_duzeltilmis\`'te. Ara veri
    `1031_oda\onbellek.npz`'de (47 MB; anahtar karelerin görüntüsü, derinliği ve pozu; `oda_tarama.py` üretir).
    Tartışma ölçümleri onu okur: `tartisma_olcum.py` (bozuk pencere) ve `pencere_olcum.py` (pencere boyu).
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
| 2026-11-29 | Claude (Opus 5.5) | Sahibinin kararı: GitHub'dan yalnız son hâlden silinsin. DURUM ve FAZ1 raporu gönderim sonrasına göre güncellendi. Gönderilecek commit'ler denetlendi: anahtar ve oda görüntüsü yok. Üç harita yedeklendi, dal `main`'e ileri sarıldı, haritalar asıl klasöre geri kondu (git dışı, SHA-256 aynı). `main` GitHub'a gönderildi: Faz 1'in beş commit'i. Sıradaki: Faz 2. |
| 2026-11-29 | Claude (Opus 5.5) | Sahibinin isteği: Faz 2'den önce eski kayıtla tam oda taraması. 31 Ekim uçuşu (12 dakika): 102 anahtar kare, 21 Nested penceresi. Toplam 198 s; bunun 25,8 s'si Nested, 156 s'si bütün karelerin çözülmesi ve seçim. Yön telemetriyle 2,4° içinde; yükseklik ToF'tan ~0,15 m fazla; yer değiştirme birikiyor (aynı duvar ~0,3 m'ye kadar kayık). Gerçek uçuşta yapılabilirlik değerlendirildi ("Hatırlatmalar"). Sonuç sahibinin ekranında açıldı; dosyalar depo dışında. Depodaki kod değişmedi (yalnız DURUM.md); commit yok. Sıradaki: Faz 2. |
| 2026-11-29 | Claude (Opus 5.5) | Sahibinin sorusu: odanın ortasındaki duvar aynadan mı? İnceleme: ayna değil. Aynı uzun duvar (yatağın ve kanepenin arkası) iki kez, 1,4 m ayrı çizilmiş. Neden tek bir pencere (k50–k55, 354–471 s): drone 0,11 m kımıldamışken Nested 1,73 m hareket buldu (bulanık kareler, dümdüz aşağı bakış, büyük açı sıçramaları); hata bağlantı karesiyle sonrasına taşındı. Yalnız o pencere telemetriyle düzeltilince fark 0,27 m'ye iniyor, oda tek parça. Dersler "Hatırlatmalar"da (kare seçici, pencere sağlamlık denetimi). Düzeltilmiş görünüm sahibinin ekranında açıldı; dosyalar depo dışında. Depodaki kod değişmedi (yalnız DURUM.md); commit yok. Sıradaki: Faz 2. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibinin dersler üzerine görüşleri: kare seçici, sağlamlık denetimi, zincir, döngü kapama, ölçek, test senaryoları; hepsi tartışmaya açık. Tartışma için ölçüldü: bozuk pencerenin suçlusu tek bir kare (k55, dönerken bulanık); k55 yerine sonraki iki kare konunca Nested ile telemetri tutuyor (0,52 m ve 0,45 m). Pencere boyu: 6 kareye kadar kare başına ~0,22 s, 8 karede üç kat. Telemetrideki hız DJI'dan 0,1 m/s adımla geliyor; yavaş hareket görünmüyor. Öneriler sahibine sunuldu; karar bekleniyor. Depodaki kod değişmedi (yalnız DURUM.md); commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibi, pencere boyu ölçülürken fanlar yüzünden bilgisayarı güç tasarrufuna aldığını söyledi; ölçüm yinelendi: prizde, "En iyi performans" kipinde, her boy iki geçişte, kartın gücü ve saat hızı `nvidia-smi` ile kaydedilerek. Sıçrama yine var ve 7 karede başlıyor; nedeni güç kipi değil, bellek taşması (doğrulandı): 10–16 karede kart %100 meşgul görünürken gücü 80 W'tan 30 W'a düşüyor. Hesap ~0,2 s/kare ile doğru orantılı; sınır bellek. Ölçüm betikleri ve ara veri (`onbellek.npz`) `data\nested_deneme`'ye kopyalandı. Karar önerileri hâlâ sahibinin onayını bekliyor; commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibinin ikinci tur görüşleri: kare seçici ("ikisi de bulanık derse reddet"), telemetri aralıkları ve fiziksel sınırları (testleriyle), üç katman (uçuş sonrası dahil), döngü kapamanın maliyeti, kalite testinin şimdiden yapılması, tahta hazır. Bulanık kareler incelendi ve sahibine gösterildi: k50 en bulanık ama zararsız (penceresinde aynı yere net bakan kareler var), k55 daha az bulanık ama tek tanık; netlik dönüşte güvenilmez, dönüş hızı ayırıyor; keskin düz duvarların netliği bulanık kareler kadar düşük. DJI verileri doğrulandı (konum tutma ±0,3 m, 16 m/s, rüzgâr 10,7 m/s, odak 1 m–sonsuz). Öneriler 13 maddede toplandı ("Sahibin kararını bekleyenler"); son onay bekleniyor. Commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibinin üçüncü tur görüşleri: maddelerin çoğu onaylandı. Eşiklerin başlangıcı sahibinin değerleri (dönüş 30°/s, yakınlık 0,5 m, susma 2 s); NVIDIA ayarı varsayılan kalıyor; otonom taramada 15°'de bir durma. Açık sorular verilerle sınandı: köprü uçuş kipini okuyor, kumanda çubuklarını ve pozlamayı okumuyor; bu uçuşta 20–30°/s arasında anahtar kare yok; TartanAir V2'de hareket bulanıklığı yok; TUM RGB-D dizilerinin dönüş hızları. Bulgu ve düzeltme: k50→k54'teki 0,28 m'nin çoğu gerçek bir tırmanış (Nested yukarı +0,25 m; yükseklik +0,26, ToF +0,30; hız 0 okunuyordu). Eski karşılaştırma üç boyutluyu yatayla kıyaslıyordu; sahibinin sezgisi doğruymuş. Duruş sınırı için koşullu öneri, kaliteli görüntü yoksa ne yapılacağı ve otonom taramanın adımı sahibine sunuldu. Commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibinin dördüncü tur görüşleri: otonom tarama (15°'de durma, tek kare; adım boyu testle), kaliteli görüntü yoksa yapılacaklar, eşikler, TUM RGB-D (kalite testine de) onaylandı. Dikey denetime katıldı, iki uyarıyla: ToF ~5 m'ye kadar, barometrik yükseklik kalkış noktasına göre. Kayıtlarda sınandı: barometrik yükseklik ToF'a göre dakikada 0,2–0,3 m'ye kadar kayıyor, eksi değerler var; drone hiç 3,6 m'yi geçmemiş. Dikey denetim farklara ve üç tanıktan ikisine dayandırıldı. Yatay denetimi sahibi anlamadı; üç durumla yeniden açıklandı, açık tek madde o. Commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibi dikey ve yatay denetime katıldı, "büyük sıçramalara dikkat" önerdi. Sınandı: pencereler üç kare paylaşınca k55 iki pencerede 1,48 m ayrı yere düşüyor, öteki ortak kareler 1 cm içinde (sağlam durumda 7–8 cm); hız sınırı k55'i yakalamazdı (71 s). Tartışma kapandı: kararlar karar 0011'e ve PLAN'a yazıldı ("Kare seçimi ve sağlamlık" bölümü; fazlar tablosu, harita, döngü kapama, ölçüm). ToF'un son üründe dikey denetimde isteğe bağlı tanık olması sahibine bildirildi. Faz 2'nin başlaması ve TUM RGB-D indirmesi sahibinin onayını bekliyor. Commit yok. |
| 2026-11-30 | Claude (Opus 5.5) | Sahibinin isteğiyle (önce yalnız indirme) TUM RGB-D'nin fr1/desk (344 MB) ve fr1/360 (418 MB) arşivleri `data\veri_setleri\tum\`'a indirildi. Boyutlar sunucuyla aynı, gzip bütünlüğü tamam, tehlikeli yol yok; SHA-256 kaydedildi. Arşivler açılmadı. AGENTS.md'nin ortam tablosuna veri setlerinin yeri eklendi. Faz 2'nin başlaması sahibinin onayını bekliyor. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibinin kararı: ToF gerektiğinde haritalamada da kullanılabilir (yer yüksekliğini kaymadan ölçen en güvenilir algılayıcı). Claude sınırları ekledi: tam altındaki ilk yüzeyi ölçer (eşya), 0,1 m adım, menzil; sistem ToF'suz da çalışır; ToF girdi olunca doğruluk ToF'la ölçülmez. AGENTS.md'deki kural, PLAN, SOZLUK, karar 0008 ve 0011 güncellendi; Claude'un yerel belleğindeki eski "yalnız görüntü" notu düzeltildi. Faz 2'nin başlaması sahibinin onayını bekliyor. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibi ToF menzilini ~8 m diye düzeltti ve DJI'ın sayfasından 0,5–10 m'yi aktardı. Claude ayırdı: o sayı alt görüş sisteminin (kamera) konum tutma aralığı; DJI Mini 3'te ToF için ayrı sayı yayımlamıyor. Konum tutmanın koşulları yatay denetime eklendi. Sahibinin sorusu (canlıda ToF): ToF'lu/ToF'suz karşılaştırma yalnız geliştirmede; canlıda ToF geçerliyse hep kullanılır, asıl işi ölçek düzeltmesi (sahibinin önerisi). Claude'un iki ek önerisi (yükseklik çapası, emniyet) sahibinin görüşünü bekliyor. AGENTS, PLAN, SOZLUK, karar 0011 ve DURUM güncellendi. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibi ToF'un iki ek kullanımını onayladı (yükseklik çapası, emniyet) ve DJI'ın reflekslerini bildirdi (zemine yakın alçalırken durma ve iniş; altta beliren cisimde yalnız yükselme). Emniyet maddesi buna göre yazıldı (karar 0011, PLAN Faz 6). Sahibinin soruları yanıtlandı: Mini 3'te ayrı bir alt görüş kamerası var; MSDK 5.18'in "görüş yardımı" Mini 3'te çalışıyor mu bilinmiyor, masada denenebilir (sahibinin kararı bekleniyor); ToF kızılötesi uçuş süresiyle ölçer. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibi alt kamera denemesini onayladı ("elinden geleni yap"). MSDK 5.18'in arayüzü `javap` ile çıkarıldı: görüş yardımı, aşağı yönü ve ayrı `VISION_ASSIST` akış türü var. Köprüye deneme eklendi (`VisionAssistProbe.kt`, ekranda düğme ve durum satırı); APK derlendi, Kotlin testleri 10/10. Telefona kurulmadı: sahibinin telefonu, kumandayı ve drone'u masada hazırlaması bekleniyor. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Alt kamera denemesi masada yapıldı (kablosuz adb telefonu bulamadı, USB ile kuruldu). Sonuç olumsuz: Mini 3 görüş yardımını desteklemiyor (`REQUEST_HANDLER_NOT_FOUND`, `IsAssistantLiveSupport: false`); yalnız ana kamera akışı var. İkinci denemede alttaki görüş sisteminin anahtarları okundu: iniş onayı yüksekliği 0,5 m (sahibinin gözlediği eşik), ToF tam sayı desimetre (0,1 m adımın nedeni), aşağı kaçınma açık; konum tutma seviyesi anahtarları Mini 3'te yok; `PositioningDataSource` ve `IsVisionSensorUsed` uçuşta sınanmaya aday. Deneme kodu çalışma kopyasında, telefonda deneme sürümü kurulu. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibinin onayıyla temizlik: deneme kodu köprüden çıkarıldı (yedeği `data\alt_kamera\deneme_kodu\`), temiz köprü derlendi (Kotlin 10/10, APK'da iz yok) ve telefona USB ile kuruldu (12:33). Alt kamera maddesi "Hatırlatmalar"a taşındı ve kapandı. Faz 3'e not: telemetriye `PositioningDataSource` ve `IsVisionSensorUsed` (karar 0011'in yatay denetimi). Faz 2'nin başlaması sahibinin onayını bekliyor. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibinin isteğiyle bu dalda commit: Faz 2–5 kararları (karar 0011, PLAN), ToF kuralı (AGENTS, SOZLUK, karar 0008) ve DURUM (bulgular, alt kamera denemesi). Yalnız belgeler; `main`'e birleştirilmedi, push yok. Sıradaki: Faz 2'nin kalite testiyle başlaması (sahibinin onayı). |
| 2026-12-01 | Claude (Opus 5.5) | Sahibinin onayıyla dal asıl klasördeki `main`'e ileri sarılarak birleştirildi (`6a61f43` → `a5c5f89`); asıl klasörde izlenen değişiklik yok (1.0 arşivindeki izlenmeyen dosyalara dokunulmadı). Push yok: `main` GitHub'dakinin bir commit önünde. Bu DURUM güncellemesi henüz commit'lenmedi. |
| 2026-12-01 | Claude (Opus 5.5) | Sahibinin onayıyla `main` GitHub'a gönderildi (`6a61f43..a5c5f89`). Gönderimden önce denetlendi: tek commit, yalnız metin belgeleri; ikili dosya, görüntü ve anahtar izi yok. DURUM'daki birleştirme ve gönderim notları commit'lenmedi. Sıradaki: Faz 2'nin kalite testiyle başlaması (sahibinin onayı). |
| 2026-12-01 | Claude (Opus 5.5) | Faz 2 (sahibi moladayken, onayıyla): motor, sahte motor, TUM okuyucu, hata ölçüleri, kalite testi, telemetri sınırları, ekran kartı süreci ve pencere seçici yazıldı; birim testleri geçiyor; kalite testi tam çalıştı; SINIRLAR.md yazıldı; Nested yüklemesi hızlandırıldı (GPU'da doğrulanmadı). Kullanım sınırında yarıda kaldı; kaldığı yer ve sıradaki adımlar "Şu an"da. Commit yok. |
| 2026-12-01 | Claude (Opus 5.5) | Faz 2 bitti (sahibinin "kaldığın yerden devam et" isteğiyle): Nested'in yeni yüklemesi eskisiyle aynı sonucu veriyor (sınandı; 9,6 → 4,4 s); ısınma eklendi (ilk pencere 1,27 → 0,61 s); GPU testleri geçti (yeniden başlama 6,5 s, 3 kare p95 0,61 s); seçicinin eşiği 1,6 → 1,3; MOTOR, KALITE_TESTI, SÖZLÜK, README; tam kapı geçti (319/319, kapsam %99,11); FAZ2.md ve FAZ2.pdf (13 sayfa). Commit yok: sahibinin isteğini bekliyor; canlı pencere boyu sahibinin kararı. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin sorusu ("3, 4 ve 6 arasında hiç fark yok mu?") üzerine: pencere boyu bulgusunun ilk özeti yanlıştı (kalınlık, gimbal ve ortak kare farkı boylar arasında karşılaştırılamaz), düzeltildi. Canlı katman düzeni tek seferlik deneyle ölçüldü: 3 kare aynı ya da daha iyi; öneri 3 kare (3–4 yerine). KALITE_TESTI, FAZ2.md, sunum (FAZ2.pdf, 15 sayfa), SOZLUK, DURUM. Kod değişmedi; commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin sorusu ("kötü veride hangisi dayanıklı?") üzerine dayanıklılık deneyi: beş gerçek kötü kare (kaçtı / yakalandı; sezme, birini çıkar, dayanak değişimi) ve 1 064 pencerede yapay bulanıklık. Bulanıklık tek başına zararsız; asıl tehlike büyük bakış sıçraması; çöküşlerin hepsi her boyda sezildi; birini çıkar hiçbir pencereyi bozmadı. Öneri 3 kare değişmedi; üç yeni öneri sahibinin kararına. KALITE_TESTI, FAZ2.md, sunum (FAZ2.pdf, 16 sayfa), SOZLUK, DURUM. Kod değişmedi; commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin kararı: canlı pencere 3 kare (karar 0011, DURUM, FAZ2, KALITE_TESTI, SOZLUK, sunum). Sahibinin sorusu ("büyük bakış sıçramalarına karşı ne yapılabilir?") üzerine: 331 uçuş penceresinde çöküşlerin hepsi büyük adım (>25°) ile geniş kapsamın (>45°) birlikte olduğu pencerelerde; sıçrama kuralı ekran kartında denendi, devreye girdiği 9 durumda çöküşlerin hepsi kalktı; uzak geçmişten çapa ters döndürüyor. Önlemler sahibinin kararına. Sunum 17 sayfa. Kod değişmedi; commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin kararı ("Evet, yaz"): bakış sıçramasına karşı önlemler karar 0011'e (yeni madde, sonuçlar) ve PLAN'a (kare seçimi bölümü, Faz 3 ve Faz 6 satırları) yazıldı: kaynakta önleme, sıçrama kuralı, arka planda bölme, yeni parça ve telemetri köprüsü; köprü karesi Faz 3'te denenecek. DURUM, FAZ2, KALITE_TESTI, SOZLUK, sunum güncellendi. Kod değişmedi; commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin isteğiyle Faz 2 bu dalda tek commit'te toplandı: kod, testler, belgeler, rapor ve sunum. Commit'ten önce hızlı kapı geçti (tam kapı 2026-12-01'de geçmişti; kod o günden beri değişmedi); anahtar ve görüntü taraması temiz. `main`'e birleştirilmedi, push yok. Kesin kimlik için `git log`. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin onayıyla dal asıl klasördeki `main`'e ileri sarılarak birleştirildi (`a5c5f89` → `84e4ef4`). Öncesinde denetlendi: asıl klasörde izlenen değişiklik yok, dalın eklediği dosyalarla çakışan dosya yok. Push yok: `main` GitHub'dakinin bir commit önünde. Bu DURUM ve FAZ2.md güncellemesi henüz commit'lenmedi. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin onayıyla `main` GitHub'a gönderildi (`a5c5f89..84e4ef4`). Gönderimden önce denetlendi: tek commit, 39 dosya; tek ikili dosya FAZ2.pdf (şematik çizimler); görüntü, anahtar izi ve yapay zekâ imzası yok. DURUM ve FAZ2.md'deki birleştirme ve gönderim notları commit'lenmedi. Sıradaki: Faz 3 (kamera kalibrasyonu ve tahtayla ölçek testi). |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin onayıyla Faz 3 başladı. İş sırası "Faz 3 işleri"ne yazıldı (11 madde). Kalibrasyon araçları kuru denendi: `kaydet.py` ve `kalibre.py` çalışıyor (tahtasız kayıtta beklenen ret). Sahibinden beklenen: tahtanın 5 karesini iki yönde ölçmek, kartona yapıştırmak, çekim için drone ve köprüyü hazırlamak. Commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Faz 3 madde 4 (sahibinin onayıyla, kalibrasyon hazırlığı sürerken): kare seçici (`kasif.selector`, SECICI.md, 12 test); kaynağın karelerine hız, yükseklik ve ToF eklendi (KAYNAK, 1 test). 31 Ekim uçuşunda 101 anahtar kare, dönerken alınan 0 (eski seçim 5), zayıf 0, 45°'yi aşan 2 adım. SOZLUK: kare seçici, netlik, zayıf kare. Hızlı kapı geçti (kapsam %96,5; seçici ve kaynak %100). Commit yok. Açık: netlik eşiğinin veriyle ayarı; "0,4 m / 0,3 m" yorumu sahibine soruldu. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin isteği ("notları sen yazmıştın, kontrol et"): "15° / 0,4 m / 0,3 m" oturum kayıtlarında arandı. Claude'un 30 Kasım'daki eşik tablosundan çıkmış ("15°, 0,4 m, 0,3 m"); sahibi aynen benimsemiş; uzunlukların yönü hiçbir yerde açıklanmamış. Karar 0011, SECICI ve DURUM'da netleştirildi: yatayda 0,4 m, dikeyde 0,3 m; gerekçe yazıldı (hız telemetrisi yavaş yükselişi görmüyor). Kod değişmedi (seçici zaten böyle). Commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Faz 3 madde 1, kamera kalibrasyonu: sahibi tahtayı ölçüp kartona yapıştırdı, çekim birkaç denemede alındı. Kayıtlar tek başına yetmedi; `calibration.select` grup başına 5 görünüm alıyor, `kalibre.py` birden çok kaydı birlikte alıyor (6 test). Sonuç `kalibrasyon\mini3-01_1280x720.json`: fx / fy 1043,5 ± 4,1 / 1037,7 ± 4,2 px, hata 0,39 px (doğrulamada 0,38). Bulgu: yastık bozulması, kenarlarda ~30 px, köşelerde 40–46 px (iki kayıt tek tek de aynı yönde). Görüş açısı artık bozulmayla hesaplanıyor: 60,6° (eski formül 63,0°; sahibine önce bu bildirilmişti), testi eklendi. Madde 6 genişletildi: bozulma düzeltmesi, madde 3 ve 5'ten önce. Kapı önce kaldı: yarıda kalan bir denemede (`20261202_195329_024`) gerçek bir duraklama. Kod doğru; kayıt testleri yeni duraklamayı biliyor, KORUMA güncellendi (üç duraklamanın izi aynı, kareler kaybolmamış). KALIBRASYON, KORUMA, SOZLUK, PLAN, OLCUM, DURUM. Hızlı kapı geçti (323 test, kapsam %96,55); yavaş kayıt testi de geçti. Commit yok. |
| 2026-12-02 | Claude (Opus 5.5) | Sahibinin sorusu ("kalibrasyon iyi oldu mu, tekrara gerek var mı?"): seçilen 60 görünüm 60 kez yeniden örneklendi. Odak 1045 ± 9,6 px (~%1; OpenCV ±4 px diyordu), bozulma kenarda 31 ± 3 px; tahta görüntü köşelerine 45–71 px yaklaşmış. Değerlendirme: tekrar gerekmiyor; madde 2 bağımsız denetleyecek. KALIBRASYON ve DURUM güncellendi. Kod değişmedi; commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Faz 3 madde 6'ya başlarken kalibrasyon tahtadan bağımsız sınandı (çekül denemesi: gerçekte düz kenarlar). 27 Kasım ekran çerçevesi (563 kenar), 31 Ekim ve 5 Kasım uçuşları düzeltmesiz hâlde düz; kalibrasyonun düzeltmesi onları büküyordu. Nedeni: karton tahta ~3 mm bükük (cv2.calibrateCameraRO ve 3 parametreli kavisle bulundu; hata 0,39 → 0,23–0,25 px). 2 Aralık kalibrasyonu geçersiz (odak %9 uzun, sahte yastık bozulması); dosya depodan çıkarıldı (data\kalibrasyon_gecersiz). Düzeltilmiş tahmin: odak ~955 px, görüş açısı ~67°, bozulma küçük; bozulma düzeltmesi büyük olasılıkla gereksiz. Önceki "iyi, tekrar gerekmiyor" değerlendirmesi yanlıştı. Madde 1 yeniden açıldı; yeniden çekim sahibinin kararını bekliyor. KALIBRASYON, DURUM, SOZLUK (çekül denemesi), PLAN, OLCUM; calibration.py'de bir yorum. Hızlı kapı geçti (323 test). Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle TUM görselleri (ürün kodu değil): iki dizinin videosu, Nested'in anahtar kare çıktısının videosu ve 3B önizleme (`data\tum_gorsel\`, git dışı; "Hatırlatmalar"). Nested yeniden çalıştırıldı; derinlik sonuçları Faz 2'yle aynı. Kalibrasyonun yeniden çekimi için yerel hatırlatıcı kuruldu (3 Aralık 12:00). Kod ve testler değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin önerisiyle 1.0'ın 28 Ekim kalibrasyon kaydı (`20261028_174449_299`, 2.0'ın kayıtlarında) 2.0'ın aracıyla, tahtanın tanımı geçici betikte değiştirilerek ölçüldü: tahta düz (en çok 0,45 mm), hata 0,29 / doğrulama 0,30 px, odak 963,5 px (tahtanın biçimiyle 966,7), 2 Aralık'ın düzeltilmiş tahminiyle ve Nested'le %1 içinde; yeterli. Kare 28 mm (sahibinin hatırladığı doğru); 30 mm sanılsa da iç parametreler aynı. Çekül denemesinde iki tahta da bozulmayı 27 Kasım kenarlarına göre fazla buluyor (yöntem ayrılığı, tahta değil). Kullanılması sahibinin kararını bekliyor. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin sorusu üzerine üç kalibrasyon yolu karşılaştırıldı: 1.0'ın kaydında odak bozulma modeline duyarsız (960–961 px); 2 Aralık'ın kubbesi iki kayıtta aynı (~2 mm), biçimi hesaba katınca odak 955–966 px, düz sanılınca 989–1133 px; yeni çekim en temiz. Öneri: 1.0'ın sayıları geçici, yeni çekim kalkış tahtasıyla. KALIBRASYON ve DURUM güncellendi. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin kararı: kalibrasyon yeni çekimle (sert ve düz tahta; aynı tahta kalkış tahtası olacak). Çekim senaryosu adım adım KALIBRASYON'a yazıldı: hazırlık (yapıştırma, ölçüm, düzlük denemesi), yakın kayıt 0,7 m'de 17 duruş, uzak kayıt 1,3 m'de 13 duruş, isteğe bağlı 2 m. 5 m olmaz: tahta ~1,5 m'den uzakta okunmuyor. "Sahibin kararları (2026-12-03)" bölümü eklendi. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin önerisiyle çekim yöntemi değişti: kâğıt 1.0'daki gibi düz bir yüzeye bantlanacak, drone elde gezdirilecek. 1.0 kaydında doğrulandı: o duvar tahtası düzdü, gimbal −53° ile +56° arasında eğdirilmiş ve 243 görünüm yukarı ya da aşağı eğik. Gimbal kamerayı düz tuttuğu için dikey eğiklik gimbal tekerleğiyle, yatay eğiklik drone'u döndürerek. Senaryo KALIBRASYON'da yeniden yazıldı (yakın 13, uzak 13 duruş). Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle kalibrasyon çekim penceresi (geçici araç, depo dışında, `data\araclar\kalibrasyon_kaydi.py`): gimbal +45°, 0°, −45° ve kaydı başlat, bitir düğmeleri; canlı önizleme, 3 × 3 ızgara, duran tahta ve eğiklik göstergesi (eğiklik yönleri yapay tahtayla doğrulandı). Sahte köprüyle uçtan uca sınandı: kayıt I-kareyle başlıyor, drone'un adı kayıtta, kalibrasyon aracı okuyor. Pencere telefonun köprüsüne (10.230.177.104) bağlı açıldı; çekim sahibinde. Kod depoya girmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Gerçek köprüde bulunan hata düzeltildi: `kasif.lag` bağlanınca ilk telemetrideki eski gimbal anını (gimbal 20 s'den uzun kımıldamamışsa) geçmişe alıp budarken geçmişi boşaltıyor ve IndexError'la çöküyordu; canlı kaynağın kare okuyucusu duruyordu (önizleme gelmedi). Eski açı artık geçmişe girmiyor; test `test_stale_first_angle_is_skipped`. Hata ilk denemede iki kısa kayıt bıraktı (`20261203_143312_385`, `_143337_002`; 152 ve 435 kare): kalibrasyona yaramaz, silinmeleri sahibine sorulacak. Kapı çekimden sonra çalıştırılacak. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Faz 3 madde 1 bitti: kalibrasyon iki kayıtla yeniden çekildi (kâğıt düz bir yüzeye bantlı, drone elde, gimbal PC penceresinden). Odak 963,0 / 961,1 px, hata 0,18 px, doğrulama 0,19 px, kapsama %92, tahta düz (en çok 0,21 mm), odak modele ve uzaklığa duyarsız; 1.0'ın kaydıyla 0,5 px fark. `scripts/kalibre.py ... --yaz` ile `kalibrasyon/mini3-01_1280x720.json` yazıldı. Tam kapı geçti (334 test, kapsam %99,12; bugünün kayıtları dahil). KALIBRASYON ve DURUM güncellendi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin onayıyla kullanılmayan altı kayıt silindi (Geri Dönüşüm Kutusu, ~124 MB). KALIBRASYON'a sahibinin deneyimi yazıldı: yatay eğiklik ve alttan bakış sorunsuz, yukarıdan bakış zor (büyük olasılıkla tavan ışığının mürekkepte parlaması); uzak kayıtta alttan bakışın hiç tutmaması uzaklıktan. Sahibinin isteğiyle commit. |
| 2026-12-03 | Claude (Opus 5.5) | Commit `534bd70` (oturum dalı; Faz 3: kare seçici, kalibrasyon, lag düzeltmesi, belgeler). Madde 2'nin fiziksel denemeleri planlandı (kaydırma, menzil, aşağı bakış); çekim penceresine −90° düğmesi ve canlı konum ölçümü eklendi (bugünkü kayıtla sahte köprüde sınandı). Pencere açık, köprüyü bekliyor. Commit sonrası değişiklik yalnız DURUM. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle çekim penceresi testleriyle depoya alındı: `kasif.capture`, `scripts/cekim.py`, belgesi CEKIM, sözlükte "Çekim penceresi"; KALIBRASYON'un çekim adımları pencereye göre yazıldı. `calibration`'a kameranın tahtaya göre yeri (`place`; PnP ITERATIVE, IPPE tahtaya dik bakışta kararsızdı), dosya adı ve okuma eklendi; canlı kaynağa `Sink` arayüzü; testlere yeri bilinen sentetik tahta kamerası (`BoardCamera`). 5 birim, 4 entegrasyon testi; komut satırı testi sahte pencereyle (bir süreçte ikinci Tk bir kez açılamadı). Bulgu: köprü gimbali yukarıda +20°'de sınırlıyor (`DroneLink.kt`); 3 Aralık kayıtlarında gimbal −47° ile +20° arasında, düğmedeki +45° yanıltıcıydı: düğme +20° oldu, KALIBRASYON düzeltildi. Madde 2'nin fiziksel denemeleri ertelendi (sahibinin vakti yok); pencere boyu ve haritanın ayrıntısı sorusu Hatırlatmalar'a, ölçümü Faz 4a'ya yazıldı. Tam kapı: ilk çalıştırmada üç GPU süre testi kaldı (3 kare p95 0,81–0,86 s, yeniden başlama 11,2 s; Wallpaper Engine ve tarayıcılar kartı kullanıyordu, motor kodu değişmedi), tek başına yinelenen test geçti; ikinci tam çalıştırma geçti: 343 test, kapsam %98,95. Sahibinin isteğiyle commit. |
