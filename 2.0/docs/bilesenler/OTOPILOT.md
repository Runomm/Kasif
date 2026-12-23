# Otopilot: 360 kipi, bir durakta tarama (`kasif.autopilot`)

## Ne için

Sahibinin hedefi (2026-12-13): drone verilen sürede kendi uçarak taransın ([OTONOMI_PLANI](../OTONOMI_PLANI.md)). Bu
bileşen hedefin ilk adımıdır (Faz 7b): drone bir durakta, yerinde durarak dört bir yana bakar ve haritayı kurdurur.
Keşif görevi (Faz 7c) de buradadır: süre verilince drone tarar, sonraki durağı planlayıcıya seçtirir
([PLANLAYICI](PLANLAYICI.md)), oraya gider, yeniden tarar; durak kalmayınca ya da süre yetmeyince başlangıca döner.
Pencerede üç kip var (sahibinin isteği, 2026-12-20: "mod seçimlerimizi daha net ve anlaşılır hale getirmeliyiz"):

| Kip | Nereye gider | Ne zaman biter | Engele en az |
|---|---|---|---|
| **Yerinde tarama** | Hiçbir yere: 25 bakışla dört bir yanına bakar | Bakışlar bitince (~1,5 dk) | — |
| **Curious** (ayrıntılı) | Önce tarar, sonra haritada eksik kalan **her** yere; en son yüzeylerin deliklerine | Eksik kalmayınca ya da süre dolarken başlangıca döner | 0,8 m |
| **Brave** (uzağa) | Önce tarar, sonra hep **başlangıçtan en uzağa** götüren açıklığa ya da **hiç girmediği** yere; eksikleri tamamlamaz | Gidilecek yer kalmayınca ya da süre dolarken başlangıca döner | 0,35 m: ~1 m'lik geçitten geçer |

Üç kip de iki yerden başlar (sahibinin isteği, 2026-12-23): **yerdeyken** başlatılırsa drone kendisi kalkar, bitince
kalktığı yere iner; **havadayken** başlatılırsa olduğu yerden başlar, inişi pilot yapar (aşağıda, "Kalkış ve iniş").

Benzetme: curious evi süpüren biri, hiçbir köşeyi atlamaz; brave önce evin planını çıkaran biri, kapı gördükçe ilerler,
köşelere sonra bakar. Keşfin eski "360" kipi (her durakta tam tarama) pencereden kalktı: curious aynı işi daha kısa sürede
yapıyor. Koşularda duruyor (`--kip 360`).

Benzetme: karanlık bir odada durup el feneriyle dört bir yana bakmak. Feneri bir yönde aşağıdan yukarı, sonrakinde
yukarıdan aşağı gezdirirsin; her bakış bir öncekiyle örtüşür, hiçbir köşe kaçmaz.

```mermaid
flowchart LR
    durum["İstasyonun durumu: sıra, zincir, son bilinen bakış"] --> oto["Otopilot (10 Hz)"]
    karar["Emniyet bekçisinin kararı"] --> oto
    telem["Telemetri: yön, gimbal, kumanda çubukları"] --> oto
    oto -- "sanal çubuk: dönüş hızı" --> kopru["Köprü (gerçek ya da sanal)"]
    oto -- "gimbal, sanal çubuk aç ve kapa" --> kopru
    oto --> gunluk["Olay günlüğü (otopilot.jsonl)"]
```

## Girdi ve çıktı

- **Girdi:**
  - istasyonun durumu (`Station.status`): sıradaki anahtar kare; son bilinen anahtar karenin yönü ve eğimi;
  - emniyet bekçisinin son kararı (`Watch.latest`);
  - telemetri: gövdenin yönü (°), gimbalin eğimi (°), uçuyor mu, kumanda çubukları (−1…1);
  - köprünün yanıtları (ack).
- **Çıktı:**
  - sanal çubuk (`LiveSource.stick`), saniyede 10 kez:
    - taramada yalnız dönüş hızı (°/s); giderken ileri hız (m/s);
    - dikey hız yüksekliği tutmak ve yolun her parçasında ortaya gelmek için (aşağıda, "Yükseklik").
  - komutlar: `takeoff` (yerdeyse), `vs_enable` (başta), `gimbal` (eğim değişince), `vs_disable` (bırakırken), `land`
    (kendisi kalktıysa);
  - sonuç (`result`): "bitti" ya da bırakma nedeni; tamamlanan bakış sayısı; olay günlüğü (JSON satırları).

## Nasıl çalışır

**Kalkış ve iniş** (`_takeoff`, `_land`; 2026-12-23). Sahibinin isteği: "drone yerdeyken kip seçip başla dediğimde önce
kendisi otomatik kalkış yapıp, başladığı yükseklikten tarama yapmaya başlayacak". Kalkışı da inişi de DJI yapar; otopilot
komutu verir, olana dek izler. Benzetme: asansörün düğmesine basıp kapının açılmasını beklemek.

```mermaid
flowchart TD
    basla["Başlat"] --> yerde{"Drone yerde mi?"}
    yerde -- "hayır" --> gorev["Görev: tarama, curious ya da brave"]
    yerde -- "evet" --> bak{"Bağlantı, pil, görüntü, harita, çubuk iyi mi?"}
    bak -- "hayır" --> kalkmaz["Kalkmaz, nedenini yazar"]
    bak -- "evet" --> kalk["DJI'ın kalkışı: çoğunlukla 1,1–1,3 m"]
    kalk --> bekle["Havada durulana ve gimbal taraması bitene dek bekler (5 s)"]
    bekle --> gorev
    gorev --> bitti{"Kendisi mi kalktı, başlangıca döndü mü, altında zemin mi var?"}
    bitti -- "evet" --> in["DJI'ın inişi"]
    bitti -- "hayır" --> havada["Havada bekler, pilot indirir"]
```

- **Kalkıştan önce** (`_unready`): emniyetin yerde baktığı "dur" nedenleri (bağlantı, pil), son 3 s'de görüntü, durmamış
  harita, bırakılmış çubuklar. Biri eksikse kalkmaz. Pencere de yerdeyken "Başlat"a basınca sorar ([ARAYUZ](ARAYUZ.md)).
- **GPS'siz kalkışa izin istemez.** Kapalı yerde DJI kalkışı reddeder; izin (U) pilotun kararıdır. Otopilot reddi pilotun
  dilinde yazar: "GPS zayıf. İç mekânda U ile GPS'siz kalkışa izin ver."
- **Yükseklik DJI'ındır:** üç uçuş gününün kalkışları çoğunlukla 1,1–1,3 m'de, bazen 0,6–0,9 m'de bitti. Tarama o
  yükseklikte yapılır; ortaya, tavanı gördüğü ilk yerde çıkar.
