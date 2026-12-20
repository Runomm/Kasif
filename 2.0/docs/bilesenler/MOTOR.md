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
| `fingerprints` | Karelerin parmak izi (N × 1024, birim uzunlukta; döngü kapama, Faz 5); motor vermezse yok | — |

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

**Kamera bilgisi verilirse (kırpma; sahibinin kararı, 2026-12-05):** Nested'in bulduğu kamera kalır; yalnız odağı
(fx, fy aynı çarpanla) bilinen odağın 1/1,1 ile 1,1 katı arasına çekilir (`CLAMP`, oranda ±%10); merkez Nested'in.
Kırpılan kamera metrik ölçeklemeye ve sonuca gider. Mini 3'ün kalibrasyonu `calibration.find(drone adı, görüntü boyu)`
ile bulunur; dosya yoksa kamera bilgisi verilmez.

- **Neden bilinen kamera Nested'inkinin yerine geçmiyor:** Nested pozu ve derinliğin biçimini kendi bulduğu kamerayla
  hesaplıyor. Başka bir kamerayla geri izdüşürülünce yüzeyler üst üste oturmuyor, duvarlar kalınlaşıyor. Benzetme:
  haritayı bir cetvelle çizip başka bir cetvelle ölçeklemek. Kamera bilgisi yalnız Nested çok yanıldığında kazandırıyor:
  yere dik bakışta görüntüde kaçış çizgisi yok, Nested odağı %42 büyük buluyor.
- **Eşik neden ±%10:** normal bakışta (TUM, ETH3D, oda uçuşu) Nested'in odağı kalibrasyondan en çok %4 sapıyor, yere
  dik bakışta %42. Arada geniş ve güvenli bir bant var: eşik normal bakışa hiç dokunmuyor, dik bakışı yakalıyor.
- **Kırpma ölçeği düzeltmez.** Yalnız odağın yanlışlığını sınırlar. Yere dik bakışta kırpılan odak gerçeğinden %10 büyük
  kalıyor; bu, metrik dalın derinliği kısa bulma eğilimini (orada %14) rastlantıyla kısmen dengeliyor. Ölçeği asıl ToF
  düzeltecek ([karar 0011](../karar/0011-kare-secimi-ve-saglamlik.md)); ToF gelince kırpmaya yeniden bakılacak.
- **Neden kırpma, geçiş değil:** sapma eşiği aşınca bilinen kamerayı koymak da (geçiş) aynı sonucu veriyor, ama sınırda
  odak birden %10 sıçrar; komşu pencerelerin ölçeği tutmaz. Kırpma süreklidir.
- **DA3'ün kamera girişi:** `net.da3(x, extrinsics, intrinsics, ...)`; poz (dış parametre) verilmezse iç parametre hiç
  okunmuyor (`cam_enc` bir kare için konum, yön ve görüş açısını tek işarette birleştirir). Nested'in kendi pozuyla
  iki geçiş denendi (ikinci geçişte poz ve bilinen kamera koşul): belirgin kazanç yok, 3 kare 1,04 s (bütçe ≤ 0,7 s).

