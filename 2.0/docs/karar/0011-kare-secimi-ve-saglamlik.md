# 0011. Kare seçimi, sağlamlık denetimleri ve pencere zinciri

- **Durum:** kabul, 2026-11-30; ToF maddesi 2026-12-01'de sahibinin kararıyla değişti; canlı pencerenin boyu
  (3 kare) ve bakış sıçramasına karşı önlemler 2026-12-02'de sahibinin kararıyla eklendi; kare seçicinin amacı ve
  iki kipi (canlı, kayıttan) 2026-12-07'de sahibinin kararıyla eklendi
- **Bağlam:** Faz 2'den önce eski bir uçuşla (31 Ekim, 12 dakika) tam oda taraması denendi. Haritada aynı duvar
  1,4 m ayrık çizildi. Neden tek bir kare çıktı (k55): drone dönerken çekilmiş, bulanık, ve penceresinde o yöne bakan
  başka kare yok. Bu ve sonraki ölçümler sahibiyle dört turda tartışıldı; ayrıntılar [GECMIS](../GECMIS.md)'in
  "Kapanmış hatırlatmalar" bölümünde (2026-12-05'e kadar DURUM'daydı). Bulgular:
  - Bulanık kare ancak penceresinde aynı yere net bakan bir "ikizi" yoksa zarar veriyor; bulanıklığın derecesi
    belirleyici değil.
  - Netlik ölçüsü kenar sayar: düz duvarı bulanık sanır, dönüşte de güvenilmez. Ayıran, bakışın dönüş hızı.
  - Telemetrideki hız 0,1 m/s'nin altını 0 okuyor. Hız 0'ken drone 0,26 m yükseldi; Nested bunu doğru buldu,
    barometrik yükseklik ve ToF doğruladı. k55'in hatası ise yatay (1,74 m).
  - Pencereler 2–3 kare paylaşınca hatalı kare iki pencerede farklı yere düşüyor: k55'te fark 1,48 m; sağlam ortak
    kareler 7–8 cm içinde.
  - Bu laptopta pencere 6 kareye kadar ~0,2 s/kare sürüyor; 7 karede ekran kartının belleği taşıyor.
