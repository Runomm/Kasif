# Faz 4c raporu: engel mesafesi ve güvenlik sorgusu

- **Tarih:** 2026-12-09
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (bu raporun commit'i: git log)

## Ne yapıldı

Uçuşun sorusu "burası boş mu" değil, "çevremde ne kadar boşluk var" sorusudur. 4c, boş bir noktanın en yakın engele
uzaklığını verir (karar 0005'in ESDF'i) ve bunun üstüne güvenlik sorgusunu kurar: nokta boş ve en yakın engel en az r
uzakta mı. Benzetme: sıcaklık haritası; duvara yaklaştıkça sayı küçülür.

```mermaid
flowchart LR
    durum["Küp durumu (4b)"] --> engel["Engel: dolu küp + bilinen bölgenin kıyısı"]
    engel --> uzaklik["En yakın engele uzaklık (KD-ağacı)"]
    uzaklik --> sorgu["Güvenlik sorgusu: boş mu, uzaklık ≥ r mi"]
```

**Kıyı:** bilinmeyene komşu boş küp. Arkası görülmedi, orada engel olabilir: güvenlik için engel sayılır.

## Bileşenler ve önemli işlevler

[HARITA](../bilesenler/HARITA.md), "Engel mesafesi ve güvenlik sorgusu (4c)":

- `Map.obstacles(shore)`: engellerin küp merkezleri; kıyı isteğe bağlı.
- `Map.clearance(points, shore)`: en yakın engele uzaklık; dolu ve bilinmeyen noktada 0.
- `Map.safe(position, radius)`: güvenlik sorgusu.
- `mapping.compare_clearance`: gerçeğe göre ölçü (yalnız dolu küpler engel: kıyı iki haritanın gördüğü alanın farkını
  ölçerdi).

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

İşlevsel doğruluk ve güvenlik; dizilerin ortancası, harita gerçeğe ölçekli oturtularak:

| Veri seti | Engel mesafesi hatası | Yanlış güven 30 / 50 cm | Güvenli boşluğun tamlığı 30 / 50 cm |
|---|---|---|---|
| TUM (14 dizi) | 10,8 cm | %1 / %1 | %45 |
| ICL-NUIM (4) | 11,6 cm | %0 / %0 | %65 |
| EuRoC (6) | 38,5 cm | %0 / %1 | %37 |

- **Yanlış güven:** harita "en yakın engel en az r" derken gerçekte engel r − 10 cm'den yakın olan noktaların payı.
  Drone'u tehlikeye atacak hata bu; 30 ve 50 cm'de %0–1.
- **Güvenli boşluğun tamlığı:** gerçekte en az r uzak noktaların haritada da öyle görünen payı. %37–65: harita
  temkinli, güvenli boşluğun bir kısmını göremiyor (uçuşta yol daha dar görünür, güvenlik bozulmaz).
- **Engel mesafesi hatası:** TUM ve ICL-NUIM'de ~11 cm (haritanın hatası); EuRoC'ta 38 cm (zincirin kayması).
- **Zor durumlar:** yürüyen insanlar (fr3_walking_xyz: yanlış güven %11–20), fr1_floor (%9).
- **Süre** (ICL-NUIM oda haritası, 4 cm): engellerin arama ağacı harita değişince ilk sorguda kurulur (~0,75 s); sonraki
  güvenlik sorgusu 0,1 ms, 20 000 noktalık uzaklık sorgusu 0,25 s. İlk ölçümde ağaç her sorguda yeniden kuruluyordu
  (sorgu başına 0,7 s); önbelleğe alındı.

## Plandan sapmalar

- Önceden hesaplanmış bir ESDF ızgarası (Voxblox gibi) yerine sorgu anında hesap: bugünkü ihtiyaç (ölçüm, güvenlik
  sorgusu) için yeterli ve basit. Canlıda sürekli güncellenen ızgara gerekirse Faz 6'da, uçuşun hızına göre.

## Bilinen sınırlar ve açık konular

- Güvenlik sorgusu haritanın hatası kadar pay ister: drone'un kendi yarıçapına (Mini 3'te pervaneleriyle ~20 cm) ek
  en az 30 cm (ölçüme göre), yani sorguda ~50 cm; kayma büyüdükçe (EuRoC) pay da büyümeli.
  Döngü kapama (Faz 5) kaymayı küçültünce pay küçülebilir.
