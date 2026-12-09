# Faz 4b raporu: boş ve bilinmeyen alan, sarı işaret

- **Tarih:** 2026-12-09
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (bu raporun commit'i: git log)

## Ne yapıldı

4a'nın haritası yalnız yüzeyleri biliyordu. 4b, her küpe üç durumdan birini verdi: **bilinmiyor** (hiç görülmedi),
**boş** (kameranın ışını içinden geçti), **dolu** (yüzeyin dibi ya da arkası). Benzetme: el feneriyle karanlık bir
odaya bakmak; ışığın değdiği yere kadar boş, değdiği yer duvar, ışığın hiç gitmediği yer bilinmiyor. Uçuş için
bilinmeyen boş sayılmaz. Ayrıca yalnız zayıf karelerin gördüğü yüzey sarı işaretlenir: drone orayı yeniden çekmeli
(karar 0011).

```mermaid
flowchart LR
    kare["Kare: derinlik + yer"] --> yuzey["Yüzeyin blokları (4a)"]
    kare --> isin["Işın boyunca bloklar (4b)"]
    yuzey --> tsdf["TSDF: her küpe oy"]
    isin --> tsdf
    tsdf --> durum["Durum: bilinmiyor / boş / dolu"]
    zayif["Zayıf kareler"] --> sari["Sarı alan: yalnız onların gördüğü yüzey"]
```

İndirme yapılmadı (sahibinin talimatı: mobil veri); boşun gerçeği TUM ve ICL-NUIM'in gerçek derinliğinden ve EuRoC'un
lazer taramasından kuruldu.

## Bileşenler ve önemli işlevler

[HARITA](../bilesenler/HARITA.md), "Boş ve bilinmeyen alan (4b)":

- `Map.integrate`: yüzeyin bloklarına ek olarak her 8 pikselden bir ışın boyunca 32 cm'de bir noktanın blokları açılır;
  Open3D'nin işlemesi o küplere "yüzeyin önünde" oyu verir.
- `Map.state(points)`: bilinmiyor (oysuz), boş (TSDF > 0,99: yüzeyden en az kesme payı önde), dolu (geri kalan; yüzeyin
  önündeki 16 cm'lik bant dahil, temkinli).
- `Map.weak_points()`: sarı alan; kayıttan harita aracı `_sari.ply` yazar.
- `mapping.compare_space`, `datasets.truth_map`: gerçeğe göre ölçü.

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | temiz |
| Biçim (`ruff format --check`) | temiz (143 dosya) |
| Tip (`mypy --strict`) | temiz (35 kaynak dosya) |
| Testler (birim / entegrasyon / sistem) | 433 testin 432'si geçti |
| Kapsam | %98,37 (`kasif.mapping` %99) |

Kalan tek test ortama bağlı yeniden başlama süresi (`test_process_restarts_after_a_crash`, eşik ≤ 10 s): 11,0 s
(kurulum 8,8 s). 4a'dakinin aynısı: Faz 4'ün kodu motor sürecinin yoluna dokunmuyor; kabulü sahibinin kararı
([FAZ4A](FAZ4A.md), "Kapı sonuçları"). Günlük `data\araclar\harita_20261209\kapi_tam.log`.

## Ölçümler (25010)

İşlevsel doğruluk (güvenlik açısından); dizilerin ortancası, harita gerçeğe katı oturtularak (yanlış boş ölçekli
oturtmayla da):

| Veri seti | Yanlış boş | Boşun kesinliği | Boşun tamlığı | Bilinmeyen |
|---|---|---|---|---|
| TUM (14 dizi) | %5,2 | %94 | %65 | %15 |
| ICL-NUIM (4) | %4,2 | %97 | %70 | %11 |
| EuRoC (6) | %6,1 | %94 | %50 | %7 |

- **Harita temkinli:** boş dediğinin %94–97'si gerçekten boş.
- **Yanlış boş** (gerçekte dolu küpün haritada boş görünmesi) %4–6: çoğu duvarın dibinde, haritanın ~10 cm'lik hatasından.
  Bu yüzden uçuş "boş mu" diye değil "en yakın engel en az r uzakta mı" diye sorar (4c).
- **Zor durumlar:** yürüyen insanlar (fr3_walking_xyz: %12), zincirin ölçeğinin çöktüğü fr1_floor (%59).

## Plandan sapmalar

- TartanAir V2 indirilmedi (mobil veri; sahibinin sınırı 130–200 MB); boşun gerçeği diskteki gerçek derinliklerden.
- Sarı alan, Open3D'nin işlemesi özel özellik desteklemediği için ayrı bir haritayla, sorulunca hesaplanıyor.

## Bilinen sınırlar ve açık konular

- Boşluk yalnız ölçülmüş yüzeye kadar: derinliği 6 m'den uzak ya da geçersiz pikselin ışını boşluk vermez (temkinli).
- Hareket eden şeyler (insan) haritada iz bırakır: TSDF bir kez dolu oyu alan küpü ancak çok sayıda boş oyla temizler.
- Sarı alanın gerçek uçuşta sınanması: zayıf kare yalnız seçici 2 s iyi kare bulamayınca çıkıyor. 31 Ekim oda uçuşunda
  iki kipte de hiç çıkmadı (canlı kipte 112 kare hızlı dönüş yüzünden reddedildi, ama yerine 2 s içinde iyisi geldi):
  işaret yalnız birim testlerle sınandı.

## Sonraki adım

4c: engel mesafesi ve güvenlik sorgusu.
