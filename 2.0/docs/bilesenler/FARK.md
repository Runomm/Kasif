# Video ile telemetri arasındaki fark (`kasif.lag`)

## Ne için

Kare, aynı anın telemetrisinden daha geç damgalanır: görüntü daha uzun yoldan gelir (sıkıştırma, radyo, kumanda, USB).
Fark bilinmezse kamera dönerken her kareye yanlış açı eşlenir. Örnek: kamera 30°/s dönerken 150 ms'lik fark 4,5°
hata demek.

Fark seanstan seansa değişiyor: gerçek uçuşlarda 95–190 ms (aşağıda). Sabit bir değer 50 ms'ye kadar yanılırdı. Bu
bileşen farkı her uçuşta, uçarken öğrenir. Sahibinin istekleri (2026-11-27):
- uyarlanır çözüm hemen, sonraki fazlara bırakılmadan;
- her kalkışta yeniden kalibrasyon: kalkıştan sonra gimbal bir kez aşağı yukarı oynatılır;
- uçarken fark en geç 60 s'de bir yeniden ölçülür; mümkünse gimbal kullanılmadan, çünkü gimbal uçuşta haritalamaya
  lazım.

Benzetme: sesi kaymış bir film. Biri el çırpar, ses biraz sonra gelir; sesi geri kaydırıp el çırpmayla en iyi örtüştüren
kayma, aradaki farktır. Burada el çırpma kameranın dönüşü: telemetri "döndüm" der, görüntü biraz sonra kayar ya da
döner. Tahminci, kamera her döndüğünde kaymayı yeniden ölçer.

## Girdi ve çıktı

- **Girdi:** kaynaktan, geliş sırasıyla: telemetri (gimbal pitch ve yaw, drone havada mı) ve çözülmüş kareler.
- **Çıktı:**
  - `lag_ms`: o anki fark; kaynak açıları `karenin damgası − lag_ms` anından alır ([KAYNAK](KAYNAK.md)).
  - `windows`: ölçülen bütün dönüşler; her biri için tür, başladığı an, fark, ilişki (r), kare çifti sayısı ve kabul
    edilip edilmediği.
  - `age_ms`: son ölçümün yaşı; bu uçuşta ölçülmediyse yok. `stale`: uçuyor ve fark bu uçuşta ölçülmedi ya da son
    ölçüm 60 s'den eski. Kayıt cihazının durum satırı bunları yazar ([KAYIT](KAYIT.md)).

## Nasıl çalışır

```mermaid
flowchart LR
    kare["Her kare"] --> kucuk["320×180 gri"]
    kucuk --> hareket["Bir öncekine göre kayma ve dönme"]
    tel["Her telemetri"] --> tara["Son 20 s'de dönüşleri bul"]
    tara --> bitti{"Bir dönüş bitti mi, drone havada mıydı?"}
    hareket --> olc["Pencerenin farkı: −200…+500 ms dene"]
    bitti -- evet --> olc
    olc --> kabul{"r ≥ 0,8 ve 0–400 ms?"}
    kabul -- evet --> medyan["Fark = bu uçuşta son 5 kabul edilenin medyanı"]
    kabul -- hayır --> say["Yalnız sayılır"]
```

- **Her karede**, küçültülmüş gri görüntü (320×180) bir öncekiyle karşılaştırılır:
  - kayma faz ilişkisiyle bulunur (~0,8 ms);
  - dönme köşe izlemeyle bulunur (Lucas–Kanade, ~1,7 ms). Köşe noktaları sonraki karede aranır, ikisine dönme +
    kayma + ölçek uydurulur; uymayan noktalar (kımıldayan şey, yanlış eşleşme) atılır. Noktaların yarısından azı
    uyuyorsa kareler birbirine benzemiyor demektir; dönme yazılmaz. Gerçek kayıtlarda noktaların en az %66'sı uyuyor,
    birbiriyle ilgisiz karelerde %4–8'i.
- **Her telemetride**, son 20 s'lik gimbal açılarında dönüşler aranır: açının saniyede 5°'den hızlı değiştiği, en az
  0,3 s süren bölümler. Üç tür:

  | Tür | Ne olur | Görüntüde |
  |---|---|---|
  | `pitch` | Gimbal taraması | Dikey kayar |
  | `yaw` | Gövde dönüşü, kamera −30°'den yukarı bakarken | Yatay kayar |
  | `spin` | Gövde dönüşü, kamera daha aşağı bakarken | Kendi ortası çevresinde döner |

  `spin`'de telemetriden beklenen dönme, yaw değişimi × sin(aşağı bakış): kamera tam aşağı bakarken dönüşün hepsi
  görüntüyü döndürür, önüne bakarken hiçbiri.
