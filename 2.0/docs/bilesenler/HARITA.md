# Harita, Faz 4: TSDF, boş ve bilinmeyen alan, engel mesafesi (`kasif.mapping`, `kasif.replay`)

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
   (16 cm). Kütüphane Open3D'nin VoxelBlockGrid'i, işlemcide (karar 0013): kare başına yalnız yüzeyle ~2 ms, boşlukla
   (4b) ~50 ms; ekran kartı Nested'e kalır.
2. **Zincirden harita** (`Map.add`): şüpheli kare girmez (karar 0011: yeri yanlış olabilir; yanlış duvar çizer).
   Köprüsüz parçanın karesi yerini bilmediği için girmez. Parçanın ilk karesinin penceresi yok; derinliği, çapa olarak
   girdiği ilk pencereden alınır. Zayıf kare girer; işaretlenmesi (sarı alanlar) 4b'de. Köprü karesi (kayıttan
   kipte hızlı dönüşte çekilmiş kare; [ZINCIR](ZINCIR.md), "Köprü karesi") çizilmez: `Map.add(..., draw=False)`;
   penceresinde bekleyen parçanın ilk karesi yine çizilir (sahibinin kararı, 2026-12-10).
3. **Yüzey** (`Map.mesh`): küplerin kenarlarında işaretin döndüğü yerlerden üçgen ağı (marching cubes). En az bir karenin
   gördüğü küpler (`MIN_SEEN`; 2 ile karşılaştırma ölçümde).
4. **Doğrultma** (`replay.survey`): zincirin koordinatı ilk karenin kamerasıdır, eğik olabilir. Haritaya giren karelerin
   zincirdeki yönleri gimbalin yönlerine oturtulur (`evaluation.align_rotations`); harita z'si yukarı bakacak şekilde
   döndürülür. Zemin yatay görünür.

Seçilmeyen yollar: doluluk haritası (karar 0005'in geri dönüş yolu); her pencerenin derinliğini birçok kez işlemek (her
anahtar kare bir kez oy verir; aynı görüntünün tekrarı oyu şişirir).

## Boş ve bilinmeyen alan (4b)

Benzetme: el feneriyle karanlık bir odaya bakmak. Işığın değdiği yere kadar boş, değdiği yer duvar, ışığın hiç gitmediği
yer bilinmiyor. Harita yalnız duvarları değil, bu üç durumu da tutar (karar 0005):

- **Işın boyunca bloklar** (`Map.integrate`): her 8 pikselden bir ışın boyunca, kameradan yüzeye kadar 32 cm'de bir nokta
  alınır; bu noktaların blokları da açılır. Open3D'nin işlemesi o bloklardaki küplere de oy verir: yüzeyin kesme
  payından daha önündeki küp "tam önde" (TSDF +1) oyu alır. 6 m'de iki ışın arası ~13 cm, blok 32 cm: boşluk delikli
  kalmaz.
- **Durum** (`Map.state`): hiç oy almamış küp **bilinmiyor**; TSDF'i 0,99'dan büyük küp **boş** (yüzeyden en az kesme
  payı kadar önde görüldü); öteki **dolu** (yüzeyin dibinde, kesme payı içinde ya da arkasında). Yüzeyin önündeki 16
  cm'lik bant da dolu sayılır: temkinli.
