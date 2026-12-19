# Ölçek grafiği (`kasif.scale_graph`)

## Ne için

Nested aynı duvarı her karede biraz farklı uzaklıkta görür: bir karede 3,0 m, ötekinde 3,2 m. Fark ortanca %3–7, kötü
çiftte %15. Haritada bu, tek duvarın birkaç kopyası demektir; kameraya yakın kopyalar havada duran sahte engel olur.
Drone geçebileceği yeri kapalı sanır. Sahibinin sorusu (2026-12-19): "boş yer sahte engel yüzünden kapalı olma oranını
daha ne kadar düşürebiliriz?" Ölçünce asıl nedenin bu olduğu çıktı.

Benzetme: aynı odayı birkaç kişi ölçüyor, ama herkesin şerit metresi biraz farklı. Ortak ölçtükleri duvarlara bakıp
metreleri birbirine ayarlarsın; sonra herkesin çizimi üst üste oturur.

```mermaid
flowchart LR
    kare["Yeni kare: derinlik, kamera, yer"] --> cift["Aynı yöne bakmış eski karelerle karşılaştır"]
    cift -- "aynı yüzey: 3,0 m / 3,2 m" --> coz["Bütün çiftlere uyan çarpanlar"]
    tof["Her karenin kendi ölçeği (ToF)"] -- "topluca kayma" --> coz
    coz -- "kare başına tek çarpan" --> oy["Uçuş haritasının oyları"]
    coz --> yuzey["Yüzey haritası (ağ)"]
```

## Girdi ve çıktı

- **Girdi:** anahtar karenin derinliği (m), kamerası, yeri; döngü kapanınca karelerin yeni yerleri.
- **Çıktı:** kare başına bir çarpan (ör. 1,04). O karenin bütün derinliği bununla çarpılır. Yeri değişmez.

## Nasıl çalışır

1. **Karşılaştırma** (`_compare`, `_ratio`): yeni kare, aynı yöne (60° içinde) ve yakından (4 m içinde) bakmış eski
   karelerle karşılaştırılır: son 6 kare ve bakışı en benzer 10 kare. Birinin noktaları ötekinin görüntüsüne
   izdüşürülür; "sen bu noktayı kaç metrede gördün?" diye sorulur. Oranların ortancası alınır. İki yön de yapılıp
   ortalanır, çünkü öndeki cisim arkadakini örttüğünde tek yön hep aynı yana sapar.
2. **Çözüm** (`factors`): bütün çiftler birlikte çözülür (en küçük kareler). Birkaç çiftin yanlış oranı sonucu
   bozmasın diye çözümden ayrılan çiftin sözü azaltılır, beş tur yinelenir.
3. **Kendi ölçeğine bağ** (`HOLD`): yalnız oranlara bakılsaydı bütün harita birlikte büyüyüp küçülebilirdi. Her kare,
   ToF'un verdiği ölçeğine ([OLCEK](OLCEK.md)) bağlı kalır; grafik yalnız kareler arasındaki farkı giderir.
4. **Yuvarlama:** çarpan %1'lik basamaklara yuvarlanır. Yoksa her yeni kare eskilerin çarpanını binde bir oynatır,
   harita durmadan baştan çizilirdi.
5. **Yer düzelince** (`move`, `match`): döngü kapanınca karelerin yeri değişir, oranlar da. Yeniden karşılaştırma boş
   vakitte, kare kare yapılır.

**Poz grafiğinden farkı:** poz grafiği ([POZ_GRAFIGI](POZ_GRAFIGI.md)) karelerin *yerini* düzeltir, bu *derinliğin
ölçeğini*. İkisi ayrı sorular: kamera doğru yerdeyken de derinliği %5 uzun olabilir.

## Ne kazandırdı

Gerçek değeri bilinen 9 dizi (ICL 4, TUM 3, EuRoC 2); payın ve öndeki ince bandın etkisi
[DOLULUK](DOLULUK.md), "Sahte engeli azaltmak" bölümünde.

| | Önce | Sonra |
|---|---|---|
| Aynı yüzeyin iki karedeki uzaklık farkı (ortanca) | %3–7 | %1'in altı |
| Boş yer sahte engelle kapalı (pay %20) | %32,3 | %26,1 |
| Cismin 25 cm yakınında dolu kutu yok | %0,05 | %0,02 |

## Önemli işlevler

- `ScaleGraph.add`, `move`, `match`, `factors`: yalnız `kasif.occupancy` çağırır; yüzey haritası
  ([ALT_HARITA](ALT_HARITA.md)) çarpanı ondan okur. Böylece uçuş haritasıyla ağ aynı duvarı aynı yere çizer.

## Ayarlar

| Ad | Değer | Neden |
|---|---|---|
| `NEAR_M`, `FAR_M` | 0,3–5 m | Çok yakın bulanık, uzak kaba |
| `STEP` | 3 piksel | Kare başına ~950 nokta; karşılaştırma ~3 ms |
| `APART_M`, `FACING` | 4 m, 60° | Bundan ayrı iki bakış aynı yüzeyi pek görmez |
| `RECENT`, `SIMILAR` | 6, 10 | Yakın geçmiş ve aynı yere dönüş |
| `SHARED` | %20 | Ortak yüzey bundan azsa çift sayılmaz |
| `HOLD` | 1 | 0,3 de denendi: benzer sonuç, ama ölçek ToF'tan daha çok uzaklaşabiliyor |
| `STEP_LOG` | %1 | Yukarıda, 4. adım |

## Hata durumları

Ortak yüzey yoksa çift kurulmaz; hiç çifti olmayan karenin çarpanı 1'dir (bugüne kadarki davranış). Aykırı çift tek
başına sonucu bozamaz.

## Testler

`tests/unit/test_scale_graph.py`: bilerek %5 bozulan karelerin çarpanlarının geri bulunması; aykırı çiftin az
sayılması; ortak yüzey yokken çarpanın 1 kalması; yer değişince yeniden karşılaştırma. `test_occupancy.py`: aynı duvarı
%10 farklı uzaklıkta gören iki karenin tek duvar çizmesi.

## 25010

- **İşlevsel doğruluk:** yukarıdaki tablo.
- **Performans:** kare başına karşılaştırma ve çözüm, oylarla birlikte 11–36 ms (uçuş haritasının tamamı).

## Bilinen sınırlar

- Kare başına tek çarpan: derinliğin karenin içinde bükülmesini (kenarı uzak, ortası yakın) düzeltmez.
- Karelerin yeri yanlışsa oran da yanlıştır; döngü kapanıp yerler düzelince düzelir.
- ToF'suz iki ICL dizisinde ağın tamlığı biraz düştü; uçuşta ToF var.