- **Gimbalsiz ölçüm:** kayıtlardaki gövde dönüşlerinin çoğu kamera aşağı bakarken yapılmış. Önceki sürüm bunları
  kullanamıyordu: uçuşlardaki 67 kabul edilen ölçümün 59'u gimbal taramasından, 8'i gövde dönüşündendi. `spin` bu
  dönüşlerden 49 ölçüm daha getirdi; önceden hiç ölçülemeyen üç seans da artık ölçülüyor (aşağıda).
- **Yalnız uçarken:** pencere boyunca drone havada olmalı (telemetride `flying`). Yerdeyken, ör. elde taşınırken,
  görüntünün hareketi açıya bağlı değil. Kayıtlarda yerdeki pencereler 15–210 ms arasında dağınık çıktı ve 5 Kasım
  kaydında inişten sonraki ölçümler tahmini 160'tan 80 ms'ye çekti. Uçarkenkiler her seansta tutarlı.
- **Pencere:** dönüş ve iki yanında 1 s. Bittikten 0,5 s sonra ölçülür; o zamana kadar gerekli telemetri ve kareler
  gelmiş olur. −200 ile +500 ms arası 5 ms adımla denenir. Her denemede telemetri o kadar kaydırılır ve iki kare
  arasındaki açı değişimi görüntüdeki hareketle karşılaştırılır. En iyi örtüşme (en büyük r) o pencerenin farkıdır.
- **Kabul:** r ≥ 0,8 ve fark 0–400 ms. Görüntü telemetriden önce gelemez; 400 ms'den büyük fark da akla yatkın değil.
  Zayıf pencereler (drone ilerlerken, sahne kımıldamazken) farkı değiştirmez.
- **Tahmin:** bu uçuşta son 5 kabul edilen pencerenin medyanı. Tek bir yanlış ölçüm tahmini kaydırmaz; fark gerçekten
  değişirse tahmin birkaç dönüşte onu izler.
- **Her kalkışta yeniden:** drone havalanınca eski ölçümler bırakılır; fark o uçuş için yeniden öğrenilir. İlk ölçüme
  kadar son bilinen değer, ilk uçuşta 185 ms kullanılır: köprü 2.0.1'in (K1) masa testlerinde fark 180–188 ms,
  köprü yeniden başlatılsa da aynı. O arada durum satırı "ölçülmedi: gimbali bir kez aşağı yukarı oynatın" der.
  O arada karelerin açıları farkın yanlış bilinen payı kadar kayıktır: gimbal 30°/s eğilirken 65 ms ~2° eder. Zemin
  yüksekliği bu yüzden düzleme uzaklıkla ölçülür, eğimden etkilenmez (simülasyonda bulundu, 2026-12-17;
  [OLCEK](OLCEK.md), "Nasıl çalışır" 1).
- **60 s kuralı:** uçarken son ölçüm 60 s'den eskiyse `stale` olur; durum satırı "dönüş gerekli" der. Tahminci
  dönüşü kendisi yaptıramaz. Faz 6'da kalkıştan sonra gimbal taraması komutla yapılıyor ve fark eskiyince pilota
  öğüt veriliyor (aşağıda, "Faz 6: otomatik tarama"); sanal çubukla gövde dönüşü sahibinin kararını bekliyor. Kayıtlarda fark uçuş içinde kaymıyor (12 ve 13 dakikalık iki uçuşta dakikada ±2 ms); kural
  bir güvenlik ağı.

Ölçüm aracı aynı hesabı (`motion_windows`, `frame_motion`, `measure_window`) bir kaydın tamamında yapar
([OLCUM](OLCUM.md)).

### Faz 6: otomatik tarama (`kasif.sweep`)

Faz 1'de taramayı pilot yapıyordu (durum satırı hatırlatıyordu). Faz 6'da komutla (sahibinin kuralı, 2026-11-27):
- **Kalkıştan 2 s sonra** (DJI "havada" der) gimbal şimdiki açısından 30° aşağı döner, 1,5 s sonra geri gelir. Köprü
  gimbali 1 s'de döndürür (~30°/s): tahmincinin dönüş eşiğinin (5°/s) üstünde; fark bu taramadan ölçülür. Kamera
  zaten dibe bakıyorsa (−90°'ye 30°'den yakın) tarama yukarı yapılır. Bir uçuşta bir kez; inip yeniden kalkınca yine.
