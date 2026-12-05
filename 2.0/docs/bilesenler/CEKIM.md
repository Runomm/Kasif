# Çekim penceresi (`kasif.capture`, `scripts/cekim.py`)

## Ne için

Drone elde ya da masadayken kamera kaydı almak için PC'de küçük bir pencere. Telefondaki köprüye bağlanır ve:
- gimbali düğmelerle çevirir (+20°, 0°, −45°, −90°);
- kaydı düğmeyle başlatıp bitirir;
- canlı önizlemede kalibrasyon tahtasını arar ve çekimin ne kadarının tamam olduğunu gösterir;
- drone'un kalibrasyon dosyası varsa kameranın tahtaya göre yerini santimetreyle gösterir.

Kullanıldığı yerler:
- **Kamera kalibrasyonu** ([KALIBRASYON](KALIBRASYON.md)): 2026-12-03 çekimi bu pencereyle yapıldı. O gün depo
  dışında geçici bir araçtı; aynı gün sahibinin isteğiyle testleriyle depoya alındı.
- **Kalkış tahtası denemeleri** (Faz 3, madde 2): kaydırma, menzil, aşağı bakış.
- **İleride:** ikinci ve üçüncü kameranın çekimleri (sahibinin planı).

Uçuş kaydı için `scripts/kaydet.py` kullanılır ([KAYIT](KAYIT.md)): yalnız kayıt alır, düğmesi ve önizlemesi yoktur.

```
telefon (köprü) ──► LiveSource ──► RecordingSwitch ──(kayıt açıkken)──► Recorder ──► kayıt klasörü
                        │
                        └─► kareler ──► en son kare ──► 100 ms'de bir tahta denetimi (BoardWatch) ──► pencere
pencerenin düğmeleri ──► gimbal komutu (köprüye) · kaydı başlat, bitir · konumu sıfırla
```

## Girdi ve çıktı

- **Girdi:**
  - komut satırı: `.venv\Scripts\python scripts\cekim.py <telefonun IP'si>` (`--port`, varsayılan 9000);
  - köprü anahtarı: `kasif.local.toml`, `[bridge] key` ([AYARLAR](AYARLAR.md));
  - köprünün canlı akışı: video, telemetri (gimbal açısı), komut yanıtları ([KOPRU](KOPRU.md));
  - isteğe bağlı kalibrasyon dosyası: `kalibrasyon\<drone>_<genişlik>x<yükseklik>.json`. Drone'un adı köprünün
    hello'sundan (`drone_id`), görüntü boyu ilk kareden.
- **Çıktı:**
  - kayıt klasörü `paths.recordings` altında, `kaydet.py`'ninkiyle aynı biçimde ([KAYIT](KAYIT.md)); kalibrasyon
    aracı ve öteki araçlar okur;
  - gimbal komutu: pitch, derece; köprü −90…+20°'ye sınırlar ve gimbali ~1 s'de çevirir;
  - ekranda önizleme (768 × 432 piksel) ve durum satırları:

| Satır | Ne gösterir |
|---|---|
| Köprü | Bağlı mı; değilse olası neden (telefonda köprü açık mı, dizüstü telefonun ağında mı) |
| Gimbal | Telemetrideki açı; son komut ve köprünün yanıtı (kabul, ret, yanıt bekleniyor, yollanamadı) |
| Yükseklik | ToF (aşağıdaki ilk yüzeye; DJI ToF'u kullanmıyorsa "yok") ve barometrik yükseklik (kalkış noktasına göre), m. Uçuşta yüksekliği ayarlamak için (sahibinin isteği, 2026-12-04) |
| Konumlama | DJI'ın uçuş kipi (köprü DJI'ın yazısını yollar; Cine kipi "Tripod"), uydu sayısı, GPS sinyali (0–5). Güçlü GPS'te drone konumu GPS'le tutar, OPTI (görüntüyle tutma) yalnız GPS zayıfken (sahibinin sorusu, 2026-12-04) |
| Kayıt | Süre, kare sayısı, klasör; bitince özeti (süre, kare, duran bakış) |
| Tahta | Görünen köşe sayısı; tahta duruyor mu, kıpırdıyor mu |
| Eğik | Yalnız kayıtta: dört kenarın her biri için "bu kenar geride" görünümü yeterince toplandı mı |
| Konum | Kameranın tahtaya göre yeri, cm: X sağa, Y aşağı, uzaklık tahtaya dik; açı (derece) ve hata (piksel). "Konumu sıfırla"dan sonra kayma (ΔX, ΔY, Δuzaklık) |

