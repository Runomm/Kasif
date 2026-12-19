# Döngü kapama (`kasif.loop`, Faz 5b)

## Ne için

Kalkış tahtası sisteme girdi olarak kullanılmadığı sürece kaymayı düzelten tek parça budur (PLAN, "Döngü kapama"). Drone
daha önce gördüğü bir yere dönünce bunu tanır, Nested'le doğrular ve poz grafiğiyle ([POZ_GRAFIGI](POZ_GRAFIGI.md))
biriken kaymayı bütün yola dağıtır; alt haritalar ([ALT_HARITA](ALT_HARITA.md)) yeni yerlerine kaydırılır. Karar 0012:
Map2SLAM'in yöntemi, göz olarak Nested.

```mermaid
flowchart TD
    A["Yeni anahtar kare: parmak izi (Nested'in metrik kolundan)"] --> B["Eski karelerle karşılaştır: en benzer 3 aday"]
    B --> C{"Yeterince eski, bakışı yakın, benzer mi?"}
    C -- hayır --> X1["Bırak"]
    C -- evet --> D["Nested'e 2 karelik pencere: göreli poz"]
    D --> E{"Derinlik, yön, dikey, kayma sınırı tutuyor mu? 0,5 m'den çok taşıyorsa: harita ne diyor?"}
    E -- hayır --> X2["Reddet (nedeni kaydedilir)"]
    E -- evet --> F["Döngü yayı: kırılabilir"]
    F --> G["Poz grafiğini çöz (GNC-TLS)"]
    G --> H["Alt haritaları kaydır"]
```

## Girdi ve çıktı

- **Girdi:** zincirin yerleştirdiği kare (`Placement`), karenin kendisi (RGB), o anın telemetrisi (`Clues`: gimbalin
  yönü, kaba yer değişimi, barometre, ToF), zamanı (s); zayıf ve köprü karesi işareti. Motorun parmak izleri
  (`Result.fingerprints`: kare başına 1024 sayı, birim uzunlukta).
- **Çıktı:** poz grafiği (`Loops.graph`) ve karelerin dünyadaki pozu (`Loops.poses`; kameradan dünyaya, metre);
  her adayın doğrulaması (`Event`: benzerlik, hüküm, derinlik tutarlılığı, yön ve dikey farkı, istenen düzeltme,
  süre); her çözümün özeti (`Solution`). `add` grafik çözüldüyse True döner: alt haritalar kaydırılmalı.

## Nasıl çalışır

Benzetme: odada dolaşırken "burayı daha önce görmüştüm" deyip o anki tahmini düzeltmek.

**Poz grafiğinin kurulması.** Zincirin her şüphesiz karesi bir düğüm. Dünya, ilk anahtar karenin kamerası; yönleri
gimbalinki (uçuşta kuzey-doğu-aşağı). Yaylar:
- zincir: yeni karenin her çapaya göre yeri. Birini çıkar'ın suçladığı çapa sayılmaz. İki çapanın ölçümü aynı
  pencereden geldiği için bağımsız değil: bilgi ikisine bölünür. Belirsizlik: yerde 2 cm + adımın %10'u (Nested'in
  ölçeği pencere pencere oynuyor), yönde 0,5°.
- parça köprüsü: zincir koptuğunda yeni parçanın ilk karesi telemetriyle bağlanır ([ZINCIR](ZINCIR.md)); gevşek yay
  (30 cm, 3°). Yalnız kayıt motorunda (`Settings.bridge`). Canlı motorda (istasyon) kopan zincir yamanmaz: yeni
  parça bir döngüyle eski haritaya bağlanana kadar haritaya girmez (sahibinin kararı, 2026-12-13).
- çapalar (`Settings`): yükseklik (ToF zemini ölçtüyse, yani ölçek ölçümü kabul etti ve barometre "altta eşya" demiyor: `Placement.floor`; tek
  zemin; sahibinin kararı; açık), yön (pusula; sahibinin isteğiyle denendi; kapalı), eğim (yerçekimi; öneri;
  kapalı). 31 Ekim'deki ölçümleri FAZ5B'de, "Çapalar".

