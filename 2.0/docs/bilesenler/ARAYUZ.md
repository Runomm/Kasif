# Sade arayüz (`kasif.panel`, `scripts/istasyon.py`)

## Ne için

Pilotun ve sahibinin uçuş sırasında baktığı tek pencere. PLAN'ın mimarisindeki "Arayüz: durum, harita, uyarı"
kutusudur; sahibinin kuralı: tek fonksiyonel harita, süs yok.

Benzetme: arabanın gösterge paneli: hız, yakıt, uyarı ışıkları. Ayrıntı yok, bir bakışta okunur.

```text
┌──────────────────────────────┬────────────────┐
│ Kameranın görüntüsü          │ Üstten harita  │
│ (768 × 432)                  │ (432 × 432)    │
├──────────────────────────────┴────────────────┤
│ Emniyet şeridi: DUR: Bağlantı koptu …  (renkli) │
│ • öteki gerekçeler   → pilot öğütleri          │
│ Durum satırları: bağlantı, yükseklik, harita…  │
└───────────────────────────────────────────────┘
```

## Girdi ve çıktı

- **Girdi:** canlı hat (`kasif.station.Station`) ve emniyet bekçisi (`kasif.safety.Watch`: son durum, karar, öğütler).
- **Çıktı:** pencere, 100 ms'de bir yenilenir. Komut yollamaz: emniyetin komutlarını bekçi, uçuş komutlarını
  otopilot yollar. Canlıda pilot pencereden otopilotu başlatır ve bırakır.

