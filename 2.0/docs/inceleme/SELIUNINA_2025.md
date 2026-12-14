# İnceleme: Tüketici drone'ları için algıyı gözeten keşif (Seliunina, Schleich, Behnke, 2025)

> Sahibinin isteği (2026-12-13): "Bu çalışmayı görmek istiyorum. Detaylı bir analiz ve rapor çıkar."
>
> - **Künye:** S. Seliunina, D. Schleich, S. Behnke, "Perception-aware Exploration for Consumer-grade UAVs", Bonn
>   Üniversitesi (Autonomous Intelligent Systems). [arXiv 2511.14393](https://arxiv.org/abs/2511.14393).
> - **Sürümler:** v1 18 Kasım 2025; v2 13 Nisan 2026.
> - **Yayın yeri:** arXiv'de bir dergi ya da konferans bilgisi yok (hakemden geçtiği belli değil).
> - **Okunan:** v1 ve v2'nin HTML metni (2026-12-13). Şekiller ve tablolar kendi sözlerimizle özetlendi; sayılar
>   makaleden.

## Bir paragrafta

Çalışma, FUEL'in (hızlı drone keşfi) yapısını derinlik algılayıcısı ve güçlü işlemcisi olmayan tüketici drone'larına
(örnek: DJI Mini 3 Pro) uyarlıyor:
- Derinlik öğrenilmiş bir modelden (MASt3R) geliyor. Tek görüntü yetmediği için her sınır iki bakışla, bir "bakış
  çifti"yle görülüyor.
- Görsel-ataletsel konum kestirimi (VIO) bozulmasın diye drone yerinde dönmüyor; hareket yönü hep kameranın görüş
  alanında kalıyor.
- Bütün hesap yer istasyonunda yapılıyor; drone'a Mobile SDK ile hız komutu gidiyor.
- Birden çok drone için bir temel düğüm haritayı ve işi dağıtıyor.

Her şey simülasyonda (Flightmare) sınanmış, gerçek uçuş yok. Bizim için en önemli sonuçları:
- yöntem ortalama ~0,3 m/s hızla çalışıyor;
- derinlik kalitesini planlamaya katmak haritayı belirgin iyileştiriyor;
- güvenli yol, süreyi uzatıyor.

## Sorun ve varsayımlar

- Tüketici drone'u yalnız tek kameralı görüntü verir. v2'ye göre hız ve tutum ölçüleri ±0,1 m/s ve ±0,1°
  hassasiyette; derinlik algılayıcısı yok, işlemcisi zayıf.
- Konum, aynı grubun görsel-ataletsel odometrisinden (VIO; Schleich vd., 2025) geliyor; DJI'ın kendi konumu
  kullanılmıyor.
- v2'ye göre derinlik, harita ve planlamanın hepsi yer istasyonunda. Hız komutu DJI Mobile SDK üzerinden gidiyor (bizim
  köprümüz gibi).
- Pil ömrü yalnız gerekçe olarak geçiyor; bir pil ya da süre bütçesi yok.

## Mimari

```mermaid
flowchart LR
    sim["Benzetici (Flightmare)"] --> vio["Konum: VIO"]
    sim --> mast["Derinlik: MASt3R, bakış çiftlerinden"]
    vio --> mast
    mast --> map["Harita: doluluk + ESDF; hacim hücrelere bölünür (hgrid)"]
    map --> fis["Sınır bilgi yapısı (FUEL)"]
    fis --> pairs["Sınırlar için bakış çiftleri"]
    pairs --> tour["Global tur (TSP) ve yerel inceltme"]
    tour --> traj["Yön farkındalıklı A* + ortak eniyileme"]
    traj --> cmd["Hız komutu"]
```

**Çoklu drone ("yarı dağıtık"):** bir temel düğüm her drone'un konumunu ve görüntülerini alır, derinliği hesaplar,
global haritayı kurar ve sınır listesini dağıtır. Her drone tek drone planlayıcısıyla kendi işini yapar. Böylece
tamamen dağıtık RACER yöntemindeki ikili yeniden pazarlık gerekmiyor.

## Derinlik: MASt3R ve bakış çiftleri

- MASt3R iki görüntüden yoğun derinlik veriyor, ama kamerayı kendisi kestirdiği için ölçek hatası yapabiliyor. Yazarlar
  yalnız yoğun eşleşmeleri alıp VIO pozlarıyla üçgenliyor (yinelemeli DLT). v2'ye göre kamera pozları ve parametreleri
  biliniyor.