**Ne zaman aranır** (2026-12-19): kare önce grafiğe eklenir (`attach`) ve haritaya çizilir; arama (`search`) boş vakitte,
her adımda bir aday, en yeni kareden başlayarak yapılır. Arama ~1 s sürüyor; önce yapılınca kare haritaya o kadar geç
giriyordu ([ISTASYON](ISTASYON.md)). Geride kalınırsa yalnız son 4 karenin araması bekletilir. `add` ikisini art arda yapar
(kayıttan işlerken).

**1. Tanıma.** Parmak izi, Nested'in metrik kolunun (ViT-L) son katmanındaki sınıf işareti. O kol kareleri tek tek
işler: iz pencereden bağımsızdır ve her pencerede zaten hesaplanıyor (kanca; ek hesap yok). İzlerin hepsinde büyük
bir ortak bileşen var (benzerlikler 0,95–1,00 arasına sıkışıyor); bu uçuşun izlerinin ortalaması çıkarılınca benzerlik
ayırt edici oluyor. Aday:
- aynı zincir parçasındaysa en az 30 s önce çekilmiş (yakın geçmiş zincirle zaten bağlı); kopan zincirin öbür
  parçasındaki kare beklemeden aday olur (sahibinin kararı, 2026-12-14);
- gimbale göre bakışı yeni kareninkine 45°'den yakın (sıçrama kuralı: Nested daha genişte çöker);
- zayıf ve köprü karesi değil (bulanık ya da karanlık kare güvenilir ölçüm vermez);
- benzerliği 0,4'ü geçen en benzer 3 kare.
Kabul edilen bir döngüden sonra 3 anahtar kare döngü aranmaz (sınırlı sıklık).

**2. Doğrulama.** Yeni kare ve aday, 2 karelik bir pencereyle Nested'e gider (kalibrasyonla; ToF'un ölçeğiyle
çarpılır; ölçek taşınıyorsa çarpan iki karenin dayanağından: [OLCEK](OLCEK.md), madde 7). Göreli poz buradan. Denetimler, sırayla:
- **derinlik** (Map2SLAM'in denetimi): her karenin derinliği öbürüne izdüşürülür; izdüşen derinliği öbürünün o
  pikseldeki derinliğini %10 içinde tutan piksellerin, karenin geçerli bütün piksellerine payı iki yönde de %40'tan
  çok olmalı (en az 50 piksel). Payda bütün pikseller: örtüşme az olan döngü de zayıf kanıt sayılır.
- **yön:** göreli dönüş gimbalinkini 10° içinde tutmalı. Pusula zincirin kaymasından bağımsızdır: yanlış eşleşen iki
  yer çoğunlukla farklı yönlere bakar.
- **dikey:** yükselme barometreninkini ya da ToF'unkini 30 cm içinde tutmalı (tanık yoksa denetim yok).
- **kayma sınırı:** döngünün istediği düzeltme (grafiğin o anki tahminiyle ölçümün farkı) aradaki yolun olası
  kaymasını aşamaz: 0,5 m + yolun %25'i (zincirin kayması veri setlerinde yolun %5–24'ü).
- **harita** (2026-12-19; `_settles`): yeri 0,5 m'den çok taşıyan döngü çevredeki eski karelere sorulur. Yeni kare önce
  döngünün koyduğu yere, sonra şimdiki yerine konur; her birinde en yakın 8 eski kareyle karşılaştırılır (`_fit`): gördüğü
  yüzeylerin kaçını onlar da aynı yerde görmüş, kaçının arkasını görmüş (orası onlar için boş). Döngünün yeri daha iyi
  uyuşmuyorsa döngü reddedilir.
Bu denetimler düz bir duvara paralel kaymayı yakalayamayabilir: derinlik değişmez (testte görüldü). O zaman son kat
devreye girer.

**Neden haritaya da soruluyor?** İlk dört denetim yalnız iki kareye bakar; birbirinin eşi iki yeri ayırt edemez. Benzetme:
otelin ikinci katında asansörden inip üçüncü kattasın sanmak; kapılar aynı, ama koridorun ucundaki pencere yerinde değil.
Şatoda iki eş pencere bölmesi karıştı: istasyon yerini bir anda 2,2 m yana taşıdı ve başka bir döngü düzeltene dek 34 saniye
yanlış bildi (2026-12-19; 41 simülasyon uçuşunda bir kez). Olay yeniden üretildi (`sato_20261219\yanlis_yakala.py`):

