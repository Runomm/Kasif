# Faz 1 raporu: Kaynak ve kayıt

- **Tarih:** 2026-11-25 – 2026-11-29
- **Dal:** `claude/droneharitalama-devam-cbdb18`
- **Commit'ler:** `3aee2fb` (madde 1–9), `c9f57d2` (komut yolu, otomatik masa testi, K1) ve `2086e58` (kalibrasyon
  aracı ve faz kapanışı: bu rapor, sunum, belge düzeltmeleri). Hepsi sahibinin onayıyla `main`'e birleştirildi ve
  GitHub'a gönderildi (2026-11-29).

## Ne yapıldı

Faz 1, drone'dan PC'ye gelen veriyi güvenli, eksiksiz ve zamanı doğru bir kare akışına çevirdi. Akış canlı olarak da
kayıttan da aynı biçimde geliyor.

```mermaid
flowchart LR
    drone["DJI Mini 3"] -- "radyo" --> rc["Kumanda RC-N1"]
    rc -- "USB" --> kopru["Köprü 2.0.1 (telefon)"]
    kopru -- "9000: telemetri, yanıtlar" --> canli["Canlı kaynak"]
    kopru -- "9001: H.264 video" --> canli
    canli --> kayitci["Kayıt cihazı"]
    kayitci --> disk[("Kayıt klasörü")]
    disk --> kayit["Kayıt kaynağı"]
    canli --> asm
    kayit --> asm
    subgraph asm["Assembler: iki kaynakta aynı"]
        fis["Fiş okuyucu"] --> koruma["Kayıp kare koruması"]
        koruma --> cozucu["Kod çözücü"]
        cozucu --> aci["Açılar, çekildiği ana göre"]
    end
    asm --> kare["Kare (Frame)"]
    disk --> olc["Ölçüm aracı, masa testi"]
    disk --> kal["Kalibrasyon aracı"]
```

1. **Köprü 2.0'a alındı ve incelendi:** 1.0'dan git'in izlediği 20 dosya birebir kopyalandı. İnceleme 12 bulgu
   çıkardı: üçü güvenlik (G1–G3), dokuzu veri kalitesi ve sağlamlık (K1–K9). Belge: [KOPRU](../bilesenler/KOPRU.md).
2. **Köprü düzeltildi:**
   - sözleşme sürüm 2: iki yönlü kimlik doğrulama (HMAC-SHA256 sorgu-yanıt), yalnız yerel ağ, video yalnız kimliği
     kanıtlanmış adrese, köprünün sıra numarası;
   - RTSP kaldırıldı;
   - K2, K3, K6, K7, K8, K9 düzeltildi;
   - K1 düzeltildi (2.0.1): açılar DJI'dan geldikleri anla yollanıyor.

   Kotlin testleri 10/10 geçti. POCO X3 Pro'ya kuruldu (2026-11-27), drone'la masada denendi.
3. **PC tarafı sözleşme:** `kasif.protocol`. Testler sabitleri ve video başlığını köprünün kaynak kodundan okuyup
   karşılaştırıyor ([ILETISIM](../bilesenler/ILETISIM.md)).
4. **Kayıt okuyucu ve kayıt cihazı:** `kasif.recording`, `kasif.recorder`, `scripts/kaydet.py`
   ([KAYIT](../bilesenler/KAYIT.md)). 1.0'ın 37 kaydının hepsi uyarısız okunuyor. 2.0 aynı biçimi yazıyor.
5. **Kod çözücü:** `kasif.decoder`, PyAV 19.0.2 ile ([COZUCU](../bilesenler/COZUCU.md)). 111 922 paketin her biri
   hemen tek kare veriyor; kare başına ~2 ms.
