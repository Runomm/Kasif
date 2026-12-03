# Ölçüm aracı (`kasif.measure`)

## Ne için

Bağlantının ve zamanlamanın gerçekte nasıl davrandığını kayıtlardan ölçmek: gecikme, titreşim, kayıp, saat kayması,
kod çözme, video ile telemetri arasındaki zaman farkı. Faz 1'in çıkış ölçütü bunların ölçülmüş olmasını istiyor
([PLAN.md](../PLAN.md)). Önceki sayılar geçici betiklerden geliyordu; araç onları her zaman aynı biçimde yeniden üretir.

## Girdi ve çıktı

- **Girdi:** kayıt klasörleri (`paths.recordings`; [KAYIT](KAYIT.md)).
- **Çıktı:** her kayıt için bir `Report`; `markdown` onları üç tabloya çevirir:
  - bağlantı ve saat;
  - aralıklar ve kayıp;
  - çözme ve video–telemetri farkı.

`2.0` klasöründe:

```powershell
.venv\Scripts\python scripts\olc.py                       # bütün kayıtlar (~6 dk; her kare çözülür)
.venv\Scripts\python scripts\olc.py --hizli               # çözme ölçüsü atlanır (~1 dk)
.venv\Scripts\python scripts\olc.py 20261105_204347_039   # yalnız bu kayıt
```

Çıktı yalnız sayı içerir; görüntü yazılmaz.

## Nasıl çalışır

### Bağlantı, saat, aralıklar, kayıp, çözme

| Ölçü | Nasıl |
|---|---|
| Saat farkı | Her 10 s'lik pencerede gidiş-dönüşü en kısa saat örneği: yolda en az beklemiş olan en doğrusudur (canlı kaynaktaki gibi). |
| Saat kayması | Saat farkının zamana göre eğimi, milyonda bir (ppm). Artı: köprünün saati hızlı. En az bir dakikalık kayıtta. |
| Köprüden PC'ye gecikme | Karenin PC'ye vardığı an − köprüye vardığı an. Köprünün damgası saat farkıyla PC saatine çevrilir. |
| Titreşim | Ardışık karelerin ve telemetrilerin aralıkları: medyan, %5 ve %95 dilimleri. |
| Uzun aralık | 100 ms'den uzun kare aralığı; sayısı ve en uzunu. |
| Kayıp | Kayıp kare koruması paketlerin fişleri üzerinde çalıştırılır (çözmeden; [KORUMA](KORUMA.md)). 2.0 kayıtlarında köprünün sıra numarasındaki boşluklar da sayılır; yeni bağlantının (hello) başındaki boşluk sayılmaz. |
| Çözme | Her paket çözülür: hemen tek kare veriyor mu, hata var mı, ne kadar sürüyor ([COZUCU](COZUCU.md)). |

### Video ile telemetri arasındaki zaman farkı

Görüntü telemetriden daha uzun yoldan gelir (sıkıştırma, radyo, kumanda, USB). Bu yüzden bir kare, aynı anın
telemetrisinden daha geç damgalanır. Fark bilinmezse, kamera dönerken her kareye yanlış açı eşlenir.

Benzetme: sesi kaymış bir film. Biri el çırpar, ses biraz sonra gelir. Sesi geri kaydırıp el çırpmayla en iyi
örtüştüren kayma, aradaki farktır. Burada el çırpma kameranın dönüşü: telemetri "döndüm" der, görüntü biraz sonra
kayar ya da döner.

```mermaid
flowchart LR
    tel["Telemetri: gimbal açıları"] --> tara["Taramaları bul: 5°/s'den hızlı, en az 0,3 s"]
    tara --> pencere["Pencere: taramanın iki yanında 1 s"]
    pencere --> coz["Kareleri çöz, 320×180 gri"]
    coz --> faz["Ardışık kareler arası kayma ve dönme"]
    tel --> fark["Açı değişimi, telemetri lag kadar kaydırılmış"]
    faz --> ilişki["İlişki katsayısı r"]
    fark --> ilişki
    ilişki --> en["Pencerenin farkı: r'yi en büyük yapan lag"]
    en --> medyan["Kaydın farkı: kabul edilen pencerelerin medyanı"]
```

