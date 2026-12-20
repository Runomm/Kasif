# Kayıt: kayıt cihazı ve okuyucu (`kasif.recorder`, `kasif.recording`)

## Ne için

Bir uçuşun kaydı, drone olmadan da tekrar tekrar işlenebilmeli: testler, ölçümler ve algoritma denemeleri hep aynı
veriyle yapılır.
- **Kayıt cihazı:** uçuş sırasında köprüden gelen her şeyi diske yazar.
- **Okuyucu:** bir kayıt klasörünü açar ve içindekileri doğrulanmış olarak verir.

Benzetme: uçağın kara kutusu. Uçuş boyunca gelen her şeyi olduğu gibi yazar; uçuş sonra yerde defalarca yeniden
oynatılır.

2.0 kayıtları 1.0'ın biçimiyle yazılır; okuyucu ikisini de okur. Kayıtlar oda görüntüsü içerir; depoya girmez.
Klasörü `paths.recordings` ayarı gösterir ([AYARLAR](AYARLAR.md)).

## Girdi ve çıktı

**Kayıt biçimi:** bir klasör. Adı kaydın başladığı an: `20261126_153000_123` (tarih, saat, ms).

| Dosya | İçerik |
|---|---|
| `meta.json` | Bağlantı bilgisi (`host`, `port`), başlama anı (`started`), yazan program (`writer`). 1.0 kayıtlarında `writer` yok; köprünün `hello` mesajı var. |
| `telemetry.jsonl` | Her satır: köprünün `telem` mesajı + PC'ye varış anı `t_pc` |
| `events.jsonl` | Köprünün öteki mesajları (`challenge`, `hello`, `log`, `event`, `ack`) + `t_pc` |
| `clock.jsonl` | `{"t_pc", "offset_ms", "rtt_ms"}`; köprü saati = PC saati + `offset_ms`. 2.0: her pong'un ham örneği, yarım saniyede bir. 1.0: saniyede bir, süzülmüş fark. |
| `video.h264` (ya da `.h265`) | Köprünün yolladığı karelerin baytları, art arda |
| `frames.csv` | Her paket için bir satır: `packet, t_bridge, pts, t_pc, keyframe, bytes, width, height, seq`. `seq` köprünün sıra numarası; 1.0 kayıtlarında bu sütun yok. |
| `commands.jsonl` | Köprüye giden satırlar (çubuk, komut; imzasız hâli, anahtar yok) + yollandığı an `t_pc` (2026-12-18) |
| `harita.npz` | Yer istasyonuyla, oturum kapanınca: pilotun gördüğü son harita (`engeller`, `yol`; doğu, kuzey, yukarı, m). "Yeni harita"dan önceki haritalar `harita_1.npz`, `harita_2.npz`… |
| `screen.jsonl` | Yalnız masa testinde: ekran işaretinin her değişimi, `{"t_pc", "bright"}` ([MASA](MASA.md)) |
| `izleme.jsonl` | Yalnız yer istasyonuyla (`scripts/istasyon.py --canli <IP> --kaydet`): hattın durumu, 0,5 s'de bir ([ISTASYON](ISTASYON.md)). Konum başlangıca göre metre; koordinat yok. |
| `emniyet.jsonl` | Yalnız yer istasyonuyla: emniyet bekçisinin kararı, bulgular ve öğütler, her değişimde bir satır ([EMNIYET](EMNIYET.md)) |

Klasörde 1.0'ın ürettiği başka dosyalar da olabilir (`harita*`, `map3d*`, `tarama*.mp4`); okuyucu onlara bakmaz.

- **Kayıt cihazı (`Recorder`):**
  - Girdi: canlı kaynağın aldığı mesajlar, saat örnekleri ve kareler, her biri PC'ye vardığı anla.
  - Çıktı: yukarıdaki klasör.
- **Okuyucu (`load`):**
  - Girdi: bir kayıt klasörü.
  - Çıktı: `Recording`. İçinde meta, telemetri listesi, olaylar, saat örnekleri (`Clock`), paket tablosu (`Packets`)
    ve okurken atlananlar (`warnings`) var. Zamanlar ms. Paketler ham baytlardır; onları görüntüye kod çözücü çevirir
    ([COZUCU](COZUCU.md)).

## Nasıl çalışır

### Kayıt cihazı

```mermaid
flowchart LR
    kontrol["Kontrol iş parçacığı (9000)"] -->|"telemetri, olay, saat örneği"| kayit["Kayıt cihazı"]
    video["Video iş parçacığı (9001)"] -->|"kare"| kayit
    kayit --> disk["Kayıt klasörü"]
    kontrol --> kuyruk["Kuyruk"]
    video --> kuyruk
    kuyruk --> okuyan["Okuyan taraf: koruma, çözücü, Nested"]
```

