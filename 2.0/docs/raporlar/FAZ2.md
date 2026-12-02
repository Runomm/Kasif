# Faz 2 raporu: Nested motoru

- **Tarih:** 2026-11-30 – 2026-12-02 (12-02: canlı katman deneyi, kötü kareye dayanıklılık, pencere boyu bulgusunun
  düzeltilmesi)
- **Dal:** `claude/droneharitalama-devam-cbdb18`
- **Commit:** 2026-12-02, sahibinin isteğiyle bu dalda; `main`'e birleştirilmedi.

## Ne yapıldı

Faz 2, Nested'i (DA3 Nested Giant-Large 1.1) sistemin bir parçası yaptı: kare penceresi girer; derinlik, kamera
pozları ve kamera bilgisi çıkar. Motor ayrı bir süreçte çalışıyor, çökerse ya da takılırsa yeniden başlıyor, bellek
taşarsa pencereyi küçültüyor. Fazın ilk işi kalite testiydi: Nested'i nasıl kullanacağımızı ölçerek seçmek.

```mermaid
flowchart LR
    kaynak["Kaynak (Faz 1)"] -- "telemetri" --> bekci["Telemetri bekçisi"]
    bekci --> asm["Assembler"]
    kaynak -- "kareler" --> asm
    asm --> secici["Kare seçici (Faz 3)"]
    secici --> pencere["Pencere"]
    boy["Pencere boyu seçici"] -.-> pencere
    pencere --> surec["Ekran kartı süreci"]
    surec --> motor["Nested motoru"]
    motor --> sonuc["Derinlik, poz, kamera, güven"]
    sonuc --> zincir["Pencere zinciri (Faz 3)"]
    sahte["Sahte motor"] -. "testlerde" .-> surec
    kalite["Kalite testi"] --> motor
```

1. **Kalite testi** (`kasif.tum`, `kasif.evaluation`, `kasif.quality`, `scripts/kalite_testi.py`;
   [KALITE_TESTI](../bilesenler/KALITE_TESTI.md)):
   - veri: TUM RGB-D'nin iki dizisi (gerçek konum ve derinlikle) ve 31 Ekim oda uçuşu (telemetriyle);
   - denenen: pencere boyu (3, 4, 6, 8), bf16 ve fp32, adım boyu (15°, 25°, 40°), kare seçici (yalnız yavaş
     kareler), kamera bilgisi;
   - ölçü: ilk kareye göre ve ardışık kareler arası hata, metrik ölçek, derinlik, duvar kalınlığı, gimbal ve
     barometreyle tutarlılık, ortak karelerin tutarlılığı, ikiz bulgusu, süre ve bellek.
2. **Motor arayüzü ve Nested motoru** (`kasif.engine`, `kasif.nested`; [MOTOR](../bilesenler/MOTOR.md)):
   - ön ve son işleme ekran kartında; kamera bilgisi isteğe bağlı girdi;
   - ana gövde bf16, başlıklar fp32;
   - yükleme hızlandırıldı: model boş parametrelerle kurulup değerler dosyadan atanıyor; ~9,6 s'den ~4,4 s'ye.
3. **Ekran kartı süreci** (`kasif.engine_process`): motor ayrı süreçte; çökme ve takılmada yeniden başlıyor; motorun
   hatası süreci öldürmüyor; sağlık sayaçları. Her başlatmada "hazır"dan önce ısınma: yeni başlamış motorda ilk
   pencere iki kat sürüyordu (3 kare 1,27 s; sonrakiler 0,61 s).
4. **Pencere boyu seçici** (`kasif.sizer`): başlarken belleğe sığan boy; çalışırken taşmayı süreden sezip pencereyi
   küçültme.
5. **Sahte motor** (`kasif.fake_engine`): sanal bir kutu odadan kesin derinlik ve poz; gecikme, bellek ve hata
   taklidi.
6. **Telemetri sınırları** (`kasif.limits`; [SINIRLAR](../bilesenler/SINIRLAR.md)): mutlak ve sıçrama sınırları,
   zaman, tekrarlayan aşmada güvenilmezlik. Assembler sınırı aşan örneği kullanmıyor. Sözleşmeye dört telemetri alanı
   eklendi: hız, yükseklik, ToF, pil ([ILETISIM](../bilesenler/ILETISIM.md)).

## Bileşenler ve önemli işlevler

