# Kayıp kare koruması (`kasif.h264`, `kasif.guard`)

## Ne için

Drone görüntüyü sıkıştırarak yollar. Arada bir tam resim gelir (I-kare); aradaki kareler yalnız bir öncekinden farkı
taşır (P-kare). P-kareler bir zincirdir: biri yolda kaybolursa sonrakiler yanlış temele kurulur. Çözücü bunu fark
etmez; kareleri hatasız ve işaretsiz, ama yanlış çözer. Bu bozulma sonraki I-kareye kadar, en çok ~1 s sürer
([COZUCU](COZUCU.md)).

Nested bozuk bir kareden yanlış derinlik çıkarır: haritada olmayan bir engel belirebilir ya da gerçek bir duvar
kaybolabilir. Koruma, bozuk olabilecek kareleri haritadan uzak tutar. Sahibi bu korumayı şart koştu (2026-11-26).

```mermaid
flowchart LR
    paket["Paket"] --> fis["Fiş okuyucu: frame_num"]
    fis --> kural{"Fiş bir arttı mı,<br/>boşluk kısa mı?"}
    kural -- evet --> kullan["Kare kullanılır"]
    kural -- hayır --> bekle["Sonraki I-kareye kadar<br/>kareler kullanılmaz"]
    bekle --> say["Sayılır, günlüğe yazılır"]
```

## Girdi ve çıktı

- **Girdi:** paketin baytları (H.264, Annex-B) ve köprü zamanı (ms), geliş sırasıyla.
- **Çıktı:**
  - `h264.Picture`: karenin fişi (`frame_num`), sayacın başa sardığı değer, I-kare mi, sonraki kareler ona dayanır mı.
  - `Guard.check`: kare kullanılabilir mi (evet ya da hayır).
  - `Guard.losses`: her kayıp için görüldüğü an, nedeni ve kullanılmayan kare sayısı.
  - `Guard.dropped`: kullanılmayan kare sayısı, bütün kayıplarda.

## Nasıl çalışır

### Drone'un fişi

Drone'un kodlayıcısı her kareye sırayla bir numara yazar (`frame_num`): I-karede 0'dan başlar, her karede bir artar
ve 16'da yine 0'a döner. Numara karenin kendi baytlarında, dilim başlığındadır. Köprü baytları değiştirmeden ilettiği
için PC onu doğrudan okur; DJI'dan izin ya da ek bir yazılım gerekmez.

Benzetme: kargo kolilerinin üstündeki "3/10, 4/10" yazısı. 3'ten sonra 5 gelirse 4'ün yolda kaybolduğu anlaşılır.
Fiş kaynakta, drone'da takıldığı için bütün yolu kapsar: radyo, kumanda, USB, köprü, Wi-Fi. Bizim paket numaramız
ise PC'de, gelen kolilere verilir; yolda kaybolanı göremez.

Drone'un akışı (SPS'ten okundu): High profil, 1280×720. Her kare yalnız bir öncekine dayanıyor, B-kare yok, sayaç
16'da başa sarıyor.

Fiş okuyucu her paketin tek ve tam bir kare olduğunu da denetler:
- ilk dilim karenin başından başlamalı (yarım kare yok);
- pakette ikinci bir kare olmamalı.

Drone'un kapalı tuttuğu iki SPS seçeneği (nicemleme tablosu, ayrı renk düzlemi) desteklenmiyor. Biri açık gelirse
okuyucu hata verir ve koruma kareleri kullanmaz: sayacı sessizce yanlış okumaktan iyidir.

### Kurallar

**1. Fiş bir artmazsa sonraki I-kareye kadar kareler kullanılmaz.** Örnek:

| Gelen kare | I (0) | P (1) | P (2) | (P 3: kayboldu) | P (4) | P (5) | … | I (0) |
|---|---|---|---|---|---|---|---|---|
| Kullanılır mı | evet | evet | evet | — | hayır | hayır | hayır | evet |

4 ve sonrası, gelmeyen 3'e dayanıyor; I-kare zinciri yeniden başlatır. I-kare her 29 karede bir geldiği için en çok
~1 s'lik kare kullanılmaz. Nested saniyede 1–2 kare kullanacağı için bu, en çok 1–2 karelik kayıp demek. I-karenin
kendisi kaybolursa da aynısı olur: sonraki P-karenin fişi beklenene uymaz.

