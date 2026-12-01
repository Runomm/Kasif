# Kâşif: yapay zekâ ajanları için başlangıç

Bu dosya, bu projede çalışan her yapay zekâ modeli ve ajan içindir (Claude, Codex, Gemini…). Bir oturuma sıfırdan
başlıyorsan önce bunu, sonra durum dosyasını oku. Kaldığın yerden devam etmek için gereken her şey depoda yazılıdır.

## Proje

Kâşif, DJI Mini 3 drone'unun kamerasından derinlik, konum ve harita çıkaran bir yer istasyonudur.

| Klasör | Ne | Kural |
|---|---|---|
| `1.0/` | Eski sistem; yalnız arşiv | Dokunma. 2.0 hiçbir şeyi buradan okumaz. Testlerine ve ölçümlerine güvenme. |
| `2.0/` | Sıfırdan yazılan yeni sistem | Her şey burada: kod, belgeler, sanal ortam, model ağırlığı, veriler. |

## Önce oku (sırayla)

1. [2.0/docs/DURUM.md](2.0/docs/DURUM.md): şu anki faz, sıradaki işler, sahibin kararını bekleyenler, oturum günlüğü.
2. [2.0/docs/PLAN.md](2.0/docs/PLAN.md): amaç, ilkeler, mimari, fazlar.
3. [2.0/docs/karar/](2.0/docs/karar/): alınmış kararlar ve gerekçeleri. Bir kararı değiştirmeden önce sahibine sor.
4. [2.0/docs/KALITE.md](2.0/docs/KALITE.md): ISO/IEC 25010:2023 hedefleri, test düzeyleri, "bitti" tanımı.
5. Son faz raporu: [2.0/docs/raporlar/](2.0/docs/raporlar/).
6. Gerektikçe: [2.0/docs/SOZLUK.md](2.0/docs/SOZLUK.md) ve bileşen belgeleri (`2.0/docs/bilesenler/`).

## Sahibin kalıcı kuralları

- **Dil:** yanıtlar, belgeler, arayüz metinleri ve kod yorumları Türkçe; kod adları İngilizce.
- **Tartış:** sahibinin söylediği her şeyi değerlendir. Katılmadığın yeri gerekçesiyle söyle; yanlış bir varsayımı
  sessizce kabul etme. Sahibi bunu açıkça istiyor.
- **Basit anlat:** sahibi, kodda gösterilen her yerin ne yaptığını ve sistemin akışını açıklayabilmeli. Sade Türkçe
  ve benzetmeler kullan.
- **Bitti tanımı:**
  - Belgesi (`2.0/docs/sablon/BILESEN.md`) ve testi olmayan bileşen bitmiş sayılmaz.
  - Her faz üç şeyle biter: Markdown rapor (`2.0/docs/sablon/FAZ_RAPORU.md`), kapsamlı bir PDF sunum
    (`2.0/docs/sunum/` → `2.0/scripts/pdf.py`) ve kalite kapısı.
  - Kapı geçmeden sonraki faza geçilmez.
- **Gereksiz kod yok:** her satır bir ihtiyaca bağlıdır; kodda yalnız önemli yerleri açıkla.
- **Git:** commit yalnız sahibinin isteğiyle; push her seferinde yeni onayla. Ana dala doğrudan işleme. Commit ve
  PR'lara yapay zekâ imzası ya da `Co-Authored-By` ekleme.
- **İndirme:** yalnız onayla; dosyayı, kaynağı ve boyutu söyleyerek sor.
- **Gizlilik:** sahibinin odasının fotoğrafı, karesi, haritası ya da renkli nokta bulutu depoya ve belgelere girmez;
  yalnız şematik çizim. Kayıtlar depo dışında kalır.
- **DJI ve köprü anahtarı:** `android_bridge/local.properties` (1.0 ve 2.0) içindeki DJI uygulama anahtarı ve köprü
  anahtarı (`BRIDGE_KEY`), `2.0\kasif.local.toml`'daki `[bridge] key` asla commit'lenmez, yazdırılmaz. DJI Fly
  decompile edilmez.
