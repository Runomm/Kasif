# Kalite testi (`kasif.tum`, `kasif.evaluation`, `kasif.quality`, `scripts/kalite_testi.py`)

## Ne için

Faz 2'nin ilk işi ([karar 0011](../karar/0011-kare-secimi-ve-saglamlik.md)). Nested'i haritaya bağlamadan önce, onu
nasıl kullanacağımızı ölçerek seçmek:

- **Pencere boyu:** 3, 4, 6, 8 kare. Büyük pencere daha doğru mu, ne kadar yavaş?
- **16 bit sayılar:** bf16 doğruluğu bozuyor mu?
- **Adım boyu:** anahtar kareler arası 15°, 25°, 40°.
- **Kare seçici:** yalnız yavaş dönüşte (30°/s'den yavaş) çekilmiş kareler: sürekli yavaş dönüşün taklidi.
- **Kamera bilgisi:** bilinen kamera ölçeği düzeltiyor mu?
- **İkiz bulgusu:** bulanık bir kare, penceresinde aynı yere bakan bir kare varsa zararsız mı?

Canlı katmanın pencere boyunu sahibi bu sonuçlara bakarak seçti: 3 kare (2026-12-02).

## Girdi ve çıktı

- **TUM RGB-D** fr1/desk ("masa", 613 kare) ve fr1/360 ("360", 756 kare): elde tutulan Kinect; gerçek konum hareket
  yakalama sisteminden (100 Hz), derinlik Kinect'ten. Arşivler `data/veri_setleri/tum/` altında (SHA-256 değerleri
  [DURUM](../DURUM.md)'da).
- **Kendi uçuşumuz:** 31 Ekim oda uçuşunun 102 anahtar karesi (oda taraması denemesinin önbelleği, 504 × 280) ve
  kaydın telemetrisi. Gerçek konum yok; tutarlılık ölçülür.
- **Çıktı:** `data/kalite_testi/<an>/sonuc.json`: her yapılandırmanın özeti, ikiz grupları ve bütün pencereler; ekranda
  özet tablo.

Çalıştırma (2.0 klasöründe; tamamı ~20 dk, `--hizli` her yapılandırmada 4 pencere):

```powershell
.venv\Scripts\python scripts\kalite_testi.py --fp32
```

## Nasıl çalışır

### Veriler

- **TUM okuyucu** (`tum`): `rgb.txt`, `depth.txt`, `groundtruth.txt` listeleri okunur. Derinlik PNG'si / 5000 = metre.
  TUM biçimindeki her dizi okunur: TUM RGB-D ve ETH3D SLAM ([VERI_TESTI](VERI_TESTI.md)). Kamera matrisi ETH3D'de
  `calibration.txt`'ten, TUM'da klasörün adındaki Freiburg numarasından (1, 2, 3); bilinmiyorsa yok. Derinliği
  olmayan dizide (ETH3D'nin tek kameralı indirmesi) derinlik ölçüsü yok.
  Karenin anındaki gerçek poz iki ölçüm arasından ara değerlenir: konum doğrusal, yön küresel (slerp). İki ölçüm
  arası 50 ms'den uzunsa poz bilinmiyor. Derinlik en yakın 20 ms içinde değilse yok.
- **Anahtar kareler:** gerçek pozdan seçilir: bakış son anahtar kareden 15° döndüğünde ya da kamera 0,3 m gittiğinde
  yeni anahtar kare (masa 35, 360 70 anahtar kare).
- **Pencereler:** N kare; komşu pencereler 2 kare paylaşır (karar 0011); son pencere sona dayanır.
- **Uçuş:** anahtar kareler önbellekte hazır. Her karenin anında gimbal açıları (yön), barometrik yükseklik (±0,5 s
  ortalama, 0,1 m adımı yumuşatır) ve bakışın dönüş hızı telemetriden alınır.

### Ölçüler

| Ölçü | Ne | Gerçek değer |
|---|---|---|
| yer, yön | Her karenin ilk kareye göre yer (cm) ve yön (°) hatası, ortalama | TUM |
| adım | Ardışık iki kare arasındaki hareketin yer ve yön hatası. İlk kareye göre hata pencere uzadıkça kendiliğinden büyür; bu büyümez, pencere boyları onunla karşılaştırılır | TUM |
| ölçek | Yer değişimlerini gerçeğe en iyi oturtan çarpan; 1 = Nested'in metrik ölçeği doğru, 1'den büyük = kısa buluyor | TUM |
| derinlik | Göreli mutlak hata; oran (ortanca kestirim / ölçüm); şekil (oran düzeltilince kalan hata) | TUM |
| kalınlık | Duvar kalınlığı: penceredeki kareler aynı yüzeyi ne kadar ayrı yere koyuyor. Her kare çiftinde biri öbürünün kamerasına taşınır, derinlikleri karşılaştırılır (farkın ortancası) | gerekmez |
| gimbal | Nested'in yönleri ile gimbal açıları; ikisinin arasındaki ortak dönme (dünya eksenleri) en iyi biçimde hizalandıktan sonra kalan fark, ortalama | telemetri |
| dikey | Nested'in dikey hareketi ile barometrik yüksekliğin farkı | telemetri |
| ortak | Komşu pencerelerin ortak iki karesi arasındaki göreli pozun iki penceredeki farkı: yer ve yön | gerekmez |
| odak | Kullanılan odak uzaklığı (504 piksel genişlikte) | — |
| süre, GB | Pencerenin süresi (p95) ve tepe bellek | — |

Özet her ölçünün pencereler üzerindeki ortancasıdır.

### İkiz bulgusu

Her karenin bakışının dönüş hızı, ±50 ms'deki açı farkından bulunur. 30°/s'den hızlıysa kare bulanık sayılır (kare
seçicinin eşiği). Penceresinde bakışı 20°'den yakın bir kare varsa "ikizli"dir. Kareler üç grupta karşılaştırılır:
net, bulanık ve ikizli, bulanık ve tek.

### Yapılandırmalar

TUM'da her dizi için pencere boyları (3, 4, 6, 8), 6 kare + kamera bilgisi (TUM'un kalibrasyonu), 4 kare + yavaş
kareler; 360'ta ayrıca 25° ve 40° adım; uçuşta pencere boyları ve 3 kare + Mini 3'ün kalibrasyonu (2026-12-05'ten;
31 Ekim kaydında drone adı yok, dosya `MINI3` ile bulunur); `--fp32` ile masada 3 ve 4 karede fp32 (ilk 12 pencere).
Kamera bilgisi 2026-12-05'ten beri kırpmayla kullanılır (MOTOR.md, "Kamera bilgisi verilirse").

## Sonuçlar (2026-12-01)

İki tam çalışma: `20261201_125854` (temiz; süreler buradan) ve `20261201_132041` (yeni ölçülerle; doğruluk ölçüleri
ilkiyle aynı, süreleri geçersiz, çünkü aynı anda başka iş çalıştı).

### Pencere boyu

| | 3 kare | 4 kare | 6 kare | 8 kare |
|---|---|---|---|---|
| masa adım: cm / ° | 2,5 / 0,89 | 2,4 / 0,93 | 2,2 / 0,87 | 2,6 / 0,94 |
| 360 adım: cm / ° | 2,2 / 0,71 | 2,4 / 0,70 | 2,2 / 0,70 | 2,3 / 0,68 |
| masa kalınlık, cm | 0,8 | 0,9 | 1,2 | 1,5 |
| uçuş kalınlık, cm | 1,1 | 1,1 | 1,3 | 1,2 |
| uçuş gimbal, ° | 0,38 | 0,41 | 0,57 | 0,71 |
| uçuş dikey, cm | 3,7 | 4,2 | 4,5 | 7,5 |
| uçuş ortak: cm / ° | 0,8 / 0,21 | 1,0 / 0,24 | 1,2 / 0,30 | 1,5 / 0,44 |
| uçuş süre p95, s | 0,59 | 0,81 | 1,23 | 2,50 (taşma) |
| masa süre p95, s (504 × 378) | 0,83 | 1,13 | 2,79 (taşma) | 9,44 |

- **Ardışık kareler arasındaki hareketin hatası pencere boyuyla değişmiyor.** Konum için en önemli ölçü bu.
- **Derinlik büyük pencerede biraz iyi, yalnız masada belirgin:** derinlik hatası masada 3 karede %7,2, 4'te %6,2, 6'da
  %5,9; 360'ta %9,0, %9,2, %8,8. Şekil hatası (ölçek düzeltilince kalan) her boyda aynı (%3–4).
- **Duvar kalınlığı, gimbal farkı, dikey fark ve ortak kare farkı boylar arasında adil karşılaştırılamaz.** İlk özet
  "pencere büyüdükçe artıyor, büyük pencere daha kötü" diyordu; yanlıştı (2026-12-02'de düzeltildi):
  - ilk üçü pencerenin kapsadığı açıyla kendiliğinden büyür: 3 kare ~30°'yi, 6 kare ~75°'yi kapsıyor; uzun cetvelle
    ölçünce küçük hatalar birikir;
  - ortak kare farkı, komşu pencereler ne kadar benzerse o kadar küçük çıkar: 3 karede komşu pencerelerin 3 karesinden
    2'si ortak, 6 karede 6'sından yalnız 2'si.
- **Süre hızla artıyor**, 6 karede uçuş kareleri sığıyor, 8'de taşıyor ([MOTOR](MOTOR.md)).
- Bu testte komşu pencereler 2 kare paylaşıyor. Canlı katmanın düzeni (her pencere tek yeni kare ekler) ayrıca
  ölçüldü: "Canlı katman düzeni".

### Canlı katman düzeni (2026-12-02)

Canlı katmanda ([karar 0011](../karar/0011-kare-secimi-ve-saglamlik.md)) her pencere yalnız en yeni anahtar kareyi
ekler: pencere = en yeni kare + ondan önceki n − 1 anahtar kare. Önceki karelerin yeri haritada bilinir; bunlar
**çapa**dır, yeni kare onlara göre yerleşir. Yukarıdaki testin pencereleri bu düzene benzemiyordu; sahibinin "3, 4 ve 6
arasında hiç fark yok mu?" sorusu üzerine bu düzen ayrıca ölçüldü.

- **Nasıl:** her en yeni kare için pencere Nested'den geçer, sonra çapalara oturtulur:
  - dönme: en küçük kareler;
  - ölçek: çapaların derinliğinden (ölçek doğru verilmiş gibi; Faz 3'te ToF'un işi);
  - yer: ağırlık merkezi.

  Çapaların yeri TUM'da gerçek değer, uçuşta gimbal açısı (yalnız yön).
- **Ölçüler (en yeni kare için):**
  - yerleşme: oturtmadan sonra yer ve yön hatası;
  - son adım: bir önceki kareden hareketin hatası;
  - derinlik ve şekil hatası;
  - çapa farkı: oturtmadan sonra çapaların kalan en büyük yön farkı.
- **Karşılaştırma:** bütün boylar aynı en yeni karelerde: 6. anahtar kareden sona; masa 30, 360 65, uçuş 97 kare.
  Eşleştirilmiş: her kare için hangi boyun iyi olduğu sayılır (işaret testi).
- **Kaynak:** tek seferlik deney; betiği ve sonucu `data/kalite_testi/20261202_155008_canli/` altında (git dışı).

| Ortanca | 3 kare | 4 kare | 6 kare |
|---|---|---|---|
| Yerleşme, yön: masa / 360 / uçuş | 1,01 / 0,83 / 0,64° | 0,96 / 0,97 / 0,69° | 1,01 / 0,94 / 0,87° |
| Yerleşme, yer: masa / 360 | 1,7 / 2,5 cm | 1,9 / 2,8 cm | 2,1 / 3,0 cm |
| Son adım, yön: masa / 360 / uçuş | 1,06 / 0,69 / 0,52° | 0,85 / 0,69 / 0,50° | 0,92 / 0,70 / 0,52° |
| Son adım, yer: masa / 360 | 1,8 / 1,9 cm | 1,8 / 1,7 cm | 2,1 / 2,0 cm |
| Derinlik hatası: masa / 360 | %6,8 / %9,2 | %6,2 / %8,8 | %5,6 / %7,8 |
| Şekil hatası: masa / 360 | %2,9 / %3,7 | %2,8 / %3,7 | %2,6 / %3,8 |
| Yerleşme hatası 2°'den büyük: TUM / uçuş | 3/95 / 2/97 | 8/95 / 4/97 | 11/95 / 6/97 |
| Çapa farkı, uçuş: ortanca / p95 | 0,27 / 0,60° | 0,49 / 1,20° | 0,73 / 1,54° |
| Süre p95, uçuş karesi | 0,59 s | 0,79 s | 1,23 s |

Eşleştirilmiş karşılaştırma:

- **Yerleşmenin yönü:** 360'ta ve uçuşta 3 kare daha iyi, masada fark yok:
  - 360: 65 karenin 46'sında 4 kareden iyi (p = 0,001), 43'ünde 6 kareden (p = 0,013);
  - uçuş: 97 karenin 64'ünde 4 kareden iyi (p = 0,002), 67'sinde 6 kareden (p < 0,001).
- **Yerleşmenin yeri:** 360'ta 3 kare 6 kareden biraz iyi (65'te 41, p = 0,046); başka fark yok.
- **Son adım:** fark yok (bütün karşılaştırmalarda p ≥ 0,1). Ortancalar arasındaki küçük farklar eşleştirilince
  kayboluyor.
- **Derinlik:** büyük pencere biraz iyi ama anlamlı değil (6 kare 3'e karşı: masada 30'da 20, p = 0,10; 360'ta 65'te
  39, p = 0,14). Şekil hatası (ölçek düzeltilince kalan) her boyda aynı.
- Olası neden: oturtma bütün çapalara eşit ağırlık veriyor; uzaktaki bir çapa ile yeni kare arasındaki göreli hata daha
  büyük.

Kötü kare (k55) ve hataların sezilmesi:

- **54'le başlayan pencereler bütün boylarda bozuldu.** Yeni karenin yerleşme hatası 3 karede 3,6°, 4 karede 28,9°,
  6 karede 14,2° oldu; hatanın büyüğü büyük pencerelerde.
- **Çapa farkı üçünü de yakaladı:** 4,0°, 101° ve 110° (olağanı 0,3–0,7°).
- **Çapa farkı yeni karenin kendi hatasını görmez.** 3 karede 50. kare 4,7° yanlış yerleşti ama çapalar birbirini
  tuttu (0,35°). Bunu gimbal denetimi yakalar (karar 0011, "Yön"): son adımın gimbalden farkı 4,5°. Aynı kareyi 4 ve 6
  kare doğru yerleştirdi (0,75° ve 0,36°).
- **Her boyun kendi hatası var.** Örneğin 4 kare 51. ve 52. karelerde yanıldı (3,3° ve 3,7°); bunları çapa farkı
  yakaladı. 3°'den büyük hata sayısı benzer: uçuşta 3 karede 2, 4 karede 3, 6 karede 2.

**Sonuç:** büyük pencere canlı katmana doğruluk getirmiyor:
- yeni karenin yerleşmesi aynı (masa) ya da 3 karede daha iyi (360, uçuş);
- son adım aynı;
- derinlikteki küçük kazanç anlamlı değil.

Büyük pencere daha yavaş (0,79 ve 1,23 s; hedef 0,7 s) ve daha çok bellek istiyor. **Karar: canlı katmanda 3 kare
(sahibi, 2026-12-02).** Arka plan katmanının 6 karesi başka bir iş için: pencere zinciri ve denetimler (karar 0011).

### Kötü kareye dayanıklılık (2026-12-02)

Yukarıdaki ölçüler çoğunlukla iyi karelerden geliyor. Sahibinin sorusu: kötü veride hangi boy daha dayanıklı? Bu,
savaştan dönen uçakların yaralarına bakma yanılgısına benziyor: dönmeyenlere de bakmak gerek. İki deney yapıldı.

- **Gerçek kötü kareler:** uçuşta dönerken (32–87°/s) seçilmiş beş anahtar kare: k13, k50, k55, k56, k101. Kare
  seçicinin 30°/s kuralı hepsini atardı.
  - Her biri için iki durum: "kaçtı" (kare listede) ve "yakalandı" (kare listeden çıkmış, yerine kare yok).
  - 3, 4 ve 6 karelik canlı pencerelerde ölçülenler:
    - hasar: yeni karenin gimbale göre yerleşme hatası;
    - sezme: çapa farkı ya da son adımın gimbal farkı 2°'yi aşıyor mu;
    - onarım: kötü kareli pencerelerde aşağıdaki üç yol.
  - Onarım yolları:
    - birini çıkar (karar 0011): her kare bir kez çıkarılır; gimbale en iyi uyan alt pencere seçilir;
    - dayanak kareyi değiştir: Nested pencereyi bir "dayanak kare"ye göre kurar ve onu kendisi seçer; her kare bir kez
      dayanak yapıldı;
    - başka karelerle ölç: "yakalandı" durumu.
- **Yapay bulanıklık:** bütün en yeni karelerde (TUM masa ve 360, uçuş) bir kare k55 kadar bulanıklaştırıldı: yatay,
  4 piksel; netliği komşularının ~%40'ına indiriyor, k55 gibi. Önce yeni kare, sonra son çapa; 1 064 pencere.
- **Kaynak:** tek seferlik deney; betiği ve sonucu `data/kalite_testi/20261202_162141_dayaniklilik/` altında (git
  dışı).

k55 kaçtı / yakalandı, yeni karenin yerleşme hatası (S: sezildi):

| En yeni kare | 3 kare | 4 kare | 6 kare |
|---|---|---|---|
| 55 | 1,7° / — | 0,2° / — | 0,9° / — |
| 56 | 3,6° S / 4,7° S | 2,1° / 2,3° S | 3,0° S / 2,6° S |
| 57 | 1,3° / 22,5° S | 28,9° S / 1,6° | 1,4° / 1,7° |
| 58 | 0,9° / 0,9° | 1,3° / 30,1° S | 1,4° / 1,5° |
| 59 | 0,7° / 0,7° | 1,1° / 1,1° | 14,2° S / 1,3° |
| 60 | 0,5° / 0,5° | 0,5° / 0,5° | 1,0° / 14,2° S |

Beş olayın bütün pencereleri (iki durum, her pencere bir kez sayıldı):

| | 3 kare | 4 kare | 6 kare |
|---|---|---|---|
| Pencere | 27 | 31 | 39 |
| 2°'den büyük hata | 7 | 10 | 10 |
| 5°'den büyük hata (çöküş) | 4 | 4 | 2 |
| Sezilen: 2°'den büyük / çöküş | 7/7 · 4/4 | 9/10 · 4/4 | 5/10 · 2/2 |
| Hatasız pencerede yanlış alarm | 0/20 | 0/21 | 3/29 |
| Kare kaçınca 2°'den büyük hata | 2/11 (en kötü 4,7°) | 4/14 (28,9°) | 5/19 (14,2°) |
| Birini çıkar sonrası (bu zararlılarda) | 0,5° · red | red · 1,3° · 1,4° · 1,6° | red · 1,2° · red · red · 1,6° |

"Red": suçlu yeni karenin kendisi çıktı; yeni kare haritaya girmez, sonraki kare beklenir.

Bulgular:

- **Bulanıklık tek başına zararsız.** k55 kadar yapay bulanıklık 1 064 pencerenin yalnız birinde yerleşmeyi 1°'den
  çok bozdu; her boyda ve hem yeni karede hem çapada. Sezme ölçüleri de değişmedi.
- **Asıl tehlike büyük bakış sıçraması.** Bozulan pencerelerin hepsinde ardışık kareler arasında büyük bir sıçrama var:
  - 49'dan 51'e 87°: düz bakıştan dümdüz aşağı bakışa;
  - 54'ten 56'ya 52°, 57'ye 50°: arada 75 s var, drone yaw'da 80° dönmüş.

  Hızlı dönerken çekilen kare zaten böyle bir sıçramanın ortasında. Bu yüzden zararlı görünüyor, oysa bozan bulanıklık
  değil sıçrama.
- **Kareyi atıp yerine kare koymamak pencereyi bozabiliyor.** "Yakalandı"da 55 ya da 56 çıkınca 54 ile 57 aynı
  pencereye düştü ve pencere çöktü (22,5°, 30,1°, 14,2°). Kaçan bulanık kare iki görünüm arasında köprü oluyordu.
  - Karar 0011'in "reddedilen karenin yerine dönüş bitince gelen ilk iyi kare" kuralı bu yüzden şart.
  - Bu deneyde yerine kare yoktu (önbellekte yalnız anahtar kareler var); "yakalandı" durumu kötümser.
- **Dayanak kare önemli.** 10 çöküşün hepsinde Nested dayanak olarak sıçramadan sonraki bir kareyi seçmişti (57, 51,
  52).
  - En net kareyi (54) dayanak yapınca çöküş kalktı: 28,9° → 0,7° ve 14,2° → 1,1°.
  - Orta hatalarda işe yaramadı, bir kez de kötüleştirdi (3,0° → 3,8°).
  - Sahibinin hatırladığı "sıranın değiştirilmesi" kararlarda yok; Nested'in içinde dayanak seçimi olarak var. Genel
    kural olarak güvenilir değil.
- **Sezme çöküşleri her boyda yakaladı.** 5°'den büyük hataların 10'unun 10'u sezildi.
  - 2–5° arası hatalar küçük pencerede daha iyi seziliyor: 3 karede 3/3, 4 karede 5/6, 6 karede 3/8.
  - 6 karede çapa farkı doğal olarak büyük, sabit 2° eşiği dar kalıyor: hatasız pencerede yanlış alarm 3/29; TUM'un
    temiz pencerelerinde 5/30 ve 8/65. 3 karede uçuşta yanlış alarm yok, masada 3/30.
- **Birini çıkar hiçbir pencereyi bozmadı.** Kare kaçınca oluşan 44 kötü kareli pencerenin hiçbirinde sonucu 0,5°'den
  çok kötüleştirmedi.
  - İki çöküşü düzeltti: 28,9° → 1,3° ve 14,2° → 1,2°. Öbür zararlıları düzeltti ya da yeni kareyi reddetti.
  - Çöküşlerde suçlu olarak 55'i değil, sıçramanın öbür ucundaki 54'ü buldu.
  - 3 karede tanısı zayıf: bir kare çıkınca 2 kare kalıyor, 2 kare hep birbirini tutar görünür. Yine de sonucu bozmadı.
  - Bedeli boy kadar ek çalıştırma: kabaca 3 karede ~1,5 s, 6 karede ~6 s; yalnız sezilen pencerede.
- **Dikkat:** hızlı dönerken çekilen karede gimbalin kendisi de birkaç derece belirsiz (zaman kayması × dönüş hızı:
  30 ms × 60°/s ≈ 2°). 2–5°'lik hataların bir kısmı bundan olabilir; çöküşler değil. Tek uçuş, beş olay.

**Sonuç:** hiçbir boy kötü kareye karşı bağışık değil.
- 3 kare, kötü kare kaçınca en az zarar gördü: çöküş yok, en kötü 4,7°. 2°'yi aşan hatalarının hepsi sezildi ve
  onarımı en ucuzu.
- 6 karenin çöküşü daha az ama sezilmeyen orta hatası ve yanlış alarmı daha çok.

Dayanıklılık boydan çok üç şeyden geliyor:
1. kare seçicinin sıçrama bırakmaması: reddedilen karenin yerine kare alınması;
2. çapa ve gimbal denetimi;
3. birini çıkar.

**Sahibi 3 kareyi seçti (2026-12-02).** Yeni öneriler (sahibinin kararı):
- bakış sıçramasına karşı önlemler: aşağıda, "Bakış sıçramasına karşı önlem";
- sezme eşiği pencere boyuna göre ayarlanır;
- sezilen pencerede önce birini çıkar; suçlu yeni kareyse yeni kare haritaya girmez.

### Bakış sıçramasına karşı önlem (2026-12-02)

Sahibinin sorusu: büyük bakış sıçramalarına karşı ne yapılabilir?

Önce ölçülmüş bütün uçuş pencerelerinde sıçrama ile hata arasındaki ilişkiye bakıldı: canlı katman ve dayanıklılık
deneylerinden 331 eşsiz pencere. Gimbal her karenin nereye baktığını verir. İki ölçü:

- **adım:** penceredeki ardışık iki kare arasındaki en büyük bakış açısı;
- **kapsam:** penceredeki en uzak iki kare arasındaki açı.

| 2°'den büyük hata / çöküş | Kapsam ≤ 45° | Kapsam > 45° |
|---|---|---|
| Adım ≤ 25° | 187 pencere: 1 / 0 | 71 pencere: 1 / 0 |
| Adım > 25° | 17 pencere: 1 / 0 | 56 pencere: 25 / 10 |

Çöküşlerin hepsi, büyük adım ile geniş kapsamın birlikte olduğu pencerelerde. Taşlara basarak dere geçmek gibi:
- taşlar sıksa dere geniş olsa da geçilir;
- dere darsa tek uzun adım da atılır;
- dere geniş ve taşlar seyrekse düşülür.

**Sıçrama kuralı denendi.** Tek seferlik deney; betik ve sonuç `data/kalite_testi/20261202_173242_sicrama/` altında
(git dışı). Gimbal yeni karenin bakışını Nested'den önce söylediği için kural pencere kurulmadan uygulanır:

- çapalar son 3 anahtar kareden seçilir; yeni kareye ve birbirine 45°'den yakın olmalı;
- böyle iki çapa yoksa pencere 2 kareyle kurulur;
- hiç çapa yoksa pencere kurulmaz: yeni kare yeni bir parça başlatır (Faz 3'te telemetriyle bağlanır);
- kural yalnız adım 25°'yi ve kapsam 45°'yi birlikte aşınca devreye girer; uçuşun öteki pencereleri değişmez.

Kuralın devreye girdiği 9 durum (uçuşta; kaçtı ve yakalandı durumlarından):

| Durum | Yeni kare | Bugünkü pencere | Kuralla |
|---|---|---|---|
| bütün kareler | 50 | [48, 49, 50]: 4,7° | yeni parça |
| bütün kareler | 51 | [49, 50, 51]: 1,3° | [50, 51]: 1,5° |
| bütün kareler | 56 | [54, 55, 56]: 3,6° | [55, 56]: 0,5° |
| k13 atıldı | 15 | [12, 14, 15]: 1,7° | [14, 15]: 0,9° |
| k50 atıldı | 51 | [48, 49, 51]: 13,1° | yeni parça |
| k50 atıldı | 52 | [49, 51, 52]: 9,9° | [51, 52]: 1,5° |
| k55 atıldı | 56 | [53, 54, 56]: 4,6° | [52, 56]: 2,8° |
| k55 atıldı | 57 | [54, 56, 57]: 22,5° | [56, 57]: 1,0° |
| k56 atıldı | 57 | [54, 55, 57]: 35,6° | [55, 57]: 1,0° |

- Çöküşlerin hepsi kalktı; kurulan pencerelerde hata en çok 2,8°.
- **Uzak geçmişten çapa tehlikeli.** Geriye sınırsız bakan ya da yalnız bakışa göre seçen yollar çapayı üç kez uzak
  geçmişten aldı: kalkış karesi k0 ya da dakikalar önceki k31–32. Pencere ters döndü (177–179°): bakışça yakın kare
  başka yerden çekilmiş olabilir. "Son 3 kare" sınırı bu yüzden var.
  - Bütün en yeni karelerde bakışa göre çapa seçmek sıradan durumu da kötüleştirdi: 2°'yi aşan hata 2'den 7'ye çıktı.
  - Uzak geçmişle bağlantı döngü kapamanın işi (karar 0011, temkinli yol).
  - Gimbal denetimi ters dönmeyi yakalardı: son adımın gimbalden farkı ~180°.

Önlemler, katman katman. Sahibi 2026-12-02'de onayladı; karar 0011'e ve PLAN'ın Faz 3'üne yazıldı:

1. **Kaynakta önle:** otonom taramada 15°'de bir dur (karar 0011'de var). Elle uçuşta "yavaş dön" uyarısı var. Yeni:
   gimbal de yavaş çevrilsin; 49'dan 51'e 87°'lik aşağı bakış dalışı 6 s içinde oldu.
2. **Sıçrama kuralı (canlı katman):** yukarıdaki kural.
3. **Arka plan katmanı:** 6 karelik pencere sıçramanın üstünden geçmez; adım 25°'yi aşarsa pencere orada bölünür.
   Adımlar küçükken geniş kapsam sorun değil: 71 pencerede çöküş yok.
4. **Yeni parça ve telemetri köprüsü:** sıçramanın iki yanı Nested'le bağlanmaz.
   - Aradaki dönüşü gimbal verir (~1°).
   - Yerinde dönüşte yer değişimi ~0; bunu telemetri hızı, ToF ve barometre doğrular.
   - Ortak görüş çıkınca döngü kapama düzeltir.

   Faz 3'ün işi; burada ölçülmedi.
5. **Köprü karesi (sonra denenmeli):** hızlı dönüşte 15°'de bir kare alınır, bulanık da olsa.
   - Lehine: bulanıklık tek başına zararsız çıktı.
   - Aleyhine: karar 0011 zayıf kareyi bağlantı karesi saymıyor; yer hatasına dair kanıt da yok, çünkü uçuşta gerçek yer
     yok.
   - Faz 3'te tahta ve veri setleriyle denenebilir.
6. **Son savunma (var):** çapa ve gimbal denetimi, birini çıkar, yeni kareyi reddetme.

Sınırlar: eşikler (25°, 45°, son 3 kare) tek uçuştan. TUM dizilerinde büyük sıçrama yok. Uçuşta yalnız yön ölçüldü.

### 16 bit sayılar

Aynı 12 pencerede (masa, 3 kare) bf16 ve fp32:

| | yer cm | yön ° | adım cm | derinlik | şekil | kalınlık cm | süre p95 | GB |
|---|---|---|---|---|---|---|---|---|
| bf16 | 3,3 | 0,83 | 3,0 | 0,088 | 0,034 | 0,84 | 0,83 s | 4,74 |
| fp32 | 3,4 | 0,81 | 3,1 | 0,086 | 0,031 | 0,88 | 4,65 s | 7,46 |

Fark gürültü kadar, bazen biri bazen öbürü iyi. fp32 ağırlığı karta sığmıyor ve 5 kat yavaş: **bf16 kalır.**

### Kamera bilgisi

| 6 kare | derinlik oranı | derinlik hatası | ölçek | kalınlık cm | odak px |
|---|---|---|---|---|---|
| masa, Nested'in kamerası | 0,954 | 0,059 | 1,046 | 1,2 | 420 |
| masa, TUM'un kalibrasyonu | 0,926 | 0,090 | 1,083 | 1,7 | 407 |
| 360, Nested'in kamerası | 0,936 | 0,088 | 1,099 | 1,4 | 416 |
| 360, TUM'un kalibrasyonu | 0,915 | 0,104 | 1,117 | 2,6 | 407 |

Bilinen kamera işe yaramadı: derinlik hatası arttı, duvarlar kalınlaştı. Nested odağı kalibrasyondan %2–4 büyük
buluyor ve bu, metrik dalının derinliği yakın bulma eğilimini kısmen dengeliyor. Pozları da kendi kamerasıyla buluyor;
başka bir kamera yalnız ölçeğe verilince ikisi birbirini tutmuyor. Süre iki durumda aynı. **Varsayılan: kamera
bilgisi verilmez**; Mini 3'ün kalibrasyonuyla Faz 3'te yeniden bakılır.

2026-12-05'te yeniden bakıldı (Faz 3, madde 6; sayılar MOTOR.md'de, "Kamera bilgisi verilirse"):

