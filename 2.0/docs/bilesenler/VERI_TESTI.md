# Veri testi (`kasif.datasets`, `scripts/veri_testi.py`)

## Ne için

Sahibinin kararı (2026-12-03): testler önce açık veri setleriyle ve otomatik yapılır; uçuş yalnız veri setleri
yetmezse istenir. Veri testi, diskteki her veri seti dizisinde canlı katmanın penceresini (3 kare) gerçek konuma göre
ölçer. Tek komut bütün dizileri gezer, her dizi için bir satır yazar.

Faz 3'te üç işe yarar:
- **Taban çizgisinin veri seti yarısı** (madde 10): pencerenin yer ve yön hatası, komşu pencerelerin tutarlılığı.
- **Ölçek testi** (madde 3): Nested'in metrik ölçeği gerçek yola göre ("ölçek" sütunu).
- **Sağlamlık:** sallantı, ışık değişimi, dokusuz yüzey, kaybolup yeniden bulunma gibi zor dizilerde ne oluyor.

2026-12-06'dan beri pencere zinciri de ölçülüyor (`--zincir`; [ZINCIR](ZINCIR.md)): yolun bütününde konum hatası
(ATE), kayma, sağlamlık denetimlerinin hükümleri. Faz 3'ün taban çizgisi budur. Faz 4'te haritanın doğruluğu, Faz 5'te
döngü kapama aynı dizilerde ölçülecek.

```
veri_setleri/<küme>/<dizi> ──► tum.load (TUM biçimi) ──► anahtar kareler (gerçek pozdan: 15° ya da 0,3 m)
   ──► 3 karelik pencereler (2 kare ortak) ──► Nested ──► ölçüler (kalite testininkiler) ──► tablo, sonuc.json
```

Benzetme: kalite testi (KALITE_TESTI) aynı yolda bir arabayı farklı ayarlarla sürmekti; veri testi aynı ayarla bütün
yollarda sürmek.

## Girdi ve çıktı

