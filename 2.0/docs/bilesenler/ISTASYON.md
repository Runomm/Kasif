# Yer istasyonunun canlı hattı (`kasif.station`)

## Ne için

Faz 1–5'in parçaları (kaynak, kare seçici, Nested motoru, zincir, döngü kapama, alt haritalı harita) kayıttan haritada
sırayla, beklemeden çalışıyordu: motor bitmeden sonraki kareye geçilmiyordu. Canlıda dünya beklemez: kaynak saniyede
30 kare verir, motor bir pencereye ~0,7 s harcar. Canlı hat bu parçaları gerçek zamanda birleştirir ve her verinin
yaşını ölçer; emniyet denetçisi ve arayüz yalnız onun durumuna bakar.

Benzetme: lokantada garson ve aşçı. Garson (giriş) masaları bekletmez, siparişleri fişe yazar; aşçı (harita) fişleri
sırayla pişirir. Fiş birikirse mutfak geride kalmıştır: pilot yavaşlamalı.

```mermaid
flowchart LR
    kaynak["Kaynak: canlı köprü ya da gerçek hızda kayıt"] --> giris["Giriş: kare seçici (canlı kip)"]
    giris -- "anahtar kare" --> sira["Sıra"]
    sira --> harita["Harita: zincir (Nested), döngü kapama, alt haritalar"]
    giris --> durum["Durum (Status): yaşlar, sıra, konum"]
    harita --> durum
    durum --> emniyet["Emniyet denetçisi, pilot uyarıları"]
    durum --> arayuz["Arayüz"]
```

## Girdi ve çıktı

- **Girdi:** kareler (`kasif.source.Frame`; canlı köprüden ya da kayıttan), son telemetriyi veren bir işlev, köprünün
  saatinde "şimdi"yi veren bir işlev (canlıda PC'nin saati + saat farkı, kayıtta oynatmanın saati), motor (Nested ayrı
  süreçte), kameranın kalibrasyonu.
- **Çıktı:**
  - `Status`: her verinin yaşı (son kare, son telemetri, haritadaki son kare, sıradaki en eski kare), bir karenin
    işlenme süresi ve parçaları (zincir, döngü, harita), sıra, konumun yaşı ve son bilinen yer (doğu, kuzey, yukarı),
    bakış yönü, zincirin parçası, kapanan döngü, seçicinin ret sayaçları, motor hataları, yeniden bakılacak yönler,
    ölçeğin hazır olup olmadığı (`scale_ready`) ve ToF'un son kabul edilen ölçümünün yaşı (`scale_age_ms`),
    haritalamanın düğmesi (`mapping`: açık, bekliyor, kapalı), haritanın kaç kez baştan başladığı (`restarts`).
  - Haritanın sorguları: `clearance` (en yakın engele uzaklık, m), `state` (boş, dolu, bilinmiyor), `overview`
    (üstten görünüş için engeller ve yol), `preview` (son kare).
  - İzleme günlüğü (JSONL, 0,5 s'de bir `Status`): ölçüm için.

## Nasıl çalışır

- **İki iş parçacığı** (`Runner`): giriş kareleri seçiciden geçirir, anahtar kareyi sıraya koyar; harita sıradan alıp
  işler. Kuyruk kare atmaz: zincir ardışık anahtar karelerin ortak görüşüne dayanır; atılan kare zinciri koparırdı.
  Geride kalış, sıradaki karenin bekleyişiyle ölçülür ve emniyete gider.
- **Zaman köprünün saatiyle:** karenin anı köprünün saatindedir (`Frame.t`); "şimdi" de öyle. Yaş = şimdi − an.
- **Haritalamanın düğmesi** (sahibinin isteği, 2026-12-18; `set_mapping`, `Settings.mapping`): canlı uçuşta kapalı
  başlar; pilot haritalamak istediği yere gidince açar, istediğinde durdurur. Durunca yeni anahtar kare alınmaz, harita
  olduğu gibi kalır. Yeniden açılınca zincir kaldığı yerden sürer: başka yerde açılırsa yeni kısım bilinen bir yeri
  görünce bağlanır. Otopilot başlarken kendisi açar. Kayıtta ve ölçümde açık başlar.
- **Yer koruması** (`Settings.airborne`, canlı uçuşta açık): yerdeki ve kalkıştaki kareler anahtar kare olmaz. Harita,
  drone yerden 0,5 m yükselip dikey hızı 0,15 m/s'nin altına inince başlar; inince yeniden bekler. Neden: sahibinin yedi
  sim oturumunun yedisinde zincir yerdeki kareyle başlayıp kalkıştan sonra koptu (2026-12-18).
- **Zincir koparsa** (sahibinin kararı, 2026-12-13): canlı motorda parça köprüsü yok. Yeni parça bir döngüyle eski
  haritaya bağlanana kadar haritaya girmez (`Status.paused`); konumun yaşı büyür, bekçi uyarır (otonomda durdurur).
  Eski kayıtların haritası kayıt motoruyla (`scripts/harita.py`) çıkarılır, orada köprü sürer.
- **Harita baştan başlar** (2026-12-18), iki durumda:
  - **Çizilmeden kopan zincir:** haritaya henüz tek kare çizilmemişken (ör. ölçek doğrulanmadan) zincir koparsa harita
    kopan kareyle baştan başlar. Yukarıdaki kural çizilmiş haritayı korur; çizilmiş bir şey yokken korunacak da yok.
    Gerçek örnek: 4 Aralık'ın dış mekân uçuşu (D) bugünkü istasyona oynatılınca zincir üçüncü karede koptu (kamera
    yere dikken birden ufka kalktı) ve 210 saniyelik uçuştan haritaya tek küp çıkmadı; hat boş bir haritaya
    bağlanmayı bekliyordu.
  - **Pilot isteyince** (`renew`, "Yeni harita" düğmesi): eski harita bırakılır, sonraki ilk iyi kare yeni haritanın
    ilk karesidir. Sıradaki eski kareler ve motorun o an hesapladığı kare yeni haritaya girmez.
