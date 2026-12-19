# Görselleştirme ve Gaussian splatting

## Ne için

Sahibinin isteği (soru 9 ve 2026-12-16): haritayı, haritalama sürecini ve drone'un "gördüğü" sanal duvarları hem
simülasyonda hem veri setlerinin kayıtlarında görmek; veri setlerinde son haritayı Gaussian splatting'le, daha
gerçekçi sunmak (canlıda değil).

| Modül | Ne yapar |
|---|---|
| `kasif.visual` | Çizim parçaları (drone'un gözü, kuş bakışı, yazı); veri setinde haritalama sürecinin kaydı ve kareleri; son haritanın ağının görüntüsü (`MeshView`) |
| `kasif.sim.visual` | Simülasyonun kaydı ve kareleri ([SIMULASYON](SIMULASYON.md), "Görselleştirme") |
| `kasif.splat` | Son haritanın Gaussian splatting'le öğrenilmesi ve çizimi |

```
veri testi (datasets.chains, --gorsel) ──► DataRecorder ──► gorsel/<dizi>/00000.npz … son.npz, harita.ply
                                                                │                     │
                                           render_data ◄────────┘                     └──► scripts/splat.py
                                     (iki panelli kareler: kareler/)                   (splat/: splat.ply, ölçü,
                                                                                        karşılaştırma, tur)
```

Kayıt ve çizim ayrıdır: çizim ölçümü yavaşlatmasın, aynı kayıt yeniden çizilebilsin. Benzetme: maç kaydı; oyun
sırasında kamera kaydeder, yorum sonra çizilir.

## Girdi ve çıktı

- **Veri setinin kaydı** (`--gorsel`; `data/veri_testi/<an>/gorsel/<dizi>/`): anahtar kare başına bir anlık görüntü:
  kare (JPEG, kalite 95), gerçek poz, gerçek derinlik (160 piksel enli; gizleme sınaması için), istasyonun engelleri
  (8 cm'lik hücreler, istasyonun dünyasında), poz grafiğinin bildiği yol, zincirin parça ve döngü sayısı. Dizinin
  sonunda `son.npz` (istasyonun dünyasını gerçeğe oturtan katı dönüşüm, dünyanın yukarısı, gerçek yüzey, anahtar
  karelerin son pozları, kamera) ve `harita.ply` (son haritanın renkli ağı, istasyonun dünyasında).
- **Kendi kayıtlarımız** (`scripts\istasyon.py <kayıt> --olc --gorsel`; `data/analiz/istasyon/gorsel/<kayıt>/`;
  depo dışında): istasyonun yeniden oynatması aynı kaydı yazar (`Station.watch`; harita renkli kurulur). Gerçek konum
  yoktur: kamera istasyonun pozundan bakar, gizleme istasyonun son haritasının derinliğiyle yapılır, kuş bakışında
  gerçek yüzey ve gerçek yol çizilmez, istasyonun yerleştiremediği anahtar kare atlanır.
- **Kareler** (`kareler/00000.png` …): solda kameranın gözü ve sanal duvarlar, sağda kuş bakışı.
- **Gaussian splatting** (`splat/`): `splat.ply` (Gaussian splatting görüntüleyicileri açar, ör. SuperSplat),
  `olcu.json` (sınama karelerinde PSNR: lekeler ve ağ), `karsilastirma_*.png` (gerçek kare | lekeler | ağ),
  `tur_*.png` (sahnenin çevresinde bakışlar: lekeler ve ağ yan yana).

## Nasıl çalışır

**Drone'un gözü (`walls_in_view`).** İstasyonun haritasındaki engel hücreleri kameraya izdüşürülür; her hücre bir
nokta. Renk uzaklığı gösterir (0,5 m kırmızı … 5 m mavi), yakın nokta büyük ve uzaktakinin üstüne çizilir. Gerçek
derinlikten 0,3 m'den çok arkada kalan noktalar çizilmez (duvarın arkasındaki harita görünmesin). Kamera gerçek
pozundadır: harita doğruysa noktalar gerçek yüzeylerin üstüne düşer, kayıksa yanına. Bu yüzden görüntü haritanın
hatasını da gösterir. Hücre boyunda yarı saydam kareler de denendi: yakın duvarda bütün görüntüyü tek renge boyadı.

**Kuş bakışı (`bird_view`).** Uçuş (veri setinde kameranın) yüksekliğinin ±0,3 m bandı, planlayıcının dilimi gibi:
gerçek yüzey gri, istasyonun engelleri kırmızı, gerçek yol yeşil, istasyonun bildiği yol mavi; drone, bakış yönü ve
görüş açısı.

**Veri setinde iki dünya.** İstasyonun haritası kendi dünyasındadır; gerçek poz veri setinin dünyasında. Dizinin
sonunda ikisi anahtar karelerin yolu üzerinden katı dönüşümle (Umeyama, ölçeksiz) birbirine oturtulur; veri testinin
harita ölçüsündeki gibi. Ölçeksiz: Nested'in ölçek hatası da görünsün. Kuş bakışı için yukarı, gerçek pozlardan
bulunur (`up_of`): elde tutulan kamera yana yatmaz, sağı hep yataydır; kamera dönüp durdukça sağlar yatay düzlemi
tarar, yukarı onların en az yayıldığı yöndür. Kamera hep aynı yöne bakıyorsa kameranın aşağısının ortalaması
kullanılır (öne eğiklik yukarıyı eğer; bilinen sınır).

**Gaussian splatting (`kasif.splat`).** Benzetme: tuvale binlerce yarı saydam, renkli, yumuşak kenarlı leke konur;
her birinin uzayda bir yeri, boyu, yönü, rengi ve saydamlığı var. Bir kameradan bakınca lekeler yakından uzağa üst
üste boyanır. Öğrenme, çizilen görüntü gerçek kareye benzesin diye lekeleri adım adım düzeltir; ayrıntı isteyen
yerde böler, gereksizi siler. TSDF ağı yüzeyleri verir ama ince ayrıntıyı ve parlamayı veremez.

- Başlangıç: haritanın ağının köşeleri (en çok 300 bin), renkleriyle; boy en yakın üç komşunun uzaklığı. Veri
  testinin haritası renk taşımaz: ağın her köşesi onu engelsiz gören öğrenme karelerindeki renklerinin ortalamasıyla
  boyanır (`visual.paint`; görünürlük ağın kendi derinliğiyle sınanır).
- Pozlar istasyonun son pozlarıdır (poz grafiği), gerçek poz değil: harita istasyonun bildiğiyle kurulur. Bu pozlar
  ~10 cm ve ~1° hatalı; lekeler buna uyamaz, uyduramadığını boşlukta kırık parçalarla (floater) kapatır. Bu yüzden her
  öğrenme karesinin pozuna küçük bir katı düzeltme (dönme eksen-açı, öteleme) lekelerle birlikte öğrenilir
  (fotometrik demet ayarının bir türü; kaba pozlu Gaussian splatting yöntemlerindeki gibi).
- Yitim: 0,8 × mutlak fark + 0,2 × (1 − SSIM) (3DGS makalesi). 7000 adım; lekeler adımların %70'ine kadar bölünür ve
  silinir (gsplat'in DefaultStrategy'si); renk bakışa bağlılığı (küresel harmonikler) her 1000 adımda bir derece
  artar, en çok 3.
- Her 8. anahtar kare sınamaya ayrılır, öğrenmeye girmez: lekelerin ve ağın o karelerdeki PSNR'si karşılaştırılır.
  Sınama karesinin pozu da istasyonunkidir (hatalı): ölçmeden önce lekeler sabitken pozu kısa bir süre hizalanır
  (`splat.align`, 200 adım; pozsuz yöntemlerin ölçüm kuralı). Hizalamasız PSNR da yazılır.
- Tur: kameraların baktığı yer (bakış ışınlarına en yakın nokta) çevresinde, kameralardan biraz yüksekte bir daire;
  bir drone'un sahneyi dönüp izlemesi gibi.

**Ne zaman çalışır?** (sahibinin sorusu, 2026-12-19) Kendiliğinden hiç: uçuş bittikten sonra elle başlatılır. Canlıda
kullanılmaz (sahibinin kararı): öğrenme dakikalar sürer ve ekran kartını Nested'le paylaşamaz. Üç adım: (1) uçuş ya da kayıt
görselleştirme kaydıyla oynatılır (`--gorsel`; anahtar kareler, istasyonun bulduğu yerler, haritanın renkli ağı saklanır),
(2) `scripts\splat.py KAYIT` lekeleri öğrenir, (3) sonuç görüntüleyicide döndürülür ya da film yapılır. Uçuşa, haritaya ve
emniyete etkisi yoktur: yalnız göze güzel görünen son hâl.

**Şato salonu, simülasyonda** (2026-12-19; 15 dakikalık curious keşif, 431 anahtar kare, yerler istasyonun bulduğu yerler;
960 × 540, 10.000 adım, ~20 dakika, 2,6 milyon leke). Öğrenmeye girmeyen 12 karede PSNR'nin ortancası lekelerde **28,0 dB**,
haritanın ağında 19,0 dB (yüksek iyi; her 10 dB, hatanın onda bire inmesi). Resimde solda gerçek kare, ortada splat, sağda ağ:

![Şato salonu: gerçek kare, Gaussian splatting, haritanın ağı](../sunum/gorsel/sim_sato_splat.jpg)

Drone'un az baktığı yer (kapının kenarı, sobanın üstü) filmde bulanık: splat görülmeyeni uyduramaz.

## Önemli işlevler

- `visual.walls_in_view(image, points, pose, camera, depth, title)`: drone'un gözü.
- `visual.bird_view(extent, gray, gray_cell, red, paths, here, heading, spread, known, title, labels, north)`.
- `visual.DataRecorder`: `begin` (dizi), `frame` (anahtar kare), `end` (son); `datasets.chains(watch=...)` çağırır.
- `visual.render_data(record, out, name)`: veri setinin kayıttan kareleri.
- `visual.MeshView(mesh).render(pose, camera, size)`: renkli ağın görüntüsü (ışın izleme, hafif gölge); `depth`:
  aynı bakıştan derinlik.
- `visual.cubes(centers, cell, colors)`: hücrelerin küp ağı; yalnız görünen yüzler kurulur (iki dolu kutunun arasındaki
  yüz görünmez): 125 bin kutu 1,7 s yerine 60 ms (2026-12-19). `height_colors`: yüksekliğin rengi (alçak mavi, yüksek
  kırmızı). Canlı 3B pencere ve simülasyonun videosu kullanır (`kasif.view3d`; [SIMULASYON](SIMULASYON.md)).
- `visual.paint(mesh, images, poses, camera)`: ağın köşelerini karelerden boyar.
- `splat.load`, `splat.train` (lekeler ve poz düzeltmeleri), `splat.align` (sınama pozunun hizalanması),
  `splat.correction` ve `splat.refined` (düzeltmenin dönüşümü, düzeltilmiş poz), `splat.render`, `splat.orbit`;
  `scripts/splat.py KAYIT [--adim N] [--tur N]`.

## Sunumda

- **Videolar:** `scripts\video.py KLASÖR ÇIKTI.mp4 --hiz N` (`visual.video`; H.264, PowerPoint ve tarayıcı
  oynatır). Simülasyon ve açık veri setleri `data\sunum_video\`; sahibinin odası `data\sunum_video_oda\` (depoya ve
  sunum PDF'ine girmez).
- **Canlı döndürme:** çevrimdışı görüntüleyici (antimatter15/splat, MIT; sahibinin onayıyla indirildi, depo dışında:
  `data\araclar\splat_goruntuleyici\`). `hazirla.py KAYIT AD` öğrenilmiş lekeleri hızlı `.splat` biçimine çevirir ve
  `AD_ac.bat` yazar: yerel sunucuyu açar, Edge'de güzel bir açılış bakışıyla başlatır. Görüntüleyicinin kamera kuralı
  bizimkiyle aynı (z ileri, y aşağı); açılış bakışı adresteki matristen (`#[16 sayı]`, sütun sıralı, dünyadan
  kameraya).

## Kurulum

Gaussian splatting için gsplat 1.5.3 ve yardımcıları (ninja, jaxtyping, rich …; ~7,3 MB, PyPI; sahibinin onayıyla
kuruldu, 2026-12-16) kilit dosyasındadır. gsplat'in CUDA kodu bu bilgisayarda bir kez derlenir:

```powershell
.venv\Scripts\python scripts\gsplat_derle.py
```

Derleme ~10 dakika sürer ve işlemciyi doldurur (ölçümle aynı anda çalıştırma). gsplat kendini ilk kullanımda
derlemeye kalkar, ama Windows'ta üç engel var; betik bunları aşar ve sonucu gsplat paketine `csrc` olarak koyar
(gsplat önce onu arar):

1. gsplat derleyiciye GCC bayrağı verir (`-Wno-attributes`): Visual Studio'nun `cl`'si bunu hata sayar.
2. Windows'un `rpcndr.h`'si `small`ı `char` yapar; torch'un bir başlığı bu adı değişken olarak kullanır.
   `WIN32_LEAN_AND_MEAN` Windows başlıklarının o kısmını yüklemez.
3. Bu bilgisayardaki Visual Studio 2022'de C++ başlıkları ve kütüphaneleri yok; 2019 Build Tools tam (MSVC 14.29).
   torch cu128 olduğu için derleyici CUDA 12.x olmalı (12.4; 13.0 olmaz).

gsplat yeniden kurulursa betik yeniden çalıştırılır.

## Ayarlar

`kasif.toml` anahtarı yok. Sabitler modüllerde: `visual.COLOR_NEAR_M`/`COLOR_FAR_M` (renk ölçeği), `HIDDEN_M`
(gizleme payı), `splat.STEPS`, `HOLDOUT`, `MAX_START`.

## Hata durumları

- Gerçek derinlik yoksa gizleme yapılmaz (noktaların hepsi çizilir).
- İstasyon bir anahtar kareyi yerleştiremediyse o kare Gaussian splatting'e girmez.
- gsplat derlenmemişse öğrenme başlamadan ne yapılacağı söylenir (`splat.ready`).

## Testler

- `tests/unit/test_visual.py`: dünyanın yukarısı (dönen ve sabit kamera), kuş bakışının düzlemi; drone'un gözü
  noktaları çizer, gerçek yüzeyin arkasındakileri çizmez; kuş bakışının katmanları; veri setinin kaydı (dönüşüm 1 m'lik
  kaymayı bulur, yukarı, ağ) ve kareleri; gerçek konumu olmayan kayıt (istasyonun pozundan, yerleştirilemeyen kare
  atlanır, gizleme haritanın derinliğiyle, gerçek yol yok); küpler ve yüksekliğin rengi; video (her kare, son kare
  bekletilir, H.264).
- `tests/unit/test_station.py`: istasyonun izleyicisi her işlenen anahtar karede kareyle, pozla ve haritayla çağrılır.
- `tests/unit/test_splat.py`: kameranın bakışı dik ve hedefe; bakışların odağı; tur; SSIM ve PSNR; başlangıç lekeleri;
  kaydın okunması (bilinmeyen poz atlanır); derlenmiş kodun denetimi; poz düzeltmesi katı dönüşüm (Rodrigues,
  scipy'nin dönmesiyle aynı); ağın boyanması (yalnız görülen köşeler); ağın görüntüsü. Ekran kartında (`gpu`): küçük
  bir sahne gri başlangıçtan öğrenilir, sınama karelerinde PSNR 5 dB'den çok artar; birkaç cm kaymış sınama pozu
  hizalanınca kayma yarıdan çok azalır.
- `tests/unit/test_sim_visual.py`: simülasyonun kaydı ve kareleri ([SIMULASYON](SIMULASYON.md)).

## 25010

- **Kullanılabilirlik (öğrenilebilirlik):** sahibi haritanın ne zaman, nerede, ne kadar doğru oluştuğunu kareler
  üzerinde görür; sunumda kullanılır.
- **Performans:** kayıt ölçümü bozmaz (simülasyonda kayıp kare 0; veri testinde çizim sonra).

## Bilinen sınırlar

- Veri setinde yukarı kameranın duruşundan bulunur: hep aynı yöne bakan dizide öne eğiklik kuş bakışını eğer.
- Gaussian splatting istasyonun pozlarıyla öğrenir; pozların hatası lekeleri bulanıklaştırır (poz iyileştirmesi
  yapılmıyor). Sahnenin kameraların görmediği yerleri lekesiz kalır; tur bakışları kameralardan uzaklaştıkça bozulur.
- gsplat'in derlemesi bu bilgisayarın kurulumuna bağlı (Visual Studio 2019 Build Tools, CUDA 12.4).
