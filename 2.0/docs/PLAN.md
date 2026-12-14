# Kâşif 2.0: plan

Bu belge, sahibiyle 2026-11-24 ve 25'te kararlaştırılan planı anlatır. Gerekçeler [karar/](karar/) altında,
kalite hedefleri [KALITE.md](KALITE.md)'de, terimler [SOZLUK.md](SOZLUK.md)'de.

## Amaç

Drone'un kamerasından derinlik, konum ve harita çıkaran yeni bir yer istasyonu. Her parçası belgelenmiş ve
ISO/IEC 25010:2023 kalite modeline göre test edilmiş olacak. 1.0'a dokunulmaz.

## İlkeler

1. **Önce çekirdek:** derinlik, konum, harita ve döngü kapama. Keşif, devriye ve yardımcı algılayıcılar sonra gelir.
2. **Belge ve test:** belgesi ve testi olmayan bileşen bitmiş sayılmaz.
3. **Gereksiz kod yok:** her satır bir ihtiyaca bağlıdır; kodda yalnız önemli yerler açıklanır.
4. **1.0 yalnız arşiv:**
   - 2.0'ın bütün parçaları 2.0 klasöründe durur; 2.0 hiçbir şeyi 1.0'dan okumaz.
   - 1.0'ın kayıtları `2.0/data/kayitlar`'a kopyalandı; köprü kodu Faz 1'de 2.0'a kopyalanacak.
   - 1.0'ın testlerine ve ölçümlerine güvenilmez; gereken her şey yeniden ölçülür. Yeniden ölçüm 1.0'daki bir değeri
     doğrularsa o değer kullanılır.
   - 1.0'ın bilinen hataları 2.0'ın test senaryolarıdır: düz duvar arkası hayaletler, desensiz zeminde VO körlüğü,
     yanlış ölçek. 2.0 denemelerinden eklenenler: ayna ve cam, yanlış pencere (dönerken çekilmiş, tek tanık bulanık
     kare), telemetride imkânsız değer ([karar 0011](karar/0011-kare-secimi-ve-saglamlik.md)).
5. **Tartışma:** sahibinin söylediği her şey tartışılır ve değerlendirilir.
6. **Faz raporu:** her faz iki belgeyle biter:
   - Markdown rapor: kaynak belge; ajanlar ve sürüm takibi için.
   - Kapsamlı bir PDF sunum: görseller, basit konu anlatımı ve örneklerle her araç ve önemli işlevin açıklaması
     ([karar 0010](karar/0010-rapor-bicimi.md)).

## Mimari

```mermaid
flowchart TD
    drone["DJI Mini 3 + RC-N1"] --> kopru["Android köprü (2.0'a kopyalanıp baştan sona incelenecek)"]
    kopru -->|"9000 telemetri ve komut · 9001 video"| kaynak
    subgraph istasyon["Kâşif 2.0 yer istasyonu"]
        kaynak["Kaynak: canlı köprü ya da kayıt"] --> kayit["Kayıt cihazı: her kare diske"]
        kaynak --> secici["Kare seçici: dönüş hızı, netlik, yeni bakış"]
        secici --> nested["Nested motoru (GPU süreci): pencere 6 kare, 2–3 ortak"]
        nested --> konum["Konum: pencere zinciri + poz grafiği"]
        konum <--> dongu["Döngü kapama: tanı, doğrula, düzelt"]
        dongu -.->|"doğrulama isteği"| nested
        konum --> harita["Harita: alt haritalı TSDF + ESDF"]
        dongu --> harita
        harita --> denetci["Emniyet denetçisi: sağlık, uyarı, dur komutu"]
        harita --> arayuz["Arayüz: durum, harita, uyarı"]
    end
```

- **Ana süreç:** kaynak, kayıt cihazı, kare seçici, emniyet denetçisi ve arayüz.
- **GPU süreci:** Nested motoru. Ayrı süreçte çalışır; bellek taşması ya da çökme arayüzü ve kaydı düşürmesin.
- **Arka uç:** konum, döngü kapama ve harita.
- **Ortak taban:** yapılandırma (`kasif.toml`), günlük ve ölçüm, test ve kalite kapısı.

