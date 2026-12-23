# Emniyet denetçisi (`kasif.safety`)

## Ne için

Kâşif dronun gözü ve hafızası; yanlış bir şey görürse ya da geride kalırsa dronu tehlikeye sokabilir. Emniyet denetçisi
canlı hattın durumuna ve haritaya bakıp tehlikeyi sezer: uyarır, otonom uçuşta durdurur. PLAN'ın mimarisindeki
"Emniyet denetçisi: sağlık, uyarı, dur komutu" kutusudur; KALITE'nin emniyet hedefi: "düşük güvende, gecikmede,
bağlantı kaybında ve IMU şüphesinde dur ve uyar".

Benzetme: direksiyon eğitmeni. Öğrenci (pilot) sürerken yalnız uyarır; ama ikinci fren pedalı ondadır. Otonom uçuşta
"dur" komutunu o verir.

```mermaid
flowchart LR
    durum["Canlı hattın durumu (Status)"] --> denetci["Emniyet denetçisi"]
    harita["Harita: uzaklık ve durum sorgusu"] --> denetci
    denetci --> karar["Düzey: tamam, uyarı, yavaşla, dur + gerekçeler"]
    karar --> arayuz["Arayüz: pilota gösterilir"]
    karar -- "otonomda" --> kopru["Köprü: dur komutu, hız sınırı, alçalma yasağı"]
```

## Girdi ve çıktı

- **Girdi:**
  - `kasif.station.Status`: verilerin yaşı (telemetri, kare, harita, sıra), konumun yaşı, son karenin hükmü ve tutmayan
    denetimleri, seçicinin ret sayaçları, motor hataları, son telemetri (hız, ToF, batarya, uçuyor mu).
  - Haritanın sorguları (`Station.clearance`, `Station.state`): noktaların en yakın engele uzaklığı (m) ve durumu (boş,
    dolu, bilinmiyor). Koordinat doğu, kuzey, yukarı.
  - Kip: `elle` ya da `otonom`.
- **Çıktı (`Verdict`):**
  - düzey (bulguların en ağırı);
  - bulgular: her birinin düzeyi, kısa adı, pilota cümlesi;
  - otonomda: komut (`stop`), hız sınırı (m/s), alçalmaya izin.

Sıklık: 10 Hz, telemetriyle aynı. Denetçiyi bekçi (`Watch`) kendi iş parçacığında çalıştırır: pencere donsa ya da
kapansa da emniyet sürer.

## Nasıl çalışır

Her kural bir soru sorar; cevabı bir bulgudur. Kural ağırlığı dört basamak: **tamam < uyarı < yavaşla < dur**.

| Kural | Uyarı | Yavaşla | Dur |
|---|---|---|---|
| Bağlantı (telemetrinin yaşı) | 0,5 s | — | 1,5 s (köprünün bekçisi) |
| Görüntü (son karenin yaşı) | 1 s | — | 3 s |
| Harita geride (sıradaki karenin bekleyişi) | — | 2 s | 5 s |
| Konum: son bilinen yerden beri tahmini yol | hız bilinmiyorsa 5 s | 1 m | 2 m; harita durduysa |
| Konum bilinmiyor (harita var ama zincir bağlanamadı) | elle | — | otonom |
| Zincir koptu, harita durdu (canlı motor; yeniden bağlanana kadar) | elle | — | otonom |
| Engel: durma yolunda en yakın engel | yol bilinmeyen yere giriyor | 0,5 m | 0,25 m ya da yolda dolu küp |
| Refleks: son karenin gidilen yönde gördüğü yüzey (haritasız) | — | 0,5 m | 0,25 m |
| Alttaki boşluk (ToF) | 0,7 m'den alçak | — | — (otonomda alçalma yasak) |
| IMU: son 3 anahtar karenin 2'sinde yön denetimi tutmadı | elle | — | otonom |
| Batarya | %20 | — | %10 |
| Motor hatası, karanlık kare (son 2 s), şüpheli son bakış | uyarı | — | — |

