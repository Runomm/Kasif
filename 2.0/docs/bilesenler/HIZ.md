# Drone'un gerçek hızı (`kasif.motion`)

## Ne için

Harita, drone'un yerini yalnız anahtar karelerde bilir; iki kare arasında 1–3 saniye geçer. O arada istasyon "şimdi
neredeyim?" sorusunu DJI'ın hızını toplayarak yanıtlar: adım sayarak yürümek gibi. Otopilot hedefe varıp varmadığına,
emniyet de duvara kalan yola buna göre karar verir.

19 Aralık'taki uçuşlarda DJI'ın hızının eksik geldiği görüldü. Drone sanıldığından ileride oluyor, hedefini geçiyor,
sonra geri dönüyor, duvara ve masalara planlanandan fazla yaklaşıyordu
([UCUS_20261219](../raporlar/UCUS_20261219.md)). Bu bileşen eksik okumadan gerçek hızı bulur.

## DJI hızı nasıl eksik söylüyor?

1. **Kesiyor:** kuzey ve doğu hızının her biri 0,1 m/s'lik basamağa, sıfıra doğru kesilir. 0,19 da 0,10 da "0,1" gelir;
   0,09 hiç görünmez. Açık havadaki iki kayıtta GPS yolu ÷ DJI yolu 1,06 ve 1,09 çıkıyordu; yarım basamak (0,05 m/s)
   eklenince ikisinde de **1,00**.
2. **Cetveli kısa (yalnız GPS yokken):** odada hızı alttaki kameradan kestiriyor ve gerçeğin ~%15 altında buluyor. Üç
   uçuşta haritayla ölçüldü: elle 1,10–1,15, otopilotta 1,16–1,25. Haritanın boyu doğru: salonun masası haritada zeminden 0,76 m,
   gerçek masalar ~0,75 m.
3. **Sanal çubuğu da aynı cetvelle izliyor:** 0,20 m/s istenince drone 0,24 m/s gidiyor (DJI 0,18 diyor).

## Girdi ve çıktı

| | Ne | Birim |
|---|---|---|
| Girdi | DJI'ın hızı (`vel`: gövdenin kuzeyine göre kuzey, doğu), gövdenin yönü, GPS var mı | m/s, ° |
| Girdi | Yollanan sanal çubuk ve yollandığı an (otopilot ya da klavye uçururken) | m/s, ms |
| Çıktı | Gerçek yatay hız (`protocol.Telemetry.velocity`), haritanın eksenlerinde, 10 Hz | m/s |
| Çıktı | DJI'a yollanan çubuk: istenen gerçek hız ÷ 1,15 | m/s |

Dikey hıza dokunulmaz (yüksekliği ToF ve harita bulur).

## Nasıl çalışır

Benzetme: yalnız tam lirayı söyleyen bir terazi. "1 lira" diyorsa gerçek 1 ile 2 arasındadır. Teraziye ne koyduğunu
biliyorsan aradaki kuruşu da bilirsin; bilmiyorsan ortasını alırsın.

1. Okuma, gerçek değerin hangi basamakta olduğunu söyler: "0,1" → 0,1 ile 0,2 arası; "0" → −0,1 ile 0,1 arası.
2. Basamağın içini yollanan çubuk söyler (`Steering`): drone çubuğa 0,2 s sonra uymaya başlar, 0,2 s'lik zaman
   sabitiyle oturur. Çubuğun beklenen hızı okunan basamağın dışındaysa okumaya inanılır (rüzgâr, engel).
3. Çubuk yoksa (pilot kumandayla uçuruyor) basamağın ortası alınır; 0 okunuyorsa 0.
4. GPS yoksa sonuç 1,15 ile çarpılır.

Kayıttan işlerken de aynısı yapılır: `recording.load` yollanmış çubukları `commands.jsonl`'dan okur.

### Ne kazandırdı?

Otopilot ilerlerken istasyonun bildiği yerin hatası (son anahtar kareden 2,4 s sonra, arada ~45 cm yol):

