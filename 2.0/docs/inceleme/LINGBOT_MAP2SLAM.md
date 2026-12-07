# LingBot-Map ve Map2SLAM: inceleme ve Kâşif'e uyarlama

> **Sade anlatım ve kıyas:** [DONGU_KAPAMA.pdf](DONGU_KAPAMA.pdf) (sahibinin isteği, 2026-12-07: terimsiz anlatım,
> iki sistemin mimarisi, bizimle kıyas ve onlardan öğreneceklerimiz). Bu belge ayrıntılı teknik kaynak.

> Sahibinin isteği (2026-12-07): döngü kapama için LingBot-Map 2.0 düşünülüyor; LingBot-Map'i ve onu kullanan Map2SLAM'i
> en ince ayrıntısına kadar incele, Kâşif'e nasıl uyarlanır düşün. Kaynaklar: depoların README'leri, kaynak kodu
> (Map2SLAM'in izleme, döngü kapama ve iyileştirme modülleri; LingBot-Map 2.0'ın akış kodu ve ayarları), üç makale ve
> 8 GB'lık bir RTX 4060 çatalı (aşağıda, "Kaynaklar"). Hiçbir şey indirilmedi, çalıştırılmadı: sayılar yazarların.

## Kısaca

1. **Yayımlanan LingBot-Map 2.0 döngü kapamayı yapamıyor.** 2.0'ın sürüklenmeyi düzelten parçası (GCR, "geometrik
   bağlamı yeniden pekiştirme") yayımlanmadı. Depodaki model, raporun deyişiyle "GCR'siz", yalnız ileriye akan (causal)
   temel model. Yer tanıma da poz grafiği de yok.
2. **Döngü kapamayı gerçekten yapan Map2SLAM.** LingBot-Map'in **1.0** sürümünü dondurulmuş hâliyle kullanıyor, çevresine
   bir SLAM sistemi kuruyor: benzer eski kareyi arama, iki karelik doğrulama, aykırı döngüye dayanıklı Sim(3) poz grafiği.
   Ancak **Linux** ve GPU başına **24 GB** istiyor (bizde Windows ve 8 GB); tek kartta modelin iki kopyasını yüklüyor.
3. **Map2SLAM'in tasarımı, PLAN'daki Faz 5 tasarımımızla neredeyse aynı** (iz çıkarma → en iyi adaylar → modelle doğrulama
   → etkisi sınırlı ağırlıkla döngü kenarı → poz grafiği). Map2SLAM bunun çalıştığını ve hangi parçanın şart olduğunu
   ölçmüş: geometrik doğrulama olmadan döngü kapama, hiç kapamamaktan 5 kat kötü (KITTI'de 15 m'ye karşı 72 m).
4. **Öneri:** Faz 5'te Map2SLAM'in tasarımını kendi motorumuzla (Nested) kurmak. Yeni model yok, 8 GB'a sığar, Windows'ta
   çalışır, metrik ölçek korunur. LingBot-Map'i şimdi motor yapmayı önermiyorum (gerekçe aşağıda, "Seçenekler");
   GCR yayımlanırsa ve lisans uygun olursa yeniden bakılır.

## 1. LingBot-Map (1.0)

**Ne:** akışlı (streaming) bir 3B temel model. Her yeni kare için kameranın yerini, yönünü ve derinliği verir; yalnız
geçmiş karelere bakar, sonradan iyileştirme (optimizasyon) yapmaz. ECCV 2026 (en iyi makale adayı), arXiv 2604.14141.
Lisans Apache-2.0 (ticari kullanım serbest).

**Nasıl:** VGGT'nin üstüne kurulu; DINOv2-L omurga, 24 katman. Yenilik "geometrik bağlam dikkati" (GCA): model geçmişi
üç düzeyde tutuyor.
- **Çapa bağlamı:** ilk 8 kare. Koordinat sistemini ve ölçeği bunlar belirler, hep bağlamda kalır.
- **Poz başvuru penceresi:** son 64 kare, bütün görüntü işaretleriyle.
- **Yol belleği:** daha eski kareler yalnız 6 işaretle (kamera, çapa, 4 kayıt işareti); kare başına bellek ~70 kat az.

