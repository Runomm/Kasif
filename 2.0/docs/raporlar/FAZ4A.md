# Faz 4a raporu: tek parça harita ve ToF'la ölçek

- **Tarih:** 2026-12-08/09
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (bu raporun commit'i: git log)

## Ne yapıldı

Faz 4a, zincirin yerlerini ve Nested'in derinliğini birleştirip odanın üç boyutlu şeklini çıkaran haritanın ilk
adımıdır (karar 0005: 4a tek parça TSDF, 4b boş ve bilinmeyen alan, 4c ESDF). İlk iş ToF'la ölçek düzeltmesi ve yükseklik
çapasıydı (PLAN; karar 0011, "ToF'un yeri").

```mermaid
flowchart LR
    secici["Kare seçici"] --> zincir["Zincir"]
    tof["ToF + barometre"] --> olcek["ToF'la ölçek (kasif.scale)"]
    olcek -->|"çarpan, yavaşça"| zincir
    olcek -->|"yükseklik çapası"| zincir
    zincir --> harita["Harita: TSDF (kasif.mapping, Open3D)"]
    harita --> ag["Yüzey (üçgen ağı)"]
    ag --> olcu["Doğruluk: gerçek yüzeyle (veri setleri)"]
    ag --> goz["Göz denetimi: kayıttan harita (kendi uçuşlarımız)"]
```

Sahibinin 2026-12-08 kararıyla indirme serbest kaldı: Open3D (karar 0013) ve ICL-NUIM oturma odası indi.

## Bileşenler ve önemli işlevler

- [OLCEK](../bilesenler/OLCEK.md), `kasif.scale`:
  - `floor_height`: Nested'in derinliğinde zemini bulur (yukarı bakan, ufkun en az 20° altında görülen yüzeylerin en
    alçak kalabalık düzeyi).
  - `Scale`: ToF / Nested oranlarının benzer bakıştan (±20°) ortancası (son 61 ölçüm); eşyayı barometre ve Nested
    tanıklarıyla ayırır; zincire uygulanan çarpan kestirime anahtar kare başına en çok %2 yaklaşır.
  - `Anchor`: yükseklik çapası.
- [HARITA](../bilesenler/HARITA.md):
  - `kasif.mapping`: TSDF (Open3D, işlemcide, 4 cm), zincirden harita (şüpheli kare girmez), karşılaştırma ölçüleri,
    taramadan derinlik.
  - `kasif.replay` ve `scripts/harita.py`: kayıttan harita, yerçekimine göre doğrultulmuş.
- [VERI_TESTI](../bilesenler/VERI_TESTI.md):
  - `kasif.icl`: ICL-NUIM okuyucusu.
  - `euroc.Ground`: lazer taramasından ToF'un taklidi.
  - Veri testine `--olcek`, `--capa`, `--harita` (zincirden harita; pencere boyu deneyi).
- [Karar 0013](../karar/0013-harita-kutuphanesi.md): haritanın kütüphanesi Open3D.

## Kapı sonuçları

| Adım | Sonuç |
|---|---|
| Stil (`ruff check`) | temiz |
| Biçim (`ruff format --check`) | temiz (141 dosya) |
| Tip (`mypy --strict`) | temiz (35 kaynak dosya) |
| Testler (birim / entegrasyon / sistem) | 428 testin 427'si geçti |
| Kapsam | %98,44 (yeni bileşenler: icl %100, mapping %100, replay %94, scale %97) |

Kalan tek test ortama bağlı yeniden başlama süresi (`test_process_restarts_after_a_crash`, eşik ≤ 10 s): 2026-12-09'da
dört koşuda 10,4–12,8 s (kurulum 8,3–10,6 s, ısınma 1,7 s); 2026-12-05'te sıcak başlama 8,6–9,1 s idi. Faz 4a'nın kodu
motor sürecinin yoluna dokunmuyor: içe aktarmalar aynı, Open3D orada yüklenmiyor, yeni paketler açılışta çalışan dosya
kurmadı. Ekran kartı serin (52 °C). Bu test geçmişte de ortam yüzünden kaldı (DURUM, "Sıradaki işler" 1). Kabulü
sahibinin kararı; makine dinlenikken (yeniden başlatıldıktan sonra) yeniden denenebilir. Günlükler
`data\araclar\olcek_20261208\kapi_tam*.log`.

## Ölçümler (25010)

İşlevsel uygunluk (doğruluk); ayrıntı ve tablolar [HARITA](../bilesenler/HARITA.md) ve [OLCEK](../bilesenler/OLCEK.md),
"Ölçüm". Eşik yok: 4a'nın çıkışı taban çizgisi (KALITE, "Eşiklere notlar").