- **Fark 60 s'den eskiyse** (tahmincinin `stale`'i) pilota "Fark 60 s'dir ölçülmedi: gövdeyle ya da gimballe yavaşça
  biraz dön" denir. Otonom gövde dönüşü (sanal çubukla kısa bir dönüş) sahibinin onayını bekliyor; yazılmadı.
- Emniyet bekçisi (`kasif.safety.Watch`) her bakışta çağırır; yalnız canlı köprüyle (kayıtta komut yok).

## Gerçek kayıtlarda (2026-11-27)

Uçuşlu kayıtlar kaynaktan baştan sona oynatıldı; tahminci her seferinde 140 ms'den (o zamanki ilk değer)
başladı. Karşılaştırma için ölçüm aracının aynı kayıttan bulduğu: bütün kabul edilen pencerelerin medyanı.

| Seans | Tahmincinin vardığı fark | Ölçüm aracı | Kabul: gimbal + önüne dönüş + aşağı dönüş | İlk öğrenme | Uçarken 60 s'den eski |
|---|---|---|---|---|---|
| 28 Ekim 21:05 | 170 ms | 170 ms | 0 + 0 + 5 | 30. s | %30 |
| 28 Ekim 21:09 | 188 ms | 188 ms | 0 + 0 + 4 | 33. s | %30 |
| 28 Ekim 21:13 | 145 ms | 145 ms | 0 + 0 + 3 | 40. s | %39 |
| 28 Ekim 21:19 | 95 ms | 95 ms | 0 + 7 + 0 | 26. s | %27 |
| 28 Ekim 22:51 | 95 ms | 120 ms | 2 + 0 + 0 | 32. s | %59 |
| 29 Ekim | 115 ms | 100 ms | 7 + 0 + 10 | 57. s | %27 |
| 31 Ekim | 190 ms | 185 ms | 22 + 1 + 9 | 21. s | %17 |
| 1 Kasım | 95 ms | 108 ms | 5 + 0 + 11 | 23. s | %8 |
| 5 Kasım 20:43 | 160 ms | 160 ms | 23 + 0 + 7 | 63. s | %28 |
| 28 Ekim 21:24, 21:28 | 140 ms (öğrenmedi) | — | 0: uçuşta hiç dönüş yok | — | %100 |
| 28 Ekim 17:44 | 140 ms (öğrenmedi) | — | 0: drone hiç uçmadı | — | — |

- Altı seansta tahminci ile ölçüm aracı en çok 5 ms ayrı.
- 29 Ekim ve 1 Kasım'da 15 ve 13 ms ayrı: tahminci son 5 ölçümün, araç hepsinin medyanını alıyor. Seans içindeki
  saçılma (çeyrekler arası 15–25 ms) kadar.
- 28 Ekim 22:51'de iki uçuş var: ilkinde 145, ikincisinde 95 ms. Tahminci ikinci kalkışta yeniden öğrendi; araç
  ikisinin ortasını veriyor.
- 1.0'ın benzetiminden gelen kayıtta (5 Kasım 15:56, sahte köprü, ~9 kare/s) fark 10 ms çıktı (5 aşağı bakarken
  dönüş, r 0,97–0,99; üç pencere biraz eksi çıktı, kabul edilmedi). Orada görüntü kamera, radyo ve kumanda yolundan
  geçmiyor; fark sıfıra yakın olmalı. Yöntem sıfıra yakın farkı da buluyor. Tabloda yok, çünkü gerçek uçuş değil.
- "60 s'den eski" payına kalkıştan ilk ölçüme kadar geçen süre de girer. Bu uçuşlar elle yapılmış denemelerdi;
  her kalkıştan sonra bir gimbal taraması bu payı küçültür.

İlk sürümde tahminci yerdeyken de öğreniyordu. 5 Kasım 20:43 kaydında inişten sonraki dağınık ölçümler (r 0,63–0,89,
5–215 ms) tahmini 160'tan 80 ms'ye çekti. "Yalnız uçarken" kuralı bu yüzden eklendi.

## Önemli işlevler

