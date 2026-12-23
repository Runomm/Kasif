# Sade arayüz (`kasif.panel`, `scripts/istasyon.py`)

## Ne için

Pilotun ve sahibinin uçuş sırasında baktığı tek pencere. PLAN'ın mimarisindeki "Arayüz: durum, harita, uyarı"
kutusudur; sahibinin kuralı: tek fonksiyonel harita, süs yok.

Benzetme: arabanın gösterge paneli: hız, yakıt, uyarı ışıkları. Ayrıntı yok, bir bakışta okunur.

```text
┌───────────────────────────────────────────────────────────────┐
│ ☐ Sim modu   (•) Wi-Fi [adres]  ( ) USB  ☑ Kaydet  [Bağlan]   ileti │
├──────────────────────────────┬────────────────┤
│ Kameranın görüntüsü          │ Üstten harita  │
│ (768 × 432)                  │ (432 × 432)    │
├──────────────────────────────┴────────────────┤
│ Emniyet şeridi: DUR: Bağlantı koptu …  (renkli) │
│ • öteki gerekçeler   → pilot öğütleri          │
│ Durum satırları: (simde karne), otopilot, klavye, bağlantı, yükseklik, harita… │
│ [Haritalamaya başla] [Yeni harita] [3B harita]  ileti                                        │
│ Otopilot: (•) Yerinde tarama ( ) Curious (ayrıntılı) ( ) Brave (uzağa)  süre [5] dk [Başlat] [Bırak] │
│ Seçili kipin ne yapacağı: "Brave (uzağa): Önce çevresine bakar, sonra …"                     │
│ Klavyenin yardımı                              │
└───────────────────────────────────────────────┘
```

## Girdi ve çıktı

- **Girdi:** oturum (`kasif.session.Session`): canlı hat (`kasif.station.Station`), emniyet bekçisi (`kasif.safety.Watch`:
  son durum, karar, öğütler), otopilot ve klavye; simde karne.
