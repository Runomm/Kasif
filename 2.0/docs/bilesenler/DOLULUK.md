# Uçuşun doluluk haritası (`kasif.occupancy`)

## Ne için

Uçarken üç soru durmadan sorulur: bu nokta boş mu, en yakın engel ne kadar uzakta, pencerede nereler dolu görünsün?
Bunları emniyet bekçisi, otopilot, planlayıcı ve pencere sorar. Yüzey haritası ([ALT_HARITA](ALT_HARITA.md)) güzel bir
ağ çıkarır ama bu sorulara yavaştı: harita her değiştiğinde ilk sorgu ortanca 0,8 s, en çok 2 s sürüyor, döngü
kapanınca 15 s'yi aşıyordu. İlk gerçek uçuşta (2026-12-18) o sürede görüntü de çubuk komutu da bekledi.

Benzetme: uzay küçük kutulara bölünür, her kutuda iki sayaç vardır: "burada yüzey gördüm" ve "buradan ışık geçti".
Karar oylamayla verilir.

Karar 0005 düz doluluk haritasını geri dönüş yolu olarak saymış, döngü kapamada kaydırılamadığı için seçmemişti. Burada
kaydırılabiliyor: her karenin oyu geri alınıp yeni yerinde yeniden verilebilir. Yüzey haritası (TSDF) ağ için duruyor.

```mermaid
flowchart LR
    kare["Anahtar kare: derinlik, kamera, yer"] --> oy["Oy: yüzey mi, boş mu"]
    dongu["Döngü kapandı: karelerin yeni yeri"] --> tasi["Eski oyları çıkar, yenisini ver"]
    oy --> harita["Bloklar: kutu başına üç sayaç"]
    tasi --> harita
    harita -- "değişmez görünüş (View)" --> vitrin["İstasyonun vitrini"]
    vitrin --> soran["Emniyet, otopilot, planlayıcı, pencere"]
```

## Girdi ve çıktı

- **Girdi:** anahtar karenin derinliği (m), kamerası, yeri (kameradan dünyaya, kuzey-doğu-aşağı); döngüden sonra
  karelerin yeni yerleri.
- **Çıktı (`View`):** `state` (bilinmiyor, boş, dolu), `lattice` (aynı soru düzenli bir kafes için, toplu ve hızlı),
  `clearance` (en yakın engele uzaklık, m; 1 m'nin ötesi sonsuz), `obstacles` (dolu kutuların merkezleri).

## Nasıl çalışır

1. **Oy** (`_vote`): karenin görüş alanındaki 8 cm'lik kutuların merkezi kameraya izdüşürülür, pikselinin derinliğiyle
   karşılaştırılır. Derinlik önce karenin ölçek çarpanıyla çarpılır ([OLCEK_GRAFIGI](OLCEK_GRAFIGI.md)). Yüzeyin 8 cm
   önünden 16 cm arkasına kadar "yüzey", daha önde "boş" oyu; arkası görülmez, oy yok.
   6 m'den uzak yüzey çizilmez ama ona giden ışın 4 m'ye kadar "boş" oyu verir (sahibinin onayı, 2026-12-14, soru 9).
   Gök de öyle (2026-12-20): derinliği sonsuz gelir ([MOTOR](MOTOR.md)), önü boş sayılır, yüzey çizilmez. Ölçek grafiğine
   girmez.
2. **Karar** (`_kinds`): yüzey oylarının payı %20'yi geçerse dolu; oyu varsa boş; yoksa bilinmiyor. Böylece uzaktan yanlış
   dolu çizilen yer yakından boş görüldükçe silinir (sahibinin kararı, 2026-12-18: kanepenin arkası). Eskiden 10 oydan
   biri "dolu" derse kutu dolu kalıyordu.
3. **Kör cep** (`_pocket`): kamera kendi bulunduğu yeri göremez. Drone orada asılı durduğuna göre orası boştur: karenin
   yatayda ve dikeyde 0,5 m çevresindeki oysuz kutular boş sayılır. Oy varsa cebin sözü geçmez. Dikey boyu 2026-12-23'te
   0,3'ten 0,5 m'ye çıktı (aşağıda, "Kör cebin boyu").
   İlk gerçek uçuşta cep "bilinmiyor" kalmıştı: planlayıcı üçüncü Keşif'te drone'un yerinden çıkacak yol bulamadı,
   emniyet de kalkar kalkmaz cebin kıyısını engel saydı. DJI'ın konum tutması drone'u tarama boyunca 40 cm yana, 19 cm
   yukarı aşağı gezdirmişti; simülasyondaki drone kıpırdamadığı için orada görünmüyordu.
4. **Yer düzelince** (`move`, `tidy`): yeri 2 cm ya da 0,5°'den çok değişen karenin eski oyları çıkarılır, yenileri
   verilir. Oylar tamsayı: sonuç, baştan kurulan haritayla birebir aynı. Canlıda sıra boşken kare kare yapılır.
5. **Kilitsiz okuma:** değişen blok kopyalanıp yenilenir; elindeki görünüşü okuyan beklemez.

**Pay neden %20?** Gerçek değeri bilinen dizilerde iki hata birlikte ölçüldü (`pay_dene.py`): cismin kendisini boş
sanmak (tehlikeli) ve gerçek yüzeyden 0,3 m'den uzak boşluğu dolu sanmak (drone'u durdurur).

