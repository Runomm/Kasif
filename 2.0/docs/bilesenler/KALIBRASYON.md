# Kamera kalibrasyonu (`kasif.calibration`, `scripts/tahta.py`, `scripts/kalibre.py`)

## Ne için

Görüntüden ölçü almak (derinlik, konum, harita) için her pikselin hangi yöne baktığı bilinmeli. Bunu kameranın iç
parametreleri ve mercek bozulması söyler:

- **Odak uzaklığı (fx, fy, piksel):** görüntünün ne kadar büyütüldüğü. Görüş açısını belirler.
- **Merkez noktası (cx, cy, piksel):** kameranın tam önüne bakan pikselin yeri; görüntünün ortasına yakındır.
- **Bozulma (k1, k2, k3 ve p1, p2):** mercek düz çizgileri, en çok kenarlarda olmak üzere büker. Fıçı bozulmasında
  görüntü kenarlara doğru sıkışır, düz çizgiler dışa şişer. Yastık bozulmasında kenarlara doğru gerilir, düz çizgiler
  içe çekilir. Mini 3'ün canlı görüntüsünde bozulma küçük (aşağıda, "Sonuçlar").

Benzetme: gözlük numarası ölçmek. Mercek görüntüyü ne kadar büyütüyor ve nasıl büküyor?

- **Durum:** araç Faz 1'de bitti ve sentetik testlerle doğrulandı. Mini 3 2026-12-03'te kalibre edildi: kâğıt düz bir
  yüzeye bantlı, drone elde, iki kayıt. Odak 963,0 px, bozulma küçük; dosya `kalibrasyon\mini3-01_1280x720.json`
  (aşağıda, "Sonuçlar").
  - 2026-12-02'deki çekim geçersiz: tahta bükükmüş.
  - 1.0'ın 28 Ekim kaydı da yeniden hesaplandı; sonucu bugünküyle 1 px içinde.
- Faz 3'te kalkış tahtasıyla konum ölçmenin ön koşulu ([karar 0008](../karar/0008-olcum-ve-gercek-deger.md)).
- 1.0'ın kendi sonucu kullanılmaz, çünkü 1.0'ın ölçümlerine güvenilmez. Kaydı ise 1.0'dan taşınırken 2.0'ın
  kayıtlarına kopyalanmıştı; 2.0'ın aracıyla yeniden hesaplanabilir (aşağıda, "Sonuçlar").

## Nasıl yapılır

1. **Tahtayı bas:** `2.0` klasöründe `.venv\Scripts\python scripts\tahta.py`. Çıktı `data\tahta\tahta.pdf` (A4, git
   dışı). Yazdırırken ölçek %100 ("gerçek boyut") olmalı, "sayfaya sığdır" kapalı. Ekranda tahtanın üstünde ince
   açık çizgiler görünebilir; görüntüleyicinindir, dosyada yoktur (aşağıda, "Önemli işlevler"). Kâğıda bak.
2. **Cetvelle ölç:** 5 kareyi yatayda ve dikeyde ölç. İkisi eşit olmalı (fark en çok 0,5 mm). Eşit değilse yazıcı
   bir yönü germiştir, yeniden bas. 150 mm'den farklı çıkması kalibrasyonu etkilemez (aşağıda). Yine de not edilir,
   çünkü tahta ölçü aleti olunca gerekecek.
3. **Düz bir yüzeye sabitle.** Karton yetmez: 2 Aralık'taki karton ~2–3 mm bükülmüştü ve kalibrasyonu bozdu
   (aşağıda, "Sonuçlar"). Seçilen yol (sahibinin önerisi, 2026-12-03): kâğıt düz bir yüzeye bantlanır, drone elde
   gezdirilir. 1.0'da da böyleydi; o tahta düz ölçüldü (en çok 0,45 mm).
   - Yüzey: kapı, dolap yanı, ayna ya da pürüzsüz bir duvar. Cam pencere olmaz: arkadan gelen ışık kâğıdı geçer.
   - Önce üst kenarı bantla, kâğıdı aşağı doğru sıvazla, sonra alt kenarı ve yanları. Dört kenar boydan boya bantlı,
     kâğıt gergin ve dalgasız olsun. Bant desenin dışında, kâğıdın boş kenarında kalsın.
   - Tahtanın ortası göğüs hizasında olsun; drone karşısında rahat tutulur.
   - Düzlüğü dene: çelik cetveli kenarıyla kâğıda koy (boyuna, enine, çaprazlama) ve yandan bak. Altında boşluk
     olmamalı; varsa başka bir yer seç.
   - Öbür yol: kâğıt cama ya da fayansa yapıştırılır ve tahta elde gezdirilir, drone masada durur. O zaman tahta yatık
     da tutulabilir. Yapıştırıcı kuruyunca kâğıt yeniden ölçülür: ıslak yapıştırıcı germiş olabilir.
4. **Drone'u ve odayı hazırla:**
   - Drone açık, motorlar kapalı; istersen pervaneleri çıkar. Gimbal düz (0°); kamera kipine dokunma. Kumanda ve
     telefon bağlı, köprü açık; dizüstü telefonun erişim noktasında.
   - Dizüstünde çekim penceresini aç ([CEKIM](CEKIM.md)): `.venv\Scripts\python scripts\cekim.py <telefonun IP'si>`.
     Önizleme, gimbal düğmeleri ve kayıt düğmeleri orada. Dizüstünü önizlemeyi görebileceğin yere koy.
   - Oda aydınlık; ışık yandan gelsin. Tahtaya senin ve drone'un gölgesi düşmesin, lamba yansımasın.
   - Tahtanın önünde ~2 × 2 m boş yer. Yere iki bant: tahtadan 0,7 m ve 1,3 m.