- Hız için seyrek derinlik yolları bilerek seçilmemiş, haritanın kalitesi öne alınmış.
- Tek görüntüden derinlik çıkmadığı için her sınır en az iki bakışla görülmeli: bakış çifti.
- Belirtilmeyenler: çözünürlük, bir çiftin süresi, süzgeç eşikleri, başarısızlıkta ne yapıldığı.

**Bizimle fark:** Nested üç karelik bir pencereden doğrudan metre cinsinden derinlik ve poz veriyor; ölçeği ToF
düzeltiyor. "Bakış çifti" zorunluluğu bizde yok. Ama bakışlar arasındaki açı (paralaks) bizde de pozun kalitesini
etkiliyor: kare seçicinin 15°'lik adımı ve sıçrama kuralı bunun için.

## Bakış çiftinin puanı (v2)

v2'de puan şu çarpım: h = w1(α) · w2(d) · w3(α) · w4(θ) · |C1 ∩ C2| / |C1 ∪ C2|.

- **α:** iki bakış arasındaki açı. αmin = π/8 (22,5°) ile αmax = π/3 (60°) arasında olmalı: çok küçükse üçgenleme
  zayıf, çok büyükse eşleşme zor.
- **d:** sınıra uzaklık, en çok 3,5 m.
- **θ:** gözlem açısı. Sınıra dik yürümekten kaçınılıyor.
- **Son çarpan:** iki bakışın gördüğü sınır hücrelerinin örtüşmesi (kesişim ÷ birleşim).
- Diğer parametreler: k1 = 32, k3 = 8. Sınırın yönü temel bileşen analiziyle (PCA) bulunuyor.
- Aday çiftler önce iki aday arasındaki doğru üzerinde, olmazsa sınır çevresinde düzgün örnekleniyor.

**Sonuç (Tablo 1):** çiftin puanlanması haritayı çok iyileştiriyor.

| Çift seçimi | AHD (m, küçük iyi) | ACC (büyük iyi) | COV (büyük iyi) |
|---|---|---|---|
| Puansız | 0,68 | 0,53 | 0,39 |
| Yalnız örtüşme | 0,41 | 0,74 | 0,59 |
| Bütün puan | 0,30 | 0,93 | 0,69 |

## Planlama

- **Global tur:** sınır çiftlerini dolaşan en kısa tur (TSP, v2). Çiftin iki bakışının sırası, iki yönün maliyeti
  karşılaştırılarak seçiliyor.
- **Yerel inceltme:** en kısa yol grafiği; çiftteki iki bakış birlikte inceltiliyor.
- **Yön farkındalıklı A\*:** durum konum ve yön; iki kural:
  - **Yerinde dönme yasak:** sıfır ötelemeli adım yok.
  - **Hız vektörü görüş alanında kalmalı:** drone hep baktığı yöne doğru yürüyor.

  Gerekçe: VIO'nun izlediği görsel özellikler görüşte kalsın, kestirim kopmasın; hareket de güvenli olsun.
- **Ortak eniyileme:** konum ve yön birlikte eniyileniyor; yön ile hız vektörünün açısı arasındaki fark cezalandırılıyor
  (sınırlı görüş alanı cezası).
- Belirtilmeyenler: hız, ivme ve dönüş hızı sınırları; maliyet ağırlıkları.

## Deneyler

- **Benzetici ve ortam:** Flightmare (Unity ile çizim; renkli görüntü, derinlik, odometri). v2'ye göre ortam
  15 × 15 × 3 m'lik bir dış endüstri sahnesi: açık alan, dar bir kapı, engeller, bir boru.
- **Ölçütler:**
  - ACC: haritanın doğruluğu.
  - COV: yüzeyin kapsanması.
  - AHD: ortalama Hausdorff uzaklığı, m.
  - RPE ve ATE: konumun hataları, m.
  - Enerji.

  Koşu sayısı ve tam formüller belirtilmemiş; sonuçlar ortalama ± sapma.

**Yol üreticileri (Tablo 4 ve 5):**

| Yöntem | Süre (s) | Yol (m) | Ort. hız (m/s) | AHD (m) | ACC | COV | ATE (m) |
|---|---|---|---|---|---|---|---|
| FUEL'in kendi yolu | 420 ± 110 | 108 ± 19 | 0,27 | 0,35 | 0,86 | 0,61 | 0,18 |
| Kısıtlı eniyileme | 372 ± 37 | 102 ± 6 | 0,28 | 0,31 | 0,86 | 0,66 | 0,26 |
| Yön farkındalıklı A\* | 576 ± 24 | 172 ± 10 | 0,30 | 0,35 | 0,92 | 0,64 | 0,14 |

- Yön farkındalıklı A\* daha yavaş (süre %37, yol %59 daha uzun) ama sapması küçük. Konum hatası (ATE) en düşük,
  harita doğruluğu en yüksek.