Ölçüm (2026-12-05; 6 karelik pencere, uçuşta ve yere dik bakışta 3; betikler `data\araclar\kalibrasyon_20261205\`):

| Veri | Nested'in odak sapması | Hiç verilmez | Her zaman verilir | Kırpma (±%10) |
|---|---|---|---|---|
| TUM fr1 desk, 360, fr2 desk (bozulması giderilmiş): derinlik hatası, duvar kalınlığı | +%2–4 | %6,9; 2,95 cm | %8,3; 3,54 cm | hiç verilmezle aynı |
| ETH3D (6 dizi): ölçek hatası, duvar kalınlığı | ±%3 | %9,8; 5,2 cm | %8,2; 8,5 cm | hiç verilmezle aynı |
| 31 Ekim oda uçuşu (3 kare): duvar kalınlığı | −%1 | 2,00 cm | 2,13 cm | 2,00 cm |
| C, yere dik (tahtaya göre): derinlik hatası, derinlik oranı | +%42 | %24,4; 1,22 | %13,6; 0,86 | %6,3; 0,94 |
| TUM fr3 long_office_household (bozulmasız, kamera kesin): derinlik hatası, duvar kalınlığı | −%0,6 | %7,8; 3,63 cm | %7,2; 3,83 cm | hiç verilmezle aynı |
| TUM fr3 nostructure_notexture_far (dokusuz düzlem, 2 pencere): derinlik hatası | −%31,5 | %56,2 | %36,0 | %41,9 |

- **Kalibrasyonun etkisi Nested'in odağının hangi yöne saptığına bağlı.** Odağı büyük bulduğunda (TUM fr1, fr2:
  +%2–4) kalibrasyon derinliği kısaltıp kötüleştiriyor; küçük bulduğunda (fr3, ETH3D) uzatıp biraz iyileştiriyor.
  ±%4 içinde fark 1–2 puan; metrik dalın kendi kısalığından (ToF düzeltecek) küçük. Nested yalnız iki yerde çok
  yanılıyor: yere dik bakışta (+%42) ve dokusuz düzlemde (−%31). Kırpma ikisinde de devreye giriyor.
- Uzak düz sahnelerde (fr3 structure_texture_far, nostructure_texture_far) Nested ölçeği 2,5–3,3 kat yanlış buluyor;
  kamera bilgisi bunu değiştirmiyor. Başka bir sınır: veri testinde izlenecek.

**Mercek bozulması:** Mini 3'te ön işlemeye düzeltme gerekmiyor. Bozulma 504 px'lik girişte köşede ~3 px; etkisi küçük
ve karışık (uçuşta 3 karede yön artığı 0,45° → 0,35°, 6 karede kalınlık 1,79 → 1,85 cm; yere dik bakışta değişmiyor).
TUM fr1 ve fr2'nin kareleri ise belirgin bozuk; Nested giderilmiş karelerde daha iyi (fr1 360: derinlik hatası
%9,1 → %6,8). Veri setlerinde bunlar düzeltilip verilmeli (DURUM, "Sıradaki işler" 6).

**Pencerenin biçimi değişince** (kare sayısı ya da boy) PyTorch'un elindeki boş bellek parçaları bırakılır. Eski boyda
kalan parçalar yeni pencereye uymuyor ama kartta yer tutuyor: TUM'un büyük karelerinden sonra uçuşun 6 karesi 1,25 s
yerine 2,4 s sürdü. Biçim başına bir kez yapılır.

**Duyarlık:** bf16 zorunlu. fp32'de ağırlık 6,23 GB tutuyor, 8 GB'lık kart taşıyor: 3 karelik pencere 4,6 s.
Doğrulukta fark yok: aynı 12 pencerede iki duyarlığın hataları gürültü kadar ayrı, bazen biri bazen öbürü iyi.

**Gök** (2026-12-20): Nested göğü ayrıca tanır ama ona penceredeki yüzeylerin en uzağı (%99'luğu) kadar uzaklık yazar.
Açık alanda zararsız: 4 Aralık'ın gerçek uçuşunda 29–68 m çıkıyor. Yakın duvarlı bir bahçede ise gök 4–5 m'de duvar
olurdu. Artık gök pikselinin derinliği sonsuz (`SKY` 0,3: Nested'in kendi eşiği): hiçbir modül onu yüzey saymaz,
doluluk haritası önünü boş işaretler. Yalnız kamera bilgisi verildiğinde (canlı hat hep verir).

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

### Işın kolu ve TensorRT denemesi (Faz 6h, 2026-12-12)

**Süre nereye gidiyor** (3 kare, 504 × 280, uçuş kareleri, ortanca; parçalar ekran kartının saatiyle):

| Parça | Önce | Işın kolu budanınca |
|---|---|---|
| Göreli dalın gövdesi (ViT-G, 40 katman, bf16) | 309 ms | 317 ms |
| Göreli dalın başlığı (DualDPT, fp32) | 140 ms | 62 ms |
| Metrik dalın gövdesi (ViT-L, 24 katman, bf16) | 68 ms | 69 ms |
| Metrik dalın başlığı (DPT, fp32) | 54 ms | 54 ms |
| Geri kalan (ön ve son işleme, ölçekleme) | 17 ms | 19 ms |
| **Pencere** | **589 ms** | **520 ms** |

- **Işın kolu:** göreli dalın başlığı derinliğin yanında, ışından poz bulmak için bir ışın kolu da hesaplıyor (dört
  seviyeli ikinci bir birleştirme). Biz pozu kamera kod çözücüsünden alıyoruz (`use_ray_pose=False`); DA3 ışınları
  hesapladıktan sonra siliyor. Başlık artık yalnız ana koluyla çalışır (`_depth_only`): derinlik ve güven bit bit
  aynı (test), başlık 2,3 kat hızlı. Benzetme: iki ayrı rapor yazdırıp birini okumadan atmak yerine yalnız okunanı
  yazdırmak.
- **TensorRT** (10.15, Torch-TensorRT 2.11; parça parça çevrildi, süreler ekran kartının saatiyle):

  | Parça | PyTorch | TensorRT | Kat | Çıktının farkı |
  |---|---|---|---|---|
  | ViT-G'nin bir yerel dikkat katmanı (karede; 3 × 721 işaret) | 8,25 ms | 5,84 ms | 1,41 | %0,3 (bf16) |
  | ViT-G'nin bir küresel dikkat katmanı (üç karede; 2163 işaret) | 8,66 ms | 9,18 ms | 0,94 | %0,3 (bf16) |
  | Göreli başlık, ışınsız (fp32) | 61 ms | 47 ms | 1,30 | 1e-5 |
  | Metrik başlık (fp32) | 54 ms | 39 ms | 1,38 | 2e-5 |
  | Metrik başlık (fp16) | 54 ms | 17 ms | 3,17 | derinlik 2e-4, gökyüzü %0,9 |

  - DA3'ün konum kodlaması (RoPE) tablosunun boyunu her çağrıda verinin en büyük değerinden hesaplıyor; TensorRT bunu
    çeviremiyor. Sabit boylu tabloyla çevrildi (değerler aynı).
  - Küresel dikkat TensorRT'de yavaş: PyTorch orada hızlı dikkat çekirdeğini (flash attention) kullanıyor.
  - **Toplam kazanç tahmini:** başlıklar ~30 ms (%6), gövdelerin yerel katmanları ~80 ms (%16): pencere 520 ms'den
    ~410 ms'ye. Bedeli: gövdenin TensorRT kopyası ağırlıkları ikinci kez kartta tutar (ViT-G'de ~1,5 GB) ya da
    PyTorch'un kopyası bırakılır ve başka boydaki kareler (veri setleri) çalışamaz; ~50 motor parçasının ilk kurulumu
    ~10 dk, her açılışta yüklenmesi yeniden başlamanın ≤ 10 s'lik payını aşabilir.
  - **Karar** (sahibinin, 2026-12-13; karar 0003 güncellendi): PyTorch kalır; TensorRT paketleri sanal ortamdan
    kaldırıldı (3,2 GB).
    Işın kolunun budanması TensorRT'siz %12 kazandırdı; TensorRT'nin kalan kazancı bedeline değmiyor. Ekran kartı
    değişirse ya da hız gerçekten gerekirse yeniden bakılır. Betikler ve günlükler:
    `data\araclar\faz6_20261211\` (`trt_*`, `nested_parcalar.py`).

### Ekran kartı süreci

Benzetme: mutfak ile salon. Aşçı (motor süreci) yemeği (pencereyi) pişirir. Mutfakta yangın çıkarsa (sürücü hatası,
bellek taşması) salon (ana süreç: arayüz, kayıt, harita) açık kalır; yeni aşçı çağrılır.

- **Başlama:** `spawn` ile yeni bir Python süreci açılır (Windows'ta tek yol; CUDA da çatallanmış süreçte çalışmaz).
  Süreç motoru kurar, ısınır ve "hazır" der: kurulum ve ısınma süresi, kullanılabilir bellek. Ölçüm: 2026-12-01'de
  6,4 s (ısınma 1,3 s dahil); 2026-12-05'te ilk başlama 14,5 s (aşağıda, "Başlamanın süresi").
- **Isınma:** yeni başlamış motorda ilk pencere ekran kartının hesap çekirdeklerini yükler ve iki kat sürer
  (3 kare 1,27 s, sonrakiler 0,61 s). Bu yüzden süreç "hazır" demeden önce bir ısınma penceresi işler
  (`warmup_window`: drone'un karesi boyunda üç siyah kare; içerik önemsiz). Isınamayan motor "kurulamadı" sayılır.
  Çöküp yeniden başlayan motorun ilk penceresi de böylece bütçede kalır: ölçümde 0,61 s, ikincisi 0,60 s.
- **Pencere:** boruyla yollanır; yanıt "sonuç" ya da "hata"dır.
- **Motorun hatası** (Python istisnası; ör. bellek hatası): süreç sürer, o pencere için `EngineError`.
- **Çökme** (süreç öldü): yeniden başlatılır, o pencere için `EngineError`. Ölçüm, ısınma dahil: 2026-12-01'de
  6,5 s; 2026-12-05'te 8,6–9,1 s (KALITE.md'nin hedefi ≤ 10 s; aşağıda, "Başlamanın süresi").
- **Takılma** (60 s yanıt yok): süreç öldürülür, yeniden başlatılır, o pencere için `EngineError`. Taşan pencereler
  ölçümde 15 s'ye kadar sürdü; 60 s takılma demektir.
- Pencere yeniden denenmez: karar çağırana aittir, çünkü aynı pencere aynı hatayı yineleyebilir.
- **Sağlık** (`Health`): işlenen pencere, hata, çökme, takılma ve yeniden başlama sayıları; son başlamanın, kurulumun
  ve ısınmanın süresi; kullanılabilir bellek.

**Başlamanın süresi, adım adım** (2026-12-05; prizde, "En iyi performans" kipinde, ekranı tümleşik kart sürüyor).
Motor süreci bir kez başlatıldı, sonra testteki gibi öldürülüp arka arkaya üç kez yeniden başlatıldı. Adımları motor
süreci kendisi ölçtü:

| Adım | İlk başlama (soğuk) | Yeniden başlama (sıcak, 3 kez) |
|---|---|---|
| Sürecin açılması (Python, ana modül) | 0,34 s | 0,33 s |
| torch'un içe aktarılması | 2,35 s | 2,21–2,39 s |
| CUDA'nın başlaması | 0,83 s | 0,77–0,79 s |
| DA3'ün içe aktarılması, dosyanın açılması, modelin kurulması | 0,67 s | 0,38–0,42 s |
| Yerleşme: dosyanın okunması, bf16'ya çevirme, karta taşıma | 7,89 s | 3,50–3,91 s |
| Isınma | 2,35 s | 1,35–1,40 s |
| **Toplam** | **14,5 s** | **8,6–9,1 s** |

- **Soğukla sıcak arasındaki ~5,5 s diskten okumadan, ekran kartından değil.** safetensors dosyayı belleğe eşler;
  değerler ancak dokunulunca, yerleşmede okunur. Dosya Windows'un önbelleğindeyse bellekten, değilse diskten gelir:
  yerleşme +4,2 s. Isınmanın +1 s'si büyük olasılıkla CUDA kütüphanelerinin ilk okunması. CUDA'nın başlaması iki
  durumda aynı.
- Disk hızlı: 6,76 GB'lık dosya önbelleksiz 1,4 s'de okunuyor (4,7 GB/s); belleğe eşlenmiş dosyanın sayfa sayfa
  okunması ise ~3 s (2,3 GB/s). Ayrıntılı ölçümde karta taşıma ~2,1 s, bf16'ya çevirme ~0,5 s.
- Sıcak yeniden başlamanın ~4,3 s'si ekran kartında (CUDA 0,8; karta taşıma ~2,1; ısınma 1,4), ~2,7 s'si sürecin
  açılması ve torch'un içe aktarılması.
- Çökmeden sonraki başlama sıcaktır: dosya az önce okundu. Hedef (≤ 10 s) bunda ~1 s payla tutuyor. Dosya
  önbellekten düştüyse (bellek darlığı) ya da kartı ve işlemciyi başka uygulamalar kullanıyorsa süre 10 s'yi aşar:
  2026-12-03'te 11,2 s, 2026-12-05 sabahı iki kez 13,2 s (yükleme 11 s). 2026-12-01'in 6,5 s'si adım adım
  ölçülmemişti; aradaki farkın nedeni bilinmiyor.
- Eşiğin dayanağı (drone'u yeniden başlama sırasında DJI'ın konum tutması yerinde tutar) ve ne zaman yeniden
  bakılacağı: [KALITE](../KALITE.md), "Eşiklere notlar".

### Pencere boyu seçici

Bu laptopta sınır hesap değil, bellek. İki kural:

- **Başlarken (`fit`):** kullanılabilir belleğe sığan en büyük boy. Model dahil tutulan bellek ≈ 3,65 GB + kare başına
  0,54 GB; öteki uygulamalar için 0,5 GB pay bırakılır; istenen boydan büyük olmaz. Isınmış motorun 6,49 GB'ında
  4 kare (paysız 5). Sınandı: bu boyda pencereler taşmıyor (4 kare 0,81–0,84 s).
- **Çalışırken (`observe`):** kare başına süre, görülen en iyi sürenin 1,3 katını üst üste iki pencerede aşarsa taşma
  sayılır; pencere bir kare küçülür ve uyarı verilir. Tek bir yavaş pencere küçültmez. Benzetme: tıka basa dolu bir
  çantaya zorla bir şey daha sokmak yerine bir eşyayı çıkarmak. Sınandı: 2026-12-01'de 10 karelik pencere (9–11 s)
  6 pencerede 8 kareye indi; 2026-12-05'ten beri test taşmayı kartta yer tutarak kendisi kuruyor (aşağıda).
- Pencere kendiliğinden büyümez. Taşmanın nedeni (öteki uygulamalar) geçince boy, yeni bir başlangıçla geri gelir.
- En küçük boy 2: tek karede poz yok.

**Büyük pencerede bellek ve süre** (2026-12-05; ekranı tümleşik kart sürüyor, kullanılabilir bellek 6,91 GB):

- Bellek kuralı (3,65 + 0,54 GB × kare) 8 kareye kadar geçerli. Sonrasında tepe bellek kare başına yalnız ~0,07 GB
  artıyor (ayrılan: 8 kare 5,93; 12 kare 6,20; 15 kare 6,40 GB; 2026-11-30'daki ölçümle aynı). Kartın tamamı
  8 karede ~7,9 GB'ta doluyor.
- Kare başına süre taşmadan da artıyor (3 kareye göre): 8 kare 1,1; 10 kare 1,2–1,3; 13 kare 1,4–1,5; 14 kare 1,8;
  15 kare 2,0; 16 kare 1,7 kat. Kart bu sırada hesaplıyor, beklemiyor: gücü 56–80 W, kullanımı %90'ın üstünde
  (taşmada güç ~30–45 W'a iniyor). Nedeni büyük olasılıkla karelerin birbirine baktığı dikkat katmanları: hesapları
  kare sayısının karesiyle büyür.
- Bu yüzden süre kuralı küçük pencerede güvenilir; 8 kareden büyük pencerede taşmayı hesabın artışından ayıramaz
  (8 karede bile tek bir pencere 1,34 kat sürdü). Canlı katman 3, arka plan 6 kare (karar 0011): bu boylarda kare
  başına süre en çok %5 artıyor.
- 1 Aralık'ta 10 kare taşıyordu (2,6–3,9 kat; güç ~30 W), bugün taşmıyor. O gün ekranı ekran kartı sürüyordu;
  kullanılabilir bellek ise yalnız 0,4 GB azdı (6,49 GB). Taşmanın şiddeti boş bellekten çok kartı başka kimin
  kullandığına bağlı görünüyor (doğrulanmadı).

**Yerini doldurarak taşma** (2026-12-05): test kartta yer tutunca (öteki uygulamaların taklidi) 6 karelik pencere
gerçekten taşıyor. Bellek kuralına göre aşım 1,0 GB'ta pencere %10 yavaş; 1,5 GB'ta 2,1–2,3 kat; 2,0 GB'ta 3,5 kat
yavaş ve kartın gücü ~80 W'tan ~45 W'a iniyor. Kural gerçek taşmayı ~1–1,5 GB erken gösteriyor: pay bırakıyor.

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
- **`nested.clamped(own, known)`:** Nested'in kamerası, odağı bilinenin ±`CLAMP`'ı içine çekilmiş (yukarıda).
- **`NestedEngine._catch`:** parmak izinin kancası (Faz 5; [DONGU](DONGU.md)). Metrik kolun (ViT-L) 23. katmanına
  takılır; her pencerede karelerin sınıf işaretini saklar, `run` onları birim uzunluğa çevirip `fingerprints`'e koyar.
  Metrik kol kareleri tek tek işler: iz pencereden bağımsızdır; ek hesap yok. Sahte motorun izi poza bağlı düzgün bir
  işlev (`fake_engine.fingerprint`: yakın pozların izi benzer).
- **`calibration.find(drone_id, size)`:** drone'un bu görüntü boyundaki kalibrasyon dosyası ya da None.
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
| `nested.CLAMP` | 0,10 | Kamera bilgisi verilince Nested'in odağının bilinen odaktan en çok sapması (oranda) |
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
- **`tests/unit/test_fake_engine.py`:** sanal odanın derinliği (duvar 3 m, taban 1,5 m); sahte motor gerçek pozları,
  derinliği ve poza bağlı parmak izini verir; kamera bilgisi verilince onu kullanır; istenen karede hata verip sürer; taşma taklidi büyük
  pencereyi yavaşlatır; tarif motoru kurar ya da bilerek kuramaz.
- **`tests/unit/test_engine_process.py`:** ayrı süreçte sonuç; motor hatasında süreç sürer; çökmede ve takılmada
  yeniden başlar ve sonraki pencere işlenir; ölen süreç sonraki pencereden önce yeniden başlar; kurulamayan ve geç
  hazır olan süreç hata verir; ısınma "hazır"dan önce yapılır, ısınamayan süreç hazır olmaz; iki kez kapatma;
  süreç içindeki döngü sahte bir boruyla aynı süreçte.
- **`tests/unit/test_sizer.py`:** bellek kuralı (6,94 GB'ta payla 5, paysız 6; 6,49 GB'ta 4 ve 5 kare); üst üste iki yavaş pencere
  küçültür, arada iyi pencere sayacı sıfırlar; en küçük boy. Donanımsız, sahte motorla: taşma taklidiyle yavaşlayan
  9 karelik pencere, bellek kuralının sığdırdığı 6 kareye iner ve orada kalır.
- **`tests/unit/test_camera_clamp.py`:** kırpma: bandın içindeki odak kalır, dışındaki sınıra çekilir; fx ve fy aynı
  çarpanla, merkez Nested'in; girdi değişmez.
- **`tests/integration/test_nested.py` (ekran kartı, gerçek ağırlık):** uçuşun 1280 × 720 kareleriyle biçimler (derinlik
  sonlu ve artı; ilk poz birim; dönmeler dik); 3 karelik pencerenin p95'i ≤ 0,7 s ve bellek ≤ 7 GB, kamera bilgisiyle
  de bilgisiz de; verilen kamera Nested'in odağını ±%10'a kırpar (bandın içi, %43 büyük, %33 küçük) ve derinlik
  odakla orantılı değişir; ışınsız göreli başlık DA3'ün tam başlığıyla bit bit aynı.
- **`tests/integration/test_engine_process_nested.py` (ekran kartı):** çökmeden sonra yeniden başlama ≤ 10 s (kalırsa
  ileti kurulumu ve ısınmayı ayırır) ve ısınmış motorda ilk pencere ikincisi kadar hızlı; bellek kuralının seçtiği boy
  taşmıyor; test kartta yer tutup 6 karelik pencereyi taşırınca (bellek kuralına göre 2 GB) pencere en az iki kare
  küçülüyor. Tutulan yer kuraldan hesaplanır: sonuç ekranı hangi kartın sürdüğüne bağlı değil.

## 25010

- **Performans verimliliği (zaman davranışı, kaynak kullanımı):** 3 karelik pencere p95 0,59–0,70 s (hedef ≤ 0,7 s);
  tepe bellek 4,4 GB ayrılan, 5,2 GB tutulan (hedef ≤ 7 GB). Sınır öteki uygulamalar kartı kullanınca zorlanıyor.
  Işın kolu budanınca (2026-12-12) 3 karelik pencere ortancası 0,52 s.
- **Güvenilirlik (hata toleransı, kurtarılabilirlik):** çöken ya da takılan motor ısınmasıyla 8,6–9,1 s'de yeniden
  başlıyor (2026-12-05; hedef ≤ 10 s); istasyon ayakta kalıyor. Bellek taşmasında pencere küçülüyor.
- **Bakım kolaylığı (değiştirilebilirlik, test edilebilirlik):** motor arayüzü başka bir modelin takılmasına izin
  veriyor; sahte motor her parçanın kesin sınanmasını sağlıyor.

## Bilinen sınırlar

- **Süreler ortama bağlı:** öteki uygulamalar kartı kullanınca 3 karelik pencere bütçenin sınırına geliyor. Uçuşta
  hareketli duvar kâğıdı ve tarayıcı kapalı olmalı; ileride arayüz bunu denetleyip uyarabilir.
- **Kamera bilgisi ölçeği düzeltmiyor:** kırpma yalnız Nested'in odak yanlışlığını ±%10'la sınırlar (yukarıda);
  metrik dalın kısa bulma eğilimi (TUM'da %3–9, yere dik bakışta %14) kalır. Ölçeği asıl ToF düzeltecek (karar 0011);
  ToF gelince kırpmaya yeniden bakılacak.
- **Bellek kuralının sayıları bu karta ve 504 × 280'e göre:** başka kartta ya da boyda yeniden ölçülmeli; ölçülene
  kadar çalışırken süreye bakan kural korur.
- **Pencere kendiliğinden büyümüyor:** taşmanın nedeni geçse de boy küçük kalır; yeniden başlatmak gerekir.
- **Yeniden başlamanın payı dar:** sıcak yeniden başlama 8,6–9,1 s (hedef ≤ 10 s). Ağırlık dosyası Windows'un
  önbelleğinden düşerse ya da kartı ve işlemciyi başka uygulamalar kullanırsa 11–14,5 s.
- **Süre kuralı küçük pencerede güvenilir:** 8 kareden büyük pencerede kare başına süre taşmadan da artıyor (hesap);
  kural taşmayı bundan ayıramaz. Canlı (3) ve arka plan (6 kare) katmanı için sorun değil.
