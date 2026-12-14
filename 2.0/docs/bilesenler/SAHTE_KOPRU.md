# Sahte köprü (`kasif.fake_bridge`)

## Ne için

Canlı kaynak, drone ve telefon olmadan denensin diye. Sahte köprü PC'de çalışır. Bir kaydı alır ve telefondaki köprü
gibi 9000 ile 9001'den yayınlar; canlı kaynak onunla gerçek köprüyle konuşur gibi konuşur.

Asıl değeri, onu bilerek bozabilmemiz: kare düşürür, bağlantıyı keseriz ve korumaların çalıştığını görürüz. Buna hata
enjeksiyonu deniyor.

## Girdi ve çıktı

- **Girdi:** bir `recording.Recording`. Seçenekler:
  - `key`: ortak gizli anahtar; verilmezse rastgele üretilir (`bridge.key`).
  - `forge`: bu paketlerin imzası bozuk yollanır (araya girilmiş kare taklidi; sözleşme 3). `bad_signatures`: yer
    istasyonundan gelip imzası ya da sırası tutmayan satır (köprüdeki gibi bağlantı kapatılır).
  - `drop`: yolda kaybolacak paketler; drone ile kumanda arasındaki radyo kaybı. Bu kareler köprüye hiç ulaşmaz, sıra
    numarası da almaz.
  - `overflow`: bu paketlerde köprünün kuyruğu taşar. Kare atılır, sonraki I-kare beklenir; sıra numarasında boşluk
    kalır.
  - `cut`: bu paketlerden hemen önce iki bağlantı birden kesilir; Wi-Fi kopması.
  - `offset_ms`: köprü saatinin PC saatinden farkı (varsayılan −1234,5 ms).
- **Çıktı:** iki TCP sunucusu (`control_port`, `video_port`; işletim sisteminin verdiği boş bağlantı noktaları).
  Ayrıca:
  - `connections`: kimliğini kanıtlayıp kabul edilen bağlantı sayısı;
  - `finished`: kaydın sonuna gelindiğinde işaretlenir.

## Nasıl çalışır

