# Faz 0 raporu: Temel

- **Tarih:** 2026-11-25
- **Dal:** `claude/droneharitalama-devam-cbdb18` (1.0 taşıması `8f3911e` üzerinde)
- **Commit:** Faz 0 commit'i (bu rapor onunla birlikte işlendi); `main` dalında, GitHub'a gönderildi

## Ne yapıldı

```mermaid
flowchart LR
    kilit["requirements-lock.txt"] --> venv[".venv: Python 3.12, PyTorch 2.11 CUDA 12.8, DA3 3d835ec"]
    toml["kasif.toml + kasif.local.toml"] --> ayar["kasif.config"]
    ayar --> ortam["Ortam testi"]
    agirlik["models/DA3NESTED-GIANT-LARGE-1.1"] --> ortam
    venv --> kapi["scripts/kalite.py: stil, biçim, tip, test, kapsam"]
    ortam --> kapi
```

1. **1.0 taşıması işlendi:** `8f3911e`, `claude/1.0-tasima` dalında. 113 dosya içerik değişmeden `1.0/` altına
   alındı; kök `.gitignore` yalnız oturum çalışma klasörlerini dışarıda tutuyor.
2. **2.0 iskeleti:**
   - `src/kasif/` (ayarlar);
   - `tests/` (birim ve entegrasyon);
   - `scripts/kalite.py`;
   - `pyproject.toml` (ruff, `mypy --strict`, pytest, kapsam ≥ %90);
   - `.gitignore`.
3. **Sanal ortam:** `C:\Projects\DroneHaritalama\2.0\.venv` (4,82 GB). Python 3.12.0, PyTorch 2.11.0+cu128,
   numpy 2.5.4. DA3 `3d835ec` sürümüne sabit ve bağımlılıksız kuruldu ([karar 0009](../karar/0009-da3-kutuphanesi.md)).
   Toplam 32 paket; kesin liste `requirements-lock.txt`'de. 1.0'da kurulu olan torchvision eklenmedi, çünkü DA3 model
   kodu onu kullanmıyor.
4. **Model ağırlığı:** `models/DA3NESTED-GIANT-LARGE-1.1/model.safetensors`, 6 759 558 100 bayt. SHA-256 değeri
   Hugging Face'in resmî değeriyle aynı.
5. **Belgeler:**
   - [PLAN](../PLAN.md);
   - [KALITE](../KALITE.md) (25010 hedefleri);
   - [SOZLUK](../SOZLUK.md);
   - 9 [karar kaydı](../karar/);
   - 2 [şablon](../sablon/);
   - [AYARLAR](../bilesenler/AYARLAR.md) bileşen belgesi.
6. **Yanlışlıkla depoya girmeye karşı önlem:** iki git dışı klasör, git'in yerel hariç tutma listesine
   (`.git/info/exclude`) eklendi:
   - sanal ortam: `C:\Projects\DroneHaritalama\2.0\.venv`, 4,82 GB;
   - model ağırlığı: `C:\Projects\DroneHaritalama\2.0\models`, 6,76 GB.

   2.0'ın `.gitignore`'u asıl klasöre ulaşana kadar, orada yanlışlıkla yapılan bir `git add` bunları depoya
   sokamaz.

7. **Yapay zekâ ajanları için devir düzeni:** başka bir model, başka bir hesap ya da bağlamı sıfırlanmış bir oturum
   yalnız depoyu okuyarak devam edebilsin diye üç dosya eklendi:
   - `AGENTS.md` (depo kökünde): her modelin ilk okuyacağı dosya. Proje, okuma sırası, sahibin kalıcı kuralları,
     ortam ve çalışma düzeni.
   - `CLAUDE.md` (depo kökünde): Claude Code'un otomatik okuduğu dosya; AGENTS.md'yi içine alır.
   - [DURUM.md](../DURUM.md): canlı takip dosyası. Faz durumu, sıradaki işler, sahibin kararını bekleyenler ve
     oturum günlüğü burada; her oturumun sonunda güncellenir.
8. **Kayıtlar 2.0'a kopyalandı:** `C:\Projects\DroneHaritalama\2.0\data\kayitlar` (git dışı). 37 kayıt klasörü ve
   45 harita çıktısı, toplam 2,24 GB; kopya kaynağıyla bayt bayt aynı. 2.0 artık 1.0'dan hiçbir şey okumuyor.
9. **Faz sunumu (PDF):** kaynağı `docs/sunum/FAZ0.html`, çıktısı [FAZ0.pdf](FAZ0.pdf) (214 KB). `scripts/pdf.py`,
   Edge'in başsız yazdırmasıyla ek paket olmadan üretiyor ([karar 0010](../karar/0010-rapor-bicimi.md)).

## Bileşenler ve önemli işlevler

- **Ayarlar (`kasif.config`):** `config.load` iki ayar dosyasını sırayla okur ve yereldeki değer varsayılanı ezer.
  Yazım yanlışı, bozuk dosya ya da yanlış biçim hata verir; mesajda dosyanın adı geçer. Belge:
  [AYARLAR](../bilesenler/AYARLAR.md).
- **Ortam testi (`tests/integration/test_environment.py`):** CUDA'nın hazır olduğunu, DA3 model kodunun ağır
  paketleri (evo, gsplat, trimesh, moviepy, open3d) çekmeden yüklendiğini ve ağırlığın resmî SHA-256 değerini
  taşıdığını doğrular.