- Uçuş için bilinmeyen boş sayılmaz (4c'de kıyı).
- **Sarı alan** (`Map.weak_points`): yalnız zayıf karelerin (kare seçici, karar 0011) gördüğü yüzey. Zayıf kareler ayrıca
  saklanır; sorulunca ayrı bir haritaya işlenir; ana haritadaki küpün bütün oyları zayıf karelerden geliyorsa yüzey
  noktası sarıdır. Kayıttan harita aracı sarı noktaları `<kayıt>_<kip>_sari.ply`'ye yazar: drone orayı yeniden çekmeli.

## Engel mesafesi ve güvenlik sorgusu (4c)

Benzetme: sıcaklık haritası gibi; duvara yaklaştıkça sayı küçülür. Drone uçarken "çevremde r kadar boşluk var mı" diye
buna sorar (karar 0005'in ESDF'i).

- **Engel** (`Map.obstacles`): dolu küpler ve bilinen bölgenin kıyısı. Kıyı, altı komşusundan biri bilinmeyen olan boş
  küptür: arkası görülmedi, orada engel olabilir. Güvenlik için kıyı engel sayılır.
- **Uzaklık** (`Map.clearance`): boş bir noktanın en yakın engele uzaklığı (en yakın nokta araması, Open3D'nin
  KD-ağacı). Dolu ya da bilinmeyen noktada 0.
- **Güvenlik sorgusu** (`Map.safe(konum, r)`): nokta boş ve en yakın engel en az r uzakta mı.
- Seçilmeyen yol: bütün harita için önceden ESDF ızgarası (Voxblox gibi). Bugün sorgu anında, yalnız istenen noktalar
  için hesaplanıyor. Faz 6'da da ızgara gerekmedi: alt haritalı haritanın sorguları önbellekli
  ([ALT_HARITA](ALT_HARITA.md), "Sorguların önbelleği").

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

**Boş alan ve engel mesafesi** (`space_*`, `clear_*`; `datasets.truth_map`, `mapping.compare_space`,
`mapping.compare_clearance`): gerçek derinlikle, haritanın küpüyle (4 cm) bir gerçek harita daha kurulur; onun durumu
bilinen küplerinin merkezleri haritaya çevrilip sorulur. Yüzeyin 8–16 cm önü iki ölçüye de girmez (`SOLID_TSDF`,
2026-12-19): TSDF orayı kalın yüzey bandıyla "dolu" sayar ama orada cisim yok; uçuş haritasının bandı 8 cm'ye inince
([DOLULUK](DOLULUK.md)) doğru "boş" cevabı hata sayılıyordu.

- **Yanlış boş:** gerçekte dolu küplerin haritada boş görünen payı. Drone'u çarptıracak hata; en önemli ölçü.
- **Boşun kesinliği:** haritanın boş dediklerinin gerçekte boş olanı. **Boşun tamlığı:** gerçek boşun haritada da boş
  görünen payı. **Bilinmeyen:** gerçeği bilinen küplerin haritada bilinmeyen payı.
- **Engel mesafesi:** gerçek boş küplerde iki haritanın uzaklığı; ikisinin de boş dediği yerde hatanın ortancası. Burada
  engel yalnız dolu küplerdir: kıyı iki haritanın gördüğü alanın farkını ölçerdi (Kinect'in derinliğindeki delikler).
- **Yanlış güven (r):** harita "en yakın engel en az r" derken gerçekte r − 10 cm'den yakın olanların payı.
  **Güvenli boşluğun tamlığı (r):** gerçekte en az r uzak noktaların haritada da öyle görünen payı. r = 30 ve 50 cm.

**Pencere boyu deneyi** (`datasets.window_maps`; sahibinin sorusu: "pencere 3 kare yerine 6 olunca harita daha ayrıntılı
mı?"): tek değişken. Yerler gerçek; her anahtar karenin derinliği kendisiyle biten 1, 3 ya da 6 karelik pencereden.
Nested'in genel ölçek hatası (canlıda ToF'un düzelttiği) her boyda ayrı, gerçek derinlikle giderilir; pencereden pencereye
ölçek oynaması kalır. "n0" gerçek derinlikle kurulan haritadır: ulaşılabilecek en iyisi (küpün boyunun sınırı).

## Önemli işlevler

- `mapping.Map.integrate(depth, intrinsics, pose, image=None)`: bir kareyi işler.
- `mapping.Map.add(placement, image=None, weak=False, draw=True)`: zincirin karesini kuralına göre işler;
  işlendiyse True. `draw=False`: kare çizilmez (köprü karesi), penceresinde bekleyen ilk kare çizilir.
- `mapping.Map.mesh(seen)`, `Map.points(seen)`: yüzey.
- `mapping.compare(points, reference)`: doğruluk ölçüleri.
- `mapping.scan_depth(points, intrinsics, pose, size)`: nokta bulutunun kameradan görünen derinliği.
- `mapping.Map.state(points)`: küplerin durumu (bilinmiyor, boş, dolu).
- `mapping.Map.weak_points()`: sarı alan.
- `mapping.Map.obstacles(shore)`, `Map.clearance(points, shore)`, `Map.safe(position, radius)`: engel mesafesi ve
  güvenlik sorgusu. Uzaklığın hesabı `mapping.clearance(space, ...)`: tek parça harita da alt haritalı harita da
  (`mapping.Space`) kullanır.
- `mapping.Map.edges()`: kıyının adayları (bilinmeyen komşusu olan boş küpler, komşusuyla); alt haritalı harita
  komşunun öbür parçalardaki durumuna bakar ([ALT_HARITA](ALT_HARITA.md), Faz 5a).
- `mapping.compare_space`, `mapping.compare_clearance`: boş alanın ve engel mesafesinin gerçeğe göre ölçüsü.
- `replay.survey(rec, engine, limits, camera, ..., loops)`: kayıt → seçici → zincir (ToF'la ölçek) → harita.
  Faz 5'ten beri (loops verilince; `scripts/harita.py`'de varsayılan) poz grafiği, döngü kapama ve alt haritalı
  harita ([DONGU](DONGU.md), [ALT_HARITA](ALT_HARITA.md)); `--dongusuz` Faz 4'teki tek parça harita. Çapaları
  karşılaştırmak için `--capasiz`, `--pusula`, `--egim`.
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
| `FREE_TSDF` | 0,99 | TSDF'i bundan büyük görülmüş küp boş |
| `RAY_STRIDE` | 8 piksel | boşluk için ışınların aralığı |

## Hata durumları

- Derinliğin hiç geçerli pikseli yoksa kare işlenmez (Open3D hata verirdi).
- Boş haritadan ağ istenirse boş ağ döner.
- Gerçek derinliği olmayan veri seti dizisinde (ETH3D'nin tek kameralısı) yalnız haritanın büyüklüğü yazılır.

## Testler

4b ve 4c (`test_mapping.py`, kutu odada kusursuz derinlikle): kameranın gördüğü yer boş, duvarın dibi dolu, duvarın
arkası, zeminin altı ve kameraların arkasında kalan oda ortası bilinmiyor; görülmüş boş noktanın engel mesafesi
zemine uzaklıktan (eksi yüzey bandı) büyük değil, dolu ve bilinmeyen noktada 0; güvenlik sorgusu yarıçapa göre; kıyı
yalnız istenince engel; yalnız zayıf karenin gördüğü duvar sarı, zayıf kare yoksa sarı yok; harita kendisiyle
karşılaştırılınca yanlış boş ve yanlış güven 0. Kayıttan harita aracının komut satırı sarı dosyayı yazar.

Birim:

- `test_mapping.py`: kusursuz derinlikle yüzey odanın duvarlarında (ortalama hata < 2 mm, en çok < 1 cm); tek karenin
  gördüğü yer `seen=2`'de çıkmaz; uzak, sıfır ve nan derinlik girmez; zincirden harita (ilk kare çapa olduğu pencereden
  girer, şüpheli ve köprüsüz kare girmez; köprü karesi çizilmez, penceresindeki bekleyen ilk kare çizilir);
  karşılaştırma ölçüleri (aynı yüzey, 10 cm kaymış yüzey, yarım yüzey);
  nokta bulutundan derinlik (öndeki nokta kazanır).
- `test_replay.py`: yapay kayıt (dokulu kareler, dönen gimbal) gerçek seçiciden (canlı ve kayıttan kipi), zincirden ve
  haritadan geçer; doğrultulmuş haritada zemin kameranın 1,5 m altında (±2 cm); hızlı dönüşte çekilen kareler
  kayıttan kipte köprü karesi olarak çizilmeden geçer, canlı kip onları almaz.
- `test_datasets.py`: zincirden harita ve gerçek yüzeyle karşılaştırma; pencere haritası (her boyda aynı kareler;
  gerçek derinlik motorunkiyle aynıyken ölçek 1, hata < 1 cm).

Veri testi: TUM (14 dizi), EuRoC (6), ICL-NUIM (4); sonuç aşağıda, "Ölçüm".

## 25010

- İşlevsel doğruluk: haritanın doğruluğu ve tamlığı ([KALITE](../KALITE.md)).
- Performans verimliliği: kare başına süre (boşlukla ~50 ms, işlemcide); güvenlik sorgusu 0,1 ms (ağaç kuruluyken);
  bellek (blok başına ~10 KB).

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

**Boş alan ve engel mesafesi (4b, 4c)** (`data\veri_testi\20261209_040635`; harita gerçeğe ölçekli oturtularak,
yanlış boş ayrıca katı; dizilerin ortancası):

| Veri seti | Yanlış boş (katı / ölçekli) | Boşun kesinliği | Boşun tamlığı | Bilinmeyen | Engel mesafesi hatası | Yanlış güven 30 / 50 cm | Güvenli boşluğun tamlığı 30 cm |
|---|---|---|---|---|---|---|---|
| TUM (14) | %5,2 / %6,2 | %94 | %65 | %15 | 10,8 cm | %1 / %1 | %45 |
| ICL-NUIM (4) | %4,2 / %5,2 | %97 | %70 | %11 | 11,6 cm | %0 / %0 | %65 |
| EuRoC (6, ToF'la ölçek) | %6,1 / %6,2 | %94 | %50 | %7 | 38,5 cm | %0 / %1 | %37 |

- Harita temkinli: boş dediğinin %94–97'si gerçekten boş; gerçek boşun yarısı ile üçte ikisini boş diyor, gerisini
  dolu (yüzey bandı) ya da bilinmiyor bırakıyor.
- Güvenlik için asıl sayı yanlış güven: harita "en yakın engel en az 30 cm" derken gerçekte engel 20 cm'den yakın
  olan nokta %0–1. Yanlış boşun (%4–6) çoğu duvarın dibinde, haritanın ~10 cm'lik hatasından. Güvenlik sorgusunun
  yarıçapı drone'un merkezinden ölçülür: drone'un kendi yarıçapı (Mini 3'te pervaneleriyle ~20 cm) artı en az 30 cm
  pay, yani ~50 cm (50 cm'de de yanlış güven %0–1).
- Zor durumlar: yürüyen insanlar (fr3_walking_xyz: hareket eden kişi haritada iz bırakıyor, yanlış güven %11–20),
  zincirin ölçeğinin çöktüğü fr1_floor (katı oturtmada yanlış boş %59), kapanmamış büyük döngü (fr2_large_with_loop:
  haritası gerçeğe oturmuyor, bilinmeyen %91). EuRoC'ta engel mesafesi hatası büyük (38 cm): zincirin kayması.

**Kendi uçuşlarımız** (gizlilik: yalnız sayılar; haritalar `data\analiz\harita\`): 31 Ekim oda uçuşunda kayıttan kip
108, canlı kip 101 anahtar kare (seçici canlıda 112 kareyi hızlı dönüş yüzünden reddetti); ikisi de 2 parça. Harita
yerçekimine göre doğrultulunca zeminin düzeyi ilk kameranın ~1,40–1,50 m altında (ToF 1,32 m diyor: çapasız harita
zemini ~10 cm aşağıda çiziyor) ve zemin tek bir düzlem değil (yatay yüzeylerin orta yarısı ~20 cm'lik bantta;
2026-12-09, OLCEK; bandın çoğu gerçek cisimler: yerde bilerek bırakılmış eşyalar, sahibinin bilgisi, 2026-12-10);
haritanın boyu 6,6–7,0 × 8,7–8,9 m, yüksekliği 3,3 m. 4b'den sonra (boşlukla) blok sayısı 3 100–3 300'den ~6 000–6 100'e
çıktı (~60 MB); iki kipte de zayıf kare çıkmadığı için sarı alan yok. Sahibinin göz denetimi (2026-12-09): iki kipte de
bir duvar ve önündeki kanepe iki kez çizilmiş, biri öbürünün önünde. Neden (ölçüldü, sahibi doğruladı): zincir iki
parçaydı ve birleşme yerinde kayma görünüyor; asıl kaynak zincirin uçuş boyunca biriken dönme kayması (kopmasız zincirde
de uçuşun iki yarısı 4,2° ve 16 cm ayrı, 2026-12-10; [ZINCIR](ZINCIR.md)); döngü kapama düzeltecek (Faz 5). Kayıttan
kipte kapılı duvar ve bir köşenin duvarları kaymış, canlı kipte hizalı: kayıttan kipin sınırları daha da gevşetilmez
(karar 0011). Ölçüm (2026-12-09): iki kipte de zincir bir kez kopuyor, farklı dönüşlerde; köprü ikinci parçayı 2,9–4,5°
dönük koyuyor; iki kopya arası uzaklığın ortancası 13–20 cm, ICP'yle ~7 cm. Kayıttan kipte kayan duvarlar büyük
olasılıkla o kipin kendi kopmasından (470. saniye) sonra görülenler (DURUM, "Sahibin kararları (2026-12-09, öğleden
sonra)"). Köprü karesi kayıttan kipte kalıcı olunca (2026-12-10) kayıttan kip tek parça: 108 anahtar kare (9 köprü
karesi, 2'si atlandı), 98 kare çizildi; zeminin eğimi 2,0°, dalgası 7,3 cm. Uçuşun iki yarısı yine 4,2° ve 17 cm ayrı
(ICP'yle 7 cm): kayma döngü kapamayı bekliyor. Döngü kapamayla (Faz 5, 2026-12-10; alt haritalı harita, yükseklik
çapası): 12 döngü; iki yarı arası 16,5 → 12,1 cm, yarılar arası dönme 4,25° → 3,3°; zemin ToF'un düzeyinde (−1,33 m);
yerdeki eşyalar yüzünden zeminin düzlüğü bu kayıtta ölçülemiyor (FAZ5B, "Kendi uçuşlarımız").

## Bilinen sınırlar

- Tek parça: döngü kapama gelene kadar kayma haritaya olduğu gibi girer (çift duvar). Alt haritalar 5a'da.
- Boşluk yalnız ölçülmüş yüzeye kadar: derinliği 6 m'den uzak (ya da geçersiz) pikselin ışını boşluk vermez; açık
  gökyüzü, uzak ve yansıtan yüzeyler bilinmiyor kalır (temkinli).
- Süreler (ICL-NUIM oda haritası, 4 cm, 2026-12-09): boşlukla haritaya işleme kare başına ~50 ms (640 × 480
  derinlik; yalnız yüzeyken ~2 ms). Engellerin arama ağacı harita değişince ilk sorguda kurulur (~0,75 s, 334 000
  engel küpü); sonraki güvenlik sorgusu 0,1 ms, 20 000 noktalık uzaklık sorgusu 0,25 s. Canlıda her anahtar karede ağaç
  yeniden kurulur. Canlıda kullanılan alt haritalı haritada ağaç parça başına ve kıyı artımlı (Faz 6; ALT_HARITA).
- Sarı alan yalnız sorulunca hesaplanır (zayıf kareler ayrı haritaya işlenir); zayıf kare çoksa yavaşlar.
- Yükseklik çapası zincirde ([OLCEK](OLCEK.md)); haritanın zemini ayrıca z = 0'a oturtulmuyor (doğrultulmuş haritada
  başlangıç ilk kameranın yeri).
