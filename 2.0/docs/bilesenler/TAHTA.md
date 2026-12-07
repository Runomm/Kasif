# Kalkış tahtası ölçü aleti olarak (`kasif.board`)

## Ne için

Doğruluğu ölçmek için gerçek değer gerekir. Veri setlerinde gerçek konum hareket yakalamayla ölçülmüş; kendi
uçuşlarımızda ise yok. Kalkış tahtası (kalibrasyon tahtasının aynısı, ChArUco) yerde ya da duvarda durur; kamera onu
görünce kameranın tahtaya göre yeri milimetrelerle bulunur. Böylece drone'un gerçek yer değişimi ölçülür: durmada
kayma (DJI'ın konum tutması), yükselme, başa dönüş ([PLAN](../PLAN.md), "Ölçüm ve gerçek değer"; karar 0008).

Benzetme: yerdeki cetvel. GPS'in, DJI'ın hızlarının, barometrenin, ToF'un ve zincirin söylediği cetvelle
karşılaştırılır.

```mermaid
flowchart LR
    kayit["Kayıt: kareler + telemetri"] --> bul["Tahtayı bul (ChArUco köşeleri)"]
    bul --> yer["Kameranın tahtaya göre yeri (solvePnP, Mini 3'ün kalibrasyonu)"]
    yer --> ozet["Durma, başa dönüş, ToF farkı"]
```

## Girdi ve çıktı

- **Girdi:** kaynağın kareleri ([KAYNAK](KAYNAK.md)); kameranın kalibrasyonu (3 × 3 ve bozulma;
  [KALIBRASYON](KALIBRASYON.md)).
- **Çıktı:** `Sighting` listesi; tahtanın göründüğü her kare için: zaman (s, ilk kareye göre), köşe sayısı, kameranın
  yeri (`calibration.Place`: tahtanın ortasından x, y ve tahtaya dik uzaklık, mm; bakış açısı, °; yeniden izdüşüm
  hatası, px), o anın ToF'u ve barometresi.
- **Özetler:** `hover` (bir aralıkta yatay ve dikey oynama, mm), `shift` (iki aralığın ortalama yerleri arasındaki
  fark, mm), `tof_offset` (ToF − tahtaya dik uzaklık).
- **Komut satırı:** `scripts/tahta_olc.py <kayıt> [--adim N] [--durma BAŞLA BİTİR] [--donus B1 S1 B2 S2]`; sonuç
  `data\analiz\tahta\<kayıt>.json` (git dışı; yalnız sayı, görüntü ve koordinat yok).

## Nasıl çalışır

1. Her `step`'inci kullanılabilir karede tahtanın köşeleri aranır (`calibration.detect`, ChArUco: köşe numaralı;
   tahtanın bir kısmı görünse de yeter).
2. En az 8 köşe bulunursa kameranın tahtaya göre yeri `solvePnP` ile (`calibration.place`). Yöntem OpenCV'nin olağanı
   (ITERATIVE): düz hedefe özel IPPE tam karşıdan bakışta ~2°'lik eğikliği ~1 cm'lik kaymayla karıştırdı
   ([KALIBRASYON](KALIBRASYON.md)).
3. Özetler bu yerlerin ortalaması ve oynaması. Yer değişimi tahtanın ekseninde verilir (x, y tahta düzleminde; uzaklık
   tahtaya dik): tahta yerdeyse uzaklık yüksekliktir.

Komut satırı kalibrasyon dosyasını kaydın drone adından (köprünün hello mesajı) ve görüntünün boyundan bulur. Kareler
belleğe alınmaz; kayıt baştan sona bir kez okunur.

## Önemli işlevler

- **`sightings(frames, matrix, distortion, step)`:** tahtanın göründüğü kareler.
- **`within(found, start, end)`:** bir zaman aralığındakiler.
- **`hover(found)`:** durmanın ölçüleri.
- **`shift(before, after)`:** başa dönüşte yer değişimi.
- **`tof_offset(found)`:** ToF'un tahtaya göre farkı.

## Ayarlar

Yok. Tahtanın tanımı ve en az köşe sayısı `kasif.calibration`'da (`SQUARES`, `SQUARE_MM`, `PLACE_CORNERS`).

## Hata durumları

| Durum | Davranış |
|---|---|
| Tahta yok ya da 8'den az köşe | Kare atlanır |
| Aralıkta iki görüşten az (durma, başa dönüş) | `ValueError` |
| ToF yok | ToF farkı nan |
| Kalibrasyon dosyası ya da görüntü yok (komut satırı) | İleti, çıkış kodu 1 |

## Testler

`tests/unit/test_board.py`, 3 test, ~0,3 s. Yapay kareler: yeri bilinen bozulmasız bir kameranın önündeki tahta
(`tests/conftest.py`, `BoardCamera`).
- Kamera 450 mm'de ortada, 10 mm sağda ve 500 mm'de: yer 1 mm içinde bulunuyor; görüntüsüz kare atlanıyor; adım.
- Durma, başa dönüş, aralık ve ToF farkı bilinen sayılardan.
- Komut satırı: sahte kayıtla durma ve başa dönüş yazılıyor; kalibrasyon yoksa çıkış kodu 1.

## 25010

- **İşlevsel doğruluk (ölçüm aracı olarak):** yeniden izdüşüm hatası ortancası 0,19–0,21 px (C, D). Dört doğrulama
  denemesi (baskı ölçeği, tekrarlanabilirlik ≤ 3 mm, bilinen kaydırmalar ±5 mm, menzil) sahibinin fiziksel
  denemelerini bekliyor (DURUM, Faz 3 madde 2).

## Ölçüm (2026-12-06; 4 Aralık'ın dış mekân kayıtları, iki karede bir)

Bileşen, 4 Aralık'ın geçici betiklerinin (`data\araclar\analiz_20261204\`) sonuçlarını yeniden üretti:

| Kayıt | Tahta | Sonuç |
|---|---|---|
| C (`20261204_164540_115`), 1 m'de 80 s durma | 2007 karede, hata 0,21 px | Yatayda std 0,9 cm (aralık 8,8 cm), dikeyde std 4,6 cm (aralık 17,1 cm); ToF − tahta ortanca −2,3 cm, \|fark\| p90 6,0 cm |
| D (`20261204_165344_682`), başa dönüş rotası | 932 karede, hata 0,19 px | Başta (0–28 s) ve sonda (190–211 s) arası: tahta düzleminde 2,5 cm, uzaklıkta +6,7 cm; ToF − tahta −2,1 cm |

C'nin yatay aralığı geçici betikte 9,2 cm'ydi: o, aralığı kaydın ilk ölçülen karesinden sayıyordu; bileşen ilk
kullanılabilir kareden sayar. Öteki sayılar aynı.

## Bilinen sınırlar

- **Tahta 2 Aralık'ın bükük kartonu:** ~2–3 mm kubbe; dış mekânda sorun olmadı (hata 0,2 px). Sert tahta gelince
  tekrarlanabilirlik denemesi yinelenir.
- **Menzil:** yukarıdan ~1,8 m'ye kadar okunuyor (işaret hücresi uzakta küçülüyor).
- **Dik bakışta yan konum:** tahtanın eğimiyle yan konumu birbirine karışıyor (p99 ~2 cm); ortalama alınınca küçülür.
- **Yer değişimi tahtanın ekseninde:** kuzey-doğuya çevirmek için tahtanın yönü gerekir (4 Aralık'ın betiği drone'un
  yönünden buluyordu); bileşen bunu yapmaz, gerekmedi.
