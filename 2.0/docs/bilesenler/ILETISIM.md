# İletişim sözleşmesi, PC tarafı (`kasif.protocol`)

## Ne için

Köprüden gelen satırları ve video başlıklarını doğrulayıp çözer. Sözleşmenin kendisi (alanlar, birimler, örnekler)
[KOPRU.md](KOPRU.md)'de; bu modül onun PC'deki karşılığıdır. Benzetme: kapıdaki görevli. Gelen her mesajın kimliğine
bakar; uymayanı içeri almaz ama kapıyı da kapatmaz.

## Girdi ve çıktı

- **Girdi:** 9000'den ya da kayıttaki JSONL dosyalarından gelen bir satır (bayt ya da metin); 9001'den gelen 32 bayt;
  köprüyle ortak gizli anahtar.
- **Çıktı:**
  - `decode`: mesaj sözlüğü;
  - `telemetry`: `Telemetry` (zaman ms; açılar derece; drone havada mı);
  - `VideoHeader.unpack`: `VideoHeader` (köprünün sıra numarası dahil);
  - `Handshake`: el sıkışma; sonunda köprünün `hello`'sundaki video bağlantı noktası;
  - `clock_sample`: pong'dan saat farkı (`ClockSample`: varış anı, fark, gidiş-dönüş; ms).
- **PC'nin yolladıkları:** `auth` (`Handshake.answer`) ve `ping(seq, t_pc)` satırları (`encode` ile).

## Nasıl çalışır

- Bir satır, metin bir `type` alanı olan bir JSON nesnesi olmalı; değilse `ProtocolError`.
- Telemetride yalnız `type` ve `t` zorunlu, çünkü öteki alanlar sonradan eklendi ve eski kayıtlarda yok. 2.0'ın şimdi
  kullandığı alanlar (`t`, `att`, `gimbal`, `flying`) doğrulanıp `Telemetry`'ye alınır; mesajın tamamı `raw`'da
  kalır. Yeni bir alan, bir faz onu kullanmaya başlayınca `Telemetry`'ye eklenir.
- Köprü bilemediği bir açıyı `null` yollar. Yarım bir açı üçlüsü işe yaramaz; o zaman bütün üçlü `None` olur.
- Hata durumunda bağlantı koparılmaz. Çağıran, satırı atlar ve sayar. El sıkışma bunun dışında: oradaki her hata
  bağlantıyı bitirir, çünkü kimliği kanıtlanmamış bir köprüyle konuşulmaz.
- **El sıkışma (sürüm 2):** köprü bir soru yollar, PC kanıtını ve kendi sorusunu yollar, köprü kanıtını `hello`'ya
  ekler. Kanıt HMAC-SHA256'dır; anahtar ağda dolaşmaz ([KOPRU.md](KOPRU.md), kimlik doğrulama).

## Önemli işlevler

- **`decode(line)`:** satırı mesaja çevirir.
- **`number(value, name)`:** sonlu bir JSON sayısı ister. Python'da `True` bir tam sayı sayıldığı için mantıksal
  değerleri ayrıca reddeder; `NaN` ve sonsuz da reddedilir.
- **`telemetry(message)`:** telemetriyi doğrular ve çevirir.
- **`VideoHeader.unpack(data)` / `pack()`:** 32 baytlık başlık. `unpack` şunları reddeder: yanlış imza, bilinmeyen
  kodek, 8 MB'ı aşan kare. Bozuk bir başlık dev bir okuma başlatmasın diye. `seq`: köprünün sıra numarası, 65 536'da
  başa döner (`SEQ_MODULO`).
- **`Handshake(key)`:** bir bağlantının el sıkışması.
  - `answer(challenge)`: köprünün sorusuna `auth` satırı. Soru 32 onaltılık karakter olmalı.
  - `video_port(hello)`: köprünün kanıtını denetler, video bağlantı noktasını döndürür. Kanıt tutmazsa ya da köprü soru
    sormadan `hello` yolladıysa `ProtocolError`.
  - Sözleşme sürümü 2 değilse "köprü güncellenmeli" hatası: sürüm farklı bir köprüyle konuşulmaz.