- **Konumun yaşı yol olarak ölçülür, süre olarak değil.** Dron havada dururken yeni anahtar kare gelmez; konum eskir ama
  yeri değişmez. Ölçü, son bilinen karenin anından beri alınan yoldur (DJI hızının tümlevi; `Status.moved_m`).
- **Gecikme telafisi:** `Status.position` zaten şimdiki yerdir ([ISTASYON](ISTASYON.md)). Önceden yer "o anki hız × konumun
  yaşı" kadar ileri taşınıyordu: bir süre duran drone kalkınca bir anda 60 cm ileride sanılıyor, "dur" geliyor, durunca
  tehlike kalkıyor, otopilot yeniden gidiyordu (ilk gerçek uçuş, 2026-12-18: sahibinin gördüğü "%100 gaz, sonra %0").
- **Otopilot aynı soruyu yola çıkmadan sorar** (`braking`, `room`): yol kapalıysa hiç gitmez ([OTOPILOT](OTOPILOT.md)).
- **Durma yolu:** tepki süresi (1 s: hattın gecikmesi ve komutun yolu) + fren (1,5 m/s²). Saniyede 1 m giderken 1,33
  m. Yol 0,2 m arayla örneklenir; her noktanın en yakın engele uzaklığına bakılır.
- **Bilinmeyen yer engel sayılır** (Faz 4c), ama yalnız gidilen yolda. Haritanın uzaklık sorgusu bilinmeyen ve dolu
  küpe 0 verir; görülen boşluğun kıyısı da engeldir. Bu yüzden "engel" bulgusu yalnız boş noktaların uzaklığına bakar;
  bilinmeyen yere girmek ayrı bir "uyarı"dır (önce oraya bakılmalı).
- **İleti neyin yakın olduğunu söyler** (2026-12-22): en yakın şey dolu küp değil görülmemiş yerse pencere "Görülmemiş
  yer 0,22 m'de: dur" yazar, "Engel" demez. Davranış aynıdır (ikisinde de durulur). Üçüncü gerçek uçuşta (2026-12-20)
  brave üç kez "Engel 0,22–0,24 m" ile durdu; uçuş yeniden kurulunca en yakın dolu küp üçünde de 0,66–0,78 m'deydi
  (masaların üstü 0,6 m aşağıda), yakın olan görülmemiş yerdi.
- **Durulan noktada kıyı sayılmaz, yalnız dolu küpler** (2026-12-14): kamera yalnız önünü görür; yerinde dönen drone
  gördüğü bölgenin kıyısında durur, arkası hiç görülmemiştir. Kıyı orada da engel sayılınca simülasyonda otopilot
  üçüncü bakışta "Engel 0,01 m" ile durdu ve ilerleyemedi; en yakın dolu küp 0,8 m'deydi. Bilinmeyen yer ancak oraya
  gidilirse tehlikedir: durma yolunun ilerisindeki noktalarda kıyı engel sayılmaya devam eder (`Station.clearance`'ın
  `shore` seçeneği).
- **Yolda kıyı yalnız uçuş bandında** (sahibinin kararı ve şartı, 2026-12-14): giderken kamera önü ve yeri görür,
  önün üstünü görmez. Kıyı her yönde sayılınca drone yeni bir bölgeye girerken dur-kalk yapıyordu (iki odalı keşifte
  5 s'de 5 kez "dur: engel 0,20–0,25 m"; gerçek engel 1 m'den uzaktaydı). Artık yolun noktalarında kıyı yalnız
  noktanın yüksekliğinin ±0,3 m'sinde sayılır (`shore_band_m`; `clearance`'ın `band` seçeneği); dolu küpler her
  yönde. Bant dronun boyunu ve DJI'ın konum tutmasının (OPTI) kendiliğinden inip çıkmasını kapsar: sahibinin
  uyarısı, "düz gidiyoruz" sanırken drone yükselip alçalabilir. OPTI ölçülünce ayarlanır; sınır değerleriyle
  simülasyonda sınanır.
