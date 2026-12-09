# Harita, 4a: tek parça TSDF (`kasif.mapping`, `kasif.replay`)

## Ne için

Zincir her anahtar karenin yerini, Nested derinliğini verir. Harita ikisini birleştirip odanın üç boyutlu şeklini
çıkarır: drone'un nereye uçabileceğini (Faz 4b–4c, ESDF) ve döngü kapamanın neyi kaydıracağını (Faz 5) o belirler
(karar 0005). 4a'da harita tek parçadır; alt haritalar 5a'da.

Benzetme: uzay küçük küplere bölünür (4 cm). Her küp "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı" diye
bir sayı tutar. Her kare derinliğiyle oy verir: kameradan bakınca yüzeyin önündeki küpler artı, arkasındakiler eksi oy
alır. Birçok karenin oyu ortalanınca Nested'in tek tek ölçümlerindeki gürültü süzülür. Yüzey, sayının artıdan eksiye
döndüğü yerdir.

```mermaid
flowchart LR
    secici["Kare seçici"] --> zincir["Zincir: yer + derinlik (ToF'la ölçek)"]
    zincir --> harita["Harita: her şüphesiz kare TSDF'e işlenir"]
    harita --> ag["Yüzey: üçgen ağı (PLY)"]
    harita --> olcu["Doğruluk: gerçek yüzeyle karşılaştırma (veri setleri)"]
    ag --> goz["Göz denetimi: sahibi döndürerek bakar (kendi kayıtlarımız)"]
```

## Girdi ve çıktı

- **Girdi:** zincirin yerleştirdiği kareler (`chain.Placement`): ilk parçanın koordinatındaki yer (`joined`, 4 × 4,
  kameradan haritaya, m), penceredeki derinlik (m, Nested'in işlediği boyda, ~504 × 280), kamera (3 × 3); istenirse
  karenin rengi.
- **Çıktı:** TSDF (bloklu, işlemcide); yüzey (`Map.mesh`: üçgen ağı; `Map.points`: ağın köşeleri, (N, 3), m).
- **Kayıttan harita** (`scripts/harita.py <kayıt> [--kip canli|kayit] [--tofsuz] [--goster]`):
  `data\analiz\harita\<kayıt>_<kip>.ply` (renkli ağ, yerçekimine göre doğrultulmuş: x doğu, y kuzey, z yukarı;
  başlangıç ilk kameranın yeri) ve `.json` (anahtar kare, zayıf kare, hükümler, seçicinin retleri, ölçek, haritaya giren
  kare). Kendi kayıtlarımızın haritası depoya ve belgelere girmez (gizlilik). `--ac <dosya>` yazılmış haritayı gösterir:
  sol tuşla döndürülür, Ctrl ya da orta tuşla kaydırılır, tekerlekle yaklaşılır.
- **Veri testi** (`scripts/veri_testi.py --zincir --harita [--olcek]`; `--harita --boy 1 3 6`): ölçüler
  `zincir.json` ve `harita.json`'da, ağlar aynı klasörde (veri setlerinin haritası; gizlilik kuralı kendi kayıtlarımız
  için).

## Nasıl çalışır

1. **Haritaya işleme** (`Map.integrate`): derinliğin geçerli (0'dan büyük, 6 m'den yakın) pikselleri kameranın yerinden
   haritaya izdüşer. Bloklar (8 × 8 × 8 küp) yalnız yüzeyin çevresinde açılır; kesme payı yüzeyin iki yanında 4 küp
   (16 cm). Kütüphane Open3D'nin VoxelBlockGrid'i, işlemcide (karar 0013): kare başına ~2 ms, ekran kartı Nested'e kalır.
2. **Zincirden harita** (`Map.add`): şüpheli kare girmez (karar 0011: yeri yanlış olabilir; yanlış duvar çizer).
   Köprüsüz parçanın karesi yerini bilmediği için girmez. Parçanın ilk karesinin penceresi yok; derinliği, çapa olarak
   girdiği ilk pencereden alınır. Zayıf kare girer; işaretlenmesi (sarı alanlar) 4b'de.