Benzetme: yolculukta not tutan biri. Başlangıç noktasını tam hatırlar (çapa), son birkaç dakikayı ayrıntılı (pencere),
eskiyi yalnız birkaç anahtar sözcükle (yol belleği).

**Sayılar** (makale ve README):
- ~20 kare/s (H800), ~12 kare/s (RTX 4090), 518 × 378 giriş; sınırlı pencereyle ~13,3 GB ekran kartı belleği.
- Ağırlık dosyası 4,63 GB (32 bit; ~1,2 milyar parametre).
- 320 görünümle eğitildiği için uzun dizide anahtar kare seyreltilir ya da pencereli kipe geçilir; ~3000 kareden sonra
  bozulmaya başlıyor (makalenin sınırları).
- Ölçek **keyfî** (metrik değil); döngü kapama **yok**.
- Sonuçlar: Oxford Spires ATE ~5,4 m, KITTI ~24 m (dış mekân, km'lik yollar); iç mekânda 7-Scenes ve ETH3D'de küçük
  hatalar (birimleri makalede doğrulanamadı). TUM RGB-D, EuRoC yok.
- **Windows:** yerleşik bir başarı raporu yok. Bir kullanıcı (RTX 4090) Windows'ta PyTorch'un kendi dikkatiyle (SDPA)
  saniyede 1 kare alabildi; WSL2'de (Windows içinde Linux) çalıştı. 8 GB'lık bir RTX 4060 çatalı var (bf16, kareleri
  seyreltme, pencere 48, ölçek karesi 2, yükseklik 294); hız ve bellek sayısı yayımlamamış.

## 2. LingBot-Map 2.0

**Ne:** "Reconsolidatable Streaming 3D Reconstruction" (arXiv 2611.36099; 2026-11-21'de yayımlandı). 1.0'ın uzun yolda
sürüklenmesini azaltmak için tasarlandı.

**GCR, yani yeniden pekiştirme (yayımlanmadı):** 24 katman ikiye bölünüyor. İlk 12 katman yalnız ileriye akar; sonuçları
saklanır, bir daha hesaplanmaz. Son 12 katman gerektiğinde saklanan bütün anahtar karelerin üzerinden iki yönlü olarak
yeniden çalışır: görüntüler yeniden kodlanmadan yol ve derinlik baştan düzeltilir. Yazarlara göre bu, sürüklenmeyi yer
tanıma ve poz grafiği olmadan tek bir ileri geçişle düzeltiyor. Benzetme: bir romanın ilk taslağını yazarken geriye
dönüp eski bölümleri yeni bilgiyle düzeltmek; Map2SLAM ise taslağa dokunmadan kenara düzeltme notu düşüyor.

**Yayımlanan model GCR'siz.** README: "Geometric Streaming Base Model (without GCR)". Kod, ileriye akmayan bir ağırlığı
reddediyor. Yani 2.0 bugün 1.0'ın daha iyi bir akışlı sürümü; döngü kapamaz.

**Teknik ayrıntılar** (kod ve ayarlar):
- DINOv3 ViT-L/16 kodlayıcı, 24 katman, kamera başlığı (4 yineleme), DPT derinlik başlığı; ~1 milyar parametre, 4,63 GB.
- Giriş varsayılanı **512 × 288** (16:9, Mini 3'ün oranı); her kenar 16'nın katı olmalı.
- İlk çıktı 8 kare toplanınca gelir; sonra her kare için bir çıktı. Son 64 anahtar kare ve ilk 8 kare bellekte; en çok
  1024 anahtar kare, sonra yeni akış başlatılmalı.
- Çıktı: kameradan dünyaya poz, iç parametreler, derinlik ve güveni. **Ölçek keyfî.** Bilinen kamera, poz ya da ölçek
  verilemez (yalnız RGB girer).
- İstekler: bf16 destekli CUDA kartı, PyTorch ≥ 2.8, **FlashInfer** (canlı akışta SDPA yedeği yok). Bellek azsa önbellek
  işlemci belleğinde tutulabiliyor. Windows'ta denendiğine dair kayıt yok.
- **Lisans:** kod ve ağırlık **CC BY-NC 4.0** (ticari kullanım yasak); kodlayıcı parçası ayrıca Meta'nın ticari olmayan
  araştırma lisansında. Not: Nested de CC BY-NC (karar 0003: "ticari üründe lisans yeniden değerlendirilmeli"); yani
  bu, Kâşif için yeni bir engel değil, aynı engelin ikincisi.

**Sayılar** (Sim(3)'le hizalanmış ATE, m; teknik rapor):

| Yöntem | KITTI | VBR | Oxford Spires |
|---|---|---|---|
| LingBot-Map 1.0 | 24,07 | 31,12 | 8,25 |
| 2.0, yayımlanan (akışlı) | 17,56 | 17,01 | 6,17 |
| 2.0, GCR'li (yayımlanmadı) | 9,42 | 4,72 | 3,92 |

İç mekânda: Tanks and Temples 0,14 m, Princeton365 0,09 m; EuRoC'ta yoğun yeniden kurmada F1 (25 cm) %97,7 (GCR'li).
Hız: KITTI'de akışlı ~27,5 kare/s (kart belirtilmemiş).

## 3. Map2SLAM

**Ne:** "From Streaming Map Prediction to Real-Time SLAM" (arXiv 2611.11169). LingBot-Map **1.0**'ı dondurup çevresine
bir SLAM sistemi kuruyor. Yazarların sözü: güçlü model kadar onu nasıl kullandığın da önemli; her görüntü bir kez
kodlanır, sonuçlar sonradan düzeltilebilir bir durum olarak saklanır. Kendi kodu Apache-2.0.

**Önden çalışan kısım (izleme)**:
- Pencere başında 8 karelik iki yönlü başlangıç, sonra her kare için ileriye akan bir adım.
- **Anahtar kare:** yeni karenin görüntüsü haritaya göre ortalama ne kadar kayıyor (görüntü boyuna göre; eşik 0,075).
  Azsa kare anahtar kare olmaz, modelin belleğindeki izi geri alınır; yalnız pozu verilir.
- Pencere dolunca (127 kare) yeni pencere son 7 anahtar kareyle başlar; iki pencere arası ölçek ortak karelerin derinlik
  oranından, yön ve yer ortak karelerden hizalanır.

**Arkadan çalışan kısım (döngü kapama, ayrı iş parçacığında)**:
1. **Yer tanıma:** her anahtar karenin, modelin kodlayıcısının 17. katmanındaki işaretlerinden SALAD yöntemiyle 8448
   sayılık bir "parmak izi" çıkar (1,8 milyon parametrelik küçük bir başlık; ağırlığı 7 MB). Benzerlik: kosinüs, FAISS'le
   eksiksiz arama.
2. **Aday:** bir kare ancak kendisinden sonra 64 anahtar kare geçince aranabilir olur (yakın geçmişi döngü sanmamak
   için); her 5 anahtar karede bir arama; en iyi 5 aday, benzerlik ≥ 0,40; doğrulanmış bir döngünün ±5 komşusu bir süre
   bastırılır.
3. **Doğrulama:** yeni kare ve aday **iki karelik** bir pencereyle modelden yeniden geçer (görüntü yeniden kodlanmaz,
   saklı işaretler kullanılır). Model iki karenin göreli pozunu ve derinliklerini verir. Sonra iki yönlü derinlik
   tutarlılığı: birinin derinliği öbürüne izdüşürülür, derinlik %10 içinde tutan piksellerin oranı her iki yönde de
   ≥ %40 olmalı (en az 50 piksel). Ölçek, derinlik oranlarının ortancasından: döngü kısıtı **Sim(3)** (yer, yön ve ölçek).
4. **Poz grafiği:** anahtar kare başına bir Sim(3); ardışık anahtar kareler arası kısıtlar ve döngü kısıtları. GTSAM'in
   artımlı çözücüsü (iSAM2). Döngüler **GNC-TLS** ile seçilir (RiSAM): zincirle çelişen döngünün ağırlığı kademeli
   olarak 0'a iner; ağırlığı 0,5'in altına düşen döngü atılır.
5. **Düzeltmenin yayılması:** anahtar karelerin düzeltmesi aradaki karelere zamanla orantılı Sim(3) ara değerlemeyle
   yayılır; ek model çalışmaz.
6. **Yoğun iyileştirme** (dizi bitince): 24 anahtar karelik parçalar iki yönlü yeniden gözlenir; pozlar ve piksel başına
   derinlik birlikte iyileştirilir. Yazarlar, bunun yerel hatayı azaltıp bütün yolun hatasını artırabildiğini söylüyor.

**Map2SLAM'in en öğretici ölçümü** (KITTI, ATE, m):

| Yapılandırma | ATE |
|---|---|
| Yalnız izleme (döngü kapamasız) | 15,28 |
| + yer tanıma ve poz grafiği, **geometrik doğrulamasız** | **71,83** |
| + geometrik doğrulama | 7,53 |
| + GNC-TLS (aykırı döngü seçimi) | 7,57 (VBR'nin bir dizisinde 35,64 → 4,49) |
| Tam sistem | 7,49 |

Yanlış döngü, döngü kapamamaktan çok daha kötü. Karar 0011'in "döngü kapama temkinli tasarlanır (aday, Nested
doğrulaması, sınırlı ağırlık, bilerek yanlış döngü testi)" maddesini sayıyla doğruluyor.

**Sonuçlar:** KITTI 7,56 m, VBR 5,15 m, Oxford Spires 3,07 m: kalibrasyonsuz yöntemlerin en iyisi (%40'tan fazla
iyileşme). İç mekân, TUM, EuRoC ve drone sonucu **yok**.

**Donanım:** RTX 5090D'de izleme > 28 kare/s (518 × 154); iki kart; en yüksek bellek 9,7 + 7,0 GB (yoğun iyileştirmede
12,9 GB). **Yalnız Linux** (kod Unix'e özgü bir kütüphane modülünü yüklüyor; GTSAM'in derleme betiği yalnız Linux ve
macOS). Tek kartta modelin iki kopyası yükleniyor.

**Lisanslar:** Map2SLAM'in kendi kodu Apache-2.0. Yer tanıma başlığı SALAD'dan uyarlanmış ve **GPL-3.0-only**: o dosyayı
alıp dağıtan, birleşik eserini de GPL koşullarıyla dağıtmak zorunda kalabilir. Oxford görünürlük süzgeci CC BY-NC-SA (yalnız
değerlendirmede).

**Bizim için zayıf yerleri** (kodda gördüklerimiz):
- Doğrulamada en küçük taban uzunluğu (paralaks) denetimi yok: neredeyse aynı yerden çekilmiş iki kare derinlik
  tutarlılığını kolayca geçer.
- Olgunluk ve arama sıklığı anahtar kare sayısıyla (64, 5): drone dururken anahtar kare gelmez (bizim seçici de öyle);
  küçük bir odada 30 anahtar kare içinde dönülen yer hiç döngü olamaz.
- Kamera bilgisi modelin tahmininden (bizde kalibrasyon var).
- Tekrarlı yapı, ayna ve cam için ayrı bir önlem yok.

## 4. Kâşif'le karşılaştırma

| | Kâşif (bugün) | LingBot-Map 2.0 (yayımlanan) | Map2SLAM |
|---|---|---|---|
| Model | Nested (DA3), 3 karelik pencere | Kendisi, akışlı | LingBot-Map 1.0, akışlı |
| Ölçek | **Metrik** (Nested; ToF düzeltecek) | Keyfî | Keyfî (Sim(3) ile tutarlı) |
| Kamera bilgisi | Kalibrasyon (±%10 kırpma) | Kendi tahmini | Kendi tahmini |
| Telemetri | Gimbal, hız, barometre, ToF | Yok | Yok |
| Döngü kapama | Faz 5 (plan) | Yok (GCR yayımlanmadı) | Var |
| İşletim sistemi | Windows | Linux bekleniyor (FlashInfer) | Yalnız Linux |
| Ekran kartı | RTX 4060 Laptop, 8 GB | ~4,6 GB ağırlık (32 bit) + önbellek | 24 GB+ öneriliyor |
| Lisans | Nested CC BY-NC | CC BY-NC + Meta NC | Apache-2.0; yer tanıma GPL-3.0 |
| İç mekân ve drone ölçümü | Taban çizgisi (TUM, ETH3D, EuRoC, D) | Az (EuRoC yoğun F1) | Yok |

## 5. Seçenekler

**A. Map2SLAM'in tasarımını Nested'le kurmak (önerilen, Faz 5).** Map2SLAM'in modelinden değil yönteminden
yararlanırız; ölçtüğü eşikler başlangıç değerimiz olur.
- **Artısı:** yeni model yok; 8 GB'a sığar (doğrulama aday başına 2 karelik bir Nested penceresi, ~0,4 s); Windows'ta
  çalışır; metrik ölçek korunur; telemetri ek tanık olur; PLAN ve karar 0011 değişmez.
- **Eksisi:** yer tanımayı kendimiz kurup ölçmeliyiz (SALAD başlığı LingBot'un işaretleriyle eğitildi, bizimkine uymaz;
  ayrıca GPL); poz grafiği çözücüsü gerekiyor (GTSAM'in Windows'ta kurulumu sınanmalı, yoksa küçük bir kendi çözücümüz).

**B. LingBot-Map'i Nested'in yerine motor yapmak** (karar 0003 değişir).
- **Artısı:** her kare için poz (Nested anahtar karede); uzun yolda öğrenilmiş sürüklenme azaltma; 16:9 giriş.
- **Eksisi:** ölçek yok (ToF ve başka bir metrik kaynakla ölçeklemek gerekir); FlashInfer ve Linux (WSL2); 8 GB'ta sıkışık;
  2.0'ın GCR'si yok, 1.0'ın döngü kapaması yok; iç mekân ve drone ölçümü az; Faz 2 ve 3'ün ölçümleri baştan.
  Şimdi önermiyorum.

**C. Map2SLAM'i olduğu gibi çalıştırmak.** Linux, 24 GB'lık kart ve iki model kopyası: bu makinede olmaz.

**D. Karşılaştırma deneyi (isteğe bağlı, sahibinin onayıyla).** LingBot-Map 1.0'ı (Apache-2.0) WSL2'de, kendi kayıtlarımızda
ve veri setlerinde çalıştırıp zincirimizle karşılaştırmak: gerçekten daha az mı kayıyor, iç mekânda ve drone görüntüsünde
nasıl? İndirme: ağırlık 4,63 GB (Hugging Face, `robbyant/lingbot-map`) ve ayrı bir PyTorch ortamı (~3–4 GB); WSL2'de
Ubuntu ve CUDA kurulumu. Sonuç B'ye ya da uçuş sonrası katmana (karar 0011) dayanak olur.

## 6. Önerilen Faz 5 tasarımı (A'nın ayrıntısı)

Map2SLAM'in adımları ve bizdeki karşılıkları; eşikler başlangıç değerleri, veri setlerinde ölçülerek ayarlanır.

1. **Parmak izi (yer tanıma):** Nested'in DINOv2 omurgasının bir ara katmanından işaretler; eğitimsiz bir toplama
   (GeM ya da kümeleme tabanlı VLAD) ile anahtar kare başına bir vektör. Ölçüm: döngülü dizilerde (TUM fr2
   large_with_loop ve fr3 long_office_household, ETH3D large_loop, EuRoC'un Vicon odaları) gerçek konuma göre doğru
   adayın ilk 5'te bulunma oranı. Yetmezse küçük bir başlık eğitilir (kendi verimizle, GPL'siz).
2. **Aday süzgeci:** Map2SLAM'in "64 anahtar kare sonra" kuralı yerine zaman ve yol: aday en az 30 s önce ve 3 m yol
   (ya da 90° dönüş) gerideki karelerden. Ek tanıklar (Map2SLAM'de yok): gimbale göre bakış farkı 45°'den az (sıçrama
   kuralıyla aynı mantık); telemetrinin kaba yerine göre aday birkaç metre içinde.
3. **Doğrulama:** Nested'e yeni kare ve adaydan oluşan 2 karelik pencere (kalibrasyonla); iki yönlü derinlik tutarlılığı
   (%10 içinde, iki yönde ≥ %40, en az 50 piksel); ek olarak yön (gimbal), dikey (barometre, ToF) ve en küçük paralaks
   denetimi.
4. **Poz grafiği:** anahtar kare başına Sim(3) (Nested'in pencere ölçeği %5–15 oynuyor; ToF ölçeği gelince SE(3)'e
   inebilir). Sıralı kısıtlar zincirin pencerelerinden, döngü kısıtları doğrulamadan. Aykırı döngüye karşı GNC-TLS:
   PLAN'daki "etkisi sınırlı ağırlık" bu. Çözücü: GTSAM (Windows'ta kurulum sınanır) ya da küçük bir kendi çözücümüz.
5. **Düzeltme:** anahtar karelerden ara karelere Sim(3) ara değerleme (Map2SLAM'in `trajectory.py`'si Apache-2.0;
   uyarlarsak atıfla). Alt haritalar yeni yerlerine kaydırılır (Faz 4'ün yapısı bunun için).
6. **Testler:** bilerek yanlış döngü (benzer iki farklı oda; veri setlerinde gerçek konumla etiketli), "geometrik
   doğrulamasız" ve "GNC-TLS'siz" ölçümler (Map2SLAM'in tablosunun bizdeki karşılığı), D kaydının başa dönüşü (başa
   dönünce başlangıç görünür: 1,86 m'lik hata ne kadar kapanıyor?).

Yoğun iyileştirmeyi (Map2SLAM'in 6. adımı) önermiyorum: pahalı, yazarlara göre bütün yolu kötüleştirebiliyor; haritanın
şeklini Faz 4'ün TSDF'i zaten birçok görüşten ortalıyor.

## 7. Sahibine sorular

1. **Döngü kapamanın yolu:** yayımlanan LingBot-Map 2.0 döngü kapamadığı için öneri A (Map2SLAM'in tasarımı, Nested'le).
   Onaylıyor musun, yoksa D deneyini de mi istersin?
2. **Ticari hedef:** "final ürün" ticari olacak mı? Nested de LingBot-Map 2.0 de ticari kullanıma kapalı; Map2SLAM'in yer
   tanıma başlığı GPL-3.0. Ticari hedef varsa lisans kararı Faz 6'dan önce verilmeli (karar 0003'ün notu).
3. **D deneyi:** istenirse indirilecekler ve boyutları yukarıda; WSL2 kurulumu da gerekiyor.

## Kaynaklar

- LingBot-Map (1.0): https://github.com/Robbyant/lingbot-map; makale https://arxiv.org/abs/2604.14141; ağırlık
  https://huggingface.co/robbyant/lingbot-map.
- LingBot-Map 2.0: https://github.com/Robbyant/lingbot-map-v2; makale https://arxiv.org/abs/2611.36099; ağırlık
  https://huggingface.co/robbyant/lingbot-map-v2-base-streaming.
- Map2SLAM: https://github.com/robbyant-research/Map2SLAM; makale https://arxiv.org/abs/2611.11169. Okunan kod:
  `configs/default.yaml`, `src/map2slam/system.py`, `tracking/`, `runtime/`, `inference/`, `loop_closure/`,
  `optimization/` (pose_graph, loop_selection, trajectory, native/selector.cpp, sim3_factor.h, dense/refiner, solver),
  `scripts/install/build_gtsam_bindings.sh`, `THIRD_PARTY_NOTICES.md`.
- 8 GB çatalı: https://github.com/ureeey/lingbot-map-rtx4060-8g; Windows denemesi: LingBot-Map'in 99 numaralı
  konusu (issue).
- Okunamayanlar: 2.0'ın PDF raporu (çok büyük), Map2SLAM'in yoğun iyileştirme çekirdeği ve bazı yardımcı dosyalar.
  Makalelerin bir kısmı özetten okundu; sayıların bir kısmı (özellikle iç mekân birimleri) doğrulanmadı.
