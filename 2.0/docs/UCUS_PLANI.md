# Uçuş planı: yeni istasyonla ilk gerçek uçuşlar

> 2026-12-18'de yeniden yazıldı (öneri; yer ve işlevler sahibinin kararı). İlk hâli 2026-12-12'de Faz 6 için
> yazılmıştı: istasyon o zaman yalnız izliyordu. Artık klavye, haritalama düğmesi, tarama ve keşif var; sahibinin
> kararıyla yazılımda kip kilidi yok (2026-12-17). Eski adımların hepsi aşağıda, yerleri değişti.

> **2026-12-19:** ilk gerçek otonom uçuş yapıldı ([UCUS_20261218](raporlar/UCUS_20261218.md)). Sıradaki, aşağıdaki "İkinci
> uçuş"; basamaklar genel plan olarak duruyor.

## İkinci uçuş (~10 dk; düzeltmeler gerçek drone'da)

Hazır olanlar (2026-12-19): gecenin düzeltmeleri `main`'de, köprü 3.0.2 telefonda. Akşamın işi (yüzey turu, refleks, daha
az sahte engel) sahibinin onayıyla `main`'e girince bu uçuşta sınanır. Uçuştan önce: **dizüstü prizde** (pilde ekran
kartı yavaşlar) ve **telefonun hotspot'unda** (ortak bir Wi-Fi'da değil; [KOPRU](bilesenler/KOPRU.md), "Hangi ağda
uçulur"), zemin desenli, ışık açık. Parmakların kumandanın çubuklarında olsun.

| Adım | Ne yapılır | Beklenen |
|---|---|---|
| 1 | Bağlan, kumandayla kalk, 1,2–1,5 m'de dur | Görüntü telefondaki kadar akıcı |
| 2 | Sağ çubuğu hafifçe it, bırak | Şeritte sorun yok; durum satırında hız görünür |
| 3 | "Tarama" | 25 bakış, ~80 s; drone yerinde |
| 4 | Haritada gözünle bak: drone'un baktığı yön ile yeşil okun yönü aynı mı | Aynı |
| 5 | "Keşif", curious, 3 dk | Drone **baktığı yöne**, sabit ve yavaş gider; durak sayısı 2'yi geçer. Gezecek yer bitince durumda "yüzey turu" yazar: duvara ve yere yakından, kamerayı eğerek bakar |
| 6 | Keşif sürerken çubuğa dokun | O an bırakır (telefon da kendisi bırakır) |
| 7 | İn, istasyonu kapat | Kayıt klasöründe `commands.jsonl` ve `harita.npz` var |

5'te drone baktığı yöne değil yana gidiyorsa hemen çubuğa dokun: yön düzeltmesi tutmamış demektir, uçuş biter.

**Üç basamak:** masa (uçmadan) → açık alan (komutlar ve emniyet) → oda (haritalama). Her basamak bir sonrakinin
güvencesi: önce frene bakılır, sonra yola çıkılır, sonra dar sokağa girilir.

**Kurallar** (AGENTS):
- Uçuş kararı sahibinindir; ajanlar uçurmaz. Otopilotu (Tarama, Keşif) pilot başlatır.
- Pilot kumandayı hiç bırakmaz. Dört fren var: kumandanın çubuğu, kumandada Duraklat, Boşluk (DUR), "Bırak".
- Kayıtlar depo dışında kalır (`2.0\data\kayitlar`); rapora yalnız sayılar ve şematik çizimler girer.

## Bağlantı: uçarken Wi-Fi, USB değil

```text
Drone ~~radyo~~ Kumanda (RC-N1) ──USB── Telefon (köprü) ~~hotspot (Wi-Fi)~~ Dizüstü (istasyon)
```