3. **Yüzey** (`Map.mesh`): küplerin kenarlarında işaretin döndüğü yerlerden üçgen ağı (marching cubes). En az bir karenin
   gördüğü küpler (`MIN_SEEN`; 2 ile karşılaştırma ölçümde).
4. **Doğrultma** (`replay.survey`): zincirin koordinatı ilk karenin kamerasıdır, eğik olabilir. Haritaya giren karelerin
   zincirdeki yönleri gimbalin yönlerine oturtulur (`evaluation.align_rotations`); harita z'si yukarı bakacak şekilde
   döndürülür. Zemin yatay görünür.

Seçilmeyen yollar: doluluk haritası (karar 0005'in geri dönüş yolu); her pencerenin derinliğini birçok kez işlemek (her
anahtar kare bir kez oy verir; aynı görüntünün tekrarı oyu şişirir).

## Doğruluk nasıl ölçülür

Haritanın yüzeyi gerçeğinkiyle iki yönde karşılaştırılır (`mapping.compare`; yeniden kurma yazınındaki olağan ölçüler):

- **Doğruluk:** haritanın noktalarının gerçek yüzeye ortalama uzaklığı. Yanlış duvar, çift duvar bunu büyütür.
  **Kesinlik:** 5 cm'den yakın olanların payı.
- **Tamlık:** gerçek yüzeyin noktalarının haritaya ortalama uzaklığı. Haritada eksik kalan yer bunu büyütür.
  **Tamlık oranı:** 5 cm'den yakın olanların payı.
- **F:** kesinlik ile tamlık oranının harmonik ortalaması.

Gerçek yüzey (`datasets.reference`): aynı anahtar karelerin gerçek derinliği gerçek yerleriyle 2 cm'lik haritaya
işlenir; yalnız kameraların gördüğü yeri içerir.

- TUM: Kinect'in derinliği (gürültülü, 4–5 m'ye kadar; siyah ve parlak yüzeylerde boşluk).
- ICL-NUIM: bilgisayarla çizilmiş odanın kusursuz derinliği ([VERI_TESTI](VERI_TESTI.md)).
- EuRoC: odanın lazer taraması (3,2 milyon nokta); her anahtar karede taramanın kameradan görünen derinliği çıkarılır
  (`mapping.scan_depth`: her piksele düşen en yakın nokta; kare 4 kat küçültülür ki piksele birkaç nokta düşsün).