| | Döngünün yerinde uyum | Şimdiki yerinde uyum | Hüküm |
|---|---|---|---|
| Şatodaki yanlış döngü (gerçek hatası 2,9 m; eski dört denetimden geçiyor) | 0,89 | 0,98 | reddedilir |
| Bir önceki karenin aynı yanlışı (2,7 m) | 0,79 | 0,98 | reddedilir |
| Gerçek uçuşun en büyük doğru düzeltmesi (0,76 m) | 0,87 | 0,37 | kabul |
| 121 doğru döngü, kare bilerek 0,7–3 m kaydırılınca | 0,97 | 0,52–0,75 | %97–98'i kabul |

Kopmuş parçanın karesinde "şimdiki yer", bağlı son kareden beri telemetrinin yer değişimidir (`_believed`): zincir
koptuğunda yanlış yere bağlanmak da aynı soruyla önlenir.

**İnceltme denendi ve kaldırıldı** (sahibinin kararı, 2026-12-13): Nested'in ölçümünü ICP'yle inceltmek veri
setlerinde döngünün ölçüm hatasını 3 kat büyüttü (EuRoC 8–12 → 31–33 cm), yolun hatası kötüleşti (FAZ5B).

**3. Düzeltme.** Döngü, poz grafiğine kırılabilir yay olarak eklenir (belirsizlik: 3 cm + adımın %10'u, 1°); grafik
çözülür. GNC-TLS, öbür döngülerle ve zincirle çelişen döngüyü atar ("grafik" hükmü). Alt haritalar sonra kaydırılır
(çağıran yapar: `kasif.replay`, `kasif.datasets`).

Üç katın gerekçesi (Map2SLAM'in ölçümü): doğrulamasız döngü kapama, hiç kapamamaktan kötü (KITTI'de 15 m'ye karşı
72 m). Bizde de görüldü: doğrulama kapalıyken birbirini tutan iki yanlış döngü GNC'yi de geçiyor, yol 0,5 m kayıyor
(test).

Seçilmeyenler:
- **Map2SLAM'in parmak izi başlığı** (SALAD): LingBot'un işaretleriyle eğitilmiş, GPL-3.0.
- **Ana kolun (ViT-G) işaretleri:** 13. katmandan sonra pencerenin kareleri birbirine karışıyor (iz pencereye bağlı
  olurdu); 11. katman deneyde zayıftı (ilk 1'de %59, metrik kolun son katmanı %72).
- **Kümeleme tabanlı toplama (VLAD):** eğitimsiz kelime dağarcığı ister; sınıf işareti ve GeM yetti.

## Önemli işlevler

- `Loops.add(placement, image, clues, seconds, weak, bridge)`: grafiğe ekler, döngü arar, bulursa çözer.
- `Loops.poses`: ilk kareye bağlı düğümlerin dünyadaki pozu (alt haritalara bu verilir).
- `Loops._candidates`, `Loops._verify`: tanıma ve doğrulama (yukarıda, 1 ve 2).
- `agreement_share(result)`: iki yönlü derinlik tutarlılığı.
- `NestedEngine._catch` ([MOTOR](MOTOR.md)): metrik kolun son katmanına takılan kanca; parmak izi.

## Ayarlar

| Sabit | Değer | Etkisi |
|---|---|---|
| `LOOP_AGE_S` | 30 s | Aynı parçadaki aday en az bu kadar eski (karar 0012; öbür parçadaki beklemez, 2026-12-14). Veri setlerinin kısa dizilerinde döngü çıkmaz. |
| `VIEW_DEG` | 45° | Adayın bakışı (gimbal) yeni kareye bu kadar yakın. |
| `CANDIDATES`, `SIMILARITY` | 3, 0,4 | En benzer kaç aday doğrulanır; ortalaması çıkarılmış izlerin benzerlik eşiği. |
| `DEPTH_AGREE`, `AGREE_SHARE`, `AGREE_PIXELS` | %10, %40, 50 | Derinlik tutarlılığı (Map2SLAM). |
| `LOOP_TURN_DEG`, `LOOP_CLIMB_M` | 10°, 0,3 m | Yön ve dikey denetim. Yönünki sahibinin kararıyla 10° (2026-12-13): 5°'te D uçuşunun doğru döngüleri 8,5–9,3°'de eleniyordu; 10°'de başa dönüş 1,87 → 0,60 m. Veri setlerinde doğru döngülerin farkı en çok 2,4°. |
| `DRIFT_M`, `DRIFT_SHARE` | 0,5 m, %25 | Kayma sınırı. `DRIFT_M`'den çok taşıyan döngü haritaya sorulur. |
| `FIT_FRAMES`, `FIT_M`, `FIT_FACING` | 8, 4 m, 60° | Haritaya uyum: karşılaştırılan eski kareler. |
| `FIT_STEP`, `FIT_POINTS`, `FIT_LEAST` | 4, 300, 0,9 | Derinliğin seyrekliği; hüküm için en az ortak nokta; çevresinde eski kare olmayan yerin uyumu. |
| `LOOP_GAP` | 3 | Kabul edilen döngüden sonra bu kadar anahtar kare döngü aranmaz. |
| `CHAIN_*`, `LOOP_*`, `BRIDGE_*` | 2 cm + %10, 0,5°; 3 cm + %10, 1°; 30 cm, 3° | Yayların belirsizliği. |
| `HEIGHT_M`, `YAW_DEG`, `TILT_DEG` | 5 cm, 3°, 0,5° | Çapaların belirsizliği. |
| `Settings` | search, verify, robust, height, bridge açık; yaw, tilt kapalı (istasyonda bridge kapalı) | Karşılaştırma için açılıp kapatılır. |

Eşikler başlangıç değeri (sahibinin sözü, 2026-12-07); veriyle iyileştirilir.

## Hata durumları

- Parmak izi gelmeyen kare (motor vermiyorsa; ör. eski bir motor) aday olmaz ve döngü aramaz.
- Yeri ilk kareye bağlı olmayan yeni karede (köprüsüz parça) kayma sınırı ve harita denetimi telemetrinin yer değişimiyle
  yapılır; telemetri de yoksa ikisi atlanır. Döngü o parçayı grafiğe bağlar.
- Doğrulama penceresinin süresi zincirin bütçesine eklenir. Faz 6'da ayrı iş parçacığına alınmadı: OpenBLAS
  düzeltmesi ve poz grafiğinin seyrek çözümüyle 31 Ekim'de döngü adımı en çok ~2 s ([ISTASYON](ISTASYON.md));
  uzun oturumda grafikle uzar (1000 anahtar karede 10,5 s; FAZ6A).

## Testler

`tests/unit/test_loop.py` (sahte motor; her pencerede yeni kare 0,5° dönük: zincir her adımda kayar):
- yörünge bir tur dönüp başa gelince döngü bulunur, doğrulanır (derinlik, yön, kayma) ve grafik çözülür; dönme
  kayması %60'tan çok azalır;
- aday kuralları: yaş (100 s'de döngü yok), sınırlı sıklık (iki döngü arası en az 3 kare), zayıf kare aday ve sorgu
  olmaz;
- yaş kuralı yalnız aynı parçada (sahibinin kararı, 2026-12-14), her durum ayrı: aynı parçada 5 s önceki aday değil,
  tam 30 s ve 40 s önceki aday; öbür parçada 5 s ve 40 s önceki aday;
- **kopan zincir genç bir döngüyle bağlanır:** canlı motorda (köprü yok) zincir bir sıçramada kopar, drone geri döner;
  yeni parça 30 s'den yeni bir eski kareye bağlanır, bütün kareler haritaya girer ve gerçeğe 5 cm içinde oturur; aynı
  parçanın yeni kareleri denenmez;
- **bilerek yanlış döngü:** Nested 1 m kaymış göreli poz verirse hiçbir döngü kabul edilmez (derinlik, kayma sınırı
  ya da GNC); doğrulama kapalıyken yanlış döngüler grafiğe girer, yol 30 cm'den çok kayar;
- **büyük sıçrama haritaya uymalı** (`test_a_big_jump_must_fit_the_map`): yeri doğru karede 1,5 m yana taşıyan döngü
  tutmaz, yeri gerçekten kaymış karede doğru döngü tutar; kopmuş parçada şimdiki yer telemetriden;
- yön sınırı ayardan (`Settings.turn_deg`): 0,1°'de bütün döngüler "yön"le reddedilir;
- aynı karenin iki kopyasında derinlik tutarlılığı tam;
- çapalar grafiğe girer: ToF zemini ölçtüyse yükseklik (ToF + 2,3 cm), yön ve eğim ayarla.

Yaş kuralının değişikliği veri setlerinde de sınandı (2026-12-14; eski ve yeni kod, `veri_testi.py --zincir --dongu`):
ETH3D kidnap_1, large_loop_1 ve camera_shake_1'de döngü sayısı, yolun hatası ve yön hatası aynı; yanlış döngü yok.
kidnap_1'de yeni kural daha çok aday denedi (doğrulama 1 s'den 5 s'ye), hiçbiri kabul edilmedi.

`tests/integration/test_nested.py`: parmak izi kare başına birim vektör; aynı karenin izi farklı pencerelerde aynı;
komşu kareler uzak kareden benzer. `tests/integration/test_loop_nested.py` (gerileme koruması): TUM fr1 room'da
döngüsüz ve döngülü grafik; döngülüde en az 3 döngü, yanlış yok, ATE döngüsüzünkünden küçük ve 10 cm'nin altında
(ölçülen 11,5 → 8,0 cm).

Veri setlerinde ve kendi uçuşlarımızda: [VERI_TESTI](VERI_TESTI.md) (`--dongu`), `scripts/harita.py`; sonuçlar
aşağıda ("Ölçüm") ve FAZ5B'de.

## Ölçüm

**Parmak izi** (2026-12-10; `data\araclar\faz5_20261210\parmak_izi.py`, sonuç `parmak_izi_sonuc.json`): bütün veri
seti dizilerinin anahtar kareleri (karanlıklar hariç); "aynı yer": gerçekte 1 m ve 30° içinde; aday en az 10 s önce.

| İz | İlk 1'de | İlk 5'te |
|---|---|---|
| Metrik kol, 17. katman, GeM | %75 | %91 |
| Metrik kol, 23. katman, sınıf işareti (seçilen) | %72 | %90 |
| Metrik kol, 11. katman | %59 | — |
| Ana kol (ViT-G), 11. katman | %51–59 | — |

Seçilen iz, ortalaması çıkarılınca (uçuşun o ana kadarki izleriyle) ve eşik 0,4'te: aranan yer ilk 3 adayda %79,
sorgu başına 1,7 doğrulama. Doğru ilk adayın benzerliği ortancası 0,76, yanlışınki 0,41 (ortalama çıkarılmadan
0,99 ve 0,97: ayırt edilemiyordu).

**Veri setleri** (2026-12-10; `veri_testi.py --zincir --olcek --dongu --harita`, sonuç
`data\veri_testi\20261210_043752\zincir.json`): yolun konum hatasının (ATE) ortancası döngüden önce ve sonra:
EuRoC 45,6 → 23,9 cm (166 döngü), ETH3D 22,5 → 11,1 (6), ICL-NUIM 10,7 → 9,7 (3), TUM 9,8 → 8,1 (16). EuRoC dışında
yanlış döngü yok; EuRoC'ta 15 döngünün ölçümü gerçekten 30 cm ya da 5°'den çok ayrı (kaba ölçüm). Ayrıntı FAZ5B'de.

**Kendi uçuşlarımız:** FAZ5B'de (31 Ekim: çift duvar ve zemin; D: dış mekânda döngü kurulamadı).

## 25010

- **İşlevsel uygunluk (doğruluk):** döngüden önce ve sonra yolun konum hatası (ATE) ve haritanın doğruluğu (FAZ5B).
- **Güvenilirlik (hata toleransı):** yanlış döngü testi (birim ve veri setlerinde gerçeğe göre yanlış döngü sayısı).
- **Performans verimliliği:** doğrulama aday başına 2 karelik pencere (~0,3 s); parmak izi ek hesap istemiyor.

## Bilinen sınırlar

- Veri setlerinde gimbal kusursuz (gerçek yön): yön denetimi orada olduğundan güçlü. Kendi uçuşlarımızda pusula iç
  mekânda sapabilir.
- Düz bir duvara paralel kayma derinlik denetiminden geçebilir; kayma sınırı ve GNC yakalıyor (testte üçü birlikte).
- Doğrulama canlıda zincirle aynı motoru kullanıyor (ayrı iş parçacığı yok; yukarıda).
- Döngü aynı parçada yalnız 30 s'den eski karelere kurulur: küçük bir odada hızlı dönülen yer o süre dolmadan döngü
  olamaz (zincir zaten bağlı).