6. **Kayıp kare koruması:** `kasif.h264` (drone'un kare numarasını okuyan fiş okuyucu), `kasif.guard`
   ([KORUMA](../bilesenler/KORUMA.md)). Sessiz bozulma drone'un kendi akışında gösterildi; koruma bozuk olabilecek
   kareleri haritadan uzak tutuyor.
7. **Ortak kaynak:** `kasif.source`, `kasif.live` ([KAYNAK](../bilesenler/KAYNAK.md)). Canlı köprü ve kayıt aynı
   kare akışını veriyor. Ping, saat farkı, yeniden bağlanma ve komut yolu var.
8. **Sahte köprü:** `kasif.fake_bridge` ([SAHTE_KOPRU](../bilesenler/SAHTE_KOPRU.md)). Canlı kaynak drone'suz, hata
   enjeksiyonuyla deneniyor.
9. **Ölçüm aracı ve masa testi:** `kasif.measure`, `scripts/olc.py`, `kasif.screen`, `kaydet.py --masa`
   ([OLCUM](../bilesenler/OLCUM.md), [MASA](../bilesenler/MASA.md)). Masa testi tamamen otomatik: gimbali köprüye
   yollanan komut oynatıyor.
10. **Video–telemetri farkının uçarken öğrenilmesi:** `kasif.lag` ([FARK](../bilesenler/FARK.md)). Sahibinin isteğiyle
    hemen yapıldı.
11. **Kamera kalibrasyon aracı:** `kasif.calibration`, `scripts/tahta.py`, `scripts/kalibre.py`
    ([KALIBRASYON](../bilesenler/KALIBRASYON.md)). Gerçek kalibrasyon Faz 3'ün ilk işi (aşağıda, "Plandan sapmalar").

### Kaynağın verdiği kare

Sahibinin isteğiyle tanım buraya da alındı ([KAYNAK](../bilesenler/KAYNAK.md)). Kaynak, sırayla `Frame` verir.
Her karede şunlar var:

- **Numarası ve zamanı:** zaman telefonun saatiyle, ms; karenin köprüye vardığı an.
- **Türü:** I-kare mi, değil mi.
- **Kullanılabilir mi:** kayıp kare korumasından geçti ve çözüldü. Haritaya yalnız bunlar girer.
- **Çekildiği andaki açılar:** gövde ve gimbal açıları, derece. Telemetri saniyede 10 kez, kare 30 kez geliyor; açılar
  iki telemetri arasında hesaplanır (ara değerleme). Örnek: gimbal 100. ms'de −30°, 200. ms'de −32° ise 150. ms'de
  çekilmiş kare için −31° alınır. Kare çekildiği andan ~100–185 ms sonra damgalanır; açılar damgadan değil, çekildiği
  andan alınır.
- **Resmin kendisi:** çözülmüş görüntü. Renkli resme (`rgb()`, ~1 ms) yalnız kullanılacak kare çevrilir.

## Bileşenler ve önemli işlevler

| Bileşen | Önemli işlevler | Belge |
|---|---|---|
| Köprü (`android_bridge`) | `Protocol.watchdog`: sanal çubuk ve bağlantı bekçisi. Kimlik kanıtı ve yerel ağ denetimi. | [KOPRU](../bilesenler/KOPRU.md) |
| Sözleşme (`kasif.protocol`) | `Handshake` ve `proof` (kimlik doğrulama), `telemetry`, `placed` (açının zamandaki yeri), `VideoHeader`, `command` | [ILETISIM](../bilesenler/ILETISIM.md) |
| Kayıt (`kasif.recording`, `kasif.recorder`) | `load`: klasörü doğrulayarak okur, paketleri bayt sayısıyla ayırır. `Recorder`: gelen her şeyi hemen diske yazar. | [KAYIT](../bilesenler/KAYIT.md) |
| Kod çözücü (`kasif.decoder`) | `Decoder.decode`: paketi kareye çevirir; `pts` = paket numarası | [COZUCU](../bilesenler/COZUCU.md) |
| Koruma (`kasif.h264`, `kasif.guard`) | `Parser`: drone'un kare numarasını (`frame_num`) okur. `Guard`: dört kural, kayıpların sayılması. | [KORUMA](../bilesenler/KORUMA.md) |
| Kaynak (`kasif.source`, `kasif.live`) | `Assembler`, `RecordingSource`, `LiveSource` (`command`, `wait_connected`), `now_ms` (kesin PC saati) | [KAYNAK](../bilesenler/KAYNAK.md) |
| Sahte köprü (`kasif.fake_bridge`) | Kaydı köprü gibi yayınlar; kare düşürür, bağlantıyı keser, komuta yanıt verir | [SAHTE_KOPRU](../bilesenler/SAHTE_KOPRU.md) |
| Ölçüm (`kasif.measure`, `scripts/olc.py`) | Gecikme, titreşim, kayıp, saat kayması, çözme, fark, odak denetimi | [OLCUM](../bilesenler/OLCUM.md) |
| Masa testi (`kasif.screen`, `kaydet.py --masa`) | `flash`: ekranı yakıp söndürür. Otomatik gimbal taraması; kameradan köprüye gecikme. | [MASA](../bilesenler/MASA.md) |
| Fark tahmincisi (`kasif.lag`) | `LagEstimator`: gimbal taraması, gövde dönüşü (kayma ve dönme) ile farkı ölçer; son 5 ölçümün medyanı | [FARK](../bilesenler/FARK.md) |
| Kalibrasyon (`kasif.calibration`) | `board_rectangles` (vektör tahta), `detect`, `select`, `calibrate`, `report` | [KALIBRASYON](../bilesenler/KALIBRASYON.md) |
| Ayarlar (`kasif.config`) | Faz 1'de eklenen: `paths.recordings`, `bridge.key`; `scripts/anahtar.py` anahtarı üretir | [AYARLAR](../bilesenler/AYARLAR.md) |

## Kapı sonuçları

Tam kapı (yavaş ve ekran kartlı testler dahil), 2026-11-29:

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | Temiz |
| Biçim (`ruff format --check`) | 73 dosya biçimli |
| Tip (`mypy --strict`) | 15 kaynak dosyada sorun yok |
| Testler (birim / entegrasyon) | 249/249 geçti: 211 birim, 38 entegrasyon (3'ü yavaş, 1'i ekran kartlı); 252 s |
| Kapsam | %99,32 (2057 satır, 584 dal). Denenmeyen 10 satırın hepsi sahte köprüde. |
| Köprü (Kotlin, kapı dışında) | `ProtocolTest.kt` 10/10, köprü 2.0.1'in koduyla (2026-11-29'da yeniden koşuldu) |