5. **İki kayıt al:** önce yakın, sonra uzak (6. adım). Her kayıt pencerede "Kaydı başlat" düğmesiyle başlar,
   duruşlar bitince "Kaydı bitir" düğmesiyle biter. İki ayrı kayıt: biri bozulursa yalnız o yinelenir. Kayıt
   sürerken pencere hangi bölgede ve hangi eğiklikte duran görünüm toplandığını gösterir.
6. **Drone'u gezdir.** Kurallar:
   - Drone'u gövdesinden iki elle tut; kamera başlığına ve gimbale dokunma.
   - Her duruşta 2 s kımıldama ("bir bin, iki bin"); dirseklerini gövdene daya. Sonra yavaşça sonrakine geç. Araç
     yalnız duran kareleri kullanır.
   - Drone'un arkasındasın, onunla aynı yöne bakıyorsun: görüntünün solu senin solun. Tahtayı görüntünün soluna
     getirmek için drone'u sağa, üstüne getirmek için aşağı kaydır.
   - Gimbal kamerayı hep düz tutar: drone'u elle yukarı aşağı eğmek ya da yana yatırmak kamerayı eğmez. Bu yüzden:
     - **sol kenar geride:** drone'u sağa kaydır ve tahtaya doğru döndür (kamera gövdeyle döner); sağ kenar için
       sola;
     - **üst kenar geride:** drone'u tahtanın altına indir, kamerayı pencerenin düğmesiyle yukarı çevir (+20°); alt
       kenar için drone'u yukarı kaldır, kamerayı aşağı çevir (−45°);
     - tahtayı görüntüde yan yatırmak olmaz; gerekmiyor.
   - 45° için yana kayma tahtaya uzaklığın ~0,7 katı: 0,7 m'de ~0,5 m, 1,3 m'de ~0,9 m.
   - 1.0'ın çekiminde gimbal −53° ile +56° arasında eğdirilmişti. 2.0'ın köprüsü yukarıyı +20°'de sınırlıyor
     (`DroneLink.kt`); 2026-12-03 çekimi +20°'yle yapıldı ve yetti.

   **Kayıt 1, yakın (0,7 m).** Mercek bozulması kenarlarda görünür. Gimbal 0°, drone tahtanın karşısında:
   - **1:** tahta görüntünün ortasında.
   - **2–9:** tahta görüntünün sol üst köşesinde, üst kenarın ortasında, sağ üst köşesinde, sağ kenarın ortasında, sağ
     alt köşesinde, alt kenarın ortasında, sol alt köşesinde, sol kenarın ortasında. Tahtanın dış köşesi görüntünün
     köşesine değsin; bir kısmı dışarı taşabilir.
   - **10–11:** tahta ortada, 45° eğik: sol kenar geride, sonra sağ kenar geride.
   - **12–13:** tahta ortada, 30–45° eğik: üst kenar geride, sonra alt kenar geride. Sonra gimbal yeniden 0°.

   **Kayıt 2, uzak (1,3 m).** Odak uzaklığını eğik görünümler belirler. Tahtanın bütünü görüntünün içinde:
   - **1:** ortada, düz.
   - **2–3:** ortada, 45° eğik: sol kenar geride, sağ kenar geride (drone ~0,9 m yana kayık ve dönük).
   - **4–5:** ortada, ~30° eğik: üst kenar geride, alt kenar geride (drone ~0,6 m aşağıda ya da yukarıda).
   - **6–9:** gimbal 0°, kamera düz; tahta görüntünün dört çeyreğinde (sol üst, sağ üst, sağ alt, sol alt).
   - **10–13:** dört çeyrek yeniden, bu kez drone yana kayık ve dönük (sol ya da sağ kenar geride).
   - **14 (isteğe bağlı):** 2 m'de ortada, düz, 3 s. Tahta orada küçük kalır ve okunmayabilir; okunmazsa kayıp yok.
7. **Kalibre et:** `.venv\Scripts\python scripts\kalibre.py <kayıt> [<kayıt> ...]`. Birden çok kayıt birlikte
   kullanılabilir (aynı görüntü boyunda). Sonuç iyiyse `--yaz` ile `kalibrasyon\mini3-01_1280x720.json` dosyasına
   yazılır. İyi sonuç: odak uzaklığının belirsizliği ±5 px civarı, doğrulama hatası kalibrasyonunkine yakın. Bunlar
   tahtanın düz olduğunu denetlemez; sonucu bağımsız ölçütlerle de sına (aşağıda, "Sonuçlar"):
   - tahta serbest kalibrasyonla tahtanın düzlüğü (en çok ~0,5 mm);
   - odağın bozulma modeline duyarlılığı ve yakın, uzak kaydın ayrı odağı;
   - çekül denemesi; 1.0'ın kaydıyla karşılaştırma (960–964 px).

Kayıt oda görüntüsü içerir, depo dışında kalır. Kalibrasyon dosyasında yalnız sayılar var, depoya girer.

## Girdi ve çıktı

