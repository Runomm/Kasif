# Klavyeyle uçuş (`kasif.manual`)

## Ne için

Sahibinin isteği (2026-12-17): "simde elle uçuş, gerçek uçuşta da klavyeden komut verilebilmeli 1.0'da olduğu gibi".
Pilot istasyonun penceresinden drone'u sürer, kaldırır, indirir, kamerasını eğer. Simde ve gerçek uçuşta aynı tuşlar,
aynı kod: simde alışılan hareket gerçek uçuşta da geçerli.

Benzetme: oyun kolu; ama kumandayı eline alan pilot her zaman önce gelir.

```mermaid
flowchart LR
    tus["Pencere: tuş basıldı, bırakıldı"] -- "niyet" --> klavye["Klavye (kendi iş parçacığı, 10 Hz)"]
    telem["Telemetri: kumandanın çubukları, sanal çubuk açık mı, gimbal"] --> klavye
    klavye -- "sanal çubuk: ileri, sağ, yukarı, dönüş" --> kopru["Köprü"]
    klavye -- "gimbal, kalkış, iniş, GPS'siz kalkış izni" --> kopru
    kopru -- "yanıt; kalkış reddinin nedeni" --> klavye
    klavye --> gunluk["elle.jsonl"]
```

## Girdi ve çıktı

- **Girdi:**
  - pencereden niyetler: `press`, `release`, `gimbal`, `takeoff`, `land`, `unlock`, `stop`; pencerenin yaşadığı
    (`beat`, 100 ms'de bir) ve odağının gittiği (`clear`);
  - son telemetri: kumandanın çubukları (−1…1), sanal çubuk açık mı, gimbalin eğimi (°), uçuyor mu;
  - köprünün yanıtları ve DJI'ın kalkışa izin vermeme nedeni (`LiveSource.refusal`).
- **Çıktı:**
  - sanal çubuk, saniyede 10 kez: ileri, sağ, yukarı (m/s), dönüş (°/s); gövde ekseninde;
  - komutlar: `vs_enable`, `vs_disable`, `gimbal`, `takeoff`, `land`, `land_confirm`, `nogps_lock`;
  - pilota ileti (durum satırında) ve olay günlüğü (`elle.jsonl`, kaydın klasöründe).

## Nasıl çalışır

**Tuşlar** kumandanın Mod 2'si gibi: sol el sol çubuk, sağ el sağ çubuk.

| Tuş | Ne yapar | Hız |
|---|---|---|
| W / S | yüksel / alçal | 0,3 m/s |
| A / D | sola / sağa dön | 20°/s |
| ↑ / ↓ | ileri / geri | 0,3 m/s |
| ← / → | sola / sağa kay | 0,3 m/s |
| R / F | kamerayı 10° kaldır / eğ | bir basış 1 s'de; basışlar sıraya girer |
| T | kalkış (onay sorar) | DJI 1,2 m'ye kendisi çıkar |
| L | iniş (onay sorar); drone 0,5 m'de onay isterse L'ye yeniden basılır | DJI kendisi iner |
| U | GPS'siz kalkışa izin (onay sorar); iç mekânda gerekir | |
| Boşluk | **DUR:** otopilot ve klavye bırakır, drone havada durur, kumanda yönetir | hemen |

**Hareket:** ilk tuşta sanal çubuk açılır (`vs_enable`); tuş basılıyken hız gider, bırakılınca sıfır gider ve drone
havada durur. Karşıt tuşlar birbirini siler.

**Kalkış ve iniş:** DJI'ın kendi işidir. Sanal çubuk açıksa klavye önce onu kapatır, kapandığını bekler (en çok 1 s),
sonra komutu yollar. Neden: köprü sanal çubuk açıkken saniyede 20 kez "dikey hız 0" yollar, bu inişi durdurabilir.
Sınanmış sıra budur ([KOPRU](KOPRU.md), "Sanal çubuğun yönleri"). Sırada bekleyen kamera basışları inişi bekletmez.

**Kim yönetiyor?** Önem sırasıyla:
1. **DUR (Boşluk):** beklemeden gider; yarıda kalan her iş iptal olur. Pencere 3B harita öndeyken de dinler.
2. **Kumanda:** çubuğu 0,15'ten çok itilirse klavye bırakır. Çubuk ortalanınca klavye kendiliğinden geri almaz: basılı
   kalmış bir tuş drone'u sürmesin diye tuşa yeniden basmak gerekir.
   Köprü 3.0.2 (2026-12-18): çubuk itilince telefon sanal çubuğu kendisi de bırakır, PC'yi ve Wi-Fi'ı beklemez. Kumandanın
   çubukları telemetride hiç yoksa klavye sanal çubuğu açmaz: pilotun devralması görülmezdi.
3. **DJI:** sanal çubuğu kapatırsa (kumandada Duraklat, eve dönüş, düşük pil) klavye bunu telemetriden görür ve bırakır.
4. **Klavye:** otopilot uçarken bir uçuş tuşuna basılırsa otopilot bırakır, klavye devralır.
5. **Otopilot.**

**Takılı tuş ve donan pencere:**
- Windows basılı tutulan tuşu yineler; tekrarlar yeni basış sayılmaz.
- Pencerenin odağı gidince (başka pencere, onay kutusu) basılı tuşlar unutulur.
- Pencere 0,3 s'den uzun yanıt vermezse tuşlar bırakılmış sayılır.
- Çubuk hiç gelmezse köprünün bekçisi 0,5 s'de drone'u durdurur.

**Kamera:** art arda basışlar son hedefe eklenir (R, R, R: 30°), 1 s arayla gider: gimbal 30°/s'yi aşarsa seçici kare
almaz, zincir kopabilir. 2 s'den uzun aradan sonra yeni basış gimbalin o anki gerçek açısından sürer, çünkü arada
kumandanın tekerleği, otopilot ya da kalkış taraması gimbali çevirmiş olabilir.

**GPS'siz kalkış (U):** GPS zayıfken DJI kalkışı kilitler (DJI Fly'da "Unlock"). Klavye, DJI'ın nedenini söyler:
"DJI kalkışa izin vermiyor: GPS zayıf. İç mekânda U ile GPS'siz kalkışa izin ver." Pilot onaylayınca kilit açılır; drone
yerini yalnız aşağı bakan kamerasıyla tutar: ışık ve desenli bir zemin gerekir.

