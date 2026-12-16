# Pencere zinciri (`kasif.chain`)

## Ne için

Nested bir penceredeki karelerin yalnız birbirine göre yerini verir: her pencerenin kendi koordinatı vardır (ilk
karesinin kamerası). Uçuşun bütün yolu için pencereler birbirine eklenmelidir. Zincir bunu yapar; Faz 3'ün çekirdeği
([karar 0011](../karar/0011-kare-secimi-ve-saglamlik.md), "Pencere zinciri").

Benzetme: zincirin halkaları. Her yeni anahtar kare, yeri zaten bilinen en çok iki "çapa" kareyle birlikte motora
gider. Motor üçünün birbirine göre yerini verir; çapaların yeri bilindiği için yeni karenin yeri de bulunur. Halka
halka bütün yol çıkar.

```mermaid
flowchart LR
    secici["Kare seçici: anahtar kare + telemetri"] --> kural{"Sıçrama kuralı: çapa var mı?"}
    kural -- "yok" --> parca["Yeni parça; telemetri köprüsü"]
    kural -- "1–2 çapa" --> motor["Nested: çapalar + yeni kare"]
    motor --> yer["Yeni karenin yeri: çapalardan"]
    yer --> denetim{"Ortak kare, yön ve dikey tutuyor mu?"}
    denetim -- "evet" --> zincir["Zincire ekle (çapa adayı)"]
    denetim -- "hayır" --> cikar["Birini çıkar: iki karelik pencereler"]
    cikar --> zincir
    cikar -- "suçlu yeni kare" --> supheli["Şüpheli: kaydedilir; çapa olmaz, haritaya girmez"]
```

