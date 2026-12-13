# Alt haritalar (`kasif.submaps`, Faz 5a)

## Ne için

Döngü kapama (Faz 5b) karelerin yerini sonradan düzeltir. Tek parça haritada (Faz 4, [HARITA](HARITA.md)) bu
düzeltme haritaya ancak bütün karelerin baştan işlenmesiyle girer. Alt haritalı harita bunu ucuzlatır: harita
parçalardan oluşur, döngü kapanınca parçalar yalnız kaydırılır (karar 0005; benzer yaklaşım: Voxgraph, ETH Zürich,
2020).

```mermaid
flowchart LR
    Z["Zincir: anahtar kare"] --> G["Poz grafiği: karenin dünyadaki yeri"]
    G --> A["Açık alt harita: kare tabana göre işlenir"]
    D["Döngü kapandı"] --> K["Her alt harita, üye karelerinin yeni yerlerine katı olarak oturtulur"]
    A --> S["Sorgu: durum, engel, uzaklık (bütün parçalardan)"]
    K --> S
```

## Girdi ve çıktı

- **Girdi:** zincirin yerleştirdiği kare (`Placement`: derinlik, kamera bilgisi, parça numarası, hüküm) ve karelerin
  dünyadaki güncel pozu (`poses`: kimlik → 4 × 4, kameradan dünyaya; poz grafiğinden, [DONGU](DONGU.md)).
- **Çıktı:** tek parça haritanın sorguları, aynı birimlerle (metre): `state` (bilinmiyor, boş, dolu), `obstacles`,
  `clearance`, `safe`; ağ (`mesh`), yüzey noktaları (`points`), sarı alan (`weak_points`).

## Nasıl çalışır

Benzetme: yapboz. Her parça birkaç anahtar karenin gördüğü yerin TSDF'idir (`Map`) ve dünyada bir "taban" pozu vardır.

1. **Kare işleme.** Kare, açık parçaya tabanına göre işlenir (kameradan parçaya poz = taban⁻¹ · karenin dünyadaki
   pozu). Şüpheli ve atlanan kare çizilmez; yeri bilinmeyen (poz grafiğinde ilk kareye bağlı olmayan) kare girmez.
   Parçanın ilk karesinin derinliği çapa olduğu ilk pencereden alınır (tek parça haritadaki gibi).
2. **Yeni parça** üç durumda açılır: açık parça `SUBMAP_KEYS` kareyi doldurdu; zincir yeni bir parça başlattı (yeri
   telemetriyle bağlı, kaba); döngü kapandı (düzeltmeden önceki ve sonraki kareler aynı parçaya karışmasın).
3. **Kaydırma** (`move`). Döngü kapanınca karelerin yerleri değişir. Her parçanın yeni tabanı, üye karelerinin yeni
   pozlarına en iyi oturan katı dönüşümle bulunur (`rigid_fit`: yön ve yer birlikte; tek kareye değil bütün üyelere
   göre). Parçanın içi bozulmaz. Büyük bir kaymanın düzeltmesi parçanın boyunca değişebilir (parça katı kalamaz): bir
   üye katı tahminden 3 cm ya da 1°'den çok ayrılıyorsa parça, saklanan karelerinden yeni yerleriyle yeniden işlenir
   (parça başına ~0,5 s). EuRoC V2_03'te katı kaydırmayla yol 102 cm'den 31 cm'ye düzelirken harita bozuluyordu
   (doğruluğun ortancası 25 cm'den 70 cm'ye; 2026-12-10). Yeniden kurma tembel: parça "eskidi" diye işaretlenir,
   üyelerinin yeni yerleri saklanır; parça ilk sorguda (durum, engel, ağ) bir kez kurulur. Her döngüde hemen kurmak,
   sık döngülü EuRoC dizisini iki kattan çok yavaşlatıyordu.
4. **Sorgular** bütün parçalardan:
   - durum: nokta her parçanın koordinatına çevrilip sorulur. Biri dolu derse dolu; değilse biri boş derse boş; yoksa
     bilinmiyor. Temkinli kural: biraz kaymış bir parçanın duvarı engel kalır.
   - engel: parçaların dolu küpleri ve bilinen bölgenin kıyısı. Kıyı birleşik durumda aranır: bir parçanın kıyısı
     öbür parçanın gördüğü yerdeyse engel değildir (yoksa her parçanın sınırı sahte bir duvar olurdu).
   - uzaklık ve güvenlik sorgusu tek parça haritadaki gibi (boş olmayan noktada 0, engel yoksa sonsuz), ama
     önbellekli (Faz 6, aşağıda).
