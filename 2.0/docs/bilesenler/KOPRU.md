# Android köprü (`android_bridge`)

## Ne için

DJI'ın geliştirme kiti (MSDK v5) yalnız Android'de çalışır; PC drone'la doğrudan konuşamaz. Köprü, kumandaya (RC-N1)
USB ile takılı telefonda çalışan bir uygulamadır. Bir tercüman gibi çalışır:
- drone'un telemetrisini ve görüntüsünü PC'ye iletir;
- PC'nin komutlarını drone'a iletir.

```mermaid
flowchart LR
    drone["DJI Mini 3"] -- "radyo" --> rc["Kumanda RC-N1"]
    rc -- "USB" --> tel["Telefon: köprü uygulaması"]
    tel -- "TCP 9000: telemetri, olay, yanıt" --> pc["PC: yer istasyonu"]
    pc -- "TCP 9000: ping, komut, çubuk" --> tel
    tel -- "TCP 9001: ham H.264 video" --> pc
```

- **Kaynak:** `2.0/android_bridge`. 2026-11-25'te 1.0'dan birebir kopyalandı: git'in izlediği 20 dosya. Derleme
  çıktıları ve DJI anahtarı kopyalanmadı. 2026-11-26'da sözleşme sürüm 2'ye geçti (aşağıda, "Düzeltmeler"); aynı gün
  derlendi ve birim testleri geçti.
- **Telefondaki uygulama:** köprü 3.0.3 (sözleşme sürüm 3), 2026-12-20'den beri POCO X3 Pro'da (sahibinin onayıyla
  kuruldu; aynı akşam iki gerçek uçuş onunla yapıldı). Depodaki kodla aynı. Otomatik kalkış ve iniş (2026-12-23) onun
  `takeoff` ve `land` komutlarını kullanır: yeni kurulum gerekmez.
  2.0'ın PC tarafı daha eski sürümlerle konuşmaz.
- **Kural:** köprüde yapılan her değişiklik derlenip telefona kurulur. Depodaki kod ile telefondaki uygulama hep aynı
  kalır.

## Girdi ve çıktı

| Kanal | Yön | Biçim | Sıklık |
|---|---|---|---|
| TCP 9000 | İki yönlü | Her satır bir JSON nesnesi (NDJSON, UTF-8, `\n` ile biter) | Telemetri 10 Hz; PC'nin pingi 2 Hz; olaylar oldukça |
| TCP 9001 | Köprü → PC | 32 baytlık başlık + bir karelik ham H.264 (Annex-B) | ~30 kare/s, 1280×720 |

## Nasıl çalışır

| Dosya | Görevi |
|---|---|
| `BridgeApp.kt` | Uygulama açılınca DJI kitini, komut sunucusunu ve video aktarıcıyı başlatır. |
| `DroneLink.kt` | DJI'la konuşan taraf: DJI kaydı, değer dinleyicileri, komutlar, sanal çubuk döngüsü ve bekçi. |
| `BridgeServer.kt` | TCP 9000: yalnız yerel ağdan bağlantı; kimlik doğrulama; tek yer istasyonu; satırları okur, 100 ms'de bir telemetri yollar. |
| `VideoForwarder.kt` | TCP 9001: DJI'ın her karesini numaralayıp başlıkla paketler; yalnız kimliği kanıtlanmış yer istasyonuna yollar. |
| `Protocol.kt` | Sabitler (bağlantı noktaları, süreler, hız sınırları), bekçi kararı, video başlığı, kimlik kanıtı, yerel ağ denetimi, sınırlı satır okuma. Android'e bağlı değil. |
| `MainActivity.kt` | Telefon ekranı: durum, sayaçlar, "KONTROLÜ PİLOTA VER" düğmesi. |
| `ProtocolTest.kt` | `Protocol.kt` için birim testleri (JVM). |

- **Telemetri:** DJI her değeri kendi hızında bildirir; köprü her değerin yalnız son hâlini saklar. 100 ms'de bir bütün
  son değerleri tek bir `telem` mesajında yollar. Benzetme: postacı 100 ms'de bir kutudaki son mektupları toplar ve
  zarfa yazıldıkları anı değil, topladığı anı damgalar. Bu yüzden `t`, değerin geldiği an değildir (bulgu K1).
  Köprü 2.0.1'den beri tutum ve gimbal açısı, DJI'dan köprüye vardıkları anla birlikte saklanır ve `att_t`,
  `gimbal_t` alanlarıyla yollanır: mektubun kutuya düştüğü an da zarfa yazılır. DJI bu değerleri yalnız
  değişince yolluyor: drone ya da gimbal kımıldamazken aynı an saniyelerce yinelenir.
- **Video:** DJI her kare için bir kez çağırır; bir çağrı tam bir kareyi (erişim birimi) taşır. Köprü kareye bir sıra
  numarası verir ve kareyi kuyruğa koyar; ayrı bir iş parçacığı PC'ye yazar.
  - Her video istemcisinin kendi kuyruğu var (15 kare, ~0,5 s).
  - Kuyruk dolarsa boşaltılır ve sonraki I-kareye kadar beklenir: köprü bayat kareleri yollamak yerine taze görüntüye
    atlar. Atılan kareler sıra numarasında boşluk bırakır; PC bunları sayar ([KORUMA](KORUMA.md), kural 4).
- **Tek yer istasyonu:** biri bağlıyken kimliğini kanıtlayan ikinci istemciye "meşgul" `log` mesajı yollanır ve
  bağlantısı kapatılır.

### Bağlantı yolları