Testlerin iki uyarısı DA3'ün kendi kodundan: `register_new_resolver` ve `torch.jit.script` kullanımdan kalkıyor
([FAZ0](FAZ0.md), bilinen sınırlar).

## Ölçümler (25010)

| Özellik | Ölçü | Eşik | Sonuç |
|---|---|---|---|
| Uyumluluk | Sözleşme testleri; kayıt okuma | Hepsi geçer | Geçti. 1.0'ın 37 kaydı okunuyor; her satır sözleşmeye uyuyor. |
| Bilgi güvenliği | Köprüde kimlik doğrulama (G1–G3) | Açık bulgu yok | Kapandı: kodda düzeltildi, Kotlin testleri geçti, telefonda el sıkışma geçti. |
| Bilgi güvenliği | DJI anahtarı, köprü anahtarı, oda görüntüsü depoda | Yok | Anahtarlar 221 dosyanın hiçbirinde yok. 2.0'da oda görüntüsü yok; 1.0 arşivinde üç harita resmi var (aşağıda). |
| Bilgi güvenliği | Model ağırlığının SHA-256 değeri | Resmî değer | Aynı; her tam kapıda yeniden denetleniyor. |
| Performans | Köprüden PC'ye video gecikmesi | Ölçülür | Medyan 6–11 ms, p95 19–41 ms; en kötüsü 1,9 s (kopma anları) |
| Performans | Kameradan köprüye gecikme (masa testi) | Ölçülür | p5 230–238 ms, beş seansta; medyan 255 ms (ilk test) |
| Performans | Kare ve telemetri aralığı | Ölçülür | Kare 33 ms (%5–95: 21–45); telemetri 100 ms (99–101) |
| Performans | Kod çözme | Ölçülür | Paket başına medyan 0,7–2,1 ms; bekletme ve hata yok |
| Performans | Saat eşitlemesi | Ölçülür | Gidiş-dönüş medyanı 9–14 ms; kayma milyonda −227 ile +13 |
| İşlevsel uygunluk | Kayıp kare | Ölçülür, bozuk kare haritaya girmez | Kayıtlarda hiç kayıp kare yok; bir kayıtta duraklama yüzünden 26 kare (%0,02) güvenli yönde atılıyor |
| İşlevsel uygunluk | Video–telemetri farkı | Ölçülür, düzeltilir | Köprü 2.0.1 ile masada 180–188 ms; eski kayıtlarda seanstan seansa 95–190 ms; uçarken öğreniliyor |
| Güvenilirlik | Bağlantı kopmasında veri kaybı | Yok | Kopmadan önce gelen her şey diskte (Wi-Fi kopması testi, sahte köprüyle) |
| Bakım yapılabilirlik | Uyarı sayısı; kapsam; belgeli bileşen oranı | 0; ≥ %90; %100 | 0 uyarı; kapsam %99,32; 12 bileşenin 12'sinin belgesi var |