- **İlk bayrak** (sahibinin kararı, 2026-12-17): ölçek çapalardan taşınır ve uçuşun başında ToF'la doğrulanana dek
  (`Scale.ready`; [OLCEK](OLCEK.md)) harita çizilmez. Zincir, konum ve poz grafiği sürer; yalnız kareler haritaya
  işlenmez, sonra da işlenmez (yanlış boyda olabilirlerdi). Otopilot kalkışta yere bakarak doğrulatır
  ([OTOPILOT](OTOPILOT.md)); elle uçuşta öğüt "kamerayı yere eğ ve yavaşça dön" der ([UYARI](UYARI.md)). ToF yoksa beklenmez.
- **Konumun yaşı:** son bilinen yerin anından beri geçen süre. Bilinen yer: poz grafiğinde ilk kareye bağlı ve şüpheli
  olmayan kare (`station.known`); zincirin ilk karesi grafiğin köküdür.
- **Yeniden bakılacak yönler:** zayıf, şüpheli ya da motorun işleyemediği bakışların yönü; sonra 20° yakınına
  güvenilir bir kare bakınca silinir.
- **Vitrin** (`Shown`; 2026-12-19): harita iş parçacığı her anahtar kareden sonra haritanın değişmez bir görünüşünü, yolu
  ve son bilinen yeri yayınlar. Emniyet, otopilot ve pencere yalnız ona bakar; harita kilit dışında işlenir, kilit
  yalnız sayaçları ve yayını korur. Benzetme: aşçı pişen yemeği vitrine koyar, müşteri mutfağı beklemez. Önceden harita
  sorguları istasyonun tek kilidi altında hesaplanıyordu: ilk gerçek uçuşta çubuk komutu 77 kez 0,5 s'den uzun kesildi.
- **Şimdiki yer** (`Status.position`, `moved_m`): son bilinen yer + o karenin anından beri DJI hızının tümlevi
  (`_follow`). "O anki hız × geçen süre" değil: duran drone kalkınca bir anda 60 cm ileride sanılıyordu.
  Dikeyde hız değil altimetrenin farkı alınır (2026-12-20): drone masa kenarında 2 s'de 30 cm kendiliğinden alçalırken
  DJI'ın dikey hızı 0'dı. Altimetre haritanın yüksekliğiyle ±5 cm uyuşuyor (dakikalar içinde kayar, kareler düzeltir).
- **Önce çiz, sonra ara** (`place`, `tidy`; 2026-12-19): anahtar kare zincire bağlanır bağlanmaz haritaya girer ve
  yayınlanır; "burayı daha önce görmüş müydüm?" araması ([DONGU](DONGU.md)) sıra boşken, aday aday yapılır. Önceden arama
  çizimden önceydi: karelerin %33–46'sında ~1 s sürüyor, hem o kare hem arkasındakiler bekliyordu. Yalnız kopan zincirin
  karesi hemen aranır: yeri bilinmeden çizilemez. Kayıttan işlerken (`process`) sıra eskisi gibi, sonuç aynı.