- **Alçakta kalan kalkışı tamamlar:** DJI 1 m'nin altında bıraktıysa (`LOW_M`) drone sandalyelerin ve masaların
  arasındadır. ICL'in salonunda 0,6 m'den taradı, gidecek yer bulamayıp hemen indi. Şimdi keşifte ilk taramadan sonra
  olduğu yerde 1,2 m'ye çıkar (`LAUNCH_M`; DJI'ın olağan kalkışı) ve çevresine o yükseklikten bir kez daha, düz ve yukarı
  bakar (~1 dakika). Tek turluk bakış denendi, yetmedi: 0,5–0,8 m ötede görülmemiş bir halka kalıyor, drone yine
  sıkışıyor. Tam üstünü göremediği hâlde çıktığı tek yer burasıdır: pilot kalkıştan önce "üstü açık" demişti. Drone'u
  pilot kaldırdıysa soru sorulmadığı için çıkmaz.
- **İniş için üç koşul:** kendisi kalkmış olmalı, haritaya göre kalktığı yerin 35 cm yakınına dönmüş olmalı, altındaki
  yüzey zemin olmalı (altimetre − ToF, izlenen zeminden 0,3 m'den az ayrılıyorsa). Biri tutmazsa havada bekler. Pilot
  devraldıysa, emniyet durdurduysa ya da bağlantı koptuysa kendiliğinden inmez. Bağlantının kestiği görev aynı kiple
  sürdürülünce kalkışı kendisinin yaptığını hatırlar, bitince yine iner.
- **İnerken** sanal çubuk önce kapanır: sürekli giden sıfır çubuk inişi durdurabilir. DJI zemini inişe uygun bulmayıp onay
  isterse otopilot onaylamaz, pilota bırakır (L).
- **DUR düğmesi başlamış kalkışı ve inişi kesemez:** köprünün dur komutu yalnız çubuğu sıfırlar. Kesen, kumandada gazdır.

**Bakışlar** (`views`): ilk yön, drone'un o anki yönüdür. Saat yönünde 45°'de bir sekiz yön, her yönde üç bakış: aşağı
(−35°), düz (0°), yukarı (+20°; sahibinin kararı). Sıra yılan düzenindedir:

| Yön | Bakışlar |
|---|---|
| 1 (0°) | aşağı → düz → yukarı |
| 2 (45°) | yukarı → düz → aşağı |
| 3 (90°) | aşağı → düz → yukarı |
| … | … |
| 8 (315°) | yukarı → düz → aşağı |
| kapanış (0°) | aşağı (ilk bakışın tekrarı) |

İki ardışık bakışta ya yalnız yön ya yalnız eğim değişir. Böylece:

- ardışık anahtar kareler hep ortak bir görüş paylaşır: en büyük sıçrama 35°, sıçrama kuralının sınırı 45°
  ([ZINCIR](ZINCIR.md));
- yönler arası dönüş aynı eğimde, yavaş yapılır; kare seçici dönerken 15°'de bir kare alır;
- son bakış ilkinin tekrarıdır: aynı yer yeniden görülür, küçük bir döngü kapanır ([DONGU](DONGU.md)).

Toplam 25 bakış; simülasyonda bir durak ~63 s sürüyor.

**Ölçek bakışı** (`_settle`; sahibinin kararı, 2026-12-17: "ilk bayrağın doğru olduğundan emin olmak için elimizden
gelen her önlemi almalıyız"): ölçek ToF'la doğrulanana dek istasyon haritayı çizmez (ilk bayrak; [OLCEK](OLCEK.md),
[ISTASYON](ISTASYON.md)). Bu yüzden ilk taramadan önce, ölçek hazır değilse drone aşağı bakar (−35°) ve taramanın
yönlerinde 45°'de bir döner; her bakışta bir anahtar kare, her karede bir ToF ölçümü. Ölçek hazır olunca (üç ölçüm
tutunca; ilk karenin ölçümü yok, en az dört bakış) tarama başlar. Bir turda olmazsa ve ToF okuyorsa görev başlamaz,
otopilot nedeniyle bırakır ("ölçek doğrulanamadı"): taramanın aşağı bakışları aynı yerlere bakar, harita çizilmeden
görev anlamsız (2026-12-17'deki incelemede bulundu: tarama haritasız sürüyor, planlayıcı durak bulamayıp dönüyordu).
Pilot drone'u zemini gören bir yere götürüp otopilotu yeniden başlatır. ToF yoksa tarama başlar: ölçek ToF'suz hazır
olur.
Sonraki yere bakışlar ayrıca planlanmaz: her duraktaki taramanın aşağı bakışları ölçeği tazeler (sahibinin isteği:
yere bakışlar sık olmasın, vakit kaybettirmesin).

**Her bakışta:**

1. Yöne dön: dönüş hızı kalan açının 2 katı, en çok 20°/s (sahibinin sınırı 30°/s). Yöne yaklaştıkça yavaşlar,
   aşmadan durur. Yöne 2°'den yakınsa varılmış sayılır.
2. Gimbali çevir: komut bir kez gider; köprü gimbali 1 s'de döndürür. Telemetri açıyı gösterince (2° pay) ya da 3 s
   sonra geçilir.
3. Bekle: 1 s. Görüntünün gecikmesi (~0,1 s) ve seçicinin en net kareyi seçmesi (0,4 s) buna sığar. Son seçilen
   anahtar kare bu bakıştan değilse (5°'den uzaksa) seçiciden istenir, en çok 2 s beklenir. Neden: kare iki bakışın
   arasında (gimbal dönerken) alınmışsa bakışın kendisi alınmaz, sonraki dönüşle son kareden 45°'yi aşan bir sıçrama
   olur. İdeal algıyla iki odalı keşifte zincir böyle koptu (12°'de alınmış bir kareden sonra −35°'ye: 47°). Kare
   sayısına bakmak yetmedi: seçici kareye ~0,7 s geriden karar verir, dönerken çekilen kare varıştan sonra sayılıyordu.
   Sonra harita yetişene kadar: sırada 1'den çok anahtar kare varken sonraki bakışa geçilmez.

Tarama, sıra boşalınca biter.

**Denetim döngüsü:** her 0,1 s'de sırayla:

1. Pilot kumanda çubuklarından birini 0,15'ten çok ittiyse otopilot hemen bırakır. DJI sanal çubuğu kapattıysa da
   (kumandada Duraklat, eve dönüş, düşük pil; telemetride `vs.on`) bırakır: komutlar artık drone'a ulaşmaz (2026-12-18).
   Telemetri kesildikten sonra gelen ilk örnekte çubuk kapalıysa onu pilot değil köprünün bekçisi kapatmıştır: sonuç
   "telefonla bağlantı koptu" olur (`CUT`). Kopma 10 s'den kısaysa çubuk açık kalır, uçuş kendiliğinden sürer
   ([KOPRU](KOPRU.md); 2026-12-20).
2. Telemetri 1 s'den eskiyse ya da bekçinin kararı yoksa çubuk sıfır.
3. Bekçi "dur" diyorsa:
   - yalnız zincir koptuysa ("zincir"), geri bakış (zincir ilkesi, sahibinin kararı): drone bilinen bakışlara yarı
     hızda (10°/s) döner, önce son bilinen anahtar karenin bakışına (yön ve eğim), sonra taramanın ilk bakışına. Her
     birinde yönü yavaşça ±20° gezdirir: seçici yeni kareler alır, döngü kapama onları eski karelerle tanıyınca zincir
     bağlanır ve tarama kaldığı yerden sürer. Kopan parçanın kareleri beklemeden döngü adayı olur (karar 0012'nin
     güncellemesi, 2026-12-14): son bilinen bakış hemen işe yarar. 90 s'de bağlanmazsa otopilot bırakır;
   - yalnız IMU şüpheliyse ("imu") IMU sınanır (12b; sahibinin kararı, 2026-12-16). Beklemek çözmez: alarm yalnız
     yeni anahtar karelerle kalkar, duran drone kare üretmez (simülasyonda 14 dakikalık kilitlenme, 2026-12-14).
     - Sınama: gimbal −35°'ye iner, yön yarı hızda ±20° gezdirilir, her bakışta kare alınır. Aşağı bakışta Nested'in
       yön hatası hiçbir kaynakta 5°'yi aşmadı (DURUM, soru 12); yeni kareler yön denetimini geçerse alarm kalkar.
     - Alarm kalkarsa IMU sağlam, yanılan tavana bakan Nested'di: son tavan bakışına +10°'de (daha az yukarı) bir kez
       yeniden bakılır, sonra alarm geldiğindeki bakışa dönülür ve tarama sürer. Aynı tavanda alarm yinelenirse (yine
       sınanır) o tavan atlanır.
     - Sınamanın sonunda alarm sürüyorsa IMU bozuk sayılır: otopilot bırakır ("emniyet durdurdu: imu (aşağı bakışta
       da tutmadı)").
   - yalnız engel yüzündense geldiği yoldan, burnunu çevirmeden, 0,1 m/s'yle en çok 1 m geri çekilir (`_retreat`): geçtiği
     yer boştur (2026-12-19);
   - başka bir neden varsa çubuk sıfır, tarama bekler; karar düzelince sürer. 30 s'de düzelmezse otopilot bırakır
     ("emniyet durdurdu: …"), pilot devralır (12a; sahibinin onayı, 2026-12-16).
4. "yavaşla"da dönüş yarı hızda; ileride yatay hız bekçinin sınırında (0,3 m/s).
5. Yoksa taramanın sıradaki adımı.

Tarama bir üreteçtir (Python generator): her çağrıda o anın çubuk komutunu verir ve kaldığı yeri hatırlar. "dur"da
çağrılmaz, bu yüzden kendiliğinden bekler. Benzetme: kitap ayracı; okumayı bırakınca ayraç sayfada kalır.

**Durak tutma:** taramada otopilot yatay hız vermez; durağı drone'un kendi konum tutması tutar (DJI'ın görsel konumlama
sistemi). Kayma ölçülüp düzeltilmez (aşağıda, "Bilinen sınırlar").

**Keşif görevi** (`duration_s` verilince; sahibinin kararı: yalnız süre, alan sınırı yok, süre dolunca başlangıca
dönüş):

1. Bulunduğu yerde 360 tarama (iki kipte de: ilk harita). Haritada zaten görülmüş yere bakan bakış atlanır
   (`_known`: görüş alanının %20'sinden azı yeni yer gösterecekse). Neden: 19 Aralık'ta keşif on kez yeniden başlatıldı,
   her birinde 25 bakış (92 s) baştan yapıldı; son üçünde çevrenin tamamı haritadaydı. "Tarama" düğmesi hiçbir bakışı
   atlamaz. Aynı haritada yeniden başlatılan keşif önceki bakışları hatırlar (`Memory`); bağlantının kestiği keşif
   yeniden başlatılınca eski başlangıcına döner.
2. Haritanın kesiti alınır; drone'un görüş alanında kalıp bilinmeyen kalan hücreler sayılır: iki bakışta bilinmeyen
   kalan umutsuzdur (pencere, cam).
3. Planlayıcı sonraki hedefi ve yolunu verir. Hedef yoksa 5'e geçilir (yüzey turu, sonra dönüş).
   - 360 kipi: kazanç ÷ süre en iyi durak (önceki durakların 1 m yakını hariç); orada tam tarama.
   - Curious kipi: sınır kümeleri, global tur ve yerel inceltmeyle sonraki bakış; orada yalnız kümeye bakılır
     (`_gaze`): gimbal düz, yön kümeye; küme genişse yön iki ucuna süpürülür.
4. Drone yolu izler, hedefte tarar ya da bakar (2'ye).
5. **Yüzey turu** (`_detail`; 2026-12-19, iki kipte de): gezecek yeni yer kalmadıysa ama süre varsa eksik yüzeylere
   yakından bakılır: zemindeki delik, yalnız uzaktan görülmüş duvar ([PLANLAYICI](PLANLAYICI.md), 8). Her yönde iki eğim:
   −30° (zemin, eşyalar) ve 0° (duvar). Zeminin yüksekliği uçuş boyunca ToF'un gördüğü en alçak yerdir; ToF yoksa tur
   yapılmaz.
6. Başlangıca dönüş: haritada güvenli bir yolla.

Sonuç: "bitti: başlangıca dönüldü", "bitti: başlangıcın X m yakınına dönüldü" (başlangıç haritada 0,8 m kuralını
tutmuyorsa oraya en yakın güvenli yere; PLANLAYICI) ya da "bitti: konum bilinmiyor, dönülemedi".

**Yol izleme** (`_go`): gimbal −15°'ye iner (önü ve yeri görsün). Her yol noktası için:

- önce o parçanın yüksekliğine çıkılır ya da inilir (`_shift`): her parça tek yükseklikte uçulur, yükseklik yalnız drone
  dururken değişir. Fark planın anına göredir: harita dikeyde kaysa da drone kaymaz;
- sonra yerinde dönülür: kamera hep gidilen yere bakar; yöne 15°'den uzakken ilerlenmez;
- yola çıkmadan bakılır (`_blocked`): bu hızla gidilirse emniyet "dur" der miydi? Kapalıysa önce durup o yöne taze bir
  kare alınır; yine kapalıysa drone hiç gitmez, planlayıcı başka yer seçer (kapanan noktanın 0,5 m yakını sayılmaz);
- sonra ileri, sabit 0,2 m/s; yaklaşırken hız kalan yolun 0,8 katı;
- hız bir anda değil 0,2 m/s² ile değişir (`_ease`); emniyetin "dur"unda bir anda kesilir;
- yöndeki sapma dönüş hızıyla düzeltilir; nişan, yol çizgisinin en az 0,6 m ilerisidir: noktanın dibinde burun sağa
  sola dönmez;
- varış noktanın kendisine değil **hizasına** bakar: 0,15 m kalınca ya da geçilince sonraki parçaya geçilir. Önceden
  noktayı az geçen drone geri dönüyordu; gerçek uçuşta bir noktanın çevresinde 13 s döndü (2026-12-19);
- harita geride kalırsa yavaşlar, iki kare daha birikirse durur (`_pace`); dönüş de böyle;
- **yerinden emin değilse gitmez** (2026-12-19): son karenin hükmü "şüpheli" ise ya da zincir koptuysa drone durur ve
  yeniden bakar; üç bakışta düzelmezse o yol bırakılır. Önceden yola devam ediyordu: sahibinin şato denemesinde
  istasyonun sandığı yer 2,9 m geride kalmıştı (haritadaki kamera konisi), drone duvarın dibine dek düz gitti.

İlk gerçek uçuşta (2026-12-18) hız 0,3 ile 0 arasında gidip geliyordu (sahibi: "%100 gaz veriyor ardından çok
hızlandığını fark edip %0 a çekiyor"). Neden bir kısır döngüydü: giderken "dur" geliyor, durunca tehlike kalkıyor,
otopilot aynı yere yeniden gidiyordu.

**Neden 0,2 m/s?** (sahibinin sorusu, 2026-12-19: "0,5 m/s belki?"; `data\araclar\oda_hiz_20261219\`.) Sınırı fren değil
haritanın gecikmesi koyar. İlk gerçek uçuşta drone "dur"dan sonra 0,6 s'de, ~9 cm'de durdu; ama bir kare haritaya ortanca
1,6 s, %90'ı 3,1 s sonra girdi. Benzetme: sisli yolda hızı fren değil görüş belirler.

| Seyir hızı | Harita yeni bir engeli görene dek yol | Yolun açık sayılması için önde | 1 m'yi |
|---|---|---|---|
| **0,2 m/s** | 32–62 cm | 56 cm | 5 s'de |
| 0,3 m/s | 48–93 cm | 68 cm | 3 s'de |
| 0,5 m/s | 80–155 cm | 93 cm | 2 s'de |

Kazanç küçük: keşfin dörtte biri gidiş, gerisi dönüp bakmak. Replica dairesinde, Nested'le (yalnız fikir verir): 0,2'de üç
koşu 194–211 s, 0,3'te 190 s, 0,5'te 140 ve 150 s. 0,5'te drone yolların çoğunda ~0,3'e ancak çıktı (duraklar 2–3 m arayla);
9 m'lik yolda ~25 s kazandırdı. Hiçbirinde çarpma yok; haritanın hatasında hıza bağlı bir fark görülmedi. 0,5'in bir
koşusunda dönüş yolu bulunamadı, drone başlangıcın 3,4 m ötesinde durdu (tek koşu: hızdan olduğu söylenemez).
Plan: ikinci uçuş 0,2 ile; düzeltmeler tutarsa 0,3, sonra daha hızlısı. Değişen tek sayı `planner.SPEED_MPS`.

**Yön** (2026-12-19): burnun yönü haritanın eksenlerinden, gimbalden okunur (`Telemetry.heading`; [ILETISIM](ILETISIM.md),
"İki kuzey"). Gövdenin yönüyle aradaki açı uçuştan uçuşa rastgele; ilk gerçek uçuşta 78°'ydi ve Keşif seçtiği noktaların
yanına gitti. Simülasyonda iki yön eşit olduğu için görünmemişti; testlerde artık 77° kayık.

**Şimdiki yer** (`_where`): `Status.position`; harita kareyi geriden işlediği için istasyon son bilinen yere o andan beri
alınan yolu ekler ([ISTASYON](ISTASYON.md)). Benzetme: denizcinin parakete hesabı.

**Planlama** ayrı iş parçacığında (`_think`): hesap sürerken drone durur, çubuk komutu kesilmez.

**Bırakırken** (bitince, pilot devralınca, hata olunca): çubuk sıfır, `vs_disable` (kumanda drone'u yeniden yönetir),
emniyet bekçisi elle kipe döner.

**Emniyetle birlikte:** otopilot uçarken bekçi otonom kiptedir: "dur" kararında köprüye bir kez dur komutu yollar
([EMNIYET](EMNIYET.md)). Köprünün dur komutu çubuğu sıfırlar ama sanal çubuğu kapatmaz; otopilot da "dur" sürdükçe sıfır
yollar.

Seçilmeyen yol: durakta sürekli dönmek (ör. 20°/s'de üç tam tur, her turda bir eğim). Yönler arası geçişte eğim
değişmediği için ardışık kareler daha uzak düşüyordu: 7a'daki denemede zincir bir kez koptu. Yılan düzeninde kopmadı
(aşağıda, "Testler").

**Ortadan uçuş** (`_shift`; sahibinin kuralı, 2026-12-23: "tavanla zeminin her zaman tam ortasında durmaya çalışacak …
avize vb engellere göre de konum almalı"): hangi yükseklikte uçulacağını planlayıcı seçer, altındaki yüzeyle (zemin ya da
eşya) üstündekinin (tavan ya da avize) ortasını ([PLANLAYICI](PLANLAYICI.md), 2). Otopilot yol parçasının başında durur, en
çok 0,2 m/s'le o yüksekliğe gelir, sonra gider. Süresinde varamazsa ya da altimetre yoksa yol bırakılır, bulunduğu
yükseklik tutulur. Zeminin yüksekliğini de otopilot verir (`_floor`: altimetre − ToF; ToF yoksa yükseklik hiç değişmez).

**Yüksekliği tutmak** (`_climb`, `_level`; 2026-12-20): otopilot seçilen yüksekliği kendisi tutar. Önceden dikey çubuk hep
sıfırdı, yükseklik DJI'a bırakılıyordu. İkinci akşam sahibi iki kez devraldı, çünkü drone **kendiliğinden alçalıyordu**:

| Devralma | Altimetre | Haritadan | Ne oldu |
|---|---|---|---|
| Son uçuş, 5:48 | 0,5 → 0,2 m | 21 cm indi (2,5 s'de) | Masanın kenarında dururken altındaki ölçüm 0,7'den 1,3 m'ye **yavaşça** büyüdü |
| İkinci uçuş, 10:01 | 1,1 → 0,6 m | 47 cm indi (30 s'de, dört kademe) | Aynı masanın kenarında dört kez |

DJI yüksekliği alttaki yüzeye bakarak tutuyor. Yüzey bir anda değişince (14 geçiş) yanılmıyor; yavaş değişince "yükseldim"
sanıp alçalıyor, sonra geri çıkmıyor, kendi dikey hızı da 0 görünüyor. Artık otopilot **yerden yüksekliğini** korur:

1. Başlarken altimetreyi not eder; 7 cm'den çok ayrıldıysa en çok 0,2 m/s'le geri çıkar ya da iner. Emniyet "alçak" diyorsa
   inmez.
2. Zemini altimetre − ToF'tan bilir. Zemin azar azar değişiyorsa (yokuş, ya da altimetrenin kendisi kayıyor) yükseklik de
   onunla değişir. Altına birden masa girerse ya da önü birden uçurum olursa değişmez.
3. **Haritaya bakmaz.** İlk sürüm haritadaki yüksekliği tutuyordu: bahçede gerçek motorla harita dikeyde kaydı, drone da
   onunla 0,9 m indi. Gerçek uçuşta altimetre 14 dakikada 0,4 m kaydı; onu da 2. madde düzeltir.

| Durum (testlerde, 0,1 m'lik basamaklarla) | Yerden yüksekliği 1,4 m'den ne kadar ayrıldı |
|---|---|
| Kendiliğinden 2 s'de 30 cm iniş | En çok 25 cm, sonra ±11 cm |
| %10 yokuş, 1 m yukarı ya da aşağı | ±15 cm |
| Altına masa girmesi, 2 m'lik uçurum | ±10 cm |
| Altimetrenin 14 dakikada 0,4 m kayması | ±15 cm |

Kayıtta: ikinci uçuşta ilk "yukarı" komutu sahibinin devralmasından 29 s önce, drone 10 cm inmişken giderdi; son uçuşta
alçalma hızlıydı, 0,2 s önce. Altimetre 0,1 m'lik basamakla okuduğu için ~15 cm'lik iniş yine görülebilir; sonra çıkar.
15 cm'i aşan sapma günlüğe `yükseklik` diye yazılır.

**Açık alan** (2026-12-20; gerçek yerlerin sahnelerinde, Nested'le bulundu). Telemetride GPS varsa otopilot açık alanda
sayılır:

1. **Yukarı bakılmaz.** Yukarı bakan karede çoğunlukla gök var, Nested tutunacak yüzey bulamıyor, zincir kopuyor.
   Bahçede yerinde tarama, aynı 8 yön: −35/0/+20° ile 4, −35/0/+10° ile 2 kopma, −35/−10° ile hiç. Tarama 17 bakış.
2. **Taramadan sonra 0,3 m alçalınır** (`_lower`). Yukarı bakılmayınca drone'un hemen üstündeki bant yakın çevrede
   görülmemiş kalıyor; emniyet o banda da baktığı için her yol "bilinmeyen" diye kapanıyordu. Altı görüldü: bant kadar
   inince uçulacak yerin tamamı görülmüş olur. Benzetme: alçak tavanlı bir yerde başını eğip gördüğün yerden yürümek.
   Odada ve üstü zaten biliniyorsa inmez; emniyet "alçak" derse yarıda kalır.

**Dönüş yolu kapanırsa** (2026-12-20): drone eskiden orada bitiriyordu (köyde başlangıca 10 m kala; gerçek uçuşta 2,4 m).
Artık kapanan yerin 0,3 m yakınını atlayan yeni bir yol ister, en çok 5 kez. Her kapanmanın nedeni günlükte (`why`:
"engel 0,24 m" ya da "bilinmeyen 0,11 m").

## Önemli işlevler

- `views(start_deg, headings, pitches)`: bir duraktaki bakışlar, sırasıyla (yön, eğim).
- `Autopilot(station, watch, link, headings=8, duration_s=None, mode=FULL, journal=None, turn_dps=TURN_DPS)`; kipler
  `FULL` ("360") ve `CURIOUS` ("curious"); `turn_dps` dönüşün en yüksek hızı (hatanın dönüşle değişimini ölçen
  simülasyon koşuları için; [SIMULASYON](SIMULASYON.md), "Hatanın analizi"), sahibinin sınırını aşarsa `ValueError`:
  - `start()`, `stop()`;
  - `done` (olay), `result`, `state` (arayüz için kısa durum), `views_done`, `relinks`, `stops` (taranan durak).
- `_explore`, `_gaze`, `_detail`, `_go`, `_where`, `_remember`: keşif görevi, kümeye bakış, yüzey turu, yol izleme, şimdiki
  yer, geçilen yol (ve zeminin yüksekliği).
- `_blocked`, `_pace`, `_ease`, `_retreat`, `_think`: yol açık mı, haritaya göre hız, rampa, geri çekilme, planlama.
- `_takeoff`, `_unready`, `_land`: kalkış, kalkışa engel var mı, iniş.
- `_shift`, `_climb`, `_level`, `_floor`: yüksekliği değiştirmek, tutmak; planın sorulduğu yükseklik; zemin.
- `Autopilot._fly`: denetim döngüsü; emniyet, pilot, telemetri.
- `_scan`, `_turn`, `_aim`, `_look`, `_relink`: taramanın adımları (üreteç).
- `_slow`: "yavaşla"da dönüş yarı hızda, yatay hız bekçinin sınırında.
- `Link`: köprüye giden yolun arayüzü (`kasif.live.LiveSource` uyar).
- Simülasyonda uçtan uca: `kasif.sim.run.fly` (`scan` tek tarama), `python scripts/simulasyon.py --tarama [--ideal]`,
  `--kesif DAKİKA [--sahne replica] [--kip 360|curious|brave] [--yerden]`
  ([SIMULASYON](SIMULASYON.md)).

## Ayarlar

Kodda sabit; hepsi başlangıç değeri, veriyle iyileşir.

| Ad | Değer | Neden |
|---|---|---|
| `PITCHES` | −35°, 0°, +20° | Aşağı −30…−45°; yukarı +20° (sahibinin kararı: pervane görüntüye girmiyor) |
| `OUTDOOR_PITCHES` | −35°, −10° | Açık alanda (GPS varken): +20° yalnız göğü görüyor, zincir orada kopuyor. Tarama 25 yerine 17 bakış |
| `HEADINGS` | 8 | 45°'de bir yön |
| `TURN_DPS` | 20°/s | Seçici 30°/s'den hızlıda kare almaz; analiz koşuları `turn_dps`'le değiştirir |
| `TURN_LIMIT_DPS` | 30°/s | Sahibinin sınırı (otonomi planı) |
| `STOP_S` | 30 s | Zincir dışı "dur" bu kadar sürerse otopilot bırakır; geçici nedenler (telemetri, engel) bundan kısa sürer |
| `TURN_GAIN` | 2 1/s | Dönüş hızı = kalan açı × 2: yaklaşınca yavaşlar |
| `HEADING_TOL_DEG`, `PITCH_TOL_DEG` | 2° | Varıldı sayılır |
| `TURN_SLACK_S` | 5 s | Dönüş, kalan açının en yüksek hızla süresinin 2 katı + bu kadar etkin sürede bitmezse drone komuta uymuyor (`StuckError`): otopilot bırakır. "Dur"da beklenen süre sayılmaz |
| `AIM_S` | 3 s | Gimbal varmazsa beklenmez |
| `DWELL_S` | 1 s | Seçici o bakışın karesini alsın |
| `KEYFRAME_S`, `KEY_TOL_DEG` | 2 s, 5° | Son anahtar kare bu bakıştan değilse (5°'den uzak) seçiciden istenir, en çok 2 s beklenir |
| `QUEUE_MAX` | 1 | Harita geride kalırsa beklenir |
| `PERIOD_S` | 0,1 s | Köprünün bekçisi 0,5 s çubuk gelmezse drone'u durdurur |
| `TELEMETRY_STALE_MS` | 1000 ms | Telemetri bundan eskiyse çubuk sıfır |
| `PILOT_STICK` | 0,15 | Pilotun devralması (DJI'ın ölü bölgesi 0,05) |
| `RELINK_S` | 90 s | Zincir koptuktan sonra yeniden bağlanma beklemesi |
| `SWEEP_DEG` | 20° | Geri bakışta ve IMU sınamasında yön bu kadar sağa ve sola gezdirilir (seçici 15°'de bir kare alır) |
| `PROBE_PITCH` | −35° | IMU sınamasının eğimi: aşağı bakışta Nested'in yön hatası 5°'yi aşmadı |
| `RELOOK_PITCH` | +10° | Sınama geçince tavana bu eğimde bir kez yeniden bakılır (sahibinin kararı, 2026-12-16) |
| `CRUISE_MPS` | 0,2 m/s | Sabit seyir hızı (sahibinin isteği; sınırı 0,3) |
| `RAMP_MPS2`, `RAMP_DPS2` | 0,2 m/s², 40°/s² | Hız ve dönüş rampası |
| `MARGIN_M` | 0,1 m | Yol, emniyetin "dur" eşiğinden bu kadar önce kapanmış sayılır (dolu kutuya) |
| `RETREAT_M`, `RETREAT_MPS`, `RETREAT_S` | 1 m, 0,1 m/s, 15 s | Geri çekilme |
| `TRAVEL_PITCH` | −15° | Giderken gimbal: önü ve yeri görsün |
| `FACE_DEG` | 15° | Gidilecek yöne bundan uzaksa önce yerinde dönülür |
| `DOUBTS` | 3 | Yer şüpheliyken bu kadar yeni bakışta düzelmezse yol bırakılır |
| `DETAIL_PITCH`, `DETAIL_LOOKS` | −30° (ve düz), 2 | Yüzey turunda her yöndeki eğimler; bu kadar bakışta yüzeyi çıkmayan yer bırakılır |
| `ARRIVE_M`, `SLOW_GAIN` | 0,15 m, 0,8 1/s | Yol noktasının hizasına varış; yaklaşırken yavaşlama |
| `AIM_M` | 0,6 m | Yol çizgisinde nişan alınan en yakın nokta |
| `AIM_STEP_DEG` | 40° | Gimbal bundan çok dönecekse yarı yolda da bakar: 45°'yi aşan sıçramada zincir kopar |
| `KNOWN_SHARE` | 0,2 | Bundan az yeni yer gösterecek bakış keşfin ilk taramasında atlanır |
| `LEVEL_TOL_M`, `LEVEL_GAIN`, `LEVEL_MPS`, `LEVEL_S` | 0,07 m, 1 1/s, 0,2 m/s, 0,5 s | Yükseklik tutma: payı, düzeltme hızı ve sınırı, süzme |
| `SLOPE_M`, `SLOPE_SHARE` | 0,3 m, 0,05 | Zemin bundan az değişiyorsa eğimdir, izlenir; birden yükselen eşyadır |
| `FURNITURE_M` | 1 m | Bundan çok alçalan yüzey eşyanın kenarı değil uçurumdur: zemin sayılmaz |
| `BOLD_MARGIN_M` | 0,03 m | Brave'de `MARGIN_M`'nin yerine |
| `LID_SHARE` | 0,3 | Üstteki bandın bu kadarı görülmediyse açık alanda alçalınır |
| `END_M` | 0,5 m | Yolun sonuna bu kadar kala önü kapanırsa varılmış sayılır |
| `RETURN_TRIES`, `SHUT_AHEAD_M` | 5, 0,4 m | Dönüş yolu kapanınca yeniden planlama |
| `TAKEOFF_S`, `LAND_S` | 30 s, 40 s | Kalkış ve iniş bu sürede bitmezse otopilot bırakır (gerçekte 3,5 s ve 1,3 m'den 8 s) |
| `LOW_M`, `LAUNCH_M` | 1,0 m, 1,2 m | Kendi kalkışı ilkinin altında bittiyse ilk taramadan sonra ikincisine çıkar |
| `SWEEP_S` | 5 s | Kalkıştan sonra gimbal taramasının bitmesi ([FARK](FARK.md), "Faz 6") |
| `LET_GO_S`, `REFUSAL_S` | 1 s, 1 s | Sanal çubuğun kapanması; DJI'ın ret nedeninin gelmesi (ayrı bir olayda gelir) |

## Hata durumları

- Telemetri yoksa başlamaz: "drone uçmuyor ya da telemetri yok".
- Kalkamazsa nedenini yazar, drone yerde kalır: "kalkmadı: …" (pil az, görüntü gelmiyor, harita durdu, kumandanın çubuğu
  itili ya da DJI'ın reddi). Kalkış 30 s'de bitmezse: "kalkış bitmedi".
- İniş yarım kalırsa drone havadadır, inişi pilot yapar: "…; altında zemin görünmüyor, inişi sen yap (L)" ya da
  "…; iniş bitmedi: …" (DJI onay istiyor, pilot dokundu, 40 s'de inmedi, DUR'a basıldı).
- Köprü sanal çubuğu 3 s içinde açmazsa: "sanal çubuk açılamadı".
- Pilot çubuklara dokunursa: "pilot çubuklara dokundu".
- Zincir 90 s'de bağlanmazsa: "zincir bağlanamadı".
- Otopilotun kendi hatası: günlüğe yazılır, otopilot bırakır ("hata: …").

Her durumda bırakırken çubuk sıfır, sanal çubuk kapalı, bekçi elle kipte. Köprü bağlantısı koparsa köprünün kendi
bekçisi drone'u durdurur ([KOPRU](KOPRU.md)).

## Testler

- `tests/unit/test_autopilot.py` (sahte köprü, istasyon ve bekçiyle):
  - kalkış ve iniş: yerden başlayan görev kalkar, haritalama başlayınca tarar, iner; komutların sırası
    (`test_takes_off_scans_and_lands_where_it_started`); bir şey eksikse kalkmaz, "takeoff" hiç gitmez
    (`test_stays_on_the_ground_when_something_is_wrong`); DJI'ın reddi pilotun diliyle
    (`test_names_why_dji_refused_the_takeoff`); alçakta kalan kalkış ilk taramadan sonra tamamlanır
    (`test_a_low_takeoff_is_finished_after_the_first_scan`); pilot kalkışta dokunursa bırakır; yalnız kendi kalktıysa, başlangıçtaysa ve
    altında zemin varsa iner (`test_lands_only_where_it_took_off_and_over_the_floor`); yarım kalan iniş pilota bırakılır,
    onay hiç yollanmaz (`test_leaves_an_unfinished_landing_to_the_pilot`);
  - yükseklik: her parçanın yüksekliğine parçadan önce gelinir (`test_go_takes_the_height_of_each_leg_before_flying_it`);
    varılamayan yükseklik yolu bırakır (`test_a_height_it_cannot_reach_ends_the_leg`); çıkarken "dur" gelirse olduğu
    yerde durur (`test_danger_stops_a_climb_where_it_is`);
  - bakışların sırası: 25 bakış, yılan düzeni, ardışık bakışta yalnız yön ya da yalnız eğim değişir, son bakış ilkinin
    tekrarı;
  - dönüş kısa yoldan ve sınırın içinde (170°'den −170°'ye saat yönünde);
  - dönüş hızı düşürülebilir (10°/s), sahibinin sınırını (30°/s) aşamaz;
  - düzelmeyen "dur" (engel) süre dolunca otopilotu bırakır: çubuk hep sıfır, sonunda sanal çubuk kapanır;
  - ölçek bakışı (`test_scale_look_comes_before_the_scan`): ölçek doğrulanmadıysa sanal çubuktan sonraki ilk iş
    gimbali −35°'ye indirmek; ölçek üçüncü anahtar karede hazır olunca üç bakışla biter, tarama 25 bakışla sürer.
    Ölçek hazırsa bakılmaz (`test_scan_flies_every_view_then_hands_back_control`). Bir turda doğrulanmazsa: ToF
    okuyorsa görev başlamaz, otopilot bırakır; ToF yoksa tarama 25 bakışla sürer
    (`test_unconfirmed_scale_with_tof_hands_back_control`);
  - dönüşe uymayan drone: dönüş 90°/20°/s × 2 + 5 s'lik etkin sürede bitmeyince `StuckError`; otopilot nedeniyle
    bırakır, sanal çubuk kapanır (`test_turn_gives_up_when_the_drone_does_not_turn`, `test_stuck_hands_back_control`);
  - IMU şüphesi (12b): sınama gimbali −35°'ye indirir, yönü yarı hızda ±20° gezdirir; geçince son tavana +10°'de bir
    kez yeniden bakılır, alarmdan önceki bakışa dönülür, aynı tavanda ikinci kez bakılmaz; alarm kalkınca tarama
    sürer (25 bakış), kalkmazsa otopilot bırakır (`test_imu_probe_looks_down_and_sweeps`,
    `test_after_the_probe_the_ceiling_is_relooked_lower_once`, `test_imu_alarm_that_clears_resumes_the_scan`,
    `test_imu_alarm_that_persists_hands_over`);
  - gimbal komutu bir kez gider; varmayan gimbal beklenmez;
  - harita geride kalınca beklenir; son anahtar kare bu bakıştan değilse (gimbal dönerken 12°'de alınmış) seçiciden
    istenir, bu bakıştansa istenmez;
  - tam tarama: her bakış, 17 gimbal komutu, yalnız dönüş (durak yerinde), sonunda `vs_disable` ve elle kip;
  - "dur" (engel) ve eski telemetride çubuk sıfır, tarama ilerlemez; düzelince sürer;
  - pilot devralır;
  - zincir koptu: önce son bilinen bakışa, sonra taramanın ilk bakışına yarı hızda döner, her birinde yönü ±20°
    gezdirir; bağlanmazsa bırakır, bağlanırsa tarama sürer;
  - "yavaşla"; uçmayan drone ve açılmayan sanal çubuk;
  - sahte drone'un gövdesi haritadan 77° kayık: yol izleme, dönüş ve tarama yine hedefe varır (eski davranış üç testte
    kalır);
  - yol izleme: her yol noktasına önce yerinde döner, sonra sabit 0,2 m/s ile gider; harita geride kalınca yavaşlar, durur;
  - geçilen yol noktasına dönülmez (`test_go_does_not_turn_back_to_a_waypoint_it_passed`);
  - kopan bağlantı Duraklat'tan ayrılır, kısa takılmadan sonra uçuş sürer
    (`test_a_lost_link_is_told_apart_from_the_pause_button`);
  - yeniden başlatılan keşif yalnız bakılmamış yönlere bakar, tam turda kapanış bakışı kalır
    (`test_restarted_exploration_looks_only_where_the_map_is_empty`);
  - yer şüpheliyken gidilmez: durup yeniden bakar, düzelince sürer, düzelmezse yolu bırakır
    (`test_go_does_not_fly_on_a_doubtful_place`);
  - rampa; "dur"da hızın bir anda kesilmesi; kapalı yolda hiç gitmeden dönüş (önce bir taze bakış); engelden geri çekilme;
    planlama sürerken çubuğun kesilmemesi;
  - süre: başlangıç 10 m uzakta ve kalan süre dönüşe yetmiyorsa tarama ilk bakıştan önce kesilir.
- `tests/integration/test_sim_scan.py`: sanal köprü, istasyon (ideal algı), bekçi ve otopilot birlikte, kutu odada:
  - tek yönde üç bakış: zincir tek parça, emniyet olayı yok, harita gerçek yüzeyde, günlükler yazılır;
  - yerden: kalkar, tarar, iner; harita inerken de çalışır, çarpışma yok (`test_from_the_ground_and_back`);
  - tam tarama (yavaş test, ~1 dk): 25 bakış, zincir tek parça, döngü kapanır;
  - keşif, iki odalı sahnede, 150 s (yavaş test): ilk taramadan sonra hiçbir durağa süre yetmez, drone başlangıçta
    kalır, "başlangıca dönüldü";
  - curious kipi, iki odalı sahnede, 200 s (yavaş test): ilk taramadan sonra sınır kümelerine bakar (ya da süre
    yetmez), başlangıca döner, çarpışma yok.
- Simülasyon koşuları (2026-12-14; ölçüler yalnız fikir verir; kutu oda ve iki oda yapay sahnelerdi, 2026-12-19'da
  kaldırıldı):

  | Sahne, algı | Sonuç | Süre | Anahtar kare | Zincir | Döngü | Haritanın gerçek yüzeye uzaklığı |
  |---|---|---|---|---|---|---|
  | Kutu oda, ideal | 25 bakış | 63 s | 34 | tek parça | 1 | ortanca 0,1 cm, %90 2,2 cm |
  | ICL oturma odası, ideal | 25 bakış | 63 s | 34 | tek parça | 1 | ortanca 0,3 cm, %90 3,1 cm |
  | ICL, Nested; pencerenin dışı siyah | 21 bakış, sonra zincir koptu | 93 s | 33 | 2 parça | 0 | ortanca 12,9 cm, %90 35,1 cm |
  | ICL, Nested; dış gök ve tuğla | 25 bakış | 69 s | 36 | tek parça | 1 | ortanca 12,4 cm, %90 48,9 cm |
  | İki oda, ideal; 8 dk keşif | 2 durak, başlangıca dönüldü | 186 s | 95 | tek parça | 8 | ortanca 2,3 cm, %90 20,3 cm |

  **İki kipin karşılaştırması** (yapay iki oda, ideal algı, 8 dakikalık bütçe, 2026-12-14; aynı kod sürümü):

  | | 360 | Curious |
  |---|---|---|
  | Bitiş | başlangıca dönüldü, 409 s | başlangıca dönüldü, 260 s |
  | Durak ya da bakış | 4 tam tarama | 1 tam tarama + 6 bakış |
  | Yol | 9,4 m | 12,6 m |
  | Bilinen alan | 51,6 m² | 53,8 m² |
  | Kapsama: 60 / 120 / 180 s | 26 / 37 / 48 m² | 26 / 48 / 51 m² |
  | Zincir | 2 kopma, ikisi de geri bakışla bağlandı | tek parça |
  | Emniyetin "dur" komutu | 7 | 15 |
  | Haritanın gerçek yüzeye uzaklığı | ortanca 2,7, %90 21,7 cm | ortanca 2,4, %90 10,7 cm |

  Curious aynı alanı daha kısa sürede taradı. 360'taki iki kopma bakışta kare alınıp alınmadığının kare sayısıyla
  ölçülmesindendi (yukarıda, "Her bakışta"); bu koşudan sonra düzeltildi. "Dur" komutlarının çoğu yolda bilinmeyenin
  kıyısındandı: giderken kamera önün üstünü görmüyor, emniyet o kıyıyı engel sayıyor (DURUM, soru 8).

  **Son kodla yeniden** (bakış temelli kare denetimi; aynı sahne ve bütçe):

  | | 360 | Curious |
  |---|---|---|
  | Bitiş | 412 s, başlangıca dönüldü | 186 s, başlangıca dönüldü |
  | Durak ya da bakış | 4 tam tarama | 1 tam tarama + 4 bakış |
  | Yol | 12,6 m | 3,2 m |
  | Bilinen alan | 53,5 m² | 45,8 m² |
  | Kapsama: 60 / 120 / 180 s | 26 / 36 / 49 m² | 26 / 32 / 46 m² |
  | Zincir | tek parça, 14 döngü | tek parça, 7 döngü |
  | Emniyetin "dur" komutu | 0 | 6 |

  360'ta zincir artık kopmadı. Curious bu kez kuzeydeki odaya girmedi: bakışlar güneydeki odadan geçişe doğruydu,
  kuzeydeki odanın uzak duvarı oradan 6 m'den uzaktı. Harita 6 m'den uzak derinliği işlemediği için o ışınlar boyunca
  boşluk da işlenmedi, hücreler iki bakışta bilinmeyen kalıp umutsuz sayıldı ve keşif bitti. 360 kipinde tam taramanın
  yan duvarlara giden ışınları kuzeydeki odanın önünü bilinir kıldığı için drone oraya girebildi. Önceki curious koşusu
  (53,8 m²) bakışlarını geçişe daha yakından yaptığı için girebilmişti. Yani curious, uzak yüzeylerde boşluğu işlemeyen
  harita kuralına daha duyarlı (DURUM, soru 9). Ölçüler yalnız fikir verir; tek sahne, iki koşu.

  **ICL odasında keşif** (5,5 × 9 m, eşyalı; 360 kipi, 8 dakika): ideal algıyla 2 durak, sonra konum 34,5 cm aşağı
  kaydı ve başlangıca dönüş yolu bulunamadı. Neden: ikinci durak 0,54 m'lik bir eşyanın üstündeydi; ölçek modülü
  eşyanın üstündeki ToF'u zemin saydı, yükseklik çapası döngü kapanınca drone'u o kadar indirdi (DURUM, soru 10).
  Nested'le ilk taramadan sonra durak bulunamadı: sahte yakın engeller güvenli hücreleri azaltıyor (7d).

  İlk iki odalı keşif (360, umutsuz hücre kuralı tek bakışken): ilk durak güneydeki odada; planlayıcı geçişin 1,3 m
  önünü seçti (7,7 m² yeni alan, 8,7 s yol);
  oradan kuzeydeki oda göründü, durak kalmadı, drone döndü. Bilinen alan 48,5 m² (oda 5 × 9 m, duvarlar dahil);
  dronun yolu 3,9 m. İstasyonun bildiği yer gerçeğinden ortanca 1,7 cm, en çok 4 cm. Haritanın uzak yerlerindeki hata
  ölçekten: ToF'la ölçek 1,000'dan 1,022'ye kaydı. DJI ToF'u 0,1 m'lik adımlarla veriyor (sanal drone da öyle); sabit
  yükseklikte bu yuvarlama, kameranın ToF'tan 2,3 cm yukarıda olduğunun eklenmesiyle birlikte ölçeğe sabit bir sapma
  getiriyor (DURUM, 7d).

  Nested'le ilk koşuda drone üçüncü bakışta "Engel 0,01 m" ile durdu: emniyet, drone'un durduğu yerde gördüğü bölgenin
  kıyısını engel sayıyordu. Kural düzeltildi ([EMNIYET](EMNIYET.md)). İkinci koşuda zincir batıya bakan iki karede
  koptu: Nested'in pozu telemetriyle tutmadı ("yön", "dikey", "hız"), iki şüpheli kare art arda gelince çapa kalmadı.
  O bakışlar siyah çizilen pencereye ve düz duvara bakıyordu. Geri bakış 30 s'de bağlayamadı: döngünün adayı en az
  30 s önce çekilmiş olmalı (karar 0012), son bilinen kare ise birkaç saniyelikti; drone yerinde beklediği için yeni
  kare de gelmedi. İki düzeltme: sahne pencerenin dışını gök ve tuğla olarak çiziyor (ICL-NUIM'in görüntülerindeki
  gibi), geri bakış bilinen bakışlarda yönü gezdirip yeni kare üretiyor. Üçüncü koşuda zincir kopmadı. Bu koşuda
  emniyet 16 kez "yavaşla: engel" dedi: Nested'in haritasında drone'un 0,5 m yakınında sahte dolu küpler var (gerçek
  en yakın engel 1 m'den uzakta). 7d'de incelenecek.

## 25010

- **İşlevsel uygunluk:** bir durakta 24 bakış ve kapanış; zincir kopmadan (7b'nin "bitti" tanımı).
- **Güvenlik:** emniyet bekçisi her an durdurur; pilot her an devralır; bırakırken kumanda yönetir.
- **Güvenilirlik:** eski telemetride ve harita geride kalınca beklenir; zincir koptuğunda ilkeye uygun geri bakış.
- **Test edilebilirlik:** bütün mantık ekran kartısız ve gerçek drone'suz sınanır (sahte köprü, sanal köprü, ideal
  algı).

## Bilinen sınırlar

- **Durak tutma DJI'a bırakıldı:** taramada kayma ölçülüp düzeltilmez. Simülasyonda drone kaymıyor; gerçekte görsel
  konum tutma loş ve desensiz yerde kayabilir (OPTI işi, DURUM). Yol izlemede şimdiki yer haritadan ve telemetriden
  hesaplanıyor; taramada da kullanılabilir.
- **Süre:** keşifte her bakıştan önce bakılır: kalan süre başlangıca dönüşe (kuş uçuşunun 1,5 katı, 0,2 m/s) ve 30 s
  paya yetmiyorsa tarama kesilir, drone döner (`_overdue`). Dönüş yolu kuş uçuşundan çok uzunsa yine geç kalınabilir.
- **Kalkış, iniş, ortadan uçuş ve brave'in "hiç girilmemiş yer" kuralı gerçek drone'da sınanmadı** (2026-12-23; yalnız
  testlerde ve simülasyonda). Üçüncü uçuş gününde önceki sürüm aynı 107 cm'lik geçitten iki uçuşta da kendisi geçti
  ([UCUS_20261220](../raporlar/UCUS_20261220.md)).
- **DJI alttaki eşyaya kendisi de tepki verebilir.** Sahibi masaların üstünden elle geçerken, gaza dokunmadığı anlarda
  yükseklik 0,1 m içinde kaldı (eşya 0,5–1,3 m altındayken). Yüksek dolapların üstünde sınanmadı.
- **Tam üstü görülmez.** Drone ilk taramadan sonra kalkış yüksekliğinde gider, tavanı gördüğü ilk yerde (~1–2 m ileride)
  ortaya çıkar. Kendi yerinde yalnız kör cebin payı kadar (~0,2 m) oynar ([DOLULUK](DOLULUK.md)).
- İstasyon penceresinden başlatma ve bırakma var ([ARAYUZ](ARAYUZ.md)).