- **Kim yazar:** canlı kaynağın kontrol ve video iş parçacıkları, aldıkları anda ([KAYNAK](KAYNAK.md)). Kareleri okuyan
  taraf (Nested, harita) yavaşlasa da kayıt eksik kalmaz. Benzetme: kargo kapıda teslim alınırken deftere yazılır;
  rafa dizilmesini beklemez.
- **Ne yazılır:** köprünün yolladığı her şey, olduğu gibi. Her satıra PC'ye varış anı (`t_pc`) eklenir; kesin PC
  saatiyle (`live.now_ms`, [KAYNAK](KAYNAK.md)).
  - Sözleşmeye uymayan bir telemetri de yazılır; okuyucu onu atlar. Kayıttan oynatma böylece canlıdakiyle aynı
    davranır.
  - Yazılmayanlar: JSON olmayan satır ve bozuk pong. Canlı kaynak onları sayar (`bad_lines`).
- **Saat örnekleri:** her pong'un kendi farkı ve gidiş-dönüşü yazılır; süzülmemiş. Süzülmüş fark örneklerden yeniden
  bulunur. Ölçüm aracı (madde 8) saat kaymasını ve gidiş-dönüşün dağılımını bunlardan çıkaracak. `writer` alanı
  örneklerin ham olduğunu söyler; 1.0 kayıtlarındakiler süzülmüştü.
- **Hemen teslim:** her satır ve her kare yazılır yazılmaz işletim sistemine teslim edilir (flush). Program çökerse
  en çok son satır yarım kalır; okuyucu onu atlar.
- **Önce bayt, sonra satır:** karenin önce baytları video dosyasına, sonra satırı `frames.csv`'ye yazılır. Arada
  kesilirse satırsız kalan baytları okuyucu atlar.
- **Disk dolarsa:** kayıt durur; neden günlüğe ve `error`'a yazılır. Canlı kaynak sürer: drone, kayıt yazılamıyor
  diye kör kalmamalı.
- **Tek biçim:** kodeği ya da çözünürlüğü ilk kareden farklı kareler yazılmaz ve sayılır (`skipped`), çünkü okuyucu
  tek biçimli video ister. Mini 3'ün canlı görüntüsü hep 1280×720 H.264.
- **Kopma:** bağlantı koparsa kayıt aynı klasörde sürer. Her bağlantının el sıkışması (`challenge`, `hello`)
  `events.jsonl`'da. Köprü yeni bağlantıya I-kareden başlar; kayıttan oynatılan kareler bu yüzden bozuk çıkmaz.

### Komut satırı

`2.0` klasöründe:

```powershell
.venv\Scripts\python scripts\kaydet.py 192.168.43.1
```

Köprüyle ortak anahtarı `kasif.local.toml`'dan okur ([AYARLAR](AYARLAR.md)); anahtar yoksa kayıt başlamadan hata
verir. Köprüye bağlanır ve `paths.recordings` altına kaydeder. Saniyede bir durum satırı yazar:

```text
12 s · bağlantı 1 · kare 360 (kullanılamayan 0) · telemetri 120 · saat farkı -208,7 ms · video–telemetri farkı 160 ms (8 s önce ölçüldü)
```

Ctrl+C ile ya da `--seconds N` verilirse N saniye sonra durur. Kareler okunup bırakılır. Kayıp kare koruması ve
çözücü yine çalıştığı için "kullanılamayan" sayısı akışın sağlığını canlı gösterir. Kayıt yazılamazsa satırın sonunda
`KAYIT DURDU` yazar ve komut 1 ile çıkar.

Video–telemetri farkının yanındaki not sahibinin kurallarını izler ([FARK](FARK.md)):
- kalkıştan sonra fark henüz ölçülmediyse: "ölçülmedi: gimbali bir kez aşağı yukarı oynatın";
- uçarken son ölçüm 60 s'den eskiyse: "… s önce ölçüldü: dönüş gerekli";
- yerde, ilk uçuştan önce: "henüz ölçülmedi".

`--masa`: otomatik masa testi ([MASA](MASA.md)). Gimbal komutla düzlenir, 60 s ekran işareti, sonra gimbal 4 kez
taranır; kayıt test bitince durur. Köprünün yanıtları (`ack`) `events.jsonl`'a girer.

### Okuyucu

- **Paketler:** video dosyası, `frames.csv`'deki bayt sayılarıyla birebir dilimlenir. Benzetme: aynı rafa sırayla
  dizilmiş kitaplar ve her birinin kalınlığını yazan bir liste. Listeden, hangi kitabın nerede başladığı kesin
  bulunur; kapaklara bakıp tahmin etmek gerekmez. 1.0 paketleri FFmpeg'in ayrıştırıcısıyla bölüyordu ve her paketin
  bir satıra denk geldiğini varsayıyordu. Bu varsayım hiç doğrulanmamıştı.
