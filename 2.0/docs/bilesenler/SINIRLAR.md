# Telemetri sınırları (`kasif.limits`)

## Ne için

Telemetri drone'un hızını, yüksekliğini, açılarını ve pilini taşır. Değer yolda bozulabilir: DJI'da, radyoda, köprüde
ya da bir yazılım hatasıyla. Bozuk bir açı karenin yönünü, dolayısıyla haritayı bozar. Bozuk bir yükseklik dikey
denetimi şaşırtır. Bekçi, fiziksel olarak imkânsız değeri haritaya ve emniyete ulaşmadan ayıklar. Karar
[0011](../karar/0011-kare-secimi-ve-saglamlik.md)'in "telemetri sınırları" maddesidir; sahibinin kuralı: "kalitesiz veri
gitme ihtimaline karşı büyük sıçramalara dikkat edilmeli".

```mermaid
flowchart LR
    t["Telemetri örneği"] --> m{"Mutlak sınırın<br/>içinde mi?"}
    m -- hayır --> at["Örnek atılır,<br/>sayılır, günlüğe yazılır"]
    m -- evet --> s{"Son kabul edilen örneğe göre<br/>sıçrama makul mü?"}
    s -- hayır --> at
    s -- evet --> k["Kabul: Assembler'a gider"]
    at --> g{"Aynı alan 10 s'de<br/>3. kez mi aştı?"}
    g -- evet --> u["Alan güvenilmez: uyarı"]
```

## Girdi ve çıktı

- **Girdi:** `protocol.Telemetry` örnekleri, geliş sırasıyla (10 Hz).
- **Çıktı:** `TelemetryGuard.check(sample)` → `Verdict`:
  - `accepted`: örnek kullanılabilir mi;
  - `violations`: aşmalar (`Violation`: alan, tür, değer, aşılan sınır, an);
  - `untrusted`: şu an güvenilmez sayılan alanlar.
- `TelemetryGuard.rejected`: atılan örnek sayısı.

## Nasıl çalışır

### İki tür sınır

**Mutlak sınır:** değer hiç olamayacak yerde. Benzetme: termometrenin 300 °C göstermesi; ne olursa olsun yanlıştır.

| Alan | Aralık | Gerekçe |
|---|---|---|
| Yer hızı (yatay) | 0–30 m/s | Mini 3 en çok 16 m/s uçar; 10,7 m/s'lik arka rüzgârla yere göre ~27 m/s olabilir |
| Dikey hız | −10…10 m/s | Mini 3 en çok 5 m/s çıkar, 3,5 m/s iner; pay bırakıldı |
| Yükseklik | −500…3000 m | Kalkış noktasına göre; eksi olabilir (çatıdan kalkıp aşağı inen drone) |
| ToF | 0–15 m | Menzili ~8 m |
| Pil | 0–100 % | |
| Gövde açıları | −180…180° | |
| Gimbal pitch | −135…90° | Mekanik aralığı geniş tutuldu |

**Sıçrama sınırı:** değer, fiziğin izin verdiğinden hızlı değişmiş. Benzetme: arabanın hız göstergesi bir saniyede
0'dan 100'e çıkıyor; araba bunu yapamaz, gösterge yanılıyor. Bozuk değerlerin çoğu mutlak sınırın içinde kalır; onları
bu sınır yakalar. Değişim son kabul edilen örneğe göre ölçülür; izin verilen = hız sınırı × geçen süre + bir ölçüm
adımı payı. Pay, DJI'ın yuvarlamasından gelen tek adımlık oynamanın sıçrama sayılmamasını sağlar (hız 0,1 m/s,
yükseklik 0,1 m adımla gelir).