## Ana akış

```mermaid
flowchart TD
    A["Kare + telemetri: kayda yazılır, zaman hizalanır"] --> B{"Kare iyi mi? Dönüş, netlik, yakınlık"}
    B -- hayır --> X1["At; 2 s iyi kare yoksa en iyisi zayıf alınır"]
    B -- evet --> C{"Anahtar kare mi?"}
    C -- hayır --> X2["Yalnız kayıt"]
    C -- evet --> D["Pencereye ekle, Nested çalıştır"]
    D --> E{"Sonuç sağlam mı? Ortak kare, hız, dikey, yatay, yön"}
    E -- hayır --> X3["Suçlu kareyi bul ya da yeniden ölç, uyar"]
    E -- evet --> F["Zincire bağla, poz grafiğine ekle"]
    F --> G{"Döngü adayı var mı?"}
    G -- evet --> H["Döngü kapama"]
    G -- hayır --> I["Noktaları süz: güven, gökyüzü, kenar, menzil"]
    H -.->|"alt haritaları kaydırır"| J
    I --> J["Alt haritaya işle (TSDF), boş alanı işaretle"]
    J --> K["Engel mesafesini (ESDF) güncelle"]
    K --> L["Emniyet denetçisi ve arayüz"]
```

## Kare seçimi ve sağlamlık

Oda taraması denemesinden (2026-11-29 ve 30) çıkan dersler; gerekçe ve ayrıntı
[karar 0011](karar/0011-kare-secimi-ve-saglamlik.md)'de.

