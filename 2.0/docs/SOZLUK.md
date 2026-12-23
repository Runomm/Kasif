# Sözlük

Projede geçen terimler, basit anlatımla.

| Terim | Anlamı |
|---|---|
| 25010 | ISO/IEC 25010:2023. Yazılım kalitesini 9 özellikle tanımlayan uluslararası standart ([KALITE.md](KALITE.md)). |
| 360 kipi | Otopilotun keşif kiplerinden biri: her durakta tam tarama (8 yön × 3 bakış, yılan düzeninde), sonra kazanç ÷ süre en iyi sonraki durak ([OTOPILOT](bilesenler/OTOPILOT.md), [PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Alt harita | Haritanın bir yapboz parçası (Faz 5a): birkaç anahtar karenin gördüğü yerin TSDF'i ve dünyada bir taban pozu. Döngü kapanınca parçalar yalnız kaydırılır, içleri bozulmaz ([ALT_HARITA](bilesenler/ALT_HARITA.md)). |
| Anahtar kare | İşlenmeye değer kare: net çekilmiş ve yeni bir bakış açısı getiriyor. Her kare işlenmez. Video sıkıştırmadaki anahtar kare başka bir şeydir: bkz. I-kare. |
| Annex-B | H.264 videonun bayt düzeni: her birim `00 00 00 01` başlangıç koduyla başlar. Köprü videoyu bu düzende yollar. |
| ANS | Ataletsel navigasyon: ivme ve dönüş algılayıcılarından (IMU) konum ve yön bulmak. |
| Ara değerleme | İki ölçümün arasındaki bir anın değerini ikisinden hesaplamak. Örnek: gimbal 100. ms'de −30°, 200. ms'de −32° ise 150. ms'de −31°. |
| ATE | Yolun konum hatası (absolute trajectory error): kestirilen yol gerçeğine en iyi oturtulunca kalan konum farklarının karelerinin ortalamasının kökü. Faz 3'ün taban çizgisinin ölçüsü ([ZINCIR](bilesenler/ZINCIR.md)). |
| Bakış sıçraması | Ardışık iki anahtar kare arasında kameranın baktığı yönün büyük farkı (gimbalden bilinir). Pencerede iki ölçüsü var: adım (ardışık iki kare arası en büyük açı) ve kapsam (en uzak iki kare arası açı). Uçuşta çöküşlerin hepsi adım 25°'yi ve kapsam 45°'yi birlikte aşınca çıktı ([KALITE_TESTI](bilesenler/KALITE_TESTI.md), "Bakış sıçramasına karşı önlem"). Sıçrama kuralı (karar 0011): canlı pencerenin çapaları son 3 anahtar kareden, yeni kareye ve birbirine 45°'den yakın olanlardan seçilir; yoksa pencere 2 kareyle kurulur ya da yeni kare yeni bir parça başlatır. |
| Boş, dolu, bilinmeyen (harita) | Haritadaki küpün üç durumu (Faz 4b): kameranın ışını içinden geçtiyse boş, yüzeyin dibinde ya da arkasındaysa dolu, hiç görülmediyse bilinmiyor. Uçuş için bilinmeyen boş sayılmaz. |
| B-kare | Hem önceki hem sonraki kareye dayanan kare. Çözücü onu göstermek için sonrakini bekler, bu da gecikme demektir. Drone'un akışında B-kare yok. |
| Bekçi (watchdog) | Belli bir süre sinyal gelmezse sistemi güvenli duruma geçiren zamanlayıcı. Köprüde: 500 ms çubuk mesajı gelmezse drone havada durur. |
| bf16, FP16 | Yarım hassasiyetli sayılar. Bellek yarıya iner, ekran kartı daha hızlı hesaplar. Nested'in ana gövdesi bf16 çalışır; kalite testinde doğruluğu fp32'yle aynı çıktı. |
| Birim testi | Bir parçayı tek başına, saniyeler içinde deneyen test. |
| Birini çıkar | Bir denetim tutmayınca suçlu kareyi bulmak: kareler sırayla dışarıda bırakılıp pencere yeniden ölçülür. Hangisi çıkınca her şey tutuyorsa suçlu odur (karar 0011; [ZINCIR](bilesenler/ZINCIR.md)). |
| ChArUco | Satranç tahtası ile ArUco işaretlerinin birleşimi: beyaz karelerde numaralı işaretler var. Satranç köşeleri kesin bulunur, işaretler her köşenin hangisi olduğunu söyler; tahtanın bir kısmı görünse de yeter. Kalibrasyonda ve kalkış tahtasında kullanılır. |
| CUDA | NVIDIA ekran kartında hesap yapmayı sağlayan yazılım katmanı. |
| Brave kipi | Otopilotun "uzağa" kipi (sahibinin isteği, 2026-12-20): önce çevresine bakar, sonra hep başlangıçtan en uzağa götüren açıklığa ya da hiç girmediği yere gider; eksikleri tamamlamaz, ~1 m'lik geçitten geçer ([OTOPILOT](bilesenler/OTOPILOT.md), [PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Curious kipi | Otopilotun FUEL'in katmanlarıyla keşif kipi: durakta tam tarama yerine yalnız hedef sınır kümesine bakılır; sıra bütün kümeleri dolaşan global turdan, ilk birkaç bakış yerel inceltmeden ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Çapa (kare) | Canlı katmanın penceresinde yeni karenin yanına konan, yeri haritada zaten bilinen önceki anahtar kareler. Yeni kare onlara göre yerleşir; çapalar birbirini tutmazsa pencere şüphelidir ([KALITE_TESTI](bilesenler/KALITE_TESTI.md), "Canlı katman düzeni"). |
| Çekim penceresi | PC'de, köprüye bağlı küçük bir pencere: gimbal düğmeleri, kaydı başlat ve bitir, canlı önizleme ve tahta denetimi (`scripts\cekim.py`, [CEKIM](bilesenler/CEKIM.md)). Drone elde ya da masadayken yapılan çekimler için: kalibrasyon, kalkış tahtası denemeleri. |
| Çekül denemesi | Kalibrasyonu tahtadan bağımsız sınamak: gerçekte düz olan kenarlar (kapı, ekran çerçevesi) düzeltilmiş görüntüde düz görünmeli. Hangi bozulma gücünün onları en düz yaptığına bakılır. 2 Aralık kalibrasyonundaki bükük tahta böyle yakalandı ([KALIBRASYON](bilesenler/KALIBRASYON.md)). |
| DA3, Nested | Depth Anything 3 model ailesi. Nested (DA3NESTED-GIANT-LARGE-1.1) aynı anda birkaç kareden metre cinsinden derinlik ve kamera konumu çıkarır. |
| Dayanak kare | Nested'in bir pencereyi kurarken başa aldığı, öteki kareleri ona göre yerleştirdiği kare. Nested kendisi seçer (`saddle_balanced`). Büyük bakış sıçramalı pencerede yanlış dayanak pencereyi çökertebiliyor ([KALITE_TESTI](bilesenler/KALITE_TESTI.md), "Kötü kareye dayanıklılık"). |
| Derinlik tutarlılığı | Döngü doğrulamasının denetimi: iki karenin derinliği birbirine izdüşürülür; derinliği %10 içinde tutan piksellerin payı iki yönde de %40'ı geçmeli (Map2SLAM). Düz bir duvara paralel kaymayı yakalayamaz. |
| Doğruluk (harita) | Haritanın noktalarının gerçek yüzeye ortalama uzaklığı. Yanlış ya da çift duvar bunu büyütür. Kesinlik: 5 cm'den yakın noktaların payı. Karşıtı tamlık ([HARITA](bilesenler/HARITA.md)). |
| Doluluk haritası | Uçuşun baktığı harita: 8 cm'lik kutular, her kutuda "yüzey gördüm" ve "ışık geçti" oyları. Payına göre dolu, boş ya da bilinmiyor ([DOLULUK](bilesenler/DOLULUK.md)). |
| Döngü kapama | Daha önce geçilen bir yeri tanıyıp biriken kaymayı düzeltmek: parmak iziyle aday, Nested'le doğrulama, poz grafiğiyle düzeltme ([DONGU](bilesenler/DONGU.md)). |
| DUR (Boşluk) | Klavyenin freni: otopilot ve klavye o an bırakır, çubuk sıfırlanır, drone havada durur, kumanda yönetir. Kumandadaki karşılığı Duraklat düğmesi ([ELLE_UCUS](bilesenler/ELLE_UCUS.md)). |
| Duvar kalınlığı | Kalite testinin bir ölçüsü: bir penceredeki kareler aynı yüzeyi ne kadar ayrı yere koyuyor. Haritada bu ayrılık duvarı kalınlaştırır; gerçek değer gerekmez ([KALITE_TESTI](bilesenler/KALITE_TESTI.md)). Pencerenin kapsadığı açıyla kendiliğinden büyüdüğü için farklı pencere boylarını karşılaştırmaz. |
| Eğim çapası | Poz grafiğinde her anahtar karenin yatay eksenler çevresindeki dönüşünü gimbale (yerçekimine göre dengeli) bağlayan yay; zeminin eğimine ve dalgasına karşı. Öneri (Faz 5). |
| Ekran kartı süreci | Nested'in çalıştığı ayrı program parçası (süreç). Çökerse ya da takılırsa ana süreç ayakta kalır ve onu yeniden başlatır ([MOTOR](bilesenler/MOTOR.md)). |
| El sıkışma | Bağlantının başında iki tarafın birbirini tanıması. Kâşif'te köprü soru sorar, PC kanıtını yollar, köprü kendi kanıtıyla yanıt verir ([KOPRU](bilesenler/KOPRU.md)). |
| Emniyet bekçisi | Yer istasyonunda emniyet denetçisini saniyede 10 kez, arayüzden bağımsız çalıştıran iş parçacığı (Faz 6). Düzeyi gösterir: tamam, uyarı, yavaşla, dur; otonom uçuşta köprüye dur komutu yollar ([EMNIYET](bilesenler/EMNIYET.md)). Köprünün bekçisinden (watchdog) ayrı. |
| Entegrasyon testi | Gerçek parçaları birlikte, kısa gerçek verilerle deneyen test. |
| ESDF | Engel mesafesi haritası. Her küpte "en yakın engel X m uzakta" bilgisi bulunur; güvenlik küreleri buradan gelir. |
| ETH3D SLAM | ETH Zürich'in veri seti: elde tutulan bir kamerayla çekilmiş 61 eğitim dizisi; konum hareket yakalamayla ölçülmüş. Zor durumlar için diziler içeriyor: sallantı, ışık değişimi, karanlık, tekrar eden doku, kameranın kaybolup yeniden bulunması. TUM RGB-D ile aynı dosya biçimini kullanır ([VERI_TESTI](bilesenler/VERI_TESTI.md)). |
| EuRoC MAV | ETH Zürich'in drone veri seti: gerçek bir drone'un iki Vicon odasında ve bir makine salonunda uçuşu; kamera, IMU ve Vicon'la mm doğruluğunda gerçek konum ([VERI_TESTI](bilesenler/VERI_TESTI.md)). |
| Faz ilişkisi (phase correlation) | İki görüntü arasındaki kaymayı bulma yöntemi: görüntüler frekans uzayında karşılaştırılır. Hızlıdır ve pikselin altında doğruluk verir. Ölçüm aracı kameranın dönüşünü böyle izler. |
| FFmpeg, PyAV | FFmpeg, video kodlayıp çözen yaygın kütüphane; PyAV, onu Python'dan kullanmanın yolu. 2.0 videoyu PyAV ile çözer. |
| frame_num (drone'un fişi) | H.264'te her referans kareyle bir artan, I-karede sıfırlanan sayaç. Drone'da 16'da başa sarar. Kodlayıcı onu her karenin içine yazar; atlaması yolda kayıp kare demektir ([KORUMA](bilesenler/KORUMA.md)). |
| Gauss-Newton | Çok değişkenli en küçük kareler çözümü: hata, değişkenlerin küçük bir adımına göre doğrusallaştırılır, en iyi adım bulunur, tekrarlanır. Levenberg-Marquardt sönümlemesi adım hatayı artırırsa adımı kısaltır. Poz grafiği böyle çözülür. |
| Gaussian splatting | Sahneyi binlerce yarı saydam, renkli, yumuşak kenarlı 3B lekeyle (Gauss) gösterme: bir kameradan bakınca lekeler yakından uzağa üst üste boyanır; lekeler gerçek karelere benzesin diye öğrenilir. Veri setlerinde son haritanın sunumu için, canlıda değil ([GORSEL](bilesenler/GORSEL.md)). |
| Gecikme telafisi | Verinin yaşını (çekildiği andan bu yana geçen süreyi) hesaba katıp drone'un şimdiki yerini tahmin etmek. Görüntüde duvar 1 m'de ama veri 200 ms eski ve drone 0,5 m/s'yle ilerliyorsa duvar şimdi 0,9 m'dedir. |
| Gerçek yüzey | Haritayı ölçmek için gerçek derinlikle (Kinect, lazer taraması, sentetik derinlik) ve gerçek yerlerle kurulan harita. Yalnız kameraların gördüğü yeri içerir. |
| Gerileme testi | Bir ölçü önceki sürüme göre kötüleşirse kırmızı yanan test. |
| Global tur | Curious kipinde bütün sınır kümelerini en ucuz sırayla dolaşan tur (bedel: yol süresi + dönüş süresi); FUEL'in en üst katmanı ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| GNC-TLS | Aykırı ölçüme dayanıklı iyileştirme: zincirle çelişen bir döngü kısıtının ağırlığı kademeli olarak sıfıra iner, yani yanlış döngü haritayı bozamaz. Map2SLAM'in döngü seçimi böyle ([inceleme](inceleme/LINGBOT_MAP2SLAM.md)). |
| GPS'siz kalkış izni | GPS zayıfken DJI kalkışı kilitler. İstasyonda U tuşu, pilotun onayıyla bu kilidi açar (DJI Fly'daki "Unlock"); drone yerini yalnız aşağı bakan kamerasıyla tutar ([ELLE_UCUS](bilesenler/ELLE_UCUS.md)). |
| GRNS | Görüntü tabanlı navigasyon. Kameradan konum bulmak; ileride uydu görüntüsüyle eşleştirme de buna girer. |
| Güvenlik sorgusu | "Bu nokta boş ve en yakın engel en az r uzakta mı?" sorusu (`Map.safe`, Faz 4c). r drone'un merkezinden ölçülür: drone'un kendi yarıçapı (Mini 3'te pervaneleriyle ~20 cm) artı en az 30 cm pay (ölçüme göre), yani ~50 cm. |
| Hız denetimi | Zincirin denetimi (karar 0011, Faz 6): DJI'ın konum kaynağı güvenilirken Nested'in iki kare arasında bulduğu yatay yol, DJI'ın hızının tümlevinin 1,5 katı + 0,3 m'yi aşamaz; aşarsa sıçramadır ([ZINCIR](bilesenler/ZINCIR.md)). |
| Hotspot | Telefonun kendi Wi-Fi ağını yayması. Uçarken dizüstü bu ağa bağlanır; istasyon telefonun adresini ağın kapısından bulur ([KOPRU](bilesenler/KOPRU.md), "Bağlantı yolları"). |
| Hiç girilmemiş yer | Drone'un ulaşabildiği ama yalnız dışarıdan gördüğü yer (dar bir geçidin ardı). Brave kipi orayı da hedef sayar: uzaktan görmek, içine girmek değildir ([PLANLAYICI](bilesenler/PLANLAYICI.md), 9). |
| Huber | Gürbüz hata işlevi: küçük hata karesiyle, büyük hata doğrusal sayılır. Tek bir aykırı ölçüm (eşyanın üstüne düşen ToF) çözümü çekemez. |
| H.264, kodek | H.264 bir video sıkıştırma yöntemi; kodek, videoyu sıkıştıran ya da açan yazılım. Drone'un canlı görüntüsü H.264. |
| Hata enjeksiyonu | Sisteme bilerek arıza vermek (kare kaybı, bağlantı kopması) ve davranışını denemek. |
| HMAC | Ortak bir gizli anahtarı ağdan hiç yollamadan kimlik kanıtlama yöntemi: biri rastgele bir soru sorar, öteki anahtarla imzalayıp yanıtlar. |
| Homografi | Bir düzlemi görüntüye taşıyan 3 × 3'lük dönüşüm. Örnek: düz bir tahtanın her noktasının görüntüde nereye düştüğü. |
| ICL-NUIM | Imperial College'ın bilgisayarla çizilmiş oturma odası veri seti: kusursuz derinlik, gerçek yol ve odanın yüzey modeli. Haritanın doğruluğu için (2026-12-08'de indi). |
| ICP | Adım adım en yakın nokta (Iterative Closest Point): iki nokta bulutunu üst üste oturtur. Her nokta öbür buluttaki en yakın noktayla eşlenir, eşleri en iyi çakıştıran kaydırma ve dönme bulunur, yinelenir. Benzetme: iki aydınger kâğıdındaki aynı çizimi kaydırıp döndürerek çakıştırmak. 31 Ekim'in iki yarısı böyle çakıştırıldı (göz denetimi, 2026-12-09). |
| I-kare | Video sıkıştırmadaki anahtar kare: kendi başına çözülebilen kare. Aradaki kareler yalnız öncekinden farkı taşır; bir I-kare kaybolursa sonrakine kadar görüntü çözülemez. Drone'da her 29 karede bir gelir. |
| İç parametreler (K) | Kameranın odak uzaklığı ve merkez noktası, piksel. Kamera kalibrasyonuyla ölçülür ([KALIBRASYON](bilesenler/KALIBRASYON.md)). |
| İdeal algı | Simülasyonda Nested'in yerine sahnenin gerçek derinliğini ve konumunu veren motor: otopilotun ve planlayıcının mantığı derinliğin hatası karışmadan sınanır ([SIMULASYON](bilesenler/SIMULASYON.md)). |
| İki kuzey | DJI gövdenin yönünü uçuş denetleyicisinin pusulasına, kameranınkini gimbalin kendi başlangıcına göre verir; aradaki açı uçuştan uçuşa rastgele. Harita kameranın kuzeyini kullanır ([ILETISIM](bilesenler/ILETISIM.md)). |
| İkiz (bulanık karenin ikizi) | Bulanık bir karenin penceresinde, aynı yere (20°'den yakın) bakan başka bir kare. Kalite testinde ikiz tek başına güvence çıkmadı ([KALITE_TESTI](bilesenler/KALITE_TESTI.md)). |
| İlişki katsayısı (r) | İki ölçünün birlikte ne kadar değiştiği: 1 tam aynı yönde, 0 ilişkisiz, −1 tam ters. |
| İmzalı satır | Köprü ile yer istasyonu arasındaki her mesajın sonuna eklenen kısa bir mühür (sözleşme 3): oturum anahtarıyla, sıra numarası ve yönle birlikte hesaplanır. Değiştirilen, yeniden oynatılan ya da ters yönden gelen satır reddedilir ([KOPRU](bilesenler/KOPRU.md)). |
| IMU | Drone'daki ivme, dönüş ve pusula algılayıcıları. |
| Işın izleme | Görüntüyü her piksel için kameradan bir ışın atarak çizmek: ışının çarptığı yüzeyin rengi pikselin rengi, ışının boyu derinliği olur. Simülasyonun çizicisi ([SIMULASYON](bilesenler/SIMULASYON.md)). |
| Işın kolu | Nested'in göreli dalının başlığında, ışından poz bulmak için hesaplanan ikinci kol. Biz pozu kamera kod çözücüsünden aldığımız için kullanılmıyor; Faz 6'da hesaplanmaz oldu: başlık 2,3 kat hızlandı, derinlik bit bit aynı ([MOTOR](bilesenler/MOTOR.md)). |
| Kalite kapısı | Stil, biçim, tip denetimi ve testleri tek komutla çalıştıran araç (`scripts/kalite.py`). Biri kalırsa kapı kalır. |
| Kalite testi | Faz 2'nin ölçümü: pencere boyu, sayı duyarlığı, adım boyu, kare seçici ve kamera bilgisi Nested'in doğruluğunu nasıl değiştiriyor ([KALITE_TESTI](bilesenler/KALITE_TESTI.md)). Kalite kapısından ayrı. |
| Kalkış tahtası | Üzerinde ChArUco deseni basılı tahta. Kameraya göre yeri santimetre düzeyinde ölçülebilir. |
| Kapsam (coverage) | Testlerin kodun ne kadarını çalıştırdığı. %100: her satır ve her dal en az bir kez denendi. |
| Karar günlüğü | Emniyet bekçisinin kararlarının kaydı (`emniyet.jsonl`): karar ya da bulgular değiştikçe bir satır. Uçuştan sonra emniyetin ne zaman ne dediği bundan okunur ([EMNIYET](bilesenler/EMNIYET.md)). |
| Kare seçici | Kaynağın saniyede 30 karesinden Nested'e gidecek anahtar kareleri seçen parça. Bakış 15° dönünce ya da drone yer değiştirince, 30°/s'den yavaş dönerken çekilmiş en net kareyi alır ([SECICI](bilesenler/SECICI.md)). |
| Kayan deklanşör (rolling shutter) | Kameranın satırları üstten alta sırayla okuması; okuma birkaç on ms sürer. Hızla kayan bir nesne bu yüzden eğri çıkar. |
| Kayıp kare koruması | Yolda bir kare kaybolunca, ona dayanan ve bozuk çözülecek kareleri sonraki I-kareye kadar haritadan uzak tutan kurallar ([KORUMA](bilesenler/KORUMA.md)). |
| Kayıttan harita | Bir uçuş kaydının canlıdaki sırayla kare seçiciden, zincirden ve haritadan geçirilmesi (`scripts/harita.py`). Sonucunu sahibi gözle denetler: odanın ortasında duvar var mı, boşluk kalmış mı. |
| Kayıt cihazı | Köprüden gelen her şeyi, alındığı anda diske yazan parça: telemetri, kareler, saat örnekleri ([KAYIT](bilesenler/KAYIT.md)). Uçağın kara kutusu gibi. |
| Kayma (drift) | Küçük konum hatalarının zamanla birikmesi. |
| Kayma sınırı | Döngü doğrulamasının denetimi: döngünün istediği düzeltme, aradaki yolun olası kaymasını (0,5 m + yolun %25'i) aşamaz. |
| Kaynak | Kareleri, zamanlarını ve o anki açıları veren parça. Canlı köprüden ya da kayıttan aynı biçimde okur ([KAYNAK](bilesenler/KAYNAK.md)). |
| Kırılabilir yay | Poz grafiğinde ağırlığı sıfıra inebilen döngü yayı (GNC-TLS): öbür ölçümlerle çelişen yanlış döngü kopar, haritayı bozamaz. |
| Kıyı (harita) | Bilinmeyene komşu boş küp: arkası görülmedi, orada engel olabilir. Güvenlik için engel sayılır. |
| Kilit dosyası | Kurulu her paketin kesin sürümünü listeleyen dosya (`requirements-lock.txt`). Aynı dosyayla her bilgisayarda aynı ortam kurulur. |
| Klavyeyle uçuş | Drone'u istasyonun penceresinden tuşlarla sürmek; simde ve gerçek uçuşta aynı ([ELLE_UCUS](bilesenler/ELLE_UCUS.md)). |
| Konum kaynağı (DJI) | DJI'ın konumu neyle tuttuğu: GPS, MVO (alt kameralarla görüş), RTK ya da hiçbiri. Köprü 3.0.0 bunu yollar; hız ve yatay denetimleri yalnız güvenilir kaynakta uygulanır. |
| Konum tutma | Pilot çubuklara dokunmazken DJI'ın drone'u yerinde tutması (iç mekânda alt kameralarla). Yatay denetimin dayanağı: drone 0,4 m'lik çemberin dışına çıkmaz; gerçek değeri odada ölçülecek (OPTI). |
| Köprünün sıra numarası | Köprünün DJI'dan aldığı her kareye verdiği numara (video başlığında `seq`). Köprünün attığı kareler numarada boşluk bırakır; drone'un fişinden farkı, yalnız köprüdeki kaybı göstermesi ([KORUMA](bilesenler/KORUMA.md), kural 4). |
| Köprü karesi | Hızlı dönüşte çekilmiş anahtar kare (canlının 30°/s dönüş sınırının üstünde). Kayıttan kipte zinciri bağlar, haritaya çizilmez; bağlanamaz ya da şüpheli çıkarsa hiç alınmamış sayılır (ZINCIR; sahibinin kararı, 2026-12-10). Canlıda kararı Faz 6'da. |
| Kör cep | Kameranın göremediği kendi yakın çevresi (drone'un durduğu yer, hemen üstü ve altı). Drone orada asılı durduğuna göre boş sayılır ([DOLULUK](bilesenler/DOLULUK.md)). |
| Köşe izleme | Bir karedeki belirgin noktaları (köşeleri) sonraki karede bulmak (Lucas–Kanade yöntemi). Noktaların birlikte nasıl hareket ettiğinden görüntünün dönmesi bulunur; kamera aşağı bakarken gövde dönüşünü gimbalsiz ölçmek için ([FARK](bilesenler/FARK.md)). |
| LingBot-Map | Robbyant'ın akışlı 3B temel modeli: her yeni kare için kameranın yeri ve derinlik; ölçeği keyfî. 2.0'ın sürüklenmeyi düzelten parçası (GCR) yayımlanmadı ([inceleme](inceleme/LINGBOT_MAP2SLAM.md)). |
| Map2SLAM | LingBot-Map 1.0'ın çevresine kurulmuş SLAM sistemi: benzer eski kareyi arama, iki karelik doğrulama, GNC-TLS'li Sim(3) poz grafiği. Linux ve 24 GB'lık kart istiyor; tasarımı Faz 5'e örnek ([inceleme](inceleme/LINGBOT_MAP2SLAM.md)). |
| Masa testi | Drone masadayken kameranın PC ekranındaki yanıp sönen işarete bakması. Ekranın değiştiği an bilinir; değişimin karede ne kadar sonra göründüğü, kameradan PC'ye gecikmedir ([MASA](bilesenler/MASA.md)). |
| Mercek bozulması | Merceğin düz çizgileri bükmesi, en çok görüntünün kenarlarında. Fıçı bozulmasında görüntü kenarlara doğru sıkışır, yastık bozulmasında gerilir. Mini 3'ün canlı görüntüsünde küçük: kenarlarda birkaç piksel (2026-12-03). Kalibrasyonla ölçülür, gerekirse düzeltilir. |
| Metrik ölçek | Derinliğin ve hareketin metre cinsinden büyüklüğü. Nested sahnenin biçimini iyi, büyüklüğünü %5–10 küçük buluyor; Faz 3'te ToF'la düzeltilecek. |
| Motor | Pencereyi alıp derinlik, poz ve kamera bilgisi veren parça. Gerçeği Nested, testlerdeki sahte motor ([MOTOR](bilesenler/MOTOR.md)). |
| NAL birimi | H.264 akışının parçası. Türleri: dilim (kare verisi), IDR (I-karenin dilimi), SPS ve PPS (çözücünün ayarları). |
| NDJSON | Her satırı ayrı bir JSON nesnesi olan metin. Köprünün 9000 kanalı ve kayıttaki `.jsonl` dosyaları bu biçimde. |
| Netlik | Görüntüdeki kenarların keskinliği (Laplace varyansı). Düz duvarda da düşüktür; kare seçici onu tek başına ret nedeni saymaz, düşükse fiziksel neden arar (yakın sahne, yakında hızlı gidiş). |
| ONNX, TensorRT | ONNX, modelin evrensel bir dosya biçimi. TensorRT, bu dosyayı belirli bir ekran kartı için önceden derleyip hızlandıran NVIDIA aracı. |
| Open3D | Açık kaynaklı üç boyut kütüphanesi (MIT lisansı). Haritanın TSDF'i, yüzeyi, ölçüsü ve görüntüleyicisi onunla (karar 0013). |
| Otopilot | Drone'u sanal çubukla kendisi uçuran bileşen: durakta tarama, yol izleme, keşif; emniyet bekçisiyle birlikte, pilot her an devralır ([OTOPILOT](bilesenler/OTOPILOT.md)). |
| Oturum anahtarı | Her bağlantıda, iki tarafın rastgele sayılarından ve ortak gizli anahtardan türetilen geçici anahtar (sözleşme 3). Satırlar ve video kareleri onunla imzalanır; başka bir oturumun satırı tutmaz. |
| Ölçek grafiği | Karelerin derinliğini, ortak gördükleri yüzeylere bakarak birbirine ayarlayan hesap: herkesin şerit metresi biraz farklıysa ortak duvardan ayarlamak gibi. Sahte engelin asıl nedenini giderir ([OLCEK_GRAFIGI](bilesenler/OLCEK_GRAFIGI.md)). |
| Parmak izi | Yer tanıma için anahtar kare başına bir sayı dizisi (1024 sayı): Nested'in metrik kolunun son katmanındaki sınıf işareti. Benzer yerin izi benzer; uçuşun ortalaması çıkarılarak kosinüsle karşılaştırılır (Faz 5). |
| Planlayıcı | Haritaya bakıp sonraki durağı ya da bakışı ve oraya güvenli yolu seçen bileşen; süre bütçesini ve başlangıca dönüşü gözetir ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| P-kare | Yalnız önceki kareden farkı taşıyan kare. Önceki kare kaybolursa yanlış çözülür. |
| p95 | Ölçümlerin %95'inin altında kaldığı değer. Ortalamadan farklı olarak ara sıra gelen kötü durumları da gösterir. |
| Pencere | Nested'e birlikte verilen anahtar kareler (3–8). Arka plan katmanında komşu pencereler 2–3 kare paylaşır (karar 0011). Canlı katmanda pencere en yeni kare ile çapalardan oluşur; boyu 3 kare (sahibinin kararı, 2026-12-02). |
| Pencere zinciri | Pencereleri birbirine ekleyip uçuşun bütün yolunu çıkaran parça: her yeni anahtar kare, yeri bilinen iki çapa kareyle birlikte motora gider ([ZINCIR](bilesenler/ZINCIR.md)). Zincir sıçramada parçalara bölünür; parçaları telemetri köprüsü bağlar. |
| Poz | Kameranın konumu ve baktığı yön, birlikte. |
| Poz grafiği | Anahtar kareleri düğüm, aralarındaki ölçümleri yay kabul eden ağ. Bütün pozlar birlikte düzeltilir: döngünün gösterdiği kayma bütün yola dağılır ([POZ_GRAFIGI](bilesenler/POZ_GRAFIGI.md)). |
| PSNR | Tepe sinyal-gürültü oranı (dB): çizilen görüntünün gerçeğe benzerliği; yüksek iyi. Gaussian splatting'in sınama karelerinde ölçülür ([GORSEL](bilesenler/GORSEL.md)). |
| Refleks | Emniyetin haritasız engel kuralı: son karenin kendi derinliğinde, gidilen yönde yakın yüzey varsa yavaşlatır ya da durdurur. Yer yanlış sanılsa da çalışır ([EMNIYET](bilesenler/EMNIYET.md)). |
| RTT | Gidiş-dönüş süresi: bir mesajın karşıya gidip yanıtının dönmesine kadar geçen süre. |
| Saat kayması, ppm | İki saatin farkının zamanla değişmesi. ppm milyonda bir demek: milyonda 220, saatte 0,8 s. |
| Sahte köprü | Bir kaydı telefondaki köprü gibi yayınlayan PC programı. Testlerde drone ve telefonun yerini tutar; bilerek bozulabilir ([SAHTE_KOPRU](bilesenler/SAHTE_KOPRU.md)). |
| Sahte motor | Nested'in testlerdeki yerine geçen; sanal bir kutu odadan kesin derinlik ve poz üreten program. Cevap bilindiği için motoru kullanan parçalar kesin sınanır. |
| Sanal çubuk | DJI'ın, kumandanın çubukları yerine programın hız komutu vermesini sağlayan modu (Virtual Stick). |
| Hız basamağı | DJI hızı 0,1 m/s'lik basamaklarla, sıfıra doğru keserek söyler: 0,19 da 0,10 da "0,1" gelir. Gerçek hız, yollanan çubukla birlikte bulunur (HIZ). |
| Sanal duvar | İstasyonun haritasındaki engel, drone'un görüntüsüne izdüşürülmüş: haritanın kameradan görünüşü. Görselleştirmede uzaklığa göre renkli noktalar ([GORSEL](bilesenler/GORSEL.md)). |
| Sanal köprü | Simülasyondaki drone'u telefondaki köprü gibi yayınlayan program: yer istasyonu ona gerçek köprüye bağlanır gibi bağlanır; görüntü bir 3B sahneden çizilir ([SIMULASYON](bilesenler/SIMULASYON.md)). |
| Sanal ortam | Projenin kendi paket klasörü (`.venv`). Başka projelerin paketleriyle karışmaz. |
| Sarı alan | Yalnız zayıf karelerin gördüğü yüzey: güvenilir değil, drone orayı yeniden çekmeli (karar 0011; `Map.weak_points`). |
| Sessiz bozulma | Bir P-kare kaybolunca sonraki karelerin hatasız ve işaretsiz, ama yanlış çözülmesi. Sonraki I-kareye kadar sürer. |
| Seyrek blok | Haritada yalnız görülen yerler için açılan küp grupları. Boş geniş alanlar bellek harcamaz. |
| Seyrek matris | Çoğu öğesi sıfır olan matris; yalnız sıfır olmayanlar saklanır ve işlenir. Poz grafiğinde her yay yalnız iki düğümü bağladığı için normal denklemler seyrektir; seyrek çözüm uzun uçuşta 10 kattan hızlı ([POZ_GRAFIGI](bilesenler/POZ_GRAFIGI.md)). |
| SE(3) | Katı dönüşüm: yer ve yön birlikte (6 sayı). Poz grafiğinin düğümleri SE(3): Nested'in ölçeği metrik, ölçek hatası birikmiyor (Sim(3) gerekmiyor). |
| Sınır kümesi | Bilinen boşluğun bilinmeyene değdiği hücrelerin (sınır, frontier) bağlı bir öbeği: keşfin hedefleri ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Sıra ilişkisi (Spearman ρ) | İki ölçünün aynı yönde değişip değişmediği, −1 ile 1 arasında: iki ölçüye göre ayrı ayrı sıraya dizilen şeylerin iki sırası ne kadar benziyor. +1: biri büyüdükçe öbürü hep büyüyor; 0: ilişki yok. Simülasyonda hatanın hangi koşulla arttığına bakarken kullanılır ([SIMULASYON](bilesenler/SIMULASYON.md), "Hatanın analizi"). |
| Sim(3) | Benzerlik dönüşümü: yer, yön ve ölçek birlikte (7 sayı). Ölçeği pencereden pencereye biraz oynayan bir modelin yolunu düzeltirken ölçek de düzelir. |
| Sistem testi | Bütün sistemi uçtan uca deneyen test: kayıtlarla, canlı köprüyle, gerçek uçuşla. |
| SSIM | Yapı benzerliği: iki görüntünün parlaklık, karşıtlık ve desen bakımından benzerliği (0–1; aynıysa 1). Gaussian splatting'in öğrenmesinde yitimin bir parçası. |
| Sorgu-yanıt (challenge-response) | Parola yollamadan kimlik kanıtlama: biri her seferinde yeni bir soru sorar, öteki ortak anahtarla hesapladığı yanıtı yollar. Kaydedilen eski bir yanıt yeni soruya uymaz. Kâşif'te yanıt HMAC ile hesaplanır. |
| Sözleşme, sözleşme testi | Sözleşme: iki programın konuşurken uyduğu kurallar (mesaj biçimi, alanlar, birimler). Sözleşme testi: iki tarafın aynı kurallara uyduğunu denetleyen test. |
| Sysmem Fallback (bellek taşması) | Ekran kartının belleği dolunca Windows'un fazlasını sistem belleğine taşıması. Program çökmez ama yavaşlar (1,5–4 kat). Pencere boyu seçici bunu süreden anlayıp pencereyi küçültür. |
| Şüpheli kare | Zincirde denetimi tutmayan ve birini çıkar'ın düzeltemediği kare: yerine konur (kaydı tutulur), ama haritaya girmez ve sonraki karelere çapa olmaz (karar 0011) ([ZINCIR](bilesenler/ZINCIR.md)). |
| Tamlık (harita) | Gerçek yüzeyin noktalarının haritaya ortalama uzaklığı. Haritada eksik kalan yer bunu büyütür. Tamlık oranı: 5 cm içinde haritası olan gerçek noktaların payı. |
| Telemetri bekçisi | Telemetrinin fiziksel olarak imkânsız değerlerini (ör. 0,1 s'de 150° dönüş) ayıklayan parça ([SINIRLAR](bilesenler/SINIRLAR.md)). Köprünün bekçisinden (watchdog) ayrı. |
| Telemetri köprüsü | Büyük bakış sıçramasının iki yanındaki kareleri Nested'siz bağlamak: aradaki dönüş gimbalden, yer değişimi telemetriden (yerinde dönüşte ~0) alınır. Sıçramadan sonraki kareler yeni bir "parça" başlatır; ortak görüş çıkınca döngü kapama parçaları düzeltir (karar 0011). |
| TensorRT | NVIDIA'nın sinir ağlarını ekran kartı için derleyip hızlandıran aracı. Faz 6'da Nested'in parçalarıyla denendi; kazanç bedeline değmedi, PyTorch kaldı (öneri; [MOTOR](bilesenler/MOTOR.md)). |
| Titreşim (jitter) | Art arda gelen mesajların arasındaki sürenin düzensizliği. |
| ToF | Drone'un altında, tam aşağıdaki ilk yüzeye (zemin ya da eşyanın üstü) uzaklığı ölçen algılayıcı; menzili ~8 m, kaymaz. Ölçüm referansıdır; gerektiğinde harita girdisi olur, asıl işi ölçek düzeltmesi (sahibinin kararı, 2026-12-01). |
| ToF'la ölçek | Nested'in zeminden bulduğu kamera yüksekliğinin ToF'un ölçtüğüne oranı. Son güvenilir oranların ortancası zincirin ölçeğini düzeltir; altta eşya varken ölçüm alınmaz ([OLCEK](bilesenler/OLCEK.md)). |
| TSDF | Her küpün "en yakın yüzeye ne kadar uzağım, önünde miyim arkasında mı" bilgisini tuttuğu harita. Birçok bakışın ortalaması gürültüyü süzer. |
| TUM RGB-D | Münih Teknik Üniversitesi'nin veri seti: elde tutulan bir Kinect'in görüntüsü, derinliği ve hareket yakalama sistemiyle ölçülmüş gerçek konumu. Kalite testinde iki dizisi kullanıldı. |
| Uçuş yüzeyi ("çarşaf") | Planlayıcının her yer için seçtiği uçuş yüksekliği: alttaki yüzeyle (zemin, masa) üstteki (tavan, avize) arasında en az 1 m boşluk varsa onun ortası, yoksa orası kapalı. Odanın üstüne serilmiş bir çarşaf gibi: masada kabarır, avizede sarkar ([PLANLAYICI](bilesenler/PLANLAYICI.md), 2). |
| Umutsuz hücre | İki ayrı bakışta görüş alanında kaldığı hâlde bilinmeyen kalan hücre (pencereden dışarısı, cam): planlayıcı onu kazanca saymaz ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Uzaktan görülmüş yüzey | Haritada çizilmiş ama hep 3 m'den uzaktan görülmüş yüzey; kaba ve tırtıklıdır. Yüzey turu ona yakından bakar ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Uzun oynatma | Bir kaydı tek istasyon oturumunda art arda oynatmak (`--olc --tekrar N`): saatlerce süren bir oturumda çökme ve bellek büyümesi aranır (KALITE, Güvenilirlik). |
| Üçgen ağı | Haritanın yüzeyinin çizimi: TSDF'te işaretin artıdan eksiye döndüğü yerler üçgenlerle birleştirilir (marching cubes). PLY dosyası olarak açılır. |
| Veri testi | Bütün veri seti dizilerinde canlı katmanın penceresini gerçek konuma göre ölçen tek komut (`scripts\veri_testi.py`, [VERI_TESTI](bilesenler/VERI_TESTI.md)). Sahibinin kararıyla (2026-12-03) testler önce veriyle yapılır, uçuş yalnız veri yetmezse. |
| Video–telemetri farkı | Bir karenin, aynı anın telemetrisinden ne kadar geç damgalandığı. Görüntü daha uzun yoldan geldiği için köprü 2.0.0 kayıtlarında 95–190 ms ve seansa göre değişiyordu; köprü 2.0.1 değerlerin geldiği anı yolladığından beri (K1) ~180–188 ms, seanstan bağımsız. Kaynak farkı uçarken, kamera her döndüğünde öğrenir; her kalkışta yeniden, uçarken en geç 60 s'de bir ([FARK](bilesenler/FARK.md)). Karenin yaşı değildir: telemetrinin kendi gecikmesi de eklenmeli ([MASA](bilesenler/MASA.md)). |
| Vektör çizim | Şekillerin piksel olarak değil, köşe koordinatlarıyla saklanması ("buradan buraya siyah dikdörtgen"). Ekran ya da yazıcı onu kendi çözünürlüğünde çizer; büyütünce bulanıklaşmaz. Karşıtı resim (piksel ızgarası), ölçeklenince yeniden örneklenir. Kalibrasyon tahtası PDF'te vektördür. |
| Vitrin | İstasyonun her anahtar kareden sonra yayınladığı değişmez harita görünüşü; emniyet, otopilot ve pencere haritayı beklemeden ona bakar ([ISTASYON](bilesenler/ISTASYON.md)). |
| VO | Görsel odometri: art arda gelen karelerden kameranın ne kadar kaydığını bulmak. 2.0'da kullanılmıyor: iki kez ölçüldü (2026-12-19 ve 20), düzeltilmiş DJI hızı daha iyi çıktı (ISTASYON, HIZ). |
| VRAM | Ekran kartının belleği (bu bilgisayarda 8 GB). |
| Voksel | Haritanın küpü; 3B piksel. |
| Yanlış boş | Gerçekte dolu bir küpün haritada boş görünmesi; drone'u çarptıracak hata (Faz 4b'nin ölçüsü). |
| Yanlış güven | Haritanın "en yakın engel en az r" dediği bir noktada engelin gerçekte r − 10 cm'den yakın olması (Faz 4c'nin ölçüsü). |
| Yarış durumu (race condition) | İki iş parçacığı aynı veriye aynı anda dokununca sonucun hangisinin önce davrandığına bağlı olması. Köprüde bir örneği var (bulgu K7). |
| Yatay denetim | Zincirin denetimi (karar 0011, Faz 6): iki kare boyunca DJI konum tutuyorsa (güvenilir kaynak, sağ çubuk ortada) Nested drone'u 0,4 m'lik çemberin (ve kameranın dönüş payının) dışına çıkaramaz ([ZINCIR](bilesenler/ZINCIR.md)). |
| Yeni harita | Pilotun düğmesi: şimdiki harita bırakılır, buradan baştan başlanır. Haritaya hiçbir şey çizilmeden zincir koparsa istasyon bunu kendisi yapar ([ISTASYON](bilesenler/ISTASYON.md)). |
| Yeniden izdüşüm hatası | Bilinen bir noktanın (ör. tahta köşesi) kamera modeliyle hesaplanan görüntü yeri ile görüntüde bulunan yeri arasındaki fark, piksel. Kalibrasyonun ne kadar tuttuğunu söyler. |
| Yerel inceltme | Curious kipinde global turun ilk birkaç kümesinin bakış noktalarını, toplamı en ucuz olacak biçimde yeniden seçmek (FUEL) ([PLANLAYICI](bilesenler/PLANLAYICI.md)). |
| Yön çapası | Poz grafiğinde her anahtar karenin yönünü (dünyanın yukarısı çevresindeki dönüşü) DJI'ın pusulasına bağlayan yay; uçuş boyunca biriken dönme kaymasına karşı. Pusula iç mekânda yer yer şaşar: yay gürbüz (Huber). Faz 5'te döngü kapamayla birlikte denendi (sahibinin isteği). |
| YRNS | Yer referanslı navigasyon. Yerdeki bilinen bir işarete göre konum bulmak (ör. kalkış tahtası). |
| Yükseklik çapası | Kameranın yüksekliğini ToF'a bağlamak: ToF zemine uzaklığı kaymadan ölçer. Faz 4'te her zincir parçasına ayrı zemin koyuyordu (31 Ekim'de 7–11 cm basamak); Faz 5'te poz grafiğinde, bütün uçuşta tek zemin (sahibinin kararı, 2026-12-09). |
| Yüzey turu | Keşfin son bölümü: gezecek yeni yer kalmayınca, süre yettikçe zemindeki deliklere ve yalnız uzaktan görülmüş duvarlara yakından bakmak ([PLANLAYICI](bilesenler/PLANLAYICI.md), 8). |
| Zayıf kare | İyi kare 2 s gelmeyince kare seçicinin eldekilerin en iyisinden aldığı anahtar kare. Bağlantı karesi olamaz; haritada sarı görünür (karar 0011). |
