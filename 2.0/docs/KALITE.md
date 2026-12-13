# Kalite hedefleri (ISO/IEC 25010:2023)

25010, "kalite nedir" sorusunu 9 özellik ve bunların alt özellikleriyle tanımlar. Kodun nasıl yazılacağını ya da
nasıl test edileceğini söylemez. Ölçüler ISO/IEC 25023'e, değerlendirme süreci ISO/IEC 25040'a, test süreci
ISO/IEC/IEEE 29119'a dayanır.

Bu proje 25010'a uygun olmayı hedefler. Sertifika için yetkili bir kurumun değerlendirmesi gerekir.

Eşiği "taban çizgisi" olan ölçüler, ilk ölçüm yapılınca sayıya bağlanır ve hangi fazda bağlandığı yazılır.

## Özellikler, istekler ve ölçüler

| Özellik | Alt özellikler | Bizdeki istek | Ölçü | Eşik | Test | Faz |
|---|---|---|---|---|---|---|
| İşlevsel uygunluk | tamlık, doğruluk, uygunluk | Konum ve harita doğru | Başa dönüş hatası (tahtayla); veri setlerinde konum hatası (ATE); harita mesafe hatası; hayalet küp sayısı | Taban çizgisi | Entegrasyon, sistem | 3–6 |
| Performans verimliliği | zaman davranışı, kaynak kullanımı, kapasite | Sistem yetişir | 3 karelik pencere süresi (p95); en yüksek VRAM; harita belleği | ≤ 0,7 s; ≤ 7 GB; taban çizgisi | Entegrasyon | 2, 4 |
| Uyumluluk | birlikte var olma, birlikte çalışabilirlik | 1.0 köprüsü ve kayıtlarıyla çalışır | İletişim sözleşmesi testleri; kayıt okuma testleri | Hepsi geçer | Birim, entegrasyon | 1 |
| Etkileşim yeteneği | tanınabilirlik, öğrenilebilirlik, işletilebilirlik, kullanıcı hatasından koruma, kullanıcı yardımı, kendini açıklama, kapsayıcılık | Operatör olanı anlar; yanlış komuttan korunur | Uyarı ve durum testleri; tehlikeli komut için onay | Hepsi geçer | Sistem | 6 |
| Güvenilirlik | hatasızlık, erişilebilirlik, hata toleransı, kurtarılabilirlik | Çökmeden sürer, toparlanır | 2 saatlik kayıt oynatmada çökme sayısı; GPU süreci çökünce yeniden başlama süresi; bağlantı kopmasında veri kaybı | 0 çökme; ≤ 10 s; veri kaybı yok | Sistem, hata enjeksiyonu | 2, 6 |
| Bilgi güvenliği | gizlilik, bütünlük, inkâr edilemezlik, hesap verebilirlik, kimlik doğruluğu, direnç | İzinsiz komut ve sızıntı yok | Köprüde kimlik doğrulama; DJI anahtarı ve oda görüntüsü depoda yok; model ağırlığı SHA-256 ile doğru | Açık bulgu yok | İnceleme, birim | 1 |
| Bakım yapılabilirlik | modülerlik, yeniden kullanılabilirlik, analiz edilebilirlik, değiştirilebilirlik, test edilebilirlik | Anlaşılır ve değişebilir | `ruff` ve `mypy --strict` uyarı sayısı; satır ve dal kapsamı; belgeli bileşen oranı | 0 uyarı; ≥ %90; %100 | Kalite kapısı | Her faz |
| Esneklik | uyarlanabilirlik, ölçeklenebilirlik, kurulabilirlik, değiştirilebilirlik | Parçalar değişebilir; kurulum tekrarlanabilir | Derinlik motoru arayüzü (Nested yerine başka model); kilit dosyasıyla sıfırdan kurulum; dış mekânda harita boyutu | Arayüz testleri geçer; README ile kurulum çalışır | Entegrasyon | 0, 2, 4 |
| Emniyet | işletim kısıtı, risk tanımlama, güvenli durma, tehlike uyarısı, güvenli entegrasyon | Tehlikede durur ve uyarır | Düşük güvende, gecikmede, bağlantı kaybında ve IMU şüphesinde dur ve uyar; hız ve irtifa sınırı | Her tetik hata enjeksiyonuyla denenmiş | Sistem | 6 |

