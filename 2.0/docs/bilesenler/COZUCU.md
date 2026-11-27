# Kod çözücü (`kasif.decoder`)

## Ne için

Köprü videoyu sıkıştırılmış H.264 paketleri olarak yollar. Bir paket, görüntünün kendisi değil; çoğunlukla bir önceki
kareden farkıdır. Çözücü paketleri sırayla görüntü karelerine çevirir. Canlı köprü ve kayıt aynı çözücüyü kullanır.

```mermaid
flowchart LR
    kaynak["Paket: numara + bayt"] --> cozucu["Decoder.decode"]
    cozucu --> kare["Kare: pts = paketin numarası"]
    kare --> rgb["to_ndarray: RGB görüntü"]
```

## Girdi ve çıktı

- **Girdi:** paket numarası ve paketin baytları; sırayla, ilk I-kareden başlayarak.
- **Çıktı:** `av.VideoFrame` listesi. Drone'un akışında her paket hemen tek kare verir. Karenin `pts` alanı, çıktığı
  paketin numarasıdır; zamanı ve öteki bilgileri o paketin satırından okunur (`recording.Packets`).
- **Görüntü:** `frame.to_ndarray(format="rgb24")`, yükseklik × genişlik × 3 baytlık bir dizi. Çevirme yalnız
  kullanılacak kare için yapılır; her kare için yapılması gerekmez.

## Nasıl çalışır

- **Paketin numarası:** her pakete sıra numarası `pts` olarak verilir; FFmpeg onu çözülen kareye taşır. Bunun nedeni
  şu: bazı akışlarda çözücü kareleri bekletir ve sırasını değiştirir (B-kare). Numara karenin üstünde yazdığı için
  hangi paketten çıktığı yine kesin bilinir. Benzetme: vestiyerdeki numaralı fiş. Paltolar hangi sırayla dönerse
  dönsün, fiş sahibini gösterir.
- **Bekletmeyen ayar:** FFmpeg'in iki iş parçacığı yöntemi var. Kare yöntemi (FRAME) hızlıdır ama her iş parçacığı
  bir kare bekletir; dilim yöntemi (SLICE) bekletmez. Gecikme hızdan önemli olduğu için SLICE seçildi. Drone her kareyi
  tek dilimle yolladığından bu fiilen tek iş parçacığı demek; ölçülen hız yine de bol bol yetiyor (aşağıda).
- **Seçilmeyen:** 1.0, FFmpeg'in "düşük gecikme" bayrağını açıyordu. Drone'un akışı bayraksız da beklemesiz
  (ölçüldü). B-kareli sentetik akışta da bayrak ne sırayı ne beklemeyi değiştirdi (FFmpeg 8). Etkisi olmadığı için
  kullanılmadı.

## Önemli işlevler

- **`Decoder(codec)`:** `"h264"` ya da `"hevc"` için bir çözücü açar. Kodek adı kayıtta dosya adından gelir
  (`recording.Recording.codec`). Video kodeki olmayan ad `ValueError` verir.
- **`Decoder.decode(index, payload)`:** bir paketi çözer, çıkan kareleri döndürür.
- **`Decoder.flush()`:** akış bitince bekletilen kareleri verir. Drone'un akışında hiç kare kalmaz; başka kameralar
  (B-kareli akışlar) için gerekir.

## Ayarlar

Yok.

## Hata durumları

| Durum | Davranış |
|---|---|
| Bozuk veri | `DecodeError` (bir `ValueError`); çözücü kullanılmaya devam eder |
| I-kareden önce gelen P-kare (açılışta ya da kopmadan sonra) | `DecodeError`; sonraki I-karede çözme kendiliğinden düzelir. Drone'da en çok ~1 s. |
| Akışın ortasında bir P-kare kaybolursa | **Hata yok, işaret yok:** sonraki kareler sonraki I-kareye kadar yanlış referansla, sessizce bozuk çözülür (aşağıda) |