- Bu sonuç mercek bozulmasından değil: TUM fr1 ve fr2'nin kareleri ve derinliği bozulması giderilerek verilince de
  kalibrasyon derinlik hatasını artırıyor (%6,9'a karşı %8,3) ve duvarları kalınlaştırıyor. Bozulmayı gidermek
  Nested'i ayrıca iyileştiriyor (fr1 360: %9,1 → %6,8).
- ETH3D'de (bozulmasız, kamera kesin) de duvarlar kalınlaşıyor (5,2'ye karşı 8,5 cm).
- Kamera bilgisi yalnız Nested çok yanıldığında kazandırıyor: Mini 3 yere dik bakarken odağı %42 büyük buluyor.
- Karar (sahibinin, 2026-12-05): kamera bilgisi Nested'in kamerasının yerine geçmez, odağı ±%10'a kırpar. "n6 kamera"
  ve "uçuş n3 kamera" yapılandırmaları bununla çalışır.

### Metrik ölçek

Nested yer değişimlerini %5–10 kısa buluyor (ölçek 1,05–1,10), derinliği %5–8 yakın (oran 0,92–0,95). Şekil hatası
küçük (%3–4). Yani Nested sahnenin biçimini iyi, büyüklüğünü biraz küçük çiziyor. Faz 3'te ToF'la ölçek düzeltmesi
(karar 0011) bunun için.