Önizlemede 3 × 3 ızgara var. Kayıt sürerken her bölgeye, tahtanın ortası orada kaç kez durduysa o sayı yazılır; 5
duran bakışa (~0,5 s) ulaşan bölge yeşile döner. Köşe noktaları yeşilse tahta duruyor, sarıysa kıpırdıyor.

## Nasıl çalışır

**Bağlantı tek, kayıt bir musluk.** Köprü tek yer istasyonu kabul eder. Pencere bağlanınca bağlantı açık kalır;
"Kaydı başlat" ve "Kaydı bitir" yalnız bir musluğu açıp kapatır (`RecordingSwitch`). Musluk kapalıyken gelen kareler
ve telemetri atılır, açıkken kayda gider. Böylece gimbal kayıt dışında da çevrilir, önizleme hep akar ve her kayıt
için yeniden bağlanmak gerekmez.

**Kayıt bir I-kareyle başlar.** H.264'te çoğu kare bir önceki kareye göre yazılır, yalnız "ne değişti" listesidir.
I-kare ise kendi başına tam resimdir. Musluk açılınca ilk I-kareye kadar gelenler atılır, çünkü çözülemezler.

**Hello her kayda yazılır.** Köprü bağlanınca bir kez hello yollar; drone'un adı onda. Musluk onu saklar ve her yeni
kaydın başına yazar. Kalibrasyon aracı drone'un adını oradan okur.

**İki iş parçacığı.** Biri köprüden gelen kareleri okur ve en son kullanılabilir kareyi tutar; okunmasa kareler
bellekte birikirdi. Öbürü 100 ms'de bir en son kareye bakar. Pencere de 100 ms'de bir yenilenir.

**Tahta denetimi** (`BoardWatch`), kalibrasyon aracının ölçütüyle:
- tahtanın köşeleri bulunur (ChArUco);
- 100 ms önceki bakışla en az 15 ortak köşe varsa ve hiçbiri 1,5 pikselden fazla kaymadıysa tahta "duruyor";
- iki bakış arasında 250 ms'den fazla geçtiyse (arada kare kaybolduysa) duruyor sayılmaz;
- kayıt sürerken duran her bakış sayılır: tahtanın ortasının düştüğü bölgeye (3 × 3) ve eğikliğe göre. Eğiklik,
  tahtanın hangi kenarının kameradan daha uzakta kaldığıdır (`calibration.tilt`; bir uç ötekinden %8 uzaksa eğik).

Ekrandaki sayılar yalnız yol gösterir. Kalibrasyon aracı kaydın her karesine yeniden bakar; ekran 100 ms'de bir
baktığı için daha az sayar.

**Konum** (`calibration.place`). Tahtanın köşelerinin tahta üstündeki yerleri bilinir (kare 30 mm). Görüntüdeki
yerleriyle eşleştirilince kameranın tahtaya göre duruşu bulunur (PnP). Benzetme: duvardaki fayans desenine bakıp
odada nerede durduğunu kestirmek; desen ne kadar küçük ve ne kadar çarpık görünüyorsa o kadar uzaktasın ve o kadar
yandan bakıyorsun. Kalibrasyon dosyası gerekir ve en az 8 köşe görünmeli. Ekranda son 8 bakışın (~0,8 s) ortalaması
gösterilir; el titremesi yatışsın diye. "Konumu sıfırla" o anki yeri sıfır alır; sonraki kayma cetvelle
karşılaştırılabilir (kalkış tahtası denemeleri).

**Seçilmeyenler:**
- **Kumandanın gimbal tekerleği:** drone iki elle tutulurken tekerleğe uzanılamıyor; açı da tekrarlanamıyor.
- **Her kayıt için `kaydet.py`:** her seferinde bağlantı yeniden kurulur; gimbal çevrilemez, önizleme yok.
- **Konum için IPPE yöntemi:** düz tahtalar için yapılmış, ama tahtaya tam karşıdan bakınca iki çözüm arasında
  kararsız kaldı: sentetik testte 20 mm yerine 10,5 mm buldu. Varsayılan yöntem (ITERATIVE) yarım milimetre içinde.

## Önemli işlevler