- **Boş vakit** (`tidy`): önce bekleyen döngü araması, sonra yeri ya da ölçeği düzelen karelerin oyları, kare kare
  ([DOLULUK](DOLULUK.md), [OLCEK_GRAFIGI](OLCEK_GRAFIGI.md)).
- **Son bakış** (`ahead`): son karenin gördüğü yüzeyler, haritadan bağımsız; emniyetin refleksi bunu sorar
  ([EMNIYET](EMNIYET.md)).
- **Motor hatası** (`EngineError`; süreç kendini yeniden başlatır): kare atlanır, sayılır, yönü yeniden bakılacaklara
  girer. Beklenmeyen bir hata harita iş parçacığını durdurur; `Status.error` emniyete görünür ("dur"). Metninde hatanın
  çıktığı dosya ve satır da yazar (2026-12-23): uçuş günlüğünden yeri bulunabilsin.

### Haritanın gecikmesi nereden geliyor?

Sahibinin sorusu (2026-12-19): "haritanın gecikmesi neyden kaynaklanıyor? nasıl düşürebiliriz?" Bir kare çekildikten sonra
şu duraklardan geçip haritaya girer (dün geceki uçuşun 98 saniyesi, gerçek hızda, Nested'le; ortanca, %90):

| Durak | Süre | Düşürülebilir mi? |
|---|---|---|
| Görüntünün telefondan gelmesi | 0,1–0,2 s | Hayır: DJI'ın yayını |
| Kare seçicinin en net kareyi beklemesi | 0,21; 0,53 s | Denendi: bekleme 400'den 250 ms'ye inince ortanca değişmiyor, kareler %13 bulanıklaşıyor (`secici_bekleme.py`). Kaldı |
| Nested'in penceresi | 0,61; 0,85 s | En büyük pay. TensorRT ~0,1 s kazandırır, bedeli yüksek (sahibinin kararı, 2026-12-13; [MOTOR](MOTOR.md)) |
| Haritaya işleme | 0,07; 0,13 s | Zaten kısa |
| Döngü araması | ~1 s, şatoda karelerin %33–46'sında | **Kalktı:** kare önce çizilir, arama boş vakitte |
| Sırada bekleme | aramanın ve art arda gelen karelerin ardında | Aramayla birlikte azaldı |

| Çekildikten haritaya | Önce | Şimdi |
|---|---|---|
| Dün geceki uçuş, gerçek hızda (ortanca / %90 / en çok) | 1,06 / 1,48 / 2,74 s | 1,00 / 1,40 / 2,18 s |
| Şato, 3B pencere açık (sahibinin ilk denemesi → yeni kod) | 2,39 / 3,67 / 7,08 s | 1,64 / 2,89 / 6,38 s |
| Şato, pencere kapalı (sahibinin ikinci denemesi) | 1,75 / 2,99 / 4,54 s | — |

Yani 3B pencere açıkken bile eski kodun pencere kapalı hâlinden biraz hızlı; asıl kazanç donmaların gitmesi. Kalan süre
Nested'in kendisi ve en net kareyi seçmek: daha hızlı uçmak için harita değil motor hızlanmalı.

### Görsel odometri (VO) eklense ne değişir?

Sahibinin sorusu (2026-12-19): "Visual Odometriyi yardımcı olarak kullanıyor muyuz? … çıkarmamız ile eklememiz arasında bir
fark söz konusu mu?" **Bugün kullanılmıyor.** Karar 0004 onu ileride eklenecek hızlı yardımcı sayıyor. Anahtar karelerin
yerini Nested bulur; VO'nun yapabileceği tek iş, iki anahtar kare arasındaki 1–3 saniyede "şimdi neredeyim?" tahminidir.
Bugün o tahmin DJI'ın hızından geliyor. Benzetme: karanlıkta yürürken adımını saymak (DJI) ya da duvardaki lekelere bakmak
(VO); ikisi de yalnız ışık yanana (sonraki kareye) dek gerekir.

Denendi (`sato_20261219\vo_dene.py`): anahtar karenin köşeleri izlenir, 3B yerleri Nested'in derinliğinden, kameranın yeri
PnP'yle. Anahtar kareden 1,5–3,5 s sonraki yer tahmininin hatası:

| | Aradaki yol | DJI hızı (bugünkü) | VO | VO'nun izi kaybettiği |
|---|---|---|---|---|
| İlk gerçek uçuş, çok yavaş (0,1 m/s; 31 ölçüm) | 22 cm | 17 cm | **7 cm** | %26 |
| EuRoC'un altı uçuşu, hızlı (1.311 ölçüm) | 136 cm | **2 cm** (gerçek hızdan, 0,1 adımla: iyimser) | 14 cm | %71 |
| 19 Aralık'ın son uçuşu (129 ölçüm, 2026-12-20) | 73 cm | 20 cm | 17 cm | %46 |

**Sonuç: eklenmedi.** İlk uçuşta VO iyi görünüyordu, çünkü DJI hızı eksik söylüyordu. Nedeni bulunup okuma düzeltilince
([HIZ](HIZ.md)) aynı uçuşta hata 13 cm'ye, otopilot uçururken 5–9 cm'ye indi: VO'dan iyi, izi kaybolmuyor, hesabı yok.
VO'nun noktaları görüntüden çıkıyor, ölçeği de Nested'inki kadar şaşıyor.

## Önemli işlevler

- `Station.push` (giriş), `Station.place` ve `tidy` (harita, canlıda), `Station.process` (harita, kayıttan sırayla),
  `Station.status` (her yerden).
- `Station.ahead`: gidilen yönde son karenin gördüğü ilk yüzeye uzaklık. `Station.closest`: yüzey en yakın kaç metreden
  görüldü (planlayıcının yüzey turu; [PLANLAYICI](PLANLAYICI.md)).
- `Station.set_mapping`, `Station.renew`: pencerenin "Haritalamaya başla / durdur" ve "Yeni harita" düğmeleri.
- `Station.clearance`, `Station.state`: haritada doğu-kuzey-yukarı noktalarla sorgu (harita KDA'dadır;
  `replay.NED_TO_UP` çevirir). `clearance`'ın `shore` seçeneği: bilinen bölgenin kıyısı da engel mi (emniyet durulan
  noktada kıyıyı saymaz; [EMNIYET](EMNIYET.md)); `band`: kıyı yalnız noktanın yüksekliğinin ±band içinde (emniyetin
  yol denetimi).
