# Masa testi: kameradan PC'ye gecikme (`kasif.screen`, `kasif.measure.measure_screen`)

## Ne için

Gecikme telafisi (sahibinin fikri, [PLAN](../PLAN.md)) her karenin yaşını bilmek ister: çekildiği andan bu yana geçen
süre. Kayıtlardan yalnız video–telemetri farkı ölçülebiliyor, yani görüntünün telemetriden ne kadar geç geldiği
([FARK](FARK.md)). Kameradan köprüye toplam gecikme için dışarıdan bir saat gerekir: PC'nin ekranı.

- **Ölçülen:** kameradan köprüye ve kameradan PC'ye gecikme.
- **Aynı kayıtta gimbal da taranır** (köprüye yollanan komutla): fark da ölçülür. İkisinden telemetrinin kendi
  gecikmesi çıkar: gecikme − fark. İlk iki testte görüntünün gecikmesi sabit, telemetrininki değişken çıktı
  (aşağıda).

Benzetme: bir videoya ışığı yakıp söndürdüğün anları not etmek, sonra ışığın kayıtta ne zaman yandığına bakmak.

## Nasıl yapılır

1. Drone masada, motorlar kapalı. Kamera PC'nin ekranına bakar; ekran karenin çoğunu doldurur. Kumanda ve telefon
   bağlı, köprü açık. Köprünün sözleşme 2 sürümü telefonda olmalı ([KOPRU](KOPRU.md)).
2. `2.0` klasöründe:

   ```powershell
   .venv\Scripts\python scripts\kaydet.py <telefonun IP'si> --masa
   ```

3. Gerisi kendiliğinden; sahibinin isteği (2026-11-27): insan eli değmesin, hareket her testte aynı olsun.
   - Gimbal köprüye yollanan komutla düzlenir (0°).
   - Ekran 60 s siyahla beyaz arasında yanıp söner; saniyede birden seyrek, ışığa duyarlı kişiler için önerilen
     sınırın (3 Hz) çok altında. Bu sürede kamera kımıldamaz. Esc işareti kısaltır.
   - Gimbal 4 kez −30°'ye inip 0°'ye çıkar; köprü her hareketi 1 s'de, yumuşakça yapar.
   - Kayıt biter. Komutların hepsi yapılmadıysa uyarı yazılır.
4. Ölç: `.venv\Scripts\python scripts\olc.py <kayıt adı>`; sonuç "Masa testi" tablosunda.
5. Köprüyü yeniden başlatıp bir kez daha: seanstan seansa neyin değiştiği ancak birkaç seansla görülür.

## Girdi ve çıktı

- **Ekran işareti (`screen.flash`):** girdi: değişimleri alacak işlev ve saniyede bir çağrılacak durum satırı. Çıktı:
  her değişimin PC saatindeki anı ve ekranın yeni rengi. Kayıt cihazı bunları `screen.jsonl`'a yazar
  ([KAYIT](KAYIT.md)).
- **Çözümleme (`measure_screen`):** girdi: bir masa testi kaydı. Çıktı (`ScreenReport`): değişim sayısı, karede
  görülenler, kameradan köprüye ve kameradan PC'ye gecikmenin dağılımı (ms).

## Nasıl çalışır

```mermaid
flowchart LR
    ekran["Ekran: siyah ↔ beyaz, an kaydedilir"] --> kamera["Drone'un kamerası"]
    kamera --> kopru["Köprü: kareyi damgalar"]
    kopru --> pc["PC: kaydeder"]
    pc --> olc["Ölçüm: değişimi gösteren ilk kare − değişim anı"]
```

- **Ekran:** tam ekran bir pencere (Tk). Siyahla başlar; renk 0,8–1,2 s'de bir değişir. Aralık rastgele, çünkü düzenli
  olsa değişimler kameranın kare saatine kilitlenip hep karenin aynı anına düşebilirdi. Her değişimin anı renk
  boyandıktan hemen sonra alınır.
