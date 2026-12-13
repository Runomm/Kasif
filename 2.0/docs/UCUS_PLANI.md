# Uçuş planı (Faz 6'nın uçuş testleri)

Faz 6'nın parçaları masada, kayıtla ve sahte köprüyle sınandı: canlı hat, emniyet bekçisi, pilot uyarıları, imzalı
bağlantı, fark taraması, hız ve yatay denetimleri. Bu plan, onların gerçek uçuşta sınanmasının adımlarıdır (PLAN, Faz 6:
"test uçuşları"). Sahibinin açık işlerinden uçuş isteyenler de aynı oturuma sığar.

**Kurallar** (AGENTS):
- Uçuş kararı sahibinindir. Her adım elle uçuşla yapılır; pilot kumandayı hiç bırakmaz.
- Otonom keşif yok. Sanal çubuk (otonom komut) bu planda yok: planlama ve keşifle birlikte (PLAN, "Sonra"), önce DJI'ın
  simülatöründe.
- Yer istasyonu elle uçuşta komut yollamaz; emniyetin düzeyini gösterir. Tek otonom komut gimbal taraması: kalkıştan
  sonra gimbal 30° aşağı iner ve geri gelir (fark kalibrasyonu, [FARK](bilesenler/FARK.md)).
- Kayıtlar depo dışında kalır (`2.0\data\kayitlar`); rapora yalnız sayılar ve şematik çizimler girer.

## Hazırlık

1. **Köprü 3.0.0 telefona** (sözleşme 3: her satır ve her kare imzalı; telemetride kumanda çubukları ve DJI'ın konum
   kaynağı). Eski köprü (2.0.1) yeni yer istasyonuyla bağlanmaz. Faz 6'nın commit'i `main`'e birleşince, asıl klasörde
   (DJI ve köprü anahtarları orada), telefon USB ile bağlı ve geliştirici kipi açıkken:

   ```powershell
   cd C:\Projects\DroneHaritalama\2.0\android_bridge; $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"; .\gradlew.bat installDebug
   ```

2. **Pil ve oda:** drone'un ve kumandanın pili en az %50; pervane koruması takılı; oda boş, ışık açık; kalkış
   tahtası yerde.
3. **Yer istasyonu** (kayıtla birlikte; `2.0` klasöründe):

   ```powershell
   .venv\Scripts\python scripts\istasyon.py --canli <telefonun IP'si> --kaydet
   ```

   Kayıt klasörüne köprünün akışı ve iki günlük yazılır: `izleme.jsonl` (hattın durumu) ve `emniyet.jsonl` (bekçinin
   kararları) ([KAYIT](bilesenler/KAYIT.md)).

## Adımlar

Her adımın sonunda kayıt kapatılabilir (pencereyi kapat) ya da süre; her adım ayrı kayıtsa inceleme kolaylaşır.