## Eşiklere notlar

- **GPU süreci çökünce yeniden başlama ≤ 10 s** (Güvenilirlik; sahibinin kararı, 2026-12-05: eşik kalıyor).
  Dayanağı: yeniden başlama sırasında drone durur ve DJI'ın konum tutmasıyla yerinde kalır. Ölçüm (2026-12-05):
  çökmeden sonraki (sıcak) yeniden başlama 8,6–9,1 s, ilk (soğuk) başlama 14,5 s ([MOTOR](bilesenler/MOTOR.md),
  "Başlamanın süresi").
  - Sahibinin kararı (2026-12-09): Faz 4 kapısındaki 11,0 s (arka planda sahibinin işleri çalışırken) kabul; ek
    test yok. Uçuşta böyle bir gecikme beklenmiyor; olsa da ~1 s aşım önemsiz.
  - Konum tutma yalnız dışarıda ölçüldü (2026-12-04, GPS'li, 1 m'de): yatayda std 0,9 cm. O ölçümde drone desenli
    kalkış tahtasının üstündeydi; alçakta konumu orada da büyük olasılıkla alt kameralar tuttu (GPS'in bildirdiği konum
    35 cm oynadı).
  - İç mekânda konumu yalnız alt kameralar (OPTI) tutar; düz, desensiz zeminde ve az ışıkta kayabilir. İç mekândaki
    OPTI ölçümü (DURUM, "Sıradaki işler" 7) yapılınca bu eşiğe yeniden bakılır.
  - Hızlandırma (torch'u önceden açmış, bekleyen yedek süreç; ağırlığın karta daha hızlı taşınması) Faz 6'da
    gerekmedi: 2026-12-12'nin tam kapısında yeniden başlama eşiğin içinde kaldı.

- **Konumun taban çizgisi** (İşlevsel uygunluk; Faz 3'te bağlandı, 2026-12-07): TUM'un masa, oda ve ofis dizilerinde yolun konum hatası (ATE) ortancası 7,1 cm (yol ortancası 8,7 m), Nested'in ölçeği düzeltilince 4,8 cm, 1 m'de kayma %4,9; ETH3D'de 14,6 cm; EuRoC'un drone uçuşlarında 53,7 cm (yol ~72 m, ölçek 1,18). Tablo VERI_TESTI'de, "Zincir: sonuç". Kendi
  uçuşumuzda (D) başa dönüş hatası 36 m'de yatayda 1,86 m, dikeyde 22 cm (tahtaya göre). Eşik ToF'la ölçek
  düzeltmesinden (Faz 4a) ve döngü kapamadan (Faz 5) sonra bu sayılara göre konur ([ZINCIR](bilesenler/ZINCIR.md),
  "Ölçüm").
- **Haritanın taban çizgisi** (İşlevsel uygunluk; Faz 4a, 2026-12-09): zincirden kurulan haritanın gerçek yüzeye
  ortanca uzaklığı TUM'da 9,1 cm, ICL-NUIM'de 10,3, EuRoC'ta 30,5 cm (ölçekli oturtma); 10 cm içinde F %58, %52, %27.
  Yerler gerçekken (yalnız Nested'in derinliği) 3 karelik pencereyle 11,5 cm, 6 kareyle 11,0 cm. Eşik döngü kapamadan
  (Faz 5) sonra bu sayılara göre konur ([HARITA](bilesenler/HARITA.md), "Ölçüm").
- **Döngü kapamadan sonra** (İşlevsel uygunluk, Güvenilirlik; Faz 5, 2026-12-10; [DONGU](bilesenler/DONGU.md),
  FAZ5B): yolun konum hatasının (ATE) ortancası döngüden önce ve sonra TUM 9,8 → 8,1 cm, ETH3D 22,5 → 11,1, ICL-NUIM
  10,7 → 9,7, EuRoC 45,6 → 23,9 cm. Döngü bulunan hiçbir dizide ATE kötüleşmedi. Yanlış döngü EuRoC dışında yok.
  **Önerilen eşikler** (sahibinin onayını bekliyor; DURUM, "Yarın sahibine sorulacaklar"):
  - gerileme koruması: döngü bulunan her dizide döngülü ATE, döngüsüzünden en çok 1 cm kötü;
  - ATE ortancası: TUM ≤ 10 cm, ICL-NUIM ≤ 12 cm, ETH3D ≤ 15 cm, EuRoC ≤ 30 cm (ölçülenin ~%25 üstü);
  - yanlış yer döngüsü (ölçümü gerçekten 1 m ya da 15°'den çok ayrı): 0.
- **Pencere süresi veri setlerinde:** 4:3 kareler 504 × 378'e küçülüyor (Mini 3'ün 16:9 karesi 504 × 280); süre
  ortancası 0,65–0,80 s. Bütçe (≤ 0,7 s) Mini 3'ün karesi için ve orada tutuyor (`test_nested.py`).
- **Faz 6** (2026-12-12; bütün sistemin değerlendirmesi [raporlar/25010_DEGERLENDIRME](raporlar/25010_DEGERLENDIRME.md)):
  - Performans: Nested'in kullanılmayan ışın kolu budanınca 3 karelik pencerenin ortancası 0,52 s (önce 0,59 s).
    Canlı hatta karenin haritaya girdiği andaki yaşı %95'te 2,4 s (31 Ekim, gerçek hızda; OpenBLAS düzeltmesinden
    önce 5,5–6,1 s). Poz grafiği seyrek çözülüyor (800 düğümde 1,0 s; yoğunla 11,8 s).
  - Güvenilirlik, "2 saatlik kayıt oynatma": 31 Ekim uçuşu tek oturumda 10 kez art arda (118 dk kayıt, 4 kat hızda;
    `scripts/istasyon.py <kayıt> --olc --hiz 4 --tekrar 10`): çökme 0, motor hatası 0 (1010 anahtar kare, 312 döngü).
    Uzun oturumun sınırları: istasyonun belleği anahtar kare başına ~10 MB (en çok 10,4 GB), döngü adımı grafikle
    uzuyor (1000 düğümde en çok 10,5 s; FAZ6A).
  - Emniyet, "her tetik hata enjeksiyonuyla denenmiş": birim testlerinde her tetik, bütün hatla dört hata
    (`tests/integration/test_safety_faults.py`). Gerçek uçuştaki yanlış alarmlar 6B'de (UCUS_PLANI).
  - Etkileşim, "tehlikeli komut için onay": uygulanmadı; arayüz tehlikeli komut yollamıyor. Otonom uçuşla gerekecek.

## Uygulanmayan alt özellikler

- **İnkâr edilemezlik:** sistemin tek operatörü var ve imzalı işlem yok. Olay günlüğü, hesap verebilirliği karşılar.
- **Kullanıcı ilgisi:** bu bir geliştirme ve araştırma aracı; arayüzün çekiciliği hedef değil.

## Test düzeyleri

- **Birim:** her parça tek başına, saniyeler içinde test edilir. Gerçek Nested yerine "sahte Nested" kullanılır:
  bilinen bir sanal sahneden kusursuz derinlik ve poz üretir. Doğru cevap kesin bilindiği için sonuç kesin denetlenir.
- **Entegrasyon:** gerçek Nested, kısa gerçek kayıt parçalarıyla çalıştırılır; sonuçlar eşiklerle denetlenir. İşaret:
  `integration`; ekran kartı gerekiyorsa ayrıca `gpu`.
- **Sistem:** bütün kayıtlar baştan sona, sonra canlı köprü, en son gerçek uçuş. İşaret: `system`.
- **Ek olarak:**
  - hata enjeksiyonu: kare kaybı, bağlantı kopması, GPU sürecinin çökmesi;
  - uzun süreli oynatma;
  - gerileme koruması: bir ölçü kötüleşirse test kırmızı yanar.
- **Gizlilik:** kayıtlar oda görüntüsü içerir. Test verisi depoya girmez; testler git dışındaki
  `2.0/data/kayitlar` klasöründen okur.

## Bir bileşen ne zaman "bitti" sayılır

1. Belgesi [sablon/BILESEN.md](sablon/BILESEN.md)'ye göre yazılmıştır.
2. Birim testleri vardır; gerekiyorsa entegrasyon testi de vardır.
3. Kalite kapısı (`scripts/kalite.py`) geçer.
4. İlgili 25010 ölçüleri ölçülmüş ve faz raporuna yazılmıştır.