- **Girdi:** bir kayıt (video). Tahtanın tanımı kodda: 6 × 9 kare, kare 30 mm, işaret 22,5 mm, `DICT_5X5_100`.
- **Çıktı:** ekrana Markdown özet; `--yaz` ile bir JSON dosyası. JSON'da şunlar var:
  - drone, kayıt, tarih ve görüntü boyutu;
  - fx, fy, cx, cy (piksel);
  - bozulma: k1, k2, p1, p2, k3 (OpenCV sırası);
  - hatalar (piksel), görünüm sayısı ve kapsama.
- **Bir kalibrasyon bir görüntü boyutu içindir.** Canlı akış 1280 × 720. Başka çözünürlük ya da video kipi ayrı
  kalibrasyon ister; bu yüzden dosya adı boyutu taşır.

## Nasıl çalışır

```mermaid
flowchart LR
    kayit["Kayıt"] --> kareler["Her 3. kare"]
    kareler --> kose["Tahta köşeleri (ChArUco)"]
    kose --> duran["Duran kareler: ≤ 1,5 px kayma"]
    duran --> secim["Seçim: bölge × eğiklik, gruptan ≤ 5, toplam ≤ 120"]
    secim --> kalib["Kalibrasyon"]
    secim --> dogrula["Her 5. görünüm doğrulamaya"]
    kalib --> dogrula
    dogrula --> cikti["Özet, JSON"]
```

- **ChArUco:** bir satranç tahtası; beyaz karelerinde numaralı ArUco işaretleri var.
  - Satranç köşeleri piksel altı kesinlikte bulunur.
  - İşaretler hangi köşenin hangisi olduğunu söyler. Bu yüzden tahtanın bir kısmı görünse de yeter.
  - Görüntünün kenarları ve köşeleri de böyle kaplanır; bozulma en çok oradadır.
- **Duran kareler:** kamera satırları üstten alta sırayla okur (kayan deklanşör). Kayan tahta bu yüzden eğri ve
  bulanık çıkar.
  - Her 3. kareye (saniyede 10) bakılır.
  - En az 15 köşe, 100 ms önceki bakılan karede de görünmeli ve en çok 1,5 px kaymış olmalı. O kare görünüm sayılır.
  - Elde tutulan tahta ~1 px titrer. 1,5 px kayma, okuma süresince (~20–30 ms) ~0,4 px eğrilik demek.
- **Seçim:** ardışık duran kareler neredeyse aynıdır. Hepsi alınırsa bir duruş fazla ağırlık kazanır.
  - Görünümler iki şeye göre gruplanır: tahtanın ortası görüntünün 3 × 3 bölgesinden hangisinde ve tahta hangi yöne
    eğik (iki eksende geri, düz, ileri).
  - Her gruptan en çok 5 görünüm alınır: en çok köşeliler, aynı kayıtta birbirinden en az 1 s ayrı (aynı duruşun
    kopyası olmasın). En çok 120 görünüm; bölgeler sırayla dolaşılır ki hepsinden gelsin.
  - İlk sürüm gruptan tek görünüm alıyordu. Gerçek çekimlerde 10–16 görünüm kaldı, odak uzaklığı ±14–18 px belirsiz
    çıktı ve iki çekim birbirini tutmadı (2026-12-02; aşağıda, "Sonuçlar").
- **Eğiklik:** tahta düzleminden görüntüye homografi bulunur. Son satırı, her tahta noktasının kameraya uzaklığıyla
  orantılıdır. Tahtanın bir ucu ötekinden %8'den çok uzaksa tahta o yöne eğik sayılır.
- **Kalibrasyon (OpenCV `calibrateCameraExtended`):** köşelerin görüntüdeki yeriyle tahtadaki yeri eşleşir. Bu
  eşleşmelerden iç parametreler, bozulma ve her görünümde tahtanın duruşu birlikte bulunur (en küçük kareler).
  Değerlerin belirsizliği de (standart sapma) hesaplanır.
- **Doğrulama:** her 5. görünüm ayrılır, kalibrasyon onları görmez. Ayrılan görünümlerde tahtanın duruşu bulunur ve
  köşeler yeniden izdüşürülür. Hata kalibrasyonunkine yakınsa model ezber değildir.
- **Tahtanın gerçek boyu sonucu değiştirmez:** büyük basılmış bir tahta, tasarlanan boydaki tahtanın biraz daha
  yakından görünüşüyle aynı görüntüyü verir. İç parametreler aynı çıkar. Sonucu bozan, tahtanın bir yönde ötekinden
  fazla gerilmesi ya da bükülmesidir; cetvelle iki yönde ölçmek bunu yakalar.
- **Seçilmeyenler:**
  - Düz satranç tahtası: tahtanın tamamı görünmeli, görüntünün kenarlarını kaplamak zorlaşır.
  - Balık gözü modeli (`cv2.fisheye`): görüş açısı ~67°; standart model yeter.
  - Bozulmayı yok saymak: bozulma küçük ama sıfır değil (aşağıda, "Sonuçlar"); temiz çekimle kesinleşecek.

## Önemli işlevler