6. **Sorguların önbelleği** (Faz 6, 2026-12-12). Emniyet bekçisi uzaklığı saniyede 10 kez sorar; harita her anahtar
   karede değişir. Önbelleksiz hâlde her değişimden sonraki ilk sorgu engellerin arama ağacını baştan kuruyordu: her
   parçanın kıyı adaylarını yeniden çıkarıp hepsini bütün parçalara soruyordu (parça sayısının karesi). Yapay odada
   26 parçada 4,6 s; bu sırada istasyonun kilidi tutulduğu için harita da bekliyordu. Şimdi:
   - her parçanın bir sürümü var (kare işlenince, yeniden kurulunca artar); parçaların yeri değişince (döngü,
     yeniden kurma) bir dönem sayacı artar;
   - kıyı adayları parçanın haritasında önbellekte (`Map.edges`); kapalı parçalarınki hiç değişmez;
   - kıyı artımlı (`_Shore`): bilgi yalnız artar (işleme küpün ağırlığını düşürmez), bu yüzden öbür bir parça
     değişince yalnız kalan çiftler o parçaya sorulur; dönem değişince baştan;
   - dolu küplerin arama ağacı parça başına, parçanın kendi koordinatında (parça kaydırılınca yeniden kurulmaz; sorgu
     noktası parçanın koordinatına çevrilir); kıyınınki bütün harita için.
   Sonuç önbelleksiz hesapla aynı küme ve aynı uzaklık (test). Her kareden sonra sorulunca (bekçinin yaptığı) sorgu
   0,2–0,8 s ve parça sayısıyla büyümüyor; sürenin çoğu açık parçanın kıyı adayları. Benzetme: her gün bütün
   kütüphaneyi yeniden saymak yerine yalnız o gün gelen kitapları rafa eklemek.
5. **Birleşik harita** (`fused`): ağ, yüzey noktaları ve sarı alan için bütün kareler güncel yerleriyle tek bir
   TSDF'e yeniden işlenir. Kareler bunun için saklanır (derinlik 16 bit, renk derinliğin boyunda). Sonuç, harita
   değişene kadar önbellekte. Ağ ve sarı alan uçuşta gerekmez; uçuşun sorguları (durum, uzaklık) parçalardan gelir.

Seçilmeyenler:
- **Parçaları birleştirip tek TSDF'te tutmak:** döngü kapandıkça baştan işlemek gerekir (31 Ekim'de 108 kare × ~50 ms;
  uzun uçuşta saniyeler, her döngüde).
- **Parça başına poz grafiği düğümü** (Voxgraph): grafiğin düğümü anahtar kare (Map2SLAM gibi); parça, üyelerine
  katı uydurulur. Böylece döngünün düzeltmesi kare kare dağılır.

## Önemli işlevler

- `Atlas.add(placement, poses, image, weak, draw)`: kareyi açık parçaya işler; gerekiyorsa yeni parça açar.
- `Atlas.move(poses)`: döngüden sonra parçaları kaydırır (gerekirse yeniden kurar: `Atlas.rebuilt` sayar), açık
  parçayı kapatır.
- `Atlas.state`, `obstacles`, `clearance`, `safe`: bütün parçalardan sorgu (yukarıda, 4).
- `Atlas.fused()`: birleşik harita; `mesh`, `points`, `weak_points` onu kullanır.
- `rigid_fit(old, new)`: pozları en iyi taşıyan katı dönüşüm. Yön, yönlerin ve (1 m ile tartılmış) yerlerin çapraz
  toplamına en yakın dönme; tek kare ya da yerinde dönen kareler için de belirli.
- `Map.edges()` ([HARITA](HARITA.md)): kıyının adayları (bilinmeyen komşusu olan boş küpler); alt haritalı harita
  komşunun öbür parçalardaki durumuna bakar.

## Ayarlar

| Sabit | Değer | Etkisi |
|---|---|---|
| `SUBMAP_KEYS` | 10 | Parça başına en çok kare. Küçük: döngünün düzeltmesi ince dağılır, parça sayısı artar (sorgu yavaşlar). |
| `SPAN_M` | 1 m | Katı uydurmada yerin yönle tartılması. |
| `RIGID_M`, `RIGID_DEG` | 3 cm, 1° | Katı uydurmadan sonra üyenin yeni yerinden en çok farkı; aşılırsa parça yeniden kurulur. |
| `SUBMAP_BLOCKS` | 1 000 | Parçanın başlangıçta ayırdığı blok yeri (~10 MB; gerekince büyür). Tek parça haritanınki (20 000) her parçaya ayrılınca EuRoC'ta bellek 15 GB'ı aştı. |
| TSDF ayarları | `kasif.mapping`'deki gibi | Küp 4 cm, kesme payı 4 küp, en uzak derinlik 6 m. |

## Hata durumları

- Yeri bilinmeyen kare (poz grafiğinde ilk kareye bağlı değil) girmez; döngü onu sonradan bağlasa da girmez
  ("Bilinen sınırlar").
- Boş harita: engel yok, bütün noktalar bilinmiyor (tek parça haritadaki gibi).