- **Kare seçici:** bakış 30°/s'den hızlı dönerken kare alınmaz; dönüş hızı telemetriden gelir, netliğe bakılmaz.
  Yavaş dönüşte netlik düşükse fiziksel neden aranır (0,5 m'den yakın; yakında hızlı gidiş); neden yoksa (düz duvar)
  kare alınır. 2 s iyi kare gelmezse en iyisi "zayıf" alınır: bağlantı karesi olamaz, haritada sarı görünür. Eşikler
  kayıtlarla ve gerçek kameralı veri setleriyle (TUM RGB-D, EuRoC) ayarlanır.
- **Pencere zinciri:** pencere 6 kare, komşu pencereler 2–3 kare paylaşır. Üç katman: canlı (yalnız en yeni kare),
  arka plan (6 kare), uçuş sonrası (kayıttan, daha büyük pencere). Canlı pencere 3 kare (sahibinin kararı,
  2026-12-02; Faz 2'nin kalite testi ve iki ek deneyi).
- **Bakış sıçraması (sahibinin kararı, 2026-12-02):** pencerede büyük adım (ardışık iki kare arası > 25°) ile geniş
  kapsam (en uzak iki kare arası > 45°) birlikte olunca Nested çöküyor.
  - Canlı katmanda sıçrama kuralı: çapalar son 3 anahtar kareden, yeni kareye ve birbirine 45°'den yakın olanlardan
    seçilir. Yoksa pencere 2 kareyle kurulur ya da yeni kare yeni bir parça başlatır.
  - Arka plan penceresi 25°'yi aşan adımda bölünür.
  - Parçalar telemetri köprüsüyle bağlanır (dönüş gimbalden, yer telemetriden); döngü kapama düzeltir.
  - Otonomda gimbal de 15°'lik adımlarla çevrilir.
  - Köprü karesi (hızlı dönüşte bulanık ara kare) Faz 3'te yer doğruluğuyla denenir.
- **Sağlamlık denetimleri:** biri tutmazsa "birini çıkar" ile suçlu kare aranır; bulunamazsa pencere yeniden
  ölçülür; yine tutmazsa bölge belirsiz sayılır, oraya uçulmaz.
  - ortak kare: ardışık pencerelerin ortak kareleri aynı yerde olmalı (büyük sıçrama; sahibinin önerisi);
  - hız: Nested'in bulduğu hareket drone'un o sürede yapabileceğini aşamaz;
  - dikey: Nested, barometrik yükseklik ve ToF; üç tanıktan ikisi;
  - yatay: yalnız duruş bilinince (otonomda sıfır komut, elle uçuşta çubuklar ortada); 0,4 m'lik çember;
  - yön: Nested'in dönüşleri gimbalin açılarıyla.
- **Telemetri sınırları:** mutlak ve sıçrama sınırları. Aşan örnek atılır ve kaydedilir, tekrarlarsa uyarılır;
  istasyon çökmez.
- **Kaliteli görüntü yoksa:** bölge sarı ya da boş kalır ve yeniden çekim istenir; iki denemede olmazsa "taranamadı"
  sayılır, oraya uçulmaz.
- **Otonom tarama:** drone 15°'de bir durur; dönüş durulunca o anın en net karesi alınır ("dur, bak"). Gimbal de
  15°'lik adımlarla çevrilir.

## Döngü kapama

Kalkış tahtası sisteme girdi olarak kullanılmadığı sürece, kaymayı düzelten tek parça budur. Bu yüzden en çok emek ve
test bu parçaya gider. Döngü kapama yalnız tanıdığı yeri düzeltebilir; testlerde bilerek döngülü rotalar uçulur.

```mermaid
flowchart TD
    A["Yeni anahtar kare: Nested'in iç katmanlarından iz"] --> B["Benzer eski kareleri bul: en iyi 3"]
    B --> C{"Aday uygun mu?"}
    C -- hayır --> X1["Bırak"]
    C -- evet --> D["Nested ile doğrula: yeni + aday + komşular"]
    D --> E{"Geometri tutuyor mu?"}
    E -- hayır --> X2["Reddet"]
    E -- evet --> F["Döngü kenarı ekle: etkisi sınırlı ağırlık"]
    F --> G["Poz grafiğini iyileştir: bütün pozlar birlikte"]
    G --> H["Alt haritaları yeni yerlerine kaydır"]
    H --> I["Olayı kaydet: öncesi ve sonrası hata"]
```

Yanlış döngü (birbirine benzeyen iki farklı yer) haritayı bozar. Önlemler: iki kapılı doğrulama, etkisi sınırlı
ağırlık, gerekirse geri alma. Test: bilerek yanlış döngü verilir, haritanın bozulmadığı gösterilir.

Sürekli çalışan kısım ucuzdur: iz çıkarma ve arama kare başına milisaniyeler sürer. Pahalı Nested doğrulaması yalnız
aday çıkınca ve sınırlı sıklıkta çalışır. Uydu görüntüsüyle döngü kapama Faz 5'te konuşulur.

## Harita: alt haritalı TSDF + ESDF

- **Yapboz:** harita tek parça değildir, alt haritalardan oluşur. Her parça birkaç metrelik yolda çekilen
  karelerden yapılır ve başındaki anahtar kareye bağlıdır.
- **TSDF:** parçanın her küpü, en yakın yüzeye uzaklığını tutar. Birçok bakışın ortalaması derinlik gürültüsünü
  süzer.
- **Boş ve bilinmiyor:** kameradan çıkan ışının geçtiği yer "boş", hiç görülmeyen yer "bilinmiyor" sayılır.
- **Zayıf (sarı):** yalnız zayıf karelerle görülen yer. Engel sayılır, boşluk sayılmaz; iyi karelerle yeniden
  taranınca güvenilir olur.
- **Döngü kapama:** parçaları kaydırır; parçaların içi bozulmaz.
- **ESDF:** uçuş için drone'un çevresindeki parçalardan "en yakın engel ne kadar uzak" bilgisi çıkarılır.
  Güvenlik küreleri buradan gelir.
- **Kaynak:** aynı yaklaşım ETH Zürich'in dronlar için yayımladığı Voxgraph'ta (2020) kullanılıyor.

Temkinli sıra; her adım kendi raporu ve kapısıyla:

| Adım | İçerik |
|---|---|
| 4a | Tek parça TSDF, kayıtlarla |
| 4b | Boş ve bilinmeyen alan |
| 4c | Engel mesafesi (ESDF) ve güvenlik sorgusu |
| 5a | Alt haritalar |
| 5b | Döngü kapamayla parçaları kaydırma |

## Fazlar

| Faz | İçerik | Çıkış ölçütü |
|---|---|---|
| 0. Temel | İskelet, sanal ortam, kalite çerçevesi, belgeler | Kalite kapısı ve ortam testi geçer |
| 1. Kaynak ve kayıt | Köprü kodunun 2.0'a kopyalanıp baştan sona incelenmesi; canlı köprü ve kayıt oynatmanın aynı arayüzle sunulması; zaman hizalama; kamera kalibrasyon aracı | Sözleşme testleri geçer; gecikme, kayıp ve saat eşitlemesi ölçülmüş; kalibrasyon aracı sentetik testlerle doğrulanmış |
| 2. Nested motoru | İlk iş kalite testi: pencere boyu, 16 bit sayılar, adım boyu (kayıtlar ve TUM RGB-D); GPU süreci, pencere, ısınma, sağlık izleme; bellek taşmasını sezip pencereyi küçültme; ön ve son işleme GPU'da; kamera bilgisi isteğe bağlı girdi (verilmezse Nested kendisi bulur); telemetri sınırları; testler için sahte motor | Kalite testi raporlanmış; hız ve bellek bütçesi tutar, kamera bilgisiyle de bilgisiz de; bellek taşmasında toparlanır |
| 3. Konum | İlk iş kamera kalibrasyonu (çekim ve rapor) ve tahtayla ölçek testi; kare seçici; pencere zinciri ve sağlamlık denetimleri; bakış sıçramasına karşı önlemler (sıçrama kuralı, arka planda bölme, yeni parça ve telemetri köprüsü; köprü karesi denemesi; eşiklerin yeniden ölçülmesi); IMU (koşullu), poz grafiği; kalkış tahtasının ölçü aleti olarak doğrulanması; TUM RGB-D, EuRoC, TartanAir V2. Bitti 2026-12-07; ertelenenler (sahibinin onayıyla): arka plan katmanı ve ToF'la ölçek Faz 4a'ya, poz grafiği Faz 5'e, hız ve yatay denetim Faz 6'ya | Kalibrasyon raporu; veri setlerinde konum hatası ölçülmüş (taban çizgisi). Kendi uçuşumuzda başa dönüş hatası uçuşlar başlayınca (sahibinin kararı, 2026-12-03) |
| 4. Harita | 4a–4c; zayıf (sarı) bölgeler; 4a'nın ilk işi ToF'la ölçek düzeltmesi ve yükseklik çapası (zemin haritadan); 6 karelik arka plan katmanı (pencere boyu ölçümüne göre). 4a bitti (2026-12-09): ToF'la ölçek (dik zemin, benzer bakış), tek parça TSDF (Open3D, karar 0013), haritanın doğruluğu ölçüldü; çapa ve 6 karelik katman ölçüldü, sahibinin kararında. 4b ve 4c bitti (2026-12-09): boş, dolu, bilinmeyen; sarı alan; engel mesafesi ve güvenlik sorgusu; yanlış boş ve yanlış güven ölçüldü. Faz 4 kapandı, sahibinin kararları verildi (2026-12-09/10) | Her alt adımın raporu; harita doğruluğu ölçülmüş |
| 5. Döngü kapama | 5a–5b; yer tanıma, doğrulama, poz grafiği; yol A: Map2SLAM'in yöntemi, göz olarak Nested ([karar 0012](karar/0012-dongu-kapama-yolu.md)); çapalar poz grafiğinde: tek zeminli yükseklik çapası (ToF) ve yön çapası (DJI'ın pusulası) (sahibinin kararları, 2026-12-09), döngü kapamayla birlikte denenir. Yapıldı (2026-12-10, sahibinin gece talimatıyla): alt haritalar (`kasif.submaps`), poz grafiği (`kasif.graph`, kendi çözücümüz, SE(3), GNC-TLS), döngü kapama (`kasif.loop`; parmak izi Nested'in metrik kolundan, Nested'le doğrulama); raporlar FAZ5A, FAZ5B | Döngüden sonra hata düşer; yanlış döngü testi geçer |
| 6. Sistem ve uçuş | TensorRT dönüşümü (öneri: faz başında); canlı izleme; emniyet denetçisi; sade arayüz; otomatik fark kalibrasyonu; her mesajın imzalanması (ilk uçuş komutundan önce, faz başında); pilot uyarıları (yavaş dön, gimbal de; harita geride, bu yöne yeniden bak); zincirin hız ve yatay denetimleri (köprü kumanda çubuklarını ve DJI'ın konum kaynağını okuyunca); DJI'ın kendi refleksleriyle uyum (zemine yakın alçalırken iniş, altta beliren cisimde yükselme); test uçuşları. Yazılım kısmı yapıldı (2026-12-11/12, sahibinin gece talimatıyla; rapor FAZ6A): canlı hat ve izleme (`kasif.station`), emniyet bekçisi (`kasif.safety`), pilot uyarıları (`kasif.advisor`), sade arayüz (`kasif.panel`), sözleşme 3 (imzalı satır ve video), fark taraması (`kasif.sweep`), hız ve yatay denetimleri, hata enjeksiyonu testleri, uçuş planı ([UCUS_PLANI](UCUS_PLANI.md)). TensorRT denendi: kazanç bedeline değmedi; sahibinin kararıyla PyTorch kaldı (2026-12-13); yerine Nested'in kullanılmayan ışın kolu budandı (%12) ve poz grafiği seyrek çözülüyor (uzun uçuşta 10 kat). Test uçuşları (6B) sahibinin elinde | 25010 değerlendirme raporu |
| 7. Otonom tarama | Sahibinin isteği (2026-12-13): verilen sürede tarama (yalnız süre), süre dolunca başlangıca dönüş; her durakta 8 yön × 3 bakış (yukarı +20°); duraklar sınır kümelerinden, FUEL'deki gibi global tur ve yerel inceltmeyle; zincir koparsa haritalama yeniden bağlanana kadar durur; önce simülasyonda (sanal köprü, sahneler, kayıt ve analiz), sonra DJI simülatörüyle masada ve gerçek uçuşta. Plan: [OTONOMI_PLANI](OTONOMI_PLANI.md) | Simülasyonda verilen sürede başlangıca dönüyor, emniyet olayı yok; gerçek uçuş sahibinin kararıyla |
| Sonra | Devriye, VO, kalkış tahtası (girdi olarak), uydu GRNS; son rötuşta insan tespiti (sahibinin kararı, 2026-12-09) | Ayrı planlanır |

Her fazın kapısı:
1. Birim, entegrasyon ve sistem testleri geçer.
2. Bileşen belgeleri yazılmıştır.
3. [KALITE.md](KALITE.md) hedefleri ölçülmüştür.
4. Gerileme yoktur.
5. Faz raporu (Markdown) ve PDF sunumu hazırdır.

Kapı geçilmeden sonraki faza geçilmez.

**Kamera kalibrasyonu Faz 3'ün başında (sahibinin kararı, 2026-11-29).** Araç Faz 1'de yazıldı ve sentetik testlerle
doğrulandı. Tahta basılamadığı için çekim ve rapor Faz 3'ün ilk işi oldu. Sahibinin koşulu: bu yüzden ileride hata
birikmesin, iş baştan yapılmasın. Neden birikmiyor:

- **Faz 2'nin ölçüleri kalibrasyona bağlı değil:** hız, bellek ve toparlanma ölçülüyor. Nested kamerayı kendisi de
  buluyor; 2026-11-29 denemesinde dönüşleri telemetriyle ~1° içinde buldu ([GECMIS](GECMIS.md)).
- **Hata, pencereler art arda eklenince birikir:** bu Faz 3'te, pencere zinciriyle başlar. Kalibrasyon ondan önce
  yapılır. Doğruluk ölçümleri de Faz 3'te başlar.
- **Kayıtlar etkilenmez:** kalibrasyon kayda değil, işlerken uygulanır. Eski kayıtlar da Faz 2'de alınacaklar da
  geçerli kalır.
- **Motor baştan hazır:** Faz 2 motoru kamera bilgisini isteğe bağlı girdi olarak alır, bütçesi iki durumda da
  ölçülür. Kalibrasyon gelince yalnız değeri verilir.
- **Tek olası ek iş:** mercek bozulması büyük çıkarsa ön işlemeye bir düzeltme adımı eklenir (GPU'da ucuz) ve hız
  yeniden ölçülür. 2 Aralık'taki "büyük" sonucu bükük tahtadan çıktı; düzeltilmiş tahminle bozulma küçük
  (kenarlarda birkaç piksel). Karar temiz çekimden sonra ([DURUM](DURUM.md)).

## Ölçüm ve gerçek değer

- **Önce veri setleri (sahibinin kararı, 2026-12-03):** testler önce açık veri setlerinde, otomatik çalışır. Uçuş
  yalnız veri setleri yetmezse istenir; uçuş isteyen işler biriktirilip bir uçuş gününde toplu yapılır. Veriyle
  doğrulanamayanlar: Mini 3'e özgü davranış (video sıkıştırması, gimbal ve telemetri zamanlaması, ToF, DJI'ın konum
  tutması) ve uçtan uca sistem ve emniyet (Faz 6). Elimizdeki kayıtlar gerçek Mini 3 görüntüsü olarak kullanılır.
- **Kalkış tahtası ölçü aleti olarak:** sisteme girdi değildir; yalnız biz ölçeriz. Drone, rotadan önce ve sonra
  tahtanın üstünde birkaç saniye havada durur. Tahtanın ölçtüğü iki konum arasındaki fark gerçek değerdir.
  Kullanmadan önce dört testle doğrulanır:
  - baskı ölçeği;
  - tekrarlanabilirlik (en çok 3 mm);
  - 10 cm'lik bilinen kaydırmalar (±5 mm);
  - menzil.
  Ön koşul: kamera kalibrasyonu. Doğrulanınca DJI'ın konum tutması da ölçülür (yatay sağlamlık denetiminin 0,3 m'si):
  drone tahtanın üstünde bir dakika havada durur.
- **Veri setleri:** TUM RGB-D (gerçek iç mekân; poz ve derinlik ölçülmüş), EuRoC MAV (gerçek dron uçuşları;
  görüntüler gri tonlu) ve TartanAir V2 (benzetim; IMU gürültü modeli, doluluk haritası). İndirmeden önce boyutlarıyla
  onay alınır. TUM RGB-D'den 1–2 dizi Faz 2'nin kalite testinde de kullanılır. TartanAir V2'nin görüntülerinde hareket
  bulanıklığı yok; bulanıklık eşikleri gerçek kameralı verilerle ayarlanır. 2026-12-03'te eklendi: ETH3D SLAM
  (sallantı, ışık değişimi, tekrar eden doku, kaybolup yeniden bulunma dizileri) ve ICL-NUIM (benzetim; gerçek
  yüzey modeliyle harita doğruluğu).
- **Kendi uçuşlarımız:** başa dönüşlü rotalar; veri setleri yetmeyince ya da Mini 3'e özgü bir şey ölçülecekse.
- **ToF yüksekliği (sahibinin kararı, 2026-12-01):** ölçüm referansıdır, gerektiğinde harita girdisidir. Yer
  yüksekliğini kaymadan ölçer. Canlıda, geçerliyse hep kullanılır: asıl işi ölçek düzeltmesi (son geçerli ölçümlerin
  ortancası, yalnız altta zemin varken). Ayrıca yükseklik çapasıdır (zemin z = 0, dikey kayma birikmez), emniyete
  alttaki boşluğu verir ve dikey denetimde tanıktır. Haritanın şeklini görüntü çizer. Sınırları:
  menzili ~8 m (çalışırken DJI'ın "kullanılıyor" bilgisine bakılır), tam altındaki ilk yüzeyi (eşyanın üstünü)
  ölçer, telemetride 0,1 m adımla gelir. Sistem ToF'suz da çalışır. Doğruluk ToF'la ölçülmez: geliştirmede aynı
  kayıt ToF'lu ve ToF'suz işlenip karşılaştırılır, gerçek değer tahtadan ve veri setlerinden gelir
  ([karar 0011](karar/0011-kare-secimi-ve-saglamlik.md)).

## Yardımcılar ve sonraya kalanlar

- **IMU:** gerektiğinde, koşulsuz güvenmeden kullanılır.
  - Eğim (yerçekimi) güvenilir, pusula zayıftır.
  - Her uçuşta Nested'in dönüşüyle karşılaştırılır; fark büyürse "IMU şüpheli" uyarısı verilir.
  - Uçuş öncesinde pusula kalibrasyonu, uçuş sonunda tutarlılık raporu.
- **VO (hızlı yardımcı):** desenli zemin göründüğünde. Nested'in 0,6 saniyelik aralarını doldurur.
- **GRNS (uydu görüntüsü):** açık havada ve yeterli irtifada; IMU kullanımı oturduktan sonra eklenir.
- **Kalkış tahtası sisteme girdi olarak:** son üründe.
- **Street View / Mapillary ile yer tanıma:** fikir aşamasında. Google'ın kullanım koşulları kısıtlayıcı.
- **TensorRT:** geliştirme boyunca PyTorch kullanılır, sürüm TensorRT'ye çevrilir.
- **İnce engel testi (sopa, kablo):** test aşamasının ölçütlerine eklenecek.
- **Gecikme telafisi (sahibinin önerisi, 2026-11-26):** otonom uçuşta her verinin yaşı hesaplanır: çekildiği andan
  bu yana geçen süre. Bu süre kamera → PC yolu, Nested ve planlamanın toplamı; yaklaşık 1 s. Drone'un o arada aldığı
  yol telemetrideki hızla tahmin edilir ve mesafeler "şimdi"ye taşınır. Komutun drone'a varma süresi de eklenir. Veri
  belli bir yaştan eskiyse emniyet denetçisi yavaşlatır ya da durdurur. Saat eşitlemesine ve masa testindeki gecikme
  ölçümüne dayanır. İki masa testinde (2026-11-27) karenin yaşı sabit çıktı (PC'ye varışta ~0,23–0,25 s),
  telemetrininki seansa göre değişti ([MASA](bilesenler/MASA.md)): telemetrinin yaşı = karenin yaşı − o uçuşun
  video–telemetri farkı ([FARK](bilesenler/FARK.md)). Köprü 2.0.1 her değerin geldiği anı yolluyor (K1, doğrulandı):
  telemetrinin yaşı ~50 ms (üst sınır), karenin PC'ye varışta ~0,23–0,25 s.
- **Fark kalibrasyonu (sahibinin kararı, 2026-11-27):** her kalkıştan sonra gimbal bir kez aşağı yukarı oynatılır;
  uçarken video–telemetri farkı en geç 60 s'de bir yeniden ölçülür, mümkünse gimbal kullanılmadan. Faz 1'de: tahminci
  her kalkışta yeniden öğrenir, gövde dönüşlerinden gimbalsiz de ölçer; durum satırı taramayı ve 60 s'yi hatırlatır,
  pilot yapar. Faz 6'da komutlarla otomatik (yapıldı: gimbal taraması; gövde dönüşü sahibinin kararında): kalkıştan sonra gimbal taraması; 60 s dönüşsüz geçerse kısa bir gövde
  dönüşü (gimbal haritalamada kalır).

## Hatırlatmalar

- Tahta basılınca 5 kare yatayda ve dikeyde cetvelle ölçülecek; iki yön eşit olmalı. Kalibrasyonu tahtanın boyu
  değil, bir yönde gerilmesi bozar; ölçülen boy, tahta ölçü aleti olunca (Faz 3) gerekir. 1.0'da 30 mm
  tasarlanmış, yazıcı 28 mm basmıştı.
- Faz 3'te ölçüm için cetvel ya da mezura gerekecek.
