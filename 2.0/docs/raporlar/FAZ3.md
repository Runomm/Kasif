# Faz 3 raporu: Konum

- **Tarih:** 2026-12-02 – 2026-12-07
- **Dal:** `claude/kasif-project-continuation-feb56e` (2026-12-05'e kadar `claude/droneharitalama-devam-cbdb18`)
- **Commit:** dalın son commit'i (git log); `main`'e birleştirme ve GitHub'a gönderim sahibinin onayını bekliyor.

## Ne yapıldı

Faz 3 sisteme "nerede olduğunu" öğretti. Faz 2'nin Nested motoru birkaç karenin birbirine göre yerini veriyordu;
Faz 3 bu pencereleri uçuşun bütün yoluna ekledi ve bunu gerçek konumu bilinen veri setlerinde ölçtü. Yolda kameranın
kalibrasyonu yeniden çekildi, hangi karenin motora gideceğini seçen kare seçici yazıldı, karanlığa ve hatalı pencereye
karşı denetimler kondu, kalkış tahtası gerçek değer veren bir ölçü aleti oldu.

```mermaid
flowchart LR
    kaynak["Kaynak (Faz 1): kareler + telemetri"] --> secici["Kare seçici: net, karanlık değil, yeni bakış"]
    secici -- "anahtar kare + telemetri" --> zincir["Pencere zinciri: sıçrama kuralı, çapalar"]
    kalib["Kalibrasyon: odak ±%10 kırpma"] -.-> motor
    zincir --> motor["Nested (Faz 2)"]
    motor --> zincir
    zincir --> denetim["Denetimler: ortak kare, yön, dikey; birini çıkar"]
    denetim --> yol["Yol: güvenilir / şüpheli; parça köprüsü"]
    yol --> harita["Harita (Faz 4)"]
    tahta["Kalkış tahtası: gerçek değer"] -.-> olcum["Ölçüm"]
    veri["Veri setleri: TUM, ETH3D, EuRoC"] -.-> olcum
    yol -.-> olcum
```

1. **Kamera kalibrasyonu** ([KALIBRASYON](../bilesenler/KALIBRASYON.md)): 2 Aralık'ın çekimi bükük karton tahta yüzünden
   geçersiz çıktı (çekül denemesiyle bulundu); 3 Aralık'ta kâğıt düz bir yüzeye bantlanıp yeniden çekildi. Odak
   963,0 px, hata 0,18 px (doğrulama 0,19 px), kapsama %92, yatay görüş 66,6°, bozulma küçük.
2. **Çekim penceresi** ([CEKIM](../bilesenler/CEKIM.md)): gimbal düğmeleri, kayıt, tahta denetimi, canlı konum, ToF,
   barometre ve uçuş kipi; kalibrasyon ve dış mekân denemeleri onunla çekildi.
3. **Kare seçici** ([SECICI](../bilesenler/SECICI.md); karar 0011): bakış 30°/s'den hızlı dönerken kare alınmaz; yeni
   anahtar kare 15° bakışta, 0,4 m yatayda, 0,3 m dikeyde; 0,4 s içinde en net kare; 2 s iyi kare yoksa zayıf kare;
   karanlık kare (parlaklık < 25) alınmaz. Anahtar kare telemetriden kaba yer değişimini de verir (zincirin köprüsü
   için).
4. **Kamera bilgisi Nested'e** ([MOTOR](../bilesenler/MOTOR.md), "Kamera bilgisi verilirse"): dört yol ölçüldü; sahibi
   kırpmayı seçti: Nested'in odağı kalibrasyonun ±%10'u içine kırpılır (yere dik bakışta Nested odağı %42 büyük
   buluyordu; normal bakışta en çok %4 sapıyor).
5. **Veri testi** ([VERI_TESTI](../bilesenler/VERI_TESTI.md)): TUM RGB-D'nin 14, ETH3D SLAM'in 15 ve EuRoC MAV'ın 6
   dizisi (EuRoC okuyucusu `kasif.euroc`). TUM fr1/fr2'nin ve EuRoC'un kareleri bozulması giderilerek okunur.
6. **Karanlık ve az ışık** (`kasif.darkness`; VERI_TESTI): gerçek karanlık karelerle ve karartılmış aydınlık karelerle
   ölçüldü: Nested parlaklık 10'un altında çöküyor, 15'ten yukarı sağlam; seçicinin eşiği 25.
7. **Pencere zinciri ve sağlamlık** ([ZINCIR](../bilesenler/ZINCIR.md); karar 0011): canlı katman (3 kare), sıçrama
   kuralı, ortak kare, yön ve dikey denetimleri, birini çıkar, şüpheli kare, yeni parça ve telemetri köprüsü.
8. **Kalkış tahtası ölçü aleti olarak** ([TAHTA](../bilesenler/TAHTA.md)): kameranın tahtaya göre yeri; durma, başa
   dönüş, ToF farkı.
9. **Dış mekân denemeleri** (4 Aralık, C ve D; sahibinin uçuşu): DJI'ın konum tutması, ToF ve barometre tahtaya göre,
   Nested'in ölçeği, başa dönüş rotası.
10. **Kapının iki GPU testi** ortamdan bağımsız oldu (yeniden başlama soğuk ve sıcak ölçüldü; taşma testi kartta yer
    tutarak kendi taşmasını kuruyor).

## Bileşenler ve önemli işlevler

| Bileşen | Önemli işlevler | Belge |
|---|---|---|
| Kalibrasyon (`kasif.calibration`) | `views`, `select`, `calibrate`; `place` (kameranın tahtaya göre yeri); `find` (drone ve boya göre dosya) | [KALIBRASYON](../bilesenler/KALIBRASYON.md) |
| Çekim penceresi (`kasif.capture`) | `Watch.look` (tahta, eğiklik, duruş), kayıt düğmeleri | [CEKIM](../bilesenler/CEKIM.md) |
| Kare seçici (`kasif.selector`) | `Selector.push`, `finish`; `_judge` (dönüş, karanlık, netlik), `_cause`; `brightness`; `Keyframe.moved` | [SECICI](../bilesenler/SECICI.md) |
| Nested motoru, kamera kırpması (`kasif.nested`) | `clamped` (odak ±%10) | [MOTOR](../bilesenler/MOTOR.md) |
| Pencere zinciri (`kasif.chain`) | `Chain.add`; `choose` (sıçrama kuralı), `locate`, `_recheck` (birini çıkar), `_climb` (dikey), `_bridge` (parça köprüsü); `clues` | [ZINCIR](../bilesenler/ZINCIR.md) |
| Kalkış tahtası (`kasif.board`) | `sightings`, `hover`, `shift`, `tof_offset`; `scripts/tahta_olc.py` | [TAHTA](../bilesenler/TAHTA.md) |
| Veri testi (`kasif.datasets`) | `run` (pencereler), `chains` (zincir), `chain_score`, `telemetry`, `heights`; `scripts/veri_testi.py` | [VERI_TESTI](../bilesenler/VERI_TESTI.md) |
| TUM ve EuRoC okuyucuları (`kasif.tum`, `kasif.euroc`) | `tum.load(undistort=True)`, `undistorted` (pikselleri kare); `euroc.load`, `camera_truth` | [VERI_TESTI](../bilesenler/VERI_TESTI.md) |
| Karartma (`kasif.darkness`) | `darken` (karanlık, kazanç), `Darkened` | [VERI_TESTI](../bilesenler/VERI_TESTI.md) |
| Değerlendirme (`kasif.evaluation`) | `umeyama`, `trajectory_errors` (ATE), `drift_errors` (kayma) | [KALITE_TESTI](../bilesenler/KALITE_TESTI.md) |

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | temiz |
| Biçim (`ruff format --check`) | temiz |
| Tip (`mypy --strict`) | temiz (31 dosya) |
| Testler (birim / entegrasyon / ekran kartı) | 397 test geçti |
| Kapsam | %98,80 (eşik %90) |

Yeni testler: zincir (16), EuRoC (5), tahta (3), değerlendirme (2), veri testi (4), seçici (yer değişimi);
zincirin gerçek Nested'le entegrasyon testi (TUM fr1 desk'in ilk 12 anahtar karesi).