- **Taramalar:** üç tür dönüş kullanılır ([FARK](FARK.md)).
  - Gimbal taraması (`pitch`): görüntü dikey kayar. Kamera yukarı dönünce sahne aşağı kayar.
  - Gövde dönüşü, kamera −30°'den yukarı bakarken (`yaw`): görüntü yatay kayar.
  - Gövde dönüşü, kamera daha aşağı bakarken (`spin`): görüntü kendi ortası çevresinde döner. Telemetriden beklenen
    dönme: yaw değişimi × sin(aşağı bakış). Gimbal oynamadan ölçülebilen tür budur.
  - Yalnız drone uçarken (telemetride `flying`). Yerdeyken, ör. elde taşınırken, görüntünün hareketi açıya bağlı
    değil: kayıtlarda yerdeki pencereler 15–210 ms arasında dağınık çıktı. Masa testi kaydında ise yerdeki taramalar
    da sayılır; drone masada kımıldamadan durur, yalnız gimbal oynar ([MASA](MASA.md)).
- **Görüntünün kayması:** ardışık iki karenin faz ilişkisi (OpenCV `phaseCorrelate`). İki kare frekans uzayında
  karşılaştırılır; aralarındaki kayma piksel altı doğrulukla bulunur. Benzerliği zayıf çift (bulanık ya da boş sahne)
  kullanılmaz. Gimbal sıfırlama gibi iki kare arasında 4°'den büyük dönüş de kullanılmaz: görüntü bulanıktır.