- **`calibration.board()`, `board_rectangles()`:** tahtanın tanımı ve siyah yerleri: mm cinsinden 423 dikdörtgen
  (27 kare ve işaretlerin bitleri). `tahta.py` bunları tek bir çizim (vektör yolu) olarak A4'e tasarlanan ölçüde
  koyar: 180 × 270 mm, yanında 100 mm'lik bir çizgi.
  - Neden resim değil: ilk sürümde tahta 600 dpi'lik bir resimdi. Yazıcı resmi kendi çözünürlüğüne yeniden
    örnekler; çizimde buna gerek kalmaz, kenarlar keskin basılır. Boy da tam çıkar (180 mm → 179,999 mm), PDF
    420 KB'den 37 KB'ye iner.
  - Ekrandaki ince çizgiler: Edge, PDF'te tahtanın üstünde 1 piksellik açık çizgiler gösterdi. Önce resimde, sonra
    çizimde de çıktılar. Kaynakları görüntüleyicidir: sayfayı ekrana parça parça (döşeme döşeme) çizer, çizgiler
    döşemelerin sınırlarıdır. Kanıtı:
    - Aralıkları eşit (334 piksel); karelerin ortasından geçerler, tahtanın hiçbir kenarına denk gelmezler.
    - Dosyada yoklar: resim sürümündeki resim PNG ile piksel piksel aynıydı, çizim sürümündeki yol tek parça.
- **`calibration.detect(gray, detector)`:** köşeleri (N × 1 × 2) ve numaralarını (N × 1) verir. Biçimi sabitler,
  çünkü OpenCV 5.1 numaraları düz dizi olarak verir, 4.x N × 1 veriyordu.
- **`calibration.views(rec)`:** kayıttan duran kareler.
- **`calibration.select(candidates, size)`:** çeşitli görünümler.
- **`calibration.calibrate(chosen, size)`:** kalibrasyon ve doğrulama; `Calibration` döndürür.
- **`calibration.report`, `to_json`, `main`:** özet, dosya ve komut satırı.

## Ayarlar

Yok. Sabitler kodda:

| Sabit | Değer | Anlamı |
|---|---|---|
| `SQUARES` | 6 × 9 | Tahtadaki kare sayısı (40 iç köşe). Satır sayısı tek: OpenCV çift satırlı tahtalarda deseni başka çizer |
| `SQUARE_MM`, `MARKER_RATIO` | 30 mm, 0,75 | Kare ve işaret kenarı (işaret 22,5 mm) |
| `DICTIONARY` | `DICT_5X5_100` | ArUco sözlüğü; tahtada 27 işaret var |
| `EVERY` | 3 | Her 3. kareye bakılır (saniyede 10) |
| `MIN_CORNERS` | 15 | Görünümde en az bu kadar köşe |
| `STILL_PX` | 1,5 px | Duran tahta: 100 ms'de en çok bu kadar kayma |
| `MAX_VIEWS` | 120 | Kalibrasyona giren en çok görünüm |
| `PER_GROUP` | 5 | Bir gruptan (bölge × eğiklik) en çok görünüm |
| `SPACING` | 30 kare (1 s) | Aynı kayıtta bir gruptan alınan görünümler arası en az uzaklık |
| `CELLS` | 3 × 3 | Seçimde görüntünün bölgeleri |
| `TILT` | 0,08 | Bir ucu ötekinden %8 uzak tahta eğik sayılır |
| `COVERAGE_GRID` | 8 × 5 | Kapsama: köşe düşen hücrelerin payı |
| `HOLDOUT_EVERY` | 5 | Her 5. görünüm doğrulamaya ayrılır |
| `FOLDER` | `kalibrasyon/` | Kalibrasyon dosyalarının klasörü (depoda) |

## Hata durumları

| Durum | Davranış |
|---|---|
| Kayıtta video yok | "kayıtta video yok"; çıkış kodu 1 |
| 10'dan az görünüm | "tahta yeterince görünmedi: …"; çıkış kodu 1, kalibrasyon yapılmaz |
| Çözülemeyen paket | Ondan sonraki kare bir öncekiyle karşılaştırılmaz (bozuk olabilir) |
| Ayrılan görünümde tahtanın duruşu bulunamadı | O görünüm doğrulamaya girmez; hiçbiri kalmazsa doğrulama hatası "—" |
| Köprünün hello'sunda drone adı yok | Dosya adı `drone_…`. Addaki harf, rakam, `-` ve `_` dışındaki işaretler `_` olur |
| Birlikte verilen kayıtların görüntü boyu farklı | "kayıtların görüntü boyları farklı"; çıkış kodu 1. Bir kalibrasyon bir boy içindir |

## Testler

`tests/unit/test_calibration.py`, 6 test, ~5 s. Testlerin çoğu bilinen bir kamera kullanır: 960 × 540, fx 690, fy 688,
cx 483, cy 266, fıçı bozulması. Bu kamera tahtayı 15 farklı duruşta çizer. Her alt pikselin ışını tahta düzlemiyle
kesiştirilir; 2 × 2 alt örnek ve hafif bulanıklık var, gerçek bir kamera gibi.

- **Baskıdaki çizim:**
  - Dikdörtgenler mm başına 8 pikselle çizilir; sonuç OpenCV'nin tahta görüntüsüyle kenarlarda en çok 2 piksel
    (0,25 mm) farklıdır. Kareler ve işaret bitleri yerindedir; aynalanmış tek bir işaret binlerce piksel fark verir.
  - Çizimde 40 köşe bulunur, tasarlanan mm'deki yerinde.
- **Bilinen kamera geri bulunur:**
  - Odak ve merkez, bildirilen belirsizliğin 4 katı içinde (gerçekte 0,1–1,2 katı). Odak %0,5, merkez 5 px içinde.
  - Bozulmanın kaydırması görüntünün her yerinde gerçeğinden 1 px'ten az farklı (gerçekte en çok 0,7 px).
  - Hata 0,3 px'ten az (gerçekte 0,13 px); ayrılan görünümlerde de (0,08 px).
  - Görüş açısı bozulmayla bulunuyor: bilinen kamerada ileri izdüşümle bulunanla aynı, 72,7°. Bozulmasız formül
    69,6° derdi.