## Testler

`tests/unit/test_submaps.py` (sahte motor: kutu oda, kusursuz derinlik):
- parça `keys` kareyle dolar; zincirin yeni parçası yeni alt harita açar;
- döngü kapamasız alt haritalı harita tek parça haritanın sonucunu verir: yüzey duvarlarda, durum aynı, engel
  mesafesi küpün kenarı kadar farkla, yanlış boş < %1;
- kıyı birleşik haritada aranır (parçaların sınırı sahte engel olmaz);
- kaydırma katı: kareler bilinen bir dönüşümle taşınınca yüzey yeni yerinde, açık parça kapanır;
- düzeltme katı değilse (karelerin yarısı 10 cm kaymış) parça eskir ve ilk sorguda bir kez yeniden kurulur (araya
  giren ikinci düzeltmenin yerleriyle), her üye tam yeni yerinde; katı düzeltmede yeniden kurulmaz;
- `rigid_fit` bilinen dönüşümü bulur (çok kare, tek kare, yerinde dönen kareler);
- durum temkinli: bir parça boş, öbürü dolu diyorsa dolu;
- şüpheli, atlanan ve yeri bilinmeyen kare çizilmez; köprü karesi bekleyen ilk kareyi getirir;
- önbellekli sorgular (Faz 6): her karede, katı kaydırmadan ve parçaların yeniden kurulmasından sonra engeller
  önbelleksiz hesapla aynı küme, uzaklık bütün engellerin tek ağacıyla aynı.

Veri setlerinde kabul ([VERI_TESTI](VERI_TESTI.md), `--dongu --harita`): döngüsüz alt haritalı harita, tek parça
haritanın ölçülerini verir (FAZ5A).

## 25010

- **İşlevsel uygunluk (doğruluk):** haritanın gerçeğe uzaklığı ve boş alanın doğruluğu tek parça haritayla aynı
  (FAZ5A); döngüden sonra düzeliyor (FAZ5B).
- **Performans verimliliği:** döngü kapanınca harita baştan işlenmez; parçalar yalnız taşınır. Emniyetin uzaklık
  sorgusu (yapay oda, her kareden sonra sorularak): 0,2–0,8 s, parça sayısıyla büyümüyor (önbelleksiz: 1 parçada
  0,4 s, 26 parçada 4,6 s). Durum sorgusu 26 parçada ~1 ms.
- **Bakım yapılabilirlik:** tek parça harita (`Map`) değişmedi; alt haritalı harita onun üstüne kurulu.

## Bilinen sınırlar

- Parça katı taşınır; düzeltme parçanın içinde 3 cm ya da 1°'den çok değişiyorsa yeniden kurulur. Yeniden kurma
  canlıda her döngüde birçok parçayı işleyebilir (V2_03 gibi büyük kaymada). Faz 6'da ayrı iş parçacığına alınmadı:
  yeniden kurma ilk sorguda yapılır (canlıda bekçinin sorgusunda, istasyonun kilidi altında); 31 Ekim'de döngü adımı
  en çok ~2 s. Büyük kaymalı uçuşta uzayabilir (6B'de izlenecek).
- Poz grafiğine bağlanmamış parçanın (köprüsüz zincir parçası) kareleri haritaya girmez; döngü onu sonradan bağlasa da
  girmez (kareler saklanmıyor). Telemetri köprüsü hemen her zaman var; Faz 6'da da gerek görülmedi.
- Birleşik harita (ağ, sarı alan) bütün kareleri yeniden işler: 300 karede ~15 s. Uçuşta gerekmiyor (arayüzün
  üstten haritası parçaların dolu küplerinden çizilir); artımlı hâli Faz 6'da da gerekmedi.
- **Bellek parça sayısıyla doğrusal büyür:** her parça gördüğü yerin TSDF küplerini ayrı tutar; aynı odayı gören her
  yeni parça yeni küp ayırır. Uzun oynatmada (31 Ekim × 10 tur, 1010 anahtar kare) istasyonun belleği anahtar kare
  başına ~10 MB büyüdü, en çok 10,4 GB (FAZ6A). 30 dakikalık uçuşta ~2,5 GB. Çözüm adayları: kapanmış parçayı
  sıkıştırmak (TSDF yerine yalnız boş, dolu, bilinmeyen) ya da aynı yeri gören parçaları birleştirmek.
- Durum sorgusu her parçaya ayrı soruluyor (26 parçada ~1 ms); yüzlerce parçada sınır kutusuyla eleme gerekebilir.
  Uzaklık sorgusu önbellekli (yukarıda), ama döngü kapanınca (dönem) kıyı baştan kurulur: döngüden sonraki ilk sorgu
  parça sayısıyla hızlı büyür (yapay odada 3 parçada 80 ms, 13 parçada 0,32 s, 27 parçada 0,86 s; döngü dakikada bir
  kadar).
