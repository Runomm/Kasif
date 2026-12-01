# Sözlük

Projede geçen terimler, basit anlatımla.

| Terim | Anlamı |
|---|---|
| 25010 | ISO/IEC 25010:2023. Yazılım kalitesini 9 özellikle tanımlayan uluslararası standart ([KALITE.md](KALITE.md)). |
| Alt harita | Haritanın bir yapboz parçası. Birkaç metrelik yolda çekilen karelerden yapılır ve bir anahtar kareye bağlıdır. |
| Anahtar kare | İşlenmeye değer kare: net çekilmiş ve yeni bir bakış açısı getiriyor. Her kare işlenmez. Video sıkıştırmadaki anahtar kare başka bir şeydir: bkz. I-kare. |
| Annex-B | H.264 videonun bayt düzeni: her birim `00 00 00 01` başlangıç koduyla başlar. Köprü videoyu bu düzende yollar. |
| ANS | Ataletsel navigasyon: ivme ve dönüş algılayıcılarından (IMU) konum ve yön bulmak. |
| Ara değerleme | İki ölçümün arasındaki bir anın değerini ikisinden hesaplamak. Örnek: gimbal 100. ms'de −30°, 200. ms'de −32° ise 150. ms'de −31°. |
| B-kare | Hem önceki hem sonraki kareye dayanan kare. Çözücü onu göstermek için sonrakini bekler, bu da gecikme demektir. Drone'un akışında B-kare yok. |
| Bekçi (watchdog) | Belli bir süre sinyal gelmezse sistemi güvenli duruma geçiren zamanlayıcı. Köprüde: 500 ms çubuk mesajı gelmezse drone havada durur. |
| bf16, FP16 | Yarım hassasiyetli sayılar. Bellek yarıya iner, ekran kartı daha hızlı hesaplar. |
| Birim testi | Bir parçayı tek başına, saniyeler içinde deneyen test. |
| ChArUco | Satranç tahtası ile ArUco işaretlerinin birleşimi: beyaz karelerde numaralı işaretler var. Satranç köşeleri kesin bulunur, işaretler her köşenin hangisi olduğunu söyler; tahtanın bir kısmı görünse de yeter. Kalibrasyonda ve kalkış tahtasında kullanılır. |
| CUDA | NVIDIA ekran kartında hesap yapmayı sağlayan yazılım katmanı. |
| DA3, Nested | Depth Anything 3 model ailesi. Nested (DA3NESTED-GIANT-LARGE-1.1) aynı anda birkaç kareden metre cinsinden derinlik ve kamera konumu çıkarır. |
| Döngü kapama | Daha önce geçilen bir yeri tanıyıp biriken kaymayı düzeltmek. |
| El sıkışma | Bağlantının başında iki tarafın birbirini tanıması. Kâşif'te köprü soru sorar, PC kanıtını yollar, köprü kendi kanıtıyla yanıt verir ([KOPRU](bilesenler/KOPRU.md)). |
| Entegrasyon testi | Gerçek parçaları birlikte, kısa gerçek verilerle deneyen test. |
| ESDF | Engel mesafesi haritası. Her küpte "en yakın engel X m uzakta" bilgisi bulunur; güvenlik küreleri buradan gelir. |
| Faz ilişkisi (phase correlation) | İki görüntü arasındaki kaymayı bulma yöntemi: görüntüler frekans uzayında karşılaştırılır. Hızlıdır ve pikselin altında doğruluk verir. Ölçüm aracı kameranın dönüşünü böyle izler. |
| FFmpeg, PyAV | FFmpeg, video kodlayıp çözen yaygın kütüphane; PyAV, onu Python'dan kullanmanın yolu. 2.0 videoyu PyAV ile çözer. |
| frame_num (drone'un fişi) | H.264'te her referans kareyle bir artan, I-karede sıfırlanan sayaç. Drone'da 16'da başa sarar. Kodlayıcı onu her karenin içine yazar; atlaması yolda kayıp kare demektir ([KORUMA](bilesenler/KORUMA.md)). |
| Gecikme telafisi | Verinin yaşını (çekildiği andan bu yana geçen süreyi) hesaba katıp drone'un şimdiki yerini tahmin etmek. Görüntüde duvar 1 m'de ama veri 200 ms eski ve drone 0,5 m/s'yle ilerliyorsa duvar şimdi 0,9 m'dedir. |
| Gerileme testi | Bir ölçü önceki sürüme göre kötüleşirse kırmızı yanan test. |
| GRNS | Görüntü tabanlı navigasyon. Kameradan konum bulmak; ileride uydu görüntüsüyle eşleştirme de buna girer. |
| H.264, kodek | H.264 bir video sıkıştırma yöntemi; kodek, videoyu sıkıştıran ya da açan yazılım. Drone'un canlı görüntüsü H.264. |
| Hata enjeksiyonu | Sisteme bilerek arıza vermek (kare kaybı, bağlantı kopması) ve davranışını denemek. |
| HMAC | Ortak bir gizli anahtarı ağdan hiç yollamadan kimlik kanıtlama yöntemi: biri rastgele bir soru sorar, öteki anahtarla imzalayıp yanıtlar. |
| Homografi | Bir düzlemi görüntüye taşıyan 3 × 3'lük dönüşüm. Örnek: düz bir tahtanın her noktasının görüntüde nereye düştüğü. |
| I-kare | Video sıkıştırmadaki anahtar kare: kendi başına çözülebilen kare. Aradaki kareler yalnız öncekinden farkı taşır; bir I-kare kaybolursa sonrakine kadar görüntü çözülemez. Drone'da her 29 karede bir gelir. |
| İç parametreler (K) | Kameranın odak uzaklığı ve merkez noktası, piksel. Kamera kalibrasyonuyla ölçülür ([KALIBRASYON](bilesenler/KALIBRASYON.md)). |
| İlişki katsayısı (r) | İki ölçünün birlikte ne kadar değiştiği: 1 tam aynı yönde, 0 ilişkisiz, −1 tam ters. |
| IMU | Drone'daki ivme, dönüş ve pusula algılayıcıları. |
| Kalite kapısı | Stil, biçim, tip denetimi ve testleri tek komutla çalıştıran araç (`scripts/kalite.py`). Biri kalırsa kapı kalır. |
| Kalkış tahtası | Üzerinde ChArUco deseni basılı tahta. Kameraya göre yeri santimetre düzeyinde ölçülebilir. |
| Kapsam (coverage) | Testlerin kodun ne kadarını çalıştırdığı. %100: her satır ve her dal en az bir kez denendi. |
| Kayan deklanşör (rolling shutter) | Kameranın satırları üstten alta sırayla okuması; okuma birkaç on ms sürer. Hızla kayan bir nesne bu yüzden eğri çıkar. |
| Kayıp kare koruması | Yolda bir kare kaybolunca, ona dayanan ve bozuk çözülecek kareleri sonraki I-kareye kadar haritadan uzak tutan kurallar ([KORUMA](bilesenler/KORUMA.md)). |
| Kayıt cihazı | Köprüden gelen her şeyi, alındığı anda diske yazan parça: telemetri, kareler, saat örnekleri ([KAYIT](bilesenler/KAYIT.md)). Uçağın kara kutusu gibi. |
| Kayma (drift) | Küçük konum hatalarının zamanla birikmesi. |
| Kaynak | Kareleri, zamanlarını ve o anki açıları veren parça. Canlı köprüden ya da kayıttan aynı biçimde okur ([KAYNAK](bilesenler/KAYNAK.md)). |
| Kilit dosyası | Kurulu her paketin kesin sürümünü listeleyen dosya (`requirements-lock.txt`). Aynı dosyayla her bilgisayarda aynı ortam kurulur. |
| Köprünün sıra numarası | Köprünün DJI'dan aldığı her kareye verdiği numara (video başlığında `seq`). Köprünün attığı kareler numarada boşluk bırakır; drone'un fişinden farkı, yalnız köprüdeki kaybı göstermesi ([KORUMA](bilesenler/KORUMA.md), kural 4). |
| Köşe izleme | Bir karedeki belirgin noktaları (köşeleri) sonraki karede bulmak (Lucas–Kanade yöntemi). Noktaların birlikte nasıl hareket ettiğinden görüntünün dönmesi bulunur; kamera aşağı bakarken gövde dönüşünü gimbalsiz ölçmek için ([FARK](bilesenler/FARK.md)). |
| Masa testi | Drone masadayken kameranın PC ekranındaki yanıp sönen işarete bakması. Ekranın değiştiği an bilinir; değişimin karede ne kadar sonra göründüğü, kameradan PC'ye gecikmedir ([MASA](bilesenler/MASA.md)). |
| Mercek bozulması | Merceğin düz çizgileri bükmesi, en çok görüntünün kenarlarında. Fıçı bozulmasında kenarlar içe kavislenir. Kalibrasyonla ölçülür, sonra düzeltilir. |
| NAL birimi | H.264 akışının parçası. Türleri: dilim (kare verisi), IDR (I-karenin dilimi), SPS ve PPS (çözücünün ayarları). |
| NDJSON | Her satırı ayrı bir JSON nesnesi olan metin. Köprünün 9000 kanalı ve kayıttaki `.jsonl` dosyaları bu biçimde. |
| ONNX, TensorRT | ONNX, modelin evrensel bir dosya biçimi. TensorRT, bu dosyayı belirli bir ekran kartı için önceden derleyip hızlandıran NVIDIA aracı. |
| P-kare | Yalnız önceki kareden farkı taşıyan kare. Önceki kare kaybolursa yanlış çözülür. |
| p95 | Ölçümlerin %95'inin altında kaldığı değer. Ortalamadan farklı olarak ara sıra gelen kötü durumları da gösterir. |
| Pencere | Nested'e birlikte verilen 3–6 anahtar kare. |
| Poz | Kameranın konumu ve baktığı yön, birlikte. |
| Poz grafiği | Anahtar kareleri düğüm, aralarındaki ölçümleri yay kabul eden ağ. Döngü kapamada bütün pozlar birlikte düzeltilir. |
| RTT | Gidiş-dönüş süresi: bir mesajın karşıya gidip yanıtının dönmesine kadar geçen süre. |
| Saat kayması, ppm | İki saatin farkının zamanla değişmesi. ppm milyonda bir demek: milyonda 220, saatte 0,8 s. |
| Sahte köprü | Bir kaydı telefondaki köprü gibi yayınlayan PC programı. Testlerde drone ve telefonun yerini tutar; bilerek bozulabilir ([SAHTE_KOPRU](bilesenler/SAHTE_KOPRU.md)). |
| Sanal çubuk | DJI'ın, kumandanın çubukları yerine programın hız komutu vermesini sağlayan modu (Virtual Stick). |
| Sanal ortam | Projenin kendi paket klasörü (`.venv`). Başka projelerin paketleriyle karışmaz. |
| Sessiz bozulma | Bir P-kare kaybolunca sonraki karelerin hatasız ve işaretsiz, ama yanlış çözülmesi. Sonraki I-kareye kadar sürer. |
| Seyrek blok | Haritada yalnız görülen yerler için açılan küp grupları. Boş geniş alanlar bellek harcamaz. |
| Sistem testi | Bütün sistemi uçtan uca deneyen test: kayıtlarla, canlı köprüyle, gerçek uçuşla. |
| Sorgu-yanıt (challenge-response) | Parola yollamadan kimlik kanıtlama: biri her seferinde yeni bir soru sorar, öteki ortak anahtarla hesapladığı yanıtı yollar. Kaydedilen eski bir yanıt yeni soruya uymaz. Kâşif'te yanıt HMAC ile hesaplanır. |
| Sözleşme, sözleşme testi | Sözleşme: iki programın konuşurken uyduğu kurallar (mesaj biçimi, alanlar, birimler). Sözleşme testi: iki tarafın aynı kurallara uyduğunu denetleyen test. |
| Titreşim (jitter) | Art arda gelen mesajların arasındaki sürenin düzensizliği. |
| ToF | Drone'un altında, tam aşağıdaki ilk yüzeye (zemin ya da eşyanın üstü) uzaklığı ölçen algılayıcı; menzili ~8 m, kaymaz. Ölçüm referansıdır; gerektiğinde harita girdisi olur, asıl işi ölçek düzeltmesi (sahibinin kararı, 2026-12-01). |
| TSDF | Her küpün "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı" bilgisini tuttuğu harita. Birçok bakışın ortalaması gürültüyü süzer. |
| Video–telemetri farkı | Bir karenin, aynı anın telemetrisinden ne kadar geç damgalandığı. Görüntü daha uzun yoldan geldiği için köprü 2.0.0 kayıtlarında 95–190 ms ve seansa göre değişiyordu; köprü 2.0.1 değerlerin geldiği anı yolladığından beri (K1) ~180–188 ms, seanstan bağımsız. Kaynak farkı uçarken, kamera her döndüğünde öğrenir; her kalkışta yeniden, uçarken en geç 60 s'de bir ([FARK](bilesenler/FARK.md)). Karenin yaşı değildir: telemetrinin kendi gecikmesi de eklenmeli ([MASA](bilesenler/MASA.md)). |
| Vektör çizim | Şekillerin piksel olarak değil, köşe koordinatlarıyla saklanması ("buradan buraya siyah dikdörtgen"). Ekran ya da yazıcı onu kendi çözünürlüğünde çizer; büyütünce bulanıklaşmaz. Karşıtı resim (piksel ızgarası), ölçeklenince yeniden örneklenir. Kalibrasyon tahtası PDF'te vektördür. |
| VO | Görsel odometri: art arda gelen karelerden kameranın ne kadar kaydığını bulmak. 2.0'da hızlı yardımcı olacak, ana konum kaynağı değil. |
| VRAM | Ekran kartının belleği (bu bilgisayarda 8 GB). |
| Voksel | Haritanın küpü; 3B piksel. |
| Yarış durumu (race condition) | İki iş parçacığı aynı veriye aynı anda dokununca sonucun hangisinin önce davrandığına bağlı olması. Köprüde bir örneği var (bulgu K7). |
| Yeniden izdüşüm hatası | Bilinen bir noktanın (ör. tahta köşesi) kamera modeliyle hesaplanan görüntü yeri ile görüntüde bulunan yeri arasındaki fark, piksel. Kalibrasyonun ne kadar tuttuğunu söyler. |
| YRNS | Yer referanslı navigasyon. Yerdeki bilinen bir işarete göre konum bulmak (ör. kalkış tahtası). |