**Sessiz bozulma.** Sentetik bir akıştan ortadaki bir P-kare düşürüldü. Sonraki kareler hatasız çözüldü ve FFmpeg
onları bozuk diye işaretlemedi (`is_corrupt` yanlış). Haritalama için bu, hatadan kötü: Nested bozuk bir kareden yanlış
derinlik çıkarır.
- **Köprüde olmuyor:** köprü kare atınca her zaman I-kareye kadar bekliyor; TCP de veri kaybetmez.
- **Kayıtlarda olmamış:** H.264'ün kendi sayacına (`frame_num`) bakıldı. Bu sayaç her referans karede bir artar;
  atlaması kayıp kare demektir. 21 kaydın 111 922 karesinde hiç atlama yok. P-kareden önce gelen 64 zaman boşluğu
  (en uzunu 2,5 s) kayıp değil, geç teslimat.
- **Risk sürüyor:** drone'la kumanda arasındaki radyoda, örneğin uzak mesafede, kayıp olabilir. Önlem: kayıp kare
  koruması ([KORUMA](KORUMA.md)). Drone'un kendi akışında da gösterildi: bir kare düşürülünce sonrakiler hatasız ama
  bozuk çözülüyor.

## Ölçümler (2026-11-26, 21 video kaydı, 111 922 paket)

| Ölçü | Sonuç |
|---|---|
| Paket başına kare | Hepsinde hemen 1; bekletilen kare 0; akış sonunda kalan 0 |
| Çözme hatası | 0 |
| Kare türleri | I-kare 3 867 (kayıttaki I-kare işaretleriyle birebir), P-kare 108 055, B-kare 0 |
| Akış | H.264 High profil; her kare referans kare; `frame_num` 16'da bir başa sarıyor; kayıp kare 0 |
| Çözme süresi (kare başına) | Medyan 2,0 ms, p95 3,6 ms; en kötü 110 ms (tek sefer) |
| RGB'ye çevirme (1280×720) | Medyan 0,75 ms, p95 1,3 ms |

Saniyede 30 karede çözme, tek bir işlemci çekirdeğinin ~%6'sını kullanıyor.

Ölçen, geçici bir betikti. Faz 1'in ölçüm aracı aynı ölçümü yeniden üretecek ve faz raporuna yazacak.

## Testler

- **`tests/unit/test_decoder.py` (8 test):** PyAV'ın kodlayıcısıyla üretilen 64×48'lik sentetik akışlar. Her kare düz
  bir renk ve değeri karenin sırasını söylediği için, çözülen karenin hangi paketten çıktığı içeriğinden denetlenir.
  - H.264 ve H.265'te her paket hemen kendi karesini verir.
  - B-kareli akışta kareler bekletilir ve gösterim sırasıyla çıkar; numara yine doğru paketi gösterir; `flush` kalanları
    verir.
  - I-kare kaçınca P-kareler hata verir ve sonraki I-karede çözme düzelir.
  - Bozuk veri hata verir, sonrasında çözme sürer.
  - Video kodeki olmayan ve bilinmeyen adlar reddedilir.
- **`tests/integration/test_decoding.py`:** her gerçek kaydın ilk 90 paketi (3 I-kare). Her paket hemen tek kare
  veriyor; boyut doğru; I-kare işareti FFmpeg'in kare türüyle aynı. Bütün paketler yukarıdaki ölçümde bir kez çözüldü;
  her kapıda yeniden çözmek ~4 dakika sürerdi.

## 25010

- **Performans verimliliği (zaman davranışı):** kare başına 2 ms; çözücü bekletme eklemiyor.
- **Güvenilirlik (hata toleransı):** bozuk paketten sonra çözme kendiliğinden toparlanıyor.
- **Emniyet (risk tanımlama):** sessiz bozulma riski tanımlandı ve ölçüldü; önlemi [KORUMA](KORUMA.md).

## Bilinen sınırlar

- Çözücü kayıp kareyi kendisi fark etmez; bunu çözücüden önce kayıp kare koruması yapar ([KORUMA](KORUMA.md)).
- Çözme işlemcide yapılıyor. Ekran kartında çözme (`h264_cuvid`) mümkün ama gereksiz; ekran kartı Nested'e ayrılıyor.
