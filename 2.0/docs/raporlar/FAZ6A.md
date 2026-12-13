# Faz 6A raporu: sistem (yazılım, masa ve kayıt testleri)

- **Tarih:** 2026-12-11 gece – 2026-12-12 (sahibinin talimatları: "faz 6 bitene kadar durma", 11 Aralık gece;
  "gerekli her şeyi indir ve faz 6 bitene kadar devam et", 12 Aralık)
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (çalışma kopyası `sleepy-newton-1d052f`); commit
  sahibinin isteğiyle (karar listesinde)

Faz 6'nın uçuş isteyen kısmı (test uçuşları) sahibinin elinde; o kısım 6B olarak ayrıldı (öneri; karar listesinde).
Uçuş planı hazır: [UCUS_PLANI](../UCUS_PLANI.md). Bütün sistemin 25010 değerlendirmesi ayrı:
[25010_DEGERLENDIRME](25010_DEGERLENDIRME.md).

## Ne yapıldı

```mermaid
flowchart LR
    K["Köprü 3.0.0 (telefon): imzalı satır ve video; çubuklar, konum kaynağı"] --> C["Canlı kaynak"]
    C --> S["Kare seçici: anahtar kare; konum ne zamandan beri tutuluyor"]
    S --> Q["Sıra (kare atılmaz)"]
    Q --> M["Harita iş parçacığı: zincir (hız ve yatay denetimleri dahil), döngü, alt haritalar"]
    M --> D["Durum (Status)"]
    D --> B["Emniyet bekçisi, 10 Hz: denetçi, pilot öğütleri, fark taraması"]
    B --> A["Sade arayüz: görüntü, üstten harita, şerit"]
    B -- "otonomda dur" --> K
    B --> G["Günlükler: izleme.jsonl, emniyet.jsonl"]
```

1. **6a, canlı hat ve izleme** (`kasif.station`; [ISTASYON](../bilesenler/ISTASYON.md)): iki iş parçacığı (giriş
   ve harita), sıra kare atmaz; durum anlık görüntüsü (yaşlar, bekleyiş, iş süresi ve parçaları, konum, yön);
   izleme günlüğü 0,5 s'de bir; kayıttan gerçek hızda oynatma (`Pace`) ve ölçüm kipi (`--olc`), art arda oynatma
   (`--tekrar N`).
2. **6b, emniyet denetçisi ve bekçi** (`kasif.safety`; [EMNIYET](../bilesenler/EMNIYET.md)): tamam < uyarı < yavaşla
   < dur; bağlantı, görüntü, harita geride, konumun yaşı (yol olarak), konum bilinmiyor, engel (durma yolu, gecikme
   telafisi), alttaki boşluk (ToF), IMU şüphesi, batarya. Elle uçuşta gösterir; otonomda dur komutu yollar (köprü
   bağlı değilken yollanamayan komut bağlantı dönünce yeniden denenir), hız sınırı 0,3 m/s, alçalma yasağı. Karar
   günlüğü.
3. **6c, pilot öğütleri** (`kasif.advisor`; [UYARI](../bilesenler/UYARI.md)): "yavaş dön" (görüşün dönüşü 30°/s'yi
   aşınca ya da dönüş kareleri reddedilince), "harita geride", "şu yöne yeniden bak".