## Plandan sapmalar

- **Kamera kalibrasyonu Faz 3'ün başına ertelendi (sahibinin kararı, 2026-11-29).** Araç yazıldı ve sentetik
  testlerle doğrulandı; tahta basılamadı. Sahibinin koşulu: ileride hata birikmesin, iş baştan yapılmasın. Gerekçe
  [PLAN](../PLAN.md)'da, "Fazlar" tablosunun altında:
  - Faz 2'nin ölçüleri kalibrasyona bağlı değil.
  - Hata pencereler zincirlenince (Faz 3) birikir; kalibrasyon ondan önce.
  - Kayıtlar etkilenmez.
  - Faz 2 motoru kamera bilgisini isteğe bağlı girdi olarak alacak.

  Faz 1'in çıkış ölçütü buna göre "kalibrasyon aracı sentetik testlerle doğrulanmış" oldu.
- **Planda olmayan, sahibinin isteğiyle eklenenler:**
  - video–telemetri farkının uçarken öğrenilmesi (`kasif.lag`);
  - her kalkışta fark kalibrasyonu ve 60 s kuralı;
  - otomatik masa testi için PC'den köprüye komut yolu (`cmd gimbal`);
  - K1'in köprüde düzeltilmesi (2.0.1);
  - kablosuz adb.
- **Claude'un eklemesi:** köprü de kimliğini kanıtlıyor (sahibine bildirildi; itiraz ederse çıkarılır).
- **Sonraki fazlara alınanlar:** her mesajın imzalanması, Faz 6'nın ilk işi oldu (ilk uçuş komutundan önce kapı
  şartı). Gecikme telafisi (sahibinin fikri) Faz 6 için PLAN'a eklendi.

## Faz sonu öz denetimi

- **Eskimiş belge cümleleri düzeltildi:**
  - KOPRU.md hâlâ "telefondaki uygulama 1.0'ın köprüsü" diyordu. Ayrıca sürüm 2.0.0 yazıyordu, G1–G3 "telefonda
    denenince kapanacak" diyordu ve masa testinin ölçtüğü gecikmeyi "ölçülemez" sayıyordu.
  - SAHTE_KOPRU.md sahte köprünün komut almadığını söylüyordu. Masa testinden beri `cmd gimbal`'a yanıt veriyor.
  - FARK.md, K1 düzeltmesini hâlâ gelecek zamanla anlatıyordu.
- **K5 değerlendirildi:** köprüde değişiklik gerekmiyor; PC saat farkını yarım saniyede bir ölçüyor ve kaymayı
  izliyor. Faz 6'da gecikme telafisiyle yeniden bakılacak.