- `Station.request_keyframe`: seçiciden anahtar kare ister (otopilot planlı bir bakışta; [SECICI](SECICI.md)).
- `Status.pitch_deg`: son bilinen anahtar karenin eğimi (otopilotun geri bakışı için); `Status.key_view`: son seçilen
  anahtar karenin bakışı (otopilot, planlı bakışta kare alınıp alınmadığını buna bakarak anlar).
- `Station.overview`: doluluk haritasının dolu kutuları ve yol, vitrinden; harita değişmedikçe aynı diziler.
- `Runner`: iki iş parçacığı ve izleme günlüğü. `Pace`: kaydı gerçek hızda oynatır. `RecordedTelemetry`: kayıtta
  "son telemetri".
- `summarize`: günlükten özet. Gecikme, yeni anahtar kare haritaya girince okunur (karenin o anki yaşı). Haritanın yaşı
  tek başına gecikme değildir: dron havada dururken yeni anahtar kare gelmez, harita eskimeden yaşlanır.
- `measure`: ölçüm kipi (`scripts/istasyon.py <kayıt> --olc`). Kayıtta ToF yoksa (`recorded_tof`; eski kayıtlar)
  ölçek ve ilk bayrak kullanılmaz: ilk anahtar kareler de haritaya girer (2026-12-17'deki incelemede bulundu: ilk 10
  anahtar kare çizilmiyordu). `--tekrar N`: kayıt tek oturumda N kez art arda
  (uzun oynatma, `repeated` ve `period`; güvenilirliğin ölçümü, aşağıda). `--gorsel`: haritalama sürecinin kaydı
  (`Station.watch`, `kasif.visual.DataRecorder`; harita renkli kurulur, `Settings.colors`): her işlenen anahtar karede
  kare, istasyonun pozu ve haritası; sonunda kareler çizilir ([GORSEL](GORSEL.md)). Çıktı depo dışında
  (`data/analiz/istasyon/gorsel/<kayıt>/`).

## Ayarlar