4. **6d, sade arayüz** (`kasif.panel`, `scripts/istasyon.py`; [ARAYUZ](../bilesenler/ARAYUZ.md)): Tk penceresi;
   üstten harita (drone'un katmanındaki engeller, yol, yeniden bakılacak yönler, drone); renkli emniyet şeridi; durum
   satırları. Uçuştan sonra özet (`--ozet`).
5. **6e, her mesajın imzalanması** (sözleşme 3; [KOPRU](../bilesenler/KOPRU.md)): oturum anahtarı her bağlantıda
   iki tarafın rastgele sayılarından; her satırın sonunda sıra numarası ve yönle hesaplanan mühür; her video karesinin
   sonunda da. Değiştirilen, yeniden oynatılan, ters yönden ya da başka oturumdan gelen satır bağlantıyı bitirir; sahte
   video karesi atılır. Python ve Kotlin aynı örneklerle sınanır.
6. **6f, otomatik fark kalibrasyonu** (`kasif.sweep`; [FARK](../bilesenler/FARK.md)): kalkıştan 2 s sonra gimbal
   30° aşağı ve geri; fark 60 s eskiyince pilota öğüt. Otonom gövde dönüşü yazılmadı (sahibinin onayı).
7. **6g, hız ve yatay denetimleri** (karar 0011; [ZINCIR](../bilesenler/ZINCIR.md)): köprü 3.0.0 kumanda çubuklarını
   ve DJI'ın konum kaynağını yollar; seçici "ne zamandan beri güvenilir, ne zamandan beri tutuluyor" izler; zincir
   Nested'in yatay yolunu DJI'ın hızıyla ve konum tutmasıyla karşılaştırır. Eski kayıtlarda ve veri setlerinde devre
   dışı (sonuçlar değişmedi).
8. **6h, TensorRT** ([MOTOR](../bilesenler/MOTOR.md), "Işın kolu ve TensorRT denemesi"): indirildi (2,19 GB),
   parça parça denendi. Yerel dikkat katmanı 1,41 kat hızlandı, küresel dikkat katmanı 0,94 kat (yavaşladı), başlıklar
   1,3–1,4 kat. Toplam kazanç tahmini %22; bedeli bellekte ikinci kopya, ~10 dk motor kurulumu, yeniden başlamanın
   payı. Öneri: PyTorch kalsın (sahibinin kararı). Bunun yerine Nested'in kullanılmayan ışın kolu budandı (pencere
   %12 hızlı, derinlik bit bit aynı).
9. **6i, uçuş planı** ([UCUS_PLANI](../UCUS_PLANI.md)): hazırlık, yedi adım, başarı ölçütleri, uçuştan sonra özet.

Faz sırasında bulunan ve düzeltilenler:
- **OpenBLAS:** numpy'ın hesap kitaplığı bu bilgisayarda çok iş parçacığıyla ~25 kat yavaş çalışıyordu (600 × 600
  çözüm 207 ms, tek iş parçacığıyla 8 ms). Döngü kapanınca haritanın saniyelerce beklemesinin nedeni buydu.
  `kasif/__init__.py` tek iş parçacığına ayarlar.
- **Poz grafiğinin seyrek çözümü** ([POZ_GRAFIGI](../bilesenler/POZ_GRAFIGI.md)): yoğun çözüm düğüm sayısının kübüyle
  büyüyordu (800 düğümde 11,8 s); seyrekle 1,0 s. Bunun için scipy eklendi (kilit dosyasında).
- **Bekçinin dur komutu:** köprü koptuğu anda yollanamayan komut yollanmış sayılıyordu; artık yeniden deneniyor.
- **Emniyetin harita sorguları** ([ALT_HARITA](../bilesenler/ALT_HARITA.md), "Sorguların önbelleği"): bekçinin
  uzaklık sorgusu harita her değiştiğinde engel ağacını baştan kuruyordu; süre parça sayısının karesiyle büyüyordu
  (yapay odada 26 parçada 4,6 s) ve bu sırada istasyonun kilidi tutulduğu için harita da bekliyordu. Ölçüm kipinde
  bekçi çalışmadığı için canlı ölçümlere girmemişti. Şimdi kıyı artımlı, engel ağacı parça başına: her kareden sonra
  0,2–0,8 s, parça sayısıyla büyümüyor; sonuç önbelleksiz hesapla aynı (test).
- **Hata enjeksiyonu testleri** (`tests/integration/test_safety_faults.py`): bütün hat, sahte köprü; görüntü kesilir,
  köprü kapanır, motor yavaşlar, motor yanlış döndürür.

## Bileşenler ve önemli işlevler

