# 0013. Haritanın kütüphanesi: Open3D, işlemcide

- **Durum:** kabul, 2026-12-08 (sahibinin izni: "indirme gerektiren her şeyi yapabiliriz"; o güne dek indirme yasağı
  yüzünden haritanın PyTorch'la elle yazılması planlanıyordu)
- **Bağlam:** Karar 0005 seyrek bloklu TSDF istiyor (4a tek parça, 4b boş ve bilinmeyen, 4c ESDF, 5a–5b alt haritalar).
  Seçenekler:
  - **Kendi TSDF'imiz (PyTorch):** indirmesiz, ekran kartında, her ayrıntı elimizde. ~200 satır kod ve testleri; ağ
    çıkarma, en yakın nokta araması ve görüntüleyici de yazılmalı. Ekran kartını Nested'le paylaşır.
  - **Open3D'nin VoxelBlockGrid'i:** seyrek bloklu TSDF (blokları sözlükle açar), işlemcide; ağ çıkarma (marching
    cubes), en yakın nokta (KD-ağacı), PLY, pencereli görüntüleyici hazır. MIT lisansı (ticari kullanıma açık).
  - **nvblox, voxblox:** Linux ya da ROS istiyor; bu makinede olduğu gibi çalışmaz.
- **Karar:**
  - Harita Open3D 0.20.0'la, işlemcide kurulur (`kasif.mapping`): küpte TSDF, ağırlık ve renk tutulur.
  - Haritanın doğruluk ölçüsü (en yakın nokta uzaklıkları) ve sahibinin göz denetimi (pencerede döndürülebilen harita)
    de Open3D'yle.
  - Kurulum: Open3D `--no-deps` ile; yalnız içe aktarılırken gereken paketler eklenir (aşağıda). Kilit dosyasında
    listeli.
- **Sonuçlar:**
  - (+) Hazır ve sınanmış; kare başına ~2 ms (504 × 280 derinlik, 4 cm küp; 4b'nin boşluğuyla ~50 ms). Ekran kartı
    Nested'e kalır.
  - (+) Değerlendirme, görüntüleyici ve dosya biçimi için ayrı kod yok.
  - (−) Bağımlılık: Open3D 77,5 MB. İçe aktarılırken kullanmadığımız iki web paketini (plotly, dash) zorunlu istiyor
    (`open3d/visualization/__init__.py`); onlarla 24 paket, ~25 MB. Jupyter paketleri (ipywidgets ve ötekiler, ~10 MB)
    kurulmadı. Taklit paket yok (karar 0009'un kuralı).
  - (−) Open3D'nin tip dosyaları numpy dizilerini kabul etmiyor (çalışırken kabul ediyor): mypy Open3D'yi "Any" sayar
    (`pyproject.toml`).
  - (−) Open3D'nin tuhaflıkları, kodda karşılandı: ağ çıkarmada eşik "aşan" kuralıyla çalışır (en az n karenin gördüğü
    küp için n − 0,5 verilir); boş haritadan ağ ve hiç bloğa dokunmayan kare hata verir; renk özelliği olmadan nokta
    bulutu çıkarma hata verir (ağın köşeleri kullanılır).
  - (−) Open3D blokları yalnız yüzeyin yakınında açar. 4b'de (boş ve bilinmeyen) ışın boyunca blok açan kod eklendi
    (`mapping._ray_points`); kare başına süre ~50 ms'ye çıktı.
  - (−) PyPI'daki Windows paketi ekran kartısız; ekran kartlısı GitHub'da ön sürüm olarak var (gerekirse).
  - Ortam testi DA3'ün model kodunun Open3D'yi çekmediğini artık ayrı bir süreçte denetler: harita testleri Open3D'yi
    testlerin sürecine zaten yüklüyor.
