# Kaynak (`kasif.source`, `kasif.live`)

## Ne için

Sistemin geri kalanı (kare seçici, Nested, harita) hep aynı şeyi ister: bir resim, çekildiği an ve o anda drone'un
duruşu. Bu veri iki yerden gelebilir: canlı olarak drone'dan ya da diskteki bir kayıttan. Kaynak bu farkı gizler.

Benzetme: televizyonun kaynak seçicisi. Görüntü antenden de gelse USB bellekten de gelse ekran onu aynı biçimde
gösterir. Böylece her şey evde kayıtlarla denenir; uçuşta aynı kod çalışır.

```mermaid
flowchart LR
    kayit["Kayıt kaynağı: dosyalar"] --> birlestirici
    canli["Canlı kaynak: köprü 9000 + 9001"] --> birlestirici
    subgraph birlestirici["Assembler (ikisinde de aynı)"]
        fis["Fiş okuyucu"] --> koruma["Kayıp kare koruması"]
        koruma --> cozucu["Kod çözücü"]
        cozucu --> aci["Açıların ara değerlenmesi"]
    end
    birlestirici --> kare["Frame"]
```

## Girdi ve çıktı

- **Kayıt kaynağı (`RecordingSource`):** H.264 videolu bir `recording.Recording` ([KAYIT](KAYIT.md)).
- **Canlı kaynak (`LiveSource`):** köprünün adresi (telefonun IP'si, 9000) ve köprüyle ortak gizli anahtar
  (`config.bridge_key`).
- **Çıktı:** `Frame` akışı, sırayla. Her karede şunlar var:
  - **Numarası ve zamanı:** zaman telefonun saatiyle, ms; karenin köprüye vardığı an.
  - **Türü:** I-kare mi, değil mi.
  - **Kullanılabilir mi:** kayıp kare korumasından geçti ve çözüldü ([KORUMA](KORUMA.md)). Haritaya yalnız bunlar
    girer.
  - **Çekildiği andaki açılar:** gövde ve gimbal açıları, derece. Telemetri saniyede 10 kez, kare 30 kez geldiği için
    açılar iki telemetri arasında hesaplanır (ara değerleme). Örnek: gimbal 100. ms'de −30°, 200. ms'de −32° ise
    150. ms'de çekilmiş kare için −31° alınır. Kare, çekildiği andan ~100–185 ms sonra damgalanır; açılar damgadan
    değil çekildiği andan alınır (aşağıda, "Video ile telemetri arasındaki fark").
  - **Çekildiği andaki hız, yükseklik ve ToF** (Faz 3, kare seçici için): hız m/s (kuzey-doğu-aşağı), barometrik
    yükseklik ve ToF metre. Açılar gibi ara değerlenir ama mesajın anına göre; ToF bir tarafta yoksa (DJI
    kullanmıyor) bilinmiyor. Kare seçici yer değiştirmeyi bunlardan bulur ([SECICI](SECICI.md)).
  - **Resmin kendisi:** çözülmüş görüntü. Renkli resme (`rgb()`, ~1 ms) yalnız kullanılacak kare çevrilir. Nested
    saniyede 1–2 kare kullanacak; 30'unu da çevirmek boşa iş olur.

## Nasıl çalışır

### Ortak parça: Assembler

Paketleri ve telemetriyi geliş sırasıyla alır.
- **Telemetrinin bekçisi:** her telemetri örneği önce fiziksel sınırlardan geçer ([SINIRLAR](SINIRLAR.md)); sınırı
  aşan örnek (ör. 0,1 s'de 150° dönmüş yaw) hiçbir kareye girmez, sayılır ve günlüğe yazılır.
- **Paket:** fişi okunur, koruma "kullanılabilir" derse çözülür. Kullanılamayan kare çözülmez bile: çözülse yanlış
  çıkardı.
- **Çekildiği an:** damga − video ile telemetri arasındaki fark (`lag.lag_ms`). Fark uçarken öğrenilir; aşağıda.
- **Bekleme:** kare, çekildiği andan sonraki telemetri gelene kadar bekletilir. Çekildiği an damgasından ~100–185 ms
  önce olduğu için o telemetri çoğu zaman çoktan gelmiştir; kare beklemeden çıkar. Telemetri hiç gelmezse 500 ms (akış
  zamanı) sonra açısız verilir.
- **Ara değerleme:** önceki ve sonraki açı değeri arasında doğrusal. Yaw kuzeyden geçerken 179°'den −179°'ye atlar;
  ara değer 0° değil 180° olmalı. Açı farkı bu yüzden −180 ile 180 arasına getirilerek hesaplanır.
- **Açının zamandaki yeri (K1):** köprü 2.0.1'den beri açının DJI'dan köprüye vardığı anı da yolluyor; tutum ve
  gimbal ayrı ayrı o anlara yerleşir (`protocol.placed`). Eski köprüde mesajın anı; o zaman değer 0–100 ms bayat
  olabiliyordu ve bu bayatlık seanstan seansa değişiyordu. Kare, çekildiği andan sonraki açı değeri gelene kadar
  bekler; gimbal kımıldamıyorsa (aynı an yineleniyor) mesajın anı yeterli, fazladan beklemez. DJI değeri yalnız
  değişince yolluyor: masa testlerinde gimbal dururken mesajların neredeyse hepsinde aynı an yinelendi.
- **Açı bilinmiyor (None):** iki telemetri arası 250 ms'den uzunsa ya da köprü bir açıyı bilemeyip `null` yollamışsa.
- **Seçilmeyenler:**
  - Açıyı en yakın telemetriden almak: 100 ms'ye kadar eski olurdu.
  - İleriye tahmin (dışa değerleme): ani bir dönüşte yanlış olurdu.

Kumanda çubukları ve DJI'ın konum kaynağı (köprü 3.0.0) ara değerlenmez: kareye, çekildiği andan önceki son
telemetrinin değeri yazılır (`Frame.sticks`, `Frame.positioning`).

### Video ile telemetri arasındaki fark

İkisi de telefonda, köprüye vardıkları anda damgalanıyor. Ama görüntü daha uzun yoldan geliyor: sıkıştırma, radyo,
kumanda, USB. Bu yüzden bir kare, aynı anın telemetrisinden daha geç damgalanır. Ölçüm aracı farkı kayıtlardaki gimbal
taramalarından ve gövde dönüşlerinden ölçtü ([OLCUM](OLCUM.md)):
- Her seansın içinde fark tutarlı: çeyrekler arası ~15–25 ms; uçuş boyunca kaymıyor.
- Seanstan seansa değişiyor: gerçek uçuşlarda 95–190 ms. Nedeni bilinmiyor.

Bu yüzden fark sabit değil, uçarken öğrenilir ([FARK](FARK.md)). Assembler her kareyi ve telemetriyi tahminciye de
verir. Drone uçarken kamera her döndüğünde tahminci o dönüşün farkını ölçer: gimbal taraması, kamera önüne bakarken
gövde dönüşü (görüntü kayar) ya da aşağı bakarken gövde dönüşü (görüntü döner). Fark, son 5 kabul edilen ölçümün
medyanıdır. Her kalkışta yeniden öğrenilir; o zamana kadar son bilinen değer, ilk uçuşta 185 ms kullanılır (köprü
2.0.1 ile fark seanstan bağımsız: masa testlerinde 180–188 ms).
Düzeltmesiz kalsaydı kamera 30°/s dönerken 185 ms'lik fark 5,6° açı hatası demekti.

### Kayıt kaynağı

Paketleri ve telemetriyi köprü zamanı sırasıyla Assembler'a verir. Kayıt bir kez okunur, dosya gibi.

### Canlı kaynak

Üç iş parçacığı çalışır:
- **Kontrol (9000):** önce el sıkışır: köprünün sorusuna anahtarla imzalı kanıtını yollar, köprünün `hello`'sundaki
  kanıtı denetler ([KOPRU.md](KOPRU.md), kimlik doğrulama). El sıkışmadaki her hata bağlantıyı bitirir. Sonra yarım
  saniyede bir ping atar ve köprünün yolladıklarını okur:
  - `hello` doğrulanınca video bağlantı noktasını alır ve videoya bağlanır;
  - `telem` Assembler'a gider;
  - `pong` saat farkına eklenir;
  - `log` günlüğe yazılır;
  - `ack` (komutun yanıtı) `acks`'e yazılır; yapılmayan komut günlüğe;
  - `event`'lerden yalnız DJI'ın kalkışa izin vermeyişi (`takeoff_fail`, `motor_fail`) kullanılır: sonuncusunun nedeni
    `refusal`'da durur, klavye pilota söyler ([ELLE_UCUS](ELLE_UCUS.md)).

  Bağlanamazsa nedeni `trouble`'da, pilota sade dille; pencere beklerken gösterir.

  Komutları da yalnız bu iş parçacığı yollar: ping'lerle karışmaz.
- **Video (9001):** başlığı ve kareyi okur. Köprünün sıra numarasındaki boşlukları sayar (`bridge_dropped`): köprü o
  kareleri kuyruğu taştığı için attı. Köprü sonra I-kareden devam ettiği için bu kayıp bozuk kare doğurmaz; yalnız
  sayılır ve günlüğe yazılır ([KORUMA](KORUMA.md), kural 4).
- **Okuyan:** `for frame in source`. İkisinden gelenleri geliş sırasıyla Assembler'a verir.

Kayıt cihazı verilirse kontrol ve video iş parçacıkları aldıklarını hemen ona yazar ([KAYIT](KAYIT.md)). Okuyan
taraf yavaşlasa da kayıt eksik kalmaz.

Ping iki iş görür:
- Köprünün bekçisi 1,5 s mesaj alamazsa PC'yi kopmuş sayar ve sanal çubuğu bırakır; ping bunu önler.
- Pong'a köprü kendi saatini ekler; saat farkı buradan bulunur.

PC saati (`live.now_ms`): pinglerin, pongların ve karelerin PC'ye varış anları bununla damgalanır. Başlangıcını bir
kez duvar saatinden alır, sonra kesin sayaçla (QueryPerformanceCounter) ilerler. Neden: Python 3.12'nin `time.time()`'ı
Windows'ta, o an çalışan programlara göre 1 ms ya da 15,6 ms adımla ilerliyor; gidiş-dönüş ve gecikme ölçümü 15,6
ms'lik adıma dayanamaz. Aynı süreçteki bütün damgalar bu saatten: kayıt cihazı ve masa testinin ekran işareti de
([MASA](MASA.md)).

**Saat farkı.** Fark = köprünün saati − (pingin gidişi + pong'un dönüşü) / 2. Son 10 s'deki örneklerden gidiş-dönüşü en
kısa olan alınır: yolda en az beklemiş olan en doğrusudur. Pencere kaydığı için saatlerin zamanla kayması da izlenir.

Saat farkı video ile telemetri eşlemesinde kullanılmaz; ikisi de telefonun saatiyle damgalanıyor. Sahibinin isteğiyle
burada tutulan liste, saat farkını kullanan ya da kullanacak bileşenler:
- kayıt cihazı ([KAYIT](KAYIT.md)): her pong'un örneğini `clock.jsonl`'a yazar; kayıttan yapılan ölçümler onu kullanır;
- ölçüm aracı (madde 8): telefondan PC'ye gecikme;
- gecikme telafisi ve bayat veri koruması (Faz 6 ve sonrası): verinin "şimdi" kaç ms geride olduğu;
- ileride PC'ye doğrudan bağlanacak ek bir kamera ya da algılayıcı.

Bedeli, zaten atılan pinge eklenen tek bir sayı.

**Kopma ve yeniden bağlanma:**
- Kontrol bağlantısı koparsa, köprü 1,5 s susarsa ya da bağlantıyı kapatırsa yeniden bağlanılır (varsayılan 1 s sonra).
- Köprü yeni bağlantıya videoyu I-kareden başlatır. Aradaki kareler hiç gelmez; bozuk kare de olmaz.
- Video 5 s hiç kare getirmezse yalnız video yeniden bağlanır. Köprü DJI'ın video dinleyicisini o zaman tazeler; drone
  kapanıp açılınca bu gerekiyor.
- Paket numarası bağlantılar boyunca artmaya devam eder.

## Önemli işlevler

- **`Frame.rgb()`:** renkli görüntü (yükseklik × genişlik × 3).
- **`Assembler.packet(index, t, payload, codec)` / `telemetry(sample)` / `finish()`:** paket ve telemetriyi alır;
  hazır kareleri döndürür.
- **`Assembler(lag)`:** `lag` video ile telemetri arasındaki farkın tahmincisi; verilmezse uçarken öğrenen bir tane
  kurulur. Testler sabit bir fark verebilir (`LagEstimator(..., learn=False)`).
- **`RecordingSource(rec, lag)`:** kayıttaki kareler.
- **`LiveSource(host, port, key=..., retry_s=..., recorder=...)`:** canlı kareler; `recorder` verilirse gelen her
  şey kayda yazılır.
  - `wait_connected(timeout_s)`: köprüyle kimliği doğrulanmış bağlantıyı bekler.
  - `last_telemetry`: en son gelen telemetri (ör. gimbal komutla hedefine vardı mı).
  - `command(name, args)`: köprüye komut yollar; yanıtı `acks`'e düşer. Kimliği doğrulanmış bağlantı yoksa
    yollanmaz. Bağlantı koparsa yollanmamış komutlar atılır: eski bir komut sonradan gitmesin.
- İki kaynakta da:
  - `lag.lag_ms`: o anki video–telemetri farkı; `lag.windows`: ölçülen dönüşler.
  - `guard`: kayıplar.
  - `limits`: telemetrinin bekçisi; `rejected` atılan örnek sayısı ([SINIRLAR](SINIRLAR.md)).
  - `clock.offset_ms`: köprü saati − PC saati.
  - `connections`: kurulan bağlantı sayısı.
  - `bad_lines`: atlanan satır sayısı.
  - `bridge_dropped`: köprünün attığı kare sayısı.
  - `close()`: kaynağı kapatır.

## Ayarlar

Yok. Süreler kodda, gerekçeleriyle:

| Sabit | Değer | Anlamı |
|---|---|---|
| `protocol.PING_PERIOD_MS` | 500 | Bekçinin süresinin üçte biri; iki ping kaybolsa da bağlantı düşmez |
| `lag.INITIAL_MS` | 185 | İlk dönüş ölçülene kadarki video–telemetri farkı ([FARK](FARK.md)) |
| `source.WAIT_MS` | 500 | Karenin telemetrisini en çok bekleyeceği süre (akış zamanı) |
| `source.TELEMETRY_GAP_MS` | 250 | Bundan uzun telemetri boşluğunda açı bilinmiyor |
| `live.VIDEO_SILENCE_S` | 5 | Bu kadar kare gelmezse video yeniden bağlanır |

## Hata durumları

| Durum | Davranış |
|---|---|
| Sözleşmeye uymayan satır (bozuk JSON, sayı olmayan alan) | Atlanır, sayılır (`bad_lines`); bağlantı kopmaz |
| Köprünün sözleşme sürümü 2 değil | Bağlantı kapanır, yeniden denenir; günlükte "köprü güncellenmeli" |
| Köprü PC'nin kimliğini doğrulayamadı (anahtar farklı) | Köprünün "kimlik doğrulanamadı" satırı günlüğe yazılır; yeniden denenir |
| Köprünün kanıtı tutmuyor (anahtarı bilmiyor) | Bağlantı bırakılır, yeniden denenir; telemetrisi kullanılmaz |
| Köprünün sıra numarasında boşluk | Sayılır (`bridge_dropped`), günlüğe yazılır |
| Telemetri fiziksel sınırı aşıyor | Örnek atılır, sayılır (`limits.rejected`), günlüğe yazılır ([SINIRLAR](SINIRLAR.md)) |
| Satır sonu gelmeden 1 MB | Bağlantı kapanır, yeniden denenir |
| Köprü 1,5 s sessiz ya da bağlantıyı kapattı | Yeniden bağlanılır |
| Köprü "meşgul" (başka yer istasyonu bağlı) | Günlüğe yazılır; köprü bağlantıyı kapatınca yeniden denenir |
| Video 5 s sessiz | Video yeniden bağlanır |
| H.264 dışında kodek | Kareler kullanılmaz (fiş denetlenemez) |
| Kayıtta video yok ya da H.264 değil | `ValueError` |

## Testler

- **`tests/unit/test_source.py` (15 test):** sentetik kayıtlar (libx264, 30 kare/s, telemetri 10 Hz, karelerden
  0,5 s önce başlar).
  - Her kare çözülmüş ve açısıyla gelir; gövde 10 °/s dönerken açı, karenin çekildiği ana (damga − fark) doğru ara
    değerlenir. 290. ms'de damgalanan kare 150. ms'nin açısını alır ve beklemeden çıkar.
  - Kuzeyden geçen yaw doğru ara değerlenir.
  - Hız, yükseklik ve ToF da çekildiği ana ara değerlenir; ToF bir tarafta yoksa bilinmiyor.
  - Kaybolan kareden sonra I-kareye kadar kareler kullanılmaz. Aynı kareleri doğrudan çözmek hata vermez ama yanlış
    renk verir (sessiz bozulma).
  - Telemetrisiz kayıt; bekleme ve 500 ms sınırı; köprünün bilmediği açı.
  - Fiziksel sınırı aşan telemetri örneği kullanılmaz: kare, sağlam iki örnek arasından ara değerlenir.
  - Okunamayan, çözülemeyen, başka kodekte ya da B-kareli paket.
- **`tests/integration/test_live.py` (23 test):** canlı kaynak, sahte köprüye bağlanır ([SAHTE_KOPRU](SAHTE_KOPRU.md));
  sözleşme 3'ün dört testi: imzası tutmayan köprü satırı bağlantıyı düşürür, imzasız istasyon satırı köprüyü kapatır,
  sahte video karesi reddedilir ve video yeniden bağlanır.
  - 60 kare: her kare kayıttaki sırayla ve açısıyla gelir. Ping, bağlantıyı 2 s boyunca tek bağlantıda tutar. Saat farkı
    5 ms içinde bulunur.
  - PC saati milisaniyenin altında adımla ilerler ve duvar saatine bağlı.
  - Komut yalnız kimliği doğrulanmış bağlantıdan gider, yanıtı saklanır; bilinmeyen komutun reddi günlüğe yazılır.
    Köprü yokken komut yollanmaz; eski bağlantıdan kalan komut atılır.
  - Radyoda kaybolan kare (köprünün numarası atlamaz); köprüde atılan kareler (numara atlar, bozuk kare yok); Wi-Fi
    kopması ve yeniden bağlanma.
  - Kimlik: yanlış anahtarlı istasyon reddedilir ve yer tutamaz; anahtarı bilmeyen köprü bırakılır; kimliği
    kanıtlanmamış video bağlantısı kapatılır.
  - Köprü ikinci yer istasyonunu reddeder; ping atmayan istasyonu 1,5 s'de düşürür.
  - Bozuk satır bağlantıyı koparmaz.
  - Eski sürüm, satırı bitmeyen, susan ya da bağlantıyı kapatan köprü bırakılır ve yeniden denenir.
  - Sessiz video yeniden bağlanır.
- **`tests/integration/test_protection.py`:** gerçek bir uçuşun ilk 300 karesi; hepsi kullanılabilir, en az 295'i
  açılarıyla.
- **`tests/integration/test_live_recording.py`:** canlı kaynak kayıt cihazıyla; kayıttan oynatılan kareler canlıda
  görülenlerle aynı ([KAYIT](KAYIT.md)).

## 25010

- **İşlevsel uygunluk:** kayıt ve canlı kaynak aynı Assembler'ı kullanır; kayıtla yapılan test canlıyı da sınar.
- **Güvenilirlik:**
  - kurtarılabilirlik: yeniden bağlanma hata enjeksiyonuyla denendi;
  - hata toleransı: bozuk satır bağlantıyı koparmaz.
- **Uyumluluk:** köprünün sözleşmesi, sürüm 2 ([ILETISIM](ILETISIM.md)).
- **Bilgi güvenliği:** yalnız anahtarı bilen köprüyle konuşulur ([KOPRU.md](KOPRU.md), kimlik doğrulama).
- **Performans:** kare, telemetrisi için çoğu zaman hiç beklemez (çekildiği an damgasından ~100–185 ms önce). Fark
  tahmincisi kare başına ~2,5 ms ekler (kayma ve dönme).
- **İşlevsel uygunluk (doğruluk):** açılar karenin çekildiği andan alınır; video–telemetri farkı ölçülüp düzeltildi.

## Bilinen sınırlar

- **Video ile telemetri arasındaki fark yalnız kamera dönerken öğrenilir.** Her kalkıştan sonra ilk dönüşe kadar son
  bilinen değer, ilk uçuşta 185 ms kullanılır; durum satırı o zaman gimbal taraması ister ([FARK](FARK.md)).
- Kimlik doğrulama ve köprünün sıra numarası gerçek köprüde 2026-11-27'de masada denendi (iki kayıt, 130 s; kayıp ve
  sıra boşluğu yok). Uçuşta, kopma ve yeniden bağlanmayla yalnız sahte köprüyle denendi.
- Okuyan taraf yavaşlarsa kareler bellekte birikir. Ağır iş (Nested) ayrı süreçte çalışacağı için okuyan taraf hızlı
  kalmalı.
- H.265 desteklenmiyor (kayıp kare denetimi yok).