`Settings`: seçicinin kipi (canlıda `LIVE`), ToF, ölçeğin çapalardan taşınması (`carry`; açık: simülasyonda
2026-12-15'ten, gerçek uçuşta 2026-12-17'den, sahibinin kararları; [OLCEK](OLCEK.md)), döngü kapamanın ayarları,
harita renkleri, haritalamanın ilk hâli (`mapping`) ve yer koruması (`airborne`).
`JOURNAL_PERIOD_S` (0,5 s), `REVISIT_DEG` (20°), `TRACK_S` (60 s), `AIRBORNE_M` (0,5 m), `SETTLED_MPS`
(0,15 m/s).

## Hata durumları

Yukarıda, "Nasıl çalışır": motor hatası atlanır; beklenmeyen hata hattı durdurur ve görünür olur.

## Testler

`tests/unit/test_station.py` (21 test), yapay uçuş kaydıyla (kutu oda, dönen gimbal) ve sahte motorla:
- haritalamanın düğmesi: kapalıyken anahtar kare yok, açılınca ilk iyi kareyle başlar, durunca yine yok;
- yer koruması: yerdeki, yükselen ve alçaktaki drone'dan kare alınmaz, inince yine beklenir;
- çizilmeden kopan zincirde harita baştan başlar, çizilmiş harita korunur; "Yeni harita" eskisini bırakır, sıradaki
  eski kareler ve işlenmekte olan kare yenisine girmez;
- ölçüm kipi ölçeği yalnız ToF'lu kayıtta kullanır (yerdeki 0 okuma ToF sayılmaz);
- ölçeğin taşınması kendiliğinden açık, ayarla kapanır; ilk bayrak doğrulanmadan harita çizilmez (zincir sürer), sonra
  çizilir, önceki kareler hiç çizilmez (yapay kayıtta ToF yok: ilk bayrağın konusu olmayan testler taşımasız);
- hat kaydı 40 kat hızda haritalar: bütün anahtar kareler işlenir, sıra boşalır, günlük yazılır, özet okunur;
- yaşlar saatle birlikte: sıradaki bekleyiş, son karenin ve telemetrinin yaşı, işlenince haritanın yaşı;
- konum, bakış yönü ve uzaklık doğu-kuzey-yukarıda: kameranın gördüğü boşlukta uzaklık var; yukarı ekseni ters
  çevrilseydi nokta görülmemiş yerde kalırdı (uzaklık 0);
- motor hatası kareyi atlar ve sayar; beklenmeyen hata hattı durdurur ve bildirir;
- `Pace` kareleri anlarına kadar tutar; `RecordedTelemetry` oynatmanın saatini izler;
- zayıf ve işlenemeyen bakışın yönü tutulur, yakın bir güvenilir bakış onu siler; bakış yönü pusula açısı;
- art arda oynatma: her turda karelerin anı ve numarası bir tur kayar; telemetri şimdiki turun örneğini verir;
- şimdiki yer: 10 s durup 1 s giden drone'da yalnız gidilen yol eklenir;
- son bakış: gidilen yönde duvarın uzaklığı, yandaki duvar sayılmaz, alınan yol düşülür, eski kare sayılmaz;
- döngü araması kare haritaya girdikten sonra; kopan zincirde hemen;
- görselleştirmenin izleyicisi her işlenen anahtar karede kareyle, istasyonun pozuyla ve haritasıyla çağrılır.

## 25010