- **Görülmemiş yer yalnız yatay gidişte durdurur** (2026-12-23): kamera drone'un tam üstünü göremez, yükselen drone'un
  üstü hep görülmemiştir. Dikey hız da yola katılınca drone, kendiliğinden alçalıp eski yüksekliğine dönerken bile
  duruyordu (simülasyonda bir keşifte 9 kez). Artık yükselirken yalnız dolu küpler, yani gerçekten görülmüş tavan ve
  avize durdurur; aynı anda yatay da gidiyorsa görülmemiş yere drone'un şimdiki yüksekliğinde bakılır. Çıkılacak
  yüksekliğin görülmüş olmasını planlayıcı sağlar: sütununu görmediği yerde yükseklik değiştirmez
  ([PLANLAYICI](PLANLAYICI.md), 2). Emniyet zayıflamadı, soru doğru yere taşındı.
- **Refleks** (2026-12-19; `Station.ahead`, `Supervisor._reflex`): engel kuralının haritasız hâli. Son karenin kendi
  derinliğinde, gidilen yönde drone'un geçeceği koridorda (0,7 m geniş, 0,5 m yüksek) ilk yüzeye bakılır; kareden beri
  alınan yol ve durma yolu düşülür; aynı eşikler. Benzetme: haritaya bakarak yürürken başını kaldırıp önüne de bakmak.
  Neden: yer yanlış sanılırsa harita duvarı başka yerde gösterir. Sahibinin şato denemesinde (2026-12-19) istasyonun
  sandığı yer 2,9 m yanlıştı; harita "önün açık" dedi, drone duvarın 39 cm yakınına gitti. Refleks yere bakmaz, yalnız
  kameranın gördüğüne bakar. Sınırı: kamera gidilen yöne bakıyorsa işe yarar (otopilot giderken hep öyle).
- **DJI'ın refleksleriyle uyum** (karar 0011): DJI zemine 0,5 m kala alçalmayı durdurur, altta beliren cisimde yükselir.
  Kâşif bunlardan önce davranır: 0,7 m'de uyarır, otonomda alçalmaya izin vermez.
- **Uçmuyorken** (DJI "yerde" diyorsa) yalnız bağlantı ve batarya bakılır: masada haritanın geride kalması tehlike
  değil.
- **Haritalama kapalıyken** (pilotun düğmesi; kalkış bitene dek de; 2026-12-18) harita, konum ve engel kuralları
  işlemez: bakılacak harita yok. Tek bir uyarı bunu açıkça söyler ("Haritalama kapalı: konum ve engeller izlenmiyor"),
  bağlantı, batarya ve alttaki boşluk yine denetlenir. Yeni harita başlayınca (ilk karesi gelene dek) konum kuralı da
  susar.
- **Elle uçuşta komut yok:** pilot karar verir; DJI'ın kendi korumaları da sürer. Düzey yalnız gösterilir.

Seçilmeyen: hız sınırını engel uzaklığına göre sürekli ayarlamak (ör. uzaklık × katsayı). İki basamak (yavaşla, dur)
yetiyor ve sınanabiliyor.

## Önemli işlevler

- `Supervisor.check(status, clearance, state)`: bütün kuralları uygular, bulguları ağırdan hafife sıralar, kipe göre
  komut verir.
- `Supervisor._remember`: önceki çağrılardan sayaçları tutar (karanlık kare ve motor hatası son 2 s gösterilir; yön
  denetiminin son üç sonucu).
- `Supervisor._reflex`: son karenin gidilen yönde gördüğü yüzey (yukarıda, "Refleks").
- `Supervisor._obstacles`: durma yolu; dolu kutu, yakın engel, bilinmeyen yer. `braking`: durma yolunun noktaları; `room`:
  her noktada en yakın engel (durulan yerde yalnız dolu kutular).