| Yol | Ne zaman | Nasıl |
|---|---|---|
| Wi-Fi (telefonun hotspot'u) | Drone'la yapılan her iş | Bilgisayar telefonun hotspot'una bağlanır; istasyon telefonun adresini ağın kapısından kendisi bulur |
| USB (`adb forward`) | Yalnız kumandasız deneme: uygulama kurmak, el sıkışmayı denemek | İstasyonda "USB (kumandasız)" |

**Uçarken USB olmaz:** telefonun tek USB ucunu kumanda (RC-N1) kullanır; kumanda telefona USB aksesuarı olarak takılır
(`AndroidManifest.xml`). Aynı uca bilgisayar da takılamaz. Benzetme: tek prizli bir oda; lamba takılıyken ütü
takılmaz. 2026-12-18'de bulundu: 3.0.1'in USB kapısı 2026-12-17'de yalnız drone kapalıyken denenmişti. Kayıtlar da bunu
gösteriyor: drone'lu bütün kayıtlar Wi-Fi'dan, USB'den olan tek kayıt sahte köprünün.

**Hotspot kumandanın radyosunu bozuyor mu?** 2026-10-26'da masada, telefon kumandanın yanındayken "FAILSAFE: No RC
Signal" görülmüştü. Sonraki gerçek uçuşlarda (28 Ekim – 4 Aralık, ~53 dk) uçarken hiç yinelenmedi; bağlantı kalitesi hep
100.

### Hangi ağda uçulur (sahibinin sorusu, 2026-12-19)

Benzetme: köprünün kapısında iki şey ayrı. **Kilit** (anahtar) komutları korur ve ağdan bağımsızdır. **Perde** (Wi-Fi'ın
şifresi) görüntüyü saklar; köprü görüntüyü kendisi şifrelemediği için perde ağın kendisidir.

| Ağ | Yabancı komut verebilir mi | Yabancı görüntüyü izleyebilir mi | Çalışır mı |
|---|---|---|---|
| **Telefonun hotspot'u** (WPA2/WPA3), telefon ayrıca başka bir Wi-Fi'a bağlı olsa da | Hayır | Hotspot'un şifresini bilmeyen izleyemez | Evet; ilk gerçek uçuş böyle yapıldı. **Önerilen** |
| Telefon da dizüstü de aynı kurum ağında | Hayır | Ağı yöneten ya da araya girebilen izleyebilir | Belirsiz: kurum ağları çoğu kez cihazların birbirini görmesini engeller, alt ağları ayrı olabilir (köprü reddeder); kalabalık ağ takılır; IP elle yazılır |
| Şifresiz ağ (misafir, kafe) | Hayır | Yakındaki herkes | Kullanma |

- Telefon kurum ağına bağlıyken dizüstüye hotspot verince görüntü ve komut yalnız telefonla dizüstü arasında gider; kurum
  ağından yalnız internet geçer.
- O sırada köprünün kapısı kurum ağından da görünebilir (bütün arayüzler dinlenir). Bağlanan anahtarı bilmeden 2 s'de
  kapatılır. Yapabileceği en kötü şey kapıyı bağlantı yağmuruna tutmaktır: istasyon koparsa drone olduğu yerde durur,
  10 s sonra kontrol kumandaya geçer (aşağıda, "Emniyet").
- Drone ile kumanda arasındaki radyo DJI'ındır, Wi-Fi'dan bağımsızdır. Ama 2,4 GHz bandını ve telefonla aynı yeri paylaşır.

**Kopmasın diye (2026-12-20):** 19 Aralık akşamı dizüstü telefonun ağından dört kez 7–20 s düştü, iki dakika da çok
yavaşladı ([UCUS_20261219](../raporlar/UCUS_20261219.md)). Uçmadan önce:

1. **Telefonun kendi Wi-Fi'ını kapat** (kurum ağına bağlı olmasın). Telefon aynı anda bir ağa bağlıyken dizüstüye de ağ
   verirse ikisi tek kanalı paylaşır; telefon kurumun başka bir vericisine geçtikçe dizüstü düşebilir. Mobil veri açık
   kalabilir. (Uçuşta telefonun bağlı olup olmadığı kayıttan bilinmiyor; olası neden.)
2. **Hotspot'u 5 GHz yap** (hotspot ayarlarında "AP bandı"). Uçuşta 2,4 GHz'deydi: kumandanın radyosu ve binanın bütün
   ağları da orada.
3. **Dizüstünde kurum ağının "Otomatik bağlan"ını kapat**, hotspot'unkini aç (Ayarlar → Ağ ve internet → Wi-Fi →
   Bilinen ağları yönet). İki kopmada Windows kendiliğinden kurum ağına geçti, sahibi elle geri aldı.
4. Dizüstü telefona yakın dursun (birkaç metre). Pencerede "Telefonla bağlantı zayıf" yazarsa uçmadan önce düzelt.

### Sanal çubuğun yönleri