- **Girdi:** `data\veri_setleri\` altındaki diziler (git dışı). TUM biçiminde olanlar: `rgb.txt`, `groundtruth.txt`;
  varsa `depth.txt` (TUM RGB-D) ve `calibration.txt` (ETH3D). EuRoC (`kasif.euroc`) ve ICL-NUIM (`kasif.icl`) kendi
  biçimlerinde.

| Küme | Klasör | İçerik | Kamera matrisi |
|---|---|---|---|
| TUM RGB-D | `tum\rgbd_dataset_freiburgN_…` | Renkli kare 640 × 480, 30 Hz; Kinect derinliği; hareket yakalamayla ölçülmüş konum. fr1 ve fr2'nin kareleri bozulması giderilerek okunur | Freiburg numarasından (bozulma giderilince yeni kamera) |
| ETH3D SLAM | `eth3d\<dizi>` | Renkli kare 739 × 458, ~27 Hz, bozulması giderilmiş; hareket yakalamayla ölçülmüş konum; derinlik yok (tek kameralı indirme). Karanlık diziler (`*_dark`): ışık kapalı, renkli kare neredeyse siyah | `calibration.txt` |
| EuRoC MAV | `euroc\vicon_roomN\VN_0K_…\VN_0K_…\mav0` | Gerçek bir drone'un uçuşu (iki Vicon odası, 6 dizi): gri kare 752 × 480, 20 Hz, okunurken bozulması giderilir; Vicon'la ölçülmüş konum (gövdenin; kameranınki gövdeye göre yerinden), dünyanın z'si yukarı; odanın lazer taraması (ToF'un taklidi ve haritanın gerçek yüzeyi için); IMU (kullanılmıyor) | `cam0/sensor.yaml` (bozulma giderilince pikselleri kare yeni kamera, 418 px) |
| ICL-NUIM | `icl\living_room_trajK_frei_png` | Bilgisayarla çizilmiş oturma odası, 4 dizi (2026-12-08): renkli kare 640 × 480, 30 Hz; kusursuz derinlik; gerçek yol; odanın gerçek yüzey modeli (`icl\living_room_model`, OBJ) | Sabit (odak 481,2 / 480) |

- **Komut:** `.venv\Scripts\python scripts\veri_testi.py [--hizli] [--dizi AD ...] [--boy N ...] [--karart KİP [--kat K ...]] [--zincir [--olcek] [--tasima] [--harita] [--dongu [--karsilastir]] [--gorsel]] [--harita --boy 1 3 6]`.
  - `--hizli`: her dizide en çok 4 pencere (deneme).
  - `--dizi`: yalnız adında verilenlerden biri geçen diziler (ör. `--dizi eth3d freiburg1`).
  - `--boy`: pencere boyları; varsayılan 3 (canlı katman), `--boy 3 6` arka plan katmanınınkini de ölçer.
  - `--karart karanlik|kazanc`: her dizi, ışık kısılarak her katta yeniden ölçülür (aşağıda, "Karanlık ve az ışık").
  - `--kat`: ışığın katları, doğrusal ışıkta; varsayılan 1; 0,5; 0,25; 0,12; 0,06; 0,03.
  - `--zincir`: pencereler yerine canlı katmanın zinciri (aşağıda, "Zincir"); sonuç `zincir.json`. `--hizli` ile her
    dizide en çok 12 anahtar kare.
  - `--olcek` (`--zincir` ile): zincir ToF'la ölçeği düzeltir ([OLCEK](OLCEK.md)); yalnız EuRoC'ta (ToF ve dünyanın
    yukarısı yalnız orada).
  - `--tasima` (`--zincir` ile): zincir ölçeği çapalardan taşır (simülasyonun ayarı; [OLCEK](OLCEK.md), madde 7). ToF'suz
    dizilerde de; EuRoC'ta ToF taşınan ölçeği düzeltir.
  - `--harita`: `--zincir` ile zincirden harita kurulur ve gerçek yüzeyle karşılaştırılır; yalnız `--harita` ile
    pencere boyu deneyi (gerçek yerle, `--boy`'daki boylarla; sonuç `harita.json`). Ölçüler ve yöntem
    [HARITA](HARITA.md)'da.
  - `--dongu` (`--zincir` ile; Faz 5): aynı zincirin üstünde döngü kapamanın değişkenleri yan yana: döngüsüz (yalnız
    poz grafiği) ve döngülü; `--karsilastir` ile doğrulamasız ve GNC'siz de. Her değişkenin yolu gerçekle ölçülür
    (döngüden önce köprülü yol, sonra grafiğin yolu; aynı karelerde); döngüleri sayılır, ölçümü gerçekten 30 cm ya da
    5°'den çok ayrılanlar "yanlış". `--harita` ile her değişkenin alt haritalı haritası da ([ALT_HARITA](ALT_HARITA.md)).
    Sonuç `zincir.json`'da, her dizinin `loops` alanında; ekrana döngü tablosu. `zincir.json` her dizi bitince yeniden
    yazılır (ara kayıt: uzun koşu yarıda kalırsa biten diziler kaybolmaz).
- **Çıktı:** ekrana tablo; `data\veri_testi\<zaman>\sonuc.json`:
  - `sequences`: dizi başına kare sayısı, anahtar kare sayısı, süre (s), kamera matrisi var mı (1/0); karartmada her
    katın anahtar kare parlaklığı (`brightness_<kip>_k<kat>`, 0–255, kare seçicinin ölçüsü);
  - `results`: "dizi nN" (karartmada "dizi kip kK nN") başına özet (ortancalar), ikiz grupları ve pencerelerin tek tek
    ölçüleri.
- **Ölçüler** kalite testininkiler ([KALITE_TESTI](KALITE_TESTI.md), "Ölçüler"):
  - yer (cm) ve yön (°) hatası, karelerin penceredeki ilk kareye göre;
  - adım hatası: ardışık iki kare arasındaki hareketin hatası;
  - ölçek: Nested'in yer değişimlerini gerçeğe oturtan çarpan. 1: Nested'in ölçeği doğru; 1,15: Nested yolu %13 kısa
    buluyor;
  - derinlik hatası ve şekli (yalnız derinliği olan dizilerde), duvar kalınlığı;
  - ortak kare tutarlılığı (komşu pencerelerin ortak iki karesinin göreli pozu), odak uzaklığı, süre ve bellek.

## Nasıl çalışır

- **Dizilerin bulunması** (`find`): `veri_setleri` altındaki her küme klasöründe, içinde `rgb.txt` ve
  `groundtruth.txt` olan her alt klasör bir dizidir. Adı "küme/dizi"; TUM'un uzun öneki (`rgbd_dataset_`) atılır.
  İndirmesi yarım kalmış, arşivi açılmamış klasör dizi sayılmaz. EuRoC'un dizileri paketlerin içinde, üç klasöre kadar
  derinde aranır (`mav0/state_groundtruth_estimate0/data.csv`); macOS'un ekleri (`__MACOSX`) atlanır.
- **ICL-NUIM okuyucusu** (`kasif.icl`, 2026-12-08): `associations.txt` ve `livingRoomK.gt.freiburg`. İki tuzak,
  iki karenin gerçek derinliğini gerçek pozlarla birbirine izdüşürerek bulundu: pozlar y ekseni çevrilerek
  (S · P · S, S = diag(1, −1, 1)) olağan kurala geçer (çevrilmeden fark 39 cm'ye kadar); gerçek yolun k. satırı k.
  karenindir (0. karenin yeri yok; bir kaydırılınca fark 2,5 cm). İkisi doğruyken ortanca fark 0,03–0,13 cm.
- **EuRoC okuyucusu** (`kasif.euroc`): kameranın gerçek pozu gövdeninkinden (Vicon, 200 Hz) ve kameranın gövdeye göre
  yerinden (`T_BS`) bulunur; dizi `tum.Sequence` olarak verilir. Kare bozulması giderilerek okunur. OpenCV'nin "her
  piksel geçerli" kamerası güçlü fıçı bozulmasında kare piksel değil (yatayda 356, dikeyde 418 px; görüntü dikeyde
  gerilirdi): iki odaktan büyüğü ikisine de verilir (418 px; kenarda geçersiz piksel %0,008). Aynı düzeltme TUM fr1 ve
  fr2'de odağı %0,7 değiştiriyor.
- **Okuyucu** (`kasif.tum`): TUM RGB-D ve ETH3D aynı biçimi kullanır. Kamera matrisi ETH3D'de `calibration.txt`'ten,
  TUM'da Freiburg numarasından. Gerçek poz iki kümede de kameradan dünyaya: ETH3D'nin belgesi bunu açıkça söylüyor,
  TUM'unki kameranın yerini ve yönünü veriyor; ilk sonuçlar iki kümede de cm düzeyinde tuttu.
- **Anahtar kareler, pencereler ve ölçüler** kalite testininkiler (`kasif.quality`); aynı ölçü iki yerde ayrı
  hesaplanmasın. Fark: kalite testi iki TUM dizisinde birçok yapılandırmayı dener, veri testi bütün dizilerde tek
  yapılandırmayı (canlı katman).
- **Motor** bir kez kurulur ve bütün dizilerde kullanılır (Nested'in yüklenmesi ~10 s).
- **Mercek bozulması** (`tum.load(folder, undistort=True)`): TUM fr1 ve fr2'nin merceği bozuk. Kare ve Kinect derinliği
  aynı haritayla düzeltilir; yeni kamera görüntüyü biraz kırpar (kenarda boşluk kalmaz, boy aynı). Nested düzeltilmiş
  karelerde daha iyi: fr1 360'ta derinlik hatası %9,1'den %6,8'e (2026-12-05; [MOTOR](MOTOR.md), "Kamera bilgisi
  verilirse"). Kalite testi Faz 2'yle karşılaştırılabilsin diye düzeltmesiz okur.

### Zincir (`--zincir`; 2026-12-06)

Pencereler yerine canlı katmanın zinciri ([ZINCIR](ZINCIR.md)) ölçülür: anahtar kareler (gerçek pozdan, 15° ya da
0,3 m) sırayla zincire eklenir.
- **Telemetri gerçek yoldan üretilir** (sahibinin 2026-12-03 kararı): gimbalin yerine gerçek yön (kusursuz gimbal);
  yer değişimi DJI'ınki gibi kaba: hız 10 Hz'te, her bileşen 0,1 m/s adımına yuvarlanır, tümlevi alınır (`telemetry`).
  Barometre ve ToF yalnız EuRoC'ta (dünyasının z'si yukarı; `heights`): barometre gerçek yükseklik artı dakikada
  0,24 m kayma; ToF, algılayıcıdan (kameranın 2,3 cm altı) odanın lazer taramasında tam altındaki ilk yüzeye
  (`euroc.Ground`, 10 cm çevresindeki en yüksek nokta; 2026-12-08'e kadar zemin düz sayılıyordu). Drone eşyanın üstüne
  gelince ToF gerçekteki gibi sıçrar: EuRoC'ta drone 0,88 m'lik bir sehpanın üstünden kalkıyor. İkisi de 0,1 m adımlı.
  TUM, ETH3D ve ICL-NUIM'in dünyası yerçekimine hizalı değil: dikey denetim yok.
- **Karanlık anahtar kare** (parlaklık < 25) zincire girmez: canlıda seçici onu almaz. Sayısı yazılır.
- **Kamera bilgisi verilir:** Nested'in odağı kırpılır (canlıdaki gibi).
- **Ölçüler** (`chain_score`):
  - ATE: yolun konum hatası; her parça kendi başına, katı hizalamayla (Umeyama). Ölçek hatası içindedir.
  - Ölçek ve ölçekli ATE: parça gerçeğe ölçekle oturtulunca; ölçek, Nested'in yol uzunluğu hatası (ToF'un
    düzelteceği), ölçekli ATE kalan şekil hatası.
  - Güvenilir ATE: şüpheli kareler dışarıda (denetimler kötü kareyi ayırıyor mu).
  - Köprülü ATE: parça köprüleriyle ilk parçanın koordinatına konan kareler tek seferde hizalanınca.
  - Kayma: 1 m'lik yolda (gerçek yola göre) göreli konumun hatası, yolun yüzdesi; ve yön hatası. Ortanca.
  - Parça, yalnız kalan kare (1–2 karelik parça: kendiliğinden doğru oturur, ölçüye girmez), hükümler (şüpheli,
    yeniden ölçülmüş, suçlanan), pencerenin süresi.
  - Kare başına: ortak kare farkı, yön farkı, dikey fark, adımın hatası (en yeni çapaya göre göreli pozun gerçekten
    farkı), hizalanmış konum hatası; denetimlerin ayarı bunlardan.

### Karanlık ve az ışık (`kasif.darkness`; sahibinin isteği, 2026-12-05)

Uçuşta çıkabilecek az ışığın Nested'i nereden bozduğu uçmadan ölçülür; sonuç kare seçicinin karanlık sınırını verir
([SECICI](SECICI.md), `DARK_MEAN`). Bulgu: ETH3D einstein_global_light_changes_1'de ışık sönünce karelerin parlaklığı
0–2'ye iniyor, Nested'in yer hatası 140 cm'ye çıkıyor.

- **Işık doğrusal uzayda kısılır.** Benzetme: odadaki lambayı kısmak. Kare sRGB'den doğrusal ışığa çevrilir, katla
  çarpılır, geri çevrilir. sRGB değerini yarıya indirmek ışığı yarıya indirmek değildir: kameranın eğrisi doğrusal
  değil.
- **İki kip:**
  - `karanlik`: kamera pozlamayı değiştirmez; kare kararır.
  - `kazanc`: kamera kazancı (ISO) artırıp parlaklığı geri getirir, Mini 3'ün kendi pozlaması gibi. Kare kararmaz ama
    karıncalanır. Işık azalınca sensöre düşen foton azalır; fotonun kendi rastgeleliği ve okuma gürültüsü öne çıkar,
    kazanç ikisini de büyütür. Yalnız aradaki fark eklenir: özgün karede olağan ışığın gürültüsü zaten var.
- **Gerçek değer ve anahtar kareler aynı kalır;** yalnız kareler değişir. Her karenin gürültüsü kendi tohumundan: aynı
  kare her okunuşta aynı.
- **Her katta anahtar karelerin parlaklığı** kare seçicinin ölçüsüyle yazılır (küçültülmüş gri görüntünün ortalaması).
  Yer hatasının, ölçeğin ve derinliğin bozulmaya başladığı kattaki parlaklık, payıyla seçicinin sınırı olur.
- **Gerçek karanlık veri:** ETH3D'nin altı karanlık dizisi (einstein_dark, sofa_dark_1–3, plant_dark, kidnap_dark;
  2026-12-05'te indi). ETH3D'nin sayfasına göre bu dizilerde renkli kamera neredeyse hiçbir şey göstermiyor: bunlar
  bir eğri çizmeye değil, seçicinin karanlık kareyi gerçekten reddettiğini doğrulamaya yarar.

### Karanlık ve az ışık: sonuç (2026-12-05, 2026-12-06)

Beş dizi (TUM fr1 360, fr2 desk, fr3 long_office_household; ETH3D sofa_1, table_3), 3 karelik pencere, altı kat. Sonuç
`data\veri_testi\20261205_232726\` (karanlık) ve `…_235609\` (kazanç); özet ve betikler
`data\araclar\karanlik_20261205\`.

**Karanlık kip** (kare kararır): her katta anahtar karelerin parlaklığı ve yer hatası (cm).

| Kat | sofa_1 | table_3 | fr1 360 | fr2 desk | fr3 office |
|---|---|---|---|---|---|
| 1 | 46; 3,8 | 101; 1,8 | 118; 2,7 | 112; 2,0 | 116; 2,6 |
| 0,25 | 21; 4,0 | 51; 2,0 | 61; 2,7 | 57; 1,9 | 59; 2,5 |
| 0,12 | 13; 5,6 | 35; 2,1 | 41; 2,8 | 38; 1,8 | 40; 2,7 |
| 0,06 | 8; 5,7 | 24; 2,4 | 28; 2,9 | 26; 2,0 | 27; 3,0 |
| 0,03 | 5; 10,2 | 16; 2,2 | 18; 3,3 | 16; 2,1 | 17; 3,5 |

- sofa_1 en az ışıklı dizi; parlaklık 13'te yön hatası 0,72°'den 1,22°'ye çıkıyor, ölçek %10 kayıyor; 5'te yer hatası
  2,7 kat. Öteki diziler en karanlık katta (16–18) bile sağlam: yer hatası en çok %35, derinlik hatası en çok %9 arttı.
- Gerçek karanlık dizilerin parlaklığı (her 3. kare): einstein_dark, sofa_dark_1–3, plant_dark 0,5–0,6;
  kidnap_dark'ın %84'ü, einstein_global_light_changes_1'in %77'si, einstein_flashlight'ın %85'i 15'in altında.
  Olağan diziler sofa_1 ve table_3'ün hiçbir karesi 20'nin altında değil (ortanca 42 ve 84).

**Gerçek karanlık kareler ve taklidi** (2026-12-06, sahibinin isteği: "gerçek karanlık karelerde parazit de olur"):

- **Gürültü:** ETH3D'nin gerçek karanlık ve loş karelerinde gürültü (Immerkær'in kestirimi) 0,34–0,67; aydınlık
  karelerinde 0,5–0,9 (255 üzerinden). ETH3D'nin kamerası karanlıkta kazancı artırmıyor: kare kararıyor ama
  karıncalanmıyor. Taklit ızgarasında (tam beyazın elektronu W, okuma gürültüsü r, en çok kazanç G) gerçeği tutan
  kazançsız ve az gürültülü olan (W 16 000, r 3, G 1: 0,54–0,94); kazançlılar 4–40 kat gürültülü. Yani bu kamera
  için `karanlik` kipi gerçeğin taklidi.
- **Nested, pencerenin parlaklığına göre** (yer hatasının ortancası, cm; gerçek: `data\veri_testi\20261206_182616\`):

| Parlaklık | Gerçek: ışığı değişen dizi | Gerçek: fener dizisi | Taklit: sofa_1 | Taklit: table_3 | Taklit: fr1 360 |
|---|---|---|---|---|---|
| 0–5 | 97,1 | 15,1 | 13,8 | — | — |
| 5–10 | 95,7 | 19,7 | 6,1 | 11,3 (2 pencere) | — |
| 10–15 | 3,8 | 4,0 (2) | 5,1 | 2,5 | 4,4 |
| 15–20 | 4,0 | 4,8 (2) | 4,6 | 2,3 | 2,9 |
| 20–25 | 3,2 | 4,4 | 3,4 | 2,0 | 3,1 |
| 60'ın üstü (aydınlık) | — | — | 6,5 (4) | 1,9 | 2,6 |

  Gerçek ve taklit aynı yeri gösteriyor: 10'un altında çöküş (gerçek kareler taklitten de kötü: ışığı değişen dizide
  ~1 m), 10–15'te hafif bozulma, 15'ten yukarı sağlam. kidnap_dark (hepsi 0–5): 159 cm.
- **Seçicinin eşiği 25** ([SECICI](SECICI.md), `DARK_MEAN`): hafif bozulmanın başladığı 15'in 10 üstü (sahibinin
  istediği pay). Kendi dokuz uçuş kaydımızda (`kendi_parlaklik.json`) hiçbir kare 30'un altında değil, en karanlığı 37.
- **Mini 3 farklı olabilir:** otomatik ISO'lu kamera az ışıkta önce kazancı artırır, parlaklığı korur ve karıncalanır;
  bunun taklidi `kazanc` kipi. Gürültünün miktarı ve H.264'ün onu nasıl yumuşattığı bilinmiyor. Mini 3'ün gerçek bir
  loş kaydıyla (uçuş gerekmez: drone masada, ışık adım adım kısılır) ayarlanırsa taklit, gerçek karanlık uçuşların
  yerine geçebilir (DURUM, "Sıradaki işler" 7).

**Kazanç kipi** (parlaklık geri gelir, gürültü artar): parlaklık her katta aynı kalıyor, seçicinin sınırı bu durumu
görmez. Nested dayanıklı: en düşük katta (0,03; 5 durak az ışık) derinlik hatası %20–45 arttı (fr1 360 %6,6 → %9,6;
fr2 desk %8,4 → %10,1; fr3 office %7,8 → %10,0), yer hatası hemen değişmedi. Gürültü taklidi yaklaşık; video
sıkıştırması yok.

Seçilmeyenler:
- **Her küme için ayrı okuyucu:** TUM ve ETH3D aynı biçimde, tek okuyucu yeter. EuRoC (ASL biçimi) gelince kendi
  okuyucusu yazılır.
- **Her dizide kamera bilgisi vermek:** Faz 2'de TUM'da kamera bilgisi yarar vermedi; varsayılan, Nested'in kamerayı
  kendisi bulması. Kamera matrisi yine okunur ve kaydedilir; kamera bilgisiyle deneme ayrı bir yapılandırma olur.

### Zincir: sonuç (2026-12-07)

Son kodla bütün diziler (`data\veri_testi\20261207_son\zincir.json`). ATE: her parça kendi başına, katı hizalamayla; ölçek:
gerçeğe oturan çarpan (1,10: Nested yolu %9 kısa buluyor); ölçekli ATE: ölçek düzeltilince; kayma: 1 m'lik yolda; köprülü
ATE: parçalar telemetriyle bağlanınca. 1–2 karelik parçalar ölçüye girmez.

| Dizi | Anahtar kare (karanlık) | Parça | Yol (m) | ATE (cm) | Ölçek | Ölçekli ATE (cm) | Kayma (%/m) | Kayma (°/m) | Köprülü ATE (cm) | Şüpheli / yeniden / suçlanan |
|---|---|---|---|---|---|---|---|---|---|---|
| eth3d/camera_shake_1 | 38 (0) | 1 | 3,4 | 3,8 | 1,004 | 3,8 | 5,0 | 2,45 | 3,8 | 2 / 0 / 1 |
| eth3d/ceiling_1 | 76 (24) | 8 | 28,5 | 46,0 | 0,875 | 25,3 | 17,4 | 2,08 | 191,3 | 11 / 2 / 2 |
| eth3d/einstein_dark | 0 (65) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/einstein_flashlight | 3 (46) | 1 | 0,6 | 0,8 | 0,969 | 0,2 | — | — | 0,8 | 0 / 0 / 0 |
| eth3d/einstein_global_light_changes_1 | 1 (43) | 1 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/kidnap_1 | 34 (0) | 2 | 9,3 | 15,6 | 1,128 | 5,8 | 9,7 | 1,22 | 124,5 | 0 / 0 / 0 |
| eth3d/kidnap_dark | 0 (21) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/large_loop_1 | 24 (15) | 1 | 10,2 | 10,0 | 0,987 | 9,8 | 5,6 | 1,03 | 10,0 | 1 / 1 / 1 |
| eth3d/plant_dark | 0 (44) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/repetitive | 41 (20) | 3 | 11,4 | 32,8 | 0,715 | 26,1 | 27,3 | 3,10 | 44,5 | 11 / 2 / 0 |
| eth3d/sofa_1 | 48 (0) | 2 | 14,9 | 14,6 | 1,107 | 7,5 | 7,4 | 1,41 | 60,4 | 0 / 0 / 0 |
| eth3d/sofa_dark_1 | 0 (102) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/sofa_dark_2 | 0 (21) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/sofa_dark_3 | 0 (81) | 0 | 0,0 | — | — | — | — | — | — | 0 / 0 / 0 |
| eth3d/table_3 | 34 (0) | 1 | 12,3 | 6,8 | 1,031 | 5,2 | 3,7 | 1,92 | 6,8 | 0 / 0 / 0 |
| euroc/V1_01_easy | 192 (0) | 1 | 54,0 | 40,5 | 1,153 | 32,6 | 14,1 | 1,37 | 40,5 | 0 / 0 / 0 |
| euroc/V1_02_medium | 235 (0) | 1 | 73,0 | 47,4 | 1,146 | 42,3 | 18,1 | 0,64 | 47,4 | 0 / 0 / 0 |
| euroc/V1_03_difficult | 247 (0) | 1 | 71,3 | 43,5 | 1,235 | 33,8 | 19,4 | 0,73 | 43,5 | 0 / 0 / 0 |
| euroc/V2_01_easy | 123 (0) | 1 | 32,7 | 62,0 | 1,303 | 30,1 | 15,4 | 0,75 | 62,0 | 0 / 0 / 0 |
| euroc/V2_02_medium | 277 (0) | 1 | 79,4 | 62,6 | 1,208 | 52,1 | 20,4 | 0,67 | 62,6 | 0 / 0 / 0 |
| euroc/V2_03_difficult | 284 (0) | 2 | 82,6 | 60,0 | 1,130 | 43,3 | 23,6 | 0,77 | 73,5 | 2 / 0 / 1 |
| tum/freiburg1_360 | 70 (0) | 1 | 6,0 | 5,6 | 1,131 | 5,1 | 6,2 | 2,84 | 5,6 | 0 / 0 / 0 |
| tum/freiburg1_desk | 35 (0) | 1 | 8,8 | 6,4 | 1,056 | 4,4 | 4,6 | 1,44 | 6,4 | 0 / 0 / 0 |
| tum/freiburg1_desk2 | 43 (0) | 1 | 8,7 | 7,8 | 1,074 | 4,0 | 6,6 | 1,57 | 7,8 | 0 / 0 / 0 |
| tum/freiburg1_floor | 44 (0) | 1 | 10,8 | 46,9 | 0,636 | 10,6 | 20,6 | 1,44 | 46,9 | 0 / 1 / 1 |
| tum/freiburg1_room | 92 (0) | 1 | 15,1 | 11,5 | 1,050 | 10,5 | 5,3 | 1,83 | 11,5 | 0 / 0 / 0 |
| tum/freiburg1_rpy | 38 (0) | 1 | 1,3 | 3,4 | 0,758 | 3,0 | 7,4 | 6,72 | 3,4 | 0 / 0 / 0 |
| tum/freiburg1_xyz | 17 (0) | 1 | 4,8 | 1,4 | 1,064 | 0,8 | 1,0 | 0,52 | 1,4 | 0 / 0 / 0 |
| tum/freiburg2_desk | 48 (0) | 1 | 15,6 | 13,2 | 1,065 | 7,6 | 4,1 | 0,58 | 13,2 | 0 / 0 / 0 |
| tum/freiburg2_large_with_loop | 50 (0) | 2 | 9,6 | 23,3 | 1,241 | 12,4 | 19,4 | 1,52 | 157,5 | 1 / 2 / 1 |
| tum/freiburg3_long_office_household | 75 (0) | 1 | 21,2 | 15,4 | 1,009 | 15,3 | 4,6 | 0,71 | 15,4 | 0 / 0 / 0 |
| tum/freiburg3_nostructure_notexture_far | 10 (0) | 1 | 2,7 | 8,1 | 1,086 | 4,4 | 9,4 | 0,89 | 8,1 | 0 / 0 / 0 |
| tum/freiburg3_nostructure_texture_far | 15 (0) | 1 | 4,3 | 89,7 | 3,143 | 7,0 | 68,8 | 1,08 | 89,7 | 0 / 0 / 0 |
| tum/freiburg3_structure_texture_far | 20 (0) | 1 | 5,7 | 94,3 | 2,497 | 2,9 | 59,1 | 0,68 | 94,3 | 0 / 0 / 0 |
| tum/freiburg3_walking_xyz | 15 (0) | 1 | 4,3 | 5,6 | 1,145 | 4,5 | 6,8 | 0,82 | 5,6 | 0 / 0 / 0 |

Küme özetleri ve yorum: [ZINCIR](ZINCIR.md), "Ölçüm". Denetimler ve D uçuşu da orada.

## Önemli işlevler

- **`datasets.find(root)`:** veri setlerindeki diziler, ada göre sıralı.
- **`datasets.run(make_engine, root, sizes, quick, only, darken, factors)`:** seçilen dizilerde her pencere boyunu
  (karartmada her katta) ölçer; sonuç ve dizi bilgisi.
- **`datasets.chains(make_engine, root, quick, only, tof, out, anchor, loops)`:** seçilen dizilerde zincir;
  `chain_score` ölçüleri; `chain_table` ekrandaki tablo. `loops` verilince her değişken kendi poz grafiğini ve alt
  haritalı haritasını kurar: `loop_score` (yolun hatası önce ve sonra, döngüler, yanlış döngüler), `loop_table`.
- **`datasets.telemetry(sequence, times)`, `datasets.heights(pose, seconds)`:** gerçek yoldan kaba yer değişimi;
  barometre ve ToF.
- **`euroc.load(folder)`, `euroc.camera_truth(body, body_camera)`:** EuRoC dizisi; gövdenin gerçek pozundan kameranınki.
- **`evaluation.umeyama`, `evaluation.trajectory_errors`, `evaluation.drift_errors`:** hizalama, ATE, kayma.
- **`datasets.mean_brightness(source, keys)`:** anahtar karelerin ortalama parlaklığı (seçicinin ölçüsü).
- **`datasets.main(argv)`:** komut satırı; sonucun yazılması.
- **`tum.load(folder, undistort)`, `tum.intrinsics(folder)`:** TUM biçimindeki dizi (fr1 ve fr2 istenirse bozulması
  giderilmiş); kamera matrisi.
- **`darkness.darken(image, factor, mode, rng)`, `darkness.Darkened(source, factor, mode)`:** karartılmış kare;
  karartılmış kaynak.

## Ayarlar

| Ad | Değer | Etkisi |
|---|---|---|
| `datasets.SIZES` | 3 | Pencere boyu (canlı katman, sahibinin kararı 2026-12-02); `--boy` ile değişir |
| `quality.STEP_DEG`, `quality.MOVE_M` | 15°, 0,3 m | Anahtar karenin seçimi |
| `quality.SHARED` | 2 | Komşu pencerelerin ortak karesi (karar 0011) |
| `quality.QUICK_LIMIT` | 4 | `--hizli`'da dizi başına pencere |
| `darkness.FACTORS` | 1; 0,5; 0,25; 0,12; 0,06; 0,03 | Işığın katları (doğrusal ışıkta; sahibinin listesi) |
| `darkness.FULL_WELL`, `READ_NOISE` | 4000, 3 elektron | Kazanç kipinde gürültünün büyüklüğü (yaklaşık) |
| `datasets.BRIGHTNESS_SAMPLE` | 50 | Parlaklığın ölçüldüğü en çok anahtar kare |
| `paths.recordings` ([AYARLAR](AYARLAR.md)) | `data/kayitlar` | Üst klasörü veri klasörü; veri setleri `veri_setleri`'nde, sonuçlar `veri_testi`'nde |

## Hata durumları

- **Hiç dizi yok:** uyarı; motor kurulmaz, sonuç boş.
- **Bozuk `groundtruth.txt`** (8 sütun değil) **ya da `calibration.txt`** (4 sayı değil): `ValueError`, dizinin adıyla.
- **Okunamayan görüntü:** `ValueError` ("okunamadı").
- **Gerçek pozu bilinmeyen kare** (ölçümlerin dışında ya da 50 ms'den uzun boşlukta): anahtar kare seçilmez.

## Testler

`tests/unit/test_datasets.py` (9 test), `tests/unit/test_euroc.py` (5 test) ve `tests/unit/test_tum.py`'ye
eklenenler; diziler yapay, motor sahte:
- Diziler bulunur (TUM ve ETH3D); yarım klasör ve küme dışı dosya sayılmaz; olmayan klasörde liste boş.
- Her dizide ve her boyda pencereler ölçülür; derinliksiz dizide derinlik ölçüsü yok, yer hatası var; hızlı denemede
  pencere sayısı sınırlı; dizi seçilebiliyor.
- Veri yokken motor kurulmaz.
- Komut satırı: seçenekler ölçüme geçer, `sonuc.json` yazılır, tablo basılır.
- Okuyucu: kamera matrisi `calibration.txt`'ten ya da Freiburg numarasından; bilinmeyen kamera; bozuk
  `calibration.txt`; fr1 ve fr2 istenince bozulması giderilmiş okunur (boy aynı, derinlik karışmaz), fr3 ve ETH3D
  değişmez.
- Karartma: her dizi her katta ölçülür, parlaklık ışıkla azalır (`test_datasets.py`).
- Zincir: sahte motor gerçek pozları verince ATE ve kayma 0, ölçek 1, tek parça; kare başına ölçüler; hızlı deneme;
  karanlık anahtar kare zincire girmez; 1–2 karelik parçalar ölçüye girmez; komut satırı `zincir.json` yazar.
- Görselleştirme (`--gorsel`; [GORSEL](GORSEL.md)): zincir kayda döngülü değişkenin haritasını dizinin başında, her
  anahtar karede (harita büyüyor) ve sonunda gerçek yüzeyle verir; komut satırı döngüyü ve haritayı da açar, kaydı
  biten her dizinin karelerini çizer.
- EuRoC: dördeyin çevirisi (her dal), kameranın pozu gövdeninki çarpı `T_BS`, dizinin okunması (zaman, kamera,
  bozulma haritası, poz), paketin içindeki dizinin bulunması (`__MACOSX` atlanır), eksik anahtar hatası.
- Değerlendirme (`test_evaluation.py`): bilinen benzerlik dönüşümü Umeyama'yla bulunur; %10 kısa yolda kayma %10.
- `tests/unit/test_darkness.py`: sRGB'nin gidiş-dönüşü kesin; kat 1'de kare değişmez; karanlık kipinde doğrusal ışık
  katla küçülür; kazanç kipinde parlaklık kalır, gürültü ışık azaldıkça artar; bozuk kat ve kip; karartılmış kaynak
  tekrarlanabilir ve gerçek değeri korur.

Gerçek veriyle ilk deneme 2026-12-03'te (hızlı, beş dizi): okuyucu, motor ve ölçüler uçtan uca çalıştı. TUM'un
sayıları Faz 2'ninkilerle aynı (masa: yer 2,8 cm, derinlik hatası 0,082).

## 25010

- **İşlevsel uygunluk (doğruluk):** ölçüler gerçek konuma göre; birçok ortamda (oda, masa, sallantı, ışık değişimi,
  dokusuz yüzey).
- **Bakım yapılabilirlik (test edilebilirlik):** her yeni bileşen (pencere zinciri, harita) aynı dizilerde tek komutla
  ölçülür; sonuçlar sürümler arasında karşılaştırılabilir.
- **Performans verimliliği:** süre ve bellek her dizide kaydedilir.

## Bilinen sınırlar

- **Ölçüler pencere düzeyinde:** pencere zinciri henüz yok (madde 5); uzun yoldaki kayma ölçülmüyor.
- **Derinlik yalnız TUM'da:** Kinect'in derinliği kusurlu bir hakem (kenarlarda ve parlak yüzeylerde boşluk).
- **Mercek bozulması:** TUM Freiburg 1 ve 2'ninki 2026-12-05'ten beri gideriliyor; o günden önceki veri testi
  sonuçları düzeltmesiz.
- **Karartma yaklaşık:** sensörün sayıları (`FULL_WELL`, `READ_NOISE`) tahmin; video sıkıştırması ve renk süzgeci
  taklit edilmiyor. Kazanç kipinde parlaklık değişmediği için seçicinin parlaklık sınırı bu durumu yakalamaz; ölçümde
  Nested gürültüye dayanıklı çıktı, Mini 3'ün gerçek az ışıklı kaydıyla yeniden bakılacak.
- **Anahtar kareler gerçek pozdan seçiliyor:** canlıda kare seçici telemetriyle seçiyor. Kural aynı ama telemetri
  gürültülü; gerçek kare seçiciyle zincir madde 5'te.
- **Mini 3'e özgü olan veri setlerinde yok:** DJI'ın video sıkıştırması, gimbal ve telemetri zamanlaması, ToF. Bunlar
  kendi kayıtlarımızla ve uçuşla doğrulanır.
