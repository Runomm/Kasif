# Faz 5b raporu: döngü kapama

- **Tarih:** 2026-12-10 (sahibinin gece talimatıyla: "faz 5 bitene kadar durma")
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (çalışma kopyası `sleepy-newton-1d052f`); commit
  sahibinin isteğiyle (yarın topluca sorulacak, DURUM)

## Ne yapıldı

Karar 0012'nin yolu A: Map2SLAM'in yöntemi, göz olarak Nested. Yeni model yok, indirme yok.

```mermaid
flowchart TD
    A["Yeni anahtar kare: parmak izi (Nested'in metrik kolu, kanca)"] --> B["Eski karelerle karşılaştır: en benzer 3"]
    B --> C{"30 s'den eski, bakışı 45° içinde, benzerlik ≥ 0,4?"}
    C -- evet --> D["Nested'e 2 karelik pencere: göreli poz"]
    D --> E{"Derinlik tutarlılığı, yön (pusula), dikey, kayma sınırı"}
    E -- tutuyor --> F["Kırılabilir yay (GNC-TLS)"]
    F --> G["Poz grafiğini çöz: kayma bütün yola dağılır"]
    G --> H["Alt haritaları kaydır (5a)"]
```

1. **Parmak izi** ([DONGU](../bilesenler/DONGU.md), "Ölçüm"): Nested'in metrik kolunun (ViT-L, kareleri tek tek
   işler) son katmanındaki sınıf işareti; motora kanca (`NestedEngine._catch`), ek hesap yok. Deney: bütün veri seti
   dizilerinde aranan yer ilk 1'de %72, ilk 5'te %90. Uçuşun izlerinin ortalaması çıkarılınca benzerlik ayırt edici
   oluyor (doğru aday 0,76, yanlış 0,41; çıkarılmadan 0,99 ve 0,97).
2. **Poz grafiği** ([POZ_GRAFIGI](../bilesenler/POZ_GRAFIGI.md)): anahtar kare başına SE(3), kendi Gauss-Newton
   çözücümüz (numpy; GTSAM ve scipy kurulu değil); döngüler GNC-TLS'le kırılabilir; çapalar: yükseklik (ToF, tek zemin;
   sahibinin kararı), yön (pusula; sahibinin isteği), eğim (yerçekimi; öneri).
3. **Döngü kapama** ([DONGU](../bilesenler/DONGU.md)): aday, Nested'le doğrulama (derinlik tutarlılığı, yön, dikey,
   kayma sınırı), grafik; alt haritalar kaydırılır.
4. **Ölçüm araçları:** veri testi `--dongu [--icp] [--karsilastir]` (aynı zincirin üstünde değişkeler yan yana),
   kayıttan harita (`scripts/harita.py`; döngü kapama varsayılan, `--dongusuz`, `--capasiz`, `--pusula`, `--egim`).
5. **Testler:** birim (poz grafiği 10, döngü kapama 8, alt haritalar 8, veri testi 2, kayıttan harita 1); gerçek
   Nested'le parmak izi (`test_nested.py`) ve gerileme koruması (`test_loop_nested.py`: TUM fr1 room'da döngü ATE'yi
   düşürmeli, yanlış döngü olmamalı).

## Bileşenler ve önemli işlevler

| Bileşen | Belge | Önemli işlevler |
|---|---|---|
| Poz grafiği (`kasif.graph`) | [POZ_GRAFIGI](../bilesenler/POZ_GRAFIGI.md) | `PoseGraph.optimize` (Levenberg-Marquardt, GNC-TLS), `edge_terms`, `tls_weight`, çapalar |
| Döngü kapama (`kasif.loop`) | [DONGU](../bilesenler/DONGU.md) | `Loops.add`, `_candidates`, `_verify`, `agreement_share`, `Settings` |
| Motor (`kasif.nested`) | [MOTOR](../bilesenler/MOTOR.md) | `NestedEngine._catch`: parmak izi; `Result.fingerprints` |
| Zincir (`kasif.chain`) | [ZINCIR](../bilesenler/ZINCIR.md) | `Placement.floor`: ToF zemini ölçtü (yükseklik çapası) |
| Veri testi, kayıttan harita | [VERI_TESTI](../bilesenler/VERI_TESTI.md), [HARITA](../bilesenler/HARITA.md) | `datasets.loop_score`, `loop_table`; `replay.survey(loops=...)` |

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | temiz |
| Biçim (`ruff format --check`) | temiz |
| Tip (`mypy --strict`) | temiz (38 kaynak dosya) |
| Testler (birim / entegrasyon / sistem) | 471 testin 470'i geçti |
| Kapsam | %98,00 (`kasif.graph` %96, `kasif.loop` %93, `kasif.submaps` %99; birim testleriyle) |