`DroneLink.toParam`: ileri → DJI'ın `roll`'u, sağ → `pitch`, saat yönünde dönüş → `yaw`, yukarı → `verticalThrottle`
(gövde ekseni, hız kipi). Bu drone'un kendi uçuş denetleyicisinde, DJI'ın simülatöründe iki kez doğrulandı (kayıtlar
`20261026_010004_001` ve `20261028_164912_482`; 2026-12-18'de yeniden çözümlendi):

| Yollanan | Drone'un hızı | Öteki eksenler |
|---|---|---|
| dönüş +20°/s | +20,2…+20,8°/s | 0 |
| ileri +0,5 m/s | +0,5 m/s | 0 |
| sağ +0,5 m/s | +0,5 m/s | 0 |
| yukarı +0,5 m/s | +0,5 m/s | 0 |

Eşleme o günden beri değişmedi. İki oturumda da inişten önce sanal çubuk kapatıldı; klavye de böyle yapar
([ELLE_UCUS](ELLE_UCUS.md)). Telemetrinin `vs.on`'u komutla aynı anda değişiyor (gerçek uçuş, `20261028_225147_899`).

### Kimlik doğrulama

Köprü drone'a kalkış ve iniş gibi komutlar verebildiği için yalnız sahibinin yer istasyonunu dinlemeli. Sahibinin
kararı (2026-11-26): ortak gizli anahtarla sorgu-yanıt; şifreleme yok.

Benzetme: kapıdaki görevli parola istemez, her gelişte yeni bir soru sorar. Cevabı yalnız anahtarı bilen hesaplayabilir.
Biri cevabı duysa bile işe yaramaz, çünkü bir sonraki soru başkadır. Anahtarın kendisi ağda hiç dolaşmaz.

```mermaid
sequenceDiagram
    participant PC as PC (yer istasyonu)
    participant K as Köprü
    PC->>K: bağlantı (9000)
    K->>PC: challenge: rastgele soru
    PC->>K: auth: PC'nin kanıtı ve kendi sorusu
    Note over K: kanıt tutmazsa "kimlik doğrulanamadı" ve kapanır
    K->>PC: hello: köprünün kanıtı, video bağlantı noktası
    Note over PC: kanıt tutmazsa bağlantı bırakılır
    PC->>K: imzalı ping (0,5 s'de bir), imzalı komutlar
    K->>PC: imzalı telemetri, olay, yanıt
    PC->>K: video bağlantısı (9001), yalnız aynı adresten; her kare imzalı
```

- **Kanıt:** HMAC-SHA256(anahtar, `kasif <etiket> <soru1> <soru2>`), onaltılık.
  - PC'nin kanıtı: etiket `gs`; sorular önce köprününki, sonra PC'ninki.
  - Köprünün kanıtı: etiket `bridge`; sorular önce PC'ninki, sonra köprününki. Etiket ve sıra farklı olduğu için bir
    tarafın kanıtı öteki tarafın yerine kullanılamaz.
- **Köprü de kanıtlar:** PC, anahtarı bilmeyen bir cihazın telemetrisine ve görüntüsüne güvenmez; drone'un konumu ve
  haritası bu veriden çıkıyor. Bu adım, sahibinin onayladığı öneriye Claude'un eklemesi.
- **Doğrulanmamış bağlantı:** hiçbir mesajı işlenmez; tek yer istasyonu yerini tutamaz. 2 s içinde kanıtlamazsa
  kapatılır.
- **Video:** 9001 yalnız kimliğini kanıtlamış yer istasyonunun adresinden bağlantı kabul eder. Yer istasyonu 9000'den
  koparsa video da biter.
- **Her mesajın imzası (sözleşme 3, Faz 6; "ilk uçuş komutundan önce"):** el sıkışmadan sonra her satır ve her
  video karesi bir oturum anahtarıyla imzalanır. Aşağıda, "İmzalı satırlar ve video".
- **Anahtar:** 32 rastgele bayt. `scripts/anahtar.py` bir kez üretir ve iki git dışı dosyaya yazar: `kasif.local.toml`
  (`[bridge] key`) ve `android_bridge/local.properties` (`BRIDGE_KEY`). Köprü onu derlenirken alır. Anahtar yoksa
  köprü derlenir ama kimseyi doğrulamaz; telefon ekranı "ANAHTAR YOK" yazar.

### Yalnız yerel ağ

Telefon hotspot olduğunda mobil veri arayüzü de açıktır. Köprü bütün arayüzleri dinlediği için 9000 internetten de
erişilebilir olabilir. Bu yüzden her bağlantıda iki şey denetlenir:
- telefonun bağlantıyı aldığı adres özel bir adres mi (10/8, 172.16/12, 192.168/16);
- karşı taraf aynı alt ağda mı (arayüzün ağ maskesiyle).

Hotspot ve ev Wi-Fi'ı bu denetimden geçer. Mobil veri arayüzünün maskesi genellikle /32'dir; oradan gelen bağlantı
geçemez. Denetim arayüz adlarına (wlan0, rmnet…) bakmaz, çünkü adlar üreticiye göre değişiyor.

**Emniyet (köprüde, PC'den bağımsız):**

1. Sanal çubuk açıkken 500 ms çubuk mesajı gelmezse hız sıfırlanır (drone havada durur) ve `watchdog/hover` olayı
   yollanır.
2. Köprü 1,5 s hiç mesaj almazsa PC'yi kopmuş sayar. Drone zaten havada duruyordur (madde 1). 10 s içinde PC dönmezse
   sanal çubuk kapanır, kontrol kumandaya geçer (3.0.3; önceden 1 s'ydi, kısa kopmalar keşfi bitiriyordu). Pilot
   beklemez: çubuğa dokunduğu an köprü bırakır
   (`watchdog/released`). PC bu yüzden 0,5 s'de bir ping atar.
3. Hız sınırları köprüde de uygulanır: yatay 3 m/s, dikey 2 m/s, dönüş 60 °/s. Sayı olmayan değer (NaN) 0 sayılır.
4. Pilot kumandada Duraklat'a basarsa ya da DJI yetkiyi geri alırsa sanal çubuk düşer ve `authority` olayı yollanır.
   Pilot her zaman önceliklidir.

### İmzalı satırlar ve video (sözleşme 3)

Sürüm 2'de el sıkışma kimliği kanıtlıyordu, ama sonraki satırlar imzasızdı: trafiğin arasına girebilen biri (hotspot'un
şifresini bilen) bir komut sokabilir ya da telemetriyi değiştirebilirdi. Sürüm 3'te her mesaj imzalı (2026-12-11).

Benzetme: her mektubun zarfına sıra numarası ve mühür basılır. Numarası atlayan ya da mührü tutmayan mektup açılmaz;
mühür her görüşmede yeni olduğu için eski bir mektup yeniden yollanamaz.

- **Oturum anahtarı:** HMAC-SHA256(anahtar, `kasif oturum <köprünün sorusu> <PC'nin sorusu>`). İki taraf da el
  sıkışmadaki iki soruyu bilir; asıl anahtar gibi ağda dolaşmaz. Her bağlantıda yenidir.
- **İmzalı satır:** `<sıra> <imza> <json>`. Sıra her yönde 1'den başlar ve birer artar. İmza, HMAC-SHA256(oturum,
  `<yön> <sıra> <json>`)'un ilk 16 baytıdır (onaltılık, 32 karakter); yön PC'nin yazdığında `gs`, köprünün yazdığında
  `bridge`. JSON'a dokunulmaz: imza metnin baytları üstündedir, iki dilin JSON yazımı farklı olsa da tutar.
- **Video karesi:** başlık + kare + imza. İmza, HMAC-SHA256(oturum, `video` + başlık + kare)'nin ilk 16 baytıdır
  (ham bayt). PC, köprünün saati geri giden kareyi de (yeniden yollanmış eski kare) reddeder.
- **Tutmazsa:** imzasız, sırası atlamış ya da imzası tutmayan satır bağlantıyı bitirir (iki tarafta da); PC yeniden
  bağlanır, yeni oturum anahtarıyla. İmzası tutmayan video karesi video bağlantısını bitirir; PC yenisini kurar, köprü
  I-kareden başlar. Köprünün ekranı imzası tutmayan satırları sayar.
- **El sıkışmanın kendisi** (challenge, auth, hello, "meşgul", "kimlik doğrulanamadı") imzasızdır: oturum anahtarı
  ancak hello'dan sonra bilinir; bu satırlar zaten kanıt taşır.
- Şifreleme yok: görüntü ve telemetri okunabilir (sahibinin kararı, 2026-11-26). İmza değiştirilmeyi ve araya
  girilmeyi önler, gizlemez.

## İletişim sözleşmesi (sürüm 3)

### Zaman

- Köprünün bütün damgaları (`telem.t`, `event.t`, `pong.t_bridge`, video `t_bridge`) telefonun duvar saatidir:
  `System.currentTimeMillis()`, milisaniye.
- `t_pc` PC'nin duvar saatidir: `time.time() × 1000`.
- İki saatin farkı ping/pong ile bulunur:
  - PC, `t_pc` ile bir ping atar; köprü `t_bridge` ekleyip pong olarak geri yollar; pong PC'ye `t_recv` anında varır.
  - `fark = t_bridge − (t_pc + t_recv) / 2`.
  - Gidiş-dönüşü (RTT) en kısa olan örnek en doğrusudur: yolda en az beklemiş odur.

### PC → köprü

```json
{"type":"auth","role":"gs","proto":2,"nonce":"<32 onaltılık karakter>","mac":"<64 onaltılık karakter>"}
{"type":"ping","seq":12,"t_pc":1729790000123.4}
{"type":"stick","seq":881,"fwd":0.5,"right":0.0,"up":0.0,"yaw_rate":0.0}
{"type":"cmd","id":7,"name":"takeoff","args":{}}
```

- **`stick`:** gövde ekseninde hız komutu; m/s ve °/s. Yalnız sanal çubuk açıkken etkilidir.
- **`cmd`:** komut adları `DroneLink.command` içinde: takeoff, land, land_confirm, rth, rth_cancel, vs_enable,
  vs_disable, stop, gimbal, gimbal_reset, photo, sim_on, sim_off, nogps_lock, urgent_stop_mode, failsafe_action,
  lowbat_rth, beep, calib, ae_lock, ev, camera_mode, record.

- **`auth`:** köprünün sorusuna yanıt; PC'nin ilk satırı. Ondan önce köprüye hiçbir şey yollanmaz.

İstasyonun yolladığı komutlar (ötekiler 1.0'dan kalma, kullanılmıyor):

| Komut | Argümanı | Kim yollar |
|---|---|---|
| `gimbal` | `{"pitch": derece}`; köprü −90…+20'ye sınırlar, gimbali 1 s'de yumuşakça döndürür | fark taraması, otopilot, klavye |
| `vs_enable`, `vs_disable` | — | otopilot, klavye |
| `stop` | — ; sanal çubuğu sıfırlar | emniyet bekçisi (otonomda) |
| `takeoff`, `land`, `land_confirm` | — | klavye |
| `nogps_lock` | `{"enabled": false}`: zayıf GPS'te kalkış kilidi açılır | klavye (U, pilotun onayıyla) |

Komutlar yalnız kimliğini kanıtlamış bağlantıdan kabul edilir.

### Köprü → PC

```json
{"type":"challenge","proto":2,"nonce":"<32 onaltılık karakter>"}
{"type":"hello","role":"bridge","proto":2,"drone_id":"mini3-01","product":"DJI_PRODUCT_0","sdk":"5.18.0","video_port":9001,"mac":"<64 onaltılık karakter>"}
{"type":"pong","seq":12,"t_pc":1729790000123.4,"t_bridge":1729790000180}
{"type":"ack","id":7,"ok":true,"err":null}
{"type":"event","name":"vs_state","t":1729790000200,"data":{"on":true,"adv":true,"auth":"MSDK"}}
{"type":"telem","t":1729790000250,"att":[0.4,-1.2,92.3],"att_t":1729790000231,"gimbal":[0.0,-30.1,92.0],"gimbal_t":1729790000212}
{"type":"log","msg":"meşgul: başka bir yer istasyonu bağlı"}
{"type":"log","msg":"kimlik doğrulanamadı"}
```

**Telemetri (`telem`, 10 Hz).** Yalnız `type` ve `t` her mesajda vardır. Öteki alanlar sonradan eklendi ve eski
kayıtlarda bulunmayabilir. Örneğin `sats` ve `tof_raw` 2026-10-28'de eklendi; bazı eski kayıtlarda, sonradan
kaldırılmış bir `leds` alanı var. Kural: alanlar yalnız eklenir, var olanların anlamı değişmez.

| Alan | Anlamı |
|---|---|
| `t` | Köprü saati, ms: mesajın oluşturulduğu an |
| `att` | Gövde tutumu `[roll, pitch, yaw]`, derece; yaw kuzeye göre |
| `gimbal` | Gimbal tutumu `[roll, pitch, yaw]`, derece; pitch 0 = ileri, −90 = aşağı |
| `vel` | Hız `[kuzey, doğu, aşağı]`, m/s |
| `alt` | Kalkış noktasına göre barometrik yükseklik, m |
| `tof`, `tof_raw` | Alttaki mesafe sensörü, m. `tof` yalnız DJI "kullanıyorum" derken dolu; `tof_raw` her zaman. Yalnız geliştirmede ölçüm referansı. |
| `down_vis` | Aşağı bakan görüş sisteminin ölçtüğü zemin mesafesi, m |
| `gps`, `sats`, `gps_level` | `[enlem, boylam, uydu]` (konum kilidi yoksa null), uydu sayısı, sinyal düzeyi 0–5 |
| `connected`, `flying`, `motors`, `mode` | Drone bağlı mı, uçuyor mu, motorlar dönüyor mu, uçuş modu |
| `bat` | Batarya, % |
| `rc` | Kumanda çubukları `[sol yatay, sol dikey, sağ yatay, sağ dikey]`, −1…1 (MSDK'nın −660…660'ı); köprü 3.0.0 |
| `pos_src`, `vision` | DJI'ın konum kaynağı (`GPS`, `MVO` görüş, `RTK`, `NONE`, `UNKNOWN`) ve görüşle konum tutuyor mu; köprü 3.0.0 |
| `vs` | Sanal çubuk: `on`, `adv` (gelişmiş mod), `auth` (kontrol kimde) |
| `status` | DJI durum çubuğu: `name`, `level`, `text` |
| `sim`, `land_confirm` | Simülatör açık mı; iniş onay bekliyor mu |
| `cam`, `estop`, `failsafe`, `rth`, `lowbat`, `limits`, `rc_mode`, `vps`, `flight_s`, `pre`, `beep`, `calib`, `hms`, `tof_err` | Kamera, acil durdurma ayarı, sinyal kaybı davranışı, eve dönüş, düşük batarya, sınırlar, uçuş öncesi denetim, kalibrasyon ve DJI sağlık kayıtları (`DroneLink.telemetryJson`) |

**Olaylar (`event`):**
- `vs_state`: sanal çubuğun durumu değişti.
- `authority`: kontrol yetkisi değişti.
- `watchdog`: bekçi tetiklendi; `hover` ya da `released`.
- `product`: drone bağlandı ya da koptu.
- `status`: DJI durum çubuğu değişti.
- `land_confirm`: iniş onay bekliyor.
- `takeoff_fail`, `motor_fail`, `motor_stop`: DJI kalkışı ya da motoru reddetti ya da motorlar durdu. Kalkışın `ack`'inde
  yalnız bir hata numarası var; neden bu olayda (`data.reason`) gelir, istasyon pilota söyler. Zayıf GPS'te neden
  `BACKUP_COMMUNICATE_FAIL`: adı yanıltıcı, `nogps_lock` ile açılıyor (masada, 2026-10-26).
- `hms`: yeni DJI sağlık kayıtları geldi.

### Video çerçevesi (9001)

Her kare, 32 baytlık bir başlık, ardından ham bitstream (Annex-B) ve 16 baytlık imza olarak gelir (sözleşme 3).
Bütün alanlar big-endian; Python'da `struct.Struct(">4sBBHHHqqI")`.

| Konum | Bayt | Alan |
|---|---|---|
| 0 | 4 | `magic` = `DHV1` |
| 4 | 1 | `codec`: 1 = H.264, 2 = H.265 |
| 5 | 1 | `flags`: bit 0 = I-kare (video sıkıştırmadaki anahtar kare) |
| 6 | 2 | `seq`: köprünün sıra numarası; DJI'dan aldığı her karede bir artar, 65 536'da başa döner (sürüm 1'de 0) |
| 8 | 2 | genişlik |
| 10 | 2 | yükseklik |
| 12 | 8 | `t_bridge`: karenin köprüye vardığı an, ms |
| 20 | 8 | `pts`: DJI'ın verdiği zaman, ms (güvenilmez, bulgu K4) |
| 28 | 4 | `length`: ardından gelen bayt sayısı |

## Önemli işlevler

- **`Protocol.watchdog(now, lastStickAt, clientConnected, clientGoneAt)`:** sanal çubuk döngüsünün her adımında
  (50 ms) "gönder, durdur ya da bırak" kararını verir. Saf bir işlev olduğu için birim testi yazılabildi.
- **`DroneLink.vsTick`:** 20 Hz sanal çubuk gönderimi. Her hatayı yakalar, çünkü Java'nın zamanlayıcısı bir istisnada
  sessizce durur ve drone komutsuz kalırdı.
- **`DroneLink.telemetryJson`:** önbellekteki son değerlerden telemetri mesajını kurar.
- **`BridgeServer.send`:** bütün yazımlar tek bir arka plan iş parçacığında yapılır. DJI'ın yanıtları Android'in ana
  iş parçacığında gelir ve Android orada ağ yazımını yasaklar.
- **`BridgeServer.sendTelemetry`:** son değer kazanır; yazılmayı bekleyen eski telemetri yenisiyle değişir.
- **`BridgeServer.authenticate` ve `claim`:** sorgu-yanıt; sonra tek yer istasyonu yeri ve hello. Yer istasyonu ancak
  hello yazıldıktan sonra görünür olur; telemetri hello'dan önce gidemez.
- **`BridgeServer.readLoop`:** 1,5 s okuma zaman aşımı; Wi-Fi sessizce düşerse kopmayı yakalar. JSON olmayan satır
  atlanır, sayılır ve `log` ile bildirilir.
- **`VideoForwarder.listener`:** kareyi numaralar, başlıkla paketler ve o anki istemcinin kuyruğuna koyar; kuyruk
  taşarsa boşaltır.
- **`Protocol.proof`, `pcProven`, `fromLocalNetwork`, `readLine`:** kimlik kanıtı, yerel ağ denetimi ve 64 KB'la
  sınırlı satır okuma. Saf işlevler; JVM'de birim testleri var.

## Ayarlar

Köprü `kasif.toml` okumaz; ayarları derleme anında belirlenir.

| Yer | Ayar |
|---|---|
| `local.properties` (git dışı) | `DJI_API_KEY`: DJI uygulama anahtarı. `BRIDGE_KEY`: yer istasyonuyla ortak gizli anahtar (`scripts/anahtar.py`). Örneği: `local.properties.example`. |
| `app/build.gradle` | Sürüm 2.0.1; MSDK 5.18.0; `DRONE_ID` = `mini3-01`; Android 7.0 (API 24) ve üstü; yalnız arm64 |
| `build.gradle`, `gradle-wrapper.properties` | Android Gradle eklentisi 8.13.1, Kotlin 2.3.0, Gradle 9.2.1 |
| Derleme ortamı (bu bilgisayar) | JDK 25 (`C:\Program Files\Java\jdk-25`), Android SDK (API 35, derleme araçları 35.0.0). `local.properties` yoksa SDK'nın yeri `ANDROID_HOME` ile verilir. Bağımlılıklar `~\.gradle` önbelleğinde (2026-11-26'da indirildi, 378 MB). |
| `Protocol.kt` | Bağlantı noktaları, süreler, hız sınırları |

## Hata durumları

- **PC 1,5 s sessiz kalırsa:** bağlantı kapatılır; sanal çubuk 10 s sonra bırakılır. PC o süre içinde dönerse uçuş
  kaldığı yerden sürer.
- **Yerel ağdan gelmeyen bağlantı:** hemen kapatılır, sayılır.
- **Kimliğini kanıtlayamayan bağlantı:** "kimlik doğrulanamadı" yanıtıyla kapatılır, sayılır.
- **Kimliği kanıtlanmamış adresten video bağlantısı:** hemen kapatılır, sayılır.
- **Bozuk JSON satırı:** atlanır, sayılır, `log` ile bildirilir; bağlantı sürer.
- **64 KB'ı aşan satır:** bağlantı kapanır.
- **İkinci yer istasyonu:** kimliğini kanıtlasa da "meşgul" mesajıyla reddedilir.
- **Video kuyruğu taşarsa:** kuyruk boşaltılır; sonraki I-kareye kadar (en çok ~1 s) kare yollanmaz. Atılan kareler
  sıra numarasında boşluk bırakır.
- **`BRIDGE_KEY` yok ya da bozuk:** köprü çalışır ama hiçbir yer istasyonunu doğrulamaz; ekranda uyarı.
- **DJI bir komutu reddederse:** `ack` mesajında `ok: false` ve `err`.

## İnceleme bulguları (2026-11-25)

Öncelik: **Y** yüksek (güvenlik ya da emniyet), **O** orta (veri kalitesi), **D** düşük.

| No | Öncelik | Bulgu | Etkisi | Öneri |
|---|---|---|---|---|
| G1 | Y | 9000 bütün ağ arayüzlerini dinliyor; kimlik doğrulaması yok (`BridgeServer.kt:46`). | Aynı ağdaki herkes kalkış, iniş, kalibrasyon ya da GPS kilidini kaldırma gibi komutlar yollayabilir. İlk bağlanan kontrolü tutar; gerçek yer istasyonu "meşgul" yanıtı alır. | Ortak gizli anahtarla sorgu-yanıt (HMAC) doğrulaması; doğrulanmamış bağlantının hiçbir mesajı işlenmez. Sahibi onayladı (2026-11-26). Doğrulanmamış bağlantı tek yer istasyonu yerini tutamamalı. Köprü yalnız Wi-Fi arayüzünü dinlemeli: telefon hotspot ise mobil veri arayüzü de dinleniyor olabilir. |
| G2 | Y | 9001'de kimlik doğrulaması yok ve yeni istemci eskisinin yerini alıyor (`VideoForwarder.kt:69`). | Ağdaki biri kamera görüntüsünü izleyebilir ya da yer istasyonunun videosunu koparabilir. | Video yalnız 9000'de doğrulanmış PC'ye verilir. |
| G3 | Y | RTSP kullanıcı ve şifresi sabit: `admin`/`admin` (`MainActivity.kt:102`). | Açıldığında görüntü sızabilir. | 2.0 RTSP kullanmıyor. Sahibinin kararı (2026-11-26): kaldırılacak. |
| K1 | O | Telemetri değerlerinin kendi zaman damgası yok; `t` mesajın kurulduğu an. | Bir değer, damgasından 0–100 ms daha eski olabilir. Video ile telemetriyi hizalarken bu belirsizlik kalır. | Tutum ve gimbal için son güncellemenin anı eklenir ya da bu ikisi daha sık yollanır. Karar zaman hizalama ölçümünden sonra. Ölçüm (2026-11-27, iki masa testi): görüntünün gecikmesi aynı (p5 231 ms), fark 105 → 142 ms; seanstan seansa değişen telemetrinin bayatlığı ([MASA](MASA.md)). Düzeltildi (köprü 2.0.1, sahibinin onayıyla): `att_t`, `gimbal_t`; PC açıları bu anlara yerleştirir. Telefonda doğrulandı (üç masa testi, köprü iki kez yeniden başlatıldı): fark 180–188 ms; aynı kayıtlar eski yöntemle 80–158 ms. |
| K2 | O | Bozuk bir JSON satırı bağlantıyı koparıyor (`BridgeServer.kt:93`). | Tek hatalı satır, kopma ve 1 s sonra kontrolün bırakılması demek. Güvenli yönde ama gereksiz. | Satır atlanır, sayılır ve `log` ile bildirilir. |
| K3 | O | Video kuyruğu 90 kare, yani 3 s. | Ağ yavaşlarsa kareler 3 s'ye kadar bayatlayabilir. Kayıtlarda en kötü köprü → PC gecikmesi 1,9 s. | Kuyruk ~0,5 s'ye indirilir; atılan kare sayısı olay olarak bildirilir. |
| K4 | O | `pts` güvenilmez. Çoğunlukla `t_bridge`'den oturuma göre sabit 0–64 ms ileride; bazı karelerde `t_bridge`'e tam eşit. Bir kayıtta karelerin %10'unda geri gidiyor. | Kare zamanı olarak kullanılamaz. Köprüye varıştan "sonra" gösterdiği için yakalama anı da olamaz. | PC kare zamanı olarak `t_bridge` kullanır; `pts` yalnız kaydedilir. |
| K5 | D | Damgalar duvar saatiyle atılıyor. Telefon ile PC saatleri oturuma göre −0,4 ile +1,8 s arasında farklı ve fark oturum içinde kayıyor. | Video ve telemetri aynı telefon saatiyle damgalandığı için aralarındaki hizalama bozulmaz; yalnız PC tarafındaki gecikme hesabı kayar. | Saat farkı kayıtta zamanla ara değerlenir. Köprüye monotonik saat (`elapsedRealtime`) eklenmesi düşünülebilir. |
| K6 | D | Telemetri yazım kuyruğu sınırsız (`BridgeServer.kt:142`). | Bağlantı tek yönde yavaşlarsa eski telemetri birikir ve geç gelir. | Son değer kazanır: yollanmamış eski telemetri atılır. |
| K7 | O | Yarış durumu (race condition): video istemcisi değişirken eski yazıcı 1 s'ye kadar kuyruktan paket alabilir (`VideoForwarder.kt:97`). | Yeni istemcinin ilk I-karesi kaybolabilir; ~1 s çözülemeyen görüntü. Kayıp kare koruması sayesinde bozuk kare haritaya girmez. | İstemci başına kuyruk ya da kuşak sayacı. Sahibi kritik buldu (2026-11-26); madde 9'da ilk düzeltilecekler arasında. |
| K8 | D | Satır uzunluğu sınırsız (`readLine`). | Kötü niyetli bir istemci telefonun belleğini doldurabilir. | Satır sınırı (ör. 64 KB). G1 çözülünce önemi azalır. |
| K9 | D | Yorumlar 1.0 dosyalarını gösteriyor (`docs/PROTOKOL.md`, `ground_station/gs/protocol.py`). | Yanıltıcı. | Köprü değişiklikleriyle birlikte düzeltilir. |

**Düzeltmeler (madde 9, 2026-11-26).** Kod yazıldı, derlendi ve birim testleri geçti. 2026-11-27'de telefona kuruldu
(POCO X3 Pro, Android 13; köprü 2.0.0) ve drone'la masada denendi: el sıkışma geçti; 30 s'de 893 kare ve 300
telemetri, kayıp ve sıra boşluğu yok; köprüden PC'ye gecikme medyan 5 ms, p95 10 ms ([OLCUM](OLCUM.md)).

| No | Ne yapıldı |
|---|---|
| G1 | Sorgu-yanıtla kimlik doğrulama; köprü de kanıtlar. Yalnız yerel ağdan bağlantı (3.0.1'den beri USB de: `adb forward`, 127/8; sahibinin kararı, 2026-12-17). Doğrulanmamış bağlantı yer tutamaz. |
| G2 | Video yalnız kimliği kanıtlanmış yer istasyonunun adresine; o koparsa video da biter. |
| G3 | RTSP kaldırıldı: düğme, ayarlar, sabit kullanıcı ve şifre. |
| K2 | JSON olmayan satır atlanır, sayılır, `log` ile bildirilir. |
| K3 | Video kuyruğu 15 kare (~0,5 s). Atılan kareler, olay mesajı yerine sıra numarasındaki boşlukla görünür. Böylece köprünün bilmeden attığı kareler de görünür (K7 gibi bir hatada). |
| K6 | Telemetride son değer kazanır. |
| K7 | Her video istemcisinin kendi kuyruğu var; eski yazıcı yeni istemcinin karesini alamaz. |
| K8 | Satır 64 KB ile sınırlı; aşan bağlantı kapanır. |
| K9 | Yorumlar 2.0 belgelerini gösteriyor. |

K1 köprü 2.0.1'de düzeltildi (2026-11-27). K4 ve K5 açık; ikisini de PC hesaba katıyor:

- **K4:** kare zamanı `t_bridge`.
- **K5:** ölçüm aracından sonraki değerlendirme (2026-11-29): köprüde değişiklik gerekmiyor. PC saat farkını yarım
  saniyede bir yeniden ölçüyor; son 10 s'lik pencere kaydığı için kayma da izleniyor ([KAYNAK](KAYNAK.md)). Ölçülen
  kayma milyonda −227 ile +13 arasında ([OLCUM](OLCUM.md)). Faz 6'nın gecikme telafisi (emniyet) köprünün saatiyle
  çalışır; fark yarım saniyede bir ölçüldüğü için kayma etkisiz.

**Doğru bulunanlar:**
- Bekçi kararı saf bir işlev; birim testi var.
- Sanal çubuk döngüsü hiçbir hatada durmuyor.
- Bütün ağ yazımları tek bir iş parçacığında yapılıyor.
- Okuma zaman aşımı sessiz kopmayı yakalıyor.
- Hız sınırları köprüde de uygulanıyor.
- Tehlikeli ayarlar reddediliyor: kumandadan durdurmayı kapatan `NEVER` kabul edilmiyor; kalibrasyon yalnız yerde ve
  motorlar kapalıyken yapılabiliyor.

## Kayıtlardan ölçümler (ölçüm aracı, 2026-11-26)

**Kapsam:**
- 37 kaydın 21'inde video var. Bunlardan biri (`20261105_155658_143`) 1.0'ın sahte köprüsünden geliyor: `pts` sıfırdan
  başlıyor ve ~9 kare/s. Bu kayıt sayılara katılmadı.
- Ölçen `scripts/olc.py`; kayıt kayıt sonuçlar [OLCUM](OLCUM.md)'da. 2026-11-25'teki ilk sayılar geçici bir betikten
  geliyordu; araç onları doğruladı.

| Ölçü | Sonuç |
|---|---|
| Paketlerin dosyadan ayrılması | 21/21 kayıtta `frames.csv`'deki bayt toplamı video dosyasının boyutuna eşit: her paket dosyadan birebir ayrılabilir. |
| Video | Hep H.264, 1280×720; High profil, B-kare yok, her kare referans kare ([COZUCU](COZUCU.md)) |
| Kare aralığı (`t_bridge`) | Medyan 33 ms (30 kare/s); %5–95 dilimi 21–45 ms |
| I-kare | Her 29 pakette bir (~0,97 s) |
| Uzun aralık (100 ms'den uzun) | Kayıt başına 0–5. En uzunları 7,0 s (ardından I-kare) ve 2,5 s (ardından P-kare: kare kaybolmamış, geç gelmiş). Kayıp kare koruması yalnız `20261105_204347_039`'da tetikleniyor: 2 duraklama, 26 kare ([KORUMA](KORUMA.md)). |
| Köprü → PC video gecikmesi | Medyan 6–11 ms; p95 19–41 ms; en kötü 1,9 s (kopma anları) |
| Saat eşitleme | Gidiş-dönüş medyanı 9–14 ms (birkaç saniyelik kayıtlar hariç). Saat farkının kayması çoğu kayıtta milyonda −2 ile +13; birinde milyonda −227 (`20261105_204347_039`; 15,7 dakikada ~210 ms). 78 s'lik bir kayıttaki +86, az örnekten. |
| Telemetri | 10 Hz; aralıkların %90'ı 99–101 ms. Boşluk yalnız bağlantı kopmalarında; bozuk satır yok. |
| Video ile telemetri arasındaki fark | 95–185 ms; seansın içinde tutarlı, seanstan seansa değişiyor ([OLCUM](OLCUM.md)) |
| Kod çözme | 110 763 paketin hepsi hemen tek kare veriyor; çözme hatası yok. Paket başına medyan 0,7–2,1 ms, p95 en çok 3,7 ms ([COZUCU](COZUCU.md)) |

**Kayıtlardan ölçülemeyen:** kameradan köprüye gecikme. Bu, DJI'ın içinde geçen süredir. 1.0'da ~250 ms ölçülmüştü,
ama 1.0'ın ölçümlerine güvenilmiyor. Ölçmek için bir masa testi gerekir: drone kamerası, PC ekranında akan bir zaman
koduna bakar. Video ile telemetri arasındaki fark bunun alt sınırını veriyor: gecikme en az ~95–185 ms. Masa testinde
ölçüldü (2026-11-27): kameradan köprüye p5 230–238 ms, beş seansta ([MASA](MASA.md)).

## Testler

- **`ProtocolTest.kt` (12 test; sözleşme 3'ün ikisi 2026-12-11'de eklendi: oturum anahtarı, imzalı satır ve video
  imzası PC'yle aynı; imzasız, sırası atlamış, yönü ters, değiştirilmiş ya da başka oturumun satırı reddedilir):** bekçi kararları, tehlikeli ayarlar, video başlığında sıra numarası, kimlik kanıtı
  (PC ile ortak örnek), kanıtın öteki taraf için kullanılamaması, PC'nin kanıtının denetimi, soru ve anahtar biçimi,
  yerel ağ denetimi (hotspot, /28, mobil veri /32, taşıyıcı adresleri, IPv6), sınırlı satır okuma. JVM'de Gradle ile
  çalışır. 2026-11-26'da 10/10 geçti; derleyici uyarısı yok. Kalite kapısında değil, çünkü Android SDK istiyor.
  `android_bridge` klasöründe:

  ```powershell
  $env:JAVA_HOME = "C:\Program Files\Java\jdk-25"; $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"; .\gradlew.bat testDebugUnitTest assembleDebug --offline
  ```
- **PC tarafının sözleşme testleri** (`tests/unit/test_protocol.py`, [ILETISIM](ILETISIM.md)):
  - `Protocol.kt`'deki sabitler Python'dakilerle aynı;
  - video başlığı bayt bayt doğru;
  - `ProtocolTest.kt`'deki örnek kanıt PC'de de aynı çıkıyor;
  - örnek mesajlar doğru çözülüyor.
- **Sahte köprüyle uçtan uca** (`tests/integration/test_live.py`, [SAHTE_KOPRU](SAHTE_KOPRU.md)): yanlış anahtarlı
  yer istasyonu, anahtarı bilmeyen köprü, kimliksiz video bağlantısı, köprüde atılan kareler.
- **Kayıt testleri** (`tests/integration/test_recordings.py`, [KAYIT](KAYIT.md)): bütün kayıtların bütün satırları
  sözleşmeye uyuyor.

## 25010

- **Bilgi güvenliği:** G1–G3 kapandı ([KALITE.md](../KALITE.md)). Kodda düzeltildi; Kotlin birim testleri (kanıt,
  yerel ağ) geçti; 2026-11-27'de telefonda el sıkışma geçti (köprü 2.0.0 ve 2.0.1). Yanlış anahtar gerçek telefonda da
  reddedildi (2026-12-19, köprü 3.0.2, USB'den: 8 denemenin 8'i).
- **Güvenilirlik (hata toleransı):** bekçi ve okuma zaman aşımı var; K2 ve K7 kodda düzeltildi.
- **Uyumluluk (birlikte çalışabilirlik):** sözleşme testleri.
- **Performans (zaman davranışı):** gecikme, titreşim ve kayıp ölçümleri.

## Bilinen sınırlar

- Köprüdeki her değişiklik derleme ve telefona kurulum ister; sahibiyle birlikte yapılır.
- **Mesajlar imzalı ama şifrelenmiyor** (sözleşme 3, 2026-12-11). Trafiğin arasına girebilen biri görüntüyü
  izleyebilir, ama mesajları değiştiremez ve araya mesaj sokamaz. Bunun için de önce hotspot'un Wi-Fi şifresini bilmesi
  gerekir; bu şifre güçlü tutulmalı.
- [x] **Sözleşme 3'ün köprüsü telefona kuruldu** (Claude, 2026-12-17; sahibinin isteğiyle): önce 3.0.0, sonra 3.0.1
  (`adb install -r`, POCO X3 Pro). Eski köprü (2.0.1) yeni PC'yle bağlanmazdı: sürümler uyuşmaz, PC "köprü
  güncellenmeli" der.
- **USB'den bağlantı** (3.0.1; sahibinin kararı, 2026-12-17: "usb üzerinden bağlanmayı kabul etsin"): G1 genişledi;
  özel ağdaki aynı alt ağın yanında iki ucu da 127/8 olan bağlantı (PC'nin `adb forward`ı telefonun içinden bağlanır)
  kabul edilir. Kimlik doğrulaması her durumda gerekir. Telefondaki başka bir uygulama da 127/8'den bağlanabilir, ama
  anahtarı bilmeden kimliğini kanıtlayamaz. Masada (drone kapalı, 2026-12-17): el sıkışma iki yönde geçti, 20 s'de 200
  telemetri, atlanan satır 0. Kotlin testleri 13/13. Kumanda takılıyken kullanılamaz (yukarıda, "Bağlantı yolları").
- **3.0.1 gerçek drone'la uçtu** (2026-12-18, 20 dk): görüntü, telemetri, gimbal, sanal çubuk ve pilotun devralması çalıştı
  ([UCUS_20261218](../raporlar/UCUS_20261218.md)).
- **3.0.2 (kuruldu, 2026-12-19):** pilot kumandanın çubuğunu 0,15'ten çok itince köprü sanal çubuğu kendisi bırakır
  (`Protocol.touched`, `vsTick`). Bir çubuk hiç bildirilmediyse `rc`'de 0 sayılır, ötekileri gizlemez. Gerçek uçuşta üç kez
  çalıştı (2026-12-19 akşamı).
- **3.0.3 (derlendi, 2026-12-20; telefona kurulmadı):** ekranda görüntünün köşesinde drone'un kalan pili ve DJI'ın tahmin
  ettiği süre, büyük yazıyla (sahibinin isteği): %30'un altında turuncu, %20'nin altında kırmızı. İkinci akşamın
  kopmalarından sonra üç değişiklik daha
  ([UCUS_20261219](../raporlar/UCUS_20261219.md)). Sanal çubuk yer istasyonu kopunca 1 değil 10 s sonra kapanır. Video
  soketinin yollama tamponu 64 KB: sistemin seçtiği büyük tampon yavaş ağda 3,7 s'lik bayat görüntü biriktiriyor,
  telemetri onun arkasında bekliyordu. Kontrol satırları Wi-Fi'da öncelikli (DSCP EF). Son ikisinin etkisi gerçek
  telefonda ölçülmedi.
- Video için yalnız adres denetleniyor. Aynı ağda adres taklidi (ARP sahteciliği) yapabilen biri görüntüyü alabilir;
  koşulu yukarıdakiyle aynı.
- Anahtar APK'ya gömülü; APK paylaşılmamalı. Anahtar sızarsa iki dosyadaki satırlar silinir, `scripts/anahtar.py`
  yenisini üretir ve köprü yeniden derlenir.
- Kameradan köprüye gecikme kayıtlardan ölçülemez; yalnız masa testiyle ölçülür ([MASA](MASA.md)).
- Telefonun ve PC'nin saatleri ortak bir kaynağa bağlı değil; aradaki fark her oturumda yeniden bulunur.
