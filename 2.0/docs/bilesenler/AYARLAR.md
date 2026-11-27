# Ayarlar (`kasif.config`)

## Ne için

Makineye özgü yolları (model ağırlıklarının ve kayıtların klasörü) ve köprüyle ortak gizli anahtarı depoya sokmadan
okumak. Bütün bileşenler ayarları buradan alır.

## Girdi ve çıktı

- **Girdi:** 2.0 klasöründeki `kasif.toml` (depoda, varsayılanlar) ve varsa `kasif.local.toml` (git dışı, makineye özgü).
- **Çıktı:**
  - `load`: `Paths` nesnesi; alanları `models` ve `recordings`.
  - `bridge_key`: köprüyle ortak gizli anahtar, 32 bayt.

## Nasıl çalışır

- **Yollar:** iki dosya sırayla okunur ve yerel dosyadaki anahtar varsayılanı ezer. Göreli bir yol, yazıldığı dosyanın
  klasörüne göre çözülür; program hangi klasörden çalıştırılırsa çalıştırılsın aynı yeri gösterir.
- **Köprü anahtarı:** yalnız `kasif.local.toml`'dan okunur. Depodaki `kasif.toml`'a yazılmış bir anahtar bilerek yok
  sayılır: gizli anahtar git'e girmemeli. Anahtar elle yazılmaz; `scripts/anahtar.py` üretir
  ([KOPRU.md](KOPRU.md), kimlik doğrulama).

## Önemli işlevler

- **`config.load(root)`:** `root` altındaki iki dosyanın `[paths]` bölümünü okur, yolları çözer ve `Paths` döndürür.
  Şu durumlarda `ValueError` verir:
  - bozuk dosya;
  - tablo olmayan `[paths]`;
  - bilinmeyen anahtar;
  - metin olmayan değer;
  - eksik anahtar.

  Amaç, bir yazım yanlışının sessizce yanlış klasöre gitmesini önlemek.
- **`config.bridge_key(root)`:** `kasif.local.toml`'daki `[bridge] key`'i okur: 64 onaltılık karakter (küçük harf).
  Yoksa, biçimi bozuksa ya da `[bridge]`'de bilinmeyen bir anahtar varsa `ValueError`.
- **`config.create_bridge_key(root)`:** yeni bir anahtar üretir ve iki git dışı dosyaya yazar: `kasif.local.toml`
  (`[bridge] key`) ve `android_bridge/local.properties` (`BRIDGE_KEY`; köprü derlenirken okur).
  - Anahtar ekrana yazılmaz.
  - Dosyalardan birinde anahtar zaten varsa hiçbirine yazmaz: anahtar değişirse köprü yeniden derlenmeli, bu yüzden
    kendiliğinden değişmez.
  - `local.properties` yoksa yazmaz: DJI anahtarı ve `sdk.dir` de orada olmalı.
  - `local.properties`'teki öteki satırlar (DJI anahtarı dahil) bayt bayt korunur.

## Ayarlar

| Anahtar | Dosya | Varsayılan | Anlamı |
|---|---|---|---|
| `paths.models` | ikisi de | `models` | Model ağırlıklarının klasörü |
| `paths.recordings` | ikisi de | `data/kayitlar` | Kayıt oturumlarının klasörü ([KAYIT](KAYIT.md)); oda görüntüsü içerir, git dışı |
| `bridge.key` | yalnız `kasif.local.toml` | yok | Köprüyle ortak gizli anahtar; `scripts/anahtar.py` üretir |

Anahtarı üretmek için `2.0` klasöründe (bir kez; köprü sonra yeniden derlenip kurulur):

```powershell
.venv\Scripts\python scripts\anahtar.py
```

## Hata durumları

`ValueError` verir; mesajda dosyanın ve anahtarın adı geçer. Ör. `kasif.toml: bilinmeyen ayar paths.modles`,
`köprü anahtarı yok: kasif.local.toml'da [bridge] key olmalı; scripts/anahtar.py üretir`.

## Testler

`tests/unit/test_config.py` (22 test) şunları doğrular:
- göreli yolun dosyanın yanında çözülmesi;
- yerel dosyanın varsayılanı ezmesi;
- bilinmeyen, eksik ve metin olmayan değerin hata vermesi;
- bozuk dosyanın ve tablo olmayan `[paths]`'in hata vermesi (mesajda dosyanın adı geçer);
- depodaki ayarın okunabilmesi;
- köprü anahtarı: yerel dosyadan okunur; yoksa, kısaysa, büyük harfliyse, sayıysa, yanında bilinmeyen anahtar varsa
  hata; depodaki dosyadaki anahtar okunmaz;
- anahtar üretme: iki dosyaya aynı anahtar; `local.properties`'in öteki baytları korunur (Windows satır sonu, sonda
  satır sonu olmaması, UTF-8 olmayan bayt); var olan anahtar değiştirilmez; `local.properties` yoksa üretilmez.

## 25010

- **Bakım yapılabilirlik (değiştirilebilirlik):** ayarlar tek yerde.
- **Esneklik (uyarlanabilirlik):** başka bir makinede yalnız yerel dosya değişir.
- **Etkileşim yeteneği (kullanıcı hatasından koruma):** yazım yanlışı hata verir.
- **Bilgi güvenliği (gizlilik):** anahtar yalnız git dışı dosyalarda; ekrana yazılmaz.

## Bilinen sınırlar

- Yeni ayarlar ihtiyaç doğdukça eklenecek.
- Anahtar düz metin olarak diskte durur; bilgisayarın ve telefonun kendisi güvende olmalı.