Harita gerçeğe, haritaya giren karelerin yolu üzerinden oturtulur: **katı** (`map_se3`; Nested'in ölçek hatası da hataya
girer: drone'un eline geçen harita) ve **ölçekli** (`map_sim3`; yalnız şekil).

**Pencere boyu deneyi** (`datasets.window_maps`; sahibinin sorusu: "pencere 3 kare yerine 6 olunca harita daha ayrıntılı
mı?"): tek değişken. Yerler gerçek; her anahtar karenin derinliği kendisiyle biten 1, 3 ya da 6 karelik pencereden.
Nested'in genel ölçek hatası (canlıda ToF'un düzelttiği) her boyda ayrı, gerçek derinlikle giderilir; pencereden pencereye
ölçek oynaması kalır. "n0" gerçek derinlikle kurulan haritadır: ulaşılabilecek en iyisi (küpün boyunun sınırı).

## Önemli işlevler

- `mapping.Map.integrate(depth, intrinsics, pose, image=None)`: bir kareyi işler.
- `mapping.Map.add(placement, image=None)`: zincirin karesini kuralına göre işler; işlendiyse True.
- `mapping.Map.mesh(seen)`, `Map.points(seen)`: yüzey.
- `mapping.compare(points, reference)`: doğruluk ölçüleri.
- `mapping.scan_depth(points, intrinsics, pose, size)`: nokta bulutunun kameradan görünen derinliği.
- `replay.survey(rec, engine, limits, camera, ...)`: kayıt → seçici → zincir (ToF'la ölçek) → harita.
- `datasets.reference`, `datasets.map_scores`, `datasets.window_maps`: veri setlerinde ölçüm.

## Ayarlar

Kodda sabit (`kasif.mapping`); başlangıç değerleri, ölçümle iyileştirilir:

| Sabit | Değer | Anlamı |
|---|---|---|
| `VOXEL_M` | 4 cm | küpün kenarı |
| `TRUNCATION_VOXELS` | 4 | kesme payı, küp (16 cm) |
| `MAX_DEPTH_M` | 6 m | bundan uzak derinlik girmez (Nested'in derinliği uzakta kaba) |
| `MIN_SEEN` | 1 | yüzeyde küpü en az bu kadar kare görmüş olmalı |
| `NEAR_M` | 5 cm | karşılaştırmada "yakın" sayılan uzaklık |

## Hata durumları

- Derinliğin hiç geçerli pikseli yoksa kare işlenmez (Open3D hata verirdi).
- Boş haritadan ağ istenirse boş ağ döner.
- Gerçek derinliği olmayan veri seti dizisinde (ETH3D'nin tek kameralısı) yalnız haritanın büyüklüğü yazılır.

## Testler

Birim:

- `test_mapping.py`: kusursuz derinlikle yüzey odanın duvarlarında (ortalama hata < 2 mm, en çok < 1 cm); tek karenin
  gördüğü yer `seen=2`'de çıkmaz; uzak, sıfır ve nan derinlik girmez; zincirden harita (ilk kare çapa olduğu pencereden
  girer, şüpheli ve köprüsüz kare girmez); karşılaştırma ölçüleri (aynı yüzey, 10 cm kaymış yüzey, yarım yüzey);
  nokta bulutundan derinlik (öndeki nokta kazanır).
- `test_replay.py`: yapay kayıt (dokulu kareler, dönen gimbal) gerçek seçiciden (canlı ve kayıttan kipi), zincirden ve
  haritadan geçer; doğrultulmuş haritada zemin kameranın 1,5 m altında (±2 cm).
- `test_datasets.py`: zincirden harita ve gerçek yüzeyle karşılaştırma; pencere haritası (her boyda aynı kareler;
  gerçek derinlik motorunkiyle aynıyken ölçek 1, hata < 1 cm).

Veri testi: TUM (14 dizi), EuRoC (6), ICL-NUIM (4); sonuç aşağıda, "Ölçüm".

## 25010

- İşlevsel doğruluk: haritanın doğruluğu ve tamlığı ([KALITE](../KALITE.md)).
- Performans verimliliği: kare başına süre (~2 ms, işlemcide); bellek (blok başına ~10 KB).

## Ölçüm

2026-12-08/09; sonuçlar `data\veri_testi\20261209_000007` (EuRoC ToF'lu, ICL-NUIM, TUM), `…_003526` (TUM'un 5
dizisi: gerçek derinliği eksik kare atlanınca), `…_015039` (EuRoC ToF'suz), `…_003855` (pencere boyu); ağlar aynı
klasörlerde. Özet betiği `data\araclar\olcek_20261208\ozet.py`.

**Zincirden harita, gerçeğe ölçekli oturtularak** (ağdan ortanca uzaklıklar; F: kesinlik ile tamlık oranının harmonik
ortalaması, eşik 5, 10, 20 cm; dizilerin ortancası):

| Veri seti | Yolun hatası (ATE) | Doğruluk | Tamlık | F 5 cm | F 10 cm | F 20 cm |
|---|---|---|---|---|---|---|
| TUM (9 dizi) | 11,5 cm | 9,1 cm | 8,9 cm | %33 | %58 | %78 |
| ICL-NUIM (4) | 11,8 cm | 10,3 cm | 8,1 cm | %30 | %52 | %77 |
| EuRoC (6, ToF'la ölçek) | 45,5 cm | 30,5 cm | 10,5 cm | %14 | %27 | %48 |

- Haritanın hatası yolun hatasını izliyor: zincirin kayması haritayı en çok bozan şey. EuRoC'ta duvarlar çift çizgili
  (aynı duvar biraz kaymış olarak birkaç kez); fr2_large_with_loop'ta büyük döngü kapanmadığı için harita ~2 m kayıyor.
  Döngü kapama (Faz 5) bunun içindir.
- En iyi: fr1_xyz, fr1_desk2, fr3_nostructure_texture_far (10 cm içinde %77–86). Zor durumlar: dokusuz duvar
  (fr3_nostructure_notexture_far, F 0), yürüyen insanlar (fr3_walking_xyz: hareket eden şey haritaya iz bırakır),
  yalnız dönme (fr1_rpy), yere bakan el kamerası (fr1_floor: zincirin ölçeği 0,64).
- **ToF'la ölçeğin haritaya etkisi** (EuRoC, katı oturtma): tamlık 18–39 cm'den 10–17 cm'ye indi; altı dizinin
  dördünde F 5 cm yükseldi (%10–14 → %14–22); zor dizi V2_03'te düştü (%13 → %9).

**Pencere boyu** (tek değişken; yerler gerçek, ölçek gerçek derinlikle; 11 dizi: EuRoC 2, ICL-NUIM 4, TUM 5):

| Derinlik | Doğruluk | Tamlık | F 5 cm |
|---|---|---|---|
| 1 kare | 17,8 cm | 10,9 cm | %34 |
| 3 kare (canlı katman) | 11,5 cm | 11,2 cm | %37 |
| 6 kare | 11,0 cm | 10,6 cm | %41 |
| gerçek derinlik (en iyisi) | 1,1 cm | 2,1 cm | %95 |

- Sahibinin sorusunun cevabı: 6 kare daha ayrıntılı, ama az. Tek kareden 3 kareye büyük kazanç (doğruluk 17,8 →
  11,5 cm); 3'ten 6'ya küçük (F %37 → %41). Bilgisayar çizimi odada (ICL-NUIM) kazanç büyük (F %48 → %63, %57 →
  %79), gerçek kamerada küçük (TUM +1–4 puan; EuRoC'ta biri iyi biri kötü).
- "Gerçek derinlik" satırı ölçüm yolunun sağlam olduğunu gösteriyor: gerçek derinlikle kurulan harita gerçek yüzeye
  1 cm içinde.
- Yerler gerçekken bile Nested'in derinliğiyle harita ~11 cm hatalı: derinliğin kendi hatası (pencereden pencereye
  %9–14 oynayan ölçek dahil) de büyük bir pay.

**Kendi uçuşlarımız** (gizlilik: yalnız sayılar; haritalar `data\analiz\harita\`): 31 Ekim oda uçuşunda kayıttan kip
108, canlı kip 101 anahtar kare (seçici canlıda 112 kareyi hızlı dönüş yüzünden reddetti); ikisi de 2 parça. Harita
yerçekimine göre doğrultulunca zemin yatay, ilk kameranın 1,41–1,47 m altında; haritanın boyu 6,6–7,0 × 8,7–8,9 m,
yüksekliği 3,3 m. Göz denetimi sahibinde (DURUM, "Sahibin açık işleri").

## Bilinen sınırlar

- Tek parça: döngü kapama gelene kadar kayma haritaya olduğu gibi girer (çift duvar). Alt haritalar 5a'da.
- Boş ve bilinmeyen alan (4b) yok: Open3D bloğu yalnız yüzeyin yakınında açar.
- Zayıf karenin işareti (sarı alan) yok: 4b'de.
- Yükseklik çapası zincirde ([OLCEK](OLCEK.md)); haritanın zemini ayrıca z = 0'a oturtulmuyor (doğrultulmuş haritada
  başlangıç ilk kameranın yeri).