### Adım boyu (360, 6 kare)

| Adım | yer cm | yön ° | adım: cm / ° | ölçek | ortak: cm / ° | pencere |
|---|---|---|---|---|---|---|
| 15° | 4,4 | 1,29 | 2,2 / 0,70 | 1,099 | 1,5 / 0,46 | 17 |
| 25° | 4,1 | 1,04 | 3,8 / 0,86 | 1,004 | 2,2 / 0,41 | 10 |
| 40° | 5,4 | 1,36 | 3,4 / 1,09 | 1,151 | 1,9 / 0,60 | 5 |

25° 15° kadar iyi; 40° daha kötü. Pencere sayısı az; 15° (karar 0011) değişmez.

### Kare seçici: yalnız yavaş kareler (4 kare)

| | yön ° | adım ° | ortak: cm / ° | pencere |
|---|---|---|---|---|
| masa, bütün kareler | 1,31 | 0,93 | 1,1 / 0,44 | 17 |
| masa, yalnız yavaş | 0,84 | 0,61 | 0,9 / 0,25 | 13 |
| 360, bütün kareler | 1,03 | 0,70 | 1,6 / 0,34 | 34 |
| 360, yalnız yavaş | 1,99 | 2,36 | 24,9 / 3,77 | 7 |

Masada yavaş kareler daha iyi. 360'ta kamera hep hızlı dönüyor (ortalama ~40°/s): yavaş kare az ve seyrek, anahtar
kareler arası boşluk büyük, sonuç kötü. Bu, karar 0011'deki "2 s'de iyi kare gelmezse en iyisini zayıf olarak al"
kuralının gerekliliğini gösteriyor.