- **Seçim:**
  - 81 grupta 1 s arayla altışar görünüm: gruptan en çok 5, toplam 120, her bölgeden 13 ya da 14.
  - Aynı gruptan önce en çok köşeliler alınır. Aynı kayıtta 1 s'den yakın olan aynı duruşun kopyası sayılır; başka
    kayıttaki aynı numaralı görünüm kopya değildir.
  - Köşeleri bir doğru üstünde olan görünümde eğiklik bulunamaz; görünüm düz sayılır.
- **Kayıttan duran kareler:** tahta durur, sonra karede 4 px kayar, sonra başka bir duruşta durur. Yalnız duran
  kareler görünüm olur. Çözülemeyen paketten sonraki kare görünüm olmaz; videosuz kayıtta görünüm yok.
- **Komut satırı:** H.264'e sıkıştırılmış kayıttan kalibrasyon. Özet ekrana yazılır; dosya yalnız `--yaz` ile, adı
  hello'daki drone adından. Tahtasız ya da videosuz kayıtta çıkış kodu 1. İki kayıt birlikte kullanılabiliyor; görüntü
  boyları farklı iki kayıt kullanılamıyor.

## 25010

- **İşlevsel uygunluk (doğruluk):** sentetik testte bilinen kamera bulunuyor. Gerçek kalibrasyonda iki ölçü var:
  yeniden izdüşüm hatası ve doğrulama görünümlerindeki hata. Sıkıştırılmış videoda iyi bir kalibrasyon 0,5 px'in
  altında beklenir. Düşük hata tek başına yetmez: 2 Aralık çekimi 0,39 px'le yanlıştı (bükük tahta); bağımsız bir
  sınav gerekir (çekül denemesi).
- Kalibrasyon raporu Faz 3'ün çıkış ölçütlerinden biri ([PLAN](../PLAN.md)).

## Sonuçlar

**2026-12-03 çekimi: geçerli.** Mini 3, 1280 × 720, kamera `VIDEO_NORMAL`.
- Kâğıt (6 × 9 kare, kare 30 mm) düz bir yüzeye bantlıydı, drone elde gezdirildi.
- Gimbal PC'deki çekim penceresinden eğildi; kayıtlarda −47° ile +20° arasında (yukarıda köprünün sınırı). Pencere o
  gün depo dışında geçici bir araçtı; aynı gün testleriyle depoya alındı ([CEKIM](CEKIM.md)).
- Kayıtlar: `20261203_144650_834` (yakın, tahta ortanca 0,84 m) ve `20261203_145752_099` (uzak, ortanca 1,45 m).

| | Kayıt 1, yakın | Kayıt 2, uzak | İkisi birlikte (dosyadaki) |
|---|---|---|---|
| Duran görünüm | 1695 | 3377 | 5072 |
| Seçilen | 67 + 16 doğrulama | 60 + 15 doğrulama | 83 + 20 doğrulama |
| Kapsama | %92 | %70 | %92 |
| Hata / doğrulama | 0,18 / 0,18 px | 0,17 / 0,18 px | 0,18 / 0,19 px |
| fx / fy | 962,4 / 960,5 px (±1,1) | 942,8 / 941,5 px (±2,5) | 963,0 / 961,1 px (±1,0) |
| cx / cy | 642,6 / 370,5 px | 640,8 / 359,0 px | 642,4 / 370,7 px |
| Kenardaki kayma, sol / sağ | 6,8 / 7,0 px | 15,1 / 15,0 px | 6,8 / 7,1 px |
| Yatay görüş açısı | 66,7° | 67,1° | 66,6° |

- **Tahta düz:** tahta serbest kalibrasyonda düzlemden sapma en çok 0,21 mm, kubbe yok. Tahtanın biçimi serbest
  bırakılınca odak neredeyse aynı (962,5'e karşı 961,6 px); 2 Aralık'ta bu fark 85 px'ti.
- **Odak sağlam:** bozulma modeli değişince (bozulmasız, yalnız k1, k1 + k2, tam) 961–966 px; yeniden örneklemede
  ±2,1 px.
- **Uzaklık odağı değiştirmiyor:** bozulma sabit tutulunca uzak görünümlerle (≥ 1,2 m) odak 962,7 px, yakındakiyle
  aynı.
- **Kayıt 2 tek başına zayıf:** görüntünün iki sütununa köşe düşmedi, "üst kenar" eğikliği hiç yok. Odak bozulmayla
  karışıyor: modele göre 945–971 px. Kayıt 1'le birlikte sonuç Kayıt 1'inkiyle aynı.
- **Öteki tahminlerle:** 1.0'ın 28 Ekim kaydı 963,5 px (fark 0,5 px). 2 Aralık'ın kavisi hesaba katılınca 954–958 px.
  Nested uçuşta 952–957 px buluyor.
- **Çekül denemesi:**
  - 31 Ekim uçuşunun kenarları (7) bu kalibrasyonla tam düzleşiyor: 0,79'dan 0,31 px'e; en düz, bozulmanın 1,0 katında.
  - 27 Kasım'ın ekran kenarları her tahtada olduğu gibi daha zayıf bozulma istiyor (0,1–0,2 katı). Üç ayrı tahta aynı
    ~7–9 px'i bulduğuna göre ayrılık büyük olasılıkla o kayıttaki kenarlardan; açık soru.
- **Bozulma küçük:** kenarda ~7 px, Nested'in girişinde (504 px) ~3 px. Kareleri düzeltme adımı gereksiz (Faz 3,
  madde 6, 2026-12-05): bozulması giderilmiş karelerle Nested'in sonucu belirgin değişmedi ([MOTOR](MOTOR.md),
  "Kamera bilgisi verilirse").