- **`proof(key, label, first, second)`:** kimlik kanıtı. `same_proof` kanıtları sabit sürede karşılaştırır; ASCII
  olmayan bir yanıt da hata değil, ret olur.
- **`nonce()` / `is_nonce(value)`:** yeni rastgele soru; biçim denetimi.
- **`clock_sample(message, t_received)`:** köprü pingi yolun ortasında yanıtlamış sayılır: fark = köprünün saati −
  (gidiş + dönüş) / 2. Nasıl kullanıldığı: [KAYNAK](KAYNAK.md).
- **Süreler:** `TELEMETRY_PERIOD_MS` (100) ve `CLIENT_SILENCE_MS` (1500) köprüyle aynı. `PING_PERIOD_MS` (500) PC'nin
  seçimi: bekçinin süresinin üçte biri; iki ping kaybolsa da bağlantı düşmez.

## Ayarlar

Yok. Sabitler (bağlantı noktaları, kodekler, başlık düzeni) sözleşmenin parçası; ayar değil.

## Hata durumları

Sözleşmeye uymayan her şey `ProtocolError` verir (bir `ValueError`). Mesajda alanın adı ve gelen değer geçer, ör.
`telem.att üç öğeli bir liste olmalı, gelen: [1, 2]`.

## Testler

`tests/unit/test_protocol.py`, 52 test:
- **Sözleşme:**
  - `Protocol.kt`'deki tam sayı sabitleri (bağlantı noktaları, kodekler, telemetri ve bekçi süreleri, anahtar ve soru
    uzunlukları) Python'dakilerle aynı. Ping aralığı bekçinin süresinin en çok üçte biri.
  - Köprünün birim testindeki örnek kanıt (`ProtocolTest.kt`, `PROOF_VECTOR`) Python'da da aynı çıkar.
  - Köprünün `videoHeader` işlevindeki `put` çağrıları sırayla okunur; struct biçimine (`>4sBBHHHqqI`) çevrilince
    Python'unkiyle aynı çıkar.
  - Gerçek bir kayıttan alınan değerlerle başlık, KOPRU.md'deki tabloya göre bayt bayt kurulur; `pack` ve `unpack`
    ona uyar.
- **Mesajlar:** KOPRU.md'deki örnek satırlar çözülür; PC'nin `ping` satırı sözleşmedeki biçimde.
- **El sıkışma:**
  - Baştan sona: `auth` satırının alanları ve kanıtı; köprünün kanıtı tutunca video bağlantı noktası.
  - Eski bir bağlantının kanıtı yeni bağlantıda işe yaramaz.
  - Reddedilenler: sürümü 1 olan köprü, sırası bozuk mesaj, geçersiz soru, tutmayan ya da ASCII olmayan kanıt, anahtarı
    bilmeyen köprü, sorudan önce `hello`, geçersiz video bağlantı noktası.
- **Saat:** örnek bir pong'dan saat farkı ve gidiş-dönüş elle hesaplananla aynı.
- **Hatalar:**
  - Bozuk satırlar reddedilir: yarım JSON, UTF-8 olmayan bayt, nesne olmayan JSON, `type`'sız mesaj.
  - Bozuk telemetri reddedilir: `t` yok, mantıksal, NaN ya da metin; açı listesi yanlış; `flying` mantıksal değil.

## 25010

- **Uyumluluk (birlikte çalışabilirlik):** sözleşme testleri iki tarafı kaynağından karşılaştırır.
- **Güvenilirlik (hata toleransı):** bozuk girdi istisnayla ayrılır; çağıran devam edebilir.
- **Bilgi güvenliği (gerçeklik):** iki taraf da anahtarı bildiğini kanıtlar; anahtar ağda dolaşmaz.

## Bilinen sınırlar

- Komutlar (`stick`, `cmd`) henüz yok; Faz 6'da eklenecek.
- El sıkışmadan sonraki mesajlar imzalanmıyor ve şifrelenmiyor ([KOPRU.md](KOPRU.md), bilinen sınırlar).
- Köprünün sürüm 2'si henüz telefonda yok; PC tarafı yalnız sahte köprüyle denendi.