- **Uçuş:** uçuş kararı sahibinindir. Gerçek odada otonom keşif çalıştırılmaz.
- **Tanım:** Kâşif'i "tek kameralı" diye tanımlama; sahibi ikinci ve üçüncü kamera planlıyor.
- **Haritalama:** esas girdi görüntü. ToF gerektiğinde haritalamada da kullanılır (sahibinin kararı, 2026-12-01);
  asıl işi ölçek düzeltmesi; yükseklik çapası ve emniyet (alttaki boşluk) için de kullanılır, çünkü yer
  yüksekliğini kaymadan ölçer. Sınırları: menzili ~8 m, tam altındaki ilk
  yüzeyi (eşyanın üstünü) ölçer. Menzil dışında ve ToF'suz platformda sistem onsuz çalışır.
- **Yerel çalış:** bulut oturumu açma, önerme.
- **pip:** bu bilgisayardaki `pip.ini` erişilemeyen bir dizin gösteriyor; her pip komutunda `PIP_CONFIG_FILE=nul`
  kullan.

## Ortam

| Ne | Nerede |
|---|---|
| Asıl klasör ve git kökü | `C:\Projects\DroneHaritalama` (Windows 11, Python 3.12.0, RTX 4060 Laptop 8 GB, sürücü 621.24) |
| Sanal ortam | `2.0\.venv` (git dışı); kurulum: [2.0/README.md](2.0/README.md) |
| Model ağırlığı | `2.0\models\DA3NESTED-GIANT-LARGE-1.1` (git dışı); ortam testi SHA-256 değerini denetler |
| Makineye özgü yollar | `2.0\kasif.local.toml` (git dışı) |
| Köprü anahtarı | `2.0\kasif.local.toml` ve `2.0\android_bridge\local.properties` (git dışı); bir kez `scripts\anahtar.py` üretir |
| Köprünün derlenmesi | JDK 25 (`C:\Program Files\Java\jdk-25`), Android SDK (`%LOCALAPPDATA%\Android\Sdk`), Gradle bağımlılıkları `~\.gradle`'da (378 MB, indirildi). `local.properties` yoksa `ANDROID_HOME` verilir. |
| Kayıtlar (veri) | `2.0\data\kayitlar` (git dışı; oda görüntüsü içerir) |
| Veri setleri | `2.0\data\veri_setleri` (git dışı). TUM RGB-D'nin fr1/desk ve fr1/360 dizileri `tum\` altında, arşiv olarak; SHA-256 değerleri DURUM.md'de |
| Sağlık denetimi | `2.0` klasöründe `.venv\Scripts\python scripts\kalite.py`. Kapı geçiyorsa ortam ve kod sağlamdır. |

## Çalışma kopyaları (worktree)

Claude Code bir oturumu `.claude\worktrees\<ad>` altında, ayrı bir git çalışma kopyasında açabilir. O zaman:

- Kod çalışma kopyasında yazılır ve commit'lenir; sonra asıl klasördeki dala birleştirilir.
- Git dışı büyük dosyalar (`.venv`, `models`, `data`) yalnız asıl `2.0` klasöründe durur. Çalışma kopyasında
  `2.0\kasif.local.toml` oluştur; `[paths]` altına şu iki satırı yaz:
  `models = "C:/Projects/DroneHaritalama/2.0/models"` ve
  `recordings = "C:/Projects/DroneHaritalama/2.0/data/kayitlar"`.
- Hangi dalın nerede olduğu, DURUM.md'nin "Git" bölümünde yazar.

## Oturum sonunda

1. [2.0/docs/DURUM.md](2.0/docs/DURUM.md)'yi güncelle: faz ve işlerin durumu, sahibin kararını bekleyenler,
   günlüğe bir satır (tarih, model, ne yapıldı).
2. Kalite kapısı geçmeden bir işi "bitti" diye işaretleme.
3. Yarım kalan iş varsa nerede kaldığını ve sıradaki adımı DURUM.md'ye yaz. Sonraki oturum, başka bir model ya da
   bağlamı sıfırlanmış sen, yalnız depoyu okuyarak devam edebilmeli.