- Yazarlar düz yolların "güvensiz" olduğunu, yumuşak kısıtlı eniyilemenin ise çift içindeki iki bakış arasında
  bütün kısıtları sağlayan yolu her zaman bulamadığını söylüyor.

**Örnekleme (Tablo 2 ve 3):** düzgün örnekleme 567 s, doğru üzerinde 639 s, ikisi birlikte 663 s; harita ölçüleri
yakın. Sonraki deneylerde ikisi birlikte kullanılmış.

**Çoklu drone (Tablo 6; v2'de "drone başına ortalama"):**

| Drone | Yöntem | Süre (s) | Yol (m) |
|---|---|---|---|
| 1 | Tek drone | 576 ± 24 | 172 ± 10 |
| 2 | Önceki yöntem (RACER) | 503 ± 81 | 147 ± 24 |
| 2 | Bu çalışma | 493 ± 34 | 134 ± 12 |
| 3 | Önceki yöntem | 426 ± 47 | 131 ± 16 |
| 3 | Bu çalışma | 418 ± 24 | 98 ± 20 |

İkinci ve üçüncü drone süreyi az kısaltıyor (576 → 493 → 418 s); kazanç daha çok yolda ve tutarlılıkta.

## Eleştirel değerlendirme

**Güçlü yanlar:**
- Tüketici drone gerçeğini kabul ediyor: zayıf algı, yer istasyonu, SDK'yla hız komutu. Bu bizim mimarimizin ta
  kendisi.
- FUEL'in olgun yapısını (sınır yapısı, tur, inceltme) kullanıyor, tekerleği yeniden icat etmiyor.
- Derinliğin kalitesini planlamaya katıyor (bakış çiftinin puanı) ve bunun etkisini ölçüyor.

**Zayıf yanlar ve belirsizlikler:**
- **Yalnız simülasyon, tek ortam:** 15 × 15 × 3 m, koşu sayısı belirtilmemiş. Gerçek uçuş yok; v2 "planlanıyor"
  diyor. Senin kuralınla aynı: simülasyon sayıları yalnız fikir verir.
- **İdealize edilmiş drone:** DJI'ın komut gecikmesi, sanal çubuğun tepkisi ve rüzgâr modelde yok gibi (belirtilmemiş).
- **Gerçek zamanlılık belirsiz:** MASt3R'ın bir çifte harcadığı süre verilmemiş.
- **Gimbal yok:** kameranın aşağı ve yukarı bakışı planlamada yer almıyor (belirtilmemiş; anlatım sabit kamera
  varsayıyor).
- **Kayma düzeltmesi yok:** döngü kapama ve kayma düzeltmesi yok; VIO'nun hatası olduğu gibi kalıyor (ATE 0,11–0,26 m).
- **Süre bütçesi yok:** bitiş ölçütü ve başlangıca dönüş yok.
- **Kod yok:** makalede yayımlanmış kod bağlantısı yok.

## Kâşif için dersler

1. **Hız:** yöntem ortalama ~0,3 m/s'yle uçuyor; bizim onayladığın 0,3 m/s sınırımız gerçekçi.
2. **Derinlik kalitesini durak seçimine katmak.** Sınıra uzaklık için bir üst sınır koymak: onlarda 3,5 m, bizde
   haritanın güvenilir menzili. Bunun yanında yeterli bakış açısı farkı ve örtüşme. Bizde her durakta 24 bakış ve 15°'de
   bir anahtar kare örtüşmeyi zaten sağlıyor; uzaklık sınırı kazanç hesabına eklenir (7c).
3. **Yerinde dönme yasağı bizde gerekmiyor.** O yasak VIO içindi. Bizde konum Nested'den geliyor; 31 Ekim'de zincir yalnız
   çok hızlı dönüşte (30°/s'nin çok üstünde) koptu. Senin dur-bak taraman yerinde dönmeye dayanıyor; bunu
   simülasyonda ve masada ayrıca doğrulayacağız.
4. **Global tur + yerel inceltme alınacak** ([FUEL](FUEL.md)). Onlar da FUEL'in bu katmanını aynen kullanıyor.
5. **Güvenli yol için süre bedeli normal.** Onlarda süre %37 arttı; bizde dur-bak taraması da süre alacak. Süre
   bütçesinde hesaba katılır.
6. **Yer istasyonu ve SDK'yla hız komutu:** bizim köprü yaklaşımımızın aynısı; doğru yoldayız.

**Takip edilecek:** aynı grubun DJI drone'larında VIO ve SDK'yla hız komutu çalışması (Schleich vd., 2025; makalede
kaynak). Gerçek uçuş sonuçları yayımlanırsa bakılmalı.