| Adım | Ne yapılır | Ne beklenir (başarı ölçütü) |
|---|---|---|
| 0. Masada el sıkışma | Drone açık, motor kapalı. İstasyonu aç; kumanda çubuklarını oynat. | Görüntü gelir; telemetrinin yaşı < 0,5 s, görüntünün < 1 s; şerit "tamam" (yerde yalnız bağlantı ve batarya bakılır). Telefonda "imzasız 0". Özette çubuklar ve konum kaynağı görünür. |
| 1. Masada bağlantı kopması | Telefonun Wi-Fi'ını 5 s kapat, aç. | Şerit önce "telemetri gecikiyor", sonra "bağlantı koptu" (elle uçuşta komut yok). Bağlantı dönünce imzalı yeni oturumla kendiliğinden toparlanır (≤ 5 s); kayıt sürer. |
| 2. İlk havalanma | Odanın ortasında 1–1,5 m'ye kalk. Sonra gövdeyle bir kez hızlı dön (~45°/s). Sonra yavaşça 0,7 m'nin altına in. | Kalkıştan 2 s sonra gimbal 30° aşağı iner, 1,5 s sonra döner; günlükte "video–telemetri farkı … ms" (150–250 ms). Hızlı dönüşte "Yavaş dön" öğüdü. 0,7 m'nin altında "alçak" uyarısı; DJI 0,5 m'de alçalmayı durdurur. |
| 3. Odada konum tutma (OPTI; sahibinin açık işi 3) | Desenli zeminin üstünde 1 m'de, çubuklara dokunmadan 60 s dur. | Konum kaynağı `MVO` (görüş). Yatay denetim yanlış alarm vermez. Drone'un kayması ölçülür: yatay denetimin 0,4 m'si ve GPU sürecinin yeniden başlama eşiği (≤ 10 s) buna göre yeniden bakılır. |
| 4. Yavaş tur ve yatay kayma (E uçuşu; sahibinin açık işi 2) | Gövdeyle yavaşça (≤ 20°/s) 360° dön. Sonra tahtanın üstünde sağ çubukla 1–2 m yana kay, geri gel. | Hız ve yatay denetimleri yanlış alarm vermez. Harita odanın duvarlarını gösterir. Karenin haritaya girdiği andaki yaşı %95'te ≤ 3 s. Nested'in ölçeği tahtayla sınanır. |
| 5. Altta eşya | 0,8 m'de bir masanın ya da kutunun üstünden yavaşça geç. | ToF sıçrar; zincir bunu "altta eşya" diye tanır (dikey denetimde tanıklar ayrılır), Nested şüpheli sayılmaz. DJI'ın yükselip yükselmediği gözle not edilir. |
| 6. Uçtan uca oda uçuşu | 5–10 dk, 31 Ekim'deki gibi: odanın çevresinde yavaş tur, köşelere bakış, başa dönüş. | Çökme yok. Karenin haritaya girdiği andaki yaşı %95'te ≤ 3 s. Emniyetin "dur" ve "yavaşla" süreleri gerekçeli (gerçek bir tehlikeye denk geliyor). Uçuştan sonra kayıt kayıttan kipte de işlenir; iki harita karşılaştırılır. |

Masada uçuşsuz yapılabilecek açık işler aynı oturuma eklenebilir: kalkış tahtasının dört denemesi (sahibinin açık işi
1) ve Mini 3'ün loş kaydı (açık iş 4).

## Uçuştan sonra

Her kayıt için (`2.0` klasöründe):

```powershell
.venv\Scripts\python scripts\istasyon.py <kayıt> --ozet
```

Özet şunları verir: hattın gecikmesi ve sırası (canlıda ölçülen), emniyetin düzeylerinde ve her bulguda geçen süre,
yollanan dur komutu, zincirin denetimlerinin tutmadığı anahtar kare sayısı (ortak kare, yön, dikey, hız, yatay),
telemetride çubukların ve konum kaynağının payı.

Ardından kayıttan kipte aynı kayıt:

```powershell
.venv\Scripts\python scripts\istasyon.py <kayıt> --olc
```

Canlı ile kayıttan kipin farkı, canlı hattın yükünü gösterir (aynı kareler, aynı motor). Sonuçlar Faz 6'nın uçuş
raporuna (FAZ6B) ve 25010 değerlendirmesine girer; eşikler veriyle yeniden ayarlanır (sahibinin kuralı: eşikler kalıcı
değil).

## Bu planda olmayanlar

- **Sanal çubuk ve dur komutunun uçuşta sınanması:** dur komutunun yolu sahte köprüyle uçtan uca sınandı
  (`tests/integration/test_safety_faults.py`); köprünün `stop`'u sanal çubuğu sıfırlar ve sanal çubuk kapalıyken
  etkisizdir. Sanal çubuk planlama ve keşifle gelecek; ilk denemesi DJI'ın simülatöründe (`sim_on`), pervanesiz.
- **Otonom gövde dönüşü** (fark kalibrasyonu): sahibinin kararını bekliyor; o zamana kadar pilota öğüt yeter.
- **İnce engel testi** (kablo, cam): PLAN'da ayrı.
