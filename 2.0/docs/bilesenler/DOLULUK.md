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
- **Çıktı (`View`):** `state` (bilinmiyor, boş, dolu), `clearance` (en yakın engele uzaklık, m; 1 m'nin ötesi sonsuz),
  `obstacles` (dolu kutuların merkezleri).

## Nasıl çalışır

1. **Oy** (`_vote`): karenin görüş alanındaki 8 cm'lik kutuların merkezi kameraya izdüşürülür, pikselinin derinliğiyle
   karşılaştırılır. Yüzeyin 16 cm önünden 16 cm arkasına kadar "yüzey", daha önde "boş" oyu; arkası görülmez, oy yok.
   6 m'den uzak yüzey çizilmez ama ona giden ışın 4 m'ye kadar "boş" oyu verir (sahibinin onayı, 2026-12-14, soru 9).
2. **Karar** (`_kinds`): yüzey oylarının payı %20'yi geçerse dolu; oyu varsa boş; yoksa bilinmiyor. Böylece uzaktan yanlış
   dolu çizilen yer yakından boş görüldükçe silinir (sahibinin kararı, 2026-12-18: kanepenin arkası). Eskiden 10 oydan
   biri "dolu" derse kutu dolu kalıyordu.
3. **Kör cep** (`_pocket`): kamera kendi bulunduğu yeri göremez. Drone orada asılı durduğuna göre orası boştur: karenin
   yatayda 0,5 m, dikeyde 0,3 m çevresindeki oysuz kutular boş sayılır. Oy varsa cebin sözü geçmez.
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

Tehlikeli hata daha pahalı olduğu için 0,3 değil 0,2 seçildi. İlk gerçek uçuşun haritalarında ikisi de drone'un geçtiği
yerde sahte engel bırakmıyor.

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

Uzak oyu az sayan ağırlıklar (1/z, 1/z²) denendi, yarar sağlamadı. Pay bir başlangıç değeri; sahibinin onayını bekliyor.

## Önemli işlevler

- `Occupancy.add`, `move`, `tidy`, `view`: yalnız harita iş parçacığı çağırır.
- `View.state`, `View.clearance`, `View.obstacles`: her iş parçacığından.
- `clearance(points, shore, band)`: `shore` bilinen bölgenin kıyısını da engel sayar; `band` kıyıyı yalnız noktanın
  yüksekliğinin ±band'ında arar (emniyetin yol denetimi).

## Ayarlar

| Ad | Değer | Neden |
|---|---|---|
| `CELL_M`, `BLOCK` | 8 cm, 16 kutu | Emniyetin eşiklerine (25 ve 50 cm) yeterince ince; blok yalnız görülen yerde açılır |
| `OCCUPIED_SHARE` | 0,2 | Yukarıdaki tablo |
| `OPEN_M` | 4 m | Uzak yüzeye giden ışının boş oyu |
| `POCKET_M`, `POCKET_UP_M` | 0,5 m, 0,3 m | Kör cep: 0,5 m'ye kadar kameranın ±20,5°'lik dikey görüşü ±19 cm'lik iniş çıkışı kaplamıyor |
| `REACH_M` | 1 m | Uzaklık buraya kadar aranır |

## Hata durumları

Geçersiz derinlik (0, nan) oy vermez. Haritada hiç kare yoksa her yer bilinmiyor.

## Testler

`tests/unit/test_occupancy.py`: bir karenin boş, yüzey ve bilinmeyeni; yanlış duvarın paya göre silinmesi (3 boş oya
dayanır, dördüncüde silinir); uzak ışın; kör cep ve cepteki gerçek duvar; yer düzelince birebir aynı harita; görünüşün
sonradan değişmemesi; uzaklığın doğrudan aramayla aynı olması (kıyılı, bantlı).

## 25010

- **Performans:** yapay odada 120 kare, 5 durak (`doluluk_hiz.py`): kare işleme 25 ms, emniyetin ilk sorgusu 3 ms (en çok
  5 ms; önce 785 ms, en çok 2.003 ms), planlayıcının kesiti 87 ms (önce 427 ms). Döngüden sonra kare başına ~47 ms, boş
  vakitte; hiçbir adım öteki iş parçacıklarını 30 ms'den uzun dondurmuyor.
- **Güvenlik:** bilinmeyen boş sayılmaz (kör cep dışında); cep gerçek gözlemi ezmez.

## Bilinen sınırlar

- Kör cepteki bir cisim hiç görülmediyse (25 bakışın hiçbirinde) boş sanılır; cep bu yüzden küçük.
- Oylar eşit: yakından bir bakış, uzaktan birçok bakışı tek başına silemez; boş oyların payı gerekir.
