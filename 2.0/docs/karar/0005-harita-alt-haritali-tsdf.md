# 0005. Harita: alt haritalı TSDF + ESDF

- **Durum:** kabul, 2026-11-25
- **Bağlam:** Otonom sistem tek ve işlevsel bir haritaya ihtiyaç duyuyor; göze güzel görünen ikinci bir harita
  istenmiyor. Kalkış tahtası olmadan kaymayı yalnız döngü kapama düzeltir, bu yüzden haritanın döngü kapamayla
  uyumlu olması şart. Karşılaştırılan yöntemler: ham nokta bulutu, yoğun voksel, seyrek bloklu voksel, octree
  (OctoMap), TSDF, ESDF, 2,5B yükseklik haritası, surfel, mesh, Gaussian/NeRF.
- **Karar:**
  - Harita alt haritalardan oluşur; her alt harita, seyrek bloklu bir TSDF'dir.
  - Işının geçtiği yer "boş", hiç görülmeyen yer "bilinmiyor" diye tutulur.
  - Döngü kapama alt haritaları kaydırır.
  - Uçuş için drone'un çevresinden engel mesafesi (ESDF) çıkarılır.
  - Benzer yaklaşım: Voxgraph (ETH Zürich, 2020).
  - Sıra: 4a tek parça TSDF → 4b boş ve bilinmeyen → 4c ESDF ve güvenlik sorgusu → 5a alt haritalar → 5b kaydırma.
    Her adım kendi raporuyla.
- **Ek (2026-12-19; sahibi payın %20'sini onayladı):** uçuşun soruları (durum, engel uzaklığı) aynı karelerden kurulan düz bir
  doluluk haritasından yanıtlanır ([DOLULUK](../bilesenler/DOLULUK.md)). Karelerin oyları geri alınıp yeniden verilebildiği
  için döngü kapamayla uyumlu. TSDF alt haritaları yüzey (ağ) için duruyor. Neden: TSDF'ten sorgu her karede 0,8–2 s.
- **Sonuçlar:**
  - (+) TSDF, Nested'in derinlik gürültüsünü birçok bakışın ortalamasıyla süzer.
  - (+) Seyrek bloklar, OctoMap'in bellek kazancını verir.
  - (+) Alt haritalar döngü kapamayı ucuzlatır.
  - (−) Yapımı düz doluluk haritasından zor. TSDF beklentiyi karşılamazsa geri dönüş yolu düz doluluk haritasıdır.
  - OctoMap neden seçilmedi: octree döngü kapamada kaydırılamaz, baştan kurulması gerekir.