- `sweep.Sweep`: kalkıştan sonra bir gimbal taraması (yerde → oturuyor → taramada → bitti), fark eskiyince öğüt.

- **`LagEstimator(initial_ms, learn)`:** uçarken öğrenen tahminci. `learn=False`: fark sabit kalır.
  - `frame(t, image)`: bir kare; görüntüsü yoksa (kullanılamayan kare) hareket onun üzerinden ölçülmez.
  - `telemetry(sample)`: bir telemetri; kalkışı fark eder, biten dönüşleri ölçer.
  - `add(window)`: bir pencerenin ölçümü; kabul edilirse tahmini günceller ve günlüğe yazar.
  - `age_ms`, `stale`, `flying`: son ölçümün yaşı, 60 s kuralı, drone havada mı.
- **`small_gray`, `image_shift`, `image_rotation`, `frame_motion`:** küçük gri görüntü; iki kare arasındaki kayma ve
  dönme.
- **`motion_windows`, `spin_angle`, `in_flight`:** telemetriden dönüşler ve türleri; aşağı bakarken dönüşün
  görüntüdeki payı; pencere boyunca drone havada mıydı.
- **`angle_change`, `window_lag`, `measure_window`:** bir pencerenin farkı.
- **`LagWindow.accepted`:** kabul ölçütü.

## Ayarlar

Yok. Sabitler kodda, gerekçeleriyle:

| Sabit | Değer | Anlamı |
|---|---|---|
| `INITIAL_MS` | 185 | İlk uçuşta ilk dönüşe kadarki fark (köprü 2.0.1'in masa testleri) |
| `PLAUSIBLE_MS` | 0–400 | Akla yatkın fark |
| `STRONG_R` | 0,8 | Kabul için en düşük ilişki |
| `RECENT` | 5 | Tahminin medyanını aldığı son pencere sayısı |
| `STALE_MS` | 60 000 | Sahibinin kuralı: uçarken en geç bu kadar ms'de bir ölçüm |
| `HISTORY_MS` | 20 000 | Uçarken tutulan geçmiş; bellek bununla sınırlı |
| `MOTION_DEG_S`, `MIN_SAMPLES` | 5 °/s, 3 | Dönüş sayılan hareket |
| `YAW_MIN_PITCH` | −30° | Bundan yukarı bakarken gövde dönüşü `yaw`, aşağı bakarken `spin` |
| `SMALL` | 320×180 | Hareketin ölçüldüğü görüntü |
| `CORNERS`, `MIN_POINTS`, `RANSAC_PX`, `MIN_SHARE` | 200, 10, 1,5 px, %50 | Dönme ölçümü: izlenen köşe, en az nokta, sapma sınırı, uyan pay |
| `MAX_STEP_DEG` | 4° | İki kare arasında bundan büyük dönüş (gimbal sıfırlama) bulanık; kullanılmaz |

## Hata durumları

- Kamera dönmüyor ya da drone yerde: fark değişmez.
- Zayıf ya da akla yatkın olmayan pencere: `windows`'a girer, farkı değiştirmez.
- Kullanılamayan kare: hareket onun üzerinden ölçülmez.
- Birbirine benzemeyen kareler: kayma ya da dönme yazılmaz; o çift o türün penceresine girmez.
- Aynı ya da geri giden damgalı, ya da açısız telemetri: atlanır.

## Testler

- `tests/unit/test_sweep.py` (4 test): her kalkıştan sonra bir tarama (30° aşağı, 1,5 s sonra geri; uçuşta bir kez,
  yeniden kalkışta yine); kamera dibe bakıyorsa yukarı; gimbalin açısı gelene kadar bekler; fark eskiyince öğüt
  (yalnız taramadan sonra).

- **`tests/unit/test_lag.py` (18 test):** değerleri bilinen sentetik kayıtlar; dokulu sahne, kamera dönüşü telemetriden
  bilerek geç gösterir.
  - Gimbal taraması: gerçek fark 250 ms, tahminci 185'ten başlar. İlk tarama bitince öğrenir. Öğrenmeden önceki
    karelerin açısı ~1,3° yanlış, sonrakilerinki 0,3°'den az. İlk I-kare bozuk: kullanılamayan kareler atlanır.
  - Gövde dönüşü, kamera önüne bakarken; yaw kuzeyden geçer (180 → −180): fark 160 ms bulunur.
  - Gövde dönüşü, kamera tam aşağı bakarken: görüntü yalnız döner; fark 180 ms bulunur (gimbalsiz).
  - K1: telemetrideki değer mesajdan 100 ms önce gelmiş. Köprü değerin anını yollarsa fark 250 ms (doğrusu);
    yollamazsa 150 ms (bayatlık farka karışır). Kaynak ve ölçüm aracı aynı sonucu bulur.
  - Her kalkışta yeniden: ilk uçuşta 250, ikincisinde 100 ms. İkinci kalkıştan sonra ilk ölçüme kadar 250 kullanılır
    ve "ölçülmedi" denir; sonra fark 100 olur. Eski ölçümler kalsaydı 250'de kalırdı.
  - 60 s kuralı: son ölçümden 59 s sonra eski değil, 61 s sonra eski; yerdeyken değil.
  - Görüntü telemetriden önce dönüyor: ölçülür ama kabul edilmez. Kımıldamayan sahne ya da yerdeki drone: fark
    değişmez. Sabit tahminci öğrenmez.
  - Dönme ölçümü: köşesiz kare, sonraki karede bulunamayan ya da izlemede kaybolan köşeler dönme vermez.
  - Medyan; kabul ölçütü; dönüş bulma ve türleri; aşağı bakarken dönüşün payı; geri giden telemetri; bellek sınırlı.
- **`tests/unit/test_measure.py`:** gürültü gibi birbiriyle ilgisiz karelerde ne kayma ne dönme yazılır; kayan
  dokuda dönme 0.
- **`tests/integration/test_lag_recordings.py` (`slow`):** 1 Kasım kaydı kaynaktan baştan sona geçer. Tahminci gimbal
  taramalarından ve aşağı bakarken dönüşlerden öğrenir (en az 10 kabul); ölçüm aracının farkından en çok 20 ms
  ayrı, başlangıç değerinden uzak.

## 25010

- **İşlevsel uygunluk (doğruluk):** açılar her uçuşun kendi farkıyla hesaplanıyor.
- **Güvenilirlik (hata toleransı):** kabul ölçütü, uyan nokta payı ve medyan tek bir yanlış ölçümü etkisiz bırakıyor.
- **Performans (kaynak kullanımı):** kare başına ~2,5 ms; bellek son 20 s ile sınırlı.

## Bilinen sınırlar

- Yalnız kamera dönerken öğrenir; düz uçuşta fark olduğu gibi kalır. 60 s kuralı bunu görünür kılar ama dönüşü
  kendisi yaptıramaz: Faz 6'dan beri kalkıştan sonraki gimbal taraması otomatik; sonrasında dönüşü pilot yapar
  (öğütle).
- Köprü 2.0.0 ve öncesinde telemetri değerinin kendi anı yok (köprü bulgusu K1); öğrenilen fark bu bayatlığı da
  içerir. Köprü 2.0.1 değerin geldiği anı (`gimbal_t`) yolluyor; tahminci ve ölçüm aracı açıyı o ana yerleştirir,
  fark artık yalnız görüntünün gecikmesine bağlı. Telefonda doğrulandı (2026-11-27, üç masa testi, köprü iki kez
  yeniden başlatıldı): fark 188, 182, 180 ms; aynı kayıtlar eski yöntemle 80, 155, 158 ms ([MASA](MASA.md)).
- Drone yerdeyken öğrenmez: kalkıştan önceki gimbal denemeleri kullanılmaz. Masa testi ölçüm aracında yerdeki
  taramaları ayrıca sayar ([MASA](MASA.md)).
- Telemetrinin `flying` alanına güvenir. Bu alan yoksa (çok eski kayıtlar) hiç öğrenmez.
- Fark, karenin yaşı değildir: yalnız görüntünün telemetriden ne kadar geç geldiğini söyler. Karenin yaşı için
  telemetrinin kendi gecikmesi de gerekir; masa testi onu ölçer.
- Fark seanstan seansa telemetri yüzünden değişiyordu: iki masa testinde görüntünün gecikmesi aynıydı, değişen
  telemetrinin bayatlığıydı (köprü bulgusu K1, [MASA](MASA.md)). Köprü 2.0.1 her değerin kendi anını yolluyor;
  masa testlerinde fark 180–188 ms'de sabitlendi. Uçuşta henüz doğrulanmadı; tahminci uçuşta öğrenmeyi sürdürüyor.