| Bileşen | Belge | Önemli işlevler |
|---|---|---|
| Canlı hat (`kasif.station`) | [ISTASYON](../bilesenler/ISTASYON.md) | `Station.push`, `process`, `status`, `clearance`, `overview`; `Runner`; `Pace`, `RecordedTelemetry`, `repeated`; `measure`, `summarize` |
| Emniyet (`kasif.safety`) | [EMNIYET](../bilesenler/EMNIYET.md) | `Supervisor.check` ve kuralları; `Watch.check` (dur komutu, yeniden deneme, karar günlüğü) |
| Pilot öğütleri (`kasif.advisor`) | [UYARI](../bilesenler/UYARI.md) | `Advisor.advise`, `compass` |
| Arayüz (`kasif.panel`) | [ARAYUZ](../bilesenler/ARAYUZ.md) | `overview`, `status_lines`, `banner`, `Dashboard`, `run`, `review`, `main` |
| Fark taraması (`kasif.sweep`) | [FARK](../bilesenler/FARK.md) | `Sweep.__call__` (yerde → oturuyor → taramada → bitti) |
| Sözleşme 3 (`kasif.protocol`, `kasif.live`, `kasif.fake_bridge`; köprü) | [KOPRU](../bilesenler/KOPRU.md), [ILETISIM](../bilesenler/ILETISIM.md) | `session_key`, `line_tag`, `video_tag`, `Channel.seal`/`open`; `Protocol.kt`'nin karşılıkları |
| Hız ve yatay denetimleri (`kasif.chain`, `kasif.selector`) | [ZINCIR](../bilesenler/ZINCIR.md), [SECICI](../bilesenler/SECICI.md) | `travel`, `too_fast`, `drifted`; `Keyframe.steady_since`, `held_since` |
| Motor (`kasif.nested`) | [MOTOR](../bilesenler/MOTOR.md) | `_depth_only` (ışınsız başlık) |
| Poz grafiği (`kasif.graph`) | [POZ_GRAFIGI](../bilesenler/POZ_GRAFIGI.md) | `PoseGraph._normal` (seyrek normal denklemler), `_solve` |
| Alt haritalar (`kasif.submaps`, `kasif.mapping`) | [ALT_HARITA](../bilesenler/ALT_HARITA.md) | `Atlas.clearance`, `_shore` (artımlı kıyı), `_wall` (parça başına engel ağacı); `Map.edges` (önbellek) |

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | temiz |
| Biçim (`ruff format --check`) | temiz |
| Tip (`mypy --strict`) | temiz (43 kaynak dosya) |
| Testler (birim / entegrasyon / sistem) | 551 testin hepsi geçti (GPU'lu ve yavaş testler dahil) |
| Kapsam | %97,33 (satır ve dal; `kasif.advisor`, `chain`, `protocol`, `selector`, `sweep` %100, `safety` %99, `submaps` %98, `station` %92, `panel` %83: Tk penceresi ve canlı köprünün yolu testte açılmıyor) |

Günlük `data\araclar\faz6_20261211\kapi2.log`. İlk koşuda (`kapi.log`) 551 testin 550'si geçmişti: kalan
`test_runner_maps_a_recording_at_paced_speed`, 40 kat hızda geride kalışın sıfır olmasını bekliyordu; kapsam ölçümü
kodu yavaşlatınca harita oynatma saatinin 2 s'sine (gerçekte 50 ms) yetişemedi. Doğrulama makinenin hızına bağlıydı;
artık özetin hesabının günlükle tuttuğunu sınıyor. GPU sürecinin yeniden başlaması (≤ 10 s) bu kez eşiğin içinde
kaldı.

## Ölçümler (25010)

Bütün sistemin değerlendirmesi: [25010_DEGERLENDIRME](25010_DEGERLENDIRME.md). Faz 6'nın ölçümleri:

### Canlı hattın gecikmesi (31 Ekim uçuşu, 11,8 dk, gerçek hızda)

Kayıt gerçek hızda oynatıldı, Nested ayrı süreçte, döngü kapama açık. Bütün koşularda sonuç aynı: 101 anahtar karenin
hepsi işlendi, 14 döngü, 2 parça, 98 güvenilir, 1 şüpheli kare; ölçek ve son konum aynı.

| Koşu | Gecikme: ortanca / %95 / en çok | İş: ortanca / %95 / en çok | Döngü adımı: %95 / en çok | Sıra en çok | 2 s'den çok geride | 5 s'den çok geride |
|---|---|---|---|---|---|---|
| 1. Faz 6'nın ilk hâli | 1,7 / 5,5 / 9,6 s | 0,9 / 4,5 / 9,3 s | — | 3 | 40 s | 10 s |
| 2. aynı (parçalı ölçüm) | 1,7 / 6,1 / 10,1 s | 1,0 / 3,8 / 9,9 s | 3,1 / 9,2 s | 5 | 36 s | 12 s |
| 3. OpenBLAS tek iş parçacığı | 1,6 / 2,5 / 3,1 s | 1,0 / 1,7 / 2,6 s | 1,0 / 1,6 s | 2 | 3 s | 0 |
| 4. + ışın kolu budandı, seyrek grafik | 1,4 / 2,4 / 3,8 s | 0,9 / 1,4 / 3,1 s | 0,8 / 2,1 s | 2 | 4 s | 0 |

- Gecikme: karenin köprüye vardığı andan haritaya girdiği ana kadar. İş: bir anahtar karenin işlenmesi (zincir, döngü,
  harita). Emniyet 2 s'de "yavaşla", 5 s'de "dur" der.
- 4. koşuda ortanca ve %95 iyileşti; en kötü değerler koşudan koşuya oynuyor (ekran kartını Windows da kullanıyor; en
  uzun döngü adımı, doğrulanan aday sayısına göre değişir).

### Nested'in süresi (3 kare, 504 × 280)

| Parça | Önce | Işın kolu budanınca |
|---|---|---|
| Göreli dalın gövdesi (ViT-G) | 309 ms | 317 ms |
| Göreli dalın başlığı (fp32) | 140 ms | 62 ms |
| Metrik dalın gövdesi (ViT-L) | 68 ms | 69 ms |
| Metrik dalın başlığı (fp32) | 54 ms | 54 ms |
| **Pencere (ortanca)** | **589 ms** | **520 ms** |

TensorRT denemesinin tablosu [MOTOR](../bilesenler/MOTOR.md)'da.

### Poz grafiğinin çözümü (sentetik: zincir ve her 50 düğümde bir döngü)

| Düğüm | 100 | 200 | 400 | 800 | 1600 |
|---|---|---|---|---|---|
| Yoğun (Faz 5) | 1,3 s | 2,2 s | 4,6 s | 11,8 s | — |
| Seyrek (Faz 6) | 0,1 s | 0,2 s | 0,5 s | 1,0 s | 3,1 s |

### Uzun oynatma (güvenilirlik)

31 Ekim uçuşu tek istasyon oturumunda 10 kez art arda: 118 dk kayıt, 4 kat hızda (40 dk), Nested ayrı süreçte,
döngü kapama açık (`scripts/istasyon.py 20261031_000429_514 --olc --hiz 4 --tekrar 10`). Her turun sonunda drone
kaydın başına "sıçrar": zincir yeni parça başlatır, döngü kapama turları birbirine bağlar.

| Ölçü | Değer |
|---|---|
| Çökme, beklenmeyen hata | 0 |
| Motor hatası | 0 |
| Anahtar kare (işlenen) | 1010 (1010) |
| Döngü / zincir parçası | 312 / 11 |
| Bir karenin işlenmesi: ortanca / %95 / en çok | 0,62 / 4,9 / 11,2 s |
| En uzun döngü adımı, tur tur | 1,3 s (1. tur); 3,5–4,6 s (2.–6.); 5,4–10,5 s (7.–10.) |
| İstasyon sürecinin belleği | 87 MB → en çok 10,4 GB (anahtar kare başına ~10 MB) |
| Motor sürecinin belleği / ekran kartı | 2,2 GB / 5,3 GB, ikisi de sabit |

- **Yargı:** güvenilirliğin ölçütü (2 saatlik oynatmada 0 çökme) geçti.
- **Uzun oturumun iki sınırı:**
  - Bellek anahtar kare sayısıyla doğrusal büyüyor: her alt harita (10 anahtar kare) gördüğü yerin TSDF küplerini
    ayrı tutuyor; aynı odayı gören her yeni parça yeni küpler ayırıyor. 30 dakikalık uçuş (~250 anahtar kare) ~2,5 GB,
    2 saat ~10 GB.
  - Döngü adımı grafik büyüdükçe uzuyor (1000 düğüm ve 312 döngüde en çok 10,5 s); 4 kat hızda sıra birikti (gecikme
    bu yüzden anlamlı değil). Gerçek hızda 30 dakikalık uçuşa ilk 2–3 turun değerleri karşılık gelir (en çok ~3,5–4 s;
    emniyet bunu "harita geride: yavaşla" diye gösterir).
- **Çözüm adayları (sonraki iş):** kapanmış alt haritaları sıkıştırmak (TSDF yerine yalnız boş, dolu, bilinmeyen) ya da
  aynı yeri gören parçaları birleştirmek; döngüde grafiğin yalnız etkilenen bölgesini çözmek.

### Emniyetin tetikleri (hata enjeksiyonu)

| Tetik | Sokulan hata | Birim testi (sentetik durum) | Bütün hatla (sahte köprü ya da sahte motor) |
|---|---|---|---|
| Bağlantı | Telemetri gelmiyor; köprü kapanıyor | uyarı 0,5 s, dur 1,5 s | köprü kapanınca 1,5 s'de "dur"; komut yollanamaz, bekçi yollanmış saymaz |
| Görüntü | Kareler radyoda kayboluyor | uyarı 1 s, dur 3 s | önce uyarı, sonra "dur"; dur komutu köprüye gider, köprü onaylar |
| Harita geride (gecikme) | Motor yavaş | yavaşla 2 s, dur 5 s | önce "yavaşla" (hız sınırı), sonra "dur" |
| IMU şüphesi | Görüntünün dönüşü gimbale uymuyor | 3 karenin 2'sinde | 10° yanlış dönen karelerle "dur" |
| Konum (düşük güven) | Konumun yaşı, konum bilinmiyor, şüpheli bakış | yol olarak 1 m / 2 m; elle uyarı, otonom dur | — |
| Engel | Durma yolunda engel, bilinmeyen yer | 0,5 m / 0,25 m, gecikme telafisi | — |
| Alttaki boşluk | ToF 0,45 m | uyarı; otonomda alçalma yasağı | — |
| Batarya | %20 / %10 | uyarı / dur | — |
| Denetçinin kendisi | Harita sorgusu hata veriyor | "dur" | — |

## Plandan sapmalar

- **TensorRT** sürüme girmedi (öneri; karar 0003 "sürüm TensorRT'ye çevrilir" diyor; sahibinin kararı). Ölçüm
  kazancın küçük, bedelin büyük olduğunu gösterdi. Yerine ışın kolu budandı.
- **Test uçuşları** 6B'ye ayrıldı (öneri): sahibinin elinde; plan hazır.
- **Otonom gövde dönüşü** (6f) yazılmadı: sanal çubuk otonom komut demek, sahibinin onayını bekliyor.
- **Döngü kapama ayrı iş parçacığına alınmadı:** OpenBLAS düzeltmesi ve seyrek çözümle gerek kalmadı.
- **Eklenenler:** OpenBLAS ayarı, poz grafiğinin seyrek çözümü (scipy), uzun oynatma (`--tekrar`), uçuş günlükleri
  ve özeti (`--ozet`), hata enjeksiyonu testleri.

## Bilinen sınırlar ve açık konular

- Uçuşta sınanmadı: canlı köprü 3.0.0, fark taraması, hız ve yatay denetimleri, emniyetin gerçek uçuştaki yanlış
  alarmları (uçuş planı).
- Eşikler başlangıç değerleri: konum tutma çemberi (0,4 m; OPTI'yle ölçülecek), hız denetiminin payı, emniyet
  eşikleri, "yavaş dön"ün 30°/s'si.
- Hız ve yatay denetimleri kumandanın Mod 2'de olduğunu varsayar (sağ çubuk yatay hareket).
- Uzun uçuşta döngü kapanışında bütün grafik yeniden çözülür: binlerce düğümde birkaç saniye (POZ_GRAFIGI).
- Arayüz yalnız gösterir; tehlikeli komut (kalkış, iniş, sanal çubuk) yollamaz. Otonom uçuşla birlikte onay
  gerekecek (KALITE, Etkileşim).
- Gizlilik: canlı kayıtlar ve günlükleri depo dışında (`data\kayitlar`); günlüklerde koordinat yok, konum başlangıca
  göre metre.

## Sahibin kararını bekleyenler

DURUM'da, "Sahibine sorulacaklar (Faz 6)" ve ertelenen Faz 5 kararları. Özet sunumun son sayfasında.

## Sonraki faz

- **6B, test uçuşları:** köprü 3.0.0'ın kurulumu ve uçuş planının adımları (sahibiyle). Uçuştan sonra `--ozet` ve
  `--olc`; eşikler veriyle ayarlanır; 6B raporu.
- **Sonra** (PLAN): planlama, keşif, devriye; sanal çubuk önce simülatörde.