**Seçilmeyen yollar:**
- Çubuğu pencerenin (Tk) iş parçacığından yollamak: pencere donunca drone son hızla sürerdi ya da komutsuz kalırdı.
- 1.0'ın tuşları (W/S ileri-geri, Q/E dönüş): elde kumanda varken iki ayrı alışkanlık karışır (sahibinin onayı, Mod 2).
- GPS kilidini kendiliğinden açmak: DJI'ın koruması, pilotun bilerek verdiği bir karar olmalı.

## Önemli işlevler

- `Manual._step`: 10 Hz'lik döngü: yanıtlar, kalkış reddi, kumandanın devralması, sıradaki işler, sanal çubuk.
- `Manual._act`: gimbal, kalkış, iniş, GPS'siz kalkış izni; kalkış ve inişten önce sanal çubuğu kapatır.
- `Manual.stop`: DUR; çağıranın iş parçacığında, beklemeden. Bir sayaç (epoch) yarıda kalan işi iptal eder.
- `sticks(tuşlar)`: basılı tuşlardan sanal çubuk.
- `kasif.autopilot`: otopilotla ortak parçalar: `touched` (kumanda itildi mi), `dropped` (DJI kapattı mı), `answer`
  (yanıtı bekle), `reason` (DJI'ın hata metninden kısa neden), `REFUSALS` (kalkış reddinin bilinen nedenleri: otopilot da
  kalktığı için ikisi aynı cümleyi söyler; 2026-12-23).

## Ayarlar