- **Çıktı:** pencere. Kamera görüntüsü kendi döngüsünde akar (yeni kare 15 ms'de bir yoklanır); üstten harita ve yazılar
  200 ms'de bir yenilenir. Komutları kendisi yollamaz: emniyetinkileri bekçi, uçuşunkileri otopilot
  ve klavye ([ELLE_UCUS](ELLE_UCUS.md)) yollar; pencere yalnız düğmeleri ve tuşları onlara iletir.

Komut satırı (`scripts/istasyon.py`):
- argümansız: pencere açılır; sim kipi ya da köprü pencereden seçilir (uçuşta böyle);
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

Pencere bağlantıdan önce açılır; Nested arka planda bir kez yüklenir (`kasif.session.Console`). Bağlanma ve oda
değişimi de arka plandadır: pencere donmaz, ne beklendiğini yazar.

- **Bağlantı satırı** (üstte):
  - **Sim modu:** açılınca oda ve kalkış noktası seçilir, görüntüye mor "SİMÜLASYON" etiketi gelir. Tek yönlüdür:
    istasyon yeniden başlatılana dek kapanmaz; gerçek köprüye bağlıyken (bağlanırken de) açılmaz (sahibinin kuralı).
  - **Wi-Fi ve adres:** uçarken tek yol budur ([KOPRU](KOPRU.md), "Bağlantı yolları"). Alan, bilgisayarın ağının
    kapısını izler (`session.gateway`): telefonun hotspot'una bağlanınca telefonun adresi kendiliğinden gelir. Elle
    yazılan adrese dokunulmaz. Neden: hotspot'un adresi günden güne değişiyor (kayıtlarda üç ayrı ağ).
  - **USB (kumandasız):** yalnız köprünün kendisini denemek için.
  - **Kaydet:** varsayılanı açık; her uçuş veridir (`data\kayitlar`, depo dışında).
  - **Bağlan / Vazgeç:** köprü en çok 120 s beklenir; adres yanlışsa beklenmeden vazgeçilir.
- **Uçuşun satırı** (altta):
  - **Haritalamaya başla / durdur** (sahibinin isteği, 2026-12-18): canlı uçuş haritalama kapalı başlar; pilot
    haritalamak istediği yere gidince açar ([ISTASYON](ISTASYON.md)). Yerde basılırsa kalkış bitince başlar.
  - **Yeni harita** (2026-12-18): eskisini bırakıp buradan baştan başlar; istasyonu kapatmak gerekmez. Zincir kopup
    bağlanamayınca ya da yanlış yerde başlanınca işe yarar ("durdur, başlat" zinciri sıfırlamaz). Harita doluysa onay
    sorar; otopilot uçarken çalışmaz (yolu şimdiki haritaya göre). Eskisi kaydın klasörüne yazılır (`harita_1.npz`…;
    2026-12-20).
  - **Otopilot** (2026-12-20; sahibinin isteği: "daha net ve anlaşılır"): önce kip seçilir, altında ne yapacağı yazar, sonra
    **Başlat**. Kipler [OTOPILOT](OTOPILOT.md)'ta. Önceden iki düğme (Tarama, Keşif) ve iki seçenek (360, curious)
    vardı; seçenek Tarama'yı etkilemiyordu, bu hiçbir yerde yazmıyordu. **Bırak:** otopilot bırakır. Otopilot başlarken
    haritalamayı kendisi açar.
    Drone yerdeyse **Başlat** önce sorar ("Üstü ve çevresi açık mı, kumanda elinde mi?"), evet denince drone kendisi
    kalkar; bitince kalktığı yere iner (2026-12-23). Havadayken sormaz. Kipin açıklamasının sonunda bu da yazar.
  - **3B harita:** ayrı pencere (`kasif.view3d`): haritanın küpleri, yol, kameranın konisi; simde odanın gerçek modeli
    de. Sol tuşla sürükleyince döner (aşağı çekince üstten görünür), sağ tuşla kayar, tekerlekle yakınlaşır, çift tıkla
    başa döner. Kapalıyken hiç çizilmez. Çizim ayrı bir süreçte (2026-12-19): istasyonu ve uçuşu bekletemez. Ölçüm
    (şato, 15 dk, pencere açık ve sürekli dönerken): farenin hareketinden yeni resme 39 ms (%95 175 ms); istasyonun
    0,75 s'yi aşan donması 97'den 0'a.
- **Klavye:** tuşlar ana pencerede ve 3B pencerede çalışır; Boşluk ikisinde de DUR'dur. Tk bir pencerenin tuşlarını
  ötekine iletmez: 2026-12-18'e dek 3B harita öndeyken Boşluk hiçbir şey yapmıyordu.
- **Üstten harita:** kuzey yukarıda, drone ortada (±6 m). Engel noktaları drone'un yüksekliğinin ±0,5 m'si içindeyse
  açık renk (o katmanda çarpılır), değilse koyu gri. Yol camgöbeği; yeniden bakılacak yönler sarı ışınlar; drone yeşil
  üçgen, burnu baktığı yöne. Köşede 1 m'lik ölçek ve kuzey.
- **Emniyet şeridi:** düzeyin rengi (tamam yeşil, uyarı sarı, yavaşla turuncu, dur kırmızı) ve en ağır gerekçe.
  Altında öteki gerekçeler (•) ve pilot öğütleri (→). Telefonla gidiş-dönüş yavaşlarsa (10 s'de üç ping 200 ms'den geç)
  "Telefonla bağlantı zayıf" yazar; 19 Aralık'ta ilk kopmadan 84 s önce yazardı, sağlam uçuşlarda hiç yazmazdı.
- **Durum satırları:** bağlantı (telemetrinin ve görüntünün yaşı, batarya), yükseklik (ToF, barometre, hız, bakışın
  dönüş hızı), harita (işlenen/seçilen anahtar kare, sıra, işlenme süresi ve parçaları, bekleyiş), konum (parça, döngü,
  konumun yaşı, ölçek, son hüküm), seçicinin reddettikleri. Sayılar Türkçe ondalıkla.
- **Uçuş kararı pilotundur** ([OTOPILOT](OTOPILOT.md)): otopilotun düğmesine o basar (süre 0,5–30 dakika, varsayılan
  5). Kumandanın çubuğuna ya da bir uçuş tuşuna dokununca, kumandada Duraklat'a, Boşluk'a ya da "Bırak"a basınca
  otopilot bırakır. Pencere kapanınca da bırakır. Günlüğü kayıt klasöründe (`otopilot.jsonl`).
- **Emniyet pencerede değil:** bekçi kendi iş parçacığında çalışır; pencere donsa ya da kapansa da emniyet sürer.
- **Pencere Tkinter** (Türkçe yazı için; çekim penceresiyle aynı). Resimler Windows'un kendi çizimiyle (GDI) doğrudan basılır
  (`Picture`): PNG'ye çevirip Tk'ye vermek görüntüde 61 ms, haritada 14 ms sürüyordu; bu yol 0,6 ms (2026-12-19; sahibinin
  gözlemi: "istasyondaki çok daha donuk ve yavaştı").

3B harita önce seçilmemişti (canlıda üstten görünüş yetiyor, daha ucuz); sahibi eğitimde haritanın nasıl oluştuğunu
görmek istedi (2026-12-17), ayrı ve isteğe bağlı bir pencere oldu.

## Önemli işlevler

- `overview(...)`: üstten harita çizimi. `status_lines`, `banner`, `notes`: yazılar.
- `Dashboard.view()`: pencerenin bir anlık içeriği (Tk'den bağımsız; testler doğrudan çağırır).
- `build(root, dashboard)`: Tk penceresi; `window`: açar ve kapanınca hattı durdurur.
- `run(...)`: motoru ve `Console`'u kurar, pencereyi açar; kayıt adı ya da `--canli` verilirse hemen bağlanır.
- `kasif.session.Console`: pencerenin arkasındaki iş: motorun yüklenmesi, sim kipinin ve gerçek bağlantının kuralları,
  bağlanma ve vazgeçme. `Session`: kurulu bir oturum; kapanınca her şeyi sırayla durdurur. `Pilot`: pencereden otopilot
  (`scan`, `explore`, `stop`, `summary`).
- `Keys`: klavyenin pencere işleyicileri; `bind` ile bir pencereye bağlanır.
- `choose_room`: oda ve kalkış noktası seçimi. `Map3DWindow`: 3B harita penceresi.

## Ayarlar

`PREVIEW` (768 × 432), `MAP_SIZE` (432 × 432), `MAP_SPAN_M` (6 m), `LAYER_M` (0,5 m), `REFRESH_MS` (200 ms), `VIDEO_MS` (15 ms);
`session.CONNECT_S` (120 s), `session.PILOT_RANGE` (0,5–30 dk).

## Hata durumları

- Köprü anahtarı yoksa bağlanılmaz ("Bağlanılmadı: köprü anahtarı yok"). Çalışma kopyalarında anahtar kendiliğinden
  bulunmaz; uçuş asıl klasörden (`main`) yapılır.
- Köprü beklenirken bağlanamamanın nedeni satırda yazar: telefondan yanıt yok (uygulama, ağ ya da adres), kimlik
  doğrulanamadı, meşgul, eski köprü (`LiveSource.trouble`). Bağlanılamazsa boş kayıt klasörü silinir, sim kipi yeniden
  seçilebilir.
- Nested yüklenemezse durum satırında yazar; oturum kurulmaz.
- Görüntü henüz gelmediyse görüntü alanı boş kalır; harita boşsa yalnız ızgara.

## Testler

`tests/unit/test_panel.py` (23 test):
- üstten harita: katmandaki engel açık, katmanın altındaki koyu; yeniden bakılacak yön sarı; drone'un burnu baktığı
  yönde; konum yoksa yolun sonuna ortalanır;
- durum satırları Türkçe ondalıkla, bilinmeyen değer çizgiyle;
- emniyet şeridi ve notlar;
- çalışan bir hattan görünüm (görüntü, harita, satırlar; üstten görünüşün önbelleği);
- bağlı değilken ne yapılacağı; simde mor etiket;
- gizli Tk penceresi kurulur ve yenilenir; haritalama ve otopilot düğmeleri (yerdeyken "Başlat" onay sorar), tuşlar
  (tekrarlar, onaylar, yazı alanı,
  DUR; sahte otopilot ve sahte klavyeyle; modülde tek Tk: kapatılıp yeniden açılan Tk bu bilgisayarda Tcl'yi
  bulamıyor);
- bağlantı satırı: adres ağın kapısını izler, elle yazılana dokunulmaz, "Vazgeç";
- oda seçimi: nokta denetimi, burnun yönü, başlatma;
- 3B pencere: oturumu ve fareyi izler (dönme, kaydırma), tuşları dinler; çizim süreci: `tests/unit/test_view3d.py`;
- komut satırı tek kaynak ister; `run` kaydı, hattı, bekçiyi ve pencereyi bağlar (sahte motor ve sahte pencereyle);
- uçuştan sonraki özet: günlüklerden kararlar, tutmayan denetimler, düzeylerde geçen süre; telemetride çubuklar ve
  konum kaynağı (`--ozet`).
`tests/unit/test_session.py`: `Console`'un kuralları (sim tek yönlü, bağlıyken sim yok, vazgeçme, motorun hatası), ağın
kapısı, USB, gerçek köprüye bağlanma (sanal köprüyle) ve kapanış.
Günlüklerin yazımı bekçinin testinde (`test_safety.py`) ve hattın testinde (`test_station.py`) sınanır.

## 25010

- **Etkileşim (öğrenilebilirlik, kullanıcı arayüzü estetiği, kullanıcı hatasından koruma):** tek pencere, renkli
  emniyet şeridi, yapılacak şeyi söyleyen öğütler.
- **Emniyet (tehlike uyarısı):** emniyet şeridi.

## Bilinen sınırlar

- Gerçek uçuşta pilotla denenmedi ([UCUS_PLANI](../UCUS_PLANI.md)); simde sahibi uçurdu (2026-12-18). Yazı boyları,
  renkler ve öğütlerin sıklığı uçuşta ayarlanacak.
- Kayıt uçuşun ortasında başlatılıp durdurulamaz: "Kaydet" bağlanmadan önce seçilir.
- Bağlandıktan sonra telefonun adresi değişirse (hotspot yeniden açıldı) istasyon yeniden başlatılır.