- **Doğrulama:** gerçek kayıtlarda her paket `00 00 00 01` başlangıç koduyla başlıyor. I-karelerde tam olarak
  SPS, PPS ve IDR birimleri var; öteki karelerde tek bir dilim. Yani her paket tam bir kare. Entegrasyon testi bunu
  her kayıtta denetler.
- **Kare zamanı:** `t_bridge`, yani karenin köprüye vardığı an. Telemetri de aynı telefon saatiyle damgalanıyor;
  ikisini hizalamak için saat eşitlemesi gerekmez. Ama görüntü daha uzun yoldan geldiği için aralarında bir fark var;
  kaynak onu uçarken öğreniyor ([FARK](FARK.md)). `pts` güvenilmez; yalnız saklanır ([KOPRU.md](KOPRU.md), K4).
- **Hasar:** kayıt yazılırken program kesilirse son satır yarım kalabilir ya da video dosyası satırlardan kısa ya da
  uzun olabilir. Okuyucu bunları atlar ve `warnings`'e yazar. Kaydın geri kalanı kullanılabilir.
- **Biçim hatası:** biçime uymayan klasör `RecordingError` verir, çünkü okunursa yanlış veri çıkardı. Örnekler: başlığı
  farklı `frames.csv`, atlanan paket numarası, kayıt içinde değişen çözünürlük, `frames.csv`'siz video.

## Önemli işlevler

- **`Recorder(root, meta)`:** `root` altında yeni kayıt klasörünü açar ve `meta.json`'u yazar.
  - `message(message, t_pc)`, `clock(sample)`, `packet(header, payload, t_pc)`: canlı kaynağın iş parçacıkları
    çağırır. Dosyalar bir kilitle korunur.
  - `screen(t_pc, bright)`: masa testinde ekran işaretinin bir değişimi; `screen.jsonl` ilk değişimde açılır.
  - `counts`: yazılan telemetri, olay, saat örneği ve kare sayısı; yazılmayan kare (`skipped`).
  - `error`: kayıt durduysa nedeni.
  - `close()`: dosyaları kapatır. Canlı kaynak kapandıktan sonra çağrılır.
- **`recorder.main(argv)`:** komut satırı; `scripts/kaydet.py` onu çağırır. `kasif` paketi sanal ortama kurulu
  olmadığı için betik `src` klasörünü kendisi ekler.
- **`load(path)`:** klasörü okur, doğrular ve `Recording` döndürür.
- **`Recording.payloads(start, stop)`:** paketleri sırayla `(numara, bayt)` olarak verir; verilirse yalnız `start`
  ile `stop` arasındakileri. Dosyada `start` paketinin yerinden başlar; bütün video belleğe alınmaz. Ölçüm aracı
  tarama pencerelerini böyle okur ([OLCUM](OLCUM.md)).
- **`_packets`:** `frames.csv`'yi okur ve şunları denetler: başlık (1.0'ınki ya da `seq` sütunlu 2.0'ınki), paket
  numaraları, I-kare işareti, boş paket, çözünürlük. Sonra her paketin dosyadaki yerini (`offset`) hesaplar ve dosyaya
  tam sığmayan paketleri atar.

## Ayarlar

| Anahtar | Varsayılan | Anlamı |
|---|---|---|
| `paths.recordings` | `data/kayitlar` | Kayıt klasörlerinin bulunduğu yer (git dışı) |

## Hata durumları

**Kayıt cihazı:**

