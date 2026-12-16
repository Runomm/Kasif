# Kare seçici (`kasif.selector`)

## Ne için

Kaynak saniyede 30 kare verir; Nested'e saniyede ~1 anahtar kare gider. Kare seçici hangisinin gideceğine karar verir
([karar 0011](../karar/0011-kare-secimi-ve-saglamlik.md)).

Benzetme: fotoğrafçı. Yeni bir manzara görünce deklanşöre basar, ama elleri titrerken değil; titreme geçince en net pozu
alır. Titreme çok uzun sürerse yine de bir poz alır ve "bulanık olabilir" diye not düşer.

Neden önemli: 31 Ekim'deki oda taramasında tek bir kare (k55) haritayı ikiye böldü. Drone dönerken çekilmişti; eski
seçim dönüşün ortasında kare alıyordu. Faz 2'nin ölçümleri de gösterdi: dönerken çekilen kare çoğu zaman büyük bir bakış
sıçramasının ortasındadır ([KALITE_TESTI](KALITE_TESTI.md), "Bakış sıçramasına karşı önlem").

```mermaid
flowchart LR
    kaynak["Kaynak: 30 kare/s"] --> secici["Kare seçici"]
    secici -- "anahtar kare, ~1/s" --> pencere["Pencere zinciri"]
    pencere --> motor["Ekran kartı süreci, Nested"]
    derinlik["Sahnenin uzaklığı (ileride)"] -.-> secici
```

## Girdi ve çıktı

- **Girdi:** kaynağın kareleri ([KAYNAK](KAYNAK.md)), sırayla. Kullanılanlar: görüntü, kullanılabilir mi, gimbal açıları
  (bakış), çekildiği andaki hız, yükseklik ve ToF.
- **İsteğe bağlı girdi:** `distance_m`, sahnenin uzaklığı (m): son pencerenin derinliğinden verilir (D kaydının
  zincirinde böyle: yeni karenin derinliğinin ortancası); verilmezse yalnız kamera dik aşağı bakarken ToF'tan bulunur.
- **Çıktı:** `Keyframe` listesi. Her anahtar karede:
  - kare;
  - bakış yönü (birim vektör, kuzey-doğu-aşağı);
  - dönüş hızı: çekildiği anın ±0,15 s çevresindeki en yüksek değer, °/s;
  - eğilme hızı: aynı aralıkta gimbalin eğiminin en hızlı değişimi, °/s (zincir, gimbal 5°/s'den hızlı eğilirken
    zemini ölçmez: [OLCEK](OLCEK.md));
  - netlik;
  - zayıf mı: iyi kare gelmedi, eldekilerin en iyisi alındı (karar 0011: bağlantı karesi olamaz);
  - adım: önceki anahtar kareye bakış açısı, ° (bakış sıçraması; pencere kurulurken kullanılır);
  - neden: vakti ne getirdi ("ilk", "bakış", "yatay", "dikey");
  - kaba yer değişimi (`moved`, m, KDA): başlangıçtan beri; yatayı hızın tümlevi, dikeyi barometreden (yükseklik
    bilinmiyorsa 0). Pencere zinciri yeni parçayı öncekine bununla bağlar ([ZINCIR](ZINCIR.md), "Parça köprüsü").
