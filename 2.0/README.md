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
  (xformers, numpy<2…) kurulmaz; nedeni [docs/karar/0009](docs/karar/0009-da3-kutuphanesi.md).
- Open3D haritanın kütüphanesi ([docs/karar/0013](docs/karar/0013-harita-kutuphanesi.md)); içe aktarılırken istediği
  plotly ve dash da kilit dosyasında. Jupyter paketleri kurulmaz.
- scipy poz grafiğinin seyrek çözücüsü (Faz 6; [POZ_GRAFIGI](docs/bilesenler/POZ_GRAFIGI.md)).

Model ağırlığı `models/DA3NESTED-GIANT-LARGE-1.1/` altında durur (`config.json`, `model.safetensors`; kaynak:
huggingface.co/depth-anything). Dosyanın bozulmadığını ortam testi SHA-256 ile denetler. Ağırlıkların lisansı
CC BY-NC 4.0 (yalnız ticari olmayan kullanım); atıf ve ayrıntı kök README'de, "Lisans".

## Kalite kapısı

```powershell
.venv\Scripts\python scripts\kalite.py           # hepsi: GPU'lu ve yavaş testler dahil
.venv\Scripts\python scripts\kalite.py --hizli   # GPU istemeyen ve yavaş olmayan testler
```

Bir faz bu kapıyı geçmeden bitmiş sayılmaz.

## Köprü anahtarı ve uçuş kaydı

```powershell
.venv\Scripts\python scripts\anahtar.py              # bir kez: köprüyle ortak gizli anahtar
.venv\Scripts\python scripts\kaydet.py 192.168.43.1  # telefonun IP adresi; Ctrl+C ile durur
.venv\Scripts\python scripts\kaydet.py 192.168.43.1 --masa  # otomatik masa testi (gimbal komutla)
```

- `anahtar.py`, anahtarı `kasif.local.toml` ve `android_bridge/local.properties` dosyalarına yazar (ikisi de git dışı).
  Sonra köprü yeniden derlenip telefona kurulur ([KOPRU](docs/bilesenler/KOPRU.md)).
- `kaydet.py`, köprüden gelen her şeyi `paths.recordings` altına yazar ([KAYIT](docs/bilesenler/KAYIT.md)).
- `--masa`: kameradan PC'ye gecikmeyi ölçen masa testi; adımları [MASA](docs/bilesenler/MASA.md)'da.

## Kayıtlardan ölçüm

```powershell
.venv\Scripts\python scripts\olc.py           # bütün kayıtlar; Markdown rapor ekrana
.venv\Scripts\python scripts\olc.py --hizli   # kareleri çözme ölçüsü atlanır
```

Gecikme, titreşim, kayıp, saat kayması, kod çözme ve video ile telemetri arasındaki zaman farkı
([OLCUM](docs/bilesenler/OLCUM.md)).

## Kamera kalibrasyonu

```powershell
.venv\Scripts\python scripts\tahta.py                     # A4 tahta: data\tahta\tahta.pdf; %100 ölçekle basılır
.venv\Scripts\python scripts\kalibre.py <kayıt adı>       # özet ekrana
.venv\Scripts\python scripts\kalibre.py <kayıt adı> --yaz # kalibrasyon\ klasörüne de yazar
```

Tahtanın basılması, çekim ve sonucun okunması: [KALIBRASYON](docs/bilesenler/KALIBRASYON.md).

## Nested'in kalite testi

```powershell
.venv\Scripts\python scripts\kalite_testi.py          # bütün yapılandırmalar (~20 dk); ekran kartı ister
.venv\Scripts\python scripts\kalite_testi.py --hizli  # her yapılandırmada 4 pencere
.venv\Scripts\python scripts\kalite_testi.py --fp32   # fp32 karşılaştırması da (yavaş)
```

Pencere boyu, sayı duyarlığı, adım boyu, kare seçici ve kamera bilgisi; TUM RGB-D'nin iki dizisi
(`data\veri_setleri\tum`) ve 31 Ekim oda uçuşu. Sonuç `data\kalite_testi\<an>\sonuc.json`
([KALITE_TESTI](docs/bilesenler/KALITE_TESTI.md)). Ölçerken öteki uygulamalar ekran kartını kullanmamalı: süreler
±%50 oynuyor.

## Yer istasyonu (Faz 6)

```powershell
.venv\Scripts\python scripts\istasyon.py <kayıt adı>                     # kayıt gerçek hızda, pencereyle (drone'suz)
.venv\Scripts\python scripts\istasyon.py <kayıt adı> --olc               # ölçüm: pencere yok; izleme günlüğü ve özet
.venv\Scripts\python scripts\istasyon.py <kayıt adı> --olc --hiz 4 --tekrar 10  # uzun oynatma (güvenilirlik)
.venv\Scripts\python scripts\istasyon.py --canli 192.168.43.1 --kaydet   # uçuş: canlı köprü; kayıt ve iki günlük
.venv\Scripts\python scripts\istasyon.py <kayıt adı> --ozet              # canlı uçuştan sonra kaydın özeti
```

Pencere: kameranın görüntüsü, üstten harita, emniyetin renkli şeridi, pilot öğütleri ve durum satırları
([ARAYUZ](docs/bilesenler/ARAYUZ.md)). Canlı hat ve ölçümleri [ISTASYON](docs/bilesenler/ISTASYON.md), emniyet
bekçisi [EMNIYET](docs/bilesenler/EMNIYET.md), uçuş testlerinin adımları [UCUS_PLANI](docs/UCUS_PLANI.md).
Köprü 3.0.0 gerekir (her satır imzalı; eski köprüyle bağlanmaz).

## Görselleştirme ve Gaussian splatting

Simülasyonda: `scripts\simulasyon.py --tarama --gorsel` (ya da `--kesif N --gorsel`); var olan bir koşu için
`--ciz KOŞU`, üç boyutlu (FUEL'in Rviz görüntüsü gibi) `--ciz3b KOŞU --sahne SAHNE`. Kendi kayıtlarımızda:
`scripts\istasyon.py <kayıt> --olc --gorsel` (çıktı depo dışında). Karelerden video: `scripts\video.py KLASÖR
ÇIKTI.mp4 --hiz 12`. Veri setinde haritalama süreci ve son harita ([GORSEL](docs/bilesenler/GORSEL.md)):

```powershell
.venv\Scripts\python scripts\veri_testi.py --zincir --gorsel --dizi long_office
.venv\Scripts\python scripts\splat.py ..\data\veri_testi\<an>\gorsel\<dizi>
```

Gaussian splatting'in gsplat'i kilit dosyasında; CUDA kodu bir kez derlenir: `.venv\Scripts\python
scripts\gsplat_derle.py` (~10 dk; Visual Studio 2019 Build Tools ve CUDA 12.4 ister, nedeni GORSEL'de, "Kurulum").

## Faz sunumu (PDF)

```powershell
.venv\Scripts\python scripts\pdf.py docs\sunum\FAZ0.html docs\raporlar\FAZ0.pdf
```

HTML sunumu Edge'in başsız yazdırmasıyla PDF'e çevirir; ek paket gerekmez ([karar 0010](docs/karar/0010-rapor-bicimi.md)).