| Alan | En hızlı değişim | Pay |
|---|---|---|
| Yer hızı, dikey hız | 20 m/s² (Mini 3'ün sert freninden hızlı) | 0,2 m/s |
| Yükseklik | 15 m/s | 0,2 m |
| Pil | 5 %/s | 1 % |
| Gövde ve gimbal açıları | 720°/s (DJI'ın en hızlı dönüşünün birkaç katı) | 1° |

Açılarda 179°'den −179°'ye geçiş 2°'lik dönüş sayılır, 358° değil. ToF'un sıçrama sınırı yok: drone bir eşyanın
üstüne gelince değer bir anda değişir; bu bozulma değil (karar 0011, üç tanık).

### Zaman

Köprünün zamanı yalnız ileri gider. Aynı zamanlı ya da biraz geri giden örnek, yinelenen ya da sırası karışmış
mesajdır; atılır. 1 s'den çok geri giden örnek ise telefonun saatinin ayarlanmasıdır: kabul edilir ve sıçrama
denetimi o örnekten yeniden başlar. Yoksa saat ayarlandıktan sonra bütün örnekler atılırdı.

### Atma ve güvenilmezlik

Sınırı aşan örnek bütünüyle atılır: bir alanı bozuk gelen örneğin öteki alanlarına da güvenilmez. Atma sayılır ve
günlüğe yazılır. Aynı alan 10 s içinde 3 kez aşarsa o alan güvenilmez sayılır ve uyarı verilir; 10 s aşma olmazsa
yeniden güvenilir olur. İstasyon hiçbir durumda çökmez.

Assembler her örneği önce bekçiye sorar ([KAYNAK](KAYNAK.md)). Atılan örnek hiçbir kareye girmez: kare, sağlam iki
örnek arasından ara değerlenir.

### Kayıtlardaki sonuç (2026-12-01)

Bütün kayıtların 46 116 telemetri örneği bekçiden geçirildi; 37'si atıldı, hepsi beş kayıtta:

| Kayıt | Ne oldu | Atılan örnek |
|---|---|---|
| `20261028_163807_649` (simülatör) | Uçmazken yükseklik −942 m, dikey hız −46 m/s | 23 |
| `20261026_010004_001` (simülatör) | Uçmazken dikey hız 11,6 m/s; yaw sıçraması | 6 |
| `20261028_163748_883`, `20261028_164912_482` (simülatör) | Birer yaw sıçraması | 2 |
| `20261028_225147_899` (gerçek drone) | Kaza: gövde 0,1 s'de −39°'den −148°'ye döndü (ters döndü), "uçuyor" bilgisi düştü; ardından yükseklik sıçradı | 6 |

Normal uçuşlarda hiç atma yok. Atılanlar simülatörün anlamsız değerleri ve kazanın kendisi; ikisi de haritaya
girmemeli.

## Önemli işlevler

- **`limits.values(sample)`:** örnekteki sınırı olan alanlar. Yer hızı, kuzey ve doğu hızlarının bileşkesidir.
- **`TelemetryGuard.check(sample)`:** zamanı, mutlak ve sıçrama sınırlarını denetler; atar ya da kabul eder.
- **`TelemetryGuard._forget(t)`:** 10 s'den eski aşmaları unutur; aşması kalmayan alan yeniden güvenilir olur.

## Ayarlar

Yok; sınırlar kodda, gerekçeleriyle (`ABSOLUTE`, `RATES`, `REPEAT`, `REPEAT_MS`, `CLOCK_RESET_MS`). Mini 3'ten başka bir
drone gelirse hız sınırları onun özelliklerine göre gözden geçirilir.

## Hata durumları

| Durum | Davranış |
|---|---|
| Mutlak sınırı aşan değer | Örnek atılır, sayılır, günlüğe yazılır |
| Son kabul edilen örneğe göre imkânsız sıçrama | Aynı |
| Yinelenen ya da sırası karışmış örnek (zaman ilerlemedi) | Aynı |
| Saat 1 s'den çok geri gitti | Kabul; sıçrama denetimi yeniden başlar, uyarı |
| Aynı alan 10 s'de 3 kez aştı | Alan güvenilmez; uyarı. Aşmalar biterse yeniden güvenilir |
| Alan yok ya da `null` | Denetlenmez (bilinmiyor) |

## Testler

- **`tests/unit/test_limits.py` (10 test):**
  - Alanların çıkarılması; eksi yükseklik kabul (çatıdan kalkış), 40 m/s yer hızı ve kayıttaki −942 m atılır.
  - Sıçrama son kabul edilen örneğe göre: 0,1 s'de 0'dan 10 m/s'ye atılır; tek adımlık oynama ve 3 s'de 10 m/s'ye
    çıkış kabul.
  - Açı 179°'den −179°'ye geçer; ToF sıçrayabilir; 0,1 s'de 120° dönüş atılır.
  - Zaman: yinelenen ve biraz geri giden örnek atılır, 4 s geri giden kabul edilir (saat ayarı).
  - Üç aşmada alan güvenilmez, aşmalar bitince yeniden güvenilir.
  - Dikey hız, ToF, pil ve gimbal pitch'in mutlak sınırları.
- **`tests/unit/test_source.py`:** Assembler, sınırı aşan örneği kullanmaz; kare sağlam iki örnek arasından ara
  değerlenir.
- **`tests/unit/test_protocol.py`:** yeni alanların (`vel`, `alt`, `tof`, `bat`) okunması ve bozuklarının reddi.

## 25010

- **Güvenilirlik (hata toleransı):** bozuk telemetri istasyonu çökertmez; ayıklanır ve sayılır.
- **Emniyet (risk sınırlama):** imkânsız değer haritaya ve emniyet denetimine ulaşmaz.
- **Bakım kolaylığı (test edilebilirlik):** her sınırın testi var; kayıtlarla doğrulandı.

## Bilinen sınırlar

- **Zehirli taban:** sıçrama son kabul edilen örneğe göre ölçülür. Uzun bir boşluktan sonra gelen ilk örnek bozuksa
  (izin verilen değişim boşlukla büyüdüğü için) kabul edilebilir. O zaman sonraki sağlam örnekler, izin verilen değişim
  yeniden büyüyene kadar atılır: en çok boşluk kadar süre (açılarda en çok 0,5 s). Kayıtlarda görülmedi; olursa
  güvenilmez sayılan alanın tabanını silmek çözüm olur.
- **Kaza anı atılır:** kazada gövde 720°/s'den hızlı döner; bu örnekler atılır. Haritaya zararı yok, ama Faz 6'nın
  emniyet denetçisi kazayı ham telemetriden de görmeli.
- **Bir alanı bozuk örneğin bütünü atılır:** ör. yalnız yükseklik bozuksa açılar da kullanılmaz. Kayıtlarda bozulmalar
  uçmazken ya da kazada oldu; yalnız bozuk alanı atmak gerekmedi.