Günlük `data\araclar\faz5_20261210\kapi.log`.

Kalan tek test ortama bağlı yeniden başlama süresi (`test_process_restarts_after_a_crash`, eşik ≤ 10 s): 10,2 s (kurulum
8,1 s, ısınma 1,8 s). Sahibinin 2026-12-09'da kabul ettiği aşım (Faz 4'te 11,0 s); Faz 5'in kodu motor sürecinin yoluna
dokunmuyor (parmak izinin kancası yüklemede bir kez takılıyor).

## Ölçümler (25010)

### Veri setleri: yol

`veri_testi.py --zincir --olcek --dongu --harita` (bütün veri setleri, 2026-12-10; sonuç
`data\veri_testi\20261210_043752\zincir.json`, tablo aracı `data\araclar\faz5_20261210\dongu_tablo.py`).
Aynı zincirin üstünde döngüsüz ve döngülü poz grafiği; yolun konum hatası (ATE) aynı karelerde, katı hizalamayla
(ölçekli hizalamayla parantezde). "Yanlış": döngünün ölçümü gerçekten 30 cm ya da 5°'den çok ayrılıyor.

| Küme | ATE önce (cm) | ATE sonra (cm) | Döngü (atılan) | Yanlış |
|---|---|---|---|---|
| TUM (14 dizi) | 9,8 (4,8) | 8,1 (4,5) | 16 (0) | 0 |
| ETH3D (8) | 22,5 (19,6) | 11,1 (9,6) | 6 (0) | 0 |
| ICL-NUIM (4) | 10,7 (10,0) | 9,7 (8,1) | 3 (0) | 0 |
| EuRoC (6) | 45,6 (39,6) | 23,9 (16,7) | 166 (2) | 15 |

Döngü bulunan diziler:

| Dizi | ATE önce → sonra (cm) | Döngü | Yanlış | Döngünün ölçüm hatası (ortanca, cm) |
|---|---|---|---|---|
| EuRoC V1_01 | 34,4 → 16,8 | 33 | 1 | 11,7 |
| EuRoC V1_02 | 44,5 → 21,1 | 20 | 3 | 5,2 |
| EuRoC V1_03 | 35,2 → 21,6 | 43 | 0 | 8,3 |
| EuRoC V2_01 | 46,6 → 31,3 | 4 | 1 | 16,2 |
| EuRoC V2_02 | 58,7 → 26,2 | 30 | 6 | 10,5 |
| EuRoC V2_03 | 101,8 → 31,3 | 36 (2 atıldı) | 4 | 12,2 |
| ETH3D repetitive | 37,0 → 14,0 | 4 | 0 | 2,9 |
| ETH3D table_3 | 6,8 → 6,2 | 1 | 0 | 4,1 |
| ETH3D large_loop_1 | 8,1 → 8,1 | 1 | 0 | 21,5 |
| TUM fr1_room | 11,5 → 8,0 | 8 | 0 | 2,6 |
| TUM fr2_desk | 13,2 → 8,4 | 1 | 0 | 0,5 |
| TUM fr3 long_office | 15,4 → 11,8 | 6 | 0 | 15,3 |
| TUM fr1_floor | 46,9 → 45,8 | 1 | 0 | 12,8 |
| ICL traj0 / traj3 | 8,6 → 6,6 / 20,9 → 14,5 | 1 / 2 | 0 | 11,0 / 4,6 |

- **Döngüden sonra hata düşüyor** (KALITE'nin Faz 5 ölçütü): döngü bulunan her dizide ATE ya düştü ya aynı kaldı;
  EuRoC'ta yarıya indi (V2_03'te 102 cm'den 31 cm'ye).
- **Yanlış döngü:** EuRoC dışında hiç yok. EuRoC'taki 15 "yanlış", yeri doğru ama ölçümü kaba döngüler (gerçekten 30
  cm'den çok ayrılan): drone'un hızlı uçtuğu, bulanık ve geniş tabanlı karelerde Nested'in 2 karelik penceresi kaba.
  Hepsi grafikte kaldı ve yine de yolu iyileştirdi; ama haritayı yerel olarak bozabiliyor (aşağıda).