| Kural (9 dizi: ICL 4, TUM 3, EuRoC 2) | Cisim boş sanıldı | Uzak sahte engel | Boşun tamlığı |
|---|---|---|---|
| Eski (alt haritaların en büyüğü, 0,99) | %1,9 | %15,8 | %63 |
| Pay 0,1 | %2,0 | %13,5 | %66 |
| **Pay 0,2 (seçilen)** | **%2,7** | **%9,9** | **%70** |
| Pay 0,3 | %3,5 | %7,7 | %73 |
| Pay 0,5 | %8,1 | %3,6 | %80 |

Tehlikeli hata daha pahalı olduğu için 0,3 değil 0,2 seçildi; sahibi onayladı (2026-12-19). İlk gerçek uçuşun
haritalarında ikisi de drone'un geçtiği yerde sahte engel bırakmıyor. Bu iki tablo yalnız payın etkisidir; aynı gün
eklenen iki yöntemle sayılar aşağıda, "Sahte engeli azaltmak".

**%2,7 tehlikeli mi?** (sahibinin sorusu, 2026-12-19; `oda_hiz_20261219\pay_yakin.py`, aynı 9 dizi.) Emniyet tek kutuya değil
uzaklığa bakar: en yakın dolu kutuya 25 cm kala durur, otopilot 35 cm kala yolu kapalı sayar. Bir cismin bir kutusu
silinse de komşusu duruyorsa drone yine durur. Asıl tehlike, çevresinde hiç dolu kutu kalmamasıdır:

| Kural | Cisim boş sanıldı | ... ve 25 cm yakınında dolu yok | Boş yer sahte engelle kapalı (35 cm) |
|---|---|---|---|
| Eski | %1,9 | %0,03 | %44 |
| Pay 0,1 | %2,0 | %0,04 | %39 |
| **Pay 0,2** | **%2,7** | **%0,05** | **%32** |
| Pay 0,3 | %3,5 | %0,10 | %28 |

Yani görünmez kalan cisim on binde 3'ten 5'e çıkıyor; buna karşılık sahte engelin kapattığı boş yer dörtte bir azalıyor.
Kalan risk ince cisimlerde: sandalye bacağı, kablo, cam. Işık yanlarından geçtiği için "boş" oyu toplarlar; bunu hiçbir
pay çözmez (PLAN, "İnce engel testi").

### Sahte engeli azaltmak (2026-12-19)

Sahibinin sorusu: "boş yer sahte engel yüzünden kapalı olma oranını daha ne kadar düşürebiliriz?" Önce nedeni arandı:
sahte kutuların çoğu duvarların hemen önünde, duvarın ikinci bir kopyası gibi duruyordu. Nested aynı duvarı kareden kareye
%3–15 farklı uzaklıkta görüyor. Buna iki yöntem bulundu, ikisi de kodda:

1. **Ölçek grafiği** ([OLCEK_GRAFIGI](OLCEK_GRAFIGI.md)): kareler ortak gördükleri yüzeylere bakarak birbirine ayarlanır;
   duvarın kopyaları üst üste biner.
2. **İnce ön bant** (`FRONT_M`): yüzeyin önündeki "yüzey" payı 16 cm'den 8 cm'ye indi. Ölçülen yüzeyin 8–16 cm önü artık
   boş oyu alır. Benzetme: duvarın önüne koyduğun emniyet şeridini daraltmak; duvarın yeri artık daha iyi bilindiği için
   mümkün oldu.

| Pay %20, 9 dizinin ortalaması | Eski kural | Gece onaylanan | + ölçek grafiği | + ince ön bant (**bugünkü**) |
|---|---|---|---|---|
| Boş yer sahte engel yüzünden kapalı | %44,1 | %32,3 | %26,1 | **%19,8** |
| Kameranın geçtiği yer bile kapalı (orası kesin boş) | %12,6 | %1,9 | %2,3 | **%1,5** |
| Boş yerin boş bilinen payı | %86,2 | %90,2 | %92,0 | **%93,3** |
| Cismin bir noktası boş sanıldı | %1,9 | %2,7 | %2,4 | **%3,9** |
| ... ve 25 cm yakınında dolu kutu da yok (asıl tehlike) | %0,03 | %0,05 | %0,02 | **%0,04** |
| Görünmez kalan ince cisim | %0,03 | %0,08 | %0,08 | **%0,15** |