- **Tek saat:** ekran işareti kayıt cihazıyla aynı süreçte çalışır; bütün damgalar aynı PC saatinden gelir
  (`live.now_ms`). Python 3.12'nin `time.time()`'ı Windows'ta 15,6 ms adımla ilerleyebildiği için bu saat kesin
  sayaçla ilerler ([KAYNAK](KAYNAK.md)).
- **Çözümleme:**
  - Değişimlerin olduğu aralıktaki kareler çözülür; her karenin ortalama parlaklığı bulunur.
  - Karanlık ve aydınlık düzey, parlaklıkların yüzde 10'u ve 90'ı; eşik ortaları.
  - Her değişimden sonra yeni rengi gösteren ilk kare bulunur. Gecikme: o karenin varışı − değişim anı. Köprüye varış,
    saat farkıyla PC saatine çevrilir.
- **Neden p5'e bakılır:** değişim bir karenin çekimi sırasında olursa ancak sonraki kare onu gösterir; ölçü 0–33 ms
  uzun çıkar. En kısa ölçümler, değişimin çekimden hemen önce olduğu durumlardır; gerçek gecikmeye en yakın onlar.
- **Fark:** masa testi kaydında ölçüm aracı yerdeki gimbal taramalarını da sayar; drone masada kımıldamadan durur.
- **Telemetrinin gecikmesi:** en çok kameradan köprüye gecikmenin p5'i − fark. Tablo bunu "üst sınır" diye yazar.
- **Seçilmeyenler:**
  - Ekranda saat göstermek ve kareden okumak: okuma (OCR) ek paket ve ek hata kaynağı; ekranın kendi gecikmesi yine
    aynı.
  - Işıklı bir LED: ek donanım.

## Önemli işlevler

- **`screen.flash(record, status, seconds)`:** ekran işareti. Döndürür: Ctrl+C'ye basıldı mı. Tk'nin döngüsü
  KeyboardInterrupt'ı yuttuğu için Ctrl+C bir bayrak kaldırır; sonraki saniyede pencere kapanır.
- **`Recorder.screen(t_pc, bright)`:** değişimi `screen.jsonl`'a yazar; dosya ilk değişimde açılır.
- **`measure.measure_screen(rec)`:** gecikmenin dağılımı.
- **`measure.measure_lag(rec, ground=True)`:** yerdeki pencereler de sayılır. `measure`, masa testi kaydında bunu
  kendiliğinden seçer.

## Ayarlar

Yok. Sabitler kodda:

| Sabit | Değer | Anlamı |
|---|---|---|
| `screen.FLASH_S` | 60 s | Ekran işaretinin süresi (~60 değişim) |
| `screen.INTERVAL_MS` | 800–1200 ms | İki değişim arası; gecikme bundan kısa olmalı |
| `measure.SCREEN_MAX_MS` | 750 ms | Değişim bu kadar içinde karede görülmeli |
| `measure.SCREEN_CONTRAST` | 20 (0–255) | Karanlık ile aydınlık kare en az bu kadar ayrı olmalı |

## Hata durumları

| Durum | Davranış |
|---|---|
| Ekran karede değil ya da kamera başka yere bakıyor | "Görülen 0"; gecikme yok |
| Değişim 750 ms içinde karede görülmedi | O değişim sayılmaz |
| Saat örneği yok | Yalnız kameradan PC'ye gecikme |
| Ekran işaretinde Esc ya da pencereyi kapatmak | İşaret biter, kayıt sürer (gimbal taraması için) |
| Ekran işaretinde Ctrl+C | İşaret ve kayıt biter |
| Köprüye 10 s'de bağlanılamadı | Masa testi yapılmaz; ekran yanıp sönmez, komut yollanmaz |
| Köprü gimbal komutunu reddetti | Uyarı yazılır; fark o kayıttan ölçülemeyebilir |
| Köprü komutu kabul etti ama gimbal hedefine varmadı | Uyarı ve drone'un durum mesajı (ör. `GIMBAL_STUCK`). Köprünün "yaptım" yanıtı yalnız DJI'ın komutu kabul ettiğini söyler; hareket telemetriden denetlenir |