| Sabit | Değer | Neden |
|---|---|---|
| `SPEED_MPS`, `TURN_DPS` | 0,3 m/s, 20°/s | sahibinin sınırları; otopilotla aynı |
| `CLIMB_MPS` | 0,3 m/s | iç mekânda yavaş |
| `GIMBAL_STEP_DEG`, `GIMBAL_GAP_S`, `GIMBAL_FRESH_S` | 10°, 1 s, 2 s | yukarıda, "Kamera" |
| `LET_GO_S` | 1 s | iniş, yanıt vermeyen köprüyü bundan uzun beklemez |
| `BEAT_S` | 0,3 s | pencere 0,1 s'de bir yenilenir; üç yenileme kaçarsa donmuş sayılır |

Başlangıç değerleridir; uçuşla iyileştirilir (sahibinin kuralı).

## Hata durumları

- **Sanal çubuk açılmaz:** DJI'ın nedeni iletide ("Sanal çubuk açılamadı: …"); tuş bırakılıp yeniden basılınca yeniden
  denenir.
- **Kalkış reddedilir:** neden iletide; bilinen nedenlerde yapılacak şey de yazar (GPS zayıf, DJI simülatörü açık
  kalmış, drone eğik, pervane yok). Kumandayla kalkış denenince de söylenir.
- **Telemetri 1 s'den eski:** çubuk sıfır, "drone bekletiliyor".
- **Köprü bağlı değil:** komut yollanmaz, iletide yazar.
- **Klavyenin kendi hatası:** günlüğe yazılır, çubuk sıfır gider, döngü sürer.

## Testler

`tests/unit/test_manual.py` (22 test; sahte köprü, sahte otopilot, sahte saat):
- tuş → çubuk; ilk tuşta sanal çubuk, bırakınca sıfır; açılmazsa neden;
- DUR; açılırken ve iniş beklerken gelen DUR;
- kumandanın devralması; çubuk itiliyken basılan tuşun unutulması; DJI'ın sanal çubuğu kapatması;
- donan pencere, odak kaybı, eski telemetri;
- otopilottan devralma (hareket, gimbal, iniş);
- gimbal: sınırlar, aralık, aradan sonra gerçek açıdan sürme; inişin gimbal sırasını beklememesi;
- kalkış, iniş, iniş onayı; kalkış reddi ve GPS'siz kalkış izni; günlük.

`tests/unit/test_panel.py`: tuşların pencereden gelişi: tekrarlar, onaylar, yazı alanı, 3B pencere.
`tests/unit/test_session.py`: klavye sanal köprüye gerçekten çubuk yollar, kapanınca bırakır.
`tests/integration/test_sim_station.py`: sim oturumunda klavyeyle kalkış, ileri uçuş, kamerayı eğme ve dönüş.

## 25010

- **Emniyet (güvenli durma, işletim kısıtı):** DUR, kumandanın önceliği, donan pencere ve takılı tuş; hızlar sahibinin
  sınırında.
- **Etkileşim (öğrenilebilirlik, kullanıcı hatasından koruma):** kumandayla aynı düzen; kalkış, iniş ve GPS'siz kalkış
  onay ister; DJI'ın reddi yapılacak şeyle söylenir.

## Bilinen sınırlar

- **Gerçek drone'la denenmedi.** Köprünün sanal çubuğu ve yönleri 1.0 döneminde DJI'ın simülatöründe iki kez, gerçek
  uçuşta bir kez kullanıldı ([KOPRU](KOPRU.md)); 2.0'ın klavyesi ilk kez masada ve ilk uçuşta sınanacak
  ([UCUS_PLANI](../UCUS_PLANI.md)).
- **DUR başlamış bir inişi durdurmaz:** inişi DJI yapar, köprüde "inişi iptal et" komutu yok. Kumandanın sol çubuğunu
  yukarı itmek durdurur.
- GPS'siz kalkış izni kalıcı değil olabilir: DJI Fly'daki gibi drone kapanınca yenilenmesi gerekebilir (masada
  bakılacak).
- Engel denetimi yok: klavye pilotun elidir, bekçi yalnız uyarır ([EMNIYET](EMNIYET.md)).