Bedeli açık: ince ön bant cismin tek tek noktalarını daha çok kaçırıyor (%2,7 → %3,9). Asıl tehlike büyümüyor, çünkü
komşu kutu duruyor ve emniyet kutuya değil uzaklığa bakıyor. İnce cisimde (sandalye bacağı) risk küçük ama ikiye katlandı.

**Tatlı nokta %20–30.** Üç yöntem, %10'dan %60'a on bir payla denendi (`sato_20261219\egri.py`, `grafik.py`):

![Payın altı ölçüye etkisi](../sunum/gorsel/doluluk_pay.svg)

![Kazanç ve tehlike dengesi](../sunum/gorsel/doluluk_denge.svg)

| Bugünkü yöntem | %10 | **%20** | %25 | %30 | %35 | %40 | %50 | %60 |
|---|---|---|---|---|---|---|---|---|
| Boş yer kapalı | %25,4 | **%19,8** | %18,3 | %17,5 | %15,9 | %14,9 | %11,5 | %10,9 |
| 25 cm yakınında dolu yok | %0,03 | **%0,04** | %0,05 | %0,06 | %0,12 | %0,14 | %0,29 | %0,38 |
| Görünmez ince cisim | %0,06 | **%0,15** | %0,20 | %0,20 | %0,47 | %0,59 | %1,12 | %1,58 |

%30'a kadar tehlike hemen hemen düz gider, %35'te ikiye katlanır. %20'den %30'a çıkmanın kazancı yalnız 2,3 puan; bu yüzden
onaylanan %20 duruyor, %30'un ötesi önerilmiyor.

