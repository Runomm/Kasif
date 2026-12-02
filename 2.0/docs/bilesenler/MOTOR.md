# Derinlik motoru (`kasif.engine`, `kasif.nested`, `kasif.engine_process`, `kasif.sizer`, `kasif.fake_engine`)

## Ne için

Kâşif'in kalbi Nested'dir (DA3 Nested Giant-Large 1.1; [karar 0003](../karar/0003-yalniz-nested.md)). Aynı uçuşun
birkaç anahtar karesini (pencere) birlikte alır; her kare için derinliği, kameranın pozunu ve iç parametrelerini
verir. Bu bileşen Nested'i sistemin geri kalanına bağlar:

- **Motor arayüzü** (`engine`): pencere girer, sonuç çıkar. Haritayı yazan parça Nested'i değil arayüzü tanır; başka
  bir model aynı arayüzle takılabilir.
- **Nested motoru** (`nested`): modeli bir kez yükler, ekran kartında tutar, pencereleri işler.
- **Ekran kartı süreci** (`engine_process`): motor ayrı bir süreçte çalışır; çökerse ya da takılırsa yeniden başlar,
  istasyon ayakta kalır.
- **Pencere boyu seçici** (`sizer`): pencereyi belleğe sığdırır; bellek taşarsa küçültür.
- **Sahte motor** (`fake_engine`): testlerde Nested'in yerine geçer; cevabı kesin bilinen sanal bir odadan derinlik
  ve poz üretir.

```mermaid
flowchart LR
    A["Ana süreç<br/>(kaynak, harita, arayüz)"] -- "pencere: kareler,<br/>kimlikler, [kamera bilgisi]" --> B["EngineProcess"]
    B -- "boru" --> C["Motor süreci<br/>NestedEngine (ekran kartı)"]
    C -- "derinlik, poz,<br/>kamera, güven" --> B
    B -- "sonuç ya da EngineError" --> A
    S["WindowSizer"] -. "pencere boyu" .-> A
```

## Girdi ve çıktı

**Pencere (`engine.Window`):**

| Alan | Ne | Birim |
|---|---|---|
| `images` | Karelerin listesi; hepsi aynı boyda RGB (`uint8`, yükseklik × genişlik × 3) | piksel |
| `ids` | Karelerin kimliği (ör. kayıttaki sırası); sonuçta geri gelir | — |
| `intrinsics` | İsteğe bağlı kamera bilgisi (3 × 3), görüntünün kendi boyunda; verilmezse Nested kendisi bulur | piksel |

Boş pencere, kimlik sayısı tutmayan, renkli olmayan ya da farklı boyda kareler `ValueError` verir.

**Sonuç (`engine.Result`):** görüntü dizileri işlenen boyda (1280 × 720 → 504 × 280).

| Alan | Ne | Birim |
|---|---|---|
| `depth` | Her kare için derinlik (N × h × w): kameradan yüzeye, optik eksen boyunca | metre |
| `confidence` | Derinliğin güveni; büyüdükçe güvenilir, yalnız karşılaştırmak için | birimsiz |
| `intrinsics` | Her karenin kamera bilgisi (N × 3 × 3), işlenen boyda | piksel |
| `poses` | Her karenin pozu (N × 4 × 4), kameradan pencereye; ilk karenin pozu birim matris | metre |
| `scale` | Nested'in metrik ölçek çarpanı (bilgi için) | — |
| `seconds`, `peak_gb` | Pencerenin süresi (ön ve son işleme dahil) ve en yüksek ekran kartı belleği | s, GB |

Kamera ekseni OpenCV düzenindedir: x sağa, y aşağı, z ileri (bakış yönü).

## Nasıl çalışır

### Nested motoru

**Yükleme (bir kez):** ağırlık dosyası (6,76 GB, fp32) okunur, model kurulur, ağırlıklar yerleşir ve ekran kartına
taşınır. Ana gövdenin (DINOv2) doğrusal ve evrişim katmanları bf16'ya çevrilir; başlıklar fp32 kalır, çünkü DA3
onları autocast'siz çalıştırıyor. Kartta 3,51 GB tutar. Gaussian Splatting parçası kurulmaz ([karar 0009](../karar/0009-da3-kutuphanesi.md)).