| | Son uçuş (202 an; sayılar bundan çıkarıldı) | İkinci uçuş (358 an; denetim) |
|---|---|---|
| DJI'ın hızı (uçarken kullanılan) | ortanca 18, %90 41, en çok 64 cm | 21, 38, 84 cm |
| Yalnız yarım basamak ve 1,12 | 10, 22, 54 cm | 12, 24, 54 cm |
| Çubukla birlikte (bugünkü) | **5, 13, 29 cm** | **8, 17, 51 cm** |

(`data\araclar\ucus_20261219\canli_yer.py`.)

### Neden görsel odometri (VO) değil?

Aynı uçuşta ölçüldü (129 çift, 1,5–3,5 s): VO 16,5 cm, düzeltilmiş DJI hızı 12,6 cm; VO üstelik çiftlerin %46'sında izi
kaybetti. Bedava düzeltme daha iyi olduğu için VO eklenmedi ([ISTASYON](ISTASYON.md), "Görsel odometri").

## Önemli işlevler

- `motion.true_speed(reading, yaw, scale, steer)`: kaba okumadan gerçek hız. Neden kırpma: çubuk yanlışsa (drone
  uymuyorsa) kestirim okunan basamaktan uzaklaşamasın.
- `motion.Steering`: yollanan çubukların o anda yaptırdığı hız; 0,6 s çubuk gelmezse 0 (köprünün bekçisi durdurmuştur).
- `motion.gain(message)`: GPS varken 1, yokken 1,15.
- `LiveSource.stick`: gerçek hız ister, DJI'ın cetveline çevirip yollar. Böylece "0,2 m/s" gerçekten 0,2 m/s'dir.
- `sim.drone`: sanal drone aynı huyları gösterir (çubuğu 1,15 kat hızlı izler, hızı keserek söyler). Önceden kusursuz
  söylüyordu; gerçek uçuşta görülen yalpalama benzetimde bu yüzden hiç çıkmamıştı.

## Ayarlar

`kasif.toml`'da ayar yok. Sabitler `kasif.motion`'un başında: `STEP_MPS` 0,1, `INDOOR` 1,15, `DELAY_MS` ve `SETTLE_MS`
200, `SILENCE_MS` 600. Ölçülen başlangıç değerleridir; yeni uçuşların kaydıyla `hiz_model.py` yeniden ölçer.

## Hata durumları

- Gövdenin yönü bilinmiyorsa çubuk kullanılmaz, basamağın ortası alınır.
- Hız bilinmiyorsa (`vel` null) sonuç da bilinmiyor (None).
- Sanal çubuk kapalıysa (`vs.on` False: pilot uçuruyor) çubuk kullanılmaz.

## Testler

- `tests/unit/test_motion.py`: GPS cetveli seçer; çubuksuz basamağın ortası; çubukla her yöne 0,2 m/s tam bulunur;
  okuma çubuğu sınırlar; gecikme, oturma ve susma.
- `tests/unit/test_protocol.py`, `test_recording.py`: telemetri ve kayıt aynı düzeltmeyi kullanır.
- `tests/unit/test_sim_drone.py`: sanal drone'un cetveli. `tests/integration/test_live.py`: yollanan çubuk.

## 25010

İşlevsel doğruluk (yerin hatası) ve emniyet (duvara kalan yol) ([KALITE](../KALITE.md)).

## Bilinen sınırlar

- 1,15 bir drone'da, 1,5 m yükseklikte, tek binanın zemininde ölçüldü. DJI'ın kestirimi yüzeye ve yüksekliğe bağlı
  olabilir.
- Çubuksuz ve 0,1 m/s'nin altında sürüklenme görülmez; bunu yalnız sonraki anahtar kare düzeltir.
- Çubuğun gecikmesi bütün uçuş için tek sayı; ağ yavaşlarsa kestirim o kadar erken davranır.
- Yalnız yatay. DJI'ın dikey hızı kendiliğinden alçalmayı hiç göstermiyor (2 s'de 30 cm inerken 0); yükseklik altimetreden
  izlenir ([ISTASYON](ISTASYON.md), [OTOPILOT](OTOPILOT.md) "Yükseklik").