**Denenip bırakılanlar:** yakın bakışa öncelik ve uzak oyu az sayan ağırlıklar (1/z, 1/z²; yarar yok); cismin kenarındaki
pikselleri atmak (sandalye bacakları kayboluyor); 4 m'den uzak yüzeyi saymamak (yarar yok); komşusundan az oy alan katmanı
silmek (gerçek cisimleri de siliyor, cismin %15–36'sı boş sanılıyor); oyların TSDF gibi ortalaması (ince banda ek kazanç yok).

Kalan %20'nin nedeni ayrıca ölçülmedi. Aday: Nested'in derinliği karenin içinde de bükmesi (kenarı uzak, ortası yakın); kare
başına tek çarpan onu düzeltemez.

### Kör cebin boyu (2026-12-23)

Yerden kalkan ilk simülasyonda drone tek durakta kaldı: 228 s'si dururken gidecek yer bulamadı. Harita sağlamdı; drone
yalnız birkaç santim yer değiştirmişti. Emniyet drone'un 0,3 m altına ve üstüne kadar bakar; cep de tam 0,3 m'ydi.
Karelerini çektiği yükseklikten birkaç santim ayrılan drone'un bandı cebin dışına, "görülmemiş" yere taşıyordu.
Benzetme: kapının tam boyu kadar açılan bir geçitten, parmak ucuna kalkınca geçememek.

Gerçek uçuş da aynı yerdeydi. Üçüncü uçuş gününün iki haritasında, asıl engeli 0,5 m'den uzakta olan yönlerin kaçını
emniyet yalnız "görülmemiş yer" yüzünden kapatıyor? (`ucus_20261223\cep.py`; uçuş başına dört an.)

| Drone, karelerin yüksekliğine göre | −20 cm | −10 cm | −5 cm | 0 | +5 cm | +10 cm | +20 cm |
|---|---|---|---|---|---|---|---|
| 1. uçuş, cep 0,3 m (eski) | %30 | %29 | %4 | %4 | %9 | %17 | %81 |
| 1. uçuş, cep 0,4 m | %30 | %5 | %4 | %4 | %3 | %17 | %32 |
| **1. uçuş, cep 0,5 m** | **%5** | **%5** | **%4** | **%4** | **%3** | **%3** | **%23** |
| Simülasyon (ICL), cep 0,3 m | %100 | %100 | %25 | %25 | %25 | %100 | %100 |
| **Simülasyon (ICL), cep 0,5 m** | **%17** | **%25** | **%25** | **%25** | **%25** | **%29** | **%92** |

İkinci uçuşta cebin boyu fark etmedi (hepsinde %28–32). Drone havada asılıyken ±20 cm oynayabiliyor (ilk gerçek uçuşta
ölçüldü): boy, emniyetin bandı (0,3 m) ile o oynamanın toplamı.

**Varsayım doğru mu?** Cep, görülmemiş yeri boş sayar; yanlışsa drone oraya çarpabilir. İki uçuşun 515 karesinde, cebin
içinde kalıp başka bir yerden görülmüş kutulara bakıldı (`cep3.py`): eklenen 0,3–0,5 m'lik dilimde en çok %0,3'ü dolu
çıktı; eski 0–0,3 m'lik dilimde %0,2'ydi. O dilimin üstte (1. uçuş) %6–17'si hiç görülmedi; oradaki varsayım denetlenemiyor.

## Önemli işlevler

- `Occupancy.add`, `move`, `tidy`, `view`: yalnız harita iş parçacığı çağırır. `factor(kare)`: karenin ölçek çarpanı.
- `View.state`, `View.lattice`, `View.clearance`, `View.obstacles`: her iş parçacığından. `View.closest(noktalar)`: yüzey en yakın kaç
  metreden görüldü (planlayıcının yüzey turu; [PLANLAYICI](PLANLAYICI.md)).
- `clearance(points, shore, band)`: `shore` bilinen bölgenin kıyısını da engel sayar; `band` kıyıyı yalnız noktanın
  yüksekliğinin ±band'ında arar (emniyetin yol denetimi).

## Ayarlar

| Ad | Değer | Neden |
|---|---|---|
| `CELL_M`, `BLOCK` | 8 cm, 16 kutu | Emniyetin eşiklerine (25 ve 50 cm) yeterince ince; blok yalnız görülen yerde açılır |
| `OCCUPIED_SHARE` | 0,2 | Yukarıdaki tablo (sahibinin onayı, 2026-12-19) |
| `FRONT_M` | 8 cm | Yüzeyin önündeki "yüzey" payı; 16'dan indi ("Sahte engeli azaltmak") |
| `OPEN_M` | 4 m | Uzak yüzeye giden ışının boş oyu |
| `POCKET_M`, `POCKET_UP_M` | 0,5 m, 0,5 m | Kör cep. Yatayda: 0,5 m'ye kadar kameranın ±20,5°'lik dikey görüşü ±19 cm'lik iniş çıkışı kaplamıyor. Dikeyde: emniyetin bandı 0,3 m + o oynama 0,2 m |
| `REACH_M` | 1 m | Uzaklık buraya kadar aranır |

## Hata durumları

Geçersiz derinlik (0, nan) oy vermez. Haritada hiç kare yoksa her yer bilinmiyor.

## Testler

`tests/unit/test_occupancy.py`: bir karenin boş, yüzey ve bilinmeyeni; yanlış duvarın paya göre silinmesi (3 boş oya
dayanır, dördüncüde silinir); uzak ışın; kör cep ve cepteki gerçek duvar; aynı duvarı farklı uzaklıkta gören karelerin tek
duvar çizmesi; yüzeyin en yakın kaç metreden görüldüğü; yer düzelince birebir aynı harita; görünüşün
sonradan değişmemesi; uzaklığın doğrudan aramayla aynı olması (kıyılı, bantlı).

## 25010

- **Performans:** yapay odada 120 kare, 5 durak (`doluluk_hiz.py`): kare işleme 25 ms, emniyetin ilk sorgusu 3 ms (en çok
  5 ms; önce 785 ms, en çok 2.003 ms), planlayıcının tek katmanlı kesiti 87 ms (önce 427 ms).
  2026-12-23'ten beri kesit bütün yükseklikleri soruyor: iki gerçek uçuşun haritasında 0,36 s (en çok 0,5 s;
  `kesit_sure.py`), drone dururken; o sırada öteki iş parçacıkları en çok 4 ms bekliyor (`kesit_donma.py`). Döngüden
  sonra kare başına ~47 ms, boş vakitte; hiçbir adım öteki iş parçacıklarını 30 ms'den uzun dondurmuyor.
- **Güvenlik:** bilinmeyen boş sayılmaz (kör cep dışında); cep gerçek gözlemi ezmez.

## Bilinen sınırlar

- Kör cepteki bir cisim hiç görülmediyse (25 bakışın hiçbirinde) boş sanılır; cep bu yüzden küçük. Örnek: kalkarken
  drone'un 0,3–0,5 m üstünde kalan ince bir avize. Kalkış yerinin üstü açık olmalı.
- Oylar eşit: yakından bir bakış, uzaktan birçok bakışı tek başına silemez; boş oyların payı gerekir.
