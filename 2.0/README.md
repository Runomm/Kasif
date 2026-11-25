# Kâşif 2.0

Drone kamerasından derinlik, konum ve harita çıkaran yer istasyonu. 1.0'dan bağımsız olarak sıfırdan yazılıyor.

- **Güncel durum:** [docs/DURUM.md](docs/DURUM.md)
- **Plan ve mimari:** [docs/PLAN.md](docs/PLAN.md)
- **Yapay zekâ ajanları için başlangıç:** [../AGENTS.md](../AGENTS.md)

## Klasörler

| Yer | İçerik |
|---|---|
| `src/kasif/` | Sistemin kodu |
| `tests/unit/`, `tests/integration/`, `tests/system/` | Üç test düzeyi ([docs/KALITE.md](docs/KALITE.md)) |
| `scripts/kalite.py` | Kalite kapısı: stil, biçim, tip denetimi, testler |
| `docs/` | Plan, kalite hedefleri, sözlük, karar kayıtları (`karar/`), şablonlar (`sablon/`), faz raporları (`raporlar/`) |
| `kasif.toml` | Varsayılan ayarlar. Makineye özgü yollar `kasif.local.toml`'a yazılır (git dışı). |
| `models/`, `.venv/` | Model ağırlıkları ve sanal ortam (git dışı) |
| `data/kayitlar/` | Uçuş kayıtları (git dışı; oda görüntüsü içerir) |
| `docs/sunum/` | Faz sunumlarının HTML kaynağı; PDF'ler `docs/raporlar/` altında |

## Kurulum (Windows, Python 3.12, NVIDIA ekran kartı, Git)

Git gerekir: DA3, kilit dosyasındaki sabit sürümle doğrudan GitHub'dan kurulur.

```powershell
py -3.12 -m venv .venv
$env:PIP_CONFIG_FILE = "nul"
.venv\Scripts\python -m pip install --no-deps --extra-index-url https://download.pytorch.org/whl/cu128 -r requirements-lock.txt
```

- `PIP_CONFIG_FILE = "nul"`: bu bilgisayardaki `pip.ini` erişilemeyen bir paket dizini gösteriyor; o dosya atlanır.
- `--no-deps`: kilit dosyası bütün paketleri kesin sürümleriyle zaten listeliyor. DA3'ün kendi bağımlılık listesi
  (xformers, numpy<2, open3d…) kurulmaz; nedeni [docs/karar/0009](docs/karar/0009-da3-kutuphanesi.md).

Model ağırlığı `models/DA3NESTED-GIANT-LARGE-1.1/` altında durur (`config.json`, `model.safetensors`; kaynak:
huggingface.co/depth-anything). Dosyanın bozulmadığını ortam testi SHA-256 ile denetler.

## Kalite kapısı

```powershell
.venv\Scripts\python scripts\kalite.py           # hepsi: GPU'lu ve yavaş testler dahil
.venv\Scripts\python scripts\kalite.py --hizli   # GPU istemeyen ve yavaş olmayan testler
```

Bir faz bu kapıyı geçmeden bitmiş sayılmaz.

## Faz sunumu (PDF)

```powershell
.venv\Scripts\python scripts\pdf.py docs\sunum\FAZ0.html docs\raporlar\FAZ0.pdf
```

HTML sunumu Edge'in başsız yazdırmasıyla PDF'e çevirir; ek paket gerekmez ([karar 0010](docs/karar/0010-rapor-bicimi.md)).
