# Ayarlar (`kasif.config`)

## Ne için

Makineye özgü yolları (şimdilik model ağırlıklarının klasörü) depoya sokmadan okumak. Bütün bileşenler ayarları
buradan alır.

## Girdi ve çıktı

- **Girdi:** 2.0 klasöründeki `kasif.toml` (depoda, varsayılanlar) ve varsa `kasif.local.toml` (git dışı, makineye özgü).
- **Çıktı:** `Paths` nesnesi; şimdilik tek alanı var: `models`.

## Nasıl çalışır

İki dosya sırayla okunur ve yerel dosyadaki anahtar varsayılanı ezer. Göreli bir yol, yazıldığı dosyanın klasörüne
göre çözülür; program hangi klasörden çalıştırılırsa çalıştırılsın aynı yeri gösterir.

## Önemli işlevler

`config.load(root)`: `root` altındaki iki dosyanın `[paths]` bölümünü okur, yolları çözer ve `Paths` döndürür.
Şu durumlarda `ValueError` verir:
- bozuk dosya;
- tablo olmayan `[paths]`;
- bilinmeyen anahtar;
- metin olmayan değer;
- eksik anahtar.

Amaç, bir yazım yanlışının sessizce yanlış klasöre gitmesini önlemek.

## Ayarlar

| Anahtar | Varsayılan | Anlamı |
|---|---|---|
| `paths.models` | `models` | Model ağırlıklarının klasörü |

## Hata durumları

`ValueError` verir; mesajda dosyanın ve anahtarın adı geçer. Ör. `kasif.toml: bilinmeyen ayar paths.modles`.

## Testler

`tests/unit/test_config.py` (8 test) şunları doğrular:
- göreli yolun dosyanın yanında çözülmesi;
- yerel dosyanın varsayılanı ezmesi;
- bilinmeyen, eksik ve metin olmayan değerin hata vermesi;
- bozuk dosyanın ve tablo olmayan `[paths]`'in hata vermesi (mesajda dosyanın adı geçer);
- depodaki ayarın okunabilmesi.

## 25010

- **Bakım yapılabilirlik (değiştirilebilirlik):** ayarlar tek yerde.
- **Esneklik (uyarlanabilirlik):** başka bir makinede yalnız yerel dosya değişir.
- **Etkileşim yeteneği (kullanıcı hatasından koruma):** yazım yanlışı hata verir.

## Bilinen sınırlar

Şimdilik yalnız `paths.models` var; yeni ayarlar ihtiyaç doğdukça eklenecek.