- **Kalite kapısı (`scripts/kalite.py`):** stil, biçim, tip denetimi ve testleri sırayla çalıştırır; biri kalırsa
  kapı kalır.

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | Temiz |
| Biçim (`ruff format --check`) | 25 dosya biçimli: 6 Python dosyası, `pyproject.toml` ve Markdown belgeleri (belgelerdeki Python blokları da denetleniyor) |
| Tip (`mypy --strict`) | 2 kaynak dosyada sorun yok |
| Testler | 11/11 geçti (8 birim, 3 entegrasyon: CUDA, DA3 içe aktarma, ağırlığın SHA-256 değeri); 12 s |
| Kapsam | Satır ve dal %100 (33 satır, 14 dal) |
| README ile sıfırdan kurulum | Geçici bir ortamda kilit dosyasıyla 234 s. Ortam birebir aynı; CUDA ve DA3 çalışıyor. |

İlk çalıştırmada kapı stil adımında kaldı: testlerdeki `match=` kalıplarında "." kaçışsızdı. `re.escape` ile
düzeltildi ve kapı geçti.

## Faz sonu öz denetimi

Faz kapanmadan önce bütün dosyalar yeniden gözden geçirildi:

- Belgelerdeki bütün göreli bağlantılar doğru dosyayı gösteriyor (22 Markdown dosyası).
- Commit'e girecek dosyalarda gizli bilgi, oda görüntüsü ya da yapay zekâ imzası yok; büyük dosyalar git dışında.

Bulunup düzeltilenler:

- **Ayar okuyucu:** bozuk bir dosyada hangi dosya olduğunu söylemiyordu; `[paths]` tablo değilse anlamsız bir hata
  veriyordu. İkisi düzeltildi ve iki birim testi eklendi.
- **Kalite kapısı:** çıktısı borudan okunurken Türkçe harfler bozuk görünüyordu; çıktı UTF-8'e sabitlendi.
- **PDF aracı:** Edge bulunamazsa anlamsız bir hata veriyordu; açık bir mesaj eklendi.
- **Belgeler:** README'ye Git gereksinimi, sözlüğe dört terim, depo köküne insanlar için bir README eklendi.

## Ölçümler (25010)

| Özellik | Ölçü | Sonuç |
|---|---|---|
| Esneklik (kurulabilirlik) | README ve kilit dosyasıyla sıfırdan kurulum | Çalışıyor |
| Bilgi güvenliği (bütünlük) | Model ağırlığının SHA-256 değeri | Resmî değerle aynı; her kapıda yeniden denetleniyor |
| Bakım yapılabilirlik | `ruff` ve `mypy --strict` uyarı sayısı; kapsam | 0 uyarı; %100 |

Diğer özellikler ilgili fazlarda ölçülecek ([KALITE.md](../KALITE.md)).

## Plandan sapmalar

- **PyAV ve SciPy kurulmadı:** planda Faz 0'a yazılmışlardı. İlk kullanılacakları fazlarda (Faz 1; Faz 3–4)
  eklenecekler; kullanılmayan paket kurulmaz.
- **Kodun ve büyük dosyaların yeri:** her şey 2.0'a aittir; 1.0'a hiçbir şey eklenmedi.
  - Kod, bu oturumun git çalışma kopyasında (`.claude\worktrees\peaceful-ptolemy-c9a182\2.0`) yazıldı.
    Commit'lenip birleştirilince `C:\Projects\DroneHaritalama\2.0` altında görünecek.
  - Sanal ortam ve ağırlık git'ten geçmediği için doğrudan oraya kuruldu. Çalışma kopyasındaki `kasif.local.toml`
    onları gösteriyor.

## Bilinen sınırlar ve açık konular

- **DA3 kodundaki iki kullanımdan kalkma uyarısı:** ikisi de bizim kodumuzda değil. Kilit dosyası sürümleri
  sabitlediği için bir anda bozulmazlar.
  - `depth_anything_3/cfg.py:25`, `OmegaConf.register_new_resolver("eval", eval)`: omegaconf 2.4 bu işlevin adını
    `register_resolver` yaptı; DA3 eski adı kullanıyor. Bu satır ayrıca yapılandırma dosyalarında `${eval:...}` ile
    Python kodu çalıştırmaya izin veriyor. Bu yüzden DA3 üzerinden yalnız DA3'ün kendi yapılandırmaları yüklenmeli.
  - `depth_anything_3/utils/geometry.py:54`, `@torch.jit.script`: poz matrisinin tersini alan `affine_inverse`
    işlevinde. PyTorch 2.11 TorchScript'i kullanımdan kaldırıyor, yerine `torch.compile` öneriyor. Şimdilik çalışıyor.
    Öngörülen tek etki: Faz 6'daki TensorRT dönüşümünde bu işlev dışa aktarmayı zorlayabilir. O zaman dört satırlık düz
    bir Python sürümüyle değiştirilir.
- **Python sürümü:** 3.12.0, 3.12'nin eski bir yamasıdır. Son yamaya geçmek kilit dosyası sayesinde kolay.
- **Eski oturum klasörü:** `1.0\.claude\worktrees\droneharitalama-devam-cbdb18`, sahibinin kararıyla arşiv olarak
  yerinde bırakıldı. Git dışında; 2.0 ona bağlı değil.

## Sonraki faz: Faz 1, kaynak ve kayıt

- **Köprü:** kodu 2.0'a kopyalanır ve baştan sona incelenir. Bilinen bulgular: kimlik doğrulamasız komut kanalı,
  admin/admin RTSP.
- **Ortak kaynak:** 1.0 kayıt biçiminin okunması; canlı köprü ve kayıt oynatmanın aynı arayüzle sunulması.
- **Zaman:** zaman hizalama; gecikme, titreşim ve paket kaybının ölçülmesi.
- **Kalibrasyon:** kamera kalibrasyonunun yeniden yapılması. Tahta basılırken bir karenin kenarı cetvelle ölçülmeli.
