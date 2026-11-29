# Kamera kalibrasyonu (`kasif.calibration`, `scripts/tahta.py`, `scripts/kalibre.py`)

## Ne için

Görüntüden ölçü almak (derinlik, konum, harita) için her pikselin hangi yöne baktığı bilinmeli. Bunu kameranın iç
parametreleri ve mercek bozulması söyler:

- **Odak uzaklığı (fx, fy, piksel):** görüntünün ne kadar büyütüldüğü. Görüş açısını belirler.
- **Merkez noktası (cx, cy, piksel):** kameranın tam önüne bakan pikselin yeri; görüntünün ortasına yakındır.
- **Bozulma (k1, k2, k3 ve p1, p2):** mercek düz çizgileri, en çok kenarlarda olmak üzere büker. Fıçı bozulmasında
  kenarlar içe kavislenir.

Benzetme: gözlük numarası ölçmek. Mercek görüntüyü ne kadar büyütüyor ve nasıl büküyor?

- **Durum:** araç Faz 1'de bitti ve sentetik testlerle doğrulandı. Gerçek kalibrasyon (çekim ve rapor) Faz 3'ün ilk
  işi ([PLAN](../PLAN.md); sahibinin kararı, 2026-11-29). Neden beklemenin hata biriktirmediği PLAN'da yazılı.
- Faz 3'te kalkış tahtasıyla konum ölçmenin ön koşulu ([karar 0008](../karar/0008-olcum-ve-gercek-deger.md)).
- 1.0'ın kalibrasyonu kullanılmaz: 1.0 yalnız arşivdir; kalibrasyon yeniden yapılır.

## Nasıl yapılır

1. **Tahtayı bas:** `2.0` klasöründe `.venv\Scripts\python scripts\tahta.py`. Çıktı `data\tahta\tahta.pdf` (A4, git
   dışı). Yazdırırken ölçek %100 ("gerçek boyut") olmalı, "sayfaya sığdır" kapalı. Ekranda tahtanın üstünde ince
   açık çizgiler görünebilir; görüntüleyicinindir, dosyada yoktur (aşağıda, "Önemli işlevler"). Kâğıda bak.
2. **Cetvelle ölç:** 5 kareyi yatayda ve dikeyde ölç. İkisi eşit olmalı (fark en çok 0,5 mm). Eşit değilse yazıcı
   bir yönü germiştir, yeniden bas. 150 mm'den farklı çıkması kalibrasyonu etkilemez (aşağıda). Yine de not edilir,
   çünkü tahta ölçü aleti olunca gerekecek.
3. **Kartona yapıştır:** kâğıdı düz, sert bir kartona kabarcıksız yapıştır. Bükülen tahta düzlem olmaz, kalibrasyonu
   bozar.
4. **Drone'u hazırla:** drone masada, motorlar kapalı, gimbal düz (0°). Kumanda ve telefon bağlı, köprü açık.
5. **Kaydı başlat:** `.venv\Scripts\python scripts\kaydet.py <telefonun IP'si> --seconds 120`.
6. **Tahtayı gezdir:** tahtayı kameranın önünde ~30–80 cm uzakta tut. Görüntüyü telefondaki önizlemeden izle.
   - Görüntünün dört köşesine, dört kenarına ve ortasına götür. Tahtanın bir kısmı dışarıda kalabilir.
   - Kimi zaman yakın, kimi zaman uzak tut.
   - Sağa, sola, yukarı ve aşağı ~20–40° eğ.
   - Her duruşta 1–2 s kımıldamadan dur. Araç yalnız duran kareleri kullanır.
   - Tahtada ışık parlaması (yansıma) olmasın.
7. **Kalibre et:** `.venv\Scripts\python scripts\kalibre.py <kayıt adı>`. Sonuç iyiyse `--yaz` ile
   `kalibrasyon\mini3-01_1280x720.json` dosyasına yazılır.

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
    duran --> secim["Seçim: bölge × eğim, ≤ 40"]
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
  - Her gruptan en çok köşeli görünüm alınır. En çok 40 görünüm; bölgeler sırayla dolaşılır ki hepsinden gelsin.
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
  - Balık gözü modeli (`cv2.fisheye`): görüş açısı ~70°; standart model yeter.
  - Bozulmayı yok saymak: DJI canlı görüntüde bozulmayı zaten düzeltiyor olabilir, ama ölçmeden bilinemez. Ölçülen
    bozulma küçük çıkarsa bu da bir sonuçtur.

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
| `MAX_VIEWS` | 40 | Kalibrasyona giren en çok görünüm |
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

## Testler

`tests/unit/test_calibration.py`, 5 test, ~5 s. Testlerin çoğu bilinen bir kamera kullanır: 960 × 540, fx 690, fy 688,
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
- **Seçim:** 81 grup varken 40 görünüm seçilir, her bölgeden 4 ya da 5. Aynı gruptaki görünümlerden en çok köşelisi
  alınır. Köşeleri bir doğru üstünde olan görünümde eğiklik bulunamaz; görünüm düz sayılır.
- **Kayıttan duran kareler:** tahta durur, sonra karede 4 px kayar, sonra başka bir duruşta durur. Yalnız duran
  kareler görünüm olur. Çözülemeyen paketten sonraki kare görünüm olmaz; videosuz kayıtta görünüm yok.
- **Komut satırı:** H.264'e sıkıştırılmış kayıttan kalibrasyon. Özet ekrana yazılır; dosya yalnız `--yaz` ile, adı
  hello'daki drone adından. Tahtasız ya da videosuz kayıtta çıkış kodu 1.

## 25010

- **İşlevsel uygunluk (doğruluk):** sentetik testte bilinen kamera bulunuyor. Gerçek kalibrasyonda iki ölçü var:
  yeniden izdüşüm hatası ve doğrulama görünümlerindeki hata. Sıkıştırılmış videoda iyi bir kalibrasyon 0,5 px'in
  altında beklenir.
- Kalibrasyon raporu Faz 3'ün çıkış ölçütlerinden biri ([PLAN](../PLAN.md)).

## Sonuçlar

Henüz yok: Faz 3'ün başında, tahta basılıp çekim yapılınca buraya yazılacak. Karşılaştırma için iki kaba odak
değeri var (1280 genişlikte):

- Video–telemetri farkı ölçümündeki gimbal taramaları: 885–980 px, yatay görüş açısı ~66–72° ([OLCUM](OLCUM.md)).
- Nested'in kendi tahmini (2026-11-29 denemesi, 31 Ekim kaydı): 952–957 px. Aynı kayıtta gimbal taraması 885 px
  vermişti.

## Bilinen sınırlar

- **Görüntü boyutu ve kip:** kalibrasyon bir boyut ve video kipi içindir. DJI kipi değiştirirse (ör. dijital
  yakınlaştırma) geçersiz olur.
- **Odaklama:** kamera kendi odağını ayarlıyorsa, yakındaki tahtayla bulunan odak uzaklığı uzak sahnede biraz farklı
  olabilir. Mini 3'te bu ölçülmedi.
- **Elde tutulan tahta:** titreme yüzünden eşik 1,5 px. Kayan deklanşör modellenmez, yalnız duran kareler
  kullanılır.
- **k3 serbest:** az görünümle aşırı uydurabilir; doğrulama görünümleri bunu denetler.
