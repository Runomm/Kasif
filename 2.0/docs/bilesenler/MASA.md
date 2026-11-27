# Masa testi: kameradan PC'ye gecikme (`kasif.screen`, `kasif.measure.measure_screen`)

## Ne için

Gecikme telafisi (sahibinin fikri, [PLAN](../PLAN.md)) her karenin yaşını bilmek ister: çekildiği andan bu yana geçen
süre. Kayıtlardan yalnız video–telemetri farkı ölçülebiliyor, yani görüntünün telemetriden ne kadar geç geldiği
([FARK](FARK.md)). Kameradan köprüye toplam gecikme için dışarıdan bir saat gerekir: PC'nin ekranı.

- **Ölçülen:** kameradan köprüye ve kameradan PC'ye gecikme.
- **Aynı kayıtta gimbal da taranırsa:** fark da ölçülür. İkisinden telemetrinin kendi gecikmesi çıkar: gecikme −
  fark. O seanstan seansa sabitse, her uçuşta karenin yaşı = telemetri gecikmesi + o uçuşun farkı olur; gecikme
  telafisi de uyarlanır.

Benzetme: bir videoya ışığı yakıp söndürdüğün anları not etmek, sonra ışığın kayıtta ne zaman yandığına bakmak.

## Nasıl yapılır

1. Drone masada, motorlar kapalı. Kamera PC'nin ekranına bakar; ekran karenin çoğunu doldurur. Kumanda ve telefon
   bağlı, köprü açık. Köprünün sözleşme 2 sürümü telefonda olmalı ([KOPRU](KOPRU.md)).
2. `2.0` klasöründe:

   ```powershell
   .venv\Scripts\python scripts\kaydet.py <telefonun IP'si> --masa
   ```

3. Ekran 60 s siyahla beyaz arasında yanıp söner; saniyede birden seyrek, ışığa duyarlı kişiler için önerilen sınırın
   (3 Hz) çok altında. Bu sürede kamera kımıldamaz. Esc işareti erken bitirir.
4. "ekran işareti bitti" yazınca gimbali kumandanın tekerleğiyle birkaç kez aşağı yukarı oynat; her biri 1–2 s. Sonra
   Ctrl+C.
5. Ölç: `.venv\Scripts\python scripts\olc.py <kayıt adı>`; sonuç "Masa testi" tablosunda.
6. Köprüyü yeniden başlatıp bir kez daha. Fark seanstan seansa değişiyor; telemetri gecikmesinin sabit olup olmadığı
   ancak iki seansla görülür.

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
- **`tests/integration/test_live_recording.py`:** `--masa` ile komut satırı, sahte köprüyle: değişimler kayda girer;
  Ctrl+C kaydı da bitirir.

## 25010

- **Performans verimliliği (zaman davranışı):** kameradan PC'ye gecikme ölçülüyor; Faz 1'in çıkış ölçütü
  ([KALITE.md](../KALITE.md)).
- **İşlevsel uygunluk (doğruluk):** sentetik testte bilinen gecikme, bir kare aralığı (33 ms) içinde bulunuyor.

## Bilinen sınırlar

- Ekranın kendi gecikmesi (çizim, Windows'un pencere birleştiricisi, panel) ölçüye eklenir; ayrıca ölçülmedi. 60 Hz
  bir ekranda birkaç yenileme, ~15–50 ms. Ölçü bu kadar uzun çıkar; telemetri gecikmesi de bu yüzden üst sınır.
- Yerdeki fark ölçümü gerçek bir masa testinde henüz denenmedi. Kayıtlarda yerdeki pencereler dağınıktı; o anlarda
  drone'un kımıldamadan durup durmadığı bilinmiyor. Masada kımıldamayan drone'da temiz çıkması bekleniyor; ilk masa
  testi gösterecek.
- Telemetri gecikmesinin seanslar arasında sabit olduğu henüz bir varsayım; iki masa testiyle denenecek.