| Bileşen | Önemli işlevler | Belge |
|---|---|---|
| Motor arayüzü (`kasif.engine`) | `Window`, `Result`, `Engine`; `processed_size` (504 × 14'ün katı), `scale_intrinsics`, `relative` | [MOTOR](../bilesenler/MOTOR.md) |
| Nested motoru (`kasif.nested`) | `NestedEngine.run`: ekran kartında ön işleme, Nested, c2w pozlar; `available_gb`; `_load` ve `_empty_parameters` (hızlı yükleme) | [MOTOR](../bilesenler/MOTOR.md) |
| Ekran kartı süreci (`kasif.engine_process`) | `EngineProcess.run`: boruyla pencere; çökme ve takılmada yeniden başlatma; `Health` | [MOTOR](../bilesenler/MOTOR.md) |
| Pencere boyu seçici (`kasif.sizer`) | `WindowSizer.fit` (bellek kuralı), `observe` (taşmada küçültme) | [MOTOR](../bilesenler/MOTOR.md) |
| Sahte motor (`kasif.fake_engine`) | `Room.depth` (ışın izleme), `Orbit`, `FakeEngine`, `FakeSpec` | [MOTOR](../bilesenler/MOTOR.md) |
| TUM okuyucu (`kasif.tum`) | `load`, `pose_at` (ara değerleme, slerp), `Sequence.depth_image` | [KALITE_TESTI](../bilesenler/KALITE_TESTI.md) |
| Hata ölçüleri (`kasif.evaluation`) | `relative_errors`, `step_errors`, `best_scale`, `depth_errors`, `thickness`, `shared_consistency`, `align_rotations`, `select_keyframes`, `windows` | [KALITE_TESTI](../bilesenler/KALITE_TESTI.md) |
| Kalite testi (`kasif.quality`) | `evaluate`, `score`, `twins`, `run_all`, `flight_source` | [KALITE_TESTI](../bilesenler/KALITE_TESTI.md) |
| Telemetri sınırları (`kasif.limits`) | `TelemetryGuard.check`, `values` | [SINIRLAR](../bilesenler/SINIRLAR.md) |

## Kapı sonuçları

Tam kapı (yavaş ve ekran kartlı testler dahil), 2026-12-01:

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | Temiz |
| Biçim (`ruff format --check`) | 99 dosya biçimli |
| Tip (`mypy --strict`) | 24 kaynak dosyada sorun yok |
| Testler (birim / entegrasyon) | 319/319 geçti: 275 birim, 44 entegrasyon (7'si ekran kartlı; 9 yavaş); 4 dk 54 s. Faz 1'de 249'du. |
| Kapsam | %99,11 (3102 satır, 816 dal). Denenmeyenlerin çoğu ayrı süreçte çalışan kod (motor sürecinde motorun kurulması, sahte motorun çökme ve takılma taklidi) ve sahte köprü. |

Testlerin iki uyarısı DA3'ün kendi kodundan: `register_new_resolver` ve `torch.jit.script` kullanımdan kalkıyor.

## Ölçümler (25010)

| Özellik | Ölçü | Eşik | Sonuç |
|---|---|---|---|
| Performans | 3 karelik pencere süresi, p95 | ≤ 0,7 s | 0,59 s (kalite testi); 1280 × 720 karelerle 0,61 s, kamera bilgisiyle de 0,61 s. Öteki uygulamalar kartı kullanırken 0,66–0,70 s: geçti ama payı az. |
| Performans | En yüksek ekran kartı belleği | ≤ 7 GB | 4,43 GB ayrılan, 5,24 GB tutulan (3 kare) |
| Performans | Model yükleme; ısınma | Ölçülür | ~4,4 s (önce ~9,6 s); ısınma 1,3 s |
| Güvenilirlik | Motor süreci çökünce yeniden başlama | ≤ 10 s | 6,5 s, ısınma dahil; sonraki ilk pencere 0,61 s |
| Güvenilirlik | Bellek taşmasında toparlanma | Toparlanır | Isınmış motorda bellek kuralının seçtiği 4 kare taşmıyor (0,81–0,84 s); 10 karelik pencere 6 pencerede 8 kareye indi |
| Güvenilirlik | Bozuk telemetri | Ayıklanır, çökmez | 46 116 örnekte 37 atıldı: 31'i simülatör, 6'sı kaza anı; normal uçuşta 0 |
| İşlevsel uygunluk | Ardışık kareler arası hata (TUM) | Ölçülür | 2,2–2,6 cm, 0,7–0,9° |
| İşlevsel uygunluk | Derinlik (TUM) | Ölçülür | Şekil hatası %3–4; metrik ölçek %5–10 kısa |
| İşlevsel uygunluk | Telemetriyle tutarlılık (uçuş, 3 kare) | Ölçülür | Gimbal farkı 0,38°, dikey fark 3,7 cm, ortak kare 0,8 cm ve 0,21° |
| Bakım yapılabilirlik | Kapsam; belgeli bileşen | ≥ %90; %100 | %99,11; 9 bileşenin 9'unun belgesi var |

## Kalite testinin bulguları

Ayrıntı: [KALITE_TESTI](../bilesenler/KALITE_TESTI.md).

- **Pencere boyu:** büyük pencere canlı katmana doğruluk getirmiyor.
  - Kalite testinde (komşu pencereler 2 kare paylaşıyor) ardışık kareler arası hata pencere boyuyla değişmiyor;
    derinlik büyük pencerede biraz iyi (masada %7,2'den %5,9'a).
  - Duvar kalınlığı, gimbal ve ortak kare farkı boylar arasında karşılaştırılamaz: pencerenin kapsadığı açıya ve
    komşu pencerelerin örtüşmesine bağlı. İlk özet "büyük pencerede artıyor" diyordu; yanlıştı, 2026-12-02'de
    düzeltildi.
  - Canlı katman düzeninde (her pencere tek yeni kare ekler; 2026-12-02) yeni karenin yerleşmesi 3 karede aynı ya da
    daha iyi. Yön hatası 360'ta 0,83° (4 kare 0,97°, 6 kare 0,94°), uçuşta 0,64° (0,69°, 0,87°); farklar anlamlı
    (p ≤ 0,013). Son adım her boyda aynı; derinlikteki küçük kazanç anlamlı değil.
  - Süre hızla artıyor: uçuş karelerinde 3 kare 0,59 s, 4 kare 0,81 s, 6 kare 1,23 s, 8 kare 2,5 s (taşma).

  **Karar: canlı katmanda 3 kare (sahibi, 2026-12-02).**
- **16 bit:** aynı pencerelerde bf16 ile fp32 arasında fark yok. fp32 karta sığmıyor (3 kare 4,6 s). bf16 kalıyor.
- **Kamera bilgisi:** TUM'un kalibrasyonunu vermek derinliği ve duvar kalınlığını kötüleştirdi. Nested pozları kendi
  kamerasıyla buluyor; başka bir kamera yalnız ölçeğe verilince ikisi birbirini tutmuyor. Varsayılan: verilmez.
- **Metrik ölçek:** Nested sahnenin biçimini iyi (şekil hatası %3–4), büyüklüğünü %5–10 küçük buluyor. ToF'la ölçek
  düzeltmesi (Faz 3) bunun için gerekli.
- **Adım boyu:** 25° 15° kadar iyi, 40° kötü; 15° kalıyor.
- **Kare seçici:** masada yalnız yavaş kareler daha iyi (yön hatası 1,31° → 0,84°). 360'ta yavaş kare az ve seyrek,
  sonuç kötü: "2 s'de iyi kare yoksa zayıf kare al" kuralı (karar 0011) gerekli.
- **k55 yeniden üretildi:** oda taramasındaki hatalı pencere kalite testinde de çıktı. Dönerken çekilmiş iki kareyle
  (55, 56) 54'ten başlayan pencerelerde ortak kare farkı 6–131°'ye çıktı; olağanı 0,24°. 6 karelik pencerede aynı
  kareler doğru. İkizi olan kare de bozuldu: ikiz tek başına güvence değil. Ortak kare denetimi (karar 0011) bu hatayı
  açıkça yakalıyor; kare seçicinin 30°/s kuralı bu iki kareyi zaten almazdı.
- **Kötü kareye dayanıklılık (2026-12-02):** beş gerçek kötü kare (seçiciden kaçtı / yakalandı) ve 1 064 pencerede
  yapay bulanıklıkla ölçüldü ([KALITE_TESTI](../bilesenler/KALITE_TESTI.md), "Kötü kareye dayanıklılık"):
  - bulanıklık tek başına zararsız (1 064 pencerede 1). Asıl tehlike ardışık kareler arasındaki büyük bakış
    sıçraması (50–87°) ve Nested'in sıçramadan sonraki bir kareyi dayanak seçmesi;
  - hiçbir boy bağışık değil. Çöküşlerin (5°'den büyük) hepsi her boyda sezildi. 3 kare, kare kaçınca en az zarar
    gördü: en kötü 4,7° (4 kare 28,9°, 6 kare 14,2°); 2°'yi aşan hatalarının hepsi sezildi;
  - birini çıkar hiçbir pencereyi bozmadı, iki çöküşü düzeltti. Dayanak kareyi değiştirmek bazen işe yarıyor, genel
    kural değil. Kareyi atıp yerine kare koymamak pencereyi bozabiliyor.
- **Bakış sıçramasına karşı önlem (2026-12-02):** 331 uçuş penceresinde çöküşlerin hepsi, 25°'den büyük adım ile
  45°'den geniş kapsamın birlikte olduğu pencerelerde.
  - Sıçrama kuralı denendi: çapalar son 3 kareden ve yeni kareye 45°'den yakın; yoksa 2 kare ya da yeni parça.
  - Kuralın devreye girdiği 9 durumda çöküşlerin hepsi kalktı (en çok 2,8°); öteki pencereler değişmez.
  - Uzak geçmişten çapa pencereyi ters çevirebiliyor (177–179°).

## Plandan sapmalar

- **Canlı katmanın pencere boyu fazın sonunda seçildi:** PLAN "boylar Faz 2'nin kalite testiyle seçilir" diyor;
  karar 0011'e göre seçim sahibinin. Kalite testi ve iki ek deneyden sonra sahibi 3 kareyi seçti (2026-12-02).
- **Kalite testine eklenenler:**
  - ardışık kareler arası hata: ilk kareye göre hata pencere uzadıkça kendiliğinden büyüyor, boyları adil
    karşılaştırmıyordu;
  - duvar kalınlığı (karar 0011'de vardı): penceredeki karelerin aynı yüzeyi ne kadar ayrı koyduğu;
  - "sürekli yavaş dönüş": drone'la böyle bir uçuş yok; TUM'da yalnız yavaş dönüşte çekilmiş karelerle taklit edildi.
- **Kötü kareye dayanıklılık ayrıca ölçüldü (2026-12-02):** sahibinin sorusu üzerine; kalite testinin ortancaları
  çoğunlukla iyi karelerden geliyordu.
- **Canlı katman düzeni ayrıca ölçüldü (2026-12-02):** kalite testinin pencereleri canlı katmanınkine
  benzemiyordu: orada 2 ortak kare, canlı katmanda tek yeni kare. Sahibinin sorusu üzerine yapılan tek seferlik deney
  ([KALITE_TESTI](../bilesenler/KALITE_TESTI.md), "Canlı katman düzeni").
- **Kamera bilgisi girdisi var ama varsayılan kapalı:** TUM'da zararlı çıktı.
- **Planda olmayan:**
  - yükleme hızlandırıldı; KALITE'nin yeniden başlama hedefi (≤ 10 s) bununla tuttu;
  - "eksik" 6 ağırlığın aslında ortak bir katmanın takma adları olduğu bulundu; eski açıklama düzeltildi.

## Faz sonu öz denetimi

- **Kendi hatalarım:**
  - sahte motorun hata tetikleyicileri sayaçla çalışıyordu; yeniden başlayan süreçte sayaç sıfırlanınca aynı hata
    yineleniyordu. Kare kimliğine bağlandı;
  - pencere boyu seçicinin eşiği (1,6 kat) hafif taşmayı (1,5 kat) kaçırıyordu; ölçümle 1,3'e indirildi;
  - ikinci tam kalite testi sırasında başka iş çalıştırdım, süreleri geçersiz oldu; süreler temiz ilk çalışmadan
    alındı;
  - pencere boyu bulgusunu yanlış özetledim ("büyük pencerede duvar kalınlığı, gimbal ve ortak kare farkı artıyor").
    Bu ölçüler pencerenin kapsadığı açıyla ve komşu pencerelerin örtüşmesiyle kendiliğinden değişiyor; boyları adil
    karşılaştırmıyor. Sahibinin sorusu üzerine 2026-12-02'de düzeltildi; canlı katman düzeni ayrıca ölçüldü.
- **Eskimiş belge:** ILETISIM ve KAYNAK'taki test sayıları eskiydi (55 → 59, 11 → 14); düzeltildi.
- **Gizlilik:** belgelerde ve sunumda oda görüntüsü yok; şemalar çizim. Kalite testinin sonuçları git dışında.
- **Anahtar:** köprü ve DJI anahtarı değişen dosyaların hiçbirinde yok.

## Bilinen sınırlar ve açık konular

- **Süreler ortama bağlı:** öteki uygulamalar (hareketli duvar kâğıdı, tarayıcı) ekran kartını kullanınca süreler
  ±%50 oynuyor ve 3 karelik pencere bütçenin sınırına geliyor. Uçuşta bunlar kapalı olmalı.
- **Uçuşta gerçek konum yok:** doğruluk TUM'da ölçüldü; uçuşta yalnız tutarlılık. Gerçek değer Faz 3'te tahtadan.
- **Pencere zinciri yok:** hata pencereler art arda eklenince birikir; Faz 3'ün işi. Ortak kare denetimi de Faz 3'te.
- **Kalibrasyon yok:** Faz 3'ün ilk işi. Kamera bilgisinin yararı Mini 3'ün kalibrasyonuyla yeniden denenecek.
- **Telemetri bekçisi:** uzun bir boşluktan sonra gelen ilk örnek bozuksa sonraki sağlam örnekler en çok boşluk kadar
  atılabilir; kazada gövdenin hızlı dönüşü atılıyor (emniyet denetçisi kazayı ham telemetriden görmeli, Faz 6).
- **İkiz bulgusu için örnek az:** uçuşta 9 bulanık kare.
- **Sıçrama eşikleri tek uçuştan:** 25°, 45° ve "son 3 kare" bu uçuşun 331 penceresinden; TUM'da büyük sıçrama yok.
  Betik ve sonuç git dışında (`data/kalite_testi/20261202_173242_sicrama/`).
- **Dayanıklılık tek uçuşta, beş olayla ölçüldü:**
  - "yakalandı" durumunda yerine kare yok, bu yüzden kötümser;
  - hızlı dönerken çekilen karede gimbal başvurusu birkaç derece belirsiz;
  - yapay bulanıklık kayan deklanşörün eğriliğini taklit etmiyor;
  - betiği ve sonucu git dışında (`data/kalite_testi/20261202_162141_dayaniklilik/`).
- **Canlı katman deneyi tek seferlik:** betiği kodda değil, sonucuyla birlikte git dışında
  (`data/kalite_testi/20261202_155008_canli/`). Pencere zinciri olmadığından çapaların yeri gerçek değerden ya da
  gimbalden alındı.
- **Testlerin uyarıları DA3'ün kodundan:** `register_new_resolver` ve `torch.jit.script` kullanımdan kalkıyor.

## Sahibin kararları

- Canlı katmanın penceresi 3 kare (2026-12-02).
- Bakış sıçramasına karşı önlemler (2026-12-02): kaynakta önleme, canlı katmanda sıçrama kuralı, arka planda bölme,
  yeni parça ve telemetri köprüsü; köprü karesi Faz 3'te denenecek. Karar 0011'e ve PLAN'ın Faz 3'üne yazıldı
  ([KALITE_TESTI](../bilesenler/KALITE_TESTI.md), "Bakış sıçramasına karşı önlem").

## Sahibin kararını bekleyenler

1. Faz 2'nin `main`'e birleştirilmesi ve gönderilmesi (commit 2026-12-02'de bu dalda yapıldı).
2. Dayanıklılık deneyinden iki öneri:
   - sezme eşiği pencere boyuna göre (6 karede sabit 2° dar);
   - sezilen pencerede önce birini çıkar; suçlu yeni kareyse yeni kare haritaya girmez.

## Sonraki faz: Faz 3, konum

- **İçerik (PLAN):** ilk iş kamera kalibrasyonu (çekim ve rapor) ve tahtayla ölçek testi; kare seçici; pencere
  zinciri ve sağlamlık denetimleri; IMU (koşullu), poz grafiği; kalkış tahtasının ölçü aleti olarak doğrulanması;
  TUM RGB-D, EuRoC, TartanAir V2.
- **Çıkış ölçütü:** kalibrasyon raporu; başa dönüş hatası ve veri setlerinde konum hatası ölçülmüş (taban çizgisi).
- **Faz 2'den taşınanlar:**
  - ortak kare denetimi ve "birini çıkar" (k55'i yakalıyor);
  - canlı katmanda gimbal denetimi: çapa farkı yeni karenin kendi hatasını görmüyor (canlı katman deneyi);
  - bakış sıçramasına karşı önlemler (karar 0011): sıçrama kuralı, arka planda bölme, yeni parça ve telemetri
    köprüsü, köprü karesi denemesi; eşikler veri setleri ve yeni uçuşlarla yeniden ölçülür;
  - kare seçicinin reddettiği karenin yerine kare alması şart: yoksa kalan bakış sıçraması pencereyi çökertebiliyor
    (dayanıklılık deneyi);
  - kare seçicinin 30°/s kuralı ve "2 s'de iyi kare yoksa zayıf kare" kuralı;
  - ToF'la ölçek düzeltmesi (Nested %5–10 kısa buluyor);
  - kalibrasyonla kamera bilgisinin yeniden denenmesi.