| Durum | Davranış |
|---|---|
| Kayıt klasörü zaten var (aynı ms'de ikinci kayıt) | `FileExistsError`; başka bir kaydın üstüne yazılmaz |
| Yazma hatası (ör. disk dolu) | Kayıt durur; günlüğe ve `error`'a yazılır. Canlı kaynak sürer; komut satırı 1 ile çıkar |
| Kodeği ya da çözünürlüğü değişen kare | Yazılmaz, sayılır; ilkinde uyarı |
| Program çöktü | Yazılmış her şey diskte; okuyucu yarım kalan son satırı atlar |

**Okuyucu:**

| Durum | Davranış |
|---|---|
| Yarım ya da bozuk satır; sözleşmeye uymayan telemetri | Satır atlanır; `warnings`'e dosya adı ve satır numarasıyla yazılır |
| Video dosyası satırlardan kısa | Dosyaya tam sığmayan son paketler atlanır, yazılır |
| Video dosyasının sonunda satırsız bayt | Atlanır, yazılır |
| İlk paket I-kare değil; zaman geri gidiyor | Yazılır |
| Saat örneğinde `offset_ms` boş | Sessizce atlanır: eşitleme o an ilk yanıtını henüz almamıştı |
| Biçim hatası | `RecordingError` |

## Testler

- **`tests/unit/test_recorder.py` (13 test):**
  - Yazılan kayıt okuyucuyla birebir geri okunur: kareler, satırlar, telemetri, olaylar, saat örnekleri, meta.
  - H.265 dosyası; biçimi değişen kareler.
  - Kapatılmadan okunan kayıt (çökme) eksiksiz.
  - Disk dolması: kayıt durur, çağırana hata yansımaz, yazılmış olan okunur. Açılamayan video dosyası.
  - Kapandıktan sonra gelen veri; aynı ms'de başlayan ikinci kayıt; durum satırı ve farkın notu (sahibinin
    kuralları); anahtarsız komut (kısa mesajla çıkar, kayıt klasörü açılmaz).
  - Masa testi: ekran işaretinin değişimleri `screen.jsonl`'a yazılır ve geri okunur; açılamayan dosya kaydı durdurur.
    Uyarıya drone'un o anki durum mesajı eklenir.
- **`tests/integration/test_live_recording.py` (6 test):** sahte köprü, canlı kaynak ve kayıt cihazı birlikte
  ([SAHTE_KOPRU](SAHTE_KOPRU.md)).
  - Okuyan taraf yayın bitene kadar hiç okumuyor; kayıt yine eksiksiz: kareler birebir, telemetri, saat farkı.
    Kayıttan oynatılan kareler canlıda görülenlerle aynı (yaz-oku testi).
  - Wi-Fi kopması: kayıt aynı klasörde sürer; kopmadan sonraki ilk kare I-kare; oynatılan kareler bozuk değil.
  - Komut satırı: süreli ve Ctrl+C ile. Otomatik masa testi (ekran işareti sahte): gimbal komutları sırayla gider,
    yanıtlar kayda girer; köprü komutu yapamazsa uyarı; Ctrl+C; köprü yoksa test başlamaz.
- **`tests/unit/test_recording.py` (28 test):** geçici klasörde kurulan sahte kayıtlarla.
  - Eksiksiz kayıt: paketlerin yeri, sırası ve baytları; bir aralıktaki paketler. 2.0 kaydında köprünün sıra numarası.
  - Masa testi kaydında ekran işaretinin değişimleri; bozuk satır atlanır.
  - H.265 dosyası; videosuz kayıt; boş klasör.
  - Hasar onarımı: kısa ya da uzun video, yarım satır, her dosyada bozuk satır, geri giden zaman, I-kareyle
    başlamayan video.
  - Yedi ayrı biçim hatası ve video ile `frames.csv`'nin eşleşmemesi.
- **`tests/integration/test_recordings.py`:** gerçek kayıtlarla.
  - 37 kaydın hepsi hiç uyarı vermeden okunuyor.
  - Video H.264, 1280×720.
  - Her paket başlangıç koduyla başlıyor; IDR yalnız I-kare işaretli pakette var. Hızlı test her kayıtta ilk 100
    pakete bakar; `slow` işaretli test hepsine (21 kayıtta ~1,5 GB).

## 25010

- **Uyumluluk:** 1.0'ın 37 kaydı okunuyor ([KALITE.md](../KALITE.md), Faz 1 ölçüsü); 2.0 aynı biçimi yazıyor.
- **Güvenilirlik:**
  - kurtarılabilirlik: yarım kalmış bir kayıt, hasarlı kısmı atlanarak kullanılabiliyor; çökmede en çok son satır
    gider;
  - hata toleransı: disk dolunca kayıt durur, canlı kaynak sürer;
  - KALITE.md'deki "bağlantı kopmasında veri kaybı yok": kopmadan önce gelen her şey diskte (Wi-Fi kopması testi).
- **İşlevsel uygunluk (doğruluk):**
  - paketler tahminle değil, bayt sayısıyla ayrılıyor; test her kayıtta doğruluyor;
  - yaz-oku testi: kayıttan oynatılan kareler canlıda görülenlerle aynı.

## Bilinen sınırlar

- Telemetri dosyadaki sırayla verilir. Zaman geri giderse yalnız uyarı yazılır; düzeltme yapılmaz.
- Ham saat örnekleri yalnız 2.0 kayıtlarında var; 1.0 kayıtlarında süzülmüş fark var.
- PC'nin kendi kararları (kayıp kare koruması, süzülmüş saat farkı) yazılmaz; kayıttan yeniden hesaplanır.
- Disk dolunca kayıt durur; yeni bir yerde kendiliğinden yeniden başlamaz.