- **Karar:**
  - **Kare seçici:**
    - Bakış 30°/s'den hızlı dönerken kare reddedilir, netliğe bakılmaz. Dönüş hızı telemetriden gelir; karenin
      ±0,15 s çevresindeki en yüksek değere bakılır. Telemetri kesilirse o aradaki kareler şüpheli sayılır.
    - Yavaş dönüşte netlik düşükse fiziksel neden aranır: 0,5 m'den yakına bakma, yakında hızlı gidiş. Neden yoksa
      (düz duvar) kare kabul edilir.
    - Reddedilen karenin yerine dönüş bitince gelen ilk iyi kare alınır.
    - Asla susmama: 2 s iyi kare gelmezse eldeki en iyisi "zayıf" alınır; bağlantı karesi olamaz, konumda az
      sayılır.
    - Eşiklerin başlangıcı (sahibinin değerleri): dönüş 30°/s, yakınlık 0,5 m, susma 2 s; yeni anahtar kare: bakış
      15°, yatayda 0,4 m, dikeyde 0,3 m. İlk yazımda iki uzunluğun hangi yöne ait olduğu yoktu; 2026-12-02'de
      netleştirildi. Dikey kural gerekli, çünkü hız telemetrisi yavaş yükselişi görmüyor (k50–k54'teki 0,26–0,30 m'lik
      tırmanışta hız 0 okundu), barometre ve ToF görüyor. Bulanıklık eşikleri gerçek kameralı verilerle (TUM RGB-D, EuRoC, kendi kayıtlarımız), geometri
      kararları TartanAir V2 ile ayarlanır; TartanAir V2'de hareket bulanıklığı yok. Etiketleri otomatik "birini
      çıkar" deneyi verir. Eşik ışığa göre değişirse köprü pozlama süresini de okur.
  - **Seçicinin amacı ve iki kipi** (sahibinin kararı, 2026-12-07): seçicinin amacı kalitesiz alanı haritada boş
    bırakmak değil, onu sezip yeniden çektirmek; kalitesiz veriye güvenmemek. Boşluk bırakmak, kalitesiz kareyi
    kullanmaktan daha kötü sonuç verebiliyor (veri testi: hızlı dönüşte çekilen kareler atılınca yol parçalandı, bütün
    yolun hatası aynı ya da daha kötü çıktı).
    - **Canlı:** seçici titiz. Kalitesiz kare reddedilir ve o bakış yeniden çekilir; canlıda kalitesiz karenin yanlış
      yeri kazaya götürebilir.
    - **Kayıttan işlerken:** risk yok (drone çoktan yerde); sınırlar gevşetilir ki daha çok kare işlensin, yolda boşluk
      kalmasın. Sonuç insan gözüyle denetlenir (ör. odanın ortasında duvar belirdi mi); sorun yoksa sınırlar daha da
      gevşetilir. Başlangıç: dönüş sınırı yok, karanlık sınırı 15, netliğe bakılmaz (`selector.REPLAY`).
      Göz denetimi (2026-12-09, 31 Ekim oda uçuşu): kayıttan kip bazı duvarlarda canlıdan kötü (kaymış); sınırlar
      daha da gevşetilmez. Ölçüm (2026-12-09): kayıttan kipte kayan duvarlar büyük olasılıkla parça köprüsünden;
      zincir 470. saniyede, iki şüpheli hızlı dönüş karesinden sonra koptu. Aynı kip 353. saniyedeki çok hızlı dönüşü
      dört hızlı kareyle tutarlı geçti; canlı kip orada koptu (DURUM). Düzeltme (2026-12-10): kayma köprüden değil,
      zincirin biriken dönme kaymasından; kopmasız zincirde de uçuşun iki yarısı 4,2° ayrı.
      Köprü karesi (sahibinin kararı, 2026-12-10): kayıttan kipte hızlı dönüşte çekilen kare zinciri bağlar ama
      haritaya çizilmez; şüpheli ya da bağlanamazsa hiç alınmamış sayılır (ZINCIR, "Köprü karesi"). Canlı
      kipte karar Faz 6'da (ekran kartının yetişmesi ölçülerek).
    - **Deney:** bir şey sınanırken tek değişken değişir; Nested ya da zincir sınanırken seçicinin sınırları
      kaldırılabilir. Kendi uçuş ve sistem testlerimizde seçici canlıdaki gibi çalışır.
    - **Eşikler kalıcı değil:** sahibinin onayladığı değerler (zincirin denetimleri dahil) başlangıçtır; iş ilerledikçe
      veriyle iyileştirilir.
  - **Kaliteli görüntü yoksa:** zayıf kare güvenilir haritaya ve konum zincirine girmez. "Birini çıkar" denetimini
    geçerse sarı çizilir, geçmezse hiç çizilmez. Her durumda yeniden çekim istenir: otonom drone geri döner, pilota
    "bu yöne yeniden bak" oku çıkar. İki denemede olmazsa bölge "taranamadı" sayılır, oraya uçulmaz.
  - **Haritada üç durum:** güvenilir, zayıf (sarı; iyi karelerle yeniden taranınca güvenilire döner), hiç
    görülmemiş. Zayıf bölgede engel sayılır, boşluk sayılmaz; otonom drone orayı taramadan ilerlemez.
  - **Sağlamlık denetimleri:** biri tutmazsa önce "birini çıkar" ile suçlu kare aranır. Bulunamazsa pencere başka
    karelerle yeniden ölçülür; yine tutmazsa bölge belirsiz sayılır, oraya uçulmaz.
    - **Ortak kare (büyük sıçrama; sahibinin önerisi):** ardışık pencerelerin ortak kareleri aynı yerde olmalı.
      Üç ortak kareden ikisi tutup biri ayrılırsa suçlu odur.
    - **Hız:** Nested'in iki anahtar kare arasında bulduğu hareket, drone'un o sürede yapabileceğini aşamaz. Yalnız
      kısa aralıkta işe yarar; k55'te 71 s geçmişti.
    - **Dikey:** Nested'in dikey hareketi barometrik yükseklik ve ToF ile karşılaştırılır; yalnız farklara bakılır.
      Barometre kalkış noktasına göredir (eksi olabilir) ve kayar (kayıtlarda dakikada 0,2–0,3 m'ye kadar); payı
      pencerenin süresiyle büyür. ToF yalnız geçerliyken (DJI "kullanılıyor" derken; menzil ~8 m) tanıktır. Üç tanıktan ikisi tutup biri
      ayrılırsa ayrılan şüphelidir; iki tanık kalır ve ayrılırlarsa pencere yeniden ölçülür.
    - **Yatay:** yalnız duruş bilinince uygulanır. Duruş şu durumlarda bilinir: otonom uçuşta yatay komut sıfırsa,
      elle uçuşta kumanda çubukları ortadaysa; ayrıca uçuş kipi konum tutuyor olmalı (`OPTI` ya da iyi GPS; DJI'a göre görüntüyle konum tutma 0,5–10 m yükseklikte, desenli yüzeyde ve yeterli
      ışıkta çalışır). O zaman
      Nested drone'u 0,4 m'lik çemberin dışına koyarsa yanılıyordur. Kameranın dönüşte çizdiği küçük çember düşülür.
      Belirgin hızda hızın tümlevi kaba bir cetveldir. Yavaş ya da bilinmeyen harekette yatay denetim yoktur.
      Köprü kumanda çubuklarını ve DJI'ın konum kaynağını (`PositioningDataSource`,
      `IsVisionSensorUsed`; uçuşta sınanacak) okuyacak (Faz 3). DJI'ın ±0,3 m'si Faz 3'te tahtayla ölçülür.
    - **Yön:** Nested'in dönüşleri gimbalin açılarıyla karşılaştırılır; bugün ~1° içinde tutuyor.
  - **Telemetri sınırları:** mutlak sınırlar (ör. yer hızı ≤ 30 m/s; yükseklik eksi olabilir) ve sıçrama sınırları.
    Aşan örnek atılır ve kaydedilir; tekrarlarsa görünür uyarı verilir; istasyon çökmez. Testleri yazılır.
  - **Pencere zinciri:** pencere 6 kare, komşu pencereler 2–3 kare paylaşır. Üç katman:
    - canlı: yalnız en yeni kare; pencere 3 kare (sahibinin kararı, 2026-12-02). Dayanağı kalite testi, canlı katman
      düzeni ve kötü kare deneyleri ([KALITE_TESTI](../bilesenler/KALITE_TESTI.md)). Gerekirse ölçek testinden sonra
      yeniden bakılır;
    - arka plan: 6 kare; "birini çıkar" yalnız şüphede;
    - uçuş sonrası: kayıttan, daha büyük pencereyle; tarifi testle belirlenir.
  - **Bakış sıçramasına karşı önlemler (sahibinin kararı, 2026-12-02):** Faz 2'nin ölçümlerinde
    ([KALITE_TESTI](../bilesenler/KALITE_TESTI.md), "Bakış sıçramasına karşı önlem") çöküşlerin hepsi iki koşul
    birlikte varken çıktı: ardışık iki kare arası bakış farkı (adım) 25°'yi, en uzak iki kare arası fark (kapsam)
    45°'yi aşıyordu. Bulanıklık tek başına zararsızdı.
    - **Kaynakta önleme:** otonom taramada gimbal de 15°'lik adımlarla çevrilir. Elle uçuşta gimbal hızlı
      çevrilince de "yavaş dön" uyarısı çıkar.
    - **Sıçrama kuralı (canlı katman):** kural pencere kurulmadan, gimbalin açılarıyla uygulanır.
      - Çapalar son 3 anahtar kareden, yeni kareye ve birbirine 45°'den yakın olanlardan seçilir.
      - İki tane yoksa pencere 2 kareyle kurulur. Hiç yoksa pencere kurulmaz; yeni kare yeni bir parça başlatır.
      - Uzak geçmişten çapa alınmaz; o bağlantı döngü kapamanın işidir. Bakışça yakın eski kare pencereyi ters
        çevirebiliyor.
    - **Arka plan katmanı:** pencere sıçramanın üstünden geçmez; ardışık iki kare arası 25°'yi aşarsa pencere orada
      bölünür.
    - **Yeni parça ve telemetri köprüsü:** sıçramanın iki yanı Nested'le bağlanmaz.
      - Aradaki dönüş gimbalden alınır.
      - Yer değişimi telemetriden alınır: yerinde dönüşte ~0; hız, ToF ve barometre doğrular.
      - Ortak görüş çıkınca döngü kapama parçaları düzeltir. O zamana kadar yeni parçanın yeri telemetrinin doğruluğu
        kadar belirsizdir.
      - **Güncelleme (2026-12-13, sahibinin kararı):** canlı motorda kopan zincir yamanmaz; telemetri köprüsü yalnız
        kayıt motorunda kalır. Canlıda yeni parça bir döngüyle bağlanana kadar haritaya girmez; zincirin kopmaması
        için ne gerekiyorsa yapılır (hız ve dönüş sınırları, harita yetişene kadar bekleme).
    - **Köprü karesi (Faz 3'te denenecek):** hızlı dönüşte 15°'de bir kare, bulanık da olsa, zincirde köprü olabilir
      mi?
      - Lehine: bulanıklık tek başına zararsız çıktı.
      - Aleyhine: "zayıf kare bağlantı karesi olamaz" kuralı yer hatası yüzünden konmuştu.
      - Tahta ve veri setleriyle yer doğruluğu ölçülmeden kural değişmez.
    - Eşikler (25°, 45°, son 3 kare) tek uçuştan; Faz 3'te veri setleri ve yeni uçuşlarla yeniden ölçülür.
  - **Bellek:** NVIDIA'nın "CUDA - Sysmem Fallback Policy" ayarı varsayılan kalır, taşmaya izin verir; uçuş sonrası
    katmanın büyük penceresi yavaş da olsa çalışır. Canlı katman taşmayı kendisi izler (boş bellek, pencere süresi);
    taşıyorsa pencereyi küçültür ve uyarır.
  - **Otonom tarama:** drone 15°'de bir durur; dönüş durulunca o anın en net karesi alınır, tek kare yeter. Pilota
    "yavaş dön", "harita geride" ve "bu yöne yeniden bak" uyarıları gösterilir.
  - **Faz 2'nin ilk işi, kalite testi:**
    - ölçülenler: pencere boyu (3, 4, 6, 8), 16 bit sayılar, "ikiz" bulgusu, adım boyu (15/25/40° ve sürekli yavaş
      dönüş);
    - ölçüler: yön, dikey hareket, ortak karelerin tutarlılığı, duvar kalınlığı;
    - veriler: kendi kayıtlarımız ve TUM RGB-D'den 1–2 dizi.
  - **Döngü kapama:** temkinli tasarlanır (aday, Nested doğrulaması, sınırlı ağırlık, bilerek yanlış döngü testi).
    Sürekli maliyeti çok küçük. Uydu görüntüsü Faz 5'te konuşulur.
  - **Ölçek:** Faz 3'ün ilk işi kalibrasyon ve tahtayla ölçek testi.
  - **Test senaryoları:** "ayna ve cam", "yanlış pencere (dönerken çekilmiş, tek tanık bulanık kare)",
    "telemetride imkânsız değer".
  - **ToF'un yeri (sahibinin kararı, 2026-12-01):** önceki "ToF haritaya girmez" kuralının
    ([0008](0008-olcum-ve-gercek-deger.md)) yerine: ToF yer yüksekliğini kaymadan ölçen en güvenilir algılayıcıdır
    ve gerektiğinde haritalamada da kullanılır. Canlıda, geçerliyse hep kullanılır:
    - ölçek (asıl kullanım; sahibinin önerisi): Nested'in zeminden bulduğu kamera yüksekliği ToF'la karşılaştırılır.
      Tek pencereye değil, son geçerli ölçümlerin ortancasına bakılır. Ölçüm yalnız güvenilir anda alınır: DJI ToF'u
      "kullanılıyor" der, barometreye göre sıçrama yoktur (altta eşya değil zemin var), Nested zemini görür. Canlı
      katman o anki ölçeği, arka plan iyileşmiş ölçeği, uçuş sonrası katman bütün uçuşun ölçeğini kullanır;
    - dikey denetimde tanıktır; ToF'un sıçraması altta eşya olduğunu söyler. Denetim ToF'un kısa süreli
      değişimine, ölçek uzun süreli ortancasına bakar; tek bir sıçrama ölçeği kaydıramaz;
    - yükseklik çapası: zemin haritada z = 0; drone zeminin üstündeyken z'si ToF'tan alınır, dikey kayma birikmez.
      ToF sıçradığında (altta eşya) çapa kullanılmaz;
    - emniyet: ToF drone'un altındaki boşluğu doğrudan verir. DJI'ın kendi refleksleri de var (sahibinin
      gözlemi): zemine çok yaklaşınca alçalmayı durdurur, çubuk aşağı itilmeye devam ederse iner; altında aniden bir
      cisim belirince yalnız yükselir, yatay kımıldamaz. DJI'ın iniş onayı yüksekliği drone'dan okundu: 0,5 m
      (`ConfirmLandingHeight`); yükselme refleksinin eşiği de büyük olasılıkla bu.
      Kâşif'in emniyeti bunlardan önce davranır: otonom uçuşta inişten başka durumda zemine yakın sürekli alçalma
      komutu verilmez, en düşük yükseklik refleks eşiğinin üstünde tutulur. Refleksle gelen dikey hareket hata
      sayılmaz: dikey denetim onu "altta eşya" diye tanır, yatay denetim etkilenmez. Refleksler otonom komutla da
      çalışıyor mu, Faz 6'da sınanır.

    Haritanın şeklini görüntü çizer; ToF tek bir noktayı ölçer.

    Sınırları: menzili ~8 m (1.0 notu ve sahibine göre; DJI Mini 3'te ToF için ayrı bir sayı yayımlamıyor,
    sayfasındaki 0,5–10 m alt görüş sisteminin konum tutma aralığı); çalışırken DJI'ın "kullanılıyor" bilgisine
    bakılır. Tam altındaki ilk yüzeyi ölçer (eşyanın üstünde eşyayı); telemetride 0,1 m adımla gelir; cam, ayna, su
    ve çok koyu yüzeylerde şaşırabilir (sınanacak). Sistem ToF'suz da çalışır (menzil dışı, ToF'suz platform).

    Doğruluk ToF'la ölçülmez, çünkü ToF girdi: geliştirmede aynı kayıt ToF'lu ve ToF'suz işlenip karşılaştırılır,
    gerçek değer tahtadan ve veri setlerinden gelir.
- **Sonuçlar:**
  - (+) k55 gibi bir hata üç yerden yakalanır: dönüş hızı (seçici), ortak kare (sıçrama), yatay denetim (otonomda).
  - (+) Telemetrinin kör olduğu yavaş harekette Nested'e güvenilir; dikeyde iki ayrı tanıkla doğrulanır.
  - (+) Hiçbir bölge sessizce boş ya da yanlış kalmaz: sarı ya da "taranamadı" görünür, yeniden çekim istenir.
  - (+) Büyük bakış sıçraması pencereyi çökertmeden, gimbalden önceden ayrılır. Ölçülen 9 durumda çöküşlerin hepsi
    kalktı.
  - (−) Sıçramada zincir parçalara bölünebilir; parçalar döngü kapamaya kadar telemetriyle bağlıdır.
  - (−) Seçici dönüşte kareyi 0,5–1 s geciktirir. Otonom tarama durarak yapıldığı için tam tur en az ~24 s sürer.
  - (−) Elle uçuşta yatay denetim için köprünün kumanda çubuklarını okuması gerekir.
  - (−) Eşikler ve pencere boyları teste bağlı; ilk değerler değişebilir.