- **Görüntünün dönmesi:** köşe izleme (Lucas–Kanade). Köşe noktaları sonraki karede bulunur, ikisine dönme + kayma +
  ölçek uydurulur; uymayan noktalar atılır. Noktaların yarısından azı uyuyorsa dönme yazılmaz. Önce Fourier–Mellin
  denendi (frekans tablosu kutupsal koordinatta: dönme kaymaya dönüşür); gerçek kayıtlarda ilişki zayıf çıktı (r
  çoğunlukla 0,3'ün altında), köşe izlemede çoğunlukla 0,8'in üstünde.
- **Masa testi kaydında** ayrıca kameradan köprüye ve PC'ye gecikme ölçülür ([MASA](MASA.md)).
- **Fark:** −200 ile +500 ms arasında 5 ms adımla denenir. Her denemede telemetri o kadar kaydırılır ve iki kare
  arasındaki açı değişimi görüntünün kaymasıyla karşılaştırılır. En iyi örtüşen deneme o pencerenin farkıdır.
- **Sonuç:** kabul edilen pencerelerin medyanı ve çeyrekleri. Kabul: r ≥ 0,8 ve fark 0–400 ms (görüntü telemetriden
  önce gelemez). Zayıf pencereler (drone ilerlerken, sahne kımıldamazken) sonuca katılmaz ama sayılır.
- **Denetim:** gimbal taramalarında kaymanın ölçeği (piksel/derece) odak uzaklığını verir. Bu değer kalibrasyonla
  (madde 10) karşılaştırılacak; ölçümün gerçekten kameranın dönüşünü izlediğini gösteren bir denetimdir.

## Sonuçlar (2026-11-26; fark 2026-11-27)

**Kapsam:** videolu 19 kayıt, 110 763 paket, toplam ~62 dakika. 1.0'ın sahte köprüsünden gelen kayıt
(`20261105_155658_143`, ~9 kare/s) ve videosuz kayıtlar tablolarda yok; komut onları da ölçer.

**Özet:**
- **Köprüden PC'ye gecikme:** medyan 6–11 ms, p95 19–41 ms. En kötüsü 1,9 s: kopma anları.
- **Saat:** gidiş-dönüş medyanı 9–14 ms (birkaç saniyelik kayıtlar hariç). Kayma çoğu kayıtta milyonda −2 ile +13; bir
  kayıtta milyonda −227 (15,7 dakikada ~210 ms). 78 s'lik bir kayıttaki +86 az örnekten.
- **Aralıklar:** kare 33 ms (%5–95: 21–45 ms), telemetri 100 ms (99–101), her 29 pakette bir I-kare.
- **Uzun aralık:** kayıt başına 0–5. En uzunları 7,0 s (ardından I-kare) ve 2,5 s (ardından P-kare; kare kaybolmamış,
  geç gelmiş).
- **Kayıp:** kayıp kare koruması yalnız bir kayıtta tetikleniyor: 2 duraklama, 26 kare ([KORUMA](KORUMA.md)).
- **Çözme:** her paket hemen tek kare veriyor; hata yok. Paket başına medyan 0,7–2,1 ms.
- **Odak (denetim):** 885–980 piksel; yatay görüş açısı ~66–72°. 2 Aralık kalibrasyonu (1043,5 px) bükük tahta
  yüzünden yanlıştı; düzeltilmiş tahmin ~955 px bu aralıkta ([KALIBRASYON](KALIBRASYON.md)).

**Video ile telemetri arasındaki fark:**

2026-11-27'de yeniden ölçüldü: kamera aşağı bakarken gövde dönüşleri de sayılıyor ("aşağı dönüş"; [FARK](FARK.md)).

| Seans | Fark, ms: medyan (çeyrekler) | Kabul edilen pencere |
|---|---|---|
| 28 Ekim 21:05 | 170 (140–180) | 5 aşağı dönüş |
| 28 Ekim 21:09 | 188 (181–191) | 4 aşağı dönüş |
| 28 Ekim 21:13 | 145 (128–165) | 3 aşağı dönüş |
| 28 Ekim 21:19 | 95 (90–108) | 7 dönüş |
| 28 Ekim 22:51 | 120 (108–132) | 2 tarama |
| 29 Ekim | 100 (90–115) | 7 tarama, 10 aşağı dönüş |
| 31 Ekim | 185 (172–190) | 22 tarama, 1 dönüş, 9 aşağı dönüş |
| 1 Kasım | 108 (95–125) | 5 tarama, 11 aşağı dönüş |
| 5 Kasım | 160 (156–170) | 23 tarama, 7 aşağı dönüş |
| 28 Ekim 21:24, 21:28 | — | uçuşta hiç dönüş yok |
| 28 Ekim 17:44 | — | drone hiç uçmadı (telemetride `flying` hep yanlış); yerdeki taramalar ölçülmez |

- Her seansın içinde fark tutarlı ve uçuş boyunca kaymıyor (12 ve 13 dakikalık iki uçuşta dakikada ±2 ms); seanstan
  seansa 95–190 ms arasında değişiyor.
- Aşağı dönüşler ilk sürümde kullanılmıyordu: 49 ölçüm ekledi; önceden ölçülemeyen üç seans (28 Ekim 21:05, 21:09,
  21:13) artık ölçülüyor. Bulunan farklar aynı seanstaki taramalarınkiyle tutuyor.
- 1.0'ın benzetiminden gelen kayıtta (5 Kasım 15:56) fark 10 ms: orada görüntü kamera, radyo ve kumanda yolundan
  geçmiyor. Yöntem sıfıra yakın farkı da buluyor.
- Fark telemetrideki kamera durumuyla (karta kayıt, mod, uçuş) ya da DJI'ın `pts` farkıyla ilişkili görünmüyor; nedeni
  bilinmiyor.
- Bu yüzden kaynak farkı uçarken öğreniyor ([FARK](FARK.md)); her kalkışta yeniden. Seanstan seansa değişen,
  telemetrinin bayatlığıydı (K1): köprü 2.0.1 ile fark masa testlerinde 180–188 ms, sabit ([MASA](MASA.md)).

**Kayıt kayıt:**

### Bağlantı ve saat

| Kayıt | Süre (s) | Kare | Köprü → PC gecikme, ms: medyan / p95 / en kötü | Gidiş-dönüş medyanı, ms | Saat kayması, milyonda |
|---|---|---|---|---|---|
| 20261028_004309_113 | 4 | 93 | 11 / 40 / 56 | 37 | — |
| 20261028_005949_159 | 78 | 2299 | 6 / 19 / 72 | 11 | +86 |
| 20261028_013639_160 | 1 | 15 | 8 / 13 / 17 | 17 | — |
| 20261028_151517_399 | 15 | 455 | 9 / 27 / 66 | 10 | — |
| 20261028_153645_977 | 2 | 44 | 8 / 16 / 27 | 9 | — |
| 20261028_174449_299 | 457 | 13705 | 9 / 41 / 830 | 13 | +8 |
| 20261028_195620_210 | 45 | 1329 | 8 / 23 / 86 | 13 | — |
| 20261028_195710_192 | 63 | 1876 | 7 / 22 / 78 | 12 | — |
| 20261028_210535_316 | 101 | 3027 | 8 / 30 / 99 | 12 | +7 |
| 20261028_210929_346 | 109 | 3256 | 9 / 28 / 90 | 12 | -2 |
| 20261028_211350_242 | 101 | 3020 | 9 / 32 / 99 | 14 | -2 |
| 20261028_211932_412 | 98 | 2925 | 8 / 26 / 123 | 13 | +13 |
| 20261028_212436_747 | 50 | 1486 | 8 / 25 / 81 | 13 | — |
| 20261028_212819_835 | 70 | 2087 | 8 / 35 / 806 | 12 | +11 |
| 20261028_225147_899 | 193 | 5789 | 7 / 24 / 77 | 13 | +8 |
| 20261029_133803_933 | 360 | 10587 | 7 / 22 / 166 | 10 | +9 |
| 20261031_000429_514 | 722 | 21660 | 8 / 28 / 950 | 12 | +9 |
| 20261101_160904_329 | 302 | 9046 | 7 / 25 / 1869 | 11 | +11 |
| 20261105_204347_039 | 943 | 28064 | 9 / 34 / 1673 | 11 | -227 |

### Aralıklar ve kayıp

| Kayıt | Kare aralığı, ms: medyan (p5–p95) | Telemetri aralığı, ms: medyan (p5–p95) | I-kare, paket | 100 ms'den uzun aralık (en uzunu, ms) | Kullanılamayan kare (kayıp) | Köprünün attığı |
|---|---|---|---|---|---|---|
| 20261028_004309_113 | 33 (24–43) | 100 (99–101) | 29 | 0 (58) | 0 (0) | — |
| 20261028_005949_159 | 33 (22–45) | 100 (99–101) | 29 | 5 (445) | 0 (0) | — |
| 20261028_013639_160 | 32 (23–44) | 100 (100–100) | — | 0 (46) | 0 (0) | — |
| 20261028_151517_399 | 33 (22–43) | 100 (99–101) | 29 | 0 (59) | 0 (0) | — |
| 20261028_153645_977 | 33 (27–40) | 100 (99–101) | 29 | 0 (52) | 0 (0) | — |
| 20261028_174449_299 | 33 (21–45) | 100 (99–101) | 29 | 4 (130) | 0 (0) | — |
| 20261028_195620_210 | 33 (22–45) | 100 (99–101) | 29 | 1 (200) | 0 (0) | — |
| 20261028_195710_192 | 33 (23–44) | 100 (99–101) | 29 | 1 (103) | 0 (0) | — |
| 20261028_210535_316 | 33 (23–44) | 100 (99–101) | 29 | 1 (102) | 0 (0) | — |
| 20261028_210929_346 | 33 (24–43) | 100 (99–101) | 29 | 0 (74) | 0 (0) | — |
| 20261028_211350_242 | 34 (23–43) | 100 (99–101) | 29 | 0 (82) | 0 (0) | — |
| 20261028_211932_412 | 34 (23–43) | 100 (99–101) | 29 | 0 (71) | 0 (0) | — |
| 20261028_212436_747 | 33 (25–42) | 100 (99–101) | 29 | 0 (56) | 0 (0) | — |
| 20261028_212819_835 | 33 (24–43) | 100 (99–101) | 29 | 0 (72) | 0 (0) | — |
| 20261028_225147_899 | 33 (22–44) | 100 (99–101) | 29 | 1 (155) | 0 (0) | — |
| 20261029_133803_933 | 33 (23–43) | 100 (99–101) | 29 | 2 (7005) | 0 (0) | — |
| 20261031_000429_514 | 33 (24–43) | 100 (99–101) | 29 | 1 (101) | 0 (0) | — |
| 20261101_160904_329 | 33 (23–43) | 100 (99–101) | 29 | 4 (161) | 0 (0) | — |
| 20261105_204347_039 | 33 (23–44) | 100 (99–101) | 29 | 5 (2503) | 26 (2) | — |

### Çözme ve video–telemetri farkı

| Kayıt | Tek kare veren paket | Çözme, ms: medyan / p95 | Fark, ms: medyan (çeyrekler) | Kabul edilen pencere (gimbal + önüne bakarken dönüş + aşağı bakarken dönüş) | Odak, piksel |
|---|---|---|---|---|---|
| 20261028_004309_113 | 93/93 (0 hata) | 1,5 / 3,0 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_005949_159 | 2299/2299 (0 hata) | 1,0 / 2,3 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_013639_160 | 15/15 (0 hata) | 0,9 / 2,7 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_151517_399 | 455/455 (0 hata) | 1,1 / 2,2 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_153645_977 | 44/44 (0 hata) | 0,7 / 1,5 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_174449_299 | 13705/13705 (0 hata) | 1,8 / 3,0 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_195620_210 | 1329/1329 (0 hata) | 2,1 / 3,4 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_195710_192 | 1876/1876 (0 hata) | 2,0 / 3,2 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_210535_316 | 3027/3027 (0 hata) | 2,1 / 3,5 | 170 (140–180) | 5/5 (0 + 0 + 5) | — |
| 20261028_210929_346 | 3256/3256 (0 hata) | 2,0 / 3,4 | 188 (181–191) | 4/4 (0 + 0 + 4) | — |
| 20261028_211350_242 | 3020/3020 (0 hata) | 2,1 / 3,5 | 145 (128–165) | 3/5 (0 + 0 + 3) | — |
| 20261028_211932_412 | 2925/2925 (0 hata) | 1,8 / 3,2 | 95 (90–108) | 7/7 (0 + 7 + 0) | — |
| 20261028_212436_747 | 1486/1486 (0 hata) | 2,1 / 3,7 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_212819_835 | 2087/2087 (0 hata) | 2,1 / 3,5 | — | 0/0 (0 + 0 + 0) | — |
| 20261028_225147_899 | 5789/5789 (0 hata) | 1,9 / 3,6 | 120 (108–132) | 2/2 (2 + 0 + 0) | 960 |
| 20261029_133803_933 | 10587/10587 (0 hata) | 2,0 / 3,6 | 100 (90–115) | 17/17 (7 + 0 + 10) | 980 |
| 20261031_000429_514 | 21660/21660 (0 hata) | 2,1 / 3,6 | 185 (172–190) | 32/37 (22 + 1 + 9) | 885 |
| 20261101_160904_329 | 9046/9046 (0 hata) | 1,8 / 3,3 | 108 (95–125) | 16/19 (5 + 0 + 11) | 959 |
| 20261105_204347_039 | 28064/28064 (0 hata) | 1,9 / 3,3 | 160 (156–170) | 30/36 (23 + 0 + 7) | 953 |

## Önemli işlevler

- **`measure(rec, decode)`:** bir kaydın bütün ölçüleri; `decode=False` çözmeyi atlar.
- **`clock_offsets`, `measure_clock`, `measure_latency`:** saat ve gecikme.
- **`measure_timing`, `measure_losses`, `bridge_gaps`, `measure_decoding`:** aralıklar, kayıp, çözme.
- **`gimbal_series`, `image_shifts`, `measure_lag`:** video–telemetri farkı, kaydın tamamından. Hesabın kendisi
  (`motion_windows`, `window_lag`, `measure_window`) kaynağın uçarken kullandığıyla aynı: `kasif.lag`
  ([FARK](FARK.md)). Ölçüm aracı yalnız pencerelerin karelerini dosyadan çözer.
- **`markdown(reports)`, `main(argv)`:** rapor ve komut satırı (`scripts/olc.py`).

## Ayarlar

Yok. Eşikler kodda, gerekçeleriyle:

| Sabit | Değer | Anlamı |
|---|---|---|
| `CLOCK_WINDOW_MS` | 10 000 | Saat farkının süzüldüğü pencere |
| `LONG_INTERVAL_MS` | 100 | "Uzun aralık" sınırı (normali 33 ms) |
| Video–telemetri farkının eşikleri | — | `kasif.lag`'da, kaynakla ortak ([FARK](FARK.md)) |

## Hata durumları

- Videosuz kayıt: yalnız saat ve telemetri ölçüleri; ötekiler "—".
- Saat örneği yoksa gecikme ölçülmez.
- Taraması olmayan kayıtta fark ölçülmez ("0/0" pencere).
- Çözülemeyen kare o pencerede atlanır; ölçme sonraki I-kareyle sürer.

## Testler

`tests/unit/test_measure.py` (21 test), değerleri bilinen sentetik kayıtlarla:
- **Saat:** 2 dakikada milyonda 20 kayan saat; gidiş-dönüşü uzun örneklerin yanlışı süzülür. Gecikme: köprü saati
  1234,5 ms geride, kare 8 ms'de varıyor.
- **Aralıklar ve kayıp:** 200 ms'lik duraklama; I-kare sıklığı; videosuz kayıt. Kaybolan kare, okunamayan paket.
  Köprünün sıra numarası 5'ten 9'a atlıyor (3 kare); yeni bağlantının başındaki boşluk sayılmıyor.
- **Çözme:** her paket tek kare; I-karesiz akışta hata sayılır.
- **Video–telemetri farkı:** dokulu bir sahne, telemetriden bilerek geç gösterilir.
  - Gimbal 20°/s ile tarar, fark 120 ms: araç 10 ms içinde bulur; ölçekten çıkan odak %10 içinde.
  - Gövde döner, fark 160 ms: yine bulunur.
  - Kımıldamayan sahne: kabul edilen pencere yok, fark yok. Taramasız ve videosuz kayıt.
  - Yerdeki taramalar ölçülmez; masa testinde (`ground=True`) ölçülür.
  - Kenar durumları: videonun dışındaki pencere, birbirine benzemeyen kareler (ne kayma ne dönme yazılır),
    çözülemeyen I-kare, I-kareyle başlamayan kayıt. Kayan dokuda dönme 0.
  - Dönüş türleri ve aşağı bakarken dönüş: [FARK](FARK.md) testleri.
- **Masa testi ([MASA](MASA.md)):** kamera ekrandaki değişimi 180 ms sonra köprüye ulaştırıyor; ölçü 180–213 ms
  arasında, PC'ye varış 8 ms daha geç. Kamera ekrana bakmıyor: görülen 0. Saat örneği yok: yalnız PC'ye varış.
  Çözülemeyen bir kare ölçümü bozmaz; video bittikten sonraki değişim görülmez, sayılır. Masa testi tablosu ve
  telemetri gecikmesinin üst sınırı.
- **Rapor ve komut satırı.**

## 25010

- **Performans (zaman davranışı):** gecikme, titreşim ve kayıp ölçülüyor ([KALITE.md](../KALITE.md), Faz 1).
- **İşlevsel uygunluk (doğruluk):** video ile telemetri arasındaki fark ölçülüyor ve kaynakta düzeltiliyor
  ([KAYNAK](KAYNAK.md)).
- **Bakım yapılabilirlik (test edilebilirlik):** her ölçü değeri bilinen sentetik kayıtla doğrulanıyor.

## Bilinen sınırlar

- **Kameradan köprüye gecikme eski kayıtlardan ölçülemez;** masa testi gerekir ([MASA](MASA.md)). İlk masa testi
  (2026-11-27): p5 231, medyan 255 ms. Video–telemetri farkı onun alt sınırını verir: gecikme en az bu fark kadardır.
- Video–telemetri farkı seanstan seansa değişiyor; nedeni bilinmiyor (aşağıda, sonuçlar).
- Fark yalnız kamera dönerken ölçülebilir; düz uçuşta ölçülemez.
- Köprü 2.0.0 ve öncesinin kayıtlarında telemetri değerinin kendi anı yok (köprü bulgusu K1); ölçülen fark bu
  bayatlığı da içerir. Köprü 2.0.1'in kayıtlarında araç açıyı değerin geldiği ana yerleştirir (`protocol.placed`).
- Odak uzaklığı yalnız denetim içindir; kesin değer kalibrasyondan gelecek.
- Kayıp sayımı yeniden bağlanmayı yalnız hello'dan tanır; yalnız videonun yeniden bağlandığı anlar (5 s sessizlik)
  köprünün attığı kare gibi sayılır.