- **Nested'e nasıl verilir** (2026-12-05, sahibinin kararı): kalibrasyon Nested'in bulduğu kameranın yerine geçmez;
  onun odağını ±%10'a kırpar. Normal bakışta Nested'in odağı kalibrasyondan en çok %4 sapıyor, yere dik bakışta %42.
  Dosya `calibration.find(drone adı, görüntü boyu)` ile bulunur ([MOTOR](MOTOR.md), "Kamera bilgisi verilirse").
- **Çekimden dersler** (sahibinin deneyimi; ayrıntı "Bilinen sınırlar"da):
  - 1,3 m'de eğik tahta zor sezildi; çoğu görünüm için yaklaşmak ve drone'u indirmek gerekti.
  - Yukarıdan bakış (−45°) zor kabul edildi, büyük olasılıkla ışık yüzünden. Alttan bakış (+20°) ve yatay eğiklik
    sorunsuzdu.
  - Öteki adımlar kolaydı.

**2026-12-02 çekimi geçersiz: tahta bükük.** Mini 3, 1280 × 720; kayıtlar `20261202_195451_861` (yakından, ~0,7 m) ve
`20261202_200827_024` (uzaktan, ~1,5 m). Tahta cetvelle ölçülmüştü: 100 mm'lik çizgi 100 mm, kare 30 mm, beş kare iki
yönde 150 mm. Ama yapıştırıldığı karton düz değilmiş. Sayılar kullanılmaz; kalibrasyon dosyası depodan çıkarıldı
(2026-12-03; `data\kalibrasyon_gecersiz\`'te, git dışı).

| | Tahta düz kabul edilince (geçersiz) | Tahtanın kavisi hesaba katılınca (geçici tahmin) |
|---|---|---|
| Hata / doğrulama | 0,39 / 0,38 px | 0,23–0,25 / 0,23–0,25 px |
| fx / fy | 1043,5 / 1037,7 px | 954–956 / 951–953 px |
| Kenardaki kayma (bozulma) | ~31 px, yastık biçiminde | 8–9 px; düz kenarlara göre 2–3 px |
| Yatay görüş açısı | 60,6° | ~67° |

Nasıl anlaşıldı (2026-12-03):
- **Çekül denemesi:** gerçekte düz olan kenarlar görüntüde de düz olmalı. Kalibrasyonun "burada bükülmüş görünmeli"
  dediği kenarlar başka kayıtlarda düzeltmesiz hâlde düzdü; kalibrasyonla düzeltilince büküldüler. Sayı, kenarın
  düzlükten sapmasının ortancası:
  - 27 Kasım masa testi, dizüstü ekranın çerçevesi: 563 kenar; düzeltmesiz 0,53 px, kalibrasyonla 1,42 px.
  - 31 Ekim ve 5 Kasım uçuşları, oda kenarları: 30 ve 56 kenar; en düz, kalibrasyonun bozulmasının 0,1–0,2 katında.
  - Yöntemin sağlaması: uçuş kareleri kalibrasyonun bozulmasıyla yapay olarak bükülünce yöntem 1,2 katı buldu.
- **Kamera değişmemiş:** telemetride üç günde de kamera `VIDEO_NORMAL` kipinde. Kuşku tahtaya düştü.
- **Tahta serbest kalibrasyon** (`cv2.calibrateCameraRO`: köşelerin 3B yeri de bulunur; tahtanın bütünü görünen 76
  görünüm): tahtanın ortası köşelerine göre ~2–3 mm kabarık, bir kubbe gibi (düzlemden sapma RMS 0,8 mm, en çok
  1,7 mm). Hata 0,34'ten 0,20 px'e düştü; fx ≈ fy çıktı (958,6 / 958,2), kare pikselde beklenen bu.
- **Kubbe iki kayıtta aynı** (her kayıtta ayrı tahta serbest kalibrasyon, 2026-12-03): yakından 2,1 mm ve fx 955 px,
  uzaktan 1,9 mm ve fx 966 px. Karton çekim boyunca biçimini korumuş. Kayıtlar, tahtanın biçimini hesaba katan bir
  yöntemle kullanılabilir; ama araç bunu yapmıyor ve yöntemin kendi payı var: düz 1.0 tahtasında bile odağı %0,8
  kaydırdı (964 → 972 px). Tahta düz sanılınca uzaktan kayıt tek başına 1133 px veriyor.
- **Kavisli tahta:** tahtaya yalnız 3 parametreli düzgün bir kavis izin verildi; böyle bir kavis bozulmayı yutamaz.
  Kavis 3,0 mm; hata 0,39'dan 0,25 px'e, doğrulamada 0,38'den 0,25 px'e düştü; fx 956 px.
- **Düz tahta kalibrasyonu neden yanılttı:** bükük bir tahta, düz bir kameraya bozulmuş gibi görünür. Düz kabul edilen
  tahtanın bu görüntüsü merceğe yüklendi: sahte bir yastık bozulması ve %9 uzun bir odak.
- **Denetimler neden kaçırdı:** doğrulama görünümleri ve yeniden örnekleme yalnız rastgele hatayı ölçer. Hepsi aynı
  bükük tahtayı gördüğü için her görünümde aynı olan bu hatayı göremezler. Onu bağımsız bir ölçüt, gerçekte düz
  kenarlar yakaladı.
- **Öteki tahminlerle:** Nested 31 Ekim uçuşunda odağı 952–957 px buluyor; gimbal taramaları 885–980 px
  ([OLCUM](OLCUM.md)). Düzeltilmiş tahminle uyumlu, 1043 px'le değil.
- **Kalan belirsizlik:** odak, bozulmanın nasıl modellendiğine göre 929–956 px arasında (bozulmasız 929, yalnız k1
  946, tam 954). Bozulma küçük, ama kesin değeri tahtayla düz kenarlar arasında ayrışıyor (kenarda 8–9 px'e karşı
  2–3 px).
- **Öneri:** çekim sert ve düz bir tahtayla yinelenir (sahibinin kararı bekleniyor). Bozulma küçük olduğu için
  kareleri Nested'e girmeden düzeltme adımı büyük olasılıkla gerekmiyor; temiz çekimden sonra kesinleşir.
- **İlk seçim (gruptan tek görünüm) de zayıftı:** her kayıttan 10–16 görünüm bırakıyordu; seçim grup başına 5'e
  çıkarıldı. Bu düzeltme geçerli; tahtanın bükülmesinden bağımsız.

**1.0'ın 28 Ekim kaydı yeterli (2026-12-03, sahibinin önerisi).** Kayıt `20261028_174449_299`, 1.0'dan taşınırken
2.0'ın kayıtlarına kopyalanmıştı.
- Aynı drone (`mini3-01`), 1280 × 720, kamera `VIDEO_NORMAL`; ~7,6 dakika.
- Tahta 1.0'ınki: A4, 5 × 7 kare, işaret/kare 22/30, `DICT_5X5_100`, kare 28 mm (30 mm tasarlanmış, yazıcı
  küçültmüş). Tahta duvardaydı, drone elde gezdirildi; uzaklık ~0,5 m.
- 2.0'ın aracı, tahtanın tanımı geçici bir betikte değiştirilerek çalıştırıldı; araçta tahta seçeneği yok.

| | 2.0'ın aracı (tahta düz) | Tahtanın biçimi hesaba katılınca | 2 Aralık, kavisli tahta (geçici) |
|---|---|---|---|
| Görünüm | 52 + 13 doğrulama (884 duran kareden) | aynı | — |
| Hata / doğrulama | 0,29 / 0,30 px | 0,18 / 0,18 px | 0,23–0,25 px |
| fx / fy | 963,5 / 965,3 px (±3,6; yeniden örneklemede ±6,3) | 966,7 / 967,2 px (±3,8) | 954–956 / 951–953 px |
| cx / cy | 649 / 336 px | 632 / 361 px | 634–636 / 357–370 px |
| Kenardaki kayma, sol / sağ | 4 / 14 px | 9 / 8 px | 10–12 / 8–9 px |
| Yatay görüş açısı | 66,5° | 66,3° | 66,8–66,9° |

- **Tahta düz:** tahta serbest kalibrasyonda düzlemden sapma RMS 0,22 mm, en çok 0,45 mm; kubbe yok (orta ile köşeler
  arasında 0,08 mm). Sapma dağınık: baskının ve kâğıdın pürüzü. 2 Aralık kartonunda kubbe 2–3 mm'ydi.
- **Odak modele duyarsız:** bozulma hiç hesaba katılmasa da 961,1 px; yalnız k1'le 960,8, tam modelle 961,4 px. Hata
  0,31'den yalnız 0,29 px'e iniyor; bozulma küçük ve odak sağlam. 2 Aralık'ın düz sanılan bükük tahtasında odak modele
  göre 989–1044 px arasında oynuyordu.
- **Odak iki ayrı tahtada %1 içinde:** bu kayıtta 963–967 px. 2 Aralık'ın düzeltilmiş tahmini 954–958 px, Nested
  uçuşta 952–957 px buluyor. Bu kayıtta tahta ~0,5 m'deydi, DJI'a göre odaklama 1 m'den başlıyor; farkın bir kısmı
  bundan olabilir. 1.0'ın kendi sonucu da benzer (962 px); 1.0'ın ölçümlerine güvenilmediği için yeniden hesaplandı.
- **Çekül denemesi, bozulma:** 27 Kasım'ın ekran çerçevesinde (61–261 kenar) iki tahtanın bütün kalibrasyonları
  bozulmayı fazla düzeltiyor; kenarlar bozulmanın 0,1–0,3 katında en düz. Uçuşların az sayıdaki kenarında (5–9)
  0,7–1,3 katında en düz.
  - İki ayrı tahta aynı bozulmayı buluyor. Ayrılık tahtadan değil yöntemden geliyor; yeniden çekim büyük olasılıkla
    çözmez.
  - Bozulma her durumda küçük: kenarda en çok ~14 px, Nested'in girişinde (504 px) en çok ~5 px. Nested yalnız odağı
    ve merkezi kullanır.
- **28 mm mi, 30 mm mi:** kayıtta 28 mm (1.0'ın sonuç dosyası ve belgesi). Kare boyu iç parametreleri değiştirmez:
  kare 30 mm sanılınca odak, merkez ve bozulma aynı çıktı (fark 0,000002 px). Yalnız tahtanın uzaklığı ölçekle
  değişir: aynı görünümde 54,0 cm yerine 57,9 cm (%7). Tahta ölçü aleti olunca (Faz 3, madde 2) gerçek boy gerekir.
- **Zayıf yanları:**
  - Tahta küçük (köşeleri 112 × 168 mm) ve yakındı.
  - Görüntünün x ≈ 320–480 px şeridine hiç köşe düşmedi (kapsama %82).
  - Merkez noktası belirsiz: yeniden örneklemede yatayda ±8 px; modeller arasında 632–657 px.
- **Kullanmak için:** araca tahta seçeneği gerekir (tahta kodda sabit: 6 × 9). Sahibinin kararı bekleniyor.

## Bilinen sınırlar

- **Tahta düz olmalı:** araç tahtayı düzlem kabul eder ve bükülmüş tahtayı sezmez. 2 Aralık'ta ~3 mm bükük karton
  tahta odağı %9 uzun, bozulmayı yastık biçiminde gösterdi; hata yine 0,4 px'in altındaydı. Çekül denemesi ve tahta
  serbest kalibrasyon yakaladı (2026-12-03).
- **Menzil ~1,5 m:** işaretin bir hücresi ~3 mm. 1,5 m'de görüntüde ~2 px, 2 m'de ~1,5 px; daha uzakta okunmaz.
  Eğik tahtada sınır daha yakın: 2026-12-03'te 1,3 m'de eğik görünümler zor sezildi. Uzak kayıt için ~1,0–1,2 m;
  daha uzağı için daha büyük tahta (A3).
- **Eğik bakışın yönü** (sahibinin deneyimi, 2026-12-03):
  - **Sorunsuz:** yatay eğiklik (drone yana kayık ve tahtaya dönük) ve alttan bakış (gimbal +20°, drone tahtanın
    altında). Düğmede +45° yazıyordu; köprü yukarıyı +20°'de sınırlıyor, kayıtlarda en çok +20° var. Kolaylığın
    büyük bir nedeni bu: kamera az yukarı baktığı için tahta daha karşıdan, daha az eğik göründü.
  - **Zor:** yukarıdan bakış (gimbal −45°, drone tahtanın üstünde). İki olası neden: açı alttan bakışınkinin iki katı
    kadardı (−45°'ye karşı +20°; iki yön eşit açıda denenmedi) ve ışık: tavan ışığı o açıda lazer yazıcı
    mürekkebinde parlıyor, siyah kareler griye dönüp okunmuyor. Kollar yukarıdayken titreme de katkı yapabilir. Zor
    da olsa yakın kayıtta 271 duran görünüm toplandı.
  - Önlem: yukarıdan bakarken tavan ışığını kapatıp ışığı yandan vermek; ya da mat baskı (mürekkep püskürtmeli
    yazıcı).
  - Verideki ayrıntı: uzak kayıtta alttan bakışla hiç duran görünüm yok, yakın kayıtta 204 var. Bu açıdan değil
    uzaklıktan (bir önceki madde: 1,3 m'de eğik tahta zor seziliyor). Kamera en çok 20° yukarı baktığı için alttan
    eğik görünümde tahta görüntünün üst yarısına kayar; uzakta bu da zorlaştırmış olabilir.
  Uzak sahne için daha büyük tahta gerekmez: odak uzaklığı merceğin özelliğidir, sahnenin uzaklığına bağlı değil.
  Odaklamanın küçük etkisi kalkış tahtasıyla ölçek testinde ve Nested'in uçuştaki tahmininde görülür.
- **Tahta kodda sabit:** 6 × 9 kare, kare 30 mm. 1.0'ın tahtasıyla (5 × 7, 28 mm) çekilmiş kayıt için araç
  değiştirilmeli (2026-12-03'te geçici bir betikle yapıldı).
- **Görüntü boyutu ve kip:** kalibrasyon bir boyut ve video kipi içindir. DJI kipi değiştirirse (ör. dijital
  yakınlaştırma) geçersiz olur.
- **Odaklama:** kamera kendi odağını ayarlıyorsa, yakındaki tahtayla bulunan odak uzaklığı uzak sahnede biraz farklı
  olabilir.
  - DJI'a göre odaklama 1 m'den başlıyor; yakından kayıtta tahta ~0,7 m'deydi.
  - Uzak sahnede ölçülmedi. 10 cm'lik kaydırma testi ölçeği ayrıca denetleyecek.
- **Elde tutulan tahta ya da drone:** titreme yüzünden eşik 1,5 px. Kayan deklanşör modellenmez, yalnız duran kareler
  kullanılır.
- **k3 serbest:** az görünümle aşırı uydurabilir; doğrulama görünümleri bunu denetler.
- **İki tür görünüm birlikte gerekir:** yakından kenarlar (bozulma) ve uzaktan eğik (odak). 2 Aralık'ta iki kayıt tek
  başına birbirini tutmadı (1034 ve 1071 px); bükük tahta da buna katkıda bulunmuş olabilir.
- **Eğiklik ölçüsü uzaklığa bağlı:** tahtanın bir ucunun ötekinden %8 uzak olması, kısa kenarı boyunca 0,7 m'de ~18°,
  1,5 m'de ~42° eğiklik demek; uzun kenarı boyunca 12° ve 26°. Uzaktaki orta eğiklikler düz sayılır. Bu yalnız
  gruplamayı etkiler, görünümler yine kullanılır.