- **Döngü bulunmayan diziler:** kısa diziler (30 s'den kısa: fr1 desk, xyz, rpy, 360), karanlık ya da kopuk diziler
  (kidnap, ceiling, sofa) ve fr2 large_with_loop: gerçek konumu yolun yalnız bir kısmında var (anahtar kareler gerçek
  konumu olan karelerden seçiliyor: 49 kare, 9,6 m; dizinin tamamı ~39 m); bu kısımda döngü bulunamadı.
- **Parmak izi:** ölçüm DONGU'da ("Ölçüm"): aranan yer ilk 1'de %72, ilk 5'te %90.

### Veri setleri: harita

Alt haritalı harita döngüsüz ve döngülü; gerçek yüzeyle karşılaştırma (ölçekli oturtma), "tek" Faz 4'ün tek parça
haritası. Son kodla (alt haritaların yeniden kurulmasıyla) haritanın kötüleştiği diziler ve iki karşılaştırma dizisi
yeniden ölçüldü (`data\veri_testi\20261210_100140\zincir.json`, araç `data\araclar\faz5_20261210\alt_tablo.py`);
öbürleri tam koşudan.

| Dizi | Doğruluk (cm): tek / döngüsüz / döngülü | F | Yanlış boş | Yanlış güven (30 cm) |
|---|---|---|---|---|
| ICL traj3 | 9,0 / 9,1 / 4,4 | %36 / %36 / %59 | %8 / %8 / %3 | %1 / %1 / %0 |
| TUM fr3 long_office | 15,6 / 16,0 / 12,5 | %24 / %24 / %30 | %3 / %3 / %6 | %1 / %2 / %3 |
| TUM fr2 desk (tam koşu) | 9,0 / 9,0 / 8,4 | %37 / %37 / %40 | %9 / %8 / %7 | %0 / %0 / %0 |
| EuRoC V1_01 (tam koşu) | 31,1 / 31,0 / 26,5 | %13 / %13 / %16 | %8 / %8 / %3 | %1 / %1 / %0 |
| EuRoC V1_02 (tam koşu) | 23,0 / 22,7 / 21,5 | %16 / %16 / %20 | %6 / %5 / %2 | %0 / %0 / %0 |
| EuRoC V2_01 (tam koşu) | 55,1 / 55,2 / 31,7 | %4 / %4 / %8 | %21 / %20 / %12 | %4 / %4 / %3 |
| EuRoC V1_03 (zor) | 29,5 / 29,6 / 36,6 | %14 / %14 / %11 | %5 / %5 / %5 | %0 / %0 / %1 |
| EuRoC V2_02 | 30,4 / 30,8 / 46,2 | %12 / %11 / %8 | %7 / %6 / %6 | %1 / %2 / %2 |
| EuRoC V2_03 (zor) | 24,8 / 24,8 / 72,3 | %13 / %13 / %10 | %5 / %5 / %5 | %0 / %0 / %0 |

- Yavaş ve orta hızlı uçuşlarda döngülü harita daha iyi: ICL traj3'te F %36 → %59, EuRoC V1_01, V1_02 ve V2_01'de
  doğruluk ve F iyileşiyor, yanlış boş azalıyor (%8 → %3, %6 → %2, %21 → %12).
- **Hızlı uçuşlarda (EuRoC V1_03, V2_02, V2_03) yol düzelirken harita kötüleşiyor** (V2_03'te yol 102 → 31 cm,
  haritanın doğruluğu 25 → 72 cm). Alt haritaların yeniden kurulması bunu çözmedi (tam koşuda 70 cm). Kameraların
  yönü de suçlu değil: V2_02'de döngüyle yön hatasının ortancası 3,1°'den 1,5°'ye iniyor (karşılaştırma koşusu). Yani
  kareler hem yerce hem yönce düzeliyor, ama haritanın yüzeyleri birbirini tutmuyor. Kalan adaylar: uçuşun başında ToF
  ölçeği daha oturmamışken çekilen karelerin derinliği (döngü onları sonrakilerle üst üste getirince farklı ölçekli
  yüzeyler çakışmıyor), hızlı uçuşta bulanık karelerin derinliği. **Açık sorun; ayrı bir iş olarak önerildi.** Yanlış
  boş ve yanlış güven yine de düşük (%0–2 yanlış güven): harita kalınlaşıyor, ama boşluk yanlış "boş" görünmüyor.
- fr3 long_office'te yanlış boş %3 → %6: döngülerin ölçümü kaba (ortanca 15 cm), duvarlar yer yer kayıyor.

### ICP inceltmesi (deneme): veride kötü

Aynı koşuda döngü ölçümü ICP'yle inceltilen değişke (`--icp`):

| Dizi | ATE (cm): döngüsüz / döngülü / ICP'li | Döngünün ölçüm hatası (cm): döngülü / ICP'li | Yanlış: döngülü / ICP'li |
|---|---|---|---|
| EuRoC V1_03 | 35,2 / 22,4 / 28,5 | 8,5 / 31,0 | 0 / 13 |
| EuRoC V2_02 | 58,7 / 26,2 / 28,1 | 10,5 / 31,4 | 6 / 13 |
| EuRoC V2_03 | 101,8 / 31,3 / 37,0 | 12,2 / 33,0 | 4 / 9 |
| ICL traj3 | 20,9 / 14,5 / 15,2 | 4,6 / 11,6 | 0 / 0 |
| TUM fr3 long_office | 15,4 / 11,7 / 12,6 | 15,3 / 14,3 | 0 / 1 |

ICP, Nested'in gürültülü derinliklerini çakıştırırken yanlış yere oturuyor: ölçüm hatası 3 kat büyüyor. 31 Ekim'de iki
yarı arasını biraz azaltmıştı (12,1 → 11,2 cm), ama veri setlerinde açıkça kötü. **Önerim: kapalı kalsın, kod
kaldırılsın** (sahibinin kararı; DURUM). Yanlış yer döngüsü (ölçümü 1 m ya da 15°'den çok ayrı) hiçbir değişkede yok:
en büyük hata döngülüde 0,55 m ve 2,4°.

### Karşılaştırma: doğrulamasız ve GNC'siz (Map2SLAM'in tablosunun karşılığı)

`veri_testi.py --zincir --olcek --dongu --karsilastir` (8 dizi; `data\veri_testi\20261210_113154\zincir.json`).
ATE (cm) ve parantezde (döngü / ölçümü 30 cm ya da 5°'den çok ayrı / GNC'nin attığı):

| Dizi | Döngüsüz | Döngülü | Doğrulamasız | GNC'siz | Yön hatası (döngülü) |
|---|---|---|---|---|---|
| ETH3D repetitive (tekrarlı doku) | 36,8 | 14,0 (4/0/0) | 22,6 (3/0/1) | 14,0 (4/0/0) | 3,59 → 3,28° |
| ETH3D table_3 | 6,8 | 6,2 (1/0/0) | 6,2 (1/0/0) | 6,2 (1/0/0) | 3,22 → 2,90° |
| EuRoC V1_01 | 34,4 | 16,8 (33/1/0) | 16,9 (38/1/0) | 16,8 (33/1/0) | 5,09 → 5,28° |
| EuRoC V2_02 | 58,7 | 26,2 (30/6/0) | 25,9 (37/7/0) | 26,2 (30/6/0) | 3,11 → 1,45° |
| ICL traj3 | 20,9 | 14,5 (2/0/0) | 13,1 (3/0/0) | 14,5 (2/0/0) | 1,12 → 0,82° |
| TUM fr1 room | 11,5 | 8,0 (8/0/0) | 8,0 (8/0/0) | 8,0 (8/0/0) | 3,30 → 1,88° |
| TUM fr2 desk | 13,2 | 8,4 (1/0/0) | 8,4 (1/0/0) | 8,4 (1/0/0) | 1,19 → 0,42° |
| TUM fr3 long_office | 15,4 | 11,8 (6/0/0) | 12,0 (8/0/0) | 11,8 (6/0/0) | 1,12 → 1,10° |

- **Doğrulama tekrarlı dokuda şart:** ETH3D repetitive'de doğrulamasız döngü kapama 14,0 cm yerine 22,6 cm. Öbür
  dizilerde aynı düzeyde: parmak izi, yaş ve bakış süzgeci bu dizilerde yanlış yer önermiyor; doğrulamasız değişke
  daha çok ve daha kaba döngü kabul ediyor.
- **GNC'siz aynı:** doğrulamadan geçen döngüler arasında atılacak aykırı kalmıyor. GNC'nin işi bilerek yanlış döngü
  testlerinde görülüyor (poz grafiği ve döngü kapama testleri: GNC'siz yol bükülüyor).
- Map2SLAM'in tablosundaki büyük fark (KITTI'de doğrulamasız 72 m) dış mekânda birbirine benzeyen çok yerden geliyor;
  iç mekân veri setlerinde yanlış yer adayı az. Kendi uçuşlarımızda (31 Ekim) derinlik denetimi adayların yarısını
  eledi (12 kabul, 12 derinlik).

### Kendi uçuşlarımız

Gizlilik: yalnız sayılar; haritalar depo dışında (`data\analiz\harita\faz5_20261210\`). Araç
`data\araclar\faz5_20261210\ucus_dongu.py`: zincir bir kez çalışır, değişkeler aynı zincirin üstünde.

**31 Ekim oda uçuşu, kayıttan kip** (108 anahtar kare, 98'i haritada). Çift duvarın ölçüsü: uçuşun iki yarısının
haritaları arasındaki uzaklık (çakışan yerde ortanca; ICP'yle çakıştırınca kalan ~7 cm, Nested'in derinlik gürültüsü).
Zemin: doğrultulmuş haritanın yatay yüzeylerinin yükseklik dağılımı (%10–%90 aralığı; eşya dahil). Bu kayıtta yerde
bilerek bırakılmış eşyalar var (sahibinin bilgisi, 2026-12-10): zeminin düzlüğü ölçülemez; aynı eşyalar her değişkede
olduğu için değişkeler arasındaki fark yalnız karelerin zeminlerinin birbirini ne kadar tuttuğunu gösterebilir (kanıt
değil, ipucu).

| Değişke | Döngü | İki yarı arası (cm) | Yarılar arası dönme | Zeminin düzeyi (m) | Zeminin kalınlığı (cm) |
|---|---|---|---|---|---|
| Döngüsüz, çapasız (Faz 4'ün hâli) | 0 | 16,5 | 4,25° | −1,42 | 20,8 |
| Döngülü (Faz 5'in varsayılanı: yükseklik çapası) | 12 | 12,1 | 3,3° | −1,33 | 23,8 |
| Döngülü, çapasız | 12 | 12,3 | 4,1° | — | — |
| Döngülü, ICP inceltmeli (deneme) | 8 (+3 atıldı) | 11,2 | 2,8° | — | — |
| Döngülü + pusula | 12 | 11,9 | 2,9° | — | — |
| Döngülü + eğim | 12 | 12,6 | 2,4° | −1,42 | 30,8 |
| Döngülü + pusula + eğim | 12 | 12,2 | 1,7° | −1,42 | 30,3 |

- Döngü kapama çift duvarı azaltıyor: iki yarı arası 16,5 → 12,1 cm. ICP'nin gösterdiği düzeltilebilir payın (16,5 −
  7 = 9,5 cm) yarısı gitti. Kalanın nedeni döngü ölçümünün kabalığı (Nested'in 2 karelik penceresi; veri setlerinde
  ortanca 3–16 cm).
- Yükseklik çapası zemini ToF'un düzeyine oturtuyor (Nested tek başına ~9 cm aşağıda çiziyor; Faz 4'teki bulgu).
- Eğim çapası (öneri) yarılar arası dönmeyi azaltıyor (3,3° → 2,4°), ama zeminin tepe noktası yayılıyor (±5 cm
  içindeki pay %44 → %28). Eşyalar iki haritada da aynı olduğu için bu fark karelerin zeminlerinin birbirini daha az
  tutmasından gelebilir (ör. gimbalin bildirdiği eğim kameranın gerçek eğiminden sabit bir miktar sapıyorsa çapa her
  kareyi o kadar eğer, farklı yönlere bakan karelerin zeminleri farklı yönlere yatar); kanıtlanmadı. Yön çapası (pusula)
  küçük bir iyileşme. Karar: göz denetimine göre (DURUM).
- **Canlı kipte de aynı** (101 anahtar kare): iki yarı arası 13,2 → 11,2 cm (pusulayla 10,9), yarılar arası dönme
  4,4° → 2,7° (pusula ve eğimle 1,6°); zeminin kalınlığı 25,8 → 23,2 cm (eğim çapasıyla 31,3).
- Bu ölçümlerin hepsi tek uçuştan; sahibinin göz denetimi belirleyici olacak.

**D uçuşu** (dış mekân, başa dönüş rotası, 36 m; kayıttan kip): 5°'lik yön sınırında döngü kurulamadı. Uçuşun sonu
başlangıcı yüksek benzerlikle tanıdı (0,84–0,87), derinlikler tuttu (%60–68), istenen düzeltme ~2 m (zincirin bilinen
başa dönüş hatası kadar); ama yön denetiminde elendi: Nested'in göreli dönüşü gimbalinkinden 8,5–9,3° farklı (sınır 5°).
Başa dönüş hatası değişmedi: yatayda 1,87 m (tahta 1,8 cm diyor). Yön sınırı 10° olunca (deneme, `Settings.turn_deg`;
`data\analiz\harita\faz5_20261210\20261204_165344_682_kayit_dongu_yon.json`) en iyi aday (benzerlik 0,87, derinlik %68
tutarlı, fark 9,2°) kabul edildi: tek döngü zinciri 2,3 m kaydırdı, **başa dönüş hatası yatayda 1,87 m'den 0,60 m'ye**
indi (dikeyde −9 → +9 cm; tahta +26 cm). Eğim çapası da açıkken 0,60 m, dikeyde +19 cm; zeminin eğimi 2,1° → 0,5°.
Pusula çapası (aynı koşu, `data\analiz\harita\faz5_20261210\20261204_165344_682_kayit_dongu_pusula.json`): döngüsüz başa
dönüşü değiştirmiyor (1,87 m), döngüyle hafif kötüleştiriyor (0,60 → 0,70 m): pusula ile görüntü bu uçuşta ~9°
anlaşamıyor, çapa ile döngü birbirini çekiştiriyor. Yön denetimi bağımsız bir bekçi: 10°'de gevşer, ama yanlış eşleşen
yerler çoğunlukla onlarca derece ayrışır; veri setlerinde (kusursuz gimbal) doğru döngülerin yön farkı en çok 2,4°.

### Çapalar

| Çapa | Karar | Ölçüm |
|---|---|---|
| Yükseklik (ToF, tek zemin) | Açık (sahibinin kararı, 2026-12-09) | 31 Ekim: zeminin düzeyi ToF'unkine oturuyor (70 ölçüm); Faz 4'teki parça başına basamak (7–11 cm) yok. Kalınlık değişmiyor. |
| Yön (pusula) | Kapalı (sahibinin isteğiyle denendi) | 31 Ekim: yarılar arası dönme 3,3 → 2,9°; küçük iyileşme. D: döngüsüz etkisiz, döngüyle başa dönüş 0,60 → 0,70 m (kötü). |
| Eğim (yerçekimi) | Kapalı (öneri; göz denetimine göre) | 31 Ekim: dönme 3,3 → 2,4°; zeminin tepe noktası yayılıyor (%44 → %28). D: dış zeminin eğimi 2,1 → 0,5°, dikey başa dönüş tahtaya yakın (+9 → +19 cm; tahta +26). |


## Sahibin kararını bekleyenler

Sahibinin gece talimatıyla yarın topluca sorulacak (DURUM, "Yarın sahibine sorulacaklar"):

1. **Commit:** yapıldı (sahibinin isteği, 2026-12-10 öğle). Sahibinin bilgisi: 31 Ekim'de yerde bilerek bırakılmış
   eşyalar var; zeminin düzlüğü bu kayıtta ölçü değil (yukarıdaki zemin yorumları buna göre düzeltildi).
2. **Eğim çapası** (öneri): ölçüler iki yönlü (dönme azalıyor, D'de zemin düzleşiyor; 31 Ekim'de zeminin tepe noktası
   yayılıyor). Önerim: göz denetiminde döngülü ve döngülü+eğim haritalarını karşılaştır; zeminde ve masada çift yüzey
   görmüyorsan açılsın.
3. **Yön çapası** (pusula): 31 Ekim'de küçük iyileşme, D'de döngüyle çekişip kötüleştiriyor. Önerim: kapalı kalsın.
4. **ICP inceltmesi** (deneme): veri setlerinde döngünün ölçüm hatası 3 kat büyüyor, ATE kötüleşiyor. Önerim:
   kapalı kalsın, kod kaldırılsın.
5. **Döngünün yön sınırı** (5°): D'de doğru görünen döngüler 8,5–9,3°'de elendi; 10°'de tek döngü başa dönüş
   hatasını 1,87 m'den 0,60 m'ye indirdi. Önerim: 10° olsun (dışarıda pusula ile Nested'in göreli dönüşü birkaç derece
   ayrışıyor).
9. **Hızlı uçuşta haritanın bozulması** (açık sorun): ayrı bir iş olarak incelensin mi (ToF ölçeğinin uçuş başındaki
   karelere etkisi, bulanık karelerin derinliği)?
6. **KALITE'nin Faz 5 eşikleri** (öneri, KALITE "Eşiklere notlar"): gerileme koruması (döngülü ATE döngüsüzden en çok 1
   cm kötü), ATE ortancası (TUM ≤ 10, ICL ≤ 12, ETH3D ≤ 15, EuRoC ≤ 30 cm), yanlış yer döngüsü 0.
7. **31 Ekim'in döngülü haritasına göz denetimi** (çift duvar azaldı mı?).
8. **D uçuşu:** başa dönüş, başlangıcı aynı yönden görerek inen bir rotayla yeniden uçulabilir (uçuş kararı sahibinin).

## Plandan sapmalar

- **Çözücü kendimiz** (GTSAM yerine): kurulu değil, Windows'ta derleme ister. Open3D'nin poz grafiği çapaları
  desteklemiyor. Kendi çözücümüz ~300 satır, Jakobyenleri sayısal türevle sınanıyor.
- **SE(3), Sim(3) değil:** Nested'in ölçeği metrik ve pencere pencere bağımsız; ölçek hatası birikmiyor
  ([POZ_GRAFIGI](../bilesenler/POZ_GRAFIGI.md)).
- **Parmak izi eğitimsiz** (sınıf işareti, ortalaması çıkarılmış): PLAN'daki GeM ya da VLAD yerine; deneyde sınıf
  işareti ve GeM aynı düzeyde, sınıf işaretinin benzerliği daha ayırt edici.
- **En küçük paralaks denetimi eklenmedi** (karar 0012'de öneri): yön (pusula) ve kayma sınırı yanlış döngüyü
  yakaladı; aynı yerden çekilmiş doğru döngüleri atmak istemedik.
- **ICP inceltmesi eklendi, deneme olarak kapalı:** Nested'in döngü ölçümü geniş tabanda kaba; komşu karelerin
  derinlikleri ICP'yle oturtulunca ölçüm incelebiliyor, ama ICP düz yüzeyde kayabiliyor (test). Yüzey yönlerinin
  yayılımına bakan bir denetimle sınırlandı; varsayılanı veriyle sahibi seçecek.
- **Alt haritaların yeniden kurulması eklendi:** büyük kaymanın düzeltmesi parçanın içinde katı değilse parça saklanan
  karelerinden yeniden işleniyor (EuRoC V2_03'te katı kaydırma haritayı bozuyordu).
- **Uydu görüntüsüyle döngü kapama** (PLAN: "Faz 5'te konuşulur"): iç mekânda anlamsız; dış uçuşlar ve GRNS "Sonra"da.

## Bilinen sınırlar ve açık konular

- Doğrulama zincirle aynı motoru kullanıyor; canlıda ayrı iş parçacığı ve sıklık sınırı Faz 6'da.
- Veri setlerinde gimbal kusursuz: yön denetimi orada güçlü; kendi uçuşlarımızda pusula iç mekânda sapabilir.
- Poz grafiği yoğun çözülüyor: binlerce anahtar karede yavaş (Faz 6'da seyrek ya da bölgesel).
- Döngünün ölçümü kaba (Nested'in 2 karelik penceresi; veri setlerinde ortanca 3–16 cm): çift duvar azalıyor ama
  silinmiyor. Çareler: ICP inceltmesi (deneme), 3–4 karelik doğrulama penceresi (aday ve yeni karenin komşularıyla).
- Alt haritaların yeniden kurulması büyük düzeltmede birçok parçayı yeniden işliyor (EuRoC'ta döngü başına saniyeler):
  canlıda ayrı iş parçacığında (Faz 6).
- D uçuşunda (dış mekân) yön denetimi doğru görünen döngüleri eledi (8,5–9,3° > 5°): pusula ile Nested'in göreli dönüşü
  dışarıda birkaç derece ayrışıyor; sınır veriyle ayarlanacak.

## Sonraki faz

Faz 6: sistem ve uçuş.