- **`RecordingSwitch`** (`start`, `stop`, `message`, `clock`, `packet`): musluk. Canlı kaynağa kayıt cihazı yerine
  verilir. Canlı kaynak kayıt cihazından yalnız bu üç işlevi bekler (`live.Sink`: `message`, `clock`, `packet`);
  `Recorder` da musluk da onlara sahip.
- **`BoardWatch.look(gray, t, counting)`:** bir bakış: köşeler, duruyor mu, kameranın yeri. `counting` yalnız kayıt
  sürerken açık.
- **`Capture`:** bağlantı, musluk ve tahta denetimi; pencereden bağımsız, testler doğrudan kullanır. `gimbal(pitch)`,
  `start()`, `stop()`, `reset_zero()`, `status()` (durum satırları), `picture()` (önizleme), `close()`.
- **`build(root, capture)`:** pencerenin düğmelerini ve göstergelerini kurar; 100 ms'de bir yeniler.
- **`window(capture)`:** pencereyi açar. Windows'ta yazılar bulanık olmasın diye ekran ölçeğini bildirir. Pencere
  kapatılınca süren kayıt biter.
- **`main(argv)`:** komut satırı. Anahtar yoksa pencere açılmaz.
- **Kalibrasyon modülünde, bu pencere için:**
  - `calibration.place`: kameranın tahtaya göre yeri;
  - `calibration.tilt`: eğiklik (önceden modülün iç işleviydi);
  - `calibration.drone_name`, `calibration.file_for`: kalibrasyon dosyasının adı (`kalibre.py --yaz` de kullanır);
  - `calibration.load`: dosyayı okur.

## Ayarlar

| Ne | Nerede | Değer |
|---|---|---|
| Kayıtların yeri | `paths.recordings` ([AYARLAR](AYARLAR.md)) | `data/kayitlar` |
| Köprü anahtarı | `kasif.local.toml`, `[bridge] key` | Ekrana yazılmaz |
| Gimbal düğmeleri | `capture.PITCHES` | +20°, 0°, −45°, −90° |
| Bakış aralığı | `capture.CHECK_MS` | 100 ms |
| Tamam sayılan bölge ya da eğiklik | `capture.ENOUGH` | 5 duran bakış (~0,5 s) |
| Konumun ortalaması | `capture.SMOOTH` | Son 8 bakış |
| Duruş ölçütü | `calibration.MIN_CORNERS`, `calibration.STILL_PX` | 15 köşe, 1,5 px |
| Konum için en az köşe | `calibration.PLACE_CORNERS` | 8 |

Tahta kodda sabit: 6 × 9 kare, kare 30 mm, `DICT_5X5_100` ([KALIBRASYON](KALIBRASYON.md)).

## Hata durumları

- **Anahtar yok ya da bozuk:** "pencere açılmadı: …" yazılır, çıkış kodu 1.
- **Köprü yok:** durum satırı "bağlanıyor" der ve olası nedeni söyler; canlı kaynak bağlanmayı sürdürür
  ([KAYNAK](KAYNAK.md)). Gimbal düğmesi "yollanamadı (köprü bağlı değil)" der.
- **Gimbal komutu reddedilirse:** köprünün verdiği neden yazılır.
- **Kayıt yazılamazsa** (disk dolu gibi): durum satırında "KAYIT DURDU: …", bitişte "HATA: …". Bağlantı ve önizleme
  sürer ([KAYIT](KAYIT.md)).
- **Kalibrasyon dosyası yoksa:** konum gösterilmez, satır bunu söyler. Öteki her şey çalışır.
- **Tahta görünmüyorsa ya da 8'den az köşesi görünüyorsa:** "Tahta: görünmüyor" ya da "Konum: ölçülemiyor".
- **Kayıt sürerken pencere kapatılırsa:** kayıt düzgünce biter, sonra bağlantı kapanır.

## Testler

`tests/unit/test_capture.py` (7 test) ve `tests/integration/test_capture.py` (4 test), birlikte ~7 s. Tahta, yeri
bilinen bozulmasız bir kameradan çizilir (`tests/conftest.py`, `BoardCamera`); denetim o yeri bulmalı.

Birim:
- Kayıt bağlantıdan sonra açılır: ilk I-kareden önceki kareler atılır; hello önceden gelmiş olsa da kayda yazılır;
  kayıt kapalıyken gelen hiçbir şey yazılmaz.
- Aynı görüntü 100 ms arayla iki kez: ikincisi duruyor. Sayım yalnız kayıt sürerken; sağ kenarı geride bir tahta
  "sağ kenar" sayılır, bölgesi orta.