- `Thresholds`: bütün eşikler tek yerde.
- `Watch`: denetçiyi ve pilot öğütlerini 10 Hz'de, arayüzden bağımsız çalıştırır; son durumu, kararı ve öğütleri tutar.
  Otonomda "dur" kararı çıkınca köprüye bir kez `stop` yollar; karar düzelip yeniden "dur" olursa yeniden yollar.
  Komut yollanamadıysa (köprü bağlı değil) tehlike sürdükçe saniyede bir yeniden dener: bağlantı dönünce ilk giden dur
  komutu olur (2026-12-11'de eklendi; önce yollanamayan komut da yollanmış sayılıyordu). Denetçinin kendisi hata
  verirse karar "dur"dur (bakamayan bekçi güvenli tarafı seçer). Karar günlüğü (`journal`): karar, bulgular, öğütler
  ya da yollanan dur komutlarının sayısı değişince bir JSON satırı (`t`, `level`, `findings`, `advice`, `command`,
  `stops`); canlı kayıtta `emniyet.jsonl` ([ARAYUZ](ARAYUZ.md)).
- Köprünün `stop`'u sanal çubuğu sıfırlar (`DroneLink.kt`): drone yerinde durur, DJI konumu tutar. Sanal çubuk
  kapalıyken (elle uçuş) etkisi yoktur; bu yüzden elle uçuşta bekçi komut yollamaz, gösterir. Bağlantı koparsa
  köprünün kendi bekçisi sanal çubuğu sıfırlar, sonra denetimi bırakır ([KOPRU](KOPRU.md)).

**Alçalırken** (2026-12-20): durma yolunun dikey parçası aşağı doğruysa sayılmaz, altı ToF izler ("alttaki boşluk").
Kamera drone'un tam altını hiç görmediği için alçalan drone "bilinmeyene" giriyor sanılıp durduruluyordu.

## Ayarlar

Eşikler `kasif.safety.Thresholds`'ta; başlangıç değerleridir (sahibinin kuralı: eşikler veriyle iyileştirilir). Uçuş
gününde gerçek değerlerle yeniden bakılacak: hattın gerçek gecikmesi (6a'nın ölçümü), DJI'ın konum tutması (OPTI;
yoldaki kıyı bandı `shore_band_m` = 0,3 m onun inip çıkmasına göre), frenin ivmesi.

## Hata durumları

- Telemetri yoksa: bağlantı kuralı "dur" der (yaş sonsuz); hız bilinmediği için konum, süreye göre değerlendirilir.
- Harita sorgusu verilmezse engel kuralı atlanır (ör. masada sınama).
- Harita iş parçacığı durduysa (`Status.error`): "dur"; konum ve engeller bilinmiyor.
- Başlangıçta, ilk kare ve telemetri gelmeden: görüntünün ve telemetrinin yaşı sonsuz, karar "dur". Doğru davranış:
  bilinmeyen durum güvenli değil. Drone yerdeyken yalnız bağlantı ve batarya bakılır; otonom kip hat sağlıklıyken
  açılır.

## Testler

`tests/unit/test_safety.py` (27 test), sahte harita sorgularıyla (kuzeyde 1 m'de duvar):
- sakin uçuşta bulgu yok; bağlantı kaybı önce uyarı sonra dur; komut yalnız otonomda;
- görüntü boşluğu ve haritanın geride kalması (otonomda hız sınırı 0,3 m/s);
- konumun yaşı yol olarak: hızla çarpılır, havada dururken bulgu yok, hız bilinmezse süreyle;
- konum bilinmiyor (elle uyarı, otonom dur), harita durdu;
- yerdeyken yalnız bağlantı ve batarya;
- karanlık ve motor hatası 2 s gösterilir;
- IMU şüphesi (3 karenin 2'sinde yön denetimi);
- ToF 0,45 m: uyarı; otonomda alçalma yasak;
- durma yolunda engel: 1 m/s'de duvara gider (dur), 0,3 m/s'de bulgu yok, duvara yakın havada (yavaşla, dur);
- gecikme telafisi: 0,4 s önceki yer duvardan 0,6 m uzak, ama kuzeye 1 m/s: şimdi 0,2 m (dur);
- refleks: harita boş dese de son karenin gördüğü yüzey durdurur; duran drone'da ve uzak yüzeyde bulgu yok;
- yükselirken üstteki görülmemiş yer durdurmaz, tavan durdurur (`test_climbing_does_not_stop_for_the_unseen_above`);
- bilinmeyen yere gidiş uyarısı; durulan yerde kıyı engel sayılmaz, gidilen yolda sayılır (yalnız uçuş bandında;
  kıyının bandın 0,29 m'si sayılır, 0,31 m'si sayılmaz: `test_submaps`); bulguların sıralanması;
- bekçi: otonomda tehlike başına bir dur komutu, elle uçuşta komut yok, bakamayan bekçi "dur" der, kendi iş
  parçacığında çalışır, yardımcıların (fark taraması) öğütlerini ekler, yollanamayan dur komutunu bağlantı dönünce
  yeniden dener, karar değiştikçe günlüğe bir satır yazar (aynı karar yinelenmez).

`tests/integration/test_safety_faults.py` (4 test), **hata enjeksiyonu** (KALITE, Emniyet): bütün hat birlikte (kare
seçici, zincir, döngü kapama, alt haritalar, bekçi), sahte motor; canlıda imzalı sahte köprü. Önce hat sağlıklı
çalışır, sonra hata sokulur; ilk "dur" kararı sokulan hatadan gelmeli:
- görüntü 3. saniyede kesilir, telemetri sürer: önce uyarı, sonra "dur"; dur komutu imzalı bağlantıdan köprüye gider,
  köprü onaylar; tehlike sürerken yinelenmez;
- köprü kapanır: 1,5 s sonra "dur: bağlantı koptu"; komut yollanamaz, bekçi onu yollanmış saymaz;
- motor yavaşlar (pencere 3,2 s): harita geride, önce "yavaşla", sonra "dur";
- motor kareleri 10° yanlış döndürür: zincirin yön denetimi tutmaz, IMU şüphesi, "dur".

## 25010

- **Emniyet:** işletim kısıtı (otonomda hız sınırı ve alçalma yasağı), risk tanımlama (bulgular), güvenli durma (dur
  komutu), tehlike uyarısı (arayüz). Her tetik hata enjeksiyonuyla denendi: birim testlerinde sentetik durumla,
  entegrasyonda bütün hatla (yukarıda). Gerçek uçuşta sınanmadı (uçuş planı, [UCUS_PLANI](../UCUS_PLANI.md)).
- **Güvenilirlik (hata toleransı):** bağlantı, görüntü ve harita kaybı sezilir.
- **Etkileşim (kullanıcı hatasından koruma):** pilot uyarılarla birlikte ([UYARI](UYARI.md)).

## Bilinen sınırlar

- **DJI'ın kalkışını ve inişini kesemez:** köprünün `stop`'u yalnız sanal çubuğu sıfırlar. Kalkışta ve inişte kesen,
  kumandada gazdır ([OTOPILOT](OTOPILOT.md), "Kalkış ve iniş").
- **1,0–1,1 m'lik boşluklarda** drone ortaya çıkarken üstündeki yüzeye 0,25 m'den az kalan durma yolu bir kez "dur"
  dedirtebilir; o zaman çıktığı kadarıyla kalır.
- Durma yolunun tepki süresi 1 s; 31 Ekim'in canlı ölçümünde karenin haritaya girdiği andaki yaşı %95'te 2,5 s
  ([ISTASYON](ISTASYON.md)). DJI hızı eksik söyler; kurallar düzeltilmişini kullanır ([HIZ](HIZ.md)).
- DJI'ın refleksleri otonom komutla da çalışıyor mu, uçuşta sınanacak (karar 0011).
- Engel kuralı haritanın gördüğü kadarını bilir: ince engel (kablo) ve cam görülmeyebilir (PLAN, "İnce engel testi").
- Eşikler başlangıç değeri; uçuş verisiyle iyileştirilecek.