Komut satırı (`scripts/istasyon.py`):
- `<kayıt>`: kayıt gerçek hızda, pencereyle (drone'suz deneme);
- `<kayıt> --olc`: ölçüm; pencere yok, izleme günlüğü ve özet ([ISTASYON](ISTASYON.md));
- `<kayıt> --ozet`: canlı uçuştan sonra kaydın özeti (`review`): hattın gecikmesi ve sırası, anahtar karelerin
  kararları, zincirin tutmayan denetimleri, emniyetin düzeylerinde ve bulgularında geçen süre, yollanan dur komutu,
  telemetride çubukların ve DJI'ın konum kaynağının payı ([UCUS_PLANI](../UCUS_PLANI.md));
- `--canli <IP> [--kaydet]`: telefondaki köprüye bağlanır; istenirse köprüden geleni kaydeder (`data\kayitlar`).
  Kayıtla birlikte iki günlük de kayıt klasörüne yazılır: `izleme.jsonl` (hattın durumu, 0,5 s'de bir; ISTASYON) ve
  `emniyet.jsonl` (bekçinin kararı, bulgular ve öğütler; her değişimde bir satır; EMNIYET). Uçuştan sonra gecikme ve
  yanlış alarmlar bunlardan ölçülür (uçuş planı).

## Nasıl çalışır

- **Üstten harita:** kuzey yukarıda, drone ortada (±6 m). Engel noktaları drone'un yüksekliğinin ±0,5 m'si içindeyse
  açık renk (o katmanda çarpılır), değilse koyu gri. Yol camgöbeği; yeniden bakılacak yönler sarı ışınlar; drone yeşil
  üçgen, burnu baktığı yöne. Köşede 1 m'lik ölçek ve kuzey.
- **Emniyet şeridi:** düzeyin rengi (tamam yeşil, uyarı sarı, yavaşla turuncu, dur kırmızı) ve en ağır gerekçe.
  Altında öteki gerekçeler (•) ve pilot öğütleri (→).
- **Durum satırları:** bağlantı (telemetrinin ve görüntünün yaşı, batarya), yükseklik (ToF, barometre, hız, bakışın
  dönüş hızı), harita (işlenen/seçilen anahtar kare, sıra, işlenme süresi ve parçaları, bekleyiş), konum (parça, döngü,
  konumun yaşı, ölçek, son hüküm), seçicinin reddettikleri. Sayılar Türkçe ondalıkla.
- **Otopilotun satırı** (yalnız canlıda; [OTOPILOT](OTOPILOT.md)): kip (360 ya da curious), süre (0,5–30 dakika,
  varsayılan 5), "Keşfi başlat", kırmızı "Bırak" ve bir ileti. Durum satırlarının başında otopilotun durumu. Uçuş kararı
  pilotundur: düğmeye o basar; kumandanın çubuğuna dokununca ya da "Bırak"a basınca otopilot bırakır, kumanda drone'u
  yeniden yönetir. Pencere kapanınca da bırakır. Otopilotun günlüğü kayıt klasörüne (`otopilot.jsonl`).
- **Emniyet pencerede değil:** bekçi kendi iş parçacığında çalışır; pencere donsa ya da kapansa da emniyet sürer.
- **Pencere Tkinter** (Türkçe yazı için; çekim penceresiyle aynı), görüntü ve harita OpenCV'yle çizilir.

Seçilmeyen: 3B harita penceresi (Open3D). Canlıda pilotun işine üstten görünüş yarıyor ve ucuz; 3B harita uçuştan
sonra `scripts/harita.py` ile bakılır.

## Önemli işlevler

- `overview(...)`: üstten harita çizimi. `status_lines`, `banner`, `notes`: yazılar.
- `Dashboard.view()`: pencerenin bir anlık içeriği (Tk'den bağımsız; testler doğrudan çağırır).
- `build(root, dashboard)`: Tk penceresi; `window`: açar ve kapanınca hattı durdurur.
- `run(...)`: kaynağı (kayıt ya da canlı köprü), motoru, hattı, bekçiyi kurar ve pencereyi açar.
- `Pilot`: pencereden otopilot: `start(mode, minutes)`, `stop()`, `summary()` (durum satırı).

## Ayarlar

`PREVIEW` (768 × 432), `MAP_SIZE` (432 × 432), `MAP_SPAN_M` (6 m), `LAYER_M` (0,5 m), `REFRESH_MS` (100 ms).

## Hata durumları

- Köprü anahtarı yoksa canlı kip açılmaz ("bağlanılmadı").
- Görüntü henüz gelmediyse görüntü alanı boş kalır; harita boşsa yalnız ızgara.

## Testler

`tests/unit/test_panel.py` (13 test):
- üstten harita: katmandaki engel açık, katmanın altındaki koyu; yeniden bakılacak yön sarı; drone'un burnu baktığı
  yönde; konum yoksa yolun sonuna ortalanır;
- durum satırları Türkçe ondalıkla, bilinmeyen değer çizgiyle;
- emniyet şeridi ve notlar;
- çalışan bir hattan görünüm (görüntü, harita, satırlar; üstten görünüşün önbelleği);
- gizli Tk penceresi kurulur ve yenilenir; otopilotun satırı: durum satırlarının başında, düğmeler keşfi başlatır ve
  bırakır (sahte otopilotla; modülde tek Tk penceresi: kapatılıp yeniden açılan Tk bu bilgisayarda Tcl'yi bulamıyor);
- `Pilot`: kayıtta otopilot yok; süre aralığı; başlatma, ikinci başlatma, bırakma, durum satırı;
- komut satırı tek kaynak ister; `run` kaydı, hattı, bekçiyi ve pencereyi bağlar (sahte motor ve sahte pencereyle);
- uçuştan sonraki özet: günlüklerden kararlar, tutmayan denetimler, düzeylerde geçen süre; telemetride çubuklar ve
  konum kaynağı (`--ozet`).
Günlüklerin yazımı bekçinin testinde (`test_safety.py`) ve hattın testinde (`test_station.py`) sınanır.

## 25010

- **Etkileşim (öğrenilebilirlik, kullanıcı arayüzü estetiği, kullanıcı hatasından koruma):** tek pencere, renkli
  emniyet şeridi, yapılacak şeyi söyleyen öğütler.
- **Emniyet (tehlike uyarısı):** emniyet şeridi.

## Bilinen sınırlar

- Uçuşta pilotla denenmedi (uçuş planı, FAZ6). Yazı boyları, renkler ve öğütlerin sıklığı uçuşta ayarlanacak.
- Kayıt düğmesi yok: kayıt komut satırından (`--kaydet`); fark kalibrasyonunun gimbal taraması kalkıştan sonra
  kendiliğinden (6f).
- Otopilotun düğmeleri yalnız simülasyonda ve sahte otopilotla sınandı; gerçek drone'la önce masada, DJI'ın
  simülatörüyle (7e).