- Tahta 100 ms'de 5 mm (~5 px) kaydıysa ya da iki bakış arasında 400 ms geçtiyse duruyor sayılmaz.
- Kameranın yeri: tahtanın ortasının 20 mm sağında, 10 mm yukarısında, 450 mm önünde dik bakan kamera 1 mm içinde
  bulunur. 35° eğik bakışta açı 0,5° içinde, yer 2 mm içinde. Kalibrasyon ya da tahta yoksa yer yok.
- Kalibrasyon dosyası drone'un adıyla ve görüntü boyuyla bulunur; okunan değerler yazılanlarla aynı.
- Yükseklik satırı: ToF ve barometre; ToF ya da telemetri yoksa bunu yazar.
- Konumlama satırı: kip, uydu, GPS sinyali; bilinmeyen değer "?", telemetri yoksa bunu yazar.

Entegrasyon (sahte köprü bir kaydı yayınlar; [SAHTE_KOPRU](SAHTE_KOPRU.md)):
- Tam akış: tahta görülür, kayıt başlar, gimbal komutu kabul edilir, duran bakışlar sayılır, uzaklık 45,0 cm bulunur,
  konum sıfırlanır, kayıt biter. Kayıt bir I-kareyle başlıyor, uyarısız okunuyor, drone'un adı içinde.
- Köprü yokken: "bağlanıyor", gimbal komutu "yollanamadı", kalibrasyon aranmadı, önizleme yok.
- Gerçek pencere (gizli): düğmelere test basar; kayıt düğmelerinin hâli değişir, −90° komutu yollanır, durum satırında
  kaydın özeti çıkar.
- Komut satırı (sahte pencereyle): kayıt sürerken pencere kapatılınca kayıt biter, kayıt ayardaki klasöre yazılır;
  anahtar yoksa pencere açılmaz.

Gerçek kullanım: 2026-12-03 kalibrasyon çekimi (iki kayıt, 5072 duran görünüm; kalibrasyon geçti). O günkü sürümde
−90° düğmesi ve konum satırı yoktu; ikisi aynı günün kaydıyla sahte köprüde sınandı.

## 25010

- **Etkileşim yeteneği:** durum satırları olanı söyler (bağlı mı, komut kabul edildi mi, kayıt sürüyor mu, tahta
  duruyor mu); hata olunca neden yazılır. Kısa yardım pencerenin sağında. Kayıt sürerken pencere kapatılırsa kayıt
  kaybolmaz.
- **Güvenilirlik:** kayıt yazılamazsa bağlantı ve önizleme sürer; köprü düşerse yeniden bağlanılır.
- **Bilgi güvenliği:** köprüye anahtarla bağlanılır, anahtar ekrana yazılmaz. Kayıt oda görüntüsü içerir, depo dışında
  kalır.
- **Bakım yapılabilirlik:** pencere (`build`, `window`) ile iş (`Capture`) ayrı; iş, pencere açılmadan test edilir.

## Bilinen sınırlar

- **Yukarı en çok +20°:** köprü gimbali −90…+20°'ye sınırlar (`DroneLink.kt`; 1.0'dan gelen sınır). Mini 3'ün gimbali
  daha yukarı bakabiliyor (1.0'ın çekiminde +56°). Gerekirse köprünün sınırı değiştirilir; köprü yeniden derlenip
  telefona kurulur (sahibinin kararı). 2026-12-03'te düğmede +45° yazıyordu, gimbal +20°'de durdu; düğme düzeltildi.
- **Sayılar yol gösterir:** ekran 100 ms'de bir bakar; asıl sayım ve ölçüm kayıttan yapılır.
- **Konumun doğruluğu gerçek tahtada ölçülmedi:** sentetik testte yarım milimetre içinde. Gerçekte kalibrasyona ve
  baskı ölçeğine bağlı; kalkış tahtası denemeleri (Faz 3, madde 2) ölçecek.
- **Tek kamera:** ikinci ve üçüncü kamera geldiğinde akış ve pencere genişletilecek.
- **Komut satırı testi sahte pencereyle:** bir süreçte ikinci bir Tk kimi zaman açılamadı (2026-12-03'te bir kez,
  ttk.tcl okunurken). Gerçek pencereyi düğme testi dener.
- **Yalnız Windows'ta denendi:** ekran ölçeği ayarı Windows'a özgü; başka sistemde atlanır.
