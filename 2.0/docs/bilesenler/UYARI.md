# Pilot uyarıları (`kasif.advisor`)

## Ne için

Kalitesiz kare haritaya girmez (karar 0011: kare seçici canlıda titiz). Amaç o alanı boş bırakmak değil, kalitesizliği
sezip yeniden çektirmek. Pilot uyarıları elle uçuşta pilota bunu söyler: kısa, yapılacak bir şey söyleyen öğütler.
Sahibi yavaş dönüş uyarısını onayladı (2026-12-09; 31 Ekim'de zincir hızlı dönüşte koptu ve çift duvar çıktı).

Emniyet denetçisinden ([EMNIYET](EMNIYET.md)) farkı: tehlike değil, haritanın kalitesi.

Benzetme: fotoğraf kursunda yanında duran hoca: "acele etme", "kıpırdama", "şu köşeyi bir daha çek".

## Girdi ve çıktı

- **Girdi:** `kasif.station.Status`: son telemetri (gimbalin açıları ve anı, ToF), seçicinin ret sayaçları, sıradaki
  anahtar kareler, yeniden bakılacak yönler, ölçeğin durumu (`scale_ready`, `scale_age_ms`).
- **Çıktı:** öğüt listesi (`Advice`: kısa ad ve cümle), önem sırasıyla:
  1. **yavaş dön:** "Yavaş dön (43°/s): kamera 30°/s'den yavaş dönmeli, görüntü bulanıklaşıyor."
  2. **harita geride:** "Harita geride: yavaşla, yetişmesini bekle."
  3. **yeniden bak:** "Kuzeydoğu yönüne (45°) yavaşça yeniden bak."
  4. **ölçek:** "Ölçek bekleniyor: kamerayı yere eğ ve yavaşça dön; harita, ToF ölçeği doğrulayınca çizilir." (yalnız
     yere bakmak yetmez: ölçek birkaç anahtar karede doğrulanır, seçici bakış değişince kare alır; 2026-12-18) ya da
     **ölçek eski:**
     "Bir an yere bak: ölçek 75 s'dir ToF'la doğrulanmadı. Zemini gören bir yerde kamerayı yere eğ, harita doğru boyda
     kalsın." (sahibinin isteği, 2026-12-17: ne yapılacağı, neden ve ne zamandır)
- `Advisor.turn_dps`: son ölçülen bakış dönüş hızı (arayüz gösterir).

## Nasıl çalışır

- **Haritalama kapalıyken öğüt yok** (pilotun düğmesi; kalkış bitene dek de; 2026-12-18): öğütlerin hepsi haritanın
  içindir. Bekçi o sırada tek uyarı verir ([EMNIYET](EMNIYET.md)).
- **Yavaş dön:** kameranın bakış yönü art arda iki telemetri arasında ne kadar döndü? Açı, gimbalin dünyaya göre
  açılarından (pitch ve yaw; gövdenin dönüşü yaw'a dahil) iki bakış vektörü arasında ölçülür; zamana bölünür. 30°/s
  (kare seçicinin sınırı, `selector.TURN_DPS`) aşılırsa öğüt. Ayrıca seçici son 2 s'de dönüş yüzünden kare reddettiyse
  öğüt sürer: dönüş bitse de pilot nedenini görür.
  Aşağı bakarken aynı yaw dönüşü bakışı daha az döndürür (30° aşağıda 5°'lik yaw ≈ 4,3°); ölçü bakışın kendisi
  olduğu için doğru sonuç verir.
- **Harita geride:** sırada 2'den çok anahtar kare ya da en eskisi 1,5 s bekliyor. Emniyet denetçisi 2 s'de "yavaşla"
  der; bu öğüt ondan önce gelir.
- **Yeniden bak:** canlı hat zayıf, şüpheli ya da motorun işleyemediği bakışların yönünü tutar (`Status.revisit`);
  sonra o yöne güvenilir bir anahtar kare bakınca (20° içinde) silinir. Öğüt en son kalanı söyler; yön sekiz ana yönle
  ve derecesiyle.
- **Ölçek** (sahibinin kararı, 2026-12-17): uçuşun başında ölçek ToF'la doğrulanana dek harita çizilmez (ilk bayrak;
  [OLCEK](OLCEK.md), [ISTASYON](ISTASYON.md)): öğüt "kamerayı yere eğ ve yavaşça dön" der. Doğrulandıktan sonra ToF'un son kabul
  edilen ölçümü 60 s'den eskiyse ve ToF zemini görüyorsa "ölçek tazelenmeli" der: ölçek taşınırken arada bir yere
  bakılmalı, ama sık değil (sahibinin isteği). ToF yoksa ya da hiç ölçülmediyse (ToF'suz çalışma) söylemez. Otonom
  kipte (emniyet bekçisi kipi söyler) pilot kameraya dokunmamalı: öğüt "otopilot yere bakıyor" der, tazeleme öğüdü
  vermez; her durağın aşağı bakışları tazeler (2026-12-17'deki incelemede bulundu).

Seçilmeyen: sesli uyarı (köprünün `beep` komutu). Pilotun kumandası ve telefonu zaten sesli uyarı veriyor; karışmasın
diye öğütler şimdilik yalnız ekranda. Uçuşta gerekirse eklenir.

## Önemli işlevler

- `Advisor.advise(status)`: öğütleri üretir; dönüş hızı için bir önceki telemetriyi, ret sayacını hatırlar.
- `Advisor._rate`: iki telemetrinin gimbal yönleri arasındaki açı / zaman. Telemetriler 50 ms'den yakın ya da 0,5
  s'den uzaksa ölçmez (gürültü, boşluk).
- `compass(derece)`: sekiz yönün adı.
- `kasif.station.Station` yeniden bakılacak yönleri tutar (`REVISIT_DEG` = 20°).

## Ayarlar

`BACKLOG` (2 kare), `BACKLOG_MS` (1,5 s), `RECENT_MS` (2 s), `station.REVISIT_DEG` (20°), `SCALE_STALE_MS` (60 s;
başlangıç değeri, veriyle iyileşir). Dönüş sınırı seçicinin
`TURN_DPS`'i (30°/s): iki bileşen aynı sayıyı kullanır.

## Hata durumları

Telemetri yoksa ya da gimbal açısı gelmiyorsa dönüş hızı ölçülmez; yalnız seçicinin sayacına bakılır.

## Testler

`tests/unit/test_advisor.py` (9 test): 50°/s'de öğüt, 20°/s'de yok (cümlede hız); aşağı bakarken bakışın daha az
dönmesi; gimbalin pitch'i de dönüş sayılır; dönüş yüzünden reddedilen kare öğüdü 2 s tutar; sıra birikince harita
geride; yeniden bakılacak yönün adı; ölçek doğrulanmadıysa "yere eğ", 60 s'den eski ölçümde "tazelenmeli" (ToF yoksa
ya da hiç ölçülmediyse değil); otonom kipte "otopilot yere bakıyor", tazeleme yok; sekiz yön.
`tests/unit/test_safety.py`: bekçi kipi öğüde verir (`test_watch_tells_the_advisor_the_mode`).
`tests/unit/test_station.py`: zayıf ve işlenemeyen bakışın yönü tutulur, yakın bir güvenilir bakış onu siler.

## 25010

- **Etkileşim (kullanıcı hatasından koruma, öğrenilebilirlik):** pilot hatanın nedenini ve düzeltmesini görür.
- **İşlevsel uygunluk:** yavaş dönüş uyarısı ve "bu yöne yeniden bak" (karar 0011, sahibinin onayı).

## Bilinen sınırlar

- Elle uçuşta sınanmadı (uçuş planı, FAZ6). Öğütlerin sıklığı ve dili uçuşta pilotla ayarlanacak.
- "Dur, bak" (15°'de bir durup çekmek) otonom keşfin işi; keşif henüz yok.