- Hareket eden şeyler: haritada kalan iz yanlış güven doğurabilir (insanlı ortamda uçuşta dikkat).

## Sahibin kararları (Faz 4)

Sahibi kararlarını Faz 4'ün sonunda birlikte verdi (2026-12-09/10; DURUM, "Sahibin kararları"):

- **ToF'la ölçek:** açık (dik zemin, benzer bakış). D uçuşundan çıkan kural eklendi: bir bakışta henüz 3 ölçüm yokken
  gelen ölçüm öbür bakışların ölçeğinden %35'ten çok ayrılırsa alınmaz (D'de ölçek 1,58 → 1,10; OLCEK).
- **Yükseklik çapası:** tek zeminli hâli Faz 5'te poz grafiğinde (her parçaya ayrı zemin, parçalar arasında 7–11 cm
  basamak açıyordu); şimdilik kapalı.
- **Yön çapası** (DJI'ın pusulası): Faz 5'te döngü kapamayla birlikte denenecek (sahibinin isteği).
- **6 karelik arka plan katmanı ve yatay hata:** döngü kapamadan sonra yeniden değerlendirilecek.
- **Yeniden başlama testi:** ~1 s aşım kabul (ortama bağlı; 10,1–11,0 s).
- **Güvenlik payı:** drone'un yarıçapı (~20 cm) artı en az 30 cm, yani sorguda ~50 cm; döngü kapamadan sonra yeniden.
- **Haritanın başlangıç değerleri:** onaylandı (küp 4 cm, en uzak derinlik 6 m, en az 1 kare).
- **Köprü karesi:** kayıttan kipte kalıcı: hızlı dönüş karesi zinciri bağlar, haritaya çizilmez; şüpheli ya da
  bağlanamazsa hiç alınmamış sayılır (ZINCIR). Canlıda karar Faz 6'da.
- **İnsan tespiti** (sahibinin fikri): son rötuşta.
- **`main`'e birleştirme:** ilk hesaptaki model yapacak.

## Göz denetimi ve rapordan sonraki ölçümler

- **Göz denetimi (31 Ekim oda uçuşu):** bir duvar ve önündeki kanepe iki kez çizilmiş; zincir iki parçaydı ve birleşme
  yerinde kayma var. Asıl neden uçuş boyunca biriken dönme kayması: zincir hiç kopmasa da (köprü kareleriyle) uçuşun
  iki yarısı 4,2° ve 16 cm ayrı. ICP ile çakıştırınca kopyalar arası ~7 cm'ye iniyor (döngü kapamanın kaba
  önizlemesi). Kayıttan kipin sınırları daha da gevşetilmez.
- **Yükseklik çapası açık ve kapalı:** parça içinde zemin ToF'un düzeyine oturuyor (çapasız ~10 cm aşağıda), ama
  parçalar arasında 7–11 cm basamak açılıyor; zinciri ve yatay doğruluğu değiştirmiyor.
- **Köprü kareleri:** 353. saniyedeki kopmayı kaldırdı; havuz kuralıyla (şüpheli köprü karesi atlanır) 31 Ekim
  kopmadan geçti. 70°'lik sıçrama sınırı yardım etmedi.
- **Zemin:** yatay yüzeylerin orta yarısı ~20 cm'lik bantta; çapa bunu değiştirmiyor. Düzeltme: 31 Ekim'de yerde bilerek
  bırakılmış eşyalar var (sahibinin bilgisi, 2026-12-10); bandın çoğu gerçek cisimler, hata değil. Bu kayıtta zeminin
  düzlüğü ölçü olarak kullanılmaz.
- Betikler ve sonuçlar depo dışında: `data\araclar\goz_20261209\`, `olcek_20261209\`, `kopru_20261210\`.

## Sonraki faz

Faz 4 bitti (4a, 4b, 4c). Sırada Faz 5: alt haritalar ve döngü kapama (karar 0012, yol A).
