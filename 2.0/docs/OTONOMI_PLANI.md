# Otonom tarama planı (Faz 7)

> Sahibinin isteği (2026-12-13): drone verilen alanı verilen sürede kendi uçarak tarasın; önce simülasyonda, sonra
> gerçek uçuşta. Bu belge öneridir; sahibinin yanıtlarıyla (en altta) kesinleşir. Faz 6B'nin test uçuşları Faz 7'nin
> gerçek uçuşundan önce yapılır; simülasyon işi 6B'yi beklemez.

## Amaç

- **Otopilot:** açılırken yalnız süre verilir (sahibinin kararı, 2026-12-13; alan hedefi ve alan sınırı yok). Süre
  dolunca, daha doğrusu başlangıca dönüş vakti gelince, drone başlangıca döner.
- **Her durakta tarama:** ilk bakılan yön ("kuzey") ve saat yönünde sekiz yön (45°'de bir); her yönde üç bakış:
  aşağı (−30…−45°), düz (0°), yukarı (+20°; sahibinin kararı: pervane görüntüye girmiyor); her bakışta tara ve
  haritala.
- **Sonraki durak:** oluşan haritayla en verimli tarama yeri seçilir, oraya gidilir ve yeniden taranır.
- **Kalkış, yükseklik, iniş** (sahibinin isteği, 2026-12-23): yerdeyken başlatılan drone kendisi kalkar, kalktığı
  yükseklikten tarar, sonra hep zeminle tavanın (altındaki eşyayla üstündeki avizenin) ortasında uçar, bitince kendisi
  iner. Eşyanın üstünden ancak üstünde en az 1 m boşluk varsa geçer.
- **Önce simülasyon.** Simülasyonun hata oranları yalnız fikir verir; sahibi aksini söylemedikçe kararlarda dikkate
  alınmaz. Ama her koşunun kaydı tutulur ve analiz edilir: hata neye göre artıyor, neye göre azalıyor (AGENTS,
  "Simülasyon").

Bu, Kâşif'in en baştaki "dur, bak, haritala, ilerle" uçuşudur (karar 0003): Nested saniyede 1–1,5 anahtar kare
işleyebildiği için drone durup bakar, harita yetişince ilerler.

## Bugün elimizde ne var, ne yok

| Var | Yok |
|---|---|
| Köprü (sözleşme 3) uçuş komutlarını taşıyor: kalkış, iniş, eve dönüş, sanal çubukla hız (en çok 3 m/s yatay, 2 m/s dikey, 60°/s dönüş), dur, gimbal (−90…+20°). Bekçisi: 0,5 s komut gelmezse drone havada durur; istasyon koparsa 1 s sonra sanal çubuk bırakılır. DJI'ın kendi simülatörünü açabiliyor (`sim_on`). | Komut yollayan otopilot: istasyonun Python tarafı bugün yalnız gimbal ve dur komutu yolluyor. |
| Harita: boş, dolu, bilinmiyor; engel mesafesi (ESDF) ve güvenlik sorgusu; alt haritalar, döngü kapama. | Sonraki durağı seçen planlayıcı. |
| Emniyet bekçisi (saniyede 10 kez; dur komutu), pilot öğütleri, canlı hat. | 2.0'ın simülasyon ortamı (1.0'dakiler arşiv; 2.0 onlardan okumaz). |

## Algoritma: araştırma ve seçim

Keşif planlamasında iki büyük aile var:

- **Sınır (frontier) tabanlı:** bilinen boş alanla bilinmeyen arasındaki sınıra gidilir (Yamauchi 1997). Bugünün
  en hızlı drone keşif yöntemlerinden FUEL (Zhou vd., 2021) bu aileden: sınırları kümeler, her kümeye bir bakış
  noktası seçer, hepsini dolaşan en kısa turu kurar; yayımlandığında öncekilerden 3–8 kat hızlı
  ([arXiv 2010.11561](https://arxiv.org/abs/2010.11561)).
- **En iyi sonraki bakış (next-best-view, NBV):** boş alanda rastgele aday noktalar çekilir, her birinden ne kadar
  bilinmeyen görüleceği haritada ışın izlenerek hesaplanır, en kazançlısına gidilir (Bircher vd., 2016, "receding
  horizon NBV"; [kod](https://github.com/ethz-asl/nbvplanner)). Rastgele örnekleme gereksiz hareket yapabiliyor;
  bu yüzden çoğu yeni yöntem iki aileyi birleştiriyor (ör. AEP: yerelde NBV, genelde sınır;
  [arXiv 2203.10113](https://arxiv.org/pdf/2203.10113)).

Bize en yakın yayın: Seliunina, Schleich ve Behnke (2025), **DJI Mini 3 Pro** gibi derinlik algılayıcısı ve güçlü
bilgisayarı olmayan tüketici drone'ları için keşif ([arXiv 2511.14393](https://arxiv.org/abs/2511.14393)). FUEL'in
sınır yapısını kullanıyorlar; derinlik öğrenilmiş bir modelden (MASt3R), planlama yer istasyonunda. Simülasyonda
(Flightmare) sınadılar. Yani "sınır + öğrenilmiş derinlik + yer istasyonu" yolu benzer bir drone'da denenmiş.

Bütçe için: 2026'daki bir çalışma, bir hedefi ancak oraya gidip başlangıca dönüş, kalan süreye bir payla
sığıyorsa kabul ediyor; süre azaldıkça uçuşun yarıçapı daralıyor ([arXiv 2610.04013](https://arxiv.org/pdf/2610.04013)).

**Seçim (sahibinin onayıyla, 2026-12-13): sınırla yönlendirilen duraklar, FUEL'deki gibi global tur ve yerel
inceltmeyle** ([FUEL](inceleme/FUEL.md)). Durağın kazancı ve bedeli aşağıdaki gibi; duraklar tek tek değil, hepsini
dolaşan en kısa turla sıralanır. FUEL'in asıl karmaşıklığı
sürekli hızlı uçuşta kameranın nereye bakacağını planlamak. Bizim drone her durakta zaten her yöne bakıyor, bu
yüzden yalnız durağın yeri seçilir:

1. **Adaylar:** sınırların çevresinde, güvenli boşlukta (engelden en az emniyet payı kadar uzak; ESDF) örneklenen
   yerler.
2. **Kazanç:** adaydan yapılacak taramanın (360° × üç bakış, derinliğin güvenilir menzili ~6 m) yeni bilinir
   kılacağı zemin alanı, m². Haritada ışın izlenerek; dolu küpte ışın durur.
3. **Bedel:** oraya gitme süresi (güvenli boşlukta A* yolu ÷ hız + dönüşler) + taramanın süresi.
4. **Seçim:** kazanç ÷ süre en büyük aday. Koşul: adaya gidip başlangıca dönmek, kalan süreye payla sığmalı.
5. **Bitiş:** dönüş vakti geldi ya da sınır kalmadı: başlangıca dönülür.

Benzetme: karanlık bir evi el feneriyle keşfetmek. Her odada durup feneri dört bir yana çeviriyorsun; sonra en çok
yeni yer göreceğin ama en az yürüyeceğin kapıya gidiyorsun; saat daralınca eve dönüş yoluna uzak kapıları seçmiyorsun.

## Otopilot kipleri (sahibinin kararı, 2026-12-13)

İki kip olacak; simülasyonda aynı odalarda karşılaştırılır:

| | **360** (bizim yöntemimiz) | **Curious** (FUEL'in katmanları) |
|---|---|---|
| Durakta ne yapılır | Tam tarama: 8 yön × 3 bakış (yılan düzeni) | Yalnız hedef sınır kümesine bakılır: seçilen yön ve gimbal açısı |
| Sonraki durak | Kazanç ÷ süre en iyi tek durak | Bütün sınır kümelerini dolaşan global tur, ilk birkaç durak yerelde inceltilir |
| Güçlü yanı | Hiçbir yön kaçmaz; her durakta küçük bir döngü kapanır | Daha az bakış, aynı sürede daha çok yer |
| Zayıf yanı | Durak başına daha uzun | Kör nokta riski; bakışlar arası açı büyükse zincir için dikkat |

Ortak olanlar: harita, emniyet bekçisi, zincir ilkesi, hız ve dönüş sınırları, süre bütçesi ve başlangıca dönüş.
Karşılaştırmanın ölçüleri: aynı sürede taranan alan, yolun uzunluğu, emniyet olayları, haritanın doğruluğu (ölçüler
yalnız fikir verir; AGENTS, "Simülasyon").

## Tarama sırası (öneri; 360 kipi)

Zincir, ardışık anahtar karelerin ortak bir görüş paylaşmasına dayanıyor. Bakış 45°'den çok sıçrarsa Nested çöküyor
(sıçrama kuralı); kare seçici dönerken 15°'de bir anahtar kare alıyor ve 30°/s'den hızlı dönüşte kare almıyor.
Sahibinin sırasında her yönün sonunda bakış yukarıdan aşağıya iniyor (+30°'den −45°'ye 75°) ve aynı anda 45°
dönülüyor. Önerim aynı 24 bakışı **yılan düzeninde** almak:

- kuzey: aşağı → düz → yukarı; kuzeydoğu: yukarı → düz → aşağı; doğu: aşağı → düz → yukarı; …
- Yönler arası dönüş aynı bakışta yapılır ve yavaştır (≤ 30°/s). Seçici arada 15°'de bir kare alır, zincir kopmaz.
- Taramanın sonunda harita yetişene kadar beklenir (sıra boşalınca); planlayıcı güncel haritaya bakar.

Bir durağın süresi kabaca 1 dakika (simülasyonda ölçülecek).

## Simülasyon ortamı (öneri)

- **Sanal köprü:** gerçek köprüyle aynı sözleşmeyi (3) konuşan bir program. İstasyon ve otopilot hiç değişmeden ona
  bağlanır (`istasyon.py --canli 127.0.0.1`). Sanal köprünün içinde:
  - drone'un hareketi: sanal çubuk komutuna gecikmeli tepki, DJI'ın sınırları;
  - gimbal, ToF, barometre, pil;
  - kameranın görüntüsü: sahne drone'un yerinden çizilir;
  - gerçek değerlerin günlüğü (konum, derinlik).
- **İki algı kipi:**
  - ideal: istasyona gerçek derinlik ve konum verilir. Planlayıcının mantığını hızlı sınar, binlerce koşu yapılabilir.
  - gerçekçi: çizilen görüntü Nested'den geçer, bütün hat çalışır.
- **Sahneler:**
  - ICL-NUIM oturma odası: diskte, dokulu ve ışıklı. Nested'i bu odanın görüntülerinde zaten ölçtük (Faz 4–5).
  - Yordamsal odalar: rastgele boy, eşya ve dokular; çeşitlilik için.
  - Büyük gerçekçi sahne setleri (ör. Replica, onlarca GB) şimdilik gerekmiyor.
- **DJI simülatörü** (köprünün `sim_on`'u): drone masada, motorlar dönmeden uçuş denetleyicisi uçuşu taklit eder.
  Komutun yolunu, gecikmeleri ve bekçileri sınar. Kamera sahneyi görmez, harita kurulmaz.
- **Kayıt ve analiz:** her koşunun kaydı tutulur:
  - gerçek ve tahmini konum, harita;
  - kapsamanın süreye göre eğrisi;
  - emniyet olayları.

  Analiz aracı hatanın nelerle değiştiğini çıkarır: hız, dönüş hızı, bakış açısı, duvara uzaklık, doku ve ışık.

## Adımlar

| Adım | İş | Bitti sayılması |
|---|---|---|
| 7a | Sanal köprü, sahneler, kayıt | İstasyon sanal köprüye bağlanıp harita kuruyor; belge ve testler. **İlk sürüm hazır (2026-12-14; [SIMULASYON](bilesenler/SIMULASYON.md))** |
| 7b | Tarama ve otopilot (sanal çubuk, durak tutma, emniyetle birlikte), ideal algıyla | Bir durakta 24 bakış, zincir kopmadan. **İlk sürüm hazır (2026-12-14; [OTOPILOT](bilesenler/OTOPILOT.md)):** ideal algıyla ve Nested'le 25 bakış, zincir tek parça |
| 7c | Planlayıcılar: 360 kipi (en iyi tek durak) ve curious kipi (sınır kümeleri, global tur ve yerel inceltme; FUEL); dönüş koşulu, bitiş | Simülasyonda verilen sürede başlangıca dönüyor, emniyet olayı yok; açgözlü seçimle karşılaştırılmış. **360 kipinin planlayıcısı yazıldı (2026-12-14; [PLANLAYICI](bilesenler/PLANLAYICI.md)); curious kipi sırada** |
| 7d | Gerçekçi algıyla (Nested) simülasyon, kayıt ve analiz | Hatanın nelerle değiştiği raporlanmış |
| 7e | DJI simülatörüyle masada (sahibiyle) | Komutlar, gecikme ve bekçiler sınanmış |
| 7f | Gerçek uçuş | Sahibinin kararıyla; yer ve gün onun |

Her adımın belgesi ve testi olur; faz rapor, PDF sunum ve kalite kapısıyla biter.

## Zincir ilkesi

Sahibinin kararı (2026-12-13): zincir kopmayacak; koparsa haritalama yeniden bağlanana kadar durur, kopan zincir
yamanmaz. Otopilotta: hız ve dönüş sınırları aşılmaz, harita geride kalırsa beklenir; zincir koparsa drone durur,
son bilinen anahtar karenin yönüne bakar, döngü kapamanın tanımasıyla yeniden bağlanmayı bekler; olmazsa
başlangıca döner (DURUM, "Sahibinin ikinci yanıtları").

## Sahibine sorular (yanıtlandı, 2026-12-13)

1. **Süre dolunca** ne olsun? Yanıt: başlangıca dönsün.
2. **"Taranan alan"ın tanımı.** Yanıt: alan hedefi yok, yalnız süre.
3. **Başlangıç sınırları.** Yanıt: onaylandı:
   - yatay hız 0,3 m/s, dönüş 30°/s;
   - engelden en az 0,8 m;
   - uçuş yüksekliği yerden ~1,2 m (ToF'la).

   Hepsi başlangıç değeri; veriyle iyileşir.
4. **Yukarı bakış:** yanıt: +20° (köprünün bugünkü sınırı; pervane görüntüye girmiyor).
5. **Alan sınırı:** yanıt: yok, yalnız süre.