## Testler

- **`tests/unit/test_screen.py` (3 test):** ekransız sahte pencereyle; işler sanal saatte, beklemeden çalışır.
  - 10 s'lik işaret: tam ekran, siyahla başlar; renk 0,8–1,2 s'de bir değişir ve her değişim kaydedilir; durum
    satırı saniyede bir. Sonunda pencere kapanır, Ctrl+C eski işleyicisine döner.
  - Esc işareti erken bitirir. Ctrl+C işareti bitirir ve "kayıt da bitsin" der.
- **`tests/unit/test_measure.py`:** değerleri bilinen sentetik masa testi kaydıyla.
  - Kamera değişimi 180 ms sonra köprüye ulaştırıyor; ölçü 180–213 ms arasında, PC'ye varış 8 ms daha geç.
  - Kamera ekrana bakmıyor: görülen 0. Saat örneği yok: yalnız PC'ye varış. Masa testi olmayan kayıt: ölçü yok.
  - Çözülemeyen bir kare ölçümü bozmaz; video bittikten sonraki değişim görülmez, sayılır ama gecikme vermez.
  - Yerdeki taramalar yalnız masa testinde sayılır; tablo telemetri gecikmesinin üst sınırını yazar.
- **`test_recorder.py`, `test_recording.py`:** `screen.jsonl` yazılır ve geri okunur; bozuk satır atlanır; açılamayan
  dosya kaydı durdurur.
- **`tests/integration/test_live_recording.py`:** otomatik masa testi, sahte köprüyle. Gimbal düzlenir, değişimler
  kayda girer, gimbal 4 kez taranır; köprünün yanıtları kayda girer. Gimbalin her harekette hedefine vardığı
  telemetriden denetlenir. Köprü komutu reddederse ya da kabul edip gimbali kımıldatamazsa (takılı gimbal) uyarı;
  Ctrl+C kaydı da bitirir; köprü yoksa test başlamaz.

## 25010

- **Performans verimliliği (zaman davranışı):** kameradan PC'ye gecikme ölçülüyor; Faz 1'in çıkış ölçütü
  ([KALITE.md](../KALITE.md)).
- **İşlevsel uygunluk (doğruluk):** sentetik testte bilinen gecikme, bir kare aralığı (33 ms) içinde bulunuyor.

## Sonuçlar (2026-11-27, iki masa testi)

POCO X3 Pro, köprü 2.0.0, drone masada, kamera laptop ekranına bakıyor. İkinci testten önce köprü yeniden
başlatıldı.

| Ölçü | 1. test: gimbal elle | 2. test: gimbal komutla |
|---|---|---|
| Kayıt | `20261127_190713_817` | `20261127_192157_389` |
| Ekran değişimi | 59; hepsi karede görüldü | 59; hepsi karede görüldü |
| Kameradan köprüye, p5 / medyan / p95 | 231 / 255 / 282 ms | 231 / 249 / 266 ms |
| Kameradan PC'ye, p5 / medyan / p95 | 235 / 261 / 288 ms | 236 / 253 / 270 ms |
| Video–telemetri farkı | 105 ms (çeyrekler 105–110) | 142 ms (çeyrekler 140–145) |
| Gimbal taraması | 9; r 0,96–0,99; farklar 70–130 ms | 8; r 0,94–0,96; farklar 130–150 ms |
| Telemetrinin kendi gecikmesi (üst sınır) | 126 ms | 88 ms |
| Gimbal hızı | 14–15 °/s | 29–30 °/s, her harekette aynı |

- **Görüntünün gecikmesi iki seansta aynı** (p5 231 ms). Kare PC'ye vardığında ~0,23–0,25 s yaşında; ekranın kendi
  gecikmesi düşülünce biraz daha genç. Köprüden PC'ye yol bunun yalnız ~5 ms'i; gerisi kamera ile telefon arasında
  (sıkıştırma, radyo, kumanda).