Bu, canlı katmandır (karar 0011: pencere 3 kare). Arka plan katmanı (6 kare) ve uçuş sonrası katman yazılmadı (öneri:
Faz 4a'da harita ayrıntısı ölçülünce; DURUM, "Sahibin kararını bekleyenler"); döngü kapama Faz 5'te.

## Girdi ve çıktı

- **Girdi** (anahtar kare başına, ~1/s): kimlik, renkli görüntü, telemetri (`Clues`), zayıf mı.
  - `Clues.attitude`: kameranın yönü (3 × 3, kameradan dünyaya, KDA), gimbalin açılarından. Bakış yönü üçüncü
    sütunu; sıçrama kuralı ve yön denetimi bunu kullanır.
  - `Clues.moved`: başlangıçtan beri kaba yer değişimi (m, KDA): yatayı hızın tümlevi, dikeyi barometreden. Kare
    seçici anahtar karede verir (`Keyframe.moved`). Yalnız parça köprüsü kullanır.
  - `Clues.altitude`, `Clues.tof`: barometrik yükseklik ve ToF (m); dikey denetimin tanıkları.
  - `Clues.tilt_dps`: karenin ±0,15 s çevresinde gimbalin en hızlı eğilmesi (°/s; `Keyframe.tilt_dps`). 5°/s'den
    (`TILT_DPS`) hızlıysa zemin ölçülmez: karenin eğimi güvenilmez ([OLCEK](OLCEK.md)).
  - `chain.clues(keyframe)` hepsini seçicinin anahtar karesinden kurar.
- **Ayar:** kameranın bilgisi (3 × 3, görüntünün kendi boyunda); motor Nested'in odağını ona göre kırpar
  ([MOTOR](MOTOR.md), "Kamera bilgisi verilirse"). Dünyanın yukarısı (gimbalin dünyasında; KDA'da `UP_NED`); verilmezse
  dikey denetim yapılmaz (yerçekimine hizalı olmayan veri setleri).
- **Çıktı:** `Placement`, her anahtar kare için:
  - `pose`: kameradan parçanın koordinatına (parçanın ilk karesinin kamerası), metre;
  - `segment`: parçanın numarası; `joined`: ilk parçanın koordinatında poz (parça köprüleriyle; köprü kurulamadıysa
    yok);
  - `anchors`: penceredeki çapalar; `spread_m`, `spread_deg`: iki çapadan bulunan yerlerin farkı (ortak kare);
    `turn_deg`: yön farkı; `climb_m`: yükselmenin en yakın tanıktan farkı;
  - `problems`, `verdict` ("güvenilir", "yeniden ölçüldü", "şüpheli", "yeni parça", "atlandı"), `blamed` (suçlanan çapa);
  - `result`: pencerenin sonucu (derinlik haritaya gidecek, Faz 4).
  - `floor`: ToF zemini ölçtü, yani ölçek bu ölçümü kabul etti ([OLCEK](OLCEK.md)); poz grafiğinin yükseklik çapası
    bunu kullanır (Faz 5; [DONGU](DONGU.md)).
  - `factor`: pencereye uygulanan ölçek çarpanı: ToF'la ölçekten ya da, taşıma açıksa, çapalardan ([OLCEK](OLCEK.md),
    madde 7). Ölçek, zeminin Nested'in kendi ölçeğindeki yüksekliğini bununla bulur.

## Nasıl çalışır

1. **Sıçrama kuralı** (karar 0011): çapalar son 3 anahtar kareden, yeni kareye ve birbirine 45°'den yakın
   bakanlardan seçilir; en yeni ikili önce. İkili yoksa en yeni aday (pencere 2 kare). Aday yoksa pencere kurulmaz:
   yeni kare yeni bir parça başlatır. Adaylar aynı parçadan olmalı (en yeni adayınkinden): iki parça Nested'le
   bağlanmaz. Kural gimbalin açılarıyla, pencere kurulmadan uygulanır; motor boşuna çalışmaz. Zayıf, şüpheli ve
   suçlanan kare çapa olamaz, ama son 3'e sayılır: çapası olamayan kareler art arda gelince eski çapalar havuzdan düşer,
   yeni parça başlar. İlk yazımda bu kareler son 3'e hiç girmiyordu; ETH3D large_loop'ta karanlık aralıktan sonra eski
   bir çapa havuzda takılı kaldı ve her yeni pencereyi bozdu (şüpheli kareler zinciri; 2026-12-06'da düzeltildi).
2. **Yer:** her çapadan bir kestirim: çapanın zincirdeki pozu · penceredeki göreli poz (çapadan yeni kareye). İki
   kestirimin ortalaması alınır (yer aritmetik; yön, iki dönmenin toplamına en yakın dönme). Ölçek Nested'in metrik
   ölçeğidir: pencereler zincirin ölçeğine uydurulmaz (uydurulsaydı ölçek hatası birikirdi; Nested her pencerede metre
   verir).
3. **Ortak kare denetimi:** iki kestirimin farkı. Pencere, çapaların zincirdeki göreli yerini tutmuyorsa büyür
   (sınır 10 cm ya da 3°).
4. **Yön denetimi:** yeni karenin en yeni çapaya göre dönüşü (zincirde) ile gimbalin aynı dönüşü (sınır 5°; Nested'in
   dönüşleri gimballe ~1° içinde, karar 0011; ilk değer 3°'ydi, veri testi 5°'yi seçti: aşağıda, "Ölçüm").
5. **Dikey denetim** (karar 0011): yeni karenin en yeni çapaya göre yükselmesi (zincirde; parça gimbale oturtularak
   dünyaya çevrilir) barometrenin ve ToF'un aynı aradaki değişimiyle karşılaştırılır; Nested en az bir tanıkla 15 cm
   içinde tutmalı. Üç tanıktan ikisi kuralı: barometre ve ToF birbirini tutup Nested ayrılırsa Nested şüpheli;
   tanıklar ayrılırsa (ToF eşyanın üstünde sıçrar) Nested'in biriyle tutması yeter; ikisiyle de tutmazsa pencere
   yeniden ölçülür. Tanık ya da dünyanın yukarısı yoksa denetim yok.
6. **Hız ve yatay denetimleri** (karar 0011; Faz 6g; köprü 3.0.0'ın telemetrisiyle): yeni karenin çapaya göre
   yer değişimi parça gimbale oturtularak dünyaya çevrilir (`travel`), yatay bileşenine bakılır.
   - **Hız:** DJI'ın konum kaynağı iki kare boyunca güvenilirse (GPS, görüş ya da RTK; seçicinin `steady_since`'i),
     Nested'in yatay yolu DJI'ın hızının tümlevinin 1,5 katı + 0,3 m'yi aşamaz. Aşarsa sıçramadır (k55 gibi).
   - **Yatay:** iki kare boyunca DJI konum tutuyorsa (güvenilir kaynak ve sağ çubuk ortada; `held_since`) drone 0,4
     m'lik çemberin dışına çıkmaz; kameranın yerinde dönüşte çizdiği küçük çember payıyla sınır 0,56 m. DJI'ın
     gerçek ±0,3 m'si odada konum tutma denemesiyle (OPTI) ölçülecek.
   - Koşul iki kare boyunca sürmediyse (eski kayıt, ATTI, pilot çubuğu itiyor) denetim uygulanmaz: eski kayıtların ve
     veri setlerinin sonuçları değişmez.
7. **Birini çıkar** (denetimlerden biri tutmazsa; karar 0011):
   - Çapalar kendi başına (iki karelik pencere) ölçülür. Zincirdeki göreli yerlerini tutmuyorlarsa suçlu en yeni
     çapadır (yeri en az doğrulanmış olan): çapalığı biter; yeni kare eski çapayla ölçülür.
   - Tutuyorlarsa yeni kare her çapayla ayrı ölçülür. İki ölçüm birbirini, gimbali ve dikey tanıkları tutuyorsa yer
     onların ortalaması ("yeniden ölçüldü": üçlü pencere yanılmıştı). Tutmuyorsa suçlu yeni karedir: "şüpheli".
   - Tek çapalı pencerede çıkarılacak kare yok (aynı pencere aynı sonucu verir): yön tutmazsa yeni kare şüpheli.
   - Ek pencereler yalnız denetim tutmayınca çalışır (en çok üç iki karelik pencere, ~1,2 s).
8. **Şüpheli kare** yerine konur (kaydı tutulur), ama haritaya girmez (karar 0011: birini çıkar'ı geçemeyen kare
   çizilmez) ve sonraki karelere çapa olmaz; parça köprüsüne ve gimbal oturtmasına da girmez (yeri ve yönü yanlış
   olabilir). Zayıf kare yerine konur ve çapa olmaz.
9. **Parça köprüsü** (karar 0011, "Yeni parça ve telemetri köprüsü"): yeni parçanın ilk karesi, son yerleştirilen
   şüphesiz kareye telemetriyle bağlanır. Önceki parçanın kameraları gimbalin yönlerine oturtulur (parçadan dünyaya
   dönme, en küçük kareler); yeni karenin yönü gimbalden, yer değişimi `moved` farkından. Böylece her kare ilk parçanın
   koordinatında da bilinir (`joined`), ama köprü telemetri kadar kaba: hız 0,1 m/s adımla geliyor, yavaş hareketi
   görmüyor. Ortak görüş çıkınca döngü kapama düzeltecek (Faz 5).
10. **Köprü karesi** (karar 0011; sahibinin kararı, 2026-12-10): hızlı dönüşte çekilmiş kare (kayıttan kipte; canlı kip
   onu almaz; öneri kapalı kalması, sahibinin kararı bekliyor) zinciri bağlar ve sağlamsa çapa olur. Çapası bulunamazsa ya da şüpheli çıkarsa hiç
   alınmamış sayılır ("atlandı"): havuzda yer kaplamaz, yeni parça başlatmaz, birini çıkar'ın suçlaması geri alınır.
   Benzetme: hızlı geçerken aceleyle atılan taş sağlam düşerse basamak olur; sallanıyorsa hiç atılmamış sayılır ki
   arkadaki sağlam taş yerinde kalsın. Haritaya çizilmez ([HARITA](HARITA.md)).

**Seçilmeyenler:**
- **Yalnız en yeni çapadan yer:** daha basit, ama ortak kare denetiminin ölçüsü olmazdı; iki kestirimin ortalaması
  gürültüyü de azaltır.
- **Pencereyi zincirin ölçeğine uydurmak** (iki çapanın uzaklığından ölçek): tek kameralı görsel odometrinin yolu.
  Ölçek hatası birikir; çapalar yakınsa (yerinde dönüş) ölçek belirsizleşir. Nested metrik: gerek yok.
- **Uzak geçmişten çapa:** karar 0011 yasaklıyor (bakışça yakın eski kare pencereyi ters çevirebiliyor; o bağlantı
  döngü kapamanın işi).

## Önemli işlevler

- **`Chain.add(frame_id, image, clues, weak)`:** kareyi zincire ekler; `Placement` döndürür.
- **`choose(recent, view)`:** sıçrama kuralı.
- **`locate(known, window)`:** çapalardan yer ve ortak kare farkı.
- **`Chain._recheck`:** birini çıkar.
- **`Chain._bridge`:** parça köprüsü.
- **`clues(keyframe)`:** seçicinin anahtar karesinden telemetri.

## Ayarlar

Yok; sabitler kodda (karar 0011'in değerleri ve veri testinin ölçümü):

| Sabit | Değer | Anlamı |
|---|---|---|
| `JUMP_DEG` | 45° | Çapa, yeni kareye ve öbür çapaya bundan yakın bakmalı |
| `RECENT` | 3 | Çapalar son kaç anahtar kareden seçilir |
| `SPREAD_M`, `SPREAD_DEG` | 10 cm, 3° | İki ölçüm bundan çok ayrılırsa birbirini tutmuyor (ortak kare, birini çıkar); 15 cm sınandı, karışık (Ölçüm) |
| `TURN_DEG` | 5° | Penceredeki dönüş gimbalinkinden bundan çok ayrılırsa yön tutmuyor (3°'de yanlış alarm iki kat) |
| `CLIMB_M` | 15 cm | Nested'in yükselmesi en yakın tanıktan bundan çok ayrılırsa dikey tutmuyor (ToF 0,1 m adımlı) |
| `TILT_DPS` | 5°/s | Gimbal bundan hızlı eğilirken zemin ölçülmez (karenin eğimi video–telemetri farkının payı kadar kayık) |

## Hata durumları

| Durum | Davranış |
|---|---|
| Çapa yok (sıçrama) | Yeni parça; telemetriyle köprü |
| Telemetrinin yer değişimi yok | Köprü kurulamaz: parça ve sonrakiler ilk parçanın koordinatında bilinmez (`joined` yok) |
| Ortak kare, yön ya da dikey tutmuyor | Birini çıkar; suçlu yeni kareyse şüpheli, çapaysa çapalığı biter |
| Barometre ya da ToF yok, dünyanın yukarısı verilmemiş | Dikey denetim o tanıksız ya da hiç yapılmaz |
| Motor hata verir | Hata yukarı çıkar (ekran kartı süreci yeniden başlatır; [MOTOR](MOTOR.md)) |

## Testler

- Hız ve yatay denetimleri (Faz 6g; `tests/unit/test_chain.py`): Nested 4. kareyi 1 m kaydırır; konum tutulurken iki
  denetim de, pilot çubuğu iterken yalnız hız, konum kaynağı yokken hiçbiri tutmaz; koşul iki kare boyunca sürmediyse
  bakılmaz; çember payı içindeki kayma sorun değil; hızın tümlevi yoksa hız denetimi yok.

`tests/unit/test_chain.py`, 23 test, ~2 s; sahte motor (pozları kesin) ve "yalancı" motor (belirli bir karede
bilerek yanlış poz):
- sıçrama kuralı: aday seçimi, en yeni ikili, ikilisi olmayan aday, tam 45°'nin dışı, parçaların karışmaması;
- zincir gerçek yolu kesin buluyor; denetimler tutuyor;
- her adımda 60° dönünce her kare yeni parça; kusursuz telemetriyle köprü her kareyi gerçek yerine koyuyor; telemetri
  yoksa köprü yok;
- zayıf kare çapa olmuyor;
- yeni kare 10° yanlış dönünce yön tutmuyor, birini çıkar düzeltemiyor: şüpheli, çapa değil;
- üçlü pencere yanılıp ikililer doğruyken yer yeniden ölçülüyor (gerçek yer);
- yeri bozuk (yönü doğru) bir kare kendi penceresinde yakalanmıyor; çapa olunca ortak kare tutmuyor, suçlanıyor,
  yeni kare eski çapayla gerçek yerine konuyor;
- tek çapalı pencerede yön tutmazsa şüpheli;
- art arda üç şüpheli kareden sonra eski çapalar havuzdan düşüyor, yeni parça başlıyor;
- köprü karesi: şüpheli köprü kareleri havuzu boşaltmıyor, zincir kopmuyor; bağlanamayan köprü karesi yeni
  parça başlatmıyor; sağlam köprü karesi çapa oluyor;
- üçlü pencere yeni kareyi 0,5 m aşağı koyunca dikey tutmuyor, yer yeniden ölçülüyor; ToF tek başına sıçrayınca
  (eşya) sorun sayılmıyor; dünyanın yukarısı verilmezse denetim yok;
- ortalama, ortak kare farkı ve en yakın dönme; anahtar kareden telemetri.

Veri testindeki ölçüm (`scripts/veri_testi.py --zincir`, [VERI_TESTI](VERI_TESTI.md)): `tests/unit/test_datasets.py`.

## 25010

- **İşlevsel doğruluk:** veri setlerinde yolun konum hatası (ATE) ve kayma; aşağıda, "Ölçüm".
- **Güvenilirlik (hataya dayanıklılık):** denetimler ve birini çıkar; şüpheli kare çapa olmaz.
- **Performans:** denetim tutunca ek pencere yok; tutmazsa en çok üç iki karelik pencere.

## Ölçüm

Veri testinin zinciri (`scripts\veri_testi.py --zincir`, [VERI_TESTI](VERI_TESTI.md), "Zincir: sonuç"): TUM RGB-D'nin
14, ETH3D'nin 15 ve EuRoC'un 6 dizisi. Telemetri gerçek yoldan: kusursuz gimbal, DJI'ınki gibi kaba hız (0,1 m/s
adımla); dikey denetim yalnız EuRoC'ta (gerçek konumu yerçekimine hizalı). Kamera bilgisi verilir (kırpma).

**Taban çizgisi** (2026-12-07; sonuç `data\veri_testi\20261207_son\zincir.json`). Küme başına ortanca, parantezde
en küçük ve en büyük:

| Küme | Dizi | Yol (m) | ATE (cm) | Ölçek | Ölçekli ATE (cm) | Kayma (%/m) |
|---|---|---|---|---|---|---|
| TUM: masa, oda, ofis | 8 | 8,7 (4,3–21,2) | 7,1 (1,4–15,4) | 1,06 (1,01–1,14) | 4,8 (0,8–15,3) | 4,9 (1,0–6,8) |
| TUM: zor (yer, yerinde dönüş, döngü, uzak düzlem) | 6 | 5,0 (1,3–10,8) | 35,1 (3,4–94,3) | 1,16 (0,64–3,14) | 5,7 (2,9–12,4) | 20,0 (7,4–68,8) |
| ETH3D | 7 | 11,4 (3,4–28,5) | 14,6 (3,8–46,0) | 1,00 (0,72–1,13) | 7,5 (3,8–26,1) | 7,4 (3,7–27,3) |
| EuRoC (drone) | 6 | 72,2 (32,7–82,6) | 53,7 (40,5–62,6) | 1,18 (1,13–1,30) | 38,0 (30,1–52,1) | 18,7 (14,1–23,6) |

- Hatanın çoğu Nested'in ölçeğinden: ölçek düzeltilince ATE yaklaşık yarıya iniyor. ToF'la ölçek düzeltmesi (karar 0011)
  bu farkı kapatacak.
- Zor durumlar: yere bakan kamera (TUM fr1 floor, ölçek ~0,63), uzak düz sahne (TUM fr3 far, 2,5–3,1 kat), tekrarlı doku
  ve tavan (ETH3D repetitive, ceiling). EuRoC'ta drone hızlı, görüntü gri ve oda geniş: kayma 1 m'de %14–24.
- Karanlık dizilerin anahtar kareleri seçicinin eşiğinin altında: zincire girmiyor.
- Parça köprüsü kaba: birden çok parçalı dizilerde köprülü ATE parça içindekinin birkaç katı (telemetrinin hızı
  0,1 m/s adımla). Kendi uçuşumuzda (31 Ekim, 2026-12-09): köprü ikinci parçayı 2,9–4,5° dönük koydu; aynı duvar iki
  kez, 13–20 cm arayla çizildi (göz denetimi; DURUM). Ama kopmasız zincirde de uçuşun iki yarısı 4,2° ve 16 cm
  ayrı (2026-12-10): bu dönmenin çoğu köprünün değil, zincirin biriken kaymasının; köprü onu ne düzeltiyor ne
  büyütüyor.
- Köprü kareleri denemesi (31 Ekim, canlı kip, 2026-12-09): hızlı dönüş kareleri zincire basamak oldu, haritaya
  çizilmedi. 353. saniyedeki kopma kalktı; 470. saniyede iki hızlı kare şüpheli çıktı ve zincir yine koptu (bir kopma,
  daha geç). Hızlı kareleri haritaya çizmemek parçanın iç tutarlılığını iyileştirdi (DURUM). 70°'lik sıçrama sınırı
  yardım etmedi (kopma 3,7 s kaydı): 470. saniyede üç şüpheli kare art arda gelince "son 3 kare" kuralı eski çapaları
  havuzdan düşürdü. Şüpheli ya da bağlanamayan köprü karesi hiç alınmamış sayılınca (havuzu boşaltmayınca)
  zincir 31 Ekim'in tamamında kopmadı (2026-12-10; deneme, kod değişmedi): 108 kare tek parça, iki köprü karesi
  atlandı, zeminin eğimi 3,0° → 1,8°. Kayıttan kipte kalıcı oldu (sahibinin kararı, 2026-12-10; "Nasıl
  çalışır" 9); canlıda kapalı (öneri; sahibinin kararı bekliyor, DURUM). Kodla ölçüm (kayıttan kip, 2026-12-10): 108 anahtar kare tek parça; 9 köprü
  karesinden 7'si güvenilir, 2'si atlandı; 1 şüpheli kare. Uçuşun iki yarısı 4,15° ve 16,8 cm ayrı (ICP'yle 7,1 cm).

**Denetimler** (son ölçüm, 2187 adım; betik `data\araclar\zincir_20261206\cozumle.py`):

| Dizi | ATE, denetimsiz (cm) | ATE, denetimli (cm) | Şüpheli kare |
|---|---|---|---|
| ETH3D repetitive (tekrarlı doku) | 53,7 | 32,8 | 11 |
| ETH3D ceiling (tavan) | 75,1 | 46,0 | 11 |
| ETH3D large_loop | 10,8 | 10,0 | 1 |
| Öteki diziler | — | aynı ya da ±1 cm | 0–2 |

- Kötü adımların (yer hatası > 20 cm; %2,7) %40'ını ortak kare (> 10 cm; yanlış alarm %0,3), %12'sini yön (> 5°; yanlış
  alarm 2128 adımda 1) yakalıyor. Kaçanların çoğu ölçek ya da yatay yer hatası: pencere kendi içinde tutarlı.
- Çoğu dizide denetim sonucu değiştirmiyor (nadiren tetikleniyor); Nested'in sürekli yanıldığı sahnede (tekrarlı doku,
  tavan) yanlış yerleri ayırıyor: güvenilir karelerin ATE'si 25,0 ve 39,5 cm.
- **Yön eşiği 5°** (ilk değer 3°): 3°'de yanlış alarm iki katıydı; ETH3D large_loop'ta karanlıktan sonraki iki iyi kare
  şüpheli sayıldı, zincir karanlıktan önceki uzak bir çapaya dayandı, yol 30 cm kaydı (5°'de 10 cm).
- **Son 3 kare kuralının düzeltilmesi** (Nasıl çalışır, 1): ceiling'de denetimli zincirin ATE'si 101 cm'den 46 cm'ye
  indi.
- Dikey denetim yalnız EuRoC'ta sınanabildi (gerçek konumu yerçekimine hizalı): bir kez tetiklendi. D uçuşunda gerçek
  barometre ve ToF'la sondaki inişte üç kareyi yakaladı (aşağıda).

**Ortak kare sınırı 15 cm** (sahibinin önerisi, 2026-12-07; tek değişken `SPREAD_M`; betik
`data\araclar\zincir_20261206\ortak_kare_15.py`, sonuç `data\analiz\zincir\ortak_kare_15.json`). Ortak kare
denetiminin tetiklendiği 7 dizi; öteki dizilerde sınır değişince sonuç değişmez. ATE ve bütün yol (köprülü), cm:

| Dizi | 10 cm | 15 cm | Şüpheli kare (10 / 15) |
|---|---|---|---|
| ETH3D ceiling | 46,0; bütün yol 191 | 45,3; bütün yol 179 | 11 / 5 |
| ETH3D repetitive | 32,8; bütün yol 45 | 29,3; bütün yol 36 | 11 / 6 |
| ETH3D camera_shake, large_loop | 3,8; 10,0 | aynı | — |
| TUM fr1 floor | 46,9 | 51,1 | 0 / 1 |
| TUM fr2 large_with_loop | 23,3 | 25,9 | 2 / 1 |
| EuRoC V2_03 | bütün yol 73,5 | bütün yol 75,7 | 2 / 1 |

Sonuç karışık: 15 cm, Nested'in zaten yanıldığı sahnelerde (tavan, tekrarlı doku) daha az kareyi şüpheli sayıyor; 10 cm'nin
yakaladığı gerçek kötü adımları (yere bakan kamera, döngülü TUM, EuRoC'un zor dizisi) ise kaçırıyor. Sınır 10 cm kaldı;
kendi uçuşlarımız ve haritanın doğruluğu (Faz 4) gelince yeniden bakılır.

**Seçicinin iki kipi D kaydında** (2026-12-07; tek değişken: seçicinin kipi; aynı zincir, aynı eşikler; sonuç
`data\analiz\zincir\d_donus_canli.json`, `d_donus_kayit.json`):

| | Canlı (`LIVE`) | Kayıttan (`REPLAY`) |
|---|---|---|
| Anahtar kare (reddedilen) | 96 (73 dönüşte) | 104 (0) |
| Parça | 3 | 3 |
| Şüpheli kare | 9 | 11 |
| Zincirin yolu (GPS'e göre 38,9 m) | 35,8 m | 38,5 m |
| Başa dönüş: yatayda (gerçek 1,8 cm) | 186 cm | 199 cm |
| Başa dönüş: dikeyde (gerçek +26,3 cm) | +48 cm | −7 cm |

Kayıttan kip 8 anahtar kare fazla işledi; parça sayısı değişmedi (D'nin parçaları gimbalin −90°'den 0°'ye ve geri hızlı
dönüşünden; arada 15°'de bir kare alınsa da adım 45°'yi aşıyor). Başa dönüş hatası bu uçuşta aynı düzeyde (dikeyde ters
yönde). Tek uçuş, kesin değil. Asıl ölçüt harita (Faz 4): boşluk kalıyor mu, yanlış duvar çıkıyor mu (insan denetimi).

**Sıçrama sınırı ve köprü karesi** (Faz 3 madde 7; 2026-12-06, betik `data\araclar\zincir_20261206\esik_deneyi.py`,
sonuç `data\analiz\zincir\esik_deneyi.json`). Bütün yolun hatası (köprülü), cm:

| Dizi | 30° adım, sınır 45° | 30° adım, sınır 70° | 15° adım, hepsi | 15° adım, yalnız yavaş (parça) |
|---|---|---|---|---|
| TUM fr1 desk | 5,4 | 4,8 | 6,1 | 5,0 (2) |
| TUM fr1 desk2 | 6,8 | 8,7 | 7,8 | 7,5 (3) |
| TUM fr1 room | 42,0 | 46,7 | 11,4 | 11,2 (6) |
| TUM fr1 360 | 4,8 | 4,6 | 5,6 | — (70 karenin 5'i kalıyor) |
| EuRoC V1_03 | 46,2 | 45,0 | 43,5 | 47,4 (8) |
| EuRoC V2_03 | 73,0 | 73,7 | 79,8 | 76,6 (15) |

- **Sıçrama sınırı:** anahtar kareler 30°'de bir seçilince (adım büyük) sınırın 45° ya da 70° olması tutarlı bir fark
  yaratmıyor; çöküş görülmedi, desk2'de 45° daha iyi. Faz 2'nin çöküşleri adım > 25° ile kapsam > 45° birlikteyken
  çıkmıştı; burada adım 30°'de kaldı. 45° kalabilir: bedeli birkaç fazla parça.
- **Köprü karesi:** veri setlerinde anahtar karelerin çoğu hızlı dönüşte (bakış > 30°/s) çekilmiş: fr1 360'ta 70'in
  65'i, fr1 room'da 92'nin 68'i, EuRoC'un zor dizilerinde ~250'nin ~160'ı (elde ve drone'da hızlı hareket). Seçici
  gibi bunlar atılınca zincir 2–15 parçaya bölünüyor; parçalar telemetriyle bağlanınca bütün yolun hatası aynı ya da
  daha kötü (V1_03: 43,5 → 47,4 cm). Tutulunca tek parça. Yani bulanık olabilecek köprü kareleri konumu bozmuyor; karar
  0011'in "köprü karesi" önerisini destekliyor. Kural sahibinin kararıyla değişir (DURUM, "Sahibin kararını
  bekleyenler"). Sınır: veri setlerindeki "hızlı" kareler 30°/s'nin biraz üstünde; Mini 3'ün hızlı dönüşündeki
  bulanıklık daha büyük olabilir.
- Seyrek anahtar kare (30°) fr1 room'da hatayı 11,4'ten 42 cm'ye çıkarıyor: 15°'lik adım gerekli.

**Kendi uçuşumuz: D'de başa dönüş** (2026-12-06; betik `data\araclar\zincir_20261206\d_donus.py`, sonuç
`data\analiz\zincir\d_donus.json`). Dış mekân, GPS'li; 186 s, kamera 0–42 s ve 152–187 s'de dik aşağı (tahtanın
üstünde), arada ileri (2,2 m'de). Kayıt kaynağı → gerçek kare seçici → zincir (Mini 3'ün kalibrasyonu, barometre ve ToF
dikey denetimde, seçiciye sahnenin uzaklığı son pencereden).
- Seçici 96 anahtar kare aldı (73 kare dönüşte reddedildi, zayıf yok). Drone tahtanın üstünde dururken anahtar kare
  alınmıyor (kımıldamıyor): başa dönüş, tahtanın göründüğü ilk (0,4 s) ve son (187,4 s) anahtar kare arasında ölçüldü.
- Zincir: 3 parça (gimbal dik aşağıdan ileriye ve geri dönerken sıçrama), hepsi köprüyle bağlı; 83 güvenilir, 1 yeniden
  ölçülmüş, 9 şüpheli kare. Zincirin yolu 35,8 m (GPS'e göre 38,9 m).
- Adım başına yön farkı (gimbale göre) ortancası 0,27°, p90 1,5°. Dikey farkın ortancası 1 cm, p90 9 cm.

| 0,4 s → 187,4 s | Yatayda | Dikeyde |
|---|---|---|
| Gerçek (tahta) | 1,8 cm | +26,3 cm |
| Zincir | 186 cm (hata: yolun %5,2'si) | +48 cm (hata 22 cm) |
| DJI'ın hızlarının toplamı ve barometre | 136 cm | +30 cm |
| GPS (4 Aralık çözümlemesi, durma aralıklarında) | 79 cm | — |

- Zincir bu uçuşta DJI'ın kaba ölçümünden biraz kötü. Nedenleri: ileri bakarken uzak, açık sahne (Nested'in ölçeği uzak
  düz sahnede zayıf; TUM'un uzak dizileri gibi), yere dik bakarken ölçek hatası (C'de %14) ve parçaların telemetriyle
  bağlanması. Sondaki inişte dikey denetim Nested'in yükselmesini barometre ve ToF'tan 0,2–0,4 m farklı buldu, üç
  kareyi şüpheli saydı: denetim doğru yerde devrede.
- Düzeltecekler: ToF'la ölçek (karar 0011) ve döngü kapama (başa dönünce başlangıç görünür; Faz 5).

## Bilinen sınırlar

- **Ölçek:** zincirin ölçeği Nested'inki; çoğu dizide %0–15 kısa (EuRoC'ta %13–30; yere bakan TUM fr1 floor'da 1,6
  kat uzun, uzak düz sahnelerde 2,5–3 kat kısa). Denetimler bunu göremez: pencere kendi içinde tutarlı. Düzeltme
  ToF'la (karar 0011; öneri Faz 4a, zemin haritadan çıkınca).
- **Denetimlerin gücü sınırlı:** kötü adımların (yer hatası > 20 cm) üçte birini ortak kare, beşte birini yön
  yakalıyor; çoğu ölçek ya da yatay yer hatası. Hız ve yatay denetimler yok: hız denetimi karenin zamanını ve drone'un
  en yüksek hızını, yatay denetim duruşun bilinmesini (köprü kumanda çubuklarını okumuyor) ister.
- **Veri setinde gimbal kusursuz:** yön denetimi gerçek yönle sınanıyor; Mini 3'ün gimbali ~1° içinde (karar 0011).
- **Köprü kaba:** telemetrinin hızı 0,1 m/s adımla; yavaş hareket görünmez.
- **Arka plan katmanı (6 kare) ve uçuş sonrası katman yok;** poz grafiği yok (döngü kapamayla, Faz 5).
- **Kendi uçuşumuzda zincir tek başına DJI'ın kaba ölçümünden biraz kötü** (D: 36 m'de 1,86 m'ye karşı 1,36 m); tek
  uçuş, dış mekân, ileri bakarken uzak sahne.
- **Durunca anahtar kare yok:** seçici kımıldamayan drone'dan kare almaz; zincir de o arada ilerlemez (doğru), ama
  başa dönüş gibi ölçümler tahtanın göründüğü son anahtar kareye bağlı.