- **Performans (zaman davranışı)** — ölçüm (2026-12-11, 31 Ekim, 11,8 dk, gerçek hızda, Nested ayrı süreçte, döngü
  kapama açık). 101 anahtar karenin hepsi işlendi; dört koşuda da sonuç aynı (14 döngü, 2 parça, 98 güvenilir, 1
  şüpheli kare; ölçek ve son konum aynı).

  | | Önce (iki koşu) | OpenBLAS tek iş parçacığıyla | + ışın kolu budandı, seyrek grafik |
  |---|---|---|---|
  | Karenin haritaya girdiği andaki yaşı: ortanca / %95 / en çok | 1,7 / 5,5–6,1 / 9,6–10,1 s | 1,6 / 2,5 / 3,1 s | 1,4 / 2,4 / 3,8 s |
  | Bir karenin işlenmesi: ortanca / %95 / en çok | 0,9–1,0 / 3,8–4,5 / 9,3–9,9 s | 1,0 / 1,7 / 2,6 s | 0,9 / 1,4 / 3,1 s |
  | Döngü adımı: %95 / en çok | 3,1 / 9,2 s | 1,0 / 1,6 s | 0,8 / 2,1 s |
  | Sıra en çok | 3–5 | 2 | 2 |
  | Harita 2 s'den çok geride (emniyet: "yavaşla") | 37–41 s | 3 s | 4 s |
  | Harita 5 s'den çok geride (emniyet: "dur") | 10–12 s | 0 | 0 |

  En kötü değerler koşudan koşuya oynuyor: en uzun döngü adımı, Nested'le doğrulanan aday sayısına bağlı
  (2026-12-12; ışın kolu: MOTOR, seyrek grafik: POZ_GRAFIGI).
  - Zincirin adımı (Nested) ortanca 0,75 s, en çok 2,6 s (birini çıkar ek pencere çalıştırınca); harita ~20 ms.
  - **Neden** (2026-12-11): döngü kapanınca poz grafiği çözülür (yoğun doğrusal denklem, ~600 × 600). numpy'ın
    OpenBLAS'ı bu bilgisayarda 24 iş parçacığıyla aynı çözümü 207 ms'de, tek iş parçacığıyla 8 ms'de yapıyor (küçük
    matriste iş parçacıklarının eşgüdümü hesaptan pahalı). `kasif/__init__.py` numpy yüklenmeden önce tek iş
    parçacığına ayarlar (`OPENBLAS_NUM_THREADS=1`, ortam değişkeni önceden verilmişse ona dokunmaz). Benzetme:
    tek sayfalık bir hesabı 24 kişiye bölmek; sayfayı dağıtıp toplamak hesaptan uzun sürer. Faz 6'da grafik ayrıca
    seyrek çözülüyor (POZ_GRAFIGI).
- **Akıcılık** (`takilma_olc.py`, 2026-12-19): ilk gerçek uçuşun 98 saniyesi gerçek hızda, pencere ve Nested'le. Ekrana
  gelen kare 4,5 → 29,7/s; en uzun donma 1,84 → 0,19 s; 10 Hz'lik çubuk döngüsünde 0,5 s'yi aşan takılma 11 → 0.
- **Güvenilirlik (uzun oynatma)** — 31 Ekim tek oturumda 10 kez art arda (`--olc --hiz 4 --tekrar 10`; 118 dk kayıt,
  40 dk): çökme ve motor hatası 0; 1010 anahtar karenin hepsi işlendi, 312 döngü. İstasyonun belleği anahtar kare
  başına ~10 MB büyüdü (en çok 10,4 GB; alt haritaların TSDF küpleri, ALT_HARITA); motor süreci 2,2 GB ve ekran
  kartı 5,3 GB sabit. En uzun döngü adımı grafik büyüdükçe uzadı (1. turda 1,3 s, 10. turda 10,5 s; FAZ6A).
- **Güvenilirlik (hata toleransı):** motor hatası atlanır, hattın hatası görünür olur.
- **Bakım kolaylığı (test edilebilirlik):** saat ve motor dışarıdan verilir; hat yapay kayıtla ve sahte motorla sınanır.

## Bilinen sınırlar

- Döngü adımı harita iş parçacığında: 31 Ekim'de döngü kapanırken harita en çok ~2 s bekledi (OpenBLAS
  düzeltmesinden önce 9 s); uzun oturumda grafik büyüdükçe uzar (1000 anahtar karede 10,5 s). Yetmezse: döngü
  aramasını ve grafiğin çözümünü ayrı bir iş parçacığına almak (SLAM'lerdeki "izleme ve döngü kapama" ayrımı) ya da
  grafiğin yalnız etkilenen bölgesini çözmek; 30 dakikalık uçuşa bugünkü hâli yetiyor (sahibine soruldu).
- Ölçüm kipinde emniyet bekçisi çalışmaz.
- İlk gerçek uçuş eski kodlaydı ([UCUS_20261218](../raporlar/UCUS_20261218.md)); bu sürüm gerçek drone'la denenmedi.
- "Yeni harita" eskisini bellekte tutmaz: uçuşta iki harita arasında geri dönülemez. Engel küpleri ve yolu kaydın klasörüne
  yazılır (`Session.renew`: `harita_1.npz`, …); bütünü kayıttan kurulabilir.
- TensorRT denendi; öneri PyTorch'ta kalmak ([MOTOR](MOTOR.md), "Işın kolu ve TensorRT denemesi").