### İkiz bulgusu ve k55

- **TUM:** 15° adımda bütün bulanık kareler ikizli; karşılaştırma yapılamadı. 25° adımda (360): net 4 kare (yer
  8,4 cm, yön 1,06°), bulanık ve ikizli 7 kare (3,2 cm, 0,95°), bulanık ve tek 39 kare (3,6 cm, 1,09°). TUM'un
  bulanıklığı Nested'i belirgin bozmuyor; örnekler az.
- **Uçuş, k55 yeniden üretildi:** oda taramasındaki hatalı pencere (karar 0011) burada da çıktı. 55 ve 56. kareler
  dönerken çekilmiş (61 ve 54°/s). 54'le başlayan pencereler bozuldu: ortak kare farkı 3 karede 6,5°, 4 karede 131°,
  8 karede 113° (yer farkı 2–4 m); 55 ve 56'nın gimbal farkı 18°'ye çıktı. Aynı kareler 52–57 penceresinde (6 kare)
  doğru (0,6°). 188 pencere çiftinden yalnız bu üçü 3°'yi aştı; ortanca 0,24°.
- **Sonuçlar:**
  - 56'nın penceresinde 2,6° yakın bir ikizi vardı, yine de bozuldu: ikiz tek başına güvence değil.
  - Ortak kare denetimi bu hatayı açıkça yakalıyor (0,24°'ye karşı 6–131°): karar 0011'in denetimi doğrulandı.
  - Kare seçicinin 30°/s kuralı 55 ve 56'yı zaten almazdı.

## Önemli işlevler

- **`tum.load(folder)`, `Sequence.image/depth_image/pose(i)`:** TUM biçiminde dizi; `tum.pose_at(truth, t)` ara
  değerleme; `tum.intrinsics(folder)` kamera matrisi.
- **`evaluation.relative_errors`, `step_errors`, `best_scale`, `depth_errors`, `thickness`, `shared_consistency`,
  `align_rotations`:** ölçüler (yukarıdaki tablo).
- **`evaluation.select_keyframes(poses, step_deg, move_m)`, `windows(count, size, shared)`:** anahtar kareler ve
  pencereler.
- **`quality.evaluate(engine, source, keyframes, size)`:** pencereleri motordan geçirir, her birini ölçer
  (`quality.score`).
- **`quality.flight_source(images, times, session)`:** uçuşun telemetrisinden yön, yükseklik ve dönüş hızı.
- **`quality.run_all(make_engine, data)`:** bütün yapılandırmalar; veri yoksa o kısım atlanır ve günlüğe yazılır.

## Ayarlar

Yok; yapılandırmalar ve eşikler kodda (`quality.SIZES`, `STEP_DEG`, `MOVE_M`, `STEPS`, `BLUR_DEG_S`, `TWIN_DEG`).
Veri yolları `paths.recordings`'in üstündeki klasörden türetilir.

## Hata durumları

| Durum | Davranış |
|---|---|
| TUM dizisi ya da uçuşun önbelleği yok | O kısım atlanır, günlüğe yazılır |
| TUM dosyası bozuk (sütun sayısı, okunamayan görüntü) | `ValueError` |
| Pencereye yetecek anahtar kare yok | O yapılandırma boş kalır |
| Ölçü uygulanamıyor (ör. uçuşta gerçek konum) | `nan`; tabloda "—" |

## Testler

- **`tests/unit/test_tum.py`:** yapay bir TUM dizisiyle listeler, renk sırası, derinliğin eşleşmesi, pozun ara
  değerlenmesi, boşluk, dördeyler (kısa yol), bozuk dosyalar; kamera matrisi `calibration.txt`'ten ya da Freiburg
  numarasından, derinliksiz dizi.
- **`tests/unit/test_evaluation.py`:** açılar; ilk kareye göre hata ve ölçek; adım hatası pencereyle büyümez; derinlik
  hatası ölçeği şekilden ayırır; kalınlık tutarlı pencerede ~0, bir kare yanlışsa büyür, örtüşme yoksa bilinmiyor;
  ortak kareler; anahtar kare seçimi; pencereler; gimbalden kamera yönü; ortak dönmenin bulunması.
- **`tests/unit/test_quality.py`:** kusursuz sahte motorda bütün hatalar sıfır; uçuş ölçüleri eşleşen telemetride
  sıfır, yanlış yükseklikte büyük; telemetriden yön, hız ve yükseklik; ikiz grupları; özet ve tablo; bütün
  yapılandırmalar yapay verilerle; veri yoksa atlanır; sonuç dosyası yazılır.
- Kalite testinin kendisi gerçek Nested'le elle çalıştırılır (~20 dk); sonuçları bu belgede.

## 25010

- **İşlevsel uygunluk (doğruluk):** Nested'in pencere içi doğruluğu ölçüldü: ardışık kareler arası 2–3 cm ve
  0,7–0,9°, derinlik şekli %3–4, metrik ölçek %5–10 kısa.
- **Performans verimliliği:** pencere boyunun süresi ve belleği ölçüldü ([MOTOR](MOTOR.md)).
- **Bakım kolaylığı (test edilebilirlik):** kalite testi sahte motorla birim test ediliyor; aynı kod gerçek
  Nested'le ölçüyor.

## Bilinen sınırlar

- **TUM drone değil:** elde tutulan Kinect; görüntüsü 640 × 480 (504 × 378 işlenir, uçuşunkinden %35 fazla yama):
  süreleri ve belleği uçuşu temsil etmez.
- **Uçuşta gerçek konum yok:** yalnız tutarlılık ölçülüyor. Gerçek değer Faz 3'te tahtadan gelir (karar 0008).
- **Pencere zinciri ölçülmedi:** hata pencereler art arda eklenince birikir; bu Faz 3'ün işi.
- **Dayanıklılık deneyi tek uçuşta:** beş gerçek kötü kare; "yakalandı" durumunda yerine kare yok (kötümser). Hızlı
  dönerken çekilen karede gimbal başvurusu birkaç derece belirsiz. Yapay bulanıklık kayan deklanşörün eğriliğini
  taklit etmiyor.
- **Canlı katman deneyi tek seferlik:** betiği kodda değil, sonucuyla birlikte git dışında. Pencere zinciri henüz
  yok; çapaların yeri gerçek değerden (TUM) ya da gimbalden (uçuş) alındı. Ölçek düzeltmesi TUM'un derinliğinden
  yapıldı; Faz 3'te ToF'la yapılacak.
- **Pencere içi tutarlılık ölçüleri boydan bağımsız değil:** duvar kalınlığı, gimbal farkı, dikey fark ve ortak kare
  farkı pencerenin kapsadığı açıya ve komşu pencerelerin örtüşmesine bağlı; boyları karşılaştırmak için adım hatası,
  derinlik ve canlı katman düzeninin ölçüleri kullanılır.
- **İkiz bulgusu için örnek az:** uçuşta bulanık kare 9; TUM'un bulanıklığı drone'unkine benzemeyebilir.
- **Süreler ortama bağlı:** öteki uygulamalar ekran kartını kullanınca süreler ±%50 oynuyor; karşılaştırmada temiz
  çalışmanın süreleri kullanıldı.