- **Bağlantılar:** 65 Markdown dosyasındaki göreli bağlantıların hepsi var olan dosyayı gösteriyor.
- **Gizli bilgi:** köprü ve DJI anahtarı, depoya girecek 221 dosyanın hiçbirinde geçmiyor.
- **Görüntü:** 2.0'da resim, video ya da nokta bulutu yok. 1.0 arşivinde üç harita resmi var (`1.0/docs/img`, 1.0'ın
  29 Ekim commit'inden beri, GitHub'da da). Odanın renkli voksel haritaları; AGENTS.md'deki gizlilik kuralı
  "harita"yı da sayıyor. Sahibinin kararı (2026-11-29): diskte arşiv olarak kalsın, GitHub'dan silinsin. Depodan
  çıkarıldılar; dosyalar diskte, kök `.gitignore` onları dışarıda tutuyor. Yol, sahibinin kararıyla yalnız
  son hâlden: eski commit'lerde duruyorlar; depo gizli ([DURUM](../DURUM.md)).

## Bilinen sınırlar ve açık konular

- **Gerçek köprü uçuşta denenmedi:** kopma ve yeniden bağlanma yalnız sahte köprüyle sınandı. Yanlış anahtarın reddi
  de gerçek köprüde denenmedi; mantığı Kotlin birim testinde.
- **El sıkışmadan sonraki mesajlar imzasız ve şifresiz:** ilk uçuş komutundan önce kapatılacak (Faz 6'nın ilk işi).
- **Köprü bulguları K4 ve K5 açık:** ikisini de PC hesaba katıyor.
- **Video–telemetri farkı yalnız kamera dönerken öğreniliyor:** her kalkışta ilk dönüşe kadar 185 ms kullanılıyor.
  Köprü 2.0.1 ile fark uçuşta henüz ölçülmedi.
- **Sessiz bozulmada artık risk:** tam 16 karelik kayıp ve kısa boşluk birlikte; olası konumların %0,04'ü.
- **Kalibrasyon yok:** Faz 3'ün ilk işi. O zamana kadar iki kaba odak değeri var: gimbal taramalarından 885–980 px,
  Nested'in kendi tahmini 952–957 px.
- **Kotlin testleri kalite kapısında değil:** Android SDK istiyor; köprü değiştikçe elle koşuluyor.
- **Saat eşitlemesi:** sahibinin "yarım saniyede bir sormaya gerek yok" görüşü kayıtlı. Gerekçe sunuldu; sahibi aksini
  söylemezse böyle kalıyor ([DURUM](../DURUM.md)).

## Sonraki faz: Faz 2, Nested motoru

- **İçerik:**
  - GPU süreci, 3–6 karelik pencere, ısınma, sağlık izleme;
  - ön ve son işleme ekran kartında;
  - kamera bilgisi isteğe bağlı girdi;
  - testler için sahte motor.
- **Çıkış ölçütü ([KALITE](../KALITE.md)):**
  - 3 karelik pencere p95 ≤ 0,7 s;
  - en yüksek bellek ≤ 7 GB;
  - GPU süreci çökünce ≤ 10 s'de yeniden başlama;
  - bellek taşmasında toparlanma.

  Hız ve bellek, kamera bilgisiyle de bilgisiz de ölçülecek.
- **Başlangıç noktası (2026-11-29 denemesi, ürün kodu değil):**
  - Nested 2.0'ın ortamında, 31 Ekim uçuşunun 6 karesinde çalıştı: pencere 1,3 s, en çok 5,33 GB.
  - Dönüşü telemetriyle ~1° içinde buldu.
  - İki bulgu Faz 2'ye: ağırlıkta yardımcı ışın başlığının üç katmanı yok (yükleyici yalnız bunlara izin vermeli); DA3'ün
    ön işleyicisi kurulu olmayan paketler istiyor (ön işleme zaten GPU'da yazılacak).