- **Sağlık:** `rejected`, reddedilen karelerin nedenleri ("dönüş", "telemetri yok", "kullanılamaz", "yakın", "yakında
  hızlı").
- **Gecikme:** bir karenin kararı, ondan 0,15 s sonraki kare görülünce verilir (dönüş hızı ±0,15 s'ye bakıyor). Seçim
  için ayrıca en çok 0,4 s beklenir.

## Nasıl çalışır

1. **Bakış:** gimbalin pitch ve yaw açısından kameranın baktığı yön. Ardışık iki karenin bakışları arasındaki açı bölü
   süre, o anın dönüş hızıdır. Karenin dönüş hızı, ±0,15 s çevresindeki en yüksek değerdir (karar 0011).
2. **Vakit:** son anahtar kareden beri bakış 15° döndü ya da drone yatayda 0,4 m (hızın tümlevi), dikeyde 0,3 m
   (barometrik yükseklik) yer değiştirdi. İlk kare için vakit hep gelmiştir. Otopilot da isteyebilir (`request`,
   neden "istek"): planlı bir bakışa varıp orada kare alınmadığını görünce. Gerekçe: kare iki bakışın arasında (gimbal
   dönerken) alınmışsa bakışın kendisi 15°'yi doldurmaz ve alınmaz; sonraki dönüşle son kareden 45°'yi aşan bir
   sıçrama olur. Simülasyonda zincir böyle koptu (2026-12-14; [OTOPILOT](OTOPILOT.md)).
3. **İyi kare:** kullanılabilir, açıları biliniyor (±0,15 s'de telemetri boşluğu yok), bakış 30°/s'den yavaş dönüyor
   ve karanlık değil (küçültülmüş gri görüntünün ortalaması `DARK_MEAN`'in üstünde; aşağıda, "Karanlık kare").
   Netlik düşükse (son iyi anahtar karelerin ortancasının yarısının altı) fiziksel nedeni aranır:
   - **yakın:** sahne 0,5 m'den yakın;
   - **yakında hızlı:** hızın sahnenin uzaklığına bölümü, bakışta bir açısal hız yaratır. Bu 30°/s'yi aşarsa dönüşle aynı
     bulanıklığı verir (1 m'deki duvar önünde 1 m/s: 57°/s).

   Neden yoksa kare iyidir: düz duvar netlik ölçüsüne bulanık görünür ama bulanık değildir (karar 0011).
4. **Seçim:** vakit gelince ilk iyi kareden başlayıp 0,4 s içinde gelen iyi karelerin en neti alınır. Bakış bu sırada ilk
   iyi kareden 5°'den uzağa giderse beklenmez; yavaş dönüşte adım böylece 20°'yi geçmez (sıçrama kuralı, karar 0011).
   Dönüşte reddedilen karenin yerine böylece dönüş bitince gelen ilk iyi kare geçer.
5. **Asla susmama:** vakit geldikten 2 s sonra hâlâ iyi kare yoksa, o zamandan beri gelen kullanılabilir karelerin en
   yavaş dönerken çekileni "zayıf" anahtar kare olur. Karanlık kare bunun dışında: zayıf kare olarak da gitmez.
6. **Adım:** seçici bakış sıçramasını önleyemez (drone hızlı döndüyse aradaki kareler bulanıktır). Sıçramanın büyüklüğünü
   anahtar karede bildirir; pencere kurulurken sıçrama kuralı uygulanır.

**Netlik ölçüsü:** 320 piksel genişliğe küçültülmüş gri görüntüde Laplace varyansı, yani kenarların keskinliği. Tek
başına reddetmez: 31 Ekim'deki keskin düz duvarlarda (k36, k86, k94) bulanık karelerinki kadar düşüktü (karar 0011).
Yalnız vakit gelmiş karelerde ölçülür (~1 ms).

**Karanlık kare** (2026-12-05; DURUM, "Sıradaki işler" 3): netlikle aynı küçültülmüş gri görüntünün ortalaması (0–255)
`DARK_MEAN`'in altındaysa kare "karanlık" sayılır ve reddedilir. Bulgu: ETH3D'nin ışığı sönen dizisinde karelerin
parlaklığı 0–2'ye iniyor, Nested'in yer hatası 140 cm'ye çıkıyor; seçici o kareleri "düz duvar" sayıp kabul ediyordu.
- **Zayıf kare de olmaz:** "asla susmama" kuralı hareketin bulandırdığı kare için; o karede yine bilgi var. Karanlık
  karede bilgi yok, Nested'e gitse bozuk poz döner. Karanlıkta seçici susar, nedeni sayaçta ("karanlık"). Sahibi bu
  ayrığı son rötuşa bıraktı (6 faz bittikten sonra düşünülecek; DURUM); kod şimdilik böyle.
- **Eşik 25** (2026-12-06; [VERI_TESTI](VERI_TESTI.md), "Karanlık ve az ışık: sonuç"). Pencerenin parlaklığına göre
  Nested'in yer hatası, gerçek karanlık karelerde (ETH3D'nin ışığı değişen ve fenerle aydınlatılan dizileri) ve
  aydınlık dizilerin karartılmış karelerinde: 10'un altında çöküyor (gerçekte 15–97 cm), 10–15'te hafif bozuluyor,
  15'ten yukarı sağlam. Sahibinin istediği pay ("20 ya da 25'in altını kabul etmesin"): 25, hafif bozulmanın
  başladığı yerin 10 üstü. 2026-12-05'te önce 15 seçilmişti.
- **Ne kadar karanlıkta susar:** kendi dokuz uçuş kaydımızda (gece lambalı odalar, dış mekân) hiçbir kare 30'un altında
  değil; en karanlığı 37, ortancalar 90–130. Ortancası 100 olan bir oda için seçici, ışık ~4 durak (~16 kat) azalınca
  susar. Mini 3 az ışıkta önce kazancı (ISO) artırıp karenin parlaklığını korur; parlaklık ancak bundan sonra düşer.
  En ufak kararmada susmaz. Gerçek karanlık dizilerin hepsi (0,5–0,6) eşiğin altında.
- **Ölçek:** PyAV, drone'un YUV karesini gri görüntüye çevirirken siyahı 0'a, beyazı 255'e açıyor (2026-12-05'te
  denendi); veri setinin RGB karesi de aynı ölçekte. Eşik iki yerde aynı anlama gelir.

**İki kip** (sahibinin kararı, 2026-12-07; karar 0011, "Seçicinin amacı ve iki kipi"). Seçicinin amacı kalitesiz
alanı boş bırakmak değil, onu sezip yeniden çektirmek. `Selector(limits)`:

| Sınır | Canlı (`LIVE`, varsayılan) | Kayıttan (`REPLAY`) |
|---|---|---|
| Dönüş | 30°/s'den hızlıysa ret | Sınır yok |
| Karanlık | Parlaklık < 25 | Parlaklık < 15 (Nested 15'ten yukarı sağlam) |
| Düşük netlikte fiziksel neden | Aranır (yakın, yakında hızlı) | Aranmaz |

Canlıda titizlik kazayı önler; kayıttan işlerken risk yok, daha çok kare işlenir ve yolda boşluk kalmaz. Kayıttan kipin
sonucu insan gözüyle denetlenir (ör. odanın ortasında duvar var mı); sorun yoksa sınırlar daha da gevşetilir. Kendi uçuş
ve sistem testlerimizde seçici canlı kipte çalışır.

D kaydında (2026-12-07; [ZINCIR](ZINCIR.md), "Ölçüm"): kayıttan kip 73 reddi sıfıra indirdi, 8 anahtar kare fazla
alındı (96 → 104); zincirin parça sayısı ve başa dönüş hatası bu uçuşta değişmedi. Asıl ölçüt harita (Faz 4).

**Seçilmeyenler:**
- **Netliğe sabit eşik:** düz duvarı bulanık sanar; dönüşte de güvenilmez (k55'in dönüşündeki bulanık kareler duran
  kamerayla aynı puanı aldı).
- **15°'de hemen almak:** eski seçim böyleydi; dönüşün ortasında bulanık kare alındı (k50, k55).

### DJI'ın konum tutması (Faz 6g)

Köprü 3.0.0 kumanda çubuklarını ve DJI'ın konum kaynağını yollar. Seçici her karede izler ve anahtar kareye yazar:
- `steady_since`: DJI'ın konum kaynağı ne zamandan beri güvenilir (GPS, MVO yani görüş, RTK); değilse sonsuz;
- `held_since`: ne zamandan beri konum tutuyor: kaynak güvenilir ve sağ çubuk (Mod 2'de yatay hareket) ortada
  (±0,05); değilse sonsuz.
Zincirin hız ve yatay denetimleri bu anlara bakar ([ZINCIR](ZINCIR.md)). Eski kayıtlarda alanlar yok: ikisi de
sonsuz, denetimler uygulanmaz. Kumandanın Mod 2'de olduğu varsayılır (DJI'ın varsayılanı).

## Önemli işlevler

- **`Selector.push(frame)`:** kareyi alır; kararı verilebilen karelere (0,15 s eskiler) karar verir; seçilen anahtar
  kareleri döndürür (çoğu zaman boş liste).
- **`Selector.finish()`:** akış bitti: kalan kareler karara bağlanır, bekleyen iyi aday varsa anahtar kare olur.
- **`Selector.request()`:** vakit gelmese de sıradaki iyi kare anahtar kare olsun (otopilot; `Station.request_keyframe`).
- **`Selector._decide`:** bir karenin kararı: dönüş hızı, vakit (`_trigger`), iyi mi (`_judge`, `_cause`), seçim ya da
  zayıf kare (`_emit`).
- **`sharpness(frame)`:** netlik.
- **`brightness(gray)`:** parlaklık (küçültülmüş gri görüntünün ortalaması); veri testi de bunu kullanır.

## Ayarlar

Yok; sabitler kodda (karar 0011'in başlangıç değerleri; veriyle ayarlanacak):

| Sabit | Değer | Anlamı |
|---|---|---|
| `TURN_DPS` | 30°/s | Bundan hızlı dönerken çekilen kare reddedilir |
| `TURN_SPAN_MS` | 150 ms | Dönüş hızına karenin ±0,15 s çevresinde bakılır |
| `STEP_DEG` | 15° | Bakış bu kadar dönünce vakit gelir |
| `MOVE_M`, `CLIMB_M` | 0,4 m, 0,3 m | Yatayda ve dikeyde bu kadar yer değiştirince vakit gelir |
| `SETTLE_MS` | 400 ms | İlk iyi kareden sonra en netini seçmek için beklenen süre |
| `DRIFT_DEG` | 5° | Beklerken bakış ilk iyi kareden bundan uzağa giderse beklenmez |
| `SILENCE_MS` | 2 s | Bu kadar iyi kare gelmezse zayıf kare alınır |
| `NEAR_M` | 0,5 m | Sahne bundan yakınsa düşük netliğin nedeni var |
| `SHARP_RATIO`, `SHARP_MEMORY` | 0,5; 5 | Netlik, son 5 iyi anahtar karenin ortancasının yarısının altındaysa "düşük" |
| `SHARP_WIDTH` | 320 px | Netlik bu genişlikte ölçülür |
| `DOWN_DEG` | −60° | Kamera bundan dik aşağı bakıyorsa sahnenin uzaklığı ToF'tan bulunur |
| `DARK_MEAN` | 25 | Parlaklık (0–255) bundan düşükse kare karanlık (ölçüm ve sahibinin istediği pay, 2026-12-06) |

Karar 0011'in ilk yazımında "yeni anahtar kare 15° / 0,4 m / 0,3 m" vardı; iki uzunluğun yönü yazılmamıştı.
2026-12-02'de netleştirildi: yatayda 0,4 m, dikeyde 0,3 m. Dikey kural gerekli, çünkü hız telemetrisi yavaş yükselişi
görmüyor (k50–k54'teki 0,26–0,30 m'lik tırmanışta hız 0 okundu); barometre ve ToF görüyor.

## Hata durumları

| Durum | Davranış |
|---|---|
| Kare kullanılamaz (kayıp kare koruması) | Anahtar kare olamaz; "kullanılamaz" sayılır |
| Açılar bilinmiyor ya da ±0,15 s'de telemetri boşluğu var | Anahtar kare olamaz, zayıf da olamaz (bakışı bilinmeyen kareyle pencere kurulamaz); "telemetri yok" sayılır. Telemetri uzun kesilirse seçici susar; bunu emniyet denetçisi görmeli (Faz 6) |
| Hız bilinmiyor | O aralığın yatay yer değiştirmesi sayılmaz |
| Yükseklik bilinmiyor | Dikey kural işlemez |
| İlk üç iyi anahtar kare gelmeden | Netliğe bakılmaz (karşılaştıracak değer yok) |
| Görüntüsü olmayan karenin netliği istenirse | `ValueError` |

## Testler

`tests/unit/test_selector.py`, 18 test, ~1 s. Sentetik kareler: 30 kare/s; görüntü dokulu (net), bulanık, düz ya da
karanlık.

- 10°/s'lik yavaş dönüş: her 15°'de bir anahtar kare, hiçbiri zayıf değil, hiçbir kare reddedilmiyor.
- İstek: kımıldamayan kamerada istenince sıradaki iyi kare anahtar kare olur ("istek"), istek bir kez karşılanır.
- 60°/s'lik dönüş: dönüşteki kareler reddediliyor; yerine dönüş bitip 0,15 s geçince gelen ilk iyi kare alınıyor; adım
  (90°) bildiriliyor.
- Eğilme hızı yalnız gimbalin eğiminden: 20°/s'lik inişte seçilen anahtar karede 20°/s, bakış dönerken 0.
- Hiç bitmeyen hızlı dönüş: 2 s sonra zayıf anahtar kare; zayıf olmayanların hepsi 30°/s'den yavaş.
- Açıları bilinmeyen ve kullanılamayan kareler hiç seçilmiyor.
- Düz duvar (netlik ~0) kabul ediliyor; bulanık kare 0,3 m'de ("yakın") ve 1 m'de 1 m/s ile ("yakında hızlı")
  reddediliyor, 2 m'de hız bilinmezken kabul ediliyor.
- Kamera dik aşağı bakarken uzaklık ToF'tan bulunuyor.
- Yatayda 0,4 m ve dikeyde 0,3 m'de vakit geliyor; anahtar karenin kaba yer değişimi hızın tümlevi ve barometre
  (yükseklik yoksa dikey 0).
- Bekleyişteki iyi karelerin en neti seçiliyor.
- Netlik: dokulu > bulanık > düz; görüntüsüz karede hata.
- Işık 1–5 s arası sönünce: karanlık kareler reddediliyor, zayıf kare olarak da gitmiyor; ışık gelince ilk iyi kare
  alınıyor.
- Parlaklık: küçültülmüş gri görüntünün ortalaması; karanlık kare `DARK_MEAN`'in altında.
- Konum tutma izlemesi (Faz 6g): telemetriye çubuk ve konum kaynağı eklenmiş yapay kayıtta anahtar kare, konumun ne
  zamandan beri güvenilir ve dronun ne zamandan beri tutulduğunu taşır; çubuk itilince tutma yeniden başlar, kaynak
  gidince ikisi de sonsuz.

## Gerçek kayıtta (2026-12-02)

31 Ekim oda uçuşu: 12 dakika, 21 660 kare. Sonuç git dışında, `data\kalite_testi\secici_20261031_000429_514.json`.

| | Kare seçici | Eski seçim (oda taraması denemesi) |
|---|---|---|
| Anahtar kare | 101 (zayıf 0) | 102 |
| 30°/s'den hızlı dönerken alınan | 0 (en hızlısı 28,9°/s) | 5 (k13, k50, k55, k56, k101) |
| Adım: ortanca / 25°'yi aşan / 45°'yi aşan | 15,3° / 4 / 2 | — |

- **Nedenler:** bakış 55, yatay 42, dikey 3, ilk 1. Dönüşte 112 kare reddedildi.
- **Büyük adımlar:** 45°'yi aşan iki adım (87° ve 56°), eski seçimin bulanık köprü kareleri olan iki hızlı dönüş:
  k50–k51'deki aşağı bakış dalışı ve k55–k56'daki yaw dönüşü. Bulanık kare artık alınmadığı için sıçrama açıkça
  görünüyor. Pencerede sıçrama kuralı onları 2 karelik pencereyle ya da yeni parçayla karşılayacak (karar 0011).
- **En uzun aralık 72 s:** drone o sürede havada durdu, bakışı değişmedi. Yeni bilgi yok, anahtar kare de yok.
- **Süre:** kaynak (çözme, koruma, fark) ve seçici birlikte kare başına 5 ms; canlıdaki 33 ms'lik kare aralığının
  ~%15'i.

## 25010

- **İşlevsel uygunluk:** karar 0011'in kuralları testlerle sınanıyor; gerçek kayıtta dönerken hiç kare alınmadı.
- **Performans verimliliği:** netlik yalnız vakit gelmiş karelerde ölçülür; öteki kareler için iş, bir bakış ve bir
  açı hesabı. Kaynakla birlikte kare başına 5 ms.

## Bilinen sınırlar

- **Eşikler veriyle ayarlanmadı:** `SHARP_RATIO` ve netlik ölçüsü TUM RGB-D ve kendi kayıtlarımızla ayarlanacak
  (karar 0011). `DARK_MEAN` yapay karartmayla ölçüldü; Mini 3'ün kendi az ışıklı kaydıyla doğrulanmadı.
- **Kazançla gelen gürültü yakalanmıyor:** kamera az ışıkta kazancı artırınca kare kararmaz, karıncalanır; parlaklık
  sınırı bunu görmez. Ölçümde (yapay gürültü) Nested buna dayanıklı çıktı: 5 durak az ışıkta derinlik hatası %20–45
  arttı, yer hatası hemen değişmedi. Şimdilik ayrı bir ölçü gerekmiyor; video sıkıştırması gürültüyle birlikte taklit
  edilmedi. Mini 3'ün gerçek az ışıklı kaydı geldiğinde yeniden bakılır (gerekirse görüntüdeki gürültü ya da
  telemetriden ISO; köprü pozlamayı şimdilik okumuyor).
- **Yatay yer değiştirme kaba:** telemetri hızının tümlevi; DJI 0,1 m/s'nin altını 0 okuyor, yavaş kayma görünmüyor.
  İleride Nested'in bulduğu yer değişimi kullanılabilir.
- **Barometre kayar** (dakikada 0,2–0,3 m'ye kadar): uzun havada durmada dikey kural ara sıra anahtar kare getirebilir;
  zararsız.
- **Sahnenin uzaklığı** henüz pencere zincirinden verilmiyor; şimdilik yalnız dik aşağı bakarken ToF'tan.
- **Bakış yalnız gimbalden:** gimbal açılarının dünyaya göre olduğu varsayılıyor (Faz 2'nin kalite testinde Nested'in
  dönüşleriyle ~0,4° içinde tuttu).
- **Hızlı dönüşten sonraki büyük adım** seçicide önlenemez; sıçrama kuralı pencerede uygulanır.
- **Pilot uyarıları** ("yavaş dön") ve otonom taramadaki "dur, bak" seçicinin işi değil (Faz 6).