- **Değişen, telemetrinin bayatlığı:** 126 → 88 ms. Beklenenin tersi: fark seanstan seansa görüntü yüzünden değil,
  telemetri yüzünden değişiyor. Açıklama, köprü bulgusu K1 ([KOPRU](KOPRU.md)): DJI gimbal açısını saniyede 10 kez
  veriyor, köprü de saniyede 10 kez yolluyor. Yollanan değerin bayatlığı iki saatin denk gelişine bağlı, 0–100 ms;
  uçuş kayıtlarındaki farkların aralığı da (95–190 ms) bu kadar geniş. Telemetride gimbal açısı dönüş sırasında her
  mesajda yenileniyor (tekrar eden değer yok).
- **Sonuç:** karenin yaşı sabit görünüyor; yalnız iki seansa dayanıyor. Telemetrinin yaşı = karenin yaşı − o
  seansın farkı. Köprü her değerin kendi anını yollarsa (K1'in düzeltmesi) bu belirsizlik kalkar.
- Komutla taramada farklar daha toplu (130–150 ms; elle 70–130 ms). r biraz düşük: hareket iki kat hızlı.

## Sonuçlar (2026-11-27, K1: köprü 2.0.1)

Üç otomatik test; ikinci ve üçüncüden önce köprü uygulaması kablosuz adb ile yeniden başlatıldı. Gimbal 9
harekette de hedefine vardı.

| Kayıt | Görüntünün gecikmesi (kameradan köprüye, p5 / medyan) | Fark, K1 ile | Fark, aynı kayıtta eski yöntemle |
|---|---|---|---|
| `20261127_201336_000` | 233 / 252 ms | 188 ms | 80 ms |
| `20261127_201506_201` | 238 / 257 ms | 182 ms | 155 ms |
| `20261127_201636_036` | 230 / 245 ms | 180 ms | 158 ms |

- **K1 doğrulandı:** değerin geldiği anla ölçülen fark üç seansta 180–188 ms (yayılma 8 ms). Aynı kayıtlar mesajın
  anıyla 80–158 ms veriyor (yayılma 78 ms): eski köprüdeki seanstan seansa değişim buydu.
- **Görüntünün gecikmesi beş seansta aynı:** p5 230–238 ms.
- **Telemetrinin kendi gecikmesi:** en çok ~45–56 ms (p5 − fark). Önceki 88–126 ms'nin büyük kısmı köprüdeki
  bekleme, yani bayatlıktı.
- **DJI değeri yalnız değişince yolluyor:** gimbal dururken ardışık mesajların neredeyse hepsinde aynı an yinelendi
  (ör. 679'da 680). Kaynak böyle anlarda açıyı mesajın anına yerleştirir (`protocol.placed`).
- İlk değer (`lag.INITIAL_MS`) bu yüzden 185 ms'ye çekildi: kalkıştan sonra ilk dönüş ölçülmeden de açılar doğru.
- İlk deneme bir ders verdi: drone `GIMBAL_STUCK: Gimbal Motor Overloaded` bildirdi ve gimbal komutlara rağmen
  kımıldamadı, köprü yine "yaptım" dedi. Masa testi artık her hareketi telemetriden denetliyor.

## Bilinen sınırlar

- Ekranın kendi gecikmesi (çizim, Windows'un pencere birleştiricisi, panel) ölçüye eklenir; ayrıca ölçülmedi. 60 Hz
  bir ekranda birkaç yenileme, ~15–50 ms. Ölçü bu kadar uzun çıkar; telemetri gecikmesi de bu yüzden üst sınır.
- Yerdeki fark yalnız masa testinde ölçülür; kaynak yerde öğrenmez. Masada kımıldamayan drone'da taramalar temiz
  çıktı (aşağıda). Uçuş kayıtlarındaki dağınık yer pencereleri drone'un kımıldadığı anlardan olabilir.
- Görüntünün gecikmesinin sabit olduğu beş masa testine dayanıyor, hepsi aynı gün ve aynı masada. Uçuşta (uzaklık,
  radyo parazitleri) değişebilir; uyarlanır fark bunu izler.
