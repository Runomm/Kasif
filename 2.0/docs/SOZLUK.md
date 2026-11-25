# Sözlük

Projede geçen terimler, basit anlatımla.

| Terim | Anlamı |
|---|---|
| 25010 | ISO/IEC 25010:2023. Yazılım kalitesini 9 özellikle tanımlayan uluslararası standart ([KALITE.md](KALITE.md)). |
| Alt harita | Haritanın bir yapboz parçası. Birkaç metrelik yolda çekilen karelerden yapılır ve bir anahtar kareye bağlıdır. |
| Anahtar kare | İşlenmeye değer kare: net çekilmiş ve yeni bir bakış açısı getiriyor. Her kare işlenmez. |
| ANS | Ataletsel navigasyon: ivme ve dönüş algılayıcılarından (IMU) konum ve yön bulmak. |
| bf16, FP16 | Yarım hassasiyetli sayılar. Bellek yarıya iner, ekran kartı daha hızlı hesaplar. |
| Birim testi | Bir parçayı tek başına, saniyeler içinde deneyen test. |
| CUDA | NVIDIA ekran kartında hesap yapmayı sağlayan yazılım katmanı. |
| DA3, Nested | Depth Anything 3 model ailesi. Nested (DA3NESTED-GIANT-LARGE-1.1) aynı anda birkaç kareden metre cinsinden derinlik ve kamera konumu çıkarır. |
| Döngü kapama | Daha önce geçilen bir yeri tanıyıp biriken kaymayı düzeltmek. |
| Entegrasyon testi | Gerçek parçaları birlikte, kısa gerçek verilerle deneyen test. |
| ESDF | Engel mesafesi haritası. Her küpte "en yakın engel X m uzakta" bilgisi bulunur; güvenlik küreleri buradan gelir. |
| Gerileme testi | Bir ölçü önceki sürüme göre kötüleşirse kırmızı yanan test. |
| GRNS | Görüntü tabanlı navigasyon. Kameradan konum bulmak; ileride uydu görüntüsüyle eşleştirme de buna girer. |
| Hata enjeksiyonu | Sisteme bilerek arıza vermek (kare kaybı, bağlantı kopması) ve davranışını denemek. |
| İç parametreler (K) | Kameranın odak uzaklığı ve merkez noktası. Kamera kalibrasyonuyla ölçülür. |
| IMU | Drone'daki ivme, dönüş ve pusula algılayıcıları. |
| Kalite kapısı | Stil, biçim, tip denetimi ve testleri tek komutla çalıştıran araç (`scripts/kalite.py`). Biri kalırsa kapı kalır. |
| Kalkış tahtası | Üzerinde ChArUco deseni basılı tahta. Kameraya göre yeri santimetre düzeyinde ölçülebilir. |
| Kapsam (coverage) | Testlerin kodun ne kadarını çalıştırdığı. %100: her satır ve her dal en az bir kez denendi. |
| Kayma (drift) | Küçük konum hatalarının zamanla birikmesi. |
| Kilit dosyası | Kurulu her paketin kesin sürümünü listeleyen dosya (`requirements-lock.txt`). Aynı dosyayla her bilgisayarda aynı ortam kurulur. |
| ONNX, TensorRT | ONNX, modelin evrensel bir dosya biçimi. TensorRT, bu dosyayı belirli bir ekran kartı için önceden derleyip hızlandıran NVIDIA aracı. |
| Pencere | Nested'e birlikte verilen 3–6 anahtar kare. |
| Poz | Kameranın konumu ve baktığı yön, birlikte. |
| Poz grafiği | Anahtar kareleri düğüm, aralarındaki ölçümleri yay kabul eden ağ. Döngü kapamada bütün pozlar birlikte düzeltilir. |
| Sanal ortam | Projenin kendi paket klasörü (`.venv`). Başka projelerin paketleriyle karışmaz. |
| Seyrek blok | Haritada yalnız görülen yerler için açılan küp grupları. Boş geniş alanlar bellek harcamaz. |
| Sistem testi | Bütün sistemi uçtan uca deneyen test: kayıtlarla, canlı köprüyle, gerçek uçuşla. |
| ToF | Drone'un altındaki, yere uzaklığı ölçen algılayıcı. 2.0'da yalnız ölçüm referansıdır. |
| TSDF | Her küpün "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı" bilgisini tuttuğu harita. Birçok bakışın ortalaması gürültüyü süzer. |
| VO | Görsel odometri: art arda gelen karelerden kameranın ne kadar kaydığını bulmak. 2.0'da hızlı yardımcı olacak, ana konum kaynağı değil. |
| VRAM | Ekran kartının belleği (bu bilgisayarda 8 GB). |
| Voksel | Haritanın küpü; 3B piksel. |
| YRNS | Yer referanslı navigasyon. Yerdeki bilinen bir işarete göre konum bulmak (ör. kalkış tahtası). |
