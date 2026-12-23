# Simülasyon: sanal köprü, sanal drone, sahne (`kasif.sim`)

## Ne için

Otonom uçuş önce simülasyonda sınanır, sonra gerçek uçuşta (sahibinin kuralı, AGENTS "Simülasyon"; Faz 7,
[OTONOMI_PLANI](../OTONOMI_PLANI.md)). Simülasyon, telefondaki köprünün yerine geçen bir programdır: yer istasyonu
ona gerçek köprüye bağlanır gibi bağlanır, hiçbir yerini değiştirmeden. Drone sanaldır, kameranın gördüğü bir 3B
sahneden çizilir.

Benzetme: uçuş simülatörü. Pilot (yer istasyonu ve otopilot) gerçek kokpitteki düğmelere basar; uçak ve dışarıdaki
manzara bilgisayarda.

Simülasyonun hata oranları yalnız fikir verir; sahibi aksini söylemedikçe kararlarda dikkate alınmaz. Ama her
koşunun gerçek değerleri günlüğe yazılır ve analiz edilir.

## Girdi ve çıktı

- **Girdi:**
  - sahne: gerçekçi bir oda (aşağıda, "Odalar"); testlerde boyu kesin bilinen kutu oda;
  - başlangıç yeri (kuzey-doğu-aşağı, m) ve yönü;
  - köprü anahtarı;
  - yer istasyonundan komutlar (`cmd`: gimbal, dur, sanal çubuk aç ve kapa, kalkış, iniş, GPS'siz kalkış izni) ve
    sanal çubuk (`stick`).
- **Çıktı:**
  - köprünün telemetrisi (10 Hz) ve H.264 video (10 kare/s, 1280 × 720), sözleşme 3'le, imzalı;
  - gerçek değerlerin günlüğü (`gercek.jsonl`): her karede dronun yeri, yönü, gimbali, hızı; komutlar ve
    çarpışmalar.

## Nasıl çalışır

```mermaid
flowchart LR
    ist["Yer istasyonu (canlı hat, otopilot)"] -- "cmd, stick" --> kopru["Sanal köprü (sözleşme 3)"]
    kopru --> drone["Sanal drone: hız komutuna gecikmeli tepki, gimbal, bekçiler"]
    drone --> sahne["Sahne: ışın izleme"]
    sahne -- "görüntü, derinlik, ToF" --> kopru
    kopru -- "telemetri, H.264 video" --> ist
    kopru --> gunluk["Gerçek değerlerin günlüğü"]
```

- **Sanal köprü** (`kasif.sim.bridge.SimBridge`): kimlik doğrulama, tek yer istasyonu, imzalı satırlar ve kareler sahte
  köprünün sunucusundan gelir (`kasif.fake_bridge.BridgeServer`; [SAHTE_KOPRU](SAHTE_KOPRU.md)). Bir döngü saniyede
  30 kez fizik adımı atar, 10 kez telemetri yollar, 10 kez görüntü çizer. Program donarsa kaçan adımlar sonradan topluca
  atılmaz (2026-12-19): gerçek drone'da köprünün bekçisi çubuk gelmeyince 0,5 s sonra durdurur, donma drone'u ileri
  fırlatmaz. Önceden atılıyordu; sahibinin şato denemesinde 3B pencere programı 1,3 s dondurunca drone bir anda ilerledi,
  istasyonun sandığı yer 2,9 m şaştı. Görüntü telemetriden 120 ms geç varır:
  gerçek uçuşta 95–190 ms, fark tahmincisi bunu bulmalı ([FARK](FARK.md)). Tahminci ilk dönüşe dek 185 ms sayar;
  o arada gimbal eğilirken karenin eğimi ~2° kayık alınıyor ve ideal algıda bile ölçek ara sıra %3–4 kayıyordu.
  Simülasyonun yakaladığı bu hata düzeltildi: zemin yüksekliği düzleme uzaklıkla ölçülüyor, eğimden etkilenmiyor
  (2026-12-17; [OLCEK](OLCEK.md)).
- **Sanal drone** (`kasif.sim.drone.Drone`):
  - Hız komutu gövde ekseninde gelir (ileri, sağ, yukarı, dönüş hızı) ve köprünün sınırlarıyla kırpılır (3 m/s, 2 m/s,
    60°/s). Gerçek drone gibi yatayda 1,15 kat hızlı uyar ([HIZ](HIZ.md); 2026-12-20); GPS'li dış mekânda tam uyar.
  - Eşyanın üstünden zemine geçince 2 s'de 24 cm kendiliğinden alçalır, dikey hızı 0 gösterir: gerçek drone'un huyu
    (2026-12-19). Önceden sanal drone yüksekliğini kusursuz tutuyordu, bu yüzden hata simülasyonda görünmedi.
  - Drone komuta birinci dereceden bir gecikmeyle ulaşır (0,35 s): gaz pedalına basınca araba yavaş yavaş hızlanır.
  - Köprünün iki bekçisi aynen var:
    - stick 0,5 s gelmezse drone havada durur;
    - yer istasyonu 10 s'den uzun yoksa sanal çubuk bırakılır.
  - Gimbal yeni açıya, gerçek köprüdeki gibi 1 s'de döner (DroneLink.rotateGimbal); −90…+20° arasında kalır.
  - Kalkış yerden 1,2 m'ye çıkar; iniş zemine iner.
  - Telemetri DJI'ınki gibidir:
    - tutum ivmeden gelir (hızlanırken öne eğilir);
    - hız, yükseklik ve ToF 0,1'lik adımla verilir; yatay hız ayrıca gerçek drone'daki gibi 1,15 kat kısa ve sıfıra
      doğru kesik. Önceki kusursuz hızla, uçuşta görülen yalpalama burada hiç çıkmamıştı;
    - gövdenin kuzeyi haritanınkinden 78° ayrı (`BODY_NORTH_DEG`; 2026-12-19): `att` ve `vel` ona göre gelir, gerçek
      drone'daki gibi ([ILETISIM](ILETISIM.md), "İki kuzey"). Önceden ikisi aynıydı; gövdenin yönüne güvenen otopilot
      burada kusursuz, gerçekte hedefin 78° yanına uçuyordu. Eski hata geri konunca keşif testi artık kalıyor (drone
      başlangıcın 2,1 m uzağına dönüyor);
    - ToF algılayıcısı kameranın 2,3 cm altında (gerçek drone'da ölçüldü, `TOF_OFFSET_M`; 2026-12-16'ya dek kameranın
      tam altındaydı ve ölçek bu farkı boşuna ekliyordu);
    - ToF 8 m'den uzakta ölçmez;
    - sanal çubuğun açık olup olmadığı da gelir (`vs.on`): klavye ve otopilot kapanmasını buradan görür.
  - Drone konumunu kopyalar. 2026-12-16'ya dek verilen başlangıç dizisini yerinde değiştiriyordu; rapor haritayı
    drone'un son yerine göre ölçüyordu. O güne dek keşif koşularının "haritanın gerçek yüzeye uzaklığı" geçersizdir
    (yerinde taramalar etkilenmedi). Rapor artık istasyonun dünyasını ilk anahtar karenin gerçek yerine oturtur
    (inceleme gibi; drone ilk kareye dek birkaç cm kayabiliyor).
- **Çarpışma:** dron bir yüzeye 0,15 m'den çok yaklaşırsa önceki yerinde durdurulur ve çarpışma sayılır.
- **Sahne** (`kasif.sim.scene.MeshScene`): çizim ışın izlemeyle, işlemcide (Open3D `RaycastingScene`):
  - Her piksel için kameradan bir ışın atılır; çarptığı üçgenin doku koordinatından renk okunur. Bütün dokular tek bir
    dizide (atlas) durur.
  - Derinlik ışının boyundan gelir ve tam doğrudur. ToF (alttaki yüzey) ve çarpışma (en yakın yüzey) aynı ışın
    sahnesinden sorulur.
  - Yarım boyda (640 × 360) çizilir, yayının boyuna büyütülür: tam boyda kare başına ~200 ms, yarım boyda ~50 ms.
    Nested görüntüyü zaten 504 × 280'e küçültüyor.
  - Hiçbir yüzeye çarpmayan ışın (pencereden dışarı) gök ya da tuğla duvar rengini alır, derinliği yoktur
    (`_outside`): ICL-NUIM'in görüntülerinde pencereden açık mavi gök ve tuğla duvar görünüyor. İlk sürümde dış siyahtı;
    pencereye bakan bakışlarda Nested'in pozu telemetriyle tutmadı ve zincir koptu (2026-12-14).
- **ICL-NUIM'in hazırlanması** (`kasif.sim.icl.prepare`, bir kez):
  - Işık haritaları (EXR, yarım duyarlıklı, ZIP sıkıştırmalı) PNG'ye çevrilir. OpenCV'nin bu sürümü EXR okumadığı için
    okuyucu kendi kodumuz (`read_exr`).
  - MTL yeniden yazılır; veri setinin MTL'sindeki iki ad dosyalarınkiyle tutmuyor (`ALIASES`).
- **Koordinatlar:**
  - Dünya kuzey-doğu-aşağıdır.
  - Sahne dosyaları y yukarıdır: kuzey = −z, doğu = x, aşağı = −y (`TO_NED`).
  - Kameranın eksenleri OpenCV'deki gibidir (x sağ, y aşağı, z ileri).
- **Kamera bilgisi:** sanal köprü hello'da kendini `sanal` adıyla tanıtır; istasyon kalibrasyonu
  `kalibrasyon/sanal_1280x720.json`'dan bulur (mini3-01'in iç parametreleri, bozulmasız; gerçek drone'da olduğu gibi
  hello'daki addan, [KALIBRASYON](KALIBRASYON.md)).

### İki algı kipi

- **İdeal** (`kasif.sim.truth.TruthEngine`): motorun (Nested) yerine geçer. Benzetme: cevap anahtarıyla çalışmak.
  - Penceredeki karelerin kimliği kaynağın paket numarasıdır; koşu kaynağın karelerini geçirirken her numaranın köprü
    zamanını not eder (`run._timed`; analiz de bunu kullanır).
  - Sanal köprü her karenin varış anında gerçek kamera pozunu saklar (`SimBridge.truth`).
  - Derinlik sahneden ışın izlenerek çizilir; pozlar pencerenin ilk karesine göredir, Nested'deki gibi.
  - Ekran kartı gerekmez. Otopilotun ve planlayıcının mantığı derinliğin hatası karışmadan sınanır; zincir kopmaz,
    harita kusursuzdur. Nested'in davranışını değil, mantığı sınar.
- **Gerçekçi:** çizilen görüntü Nested'den geçer (ekran kartı süreci); bütün hat gerçek uçuştaki gibi çalışır.

### Koşu (`kasif.sim.run.fly`)

Sanal köprü, istasyon (canlı hat), emniyet bekçisi ve otopilot aynı süreçte çalışır:

1. İstasyon sanal köprüye bağlanır; kalkıştan sonraki fark taraması (gimbal 30° aşağı ve geri; [FARK](FARK.md))
   beklenir.
2. Otopilot ya bir durakta 360 tarama yapar ya da verilen sürede keşfeder ([OTOPILOT](OTOPILOT.md)); dronun gerçek
   yolu 0,5 s'de bir ölçülür.
3. Haritanın her yüzey noktasının sahnenin gerçek yüzeyine uzaklığı ölçülür (`MeshScene.distance`). İstasyonun dünyası
   ilk anahtar karenin kamerasıdır, yönleri kuzey-doğu-aşağı; ilk kare başlangıç yerinde çekildiği için oraya oturur.
4. Uçuş yüksekliğinde bilinen alan (boş ya da dolu hücreler; planlayıcının kesiti) m² olarak verilir; uçuş boyunca
   15 s'de bir ölçülür (kapsama eğrisi): iki kipin "aynı sürede taranan alan"la karşılaştırılması için.
5. Hat durdurulur ve her anahtar karenin hatası, o anın koşullarıyla `kareler.csv`'ye yazılır (aşağıda, "Hatanın
   analizi").

Günlükler ve özet `data/simulasyon/kosular/<an>/` altında: `gercek.jsonl`, `izleme.jsonl` (istasyonun durumu),
`emniyet.jsonl`, `otopilot.jsonl`, `ozet.txt`, `kapsama.csv` (saniye, bilinen alan), `kareler.csv`.

### İstasyonun sim kipi (`kasif.sim.run.station_session`; sahibinin isteği, 2026-12-17)

Sahibi gerçek uçuştan önce aynı istasyonla simülasyonda uçar ("F-16 pilotları gibi"; [SIM_ISTASYONU](../SIM_ISTASYONU.md)).
Pencerede "Sim modu" işaretlenince ([ARAYUZ](ARAYUZ.md)):

1. Oda ve kalkış noktası seçilir (`kasif.sim.rooms`: oda kataloğu, üstten plan, noktanın denetimi: zeminde, çevresi 0,5 m
   boş, üstü en az 2 m).
2. Sanal drone o noktada, yerde, motorları kapalı başlar; sanal köprü aynı süreçte, işletim sisteminin verdiği boş
   kapılarda çalışır. Oturum ona gerçek köprüye bağlanır gibi bağlanır: aynı hat, aynı Nested, aynı emniyet.
3. Pilot klavyeyle kalkar ve uçar ([ELLE_UCUS](ELLE_UCUS.md)) ya da otopilotu başlatır.

- **Karne** (`Scorecard`; durum satırlarının başında): süre, drone'un gerçek yolu, uçuş yüksekliğinde bilinen alan,
  haritanın engel hücrelerinin gerçek yüzeye uzaklığı (ortanca ve %90), sahte engel payı (gerçek yüzeye 20 cm'den uzak
  hücre), çarpışma, zincir kopması. Oyundaki gibi bir geri bildirim; 5 s'de bir ölçülür. Hücreler 8 cm'lik olduğu için
  kaba; anahtar karelerin kesin hataları oturum kapanınca `kareler.csv`'de.
- **3B harita** penceresinde odanın gerçek modeli ve drone'un gerçek yeri de çizilir (`kasif.view3d`): istasyonun
  sandığıyla arasındaki fark gözle görülür.
- **Günlükler:** `data/simulasyon/istasyon/<an>_<oda>/` (gerçek değerler, izleme, emniyet, otopilot, elle uçuş).
### Odalar (`kasif.sim.rooms.ROOMS`)

Yalnız gerçekçi sahneler (sahibinin kararı, 2026-12-18: "ICL gibi başka veri setleri bul … şuanki oluşturduğumuz
haritalardan kurtul"). Kendi kurduğumuz dört yapay oda (kutu, iki oda, doğal dokulu ev, eşyalı büyük oda) 2026-12-19'da
kaldırıldı.

| `--sahne` | Oda | Boyu | Kaynak ve lisans |
|---|---|---|---|
| `icl` | ICL oturma odası | ~5 × 5 m, tavan 2,5 m | ICL-NUIM veri seti (dokusu ve ışığı pişmiş model) |
| `replica` | Replica dairesi | 7 × 13 m, tavan 3 m; salon, hol, merdiven | Meta ReplicaCAD, CC BY 4.0: gerçek bir dairenin sanatçı eliyle yapılmış kopyası |
| `replica_2` | Replica dairesi, 2. yerleşim | aynı daire, eşyaları başka yerde | aynı |
| `sato` | Şato salonu | ~9 × 12 m, tavan 4 m | Habitat'ın test sahnesi, CC BY-NC 4.0: gerçek bir yerin (Skokloster şatosu, kral salonu) taraması, fotoğraf dokulu |
| `avlu` | **Dış:** Mannheim avlusu | 97 × 105 m, üç yanı saray | Mannheim Üniversitesi'nin avlusunun fotogrametri taraması (fhernand), CC BY 4.0 |
| `bahce` | **Dış:** Londra'da duvarlı bahçe | 21 × 85 m; çimen, Roma suru, ağaçlar, patika | Barber Surgeon's Hall bahçesi, 2190 fotoğraftan (artfletch), CC BY 4.0 |
| `koy` | **Dış:** Altburg köyü | 111 × 119 m; 9 ev, çitler, kapılar; %9 yokuş | Yeniden kurulmuş Kelt köyünün drone taraması (Sascha Schmitz, ARGO projesi), CC BY 4.0 |

Dosyalar depo dışında, `data/veri_setleri/` altında; yoksa odanın kartı kapalı görünür. Hepsi kaynağın özetiyle
doğrulandı (SHA-256'nın başı):

| Dosya | Boyu | SHA-256 |
|---|---|---|
| `replicacad/Baked_sc2_staging_00.glb` | 7,7 MB | `2b758ebca567…` |
| `replicacad/Baked_sc1_staging_00.glb` | 5,7 MB | `a0c5c894f13a…` |
| `habitat_test/skokloster-castle.glb` | 38,3 MB | `b14e29e17f5e…` |
| `zenodo_dis/mannheim/mannheim.glb` (Zenodo 10226914) | 177,1 MB | `27c1d114c6d2…` |
| `zenodo_dis/londra/londra.glb` (Zenodo 10356784) | 75,2 MB | `ee412dd9df5c…` |
| `zenodo_dis/altburg/altburg.glb` (Zenodo 10240224) | 37,7 MB | `bf8e8d84dcd7…` |

- ReplicaCAD: `huggingface.co/datasets/ai-habitat/ReplicaCAD_baked_lighting`, `stages_uncompressed/` klasörü (84 yerleşim;
  dördü aynı dairenin farklı düzeni, `sc0…sc3`). Şato: `huggingface.co/datasets/ai-habitat/habitat_test_scenes`.
- Seçilmeyen: aynı kaynaktaki `apartment_1` (gerçek daire taraması, 50 MB): zemini 1° eğik, görüntüsü çok karanlık, bir
  yanı açık kalmış; drone taramanın dışına çıkabiliyor.
- **Şatonun dosyası metre değildi; bunu Nested yakaladı.** İlk ölçümde Nested her şeyi gerçeğin 0,58'inde görüyordu, oysa
  dokusu en gerçekçi sahne oydu. Dosyada 14 sandalyenin oturma yeri 0,76, masa 1,26 m çıktı (gerçekte ~0,48 ve ~0,79): dosya
  1,6 kat büyük. `CASTLE_SCALE` (0,63) ile Nested'in oranı 0,92.
- **Dış mekânlar** (sahibinin isteği, 2026-12-20: "ölçümleri belli olan yüksek kaliteli veriler"; indirme onaylı). Gerçek
  yerlerin taramaları; odadan farkı (`Room.outdoor`): tavan aranmaz, drone'un GPS'i var (hız cetveli doğru), taramanın
  dışında ufka dek düz zemin ve gök, kalkış yeri yokuşta da kabul edilir (çevresiyle aynı yükseklikteyse).
  - Ölçüleri: avlununki metre değildi; OpenStreetMap'teki iki genişlikle (97,3 ve 136,1 m, aralarında %1) `COURT_SCALE`
    0,0604 bulundu. Köyde kapılar 2,1 m, bahçede iki sur kulesinin arası ~62 m: dosyalar metre.
  - **Dokuları küçültülmüş** (arşivin kopyası 1024 × 1024): pikseli bahçede ~5, avluda ~3, köyde ~10 cm. Uzaktan gerçek
    gibi, 2 m'den yakında bulanık; kareli durmasın diye yumuşak okunur. İnce dokuyu gürültüyle tamamlamak denendi:
    Nested düz bakışta düzeldi (avlu 0,63 → 0,77), aşağı bakışta bozuldu (0,77 → 0,55); eklenmedi.
  - Seçilmeyen: Korint'teki Peirene çeşmesi (Zenodo 10325487, 81 MB, lidarla ölçülmüş; dosyası duruyor): en güzel dokulu
    sahne, ama zemini 1 m'lik basamaklı; 1,4 m'de uçan drone'a gidecek yer kalmıyor.
- Dış mekânda ilk uçuşlar (2026-12-20):

  | Brave, gerçek bir yerin sahnesinde | Algı | Süre | En uzak | Yol | Çarpma | Sonu |
  |---|---|---|---|---|---|---|
  | Altburg köyü | İdeal | 4 dk | 7,8 m | 15,6 m | 0 | Başlangıca döndü |
  | Mannheim avlusu | İdeal | 4 dk | 7,8 m | 15,3 m | 0 | Başlangıca döndü |
  | Londra bahçesi | **Gerçek motor** | 5 dk | 9,6 m | 18,0 m | 0 | Başlangıcın 5,0 m yakınında bitti |
  | Şato (oda), brave / curious | İdeal | 5 dk | 8,3 / 7,1 m | 25,7 / 20,3 m | 0 / 0 | Başlangıca döndü |

  Gerçek motorla harita kayıyor (yer hatası ortanca 1,6 m): DURUM, "Gündüz çalışması (2026-12-20)".
- Yeni oda eklemek: `ROOMS`'a bir satır. Dosyanın yukarısı z ise `MeshScene.load(..., z_up=True)`, birimi metre değilse
  `scale=...`. Önce `gercekcilik.py` ile Nested'in oranına bak: 0,8'in çok altındaysa ölçek ya da sahne yanlıştır.

**Nested bu odaları ne kadar doğru görüyor?** (2026-12-19; tek kare, 8 yön × 3 eğim; Nested'in uzaklığı / gerçek, ortanca;
`data\araclar\oda_hiz_20261219\gercekcilik.py`)

| Oda | Hepsi | Aşağı (−35°) | Düz (0°) | Yukarı (+20°) | Gerçeğin %70'inden kısa görülen kare |
|---|---|---|---|---|---|
| Kutu oda (yapay) | **0,54** | 0,77 | 0,35 | 0,54 | %75 |
| İki oda (yapay) | **0,70** | 0,85 | 0,61 | 0,69 | %50 |
| ICL oturma odası | 0,87 | 0,91 | 0,92 | 0,58 | %33 |
| Replica dairesi | 0,82 | 0,94 | 0,85 | 0,69 | %25 |
| Replica, 2. yerleşim | 0,88 | 1,09 | 0,89 | 0,69 | %21 |
| Şato salonu | **0,92** | 1,01 | 0,92 | 0,63 | %29 |

Kutu odada düz bakışta duvar gerçeğin üçte birinde görünüyor; gerçekçi odalarda %85–92'sinde.
- **Kutu oda yalnız testlerde** (`MeshScene.box`; `tests/conftest.py`'deki `box_room` ve `two_rooms`): boyu kesin bilindiği
  için uzaklık, çarpma ve kalkış denetimi santimine kadar sınanır; dosya ve ekran kartı istemez. Haritalamayı ölçmez.

### Hatanın analizi (`kasif.sim.analysis`; Faz 7d)

Simülasyonda gerçek bilinir. Sahibinin kuralı: simülasyonun hata oranları yalnız fikir verir, ama kayıtları tutulur ve
analiz edilir: hata neye göre artıyor, neye göre azalıyor. Benzetme: uçağın kara kutusu ve kazadan sonraki inceleme.

**Kayıt.** Koşunun sonunda her anahtar kare bir satır olur. Koşullar gerçek değerlerden:

- dronun hızı ve kameranın dönüş hızı (yön ve gimbal birlikte): karenin anından önceki ve sonraki gerçek pozdan;
- kameranın eğimi;
- görülen yüzeyin uzaklığı (gerçek derinliğin ortancası) ve en yakın yüzey (her yönde);
- zincirin kareyi bağladığı en yeni çapadan beri gerçek yer ve yön değişimi ("adım").

Hatalar istasyonun kestirdiğinin gerçekten farkı:

- **Adımın hatası:** zincirin kare ile çapası arasında ölçtüğü yer ve yön değişiminin gerçeğinden farkı. Poz grafiği
  ve çapanın kendi hatası karışmaz; zincirin o anki ölçüsüdür. Hızın ve dönüşün etkisi en çok burada görünür.
- **Yerin, yüksekliğin ve yönelimin hatası:** poz grafiğinin son hâlinde (döngülerden sonra) karenin yeri gerçeğinden ne
  kadar uzak. İstasyonun dünyası ilk anahtar kareye oturtulur.
- **Derinliğin hatası:** karenin derinliği (ToF'la ölçeklenmiş, haritaya giden) karenin gerçek pozundan çizilen gerçek
  derinlikle karşılaştırılır (0,2–6 m): göreli mutlak hata, ortanca oran (ölçeğin hatası), orana göre düzeltilmiş hata
  (şeklin hatası) ve gerçek uzaklık dilimlerinde (0,5–1, 1–2, 2–3, 3–4, 4–6 m) hata.

**İnceleme** (`python scripts/simulasyon.py --analiz [KOŞU ...]`): koşular algıya göre (ideal, Nested) gruplanır,
kayıtları birleştirilir; sonuç ekrana ve `data/simulasyon/analiz.md`'ye yazılır:

- Her hata ile her koşulun sıra ilişkisi (Spearman ρ, −1…1): + ise koşul büyüdükçe hata büyüyor. Benzetme: öğrencileri
  boylarına ve notlarına göre ayrı ayrı sıraya dizip iki sıranın ne kadar benzediğine bakmak; doğrusal olmayan ve
  aşırı değerli ilişkileri de yakalar.
- Her koşul dört eşit sayılı dilime bölünür; her dilimde hataların ortancası. ρ bir sayıdır; dilimler ilişkinin
  biçimini gösterir (ör. hata 20°/s'ye kadar sabit, sonra artıyor).
- Derinliğin hatası gerçek uzaklığa göre.

Hız ve dönüş için denetimli koşular: `--donus` otopilotun en yüksek dönüş hızını sahibinin 30°/s sınırı içinde
değiştirir.

### Görselleştirme (`kasif.sim.visual`; sahibinin isteği, soru 9 ve 2026-12-16)

Koşuda drone'un nasıl hareket ettiği ve istasyonun ne "gördüğü". İki adım; çizim koşuyu yavaşlatmasın diye koşudan
sonra. Benzetme: maç kaydı; oyun sırasında kamera kaydeder, yorum sonra çizilir. Çizim parçaları veri setleriyle ortak
(`kasif.visual`; [GORSEL](GORSEL.md)).

- **Kayıt** (`Recorder`; `--gorsel`): yarım saniyede bir anlık görüntü (`kosular/<an>/kayit/`):
  - drone'un son karesi (JPEG), o karenin gerçek kamera pozu ve gerçek derinliği (160 × 90);
  - istasyonun engelleri (üstten görünüş, 8 cm'lik hücreler; yalnız harita değişince) ve bildiği yol, istasyonun
    bildiği son yer;
  - otopilotun, emniyetin ve zincirin durumu.

  Sonunda istasyonun dünyasını sahneye oturtan kayma (ilk anahtar karenin gerçek yeri), gerçek duvarların uçuş
  yüksekliğindeki kesiti (±0,3 m bant) ve kaydın yükü (`meta.json`, `cost_ms`) yazılır.

  Kaydın koşuyu bozmaması gerekir: sanal köprü kareleri aynı süreçte çizer, ağır bir iş kare akışını geciktirirse kayıp
  kare koruması kareleri atar. İlk sürümde bir ICL taramasında 22 kayıp kare oldu (kayıtsız 0): istasyonun üstten
  görünüşü harita her değişince ~1 s sürüyordu (küplerin `np.unique(axis=0)` ile tekilleştirilmesi; düzeltildi, bkz.
  [ISTASYON](ISTASYON.md)) ve engeller her anlık görüntüde sıkıştırılarak yazılıyordu (artık yalnız değişince,
  sıkıştırmasız).
- **Çizim** (`render_all`; `--gorsel` koşudan sonra, `--ciz KOŞU` var olan bir koşu için): her anlık görüntüden iki
  panelli bir kare (`kosular/<an>/gorsel/00000.png` …):
  - solda drone'un gözü; üstünde istasyonun haritasındaki engeller ("sanal duvarlar") gerçek kameradan izdüşürülmüş
    noktalar: renk uzaklığı gösterir (0,5 m kırmızı … 5 m mavi), yakın nokta büyük ve uzaktakinin üstünde. Harita
    doğruysa noktalar gerçek yüzeylerin üstüne düşer, kayıksa yanına. Gerçek yüzeyin 0,3 m'den çok arkasında kalanlar
    çizilmez. (Hücre boyunda yarı saydam kareler de denendi: yakın duvarda bütün görüntüyü tek renge boyadı.)
  - sağda kuş bakışı: gerçek duvarlar ve eşyalar (gri), istasyonun engelleri (kırmızı; ikisi de uçuş yüksekliğinin
    bandında), gerçek yol (yeşil), istasyonun bildiği yol (mavi), drone ve kameranın görüş açısı.

  Kareler sırayla izlenince haritanın oluşması görülür. Videoya çevirmek sahibinin onayıyla (onaylandı, 2026-12-16;
  `data\araclar\gorsel\video.py`, `data\sunum_video\`).
- **Üç boyutlu çizim** (`render_3d`; `--ciz3b KOŞU --sahne SAHNE`; sahibinin isteği, FUEL'in Rviz görüntüsü gibi;
  çizici istasyonun canlı 3B penceresiyle ortak: `kasif.view3d.Renderer`):
  yukarıdan eğik sabit bir bakış (`gorsel3b/`). Sahnenin gerçek modeli tavansız, yarı saydam gri; istasyonun her
  andaki haritası yüksekliğe göre renkli 8 cm'lik küpler (zeminden 2 m'nin üstü kesilir: Nested'in tavanı gerçek
  tavandan alçak çıkabilir, ICL'de 2,3 m); drone'un gerçek yolu ve kameranın görüş konisi. Çizici Open3D'nin
  ekransız çizicisi (Filament, ekran kartında). Filament nesneler değişince ara sıra siyah görüntü döndürüyor (ilk
  denemede karelerin ~%15'i): siyah gelen kare yeniden çizilir. Drone yerinde dururken iki aynı noktalı yol çizgisi
  Filament'i durdurur: yol uzunluğu sıfırdan büyükken eklenir. Kayıt sahneyi saklamaz: `--sahne` koşununkiyle aynı
  verilir.

## Önemli işlevler

- `SimBridge(scene, start, key=..., ports=..., fps=..., lag_ms=..., log=...)`: yayını başlatır; `drone`, `collisions`,
  `frames`, `connected` okunur.
- `Drone.stick`, `aim`, `takeoff`, `land`, `step`, `camera`, `telemetry`.
- `SimBridge.truth`: karenin köprüye varış anı (ms) → gerçek kamera pozu.
- `MeshScene.load(dosya, z_up=False)`, `MeshScene.box(...)` (testler), `view(pose, camera, size)`, `below(point)`, `clearance(point)`,
  `distance(points)`.
- `TruthEngine(scene, truth, camera)`: ideal algı; `truth` paket numarasından gerçek pozu verir; `run(window)`.
- `run.session(...)`: sanal köprü, istasyon (ölçeğin çapalardan taşınması açık; aşağıda, "Bilinen sınırlar") ve
  bekçiyi kurar (`Sim`); `run.fly(scene, start, engine=None,
  duration_s=None, headings=8, folder=...)`: uçtan uca koşu; `run.scan` tek tarama. `Report`: sonuç, bakış, anahtar
  kare, zincirin parçası, döngü, emniyet olayları, haritanın gerçek yüzeye uzaklığı, durak, yol, bilinen alan.
- `analysis.collect(placements, poses, truth, times, scene, camera)`: her anahtar kare için `Sample` (koşullar ve
  hatalar); `write`, `read` (`kareler.csv`); `report(samples)`: inceleme (Markdown); `rho(factor, error)`: sıra
  ilişkisi. `Sim.samples()` hat durduktan sonra çağrılır.
- `icl.read_exr`, `icl.prepare`.
- `scripts/simulasyon.py`: sanal köprüyü 9000 ve 9001 kapılarında başlatır; istasyon `scripts/istasyon.py --canli
  127.0.0.1` ile bağlanır. Köprü anahtarı `kasif.local.toml`'dan okunur.
- `scripts/simulasyon.py --tarama [--ideal] [--yon N] [--donus °/s]` ya da `--kesif DAKİKA [--sahne replica]`: aynı
  süreçte koşu; anahtar gerekmez (köprü kendi anahtarını üretir). Başlangıç yeri odanın tanımında (`rooms.ROOMS`).
  `--yerden` (2026-12-23): drone yerde başlar, otopilot kaldırır, bitince indirir (`run.fly(..., grounded=True)`);
  haritalama canlıdaki gibi drone havada durunca başlar.
- `scripts/simulasyon.py --analiz [KOŞU ...]`: koşuların kayıtlarının incelemesi; koşu verilmezse kaydı olan hepsi.
- `LiveSource.stick` (canlı kaynak; [ILETISIM](ILETISIM.md)): yer istasyonunun sanal çubuk komutu; otopilot kullanır.

## Ayarlar

| Ad | Değer | Neden |
|---|---|---|
| `PHYSICS_HZ`, `TELEMETRY_HZ` | 30, 10 | Fizik adımı; DJI'ın telemetrisi 10 Hz |
| `fps`, `render_scale` | 10, 0,5 | Kare seçici saniyede ~1 anahtar kare alıyor; yarım boyda çizim 50 ms |
| `lag_ms` | 120 | Gerçek uçuşlarda görüntünün gecikmesi 95–190 ms |
| `RESPONSE_S`, `YAW_RESPONSE_S` | 0,35 s, 0,2 s | Dronun komuta yaklaşması (gerçek uçuşla ayarlanacak) |
| `GIMBAL_S`, sınırlar | 1 s, −90…+20° | Köprü gimbali 1 s'de döndürür; sınırlar DroneLink.kt'de |
| `DRONE_RADIUS_M` | 0,15 m | Mini 3'ün pervaneleriyle yarı çapı |
| Başlangıç (ICL) | KDA (−1,9; 0; −1,33) | Odanın açık yeri: yerden 1,2 m, engelden ≥ 1 m (ızgarayla arandı) |
| `DISTANCES_M` | 0,5; 1; 2; 3; 4; 6 m | Derinliğin hatasının uzaklık dilimleri; harita 6 m'den uzağı almaz |
| `MIN_PIXELS` | 200 | Bir uzaklık diliminde daha az piksel varsa o karenin dilimi boş |
| `PARTS`, `MIN_PAIRS` | 4, 8 | İncelemenin dilim sayısı; sıra ilişkisi için en az kare |

Eşikler başlangıç değeridir; gerçek uçuş verisiyle iyileştirilir.

## Hata durumları

- Sahne dosyası yoksa ICL ilk çalıştırmada veri setinden hazırlanır; veri seti de yoksa betik hata verir.
- Köprü anahtarı yoksa betik başlamaz (`scripts/anahtar.py` üretir).
- Bilinmeyen komut (ör. `photo`) "sanal köprüde yok" yanıtıyla reddedilir; drone etkilenmez.
- Sonlu olmayan stick değeri yok sayılır.

## Testler

- `tests/unit/test_sim_drone.py`:
  - komutsuz havada durur;
  - ileri komut yön boyunca, gecikmeyle (3 s'de ~2,65 m);
  - komutlar kırpılır, sanal çubuk kapalıyken etkisiz;
  - eski stick'te durur;
  - gimbal her açıya 1 s'de döner, sınırda kalır;
  - iniş ve aşmadan kalkış;
  - telemetri köprünün mesajı gibi (`protocol.telemetry` kabul eder); ToF kameranın 2,3 cm altından;
  - verilen başlangıç dizisi uçarken değişmez;
  - kameranın eksenleri.
- `tests/unit/test_sim_scene.py`:
  - derinlik tam (duvara 2,5 m, 2,0 m; 45°'de zemin), görüntü desenli, her piksel bir yüzey görür;
  - alttaki yüzey (zemin, kutunun üstü), en yakın yüzey ve birçok noktanın uzaklığı;
  - EXR okuyucu (deneme için yazılan EXR'yi bire bir okur);
  - ICL hazırlığı: adı tutmayan doku eşlenir.
- `tests/unit/test_sim_truth.py`: ideal algı gerçek derinliği (duvara 2,5 m ve 2,0 m) ve pencerenin ilk karesine göre
  gerçek pozları verir; karenin gerçek pozu numarasından bulunur.
- `tests/unit/test_sim_analysis.py`:
  - bilinen hatalarla iki anahtar kare: adım 0,5 m ve 30°, zincirin adımı 10 cm yanlış, yer 5 cm yukarıda, derinlik
    %10 uzun; hız 0,5 m/s, en yakın yüzey zemin (1,2 m); yeni parçanın ilk karesinin adımı ve derinlik hatası yok;
  - adım çapaya göre ölçülür: aradaki şüpheli karenin yanlış yeri sonraki karenin adımına karışmaz;
  - kayıt yazılıp okununca aynı (nan'lar da);
  - sıra ilişkisi az ya da değişmeyen veride hesaplanmaz;
  - inceleme dönüşle büyüyen hatayı ρ'da ve dilimlerde gösterir.
- `tests/integration/test_sim_bridge.py`:
  - canlı kaynak bağlanır, 1280 × 720 görüntü ve telemetri gelir, günlük yazılır; kamera bilgisi hello'daki addan
    (`sanal`) bulunur;
  - gimbal komutu telemetride görünür;
  - bilinmeyen komut reddedilir;
  - sanal çubuk kapalıyken stick etkisiz, açıkken drone ilerler, stick kesilince durur;
  - yer istasyonu gidince sanal çubuk bırakılır;
  - duvara giden drone çarpmadan durdurulur.
- `tests/integration/test_sim_scan.py`: uçtan uca koşu, ideal algıyla: kutu odada tek yönde üç bakış (anahtar
  karelerin kaydı da: yer hatası < 5 cm, derinlik hatası < %5); yerden kalkış, tarama ve iniş; yavaş testlerde tam
  tarama ve iki odada kısa keşif.
  Sonuçlar [OTOPILOT](OTOPILOT.md)'da.
- Uçtan uca deneme (2026-12-14; `data/araclar/simulasyon/uctan_uca.py`):
  - Sanal ICL odasında gerçek istasyon, Nested ekran kartında. Drone yerinde üç gimbal açısında (−30°, 0°, +20°)
    20°/s ile döndü.
  - 60 anahtar kare, motor hatası yok, zincir bir kez koptu.
  - Haritanın gerçek yüzeye uzaklığı ortanca 8,3 cm (%90'ı 24,5 cm); gerçek ICL-NUIM görüntülerinde 9–10 cm. Yalnız
    fikir verir.
- `tests/unit/test_sim_visual.py`: önündeki nokta görüntünün ortasına düşer; istasyonun noktası sahneye (eksenler ve
  kayma); iki panelli kare (sanal duvar, istasyonun engeli, gerçek duvar); gerçek yüzeyin arkasındaki sanal duvar
  çizilmez; kayıt yarım saniyede bir yazar, sonunda meta ve duvarlar, her anlık görüntüden bir kare. Ekran kartında
  (`gpu`): üç boyutlu çizim her anlık görüntüden boş olmayan bir kare.

## 25010

- **İşlevsel uygunluk:** sözleşme 3'ün yer istasyonuna dönük bütün davranışı; bekçiler köprüdeki gibi.
- **Güvenilirlik:** çizim kararlı (Filament'in siyah kareleri yok); çarpışmada drone durdurulur.
- **Test edilebilirlik:** testler ekran kartısız çalışır; gerçek değerler günlükte; her anahtar karenin hatası
  koşullarıyla kayıtlı (analiz).
- **Bakım kolaylığı:** sunucu sahte köprüyle ortak; sahne arayüzü (`View`) değiştirilebilir.

## Bilinen sınırlar

- **Gerçekçilik:**
  - ışık dokuya pişmiş, gölgelendirme ve yansıma yok;
  - bulanıklık, kamera gürültüsü, poz değişimi yok;
  - doku en yakın pikselden okunuyor (kenarlarda basamak).

  Nested'in gerçek odadaki davranışı ancak gerçek uçuşla bilinir.
- **Dinamik:** dronun tepkisi basit bir modeldir; rüzgâr, DJI'ın kendi konum tutması ve kayması yok. Gerçek uçuşla
  ayarlanacak.
- **Sahne:** üç yer, dört yerleşim (yukarıda, "Odalar"). Pencerenin dışında model yok; dış, yönden çizilen
  bir gök ve tuğla duvardır (derinliği yok, veri setinin derinliğinde de pencere boş). ICL'nin pişmiş ışığında tavanın
  köşeleri koyu.
- **İdeal algı** yalnız mantığı sınar: Nested'in hatası, zincirin kopması ve sahte duvarlar orada görülmez.
- **Nested'in ölçeği çizimlerimizde yukarı bakışta kısa** (+20°'de gerçeğin ~%66'sı). Aynı odanın ICL'deki kendi
  görüntülerinde, TUM'da ve ETH3D'nin gerçek tavanında bu yok; nedeni bulunamadı (kenar basamakları, karanlık, en-boy
  oranı, gürültü ve ince doku değil; DURUM, soru 11). Bu yüzden simülasyonun istasyonu ölçeği çapalardan taşır
  (sahibinin kararı, 2026-12-15; [OLCEK](OLCEK.md), madde 7); canlı hatta bu ayar kapalı. Simülasyon gerçek hattan bu
  kadar ayrılır. Nested çizimlerimizde arada bir pencereyi bozuk veriyor (ICL'de 136° yönünde yukarıdan düze geçişte
  yeni kare çapalarından %30 kısa); taşıma bu hatayı ToF'un düzelttiği birkaç kare boyunca taşır. Kameranın dikey
  görüşü 41°: ToF ölçeği yalnız aşağı bakışta ölçebiliyor. Nested'in yukarı bakışta yönü de daha sık şaşıyor (+20°'de pencerelerin %6'sında > 5°; ETH3D'nin
  gerçek tavanında da %8): bu düzeltilmedi.
- Open3D'nin ekran kartı çizicisi (Filament, Vulkan) bu bilgisayarda çizimlerin yaklaşık yarısında tamamen siyah
  kare döndürdü (2026-12-14). Bu yüzden ışın izleme kullanılıyor.