| Ölçü | Değer | Not |
|---|---|---|
| Haritanın doğruluğu (ortanca uzaklık, ölçekli) | TUM 9,1 cm; ICL-NUIM 10,3; EuRoC 30,5 | 9, 4, 6 dizinin ortancası |
| Haritanın tamlığı | TUM 8,9 cm; ICL-NUIM 8,1; EuRoC 10,5 | |
| F, 10 cm içinde | TUM %58; ICL-NUIM %52; EuRoC %27 | 5 cm: %33, %30, %14 |
| Pencere boyu (yer gerçek): doğruluk; F 5 cm | 1 kare 17,8 cm, %34; 3 kare 11,5 cm, %37; 6 kare 11,0 cm, %41 | gerçek derinlikle 1,1 cm, %95 |
| ToF'la ölçek, EuRoC: yolun hatası (ATE) ortancası | 54,2 → 45,5 cm; 1 m'de kayma %14–23 → %7–13 | V2_03 kötüleşiyor (zincirin uzunluk hatası) |
| ToF'la ölçek, EuRoC: haritanın tamlığı | 18–39 → 10–17 cm | |
| Kendi drone'umuz (C): Nested'in zemin yüksekliği | %17 fazla (oran 0,86); ToF + 2,3 cm tahtayı 1 mm içinde | aşağı bakış, 1,06 m |
| Kendi drone'umuz (D): ToF'la ölçek | ileri bakışta devre dışı (2 ölçüm), sonuç ToF'suzla aynı | ilk kuralla zararlıydı (ölçek 1,42) |
| Yükseklik çapası, EuRoC | ATE ortancası 45,5 → 44,8 cm (karışık) | canlıda kapalı (öneri) |
| Performans: haritaya işleme | kare başına ~2 ms, işlemcide | ekran kartı Nested'e kalır |
| Kaynak: haritanın belleği | blok başına ~10 KB; 31 Ekim oda haritası ~3 100–3 300 blok (~32 MB) | |

## Sahibin kararını bekleyenler (rapor yazılırken)

1. **Göz denetimi** (açık iş): 31 Ekim oda uçuşunun haritası iki kipte; çift duvar, ortada duvar, boşluk; kayıttan kip
   canlıdan kötü mü; odanın gerçek boyu 6,6–7,0 × 8,7–8,9 m'yi tutuyor mu.
2. **6 karelik arka plan katmanı:** haritayı biraz iyileştiriyor (F %37 → %41). Öneri: 4b ve döngü kapamadan sonra.
3. **Yükseklik çapası:** belirgin kazanç yok. Öneri: canlıda kapalı; tahtayla iç mekânda yeniden ölçülsün.
4. **ToF'la ölçek:** öneri: açık, iki yeni kuralıyla (dik zemin, benzer bakış).
5. **Haritanın başlangıç değerleri:** küp 4 cm, en uzak derinlik 6 m, en az 1 kare (veriyle iyileştirilir).

## Sahibin kararları

Faz 4'ün sonunda birlikte verildi (2026-12-09/10): [FAZ4C](FAZ4C.md), "Sahibin kararları (Faz 4)".

## Plandan sapmalar

- Haritanın kütüphanesi: plan, indirme yasağı yüzünden TSDF'i PyTorch'la yazmaktı; sahibinin izniyle Open3D
  (karar 0013).
- ToF'la ölçek dört turda olgunlaştı (her biri ölçümle; ayrıntı [OLCEK](../bilesenler/OLCEK.md), "Ölçüm"):
  1. Ölçek ilk ölçümle birden sıçrayınca zincir bölündü (EuRoC'un 6 dizisinin 5'i): çarpan artık yavaşça değişiyor.
  2. 15 ölçümlük ortanca kendisi oynayıp yolu büktü: 61 ölçüm (EuRoC'ta ATE ortancası 54 → 45 cm).
  3. D uçuşunda ileri bakışta zemin yatık göründü, ölçek 1,42 çıktı ve zarar verdi: zemin ufkun en az 20° altında
     görülmeli.
  4. Nested'in ölçeği bakışa göre değişiyor (C'de aşağı bakarken +%17, D'de ileri bakarken −%14): ölçek benzer
     bakıştan alınır; benzer bakıştan ölçüm yoksa Nested'e güvenilir.
- Veri seti paketi 2'nin yalnız ICL-NUIM'i indi; TartanAir V2 4b'de (boş alanın gerçeği için).

## Bilinen sınırlar ve açık konular

- ToF'la ölçek yalnız zeminin dik göründüğü bakışları düzeltir: iç mekânda gimbal aşağıdayken. İleri bakan dış uçuşta
  (D) kendiliğinden devre dışı.
- D'nin kayıttan kipinde 7 ölçümün ortancası 1,58 çıktı (beklenen 0,86–1,16); ölçümler kalkış ve inişteki hızlı
  tırmanışta alınmış. ToF'un 0,1 m'lik adımları ve barometreyle gecikmesi olası neden; "drone dikeyde durgunken ölç"
  kuralı incelenecek.
  İncelendi (2026-12-09): neden dikey hız değil, eğik bakışta ToF ile kameranın farklı yüzeyleri ölçmesi (OLCEK,
  "Ölçüm").
- Bütün zincirin ölçeği pencerelerinkinden ±%10–20 ayrılıyor (zincirin biriken yön kayması; EuRoC V2_03'te ToF'la
  ölçek doğrulanınca bu fark açığa çıktı). Döngü kapama düzeltecek (Faz 5).
- `TOF_OFFSET_M` (2,3 cm) tek kayıttan (C); tahtanın dört denemesiyle yeniden ölçülmeli (sahibinin açık işleri, 1).
- Harita tek parça: kayma haritaya olduğu gibi girer. Boş ve bilinmeyen alan, zayıf karelerin sarı işareti 4b'de.

## Sonraki faz

4b: boş ve bilinmeyen alan, zayıf karelerin işareti (sarı alanlar).