**2. 0,5 s'den uzun boşluktan sonra I-kare gelmezse de aynısı yapılır.** Sayaç 16'da başa sardığı için tam 16 kare
birden kaybolursa fiş kesintisiz görünür: 3'ten sonra yine 4 gelir. Saatin akrebi gibi: 12 saat sonra aynı yeri
gösterir. İkinci ipucu zaman: 16 kare en az 16 × 33 = 533 ms sürer. Sınır bundan küçük seçildi (500 ms).
- **Yakalama oranı:** kayıtlardaki gerçek zamanlamayla 45 756 olası konum denendi. Boşluk %99,96'sında 500 ms'yi
  aşıyor; 19'unda aşmıyor (en kısa 398 ms, önceki kare de geç gelmişse).
- **Bedeli:** akış kare kaybolmadan durakladığında da tetiklenir. Kayıtlarda üç duraklama var:
  - `20261105_204347_039`'da iki kez, kaydın 842. ve 851. saniyesinde;
  - `20261202_195329_024`'te bir kez, kaydın 2. saniyesinde (yarıda kalan bir kalibrasyon denemesi; 2026-12-02'de
    bulundu).

  Üçünün izi aynı: 1,34 s'lik boşluk, tek kare, 2,4–2,5 s'lik boşluk, sonra birkaç kare topluca. Fiş üçünde de
  kesintisiz. Kayıp olsaydı 16'nın katı olması gerekirdi; üçünde birden böyle olması rastlantı olurdu (~1/4096). Yani
  kareler kaybolmamış: akış ~3,8 s durup kaldığı yerden sürmüş. İz hep aynı olduğu için arkasında bir mekanizma
  (ör. bir zaman aşımı) olmalı; nedeni bilinmiyor. Kural 39 kareyi boşa atıyor (159 845 karenin %0,02'si). Güvenli
  yönde bir bedel.

**3. Atılan kareler sayılır ve günlüğe yazılır.** Kayıp başlarken uyarı, bitince kaç kare atıldığı yazılır. Faz 6'daki
emniyet denetçisi görüntünün yaşına bakıyor (1 s'de uyarı, 3 s'de dur; [EMNIYET](EMNIYET.md)); kaybın sıklığına göre
ayrı bir uyarı yazılmadı (gerekirse 6B'nin uçuş verisiyle).

**4. Köprünün kendi fişi (sözleşme sürüm 2).** Köprü, kuyruğu dolunca kareleri bilerek atar ve sonraki I-kareyi
bekler. Bu bozulmaya yol açmaz, ama numara olmadan PC bunu radyodaki kayıptan ayıramazdı. Köprü DJI'dan aldığı her
kareye kendi sıra numarasını verir ve video başlığının eskiden boş duran 2 baytına yazar. Böylece bir kaybın nerede
olduğu görülür:
- radyoda: drone'un fişi atlar, köprünün numarası atlamaz;
- köprüde: köprünün numarası atlar.

Canlı kaynak her video bağlantısında numaraları izler; boşlukları `bridge_dropped`'a ekler ve günlüğe yazar. Köprü
attıktan sonra I-kareden devam ettiği için kareler kullanılabilir kalır. Kayıt cihazı numarayı `frames.csv`'ye yazar;
ölçüm aracı kayıtlardaki köprü kayıplarını buradan sayacak.

Aynı kural, fişi okunamayan, çözülemeyen ya da tek kare vermeyen paket için de geçerli ([KAYNAK](KAYNAK.md)): o
pakete dayanan kareler de sonraki I-kareye kadar kullanılmaz.

### Bir kayıp ne kadar bozar (ölçüm, 2026-11-26)

Her kaydın başındaki bir I-kare aralığında kare 5 bilerek düşürüldü; sonraki kareler bozulmamış hâlleriyle
karşılaştırıldı (16 kayıt):
- Ortalama fark 255 gri düzey üzerinden 0,1 ile 3,9 arasında.
- Piksellerin en çok %1,8'i 20 düzeyden fazla bozuk.

Bu kayıtlarda drone çoğunlukla yavaş hareket ediyor; hızlı harekette bozulma büyür. Yani tek bir kayıp çoğu zaman
görüntünün küçük bir bölgesini bozar. Ama hangi bölge olduğu bilinmez ve Nested oradan yanlış derinlik çıkarabilir.
Korumanın bedeli küçük olduğu için (en çok ~1 s'lik kare) bütün bu kareler kullanılmaz.

## Önemli işlevler

- **`h264.Parser.picture(payload)`:** paketteki SPS ve PPS'i öğrenir, ilk dilimin başlığından fişi okur. Dilimin
  yalnız ilk 32 baytına bakar.
- **`Guard.check(t, picture)`:** kuralları uygular. I-kare zinciri yeniden başlatır ve açık kaybı kapatır.
- **`Guard.fail(t, reason)`:** fişine bakılamayan kareyi kullanılmaz sayar ve I-kare bekler.

## Ayarlar

Yok. `GAP_MS = 500` kodda, gerekçesiyle birlikte. Ölçüm aracı (madde 8) canlı uçuşlarda boşlukları izleyecek;
gerekirse ayara taşınır.

## Hata durumları

| Durum | Davranış |
|---|---|
| Fiş atladı | Sonraki I-kareye kadar kareler kullanılmaz; kayıp kaydedilir |
| 0,5 s'den uzun boşluk, ardından P-kare | Aynı |
| Fiş okunamadı: yarım kare, iki kare, SPS/PPS gelmeden dilim, bozuk bayt | Aynı; nedeni kayda geçer |
| Akış I-kareyle başlamıyor | İlk I-kareye kadar kareler kullanılmaz |

## Testler

- **`tests/unit/test_h264.py` (13 test):** libx264'ün ürettiği akışlar.
  - Fiş I-karede 0'dan başlar, 16'da başa sarar.
  - High 4:4:4 profili.
  - B-kareler referans değil.
  - Birkaç dilimli kare tek kare sayılır; yalnız ikinci dilim gelirse "ortasından başlıyor".
  - İki kare bir pakette; SPS'ten önce gelen dilim; bozuk paketler; desteklenmeyen iki SPS seçeneği.
- **`tests/unit/test_guard.py` (11 test):** elle kurulmuş fiş dizileri.
  - Kesintisiz akış; I-kareyle başlamayan akış.
  - Fiş atlaması; kaybolan I-kare; gizli 16 karelik kayıp.
  - Geç gelen kare; I-kareden önceki boşluk; B-kare; çözülemeyen kare; günlük.
- **`tests/integration/test_protection.py` (3 test, gerçek kayıt):**
  - Drone'un kendi akışında kare 5 düşürülünce çözücü hata vermiyor ama kareler bozuk çıkıyor; koruma 6–28'i ayırıyor.
  - 16 kare düşürülünce fiş kesintisiz görünüyor; boşluk kuralı yakalıyor.
- **`tests/integration/test_recordings.py`:** her paket tek ve tam bir kare.
  - Hızlı test: her kaydın ilk 100 paketi; tek tetiklenme 2026-12-02 kaydının duraklaması.
  - `slow` testi: bütün paketler (2026-12-02'de 159 845). Fiş hiç atlamıyor; tek tetiklenmeler yukarıdaki üç
    duraklama.
- **`tests/integration/test_live.py`:** ([SAHTE_KOPRU](SAHTE_KOPRU.md))
  - sahte köprü bir kareyi "radyoda kaybeder": canlı kaynak ardından gelen üç kareyi kullanmaz; köprünün numarası
    atlamaz;
  - sahte köprünün kuyruğu taşar: köprünün numarası 4 atlar, kareler kullanılabilir kalır.

## 25010

- **Emniyet (risk tanımlama):** sessiz bozulma drone'un kendi akışında gösterildi. Koruma hata enjeksiyonuyla denendi:
  tek kare kaybı, gizli 16 karelik kayıp, bozuk paket.
- **İşlevsel uygunluk (doğruluk):** kayıtlarda hiç kayıp kare yok; her paket tek ve tam bir kare (fişle doğrulandı).
- **Güvenilirlik (hata toleransı):** bozuk ya da eksik veri haritaya girmeden ayrılıyor.

## Bilinen sınırlar

- **Artık risk:** tam 16 kare (ya da katı) kaybolur ve hemen önceki kare de geç gelmişse boşluk 0,5 s'nin altında
  kalabilir. Kayıt zamanlamasıyla olası konumların %0,04'ü. Bunun için kaybın tam 16'nın katı olması gerekir.
- Fiş yalnız referans karelerin kaybını gösterir. Referans olmayan bir kare kaybolursa görünmez ama ona hiçbir kare
  dayanmadığı için bozulma da olmaz. Drone'da her kare referans.
- H.265 akışında fiş okunmuyor. H.265 gelirse kareler kullanılmaz (Mini 3 H.264 yolluyor).
- Kural 4 gerçek köprüde yalnız kayıpsız akışla görüldü (2026-11-27, masada: sıra boşluğu 0). Köprünün kare attığı
  bir durum henüz yalnız sahte köprüyle denendi.
- Kaybolmayıp bozuk gelen kare (bit hatası) bu korumanın dışında. Radyo ve TCP kendi denetim toplamlarıyla bu tür
  hataları ayıklıyor.