Gerçek köprünün davranışını taklit eder (`BridgeServer.kt`, `VideoForwarder.kt`):
- Bağlanan önce kimliğini kanıtlar (`authenticate`: soru, PC'nin kanıtı, köprünün kanıtı). Kanıtlayamayana
  "kimlik doğrulanamadı" denir ve bağlantısı kapatılır; yer tutamaz.
- Tek yer istasyonu kabul edilir; kimliğini kanıtlayan ikincisi "meşgul" mesajıyla geri çevrilir.
- Kabul edilen istasyona `hello` yollanır; içinde video bağlantı noktası ve köprünün kanıtı var.
- Ping'e pong; pong'da köprünün saati.
- Komuta (`cmd`) `ack`: `gimbal` yapılır, `stop` (emniyet bekçisinin dur komutu) kabul edilir, öteki adlar
  "bilinmeyen komut" diye reddedilir (`COMMANDS`). Gimbal
  komutundan sonra telemetrideki pitch verilen açıya döner; `gimbal_moves=False` ise komut kabul edilir ama gimbal
  kımıldamaz (gerçek köprüdeki takılı gimbal, `GIMBAL_STUCK`).
- 1,5 s mesaj yollamayan istasyon düşürülür (köprünün bekçisi). Video da onunla kapanır.
- Video yalnız kimliğini kanıtlamış istasyonun adresinden kabul edilir. Yeni video istemcisine I-kareden başlanır;
  yenisi eskisinin yerini alır.
- Köprüye ulaşan her kare bir sıra numarası alır (video başlığında).
- Telemetri yalnız bağlı istasyona yollanır. Kayıt cihazının eklediği `t_pc` alanı çıkarılır; köprünün mesajında yok.
  Mesajın anı köprünün saatine kaydırılırken değerlerin geldiği anlar (`att_t`, `gimbal_t`) da aynı kadar kaydırılır.

`authenticate(sock, key)` modülde ayrı bir işlev: testlerdeki küçük köprüler de aynı el sıkışmayı kullanır.

Yayın, ilk yer istasyonu kontrol ve video kanallarına bağlanınca başlar ve kaydın kendi hızında sürer. Her kare ve
telemetri, köprüye "vardığı" anda köprünün saatiyle, tam ms olarak damgalanır. Aralıklar kayıttakiyle aynıdır.

## Önemli işlevler

- **`BridgeServer`** (2026-12-14): köprünün sunucu yanı (kapılar, kimlik, tek yer istasyonu, imzalı satırlar ve
  kareler, bekçiler). `FakeBridge` onun üstünde kaydı oynatır, `kasif.sim.bridge.SimBridge` simülasyondaki drone'u
  yayınlar ([SIMULASYON](SIMULASYON.md)). Gelen komutu `_command`, sanal çubuğu `_stick` karşılar.

- **`FakeBridge(rec, key=..., drop=..., overflow=..., cut=..., offset_ms=...)`:** sunucuları açar ve yayını hazırlar.
- **`authenticate(sock, key)`:** köprü tarafının sorgu-yanıtı; PC kanıtlarsa köprünün kanıtını döndürür.
- **`now()`:** köprünün saati: PC saati (`live.now_ms`) + `offset_ms`. Testler bu farkı geri bulur.
- **`commands`:** yer istasyonundan gelen komutlar, geliş sırasıyla; testler bakar.
- **`close()`:** yayını durdurur, bağlantıları ve sunucuları kapatır.

## Ayarlar

Yok.

## Hata durumları

| Durum | Davranış |
|---|---|
| Kayıtta video yok | `ValueError` |
| Kimliğini kanıtlayamayan bağlantı | "kimlik doğrulanamadı", bağlantı kapanır |
| Kimliği kanıtlanmamış adresten video bağlantısı | Hemen kapanır |
| Bozuk JSON satırı | Bağlantı kapanır. Gerçek köprü artık satırı atlıyor (K2); sahte köprü PC'nin bozuk satır yollamadığını varsayar |
| Yer istasyonu bağlantıyı kapattı | Yayın sürer; telemetri ve video kimseye yollanmaz |

## Testler

`tests/integration/test_live.py` ve `test_live_recording.py` sahte köprüyü kullanır ([KAYNAK](KAYNAK.md),
[KAYIT](KAYIT.md)). Köprünün kendi davranışını sınayan testler:
- yanlış anahtarlı istasyon geri çevrilir ve yer tutamaz;
- kimliği kanıtlanmamış video bağlantısı kapatılır;
- ikinci istasyon geri çevrilir;
- ping atmayan istasyon 1,5 s'de düşürülür;
- kuyruk taşması sıra numarasında boşluk bırakır;
- videosuz kayıt reddedilir.

## 25010

- **Bakım yapılabilirlik (test edilebilirlik):** canlı kaynak drone'suz, uçtan uca test edilebiliyor.
- **Güvenilirlik ve emniyet:** kare kaybı ve bağlantı kopması hata enjeksiyonuyla deneniyor ([KALITE.md](../KALITE.md)).

## Bilinen sınırlar

- Yalnız kaydın kendi hızında yayınlar.
- Komutlardan `cmd gimbal` yapılır, `cmd stop` kabul edilir (yanıtları `ack`); `stick`, öteki komutlar ve olaylar
  (`event`) yok. Planlama ve keşifle gerekirse eklenir.
- Radyodaki gecikme ve topluca gelme yalnız kaydın kendi zamanlamasıyla vardır; ayrıca üretilmez.
- Yerel ağ denetimi yok: testler hep aynı bilgisayarda (127.0.0.1) çalışır.
- Kareleri, kayıttaki varış anıyla damgalar. Windows'ta bekleme birkaç ms erken ya da geç bittiği için gerçek
  gönderim anı damgadan biraz sapabilir.