Benzetme: bir mobilyayı kurmak için önce rastgele parçalar yontup sonra onları fabrika parçalarıyla değiştirmek
yerine, doğrudan fabrika parçalarını takmak. Model önce boş parametrelerle kurulur (`_empty_parameters`), değerler
doğrudan dosyadan atanır. Eskiden model önce rastgele başlatılıyor, sonra üstüne ağırlık yazılıyordu: yalnız kurulum
6–7 s sürüyordu. Şimdi bütün yükleme ~4,4 s (kurulum 0,3 s, bf16'ya çevirme 0,9 s, karta taşıma 3,1 s; 2026-12-01).
Yeni yolun eskisiyle aynı sonucu verdiği sınandı: derinlik farkı, aynı motoru iki kez çalıştırmanın farkından küçük
(en çok 4 mm; ortanca göreli fark 2 × 10⁻⁶).

Dosyada "eksik" görünen 6 anahtar eksik değil: DA3'ün başlığında bir LayerNorm dört seviyede ortak kullanılıyor.
Dosyada yalnız ilk seviyenin adıyla duruyor, öbür üç ad aynı katmanı gösteriyor. Yüklemeden sonra değeri olmayan
parametre kalırsa ya da dosyada modelde karşılığı olmayan anahtar varsa yükleme hata verir: yanlış ya da bozuk dosya.

**Bir pencere:**
1. **Ön işleme, ekran kartında:** kareler karta taşınır, 504 piksel genişliğe ve 14'ün katı bir yüksekliğe
   küçültülür (1280 × 720 → 504 × 280; TUM'un 640 × 480'i → 504 × 378). Küçültme yumuşatarak yapılır (`antialias`):
   komşu pikseller ortalanır, ince doku titremez. Sonra ImageNet ortalaması ve sapmasıyla düzlenir.
2. **Nested:** göreli dal derinliği ve kameraları birlikte bulur. Metrik dal kendi derinliğini çıkarır ve odak
   uzaklığıyla metreye çevirir (derinlik × odak / 300). Göreli derinlik ve pozların ötelemesi metrik olana ölçeklenir.
3. **Son işleme:** pozlar pencereden kameraya (w2c) gelir; kameradan pencereye (c2w) çevrilip ilk kareye göre yazılır.

**Kamera bilgisi verilirse:** metrik ölçek odağa bağlı olduğu için bilinen odak, Nested'in bulduğu odak yerine
metrik ölçeklemeye verilir. DA3 kamerayı kendi girişinde ancak pozla birlikte alıyor; poz bilinmediği için başka bir
yol yok. Kalite testinde bu TUM'da işe yaramadı: derinlik hatası arttı ve duvarlar kalınlaştı. Çünkü Nested pozları
kendi kamerasıyla buluyor; başka bir kamera yalnız ölçeğe verilince ikisi birbirini tutmuyor ([KALITE_TESTI](KALITE_TESTI.md)).
Varsayılan: kamera bilgisi verilmez. Mini 3'ün kalibrasyonuyla Faz 3'te yeniden bakılacak.

**Pencerenin biçimi değişince** (kare sayısı ya da boy) PyTorch'un elindeki boş bellek parçaları bırakılır. Eski boyda
kalan parçalar yeni pencereye uymuyor ama kartta yer tutuyor: TUM'un büyük karelerinden sonra uçuşun 6 karesi 1,25 s
yerine 2,4 s sürdü. Biçim başına bir kez yapılır.

**Duyarlık:** bf16 zorunlu. fp32'de ağırlık 6,23 GB tutuyor, 8 GB'lık kart taşıyor: 3 karelik pencere 4,6 s.
Doğrulukta fark yok: aynı 12 pencerede iki duyarlığın hataları gürültü kadar ayrı, bazen biri bazen öbürü iyi.

### Süre ve bellek (2026-12-01, RTX 4060 Laptop 8 GB)

Uçuş kareleri, 504 × 280 (kalite testinin temiz ilk çalışması):

| Kare | Süre (ortanca) | p95 | Tepe bellek (ayrılan) | Not |
|---|---|---|---|---|
| 3 | 0,58 s | 0,59 s | 4,43 GB | Hedef ≤ 0,7 s, ≤ 7 GB |
| 4 | 0,79 s | 0,81 s | 4,73 GB | |
| 6 | 1,22 s | 1,23 s | 5,33 GB | Biraz taşıyor (aşağıda) |
| 8 | 2,50 s | 2,50 s | 5,93 GB | Taşıyor: kare başına süre 1,7 kat |

Isınmış motorda tutulan bellek (PyTorch'un kartta ayırdığı, boşları dahil) ve kare başına süre:

| Kare | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| Tepe tutulan bellek, GB | 5,24 | 5,81 | 6,34 | 6,90 | 7,43 | 7,96 |
| Kare başına süre, s | 0,20 | 0,21 | 0,21–0,22 | 0,22–0,24 | 0,22–0,24 | 0,34 |

- Pencereler için kullanılabilir bellek (motorun tuttuğu + kartta boş kalan; `available_gb()`): yükledikten sonra
  6,94 GB, ısındıktan sonra 6,49 GB. Aradaki 0,45 GB, ilk pencerede yüklenen hesap çekirdekleri.
- Tutulan bellek ≈ 3,65 GB + kare başına 0,54 GB. Kartta 5 kare sığıyor. 6–7 karede Windows fazlasını sistem
  belleğine taşıyor ("Sysmem Fallback"): pencere bozulmuyor, kare başına süre %10–20 artıyor. 8 karede 1,7 kat,
  daha büyük pencerede düzensizce 2–4 kat.
- Süreler öteki uygulamaların ekran kartını ne kadar kullandığına bağlı: aynı gün, aynı testte 6 karelik pencere 1,2 s
  da sürdü 4 s de. Bu bilgisayarda kartı kullananlar arasında hareketli duvar kâğıdı (Wallpaper Engine) ve tarayıcı
  var. Uçuşta bunlar kapalı olmalı.

### Ekran kartı süreci

Benzetme: mutfak ile salon. Aşçı (motor süreci) yemeği (pencereyi) pişirir. Mutfakta yangın çıkarsa (sürücü hatası,
bellek taşması) salon (ana süreç: arayüz, kayıt, harita) açık kalır; yeni aşçı çağrılır.

- **Başlama:** `spawn` ile yeni bir Python süreci açılır (Windows'ta tek yol; CUDA da çatallanmış süreçte çalışmaz).
  Süreç motoru kurar, ısınır ve "hazır" der: kurulum ve ısınma süresi, kullanılabilir bellek. Ölçüm: 6,4 s
  (ısınma 1,3 s dahil).
- **Isınma:** yeni başlamış motorda ilk pencere ekran kartının hesap çekirdeklerini yükler ve iki kat sürer
  (3 kare 1,27 s, sonrakiler 0,61 s). Bu yüzden süreç "hazır" demeden önce bir ısınma penceresi işler
  (`warmup_window`: drone'un karesi boyunda üç siyah kare; içerik önemsiz). Isınamayan motor "kurulamadı" sayılır.
  Çöküp yeniden başlayan motorun ilk penceresi de böylece bütçede kalır: ölçümde 0,61 s, ikincisi 0,60 s.
- **Pencere:** boruyla yollanır; yanıt "sonuç" ya da "hata"dır.
- **Motorun hatası** (Python istisnası; ör. bellek hatası): süreç sürer, o pencere için `EngineError`.
- **Çökme** (süreç öldü): yeniden başlatılır, o pencere için `EngineError`. Ölçüm: yeniden başlama 6,5 s, ısınma
  dahil (KALITE.md'nin hedefi ≤ 10 s).
- **Takılma** (60 s yanıt yok): süreç öldürülür, yeniden başlatılır, o pencere için `EngineError`. Taşan pencereler
  ölçümde 15 s'ye kadar sürdü; 60 s takılma demektir.
- Pencere yeniden denenmez: karar çağırana aittir, çünkü aynı pencere aynı hatayı yineleyebilir.
- **Sağlık** (`Health`): işlenen pencere, hata, çökme, takılma ve yeniden başlama sayıları; son başlamanın, kurulumun
  ve ısınmanın süresi; kullanılabilir bellek.

### Pencere boyu seçici

Bu laptopta sınır hesap değil, bellek. İki kural:

- **Başlarken (`fit`):** kullanılabilir belleğe sığan en büyük boy. Model dahil tutulan bellek ≈ 3,65 GB + kare başına
  0,54 GB; öteki uygulamalar için 0,5 GB pay bırakılır; istenen boydan büyük olmaz. Isınmış motorun 6,49 GB'ında
  4 kare (paysız 5). Sınandı: bu boyda pencereler taşmıyor (4 kare 0,81–0,84 s).
- **Çalışırken (`observe`):** kare başına süre, görülen en iyi sürenin 1,3 katını üst üste iki pencerede aşarsa taşma
  sayılır; pencere bir kare küçülür ve uyarı verilir. Tek bir yavaş pencere küçültmez. Benzetme: tıka basa dolu bir
  çantaya zorla bir şey daha sokmak yerine bir eşyayı çıkarmak. Sınandı: 10 karelik pencere (9–11 s) 6 pencerede 8
  kareye indi.
- Pencere kendiliğinden büyümez. Taşmanın nedeni (öteki uygulamalar) geçince boy, yeni bir başlangıçla geri gelir.
- En küçük boy 2: tek karede poz yok.

### Sahte motor

Sanal oda: tabanı z = 0'da duran, kenarları eksenlere paralel bir kutu (6 × 5 × 2,6 m). Karelerin pozu kimliklerinden
bulunur: test her kimliğin pozunu veren bir işlev verir (ör. `Orbit`: odanın ortasında, 0,3 m yarıçaplı çemberde her
karede 15° dönen, 20° aşağı bakan kamera). Derinlik, her pikselin ışınının odanın duvarına çarptığı yerden kesin
hesaplanır. Cevap kesin bilindiği için motoru kullanan her parça (kalite testi, ekran kartı süreci) kesin denetlenir.

Ekran kartı sürecinin testleri için gecikme (kare başına süre), bellek (kare başına GB) ve hata taklidi de yapar.
Hata belirli bir kareyi içeren pencerede çıkar (istisna, sürecin ölmesi ya da takılma). Sayaçla değil kimlikle
tetiklendiği için yeniden başlatılan süreçte aynı pencere yine hata verir, başka pencere vermez.

## Önemli işlevler

- **`engine.processed_size(width, height)`:** işlenen boy; genişlik 504, yükseklik oranı koruyan 14'ün katı.
- **`engine.scale_intrinsics(K, source, target)`:** kamera bilgisini görüntünün boyundan işlenen boya çevirir.
- **`engine.relative(poses)`:** pozları ilk karenin kamerasına göre yazar.
- **`NestedEngine.run(window)`:** bir pencereyi işler. **`available_gb()`:** pencereler için kullanılabilir bellek.
- **`nested._load(folder, precision, device)`:** modeli kurar ve yükler; adım adım süreleri (`LoadTimes`) verir.
- **`nested._empty_parameters()`:** model kurulurken parametreleri değersiz açar; yalnız yüklemede kullanılır.
- **`EngineProcess(spec, warmup=warmup_window()).run(window)`:** pencereyi motor sürecine yollar; çökmede ve
  takılmada yeniden başlatır; her başlatmada önce ısınır. `spec` motorun tarifi: `NestedSpec(models, precision)`
  ya da testlerde `FakeSpec(...)`.
- **`WindowSizer(size).fit(available_gb)` / `observe(frames, seconds)`:** pencere boyu.

## Ayarlar

Henüz `kasif.toml`'da yok. Canlı katmanın pencere boyu sahibinin kararıdır ([DURUM](../DURUM.md)); karar verilince
ayara eklenecek. Kodda, gerekçeleriyle:

| Sabit | Değer | Etkisi |
|---|---|---|
| `engine.WIDTH` | 504 | İşlenen genişlik (DA3'ün varsayılanı) |
| `nested.REFERENCE` | `saddle_balanced` | Pencerenin dayanak karesini seçme yolu (DA3'ün varsayılanı) |
| `engine_process.TIMEOUT_S` | 60 s | Bundan uzun süren pencere takılma sayılır |
| `engine_process.START_TIMEOUT_S` | 180 s | Süreç bu sürede hazır olmazsa başlatma başarısız |
| `sizer.BASE_GB`, `FRAME_GB` | 3,65; 0,54 GB | Bellek kuralı (504 × 280) |
| `sizer.MARGIN_GB` | 0,5 GB | Öteki uygulamalara bırakılan pay |
| `sizer.SLOW`, `STRIKES` | 1,3 kat; 2 pencere | Taşma sayılma kuralı |

## Hata durumları

| Durum | Davranış |
|---|---|
| Bozuk pencere (boş, boyları farklı, renkli değil) | `ValueError` |
| Ağırlık dosyası modele uymuyor | Yükleme `RuntimeError` verir; süreç "kurulamadı" der, `EngineError` |
| Motorun hatası (ör. CUDA bellek hatası) | O pencere için `EngineError`; süreç sürer, sayılır |
| Motor süreci öldü | Yeniden başlatılır; o pencere için `EngineError`; sayılır |
| 60 s yanıt yok | Süreç öldürülür, yeniden başlatılır; o pencere için `EngineError`; sayılır |
| Süreç 180 s'de hazır olmadı | `EngineError` |
| Isınma penceresi işlenemedi | Süreç "kurulamadı" der; `EngineError` |
| Bellek taşıyor (pencereler yavaşladı) | Pencere bir kare küçülür, uyarı |

## Testler

- **`tests/unit/test_engine.py`:** pencerenin denetimleri; işlenen boy; kamera bilgisinin çevrilmesi; ilk kareye göre
  poz.
- **`tests/unit/test_fake_engine.py`:** sanal odanın derinliği (duvar 3 m, taban 1,5 m); sahte motor gerçek pozları ve
  derinliği verir; kamera bilgisi verilince onu kullanır; istenen karede hata verip sürer; taşma taklidi büyük
  pencereyi yavaşlatır; tarif motoru kurar ya da bilerek kuramaz.
- **`tests/unit/test_engine_process.py`:** ayrı süreçte sonuç; motor hatasında süreç sürer; çökmede ve takılmada
  yeniden başlar ve sonraki pencere işlenir; ölen süreç sonraki pencereden önce yeniden başlar; kurulamayan ve geç
  hazır olan süreç hata verir; ısınma "hazır"dan önce yapılır, ısınamayan süreç hazır olmaz; iki kez kapatma;
  süreç içindeki döngü sahte bir boruyla aynı süreçte.
- **`tests/unit/test_sizer.py`:** bellek kuralı (6,94 GB'ta payla 5, paysız 6; 6,49 GB'ta 4 ve 5 kare); üst üste iki yavaş pencere
  küçültür, arada iyi pencere sayacı sıfırlar; en küçük boy.
- **`tests/integration/test_nested.py` (ekran kartı, gerçek ağırlık):** uçuşun 1280 × 720 kareleriyle biçimler (derinlik
  sonlu ve artı; ilk poz birim; dönmeler dik); 3 karelik pencerenin p95'i ≤ 0,7 s ve bellek ≤ 7 GB, kamera bilgisiyle
  de bilgisiz de; verilen kamera kullanılır ve derinlik odakla orantılı değişir.
- **`tests/integration/test_engine_process_nested.py` (ekran kartı):** çökmeden sonra yeniden başlama ≤ 10 s ve
  ısınmış motorda ilk pencere ikincisi kadar hızlı; bellek kuralının seçtiği boy taşmıyor; 10 karelik pencere
  küçülüyor.

## 25010

- **Performans verimliliği (zaman davranışı, kaynak kullanımı):** 3 karelik pencere p95 0,59–0,70 s (hedef ≤ 0,7 s);
  tepe bellek 4,4 GB ayrılan, 5,2 GB tutulan (hedef ≤ 7 GB). Sınır öteki uygulamalar kartı kullanınca zorlanıyor.
- **Güvenilirlik (hata toleransı, kurtarılabilirlik):** çöken ya da takılan motor ısınmasıyla 6,5 s'de yeniden
  başlıyor (hedef ≤ 10 s); istasyon ayakta kalıyor. Bellek taşmasında pencere küçülüyor.
- **Bakım kolaylığı (değiştirilebilirlik, test edilebilirlik):** motor arayüzü başka bir modelin takılmasına izin
  veriyor; sahte motor her parçanın kesin sınanmasını sağlıyor.

## Bilinen sınırlar

- **Süreler ortama bağlı:** öteki uygulamalar kartı kullanınca 3 karelik pencere bütçenin sınırına geliyor. Uçuşta
  hareketli duvar kâğıdı ve tarayıcı kapalı olmalı; ileride arayüz bunu denetleyip uyarabilir.
- **Kamera bilgisi ölçeği düzeltmiyor:** TUM'da kötüleştirdi (yukarıda). Mini 3'ün kalibrasyonuyla Faz 3'te yeniden
  denenecek; ölçeği asıl düzeltecek olan ToF (karar 0011).
- **Bellek kuralının sayıları bu karta ve 504 × 280'e göre:** başka kartta ya da boyda yeniden ölçülmeli; ölçülene
  kadar çalışırken süreye bakan kural korur.
- **Pencere kendiliğinden büyümüyor:** taşmanın nedeni geçse de boy küçük kalır; yeniden başlatmak gerekir.