Telefonun tek USB ucu var ve onu kumanda kullanır. Bu yüzden istasyondaki "USB (kumandasız)" yalnız köprünün kendisini
denemek içindir (drone'suz); drone'la yapılan her iş Wi-Fi'dandır. Bugüne kadarki bütün gerçek kayıtlar da böyle
çekildi: 28 Ekim – 4 Aralık arasında ~53 dakikalık uçuşta kumandanın drone'la bağlantısı hiç kopmadı; görüntü 30
kare/s aktı, iki kez boşluk oldu (29 Ekim'de 7 s, 5 Kasım'da 2,5 s).

## Hazırlık (her uçuştan önce, ~5 dk)

1. **Piller:** drone, kumanda ve telefon en az %50. Kumandanınki unutuluyor: 28 Ekim'deki uçuşta DJI "kumandanın pili
   düşük" uyarısı verdi.
2. **Telefon:** hotspot açık. Kumandayı tak; köprü uygulaması açılır, ekranında "sözleşme 3" yazar.
3. **Kumanda:** kip anahtarı N'de (Normal). Sanal çubuk bugüne dek yalnız bu kipte denendi.
4. **Dizüstü:** telefonun hotspot'una bağlan. Hareketli duvar kâğıdını (Wallpaper Engine) ve tarayıcıyı kapat: ekran
   kartı yalnız istasyona kalsın.
5. **İstasyon:** asıl klasörde

   ```powershell
   cd C:\Projects\DroneHaritalama\2.0; .venv\Scripts\python scripts\istasyon.py
   ```

   "Nested hazır" yazınca "Bağlan". Adres alanı telefonun adresini kendisi bulur (telefonun ekranındakiyle aynı
   olmalı). "Kaydet" işaretli kalsın: her uçuş veridir.

## 1. basamak: masa (motorlar kapalı, ~10 dk)

Drone yerde, çevresi boş. Pervaneleri sökmek gerekmez, çünkü hiçbir adım motorları çalıştırmaz; yeter ki:
- klavyede **T, L ve W'ye basma**;
- kumandanın **iki çubuğunu birden içe ve aşağı çekme** (motorları bu çalıştırır). M6'da yalnız sağ çubuk ileri itilir.

| Adım | Ne yapılır | Beklenen |
|---|---|---|
| M1 | Bağlan | Başlıkta "canlı: <adres>"; görüntü akar; telemetrinin yaşı < 0,5 s, görüntünün < 1 s; şerit "TAMAM" |
| M2 | Drone'u elinle çevir, kumandanın tekerleğiyle kamerayı oynat | Görüntü ve "dönüş °/s" izler |
| M3 | F, F, R | Kamera 10°'lik adımlarla, 1 s arayla eğilir ve kalkar |
| M4 | "Haritalamaya başla", sonra durdur | Yerdeyken harita başlamaz ("kalkış bitince"); düğme yazısı değişir |
| M5 | ↑'ya bir kez dokun | "Klavye: sanal çubukta" ya da DJI'ın reddetme nedeni; drone kıpırdamaz |
| M6 | ↑'ya dokun, kumandanın yalnız sağ çubuğunu ileri it, bırak | "Kumanda devraldı: klavye bıraktı"; bırakınca klavye geri almaz |
| M7 | ↑'ya dokun, kumandada Duraklat'a bas | "DJI sanal çubuğu kapattı" |
| M8 | 3B haritayı aç, o pencere öndeyken Boşluk | "DUR" |
| M9 | Telefonun hotspot'unu 5 s kapat, aç | "Bağlantı koptu", sonra kendiliğinden toparlanır; kayıt sürer |
| M10 | Evde (GPS zayıf) "DJI kalkışa izin vermiyor: GPS zayıf" yazarsa U, onayla | "GPS'siz kalkışa izin verildi" |

M5 ya da M7 beklendiği gibi olmazsa klavye ve otopilot uçuşta kullanılmaz; kumandayla uçuş ve haritalama yine yapılır.

**Dizüstü pilde mi uçacak?** Fişten çekilince ekran kartı yavaşlar. Dışarı çıkmadan bir kez ölçülür (~1 dk): fişli ve
fişsiz 3 karelik pencerenin süresi. 1,5 s'yi aşıyorsa dışarıda daha yavaş dönülür ya da güç kaynağı götürülür.

**İsteğe bağlı: DJI'ın simülatörü** (7e). Uçuş denetleyicisi uçuşu taklit eder, motorlar dönmez; pervaneler yine de
sökülür ve sonunda drone kapatılıp açılır. Yönler için gerekmiyor: köprünün sanal çubuğu bu drone'da simülatörde iki
kez sınandı ve o günden beri değişmedi ([KOPRU](bilesenler/KOPRU.md), "Sanal çubuğun yönleri").

## 2. basamak: açık alan (komutlar ve emniyet, ~15 dk)

**Neden önce dışarısı:** klavye ve otopilot gerçek drone'u ilk kez sürecek. Açık alanda yanlış bir hareketin bedeli
birkaç metre boşluktur; odada duvardır. GPS de drone'u yerinde tutar ve kalkış kilidi olmaz.

**Yer:** insansız, düz, çimen ya da beton; en az 10 m açıklık; haritada görünecek bir şey 3–6 m uzakta (bina duvarı,
araba, çalı). Rüzgâr hafif. Alacakaranlık değil: aşağı bakan kamera ışık ister.

| Adım | Ne yapılır | Başarı ölçütü |
|---|---|---|
| A1 | Kumandayla kalk, 1,5 m'de 30 s dur | 2 s sonra kamera 30° iner ve döner (fark ölçümü); drone kaymaz |
| A2 | Klavye: ↑ ↓ ← → A D W S, her biri ~1 s | Her tuş doğru yöne; bırakınca drone durur |
| A3 | Frenler: ↑ basılıyken (a) kumandanın çubuğu, (b) Boşluk, (c) Duraklat | Üçünde de hemen bırakır; klavye geri almaz |
| A4 | **Önce** kamerayı yere eğ (F'ler, −40°), **sonra** "Haritalamaya başla", A ya da D ile yavaşça dön | "Ölçek bekleniyor" ~5 bakışta kalkar, harita çizilir |
| A5 | "Tarama" (yerinde 360, ~1–2 dk) | Biter; drone yerinde kalır (± 0,5 m); "1 parça" |
| A6 | İkinci bir Tarama başlat, ortasında Boşluk | Hemen bırakır |
| A7 | Klavyeyle 2 m'ye çık; yine Tarama | Harita büyür; nesnelerin uzaklığı gözle doğru |
| A8 | İstersen "Keşif", curious, 2 dk | Gider, bakar, başlangıca döner |
| A9 | L ile iniş; drone isterse yeniden L | İner; kayıt ve günlükler klasörde |

**Haritanın iki altın kuralı** (4 Aralık'ın uçuşu bugünkü istasyona oynatılarak öğrenildi: ikisine de uyulmamıştı,
210 saniyeden haritaya tek küp çıkmadı):
1. **Yere bakarak başla.** Ölçek, zemin kadrajdayken ToF'la doğrulanır; o ana dek harita çizilmez. Ufka bakarak uçmak
   haritayı hiç başlatmaz. Doğrulandıktan sonra ufka da bakılabilir.
2. **Kamerayı birden çevirme.** Art arda iki bakış 45°'den uzaksa zincir kopar. Kumandanın tekerleği hızlıdır; F ve R
   güvenlidir (10°, 1 s'de).

Dışarıda beklenenler: gökyüzüne bakan kareler haritaya bir şey eklemez; 6 m'den uzağı çizilmez; uzak ve düz sahnede
Nested uzaklığı 2–3 kat yanlış bulabilir (DURUM, Faz 3 madde 6).

## 3. basamak: oda (haritalama, 15–20 dk)

Önce: ışık açık, zemin desenli, oda boş, pervane koruması takılı. GPS zayıfsa U (M10).

| Adım | Ne yapılır | Başarı ölçütü |
|---|---|---|
| O1 | Kumandayla kalk, desenli zeminin üstünde 1 m'de, çubuklara dokunmadan 60 s (sahibinin açık işi 3) | Konum kaynağı `MVO`; kayma ölçülür |
| O2 | 0,7 m'nin altına yavaşça in, geri çık | "alçak" uyarısı; DJI 0,5 m'de durdurur |
| O3 | Kalkış tahtasının üstünde 1–2 m yana kay, geri gel (E uçuşu; açık iş 2) | Hız ve yatay denetimleri yanlış alarm vermez |
| O4 | Odanın ortasında "Haritalamaya başla", "Tarama" | Harita duvarları gösterir; karenin haritaya girişi %95'te ≤ 3 s |
| O5 | Bir masanın ya da kutunun üstünden 0,8 m'de yavaşça geç | Zincir "altta eşya" der, kopmaz |
| O6 | Gövdeyle bir kez hızlı dön (~45°/s) | "Yavaş dön" öğüdü |
| O7 | Elle 5–10 dk tur ya da (sahibi isterse) Keşif | Çökme yok; "dur"ların nedeni gerçek |

**Bilinen sorun, odada önemli:** kadrajı yalnız düz bir duvar doldurunca Nested onu yarı uzaklıkta görüyor (simde 2 m
yerine ~0,7 m; DURUM, "Sahte engeller"). Keşif yolu kapalı sanıp erken dönebilir; emniyet yönünde bir hatadır.

## Ters giderse

| Olan | Yapılacak |
|---|---|
| Drone beklenmedik hareket ediyor | Kumandanın çubuğunu it: klavye ve otopilot o an bırakır |
| "Zincir koptu" | Son bilinen yere yavaşça bak; ~15 s'de bağlanmazsa kamerayı yere eğ, "Yeni harita" |
| "Ölçek bekleniyor" kalkmıyor | Zemin kadrajda mı (kamera −30°'den aşağıda), drone dönüyor mu? Düz, engebesiz bir yere git |
| "Bağlantı koptu" | Kumandayla uç; istasyon kendiliğinden yeniden bağlanır |
| "Harita geride" | Dur, bekle; sürerse daha yavaş dön |
| Pencere dondu | Klavye 0,3 s'de bırakır; kumandayla in |

## Uçuştan sonra

Her kayıt için (`2.0` klasöründe):

```powershell
.venv\Scripts\python scripts\istasyon.py <kayıt> --ozet
```

Özet: hattın gecikmesi ve sırası, emniyetin düzeylerinde ve her bulguda geçen süre, zincirin tutmayan denetimleri,
telemetride çubukların ve konum kaynağının payı. Klavyenin ve otopilotun günlükleri de kaydın klasöründe (`elle.jsonl`,
`otopilot.jsonl`). Ardından aynı kayıt kayıttan kipte:

```powershell
.venv\Scripts\python scripts\istasyon.py <kayıt> --olc
```

İki kipin farkı canlı hattın yükünü gösterir. Sonuçlar uçuş raporuna (FAZ6B) ve 25010 değerlendirmesine girer; eşikler
veriyle yeniden ayarlanır (sahibinin kuralı: eşikler kalıcı değil).

Masada yapılabilecek öteki açık işler (kalkış tahtasının dört denemesi, loş kayıt, kamera eğimi: DURUM, "Sahibin açık
işleri" 1, 4, 7) aynı oturuma sığar.

## Bu planda olmayanlar

- **Otonom gövde dönüşüyle fark kalibrasyonu:** sahibinin kararını bekliyor; pilota öğüt yeter.
- **İnce engel testi** (kablo, cam): PLAN'da ayrı. O güne dek odada kablo ve cam varsa Keşif yapılmaz.