## Ölçümler (25010)

| Ölçü | Değer | Eşik | Sonuç |
|---|---|---|---|
| Kalibrasyon hatası | 0,18 px (doğrulama 0,19 px), odak 963,0 px | — | Rapor ([KALIBRASYON](../bilesenler/KALIBRASYON.md)) |
| Veri setlerinde konum hatası (zincir, ATE) | TUM masa/ofis 7,1 cm, ETH3D 14,6 cm, EuRoC 53,7 cm (ortancalar) | Taban çizgisi | Bağlandı (Faz 3); tablo aşağıda |
| Ölçek düzeltilince ATE | TUM masa/ofis 4,8 cm, ETH3D 7,5 cm, EuRoC 38,0 cm | — | ToF'un hedefi |
| Kayma (1 m'de) | TUM masa/ofis %4,9, ETH3D %7,4, EuRoC %18,7 | Taban çizgisi | Bağlandı |
| Başa dönüş hatası (kendi uçuşumuz, D) | 36 m'de yatayda 1,86 m (%5,2), dikeyde 22 cm | Taban çizgisi | Bağlandı |
| 3 karelik pencere süresi | Uçuş kareleriyle bütçe testi geçti; veri setlerinde ortanca 0,68 s (4:3 kare) | ≤ 0,7 s (p95) | Geçti (uçuş karesi) |
| Yeniden başlama (çökmeden sonra) | 8,6–9,1 s | ≤ 10 s | Geçti |
| Kapsam, uyarı | %98,80; ruff ve mypy 0 uyarı | ≥ %90; 0 | Geçti |
| Belgeli bileşen | %100 (ZINCIR, TAHTA yeni; VERI_TESTI, SECICI güncel) | %100 | Geçti |

Küme özetleri (ortanca; parantezde en küçük–en büyük):

| Küme | Dizi | Yol (m) | ATE (cm) | Ölçek | Ölçekli ATE (cm) | Kayma (%/m) |
|---|---|---|---|---|---|---|
| TUM: masa, oda, ofis | 8 | 8,7 (4,3–21,2) | 7,1 (1,4–15,4) | 1,06 (1,01–1,14) | 4,8 (0,8–15,3) | 4,9 (1,0–6,8) |
| TUM: zor (yer, yerinde dönüş, döngü, uzak düzlem) | 6 | 5,0 (1,3–10,8) | 35,1 (3,4–94,3) | 1,16 (0,64–3,14) | 5,7 (2,9–12,4) | 20,0 (7,4–68,8) |
| ETH3D | 7 | 11,4 (3,4–28,5) | 14,6 (3,8–46,0) | 1,00 (0,72–1,13) | 7,5 (3,8–26,1) | 7,4 (3,7–27,3) |
| EuRoC (drone) | 6 | 72,2 (32,7–82,6) | 53,7 (40,5–62,6) | 1,18 (1,13–1,30) | 38,0 (30,1–52,1) | 18,7 (14,1–23,6) |

## Plandan sapmalar

- **Arka plan katmanı (6 kare) ve uçuş sonrası katman yazılmadı.** Faz 2'de 3, 4, 6 ve 8 karelik pencereler konumda
  neredeyse aynıydı; büyük pencerenin kazancı haritada beklenir. Sahibinin sorusu (pencere boyu ve haritanın ayrıntısı)
  Faz 4a'da ölçülecek; arka plan katmanı o ölçüme göre yazılır (öneri; sahibinin kararı).
- **Poz grafiği (bütün pozların birlikte iyileştirilmesi) yazılmadı.** Zincir her karenin yerini ve pencerelerin
  sonuçlarını tutuyor; birlikte iyileştirmenin anlamlı olduğu yer döngü kapama (Faz 5). Öneri: Faz 5'e.
- **ToF'la ölçek düzeltmesi yazılmadı** (karar 0011; DURUM, Faz 3 madde 3). Taban çizgisi ölçek hatasını ölçtü
  (dizilere göre %0–15; EuRoC'ta %13–30); düzeltme Nested'in zeminden bulduğu kamera yüksekliğini ister, zemin Faz 4a'nın
  haritasından çıkar. Öneri: Faz 4a'nın ilk işi.
- **Hız ve yatay denetimler yazılmadı.** Hız denetimi karenin zamanını ve drone'un o andaki en yüksek hızını, yatay
  denetim duruşun bilinmesini ister (köprü kumanda çubuklarını ve DJI'ın konum kaynağını henüz okumuyor). Öneri: Faz 6,
  köprü bunları okuyunca.
- **IMU (koşullu):** koşul doğmadı; gimbal ve telemetri yetti.
- **TartanAir V2:** paket 2, Faz 4'te.
- **Köprü karesi ve eşikler:** uçuşla değil, veri setleriyle ölçüldü (sahibinin 2026-12-03 kararı: önce veri).
- **Kalkış tahtasının dört fiziksel denemesi** (baskı ölçeği, tekrarlanabilirlik, bilinen kaydırmalar, menzil):
  sahibinin vaktini bekliyor; bileşen yazıldı ve dış mekân kayıtlarıyla sınandı.
- **Eklenenler:** karanlık ve az ışık testi (sahibinin isteği), EuRoC (PLAN'daki listede), kapının iki GPU testinin
  düzeltilmesi.

## Bilinen sınırlar ve açık konular

- **Ölçek:** zincirin ölçeği Nested'inki; çoğu dizide %0–15 hatalı (EuRoC'ta %13–30), yere bakan kamerada (TUM fr1
  floor) 1,6 kat, uzak düz sahnelerde (TUM fr3 far) 2,5–3 kat. Denetimler bunu göremez; ToF düzeltecek.
- **Kayma:** 1 m'lik yolda ortanca TUM'un masa ve ofis dizilerinde %4,9, ETH3D'de %7,4, EuRoC'ta %18,7; çoğu
  ölçekten. Döngü kapama yok (Faz 5).
- **Parça köprüsü kaba:** telemetrinin hızı 0,1 m/s adımla; köprülü dizilerde bütün yolun hatası parça içindekinin
  birkaç katı.
- **Denetimlerin gücü:** kötü adımların ancak bir kısmını yakalıyor (çoğu ölçek ya da yatay yer hatası). Dokusu
  tekrarlı ya da dokusuz sahnede (ETH3D repetitive, ceiling) Nested sürekli yanılıyor; zincir orayı şüpheli sayıyor.
- **Veri setinde gimbal kusursuz** (gerçek yön): yön denetiminin gerçek gücü uçuşta ölçülmeli (D'de adım başına
  ortanca 0,27°).
- **Kendi uçuşumuzda başa dönüş:** D'de 36 m'de 1,86 m (DJI'ın kaba ölçümü 1,36 m). Tek uçuş, dış mekân.
- **Durunca anahtar kare yok:** seçici kımıldamayan drone'dan kare almıyor; başa dönüş tahtanın göründüğü ilk ve son
  anahtar karede ölçüldü.
- **Karanlıkta seçici susar;** karanlık kare zayıf kare olarak da gitmez (son rötuşa bırakıldı).

## Sahibin kararları (Faz 3)

- Testler önce veri setleriyle, otomatik; uçuş yalnız veri yetmezse (2026-12-03).
- Kalibrasyon yeni çekimle, kâğıt düz bir yüzeye bantlı (2026-12-03).
- ToF gerektiğinde haritalamada da kullanılır; asıl işi ölçek düzeltmesi (2026-12-01; karar 0011).
- Canlı pencere 3 kare; sıçrama kuralı (2026-12-02; karar 0011).
- Kamera bilgisi: kırpma ±%10 (2026-12-05).
- Yeniden başlamanın eşiği ≤ 10 s kalıyor; hızlandırma Faz 6'da (2026-12-05).
- Karanlık eşiği 25 (2026-12-06); karanlık kare ve zayıf kare son rötuşa.
- İş iki hesap arasında sırayla; hafıza yalnız depoda (2026-12-05).

## Sahibin kararları (2026-12-07, rapordan sonra)

- Faz 3 kapandı; ertelenenlerin yeri onaylandı (aşağıdaki 1. madde).
- `main`'e birleştirme ve GitHub'a gönderim bir önceki modelde (ilk hesap): iki geçmiş arasında köprü kuracak.
- Döngü kapama için LingBot-Map 2.0 düşünülüyor; inceleme [inceleme/LINGBOT_MAP2SLAM.md](../inceleme/LINGBOT_MAP2SLAM.md).
- Köprü karesi: sahibinin notu üzerine kural şimdi değişmiyor (otonom uçuşta "dur, bak", elle uçuşta yönlendirme);
  karar Faz 6'da, gerçek elle uçuş kayıtlarıyla.

## Sahibin kararını bekleyenler (rapor yazılırken)

1. **Faz 3'ün kapanışı:** rapor, sunum ve kapı hazır. Ertelenen işlerin yeri (yukarıda, "Plandan sapmalar"): arka
   plan katmanı Faz 4a'nın ölçümüne, poz grafiği Faz 5'e, ToF'la ölçek Faz 4a'ya, hız ve yatay denetim Faz 6'ya.
2. **`main`'e birleştirme ve GitHub'a gönderim.**
3. **Köprü karesi:** veri setleri hızlı dönüşte çekilen karelerin zinciri bozmadığını gösterdi (atılınca zincir
   parçalanıyor, bütün yol aynı ya da daha kötü). Öneri: hızlı dönüşte 15°'de bir kare zincire köprü olarak girsin,
   haritaya girmesin. Karar 0011'in kuralı değişir; sahibinin kararı.
4. **Şüpheli kare ve harita:** karar 0011'e göre birini çıkar'ı geçemeyen kare çizilmez; zincir onu kaydediyor ama
   çapa yapmıyor. Faz 4'te böyle uygulanacak; sahibi sarı çizilmesini isterse değişir.
5. **Denetimlerin eşikleri:** ortak kare 10 cm / 3°, yön 5° (ilk değer 3°), dikey 15 cm; veri setinin ölçümünden başlangıç değerleri.
6. **Sıçrama sınırı 45° kalsın mı:** 70° ile fark yok, 45° daha temkinli.
7. **Kalkış tahtasının dört fiziksel denemesi ve E uçuşu:** sahibinin vaktine.

## Sonraki faz: Faz 4, harita

- **4a, alt haritalı TSDF:** zincirin yerleri ve pencerelerin derinliği haritaya; zemin z = 0. Pencere boyu (3 ve 6)
  ile haritanın ayrıntısı TUM'da ölçülür (sahibinin sorusu).
- **ToF'la ölçek ve yükseklik çapası** (karar 0011): zemin haritadan çıkınca Nested'in kamera yüksekliği ToF'la
  karşılaştırılır; taban çizgisinin ölçek hatası böyle kapanır.
- **4b–4c:** boş alan, engel uzaklığı (ESDF); zayıf (sarı) bölgeler.
- **Veri:** paket 2 (ICL-NUIM oturma odası, TartanAir V2'den küçük bir parça); EuRoC'un lazer taraması haritanın
  doğruluğu için.
