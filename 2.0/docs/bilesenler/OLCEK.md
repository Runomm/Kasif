# ToF'la ölçek (`kasif.scale`)

## Ne için

Nested derinliği metreyle verir, ama ölçeği sahneye göre şaşabilir: EuRoC'un drone uçuşlarında yol gerçeğinden
%10–25 kısa çıktı (gerçeğe oturtmak için 1,12–1,30 katına büyütmek gerekti; Faz 3'ün taban çizgisi). Ölçek hatası haritayı ve yolu aynı oranda büyütür ya da küçültür; Faz 3'te yolun hatasının
yarısı buradan geliyordu. ToF ise drone'un tam altındaki ilk yüzeye uzaklığı doğrudan ölçer (karar 0011, "ToF'un
yeri"; sahibinin önerisi).

Benzetme: Nested'in cetveli biraz esnek. ToF tek bir noktada doğru ölçen ikinci bir cetvel. İkisi aynı şeyi, kameranın
zemine yüksekliğini ölçünce, oranları esnemeyi verir.

```mermaid
flowchart LR
    pencere["Pencerenin derinliği (Nested)"] --> zemin["Zemini bul: kameranın yüksekliği (Nested'in ölçeğinde)"]
    tof["ToF + barometre (telemetri)"] --> tanik["Altta eşya var mı? (iki tanık)"]
    zemin --> oran["Oran = (ToF + algılayıcının yeri) / Nested"]
    tanik --> oran
    oran --> ortanca["Son 61 oranın ortancası = ölçek"]
    ortanca --> zincir["Zincir sonraki pencereleri bu ölçekle çarpar"]
```

## Girdi ve çıktı

- **Girdi (her yerleştirilen şüphesiz kare):** penceredeki derinliği (m, Nested'in ölçeğinde) ve kamerası; gimbalin
  yönü (kameradan dünyaya); dünyanın yukarısı (KDA'da (0, 0, −1)); ToF (m; DJI kullanmıyorsa yok) ve barometrik
  yükseklik (m).
- **Çıktı:** `Scale.value`, son geçerli oranların ortancası; ölçüm yokken 1. Zincir pencerenin derinliklerini ve yer
  değişimlerini bununla çarpar (`scale.scaled`).

## Nasıl çalışır

1. **Nested'in yüksekliği** (`floor_height`): derinliğin her pikseli noktaya çevrilir ve gimbalin yönüyle dünyaya
   döndürülür (kamera merkezde kalır). Her noktanın yüzey yönü komşu noktalardan bulunur; yönü yukarıyla 15°'den küçük
   açı yapanlar yatay yüzeydir (zemin, masanın üstü). Yalnız ufkun en az 20° altında görülen noktalar sayılır: yatık
   görülen zemini Nested kısa buluyor (D uçuşu, aşağıda). Yatay noktaların yükseklik dağılımında en alçak kalabalık
   düzey (noktaların en az %5'i, 6 cm'lik dilimde) zemindir. Masa da yataydır ama zeminden yüksektir; en alçağı seçmek
   onu ayırır. Zemin kameraya 24 cm'den yakınken hesap çöküyor, harita duruyordu; yerden kalkıp inen ilk simülasyonda
   bulundu, düzeltildi (2026-12-23). Gerçek drone da inerken bu yüksekliklerden geçer.
   - **Masa zemin sanılmaz** (2026-12-19): bulunan düzlemin 15 cm'den aşağısında, ufkun 20° altında, noktaların %1'inden
     çoğu görünüyorsa o düzlem eşyadır, ölçüm alınmaz. İlk gerçek uçuşta salonun masaları iki ayrı yanlış yaptı:
     - Durağa giderken kamera masayı zemin sandı, ToF zemini ölçüyordu: "zemin" ToF'un yarısı çıktı (0,51). Barometre
       "altımız değişmedi" dediği için ölçüm kabul edildi; taşınan ölçek dört karede 1,06'dan 1,62'ye şişti.
     - Drone masanın üstündeyken ToF da kamera da masayı ölçtü (dört kare). Ölçek için doğru bir ölçüm, ama "drone zeminden
       0,6 m yukarıda" diye yükseklik çapasına da gitti: drone haritada 0,7 m aşağı çekildi. Geçtiği yerlerdeki sahte
       engelin asıl nedeni buydu (%17; elle uçulan haritada %40).

     Masalarda altta kalan pay %6–18, gerçek zeminde %0,00. Sınama, aynı uçuş: 9 masa ölçümünün 9'u elendi, 146 zemin
     ölçümünün 143'ü kaldı; sahte engel %0, dikey yayılım 0,71 m'den 0,18 m'ye. Altı görünen ama ToF'la tutan ölçümü
     almak da denendi ("uyum"): ölçek aynı kaldı, masanın üstündeki dört kare geri geldi; bırakıldı.
   - **Halı yolu** (sahibinin kararı, 2026-12-17): o düzeyin ±15 cm'sindeki noktalara bir düzlem uydurulur, sonra
     düzleme 3 cm'den yakın noktalarla iki kez yeniden. Kameranın yüksekliği düzleme dik uzaklıktır. Benzetme: yeri düz
     bir halı gibi görüp gözden halıya en kısa mesafeyi ölçmek; başın eğimini birkaç derece yanlış bilsen de mesafe
     değişmez. Gimbalin eğimi yalnız noktaları seçer (yatay mı, ufkun altında mı). Düzlem yatay çıkmazsa (yukarıyla
     15°'den büyük açı) ölçüm yok.
   - Neden: eskiden yükseklik, noktaların gimbalin yukarısına izdüşümünün ortancasıydı. Eğim 1° kayıkken 1,2 m'deki zemin
     ~2 cm kısa çıkıyordu. Video ile telemetri arasındaki farkın payı uçuşun ilk dönüşüne dek bilinmez (185 ms sayılır,
     gerçekte 95–190 ms); gimbal o arada eğilirse karenin eğimi ~2° kayar. Simülasyonda (2026-12-17 gecesi) bu, bir
     ölçümde taşınan ölçeği ~%3–4 kaydırdı; fark ToF'un adımı içinde kaldığı için geri dönmedi. İlk düzeltme gimbal
     eğilirken zemini ölçmemekti (`a728edf`); ölçümlerin %15–25'ini atıyordu, halı yolu onun yerine geçti. İdeal algıda
     curious keşfi 3/3 temiz; 31 Ekim'de ToF'la biraz daha tutarlı (ToF/yükseklik MAD 0,065'e karşı 0,073).
2. **ToF'un yüksekliği:** ToF + 2,3 cm. Algılayıcı kameradan biraz aşağıda: C kaydında ToF, tahtaya göre ölçülen
   yükseklikten 2,3 cm az okudu ([TAHTA](TAHTA.md)).
3. **Altta eşya var mı:** ToF eşyanın üstünde eşyayı ölçer. Önce oranın kendisine bakılır (`RAW_MIN`, 2026-12-19): ToF'un
   yüksekliği Nested'in ham yüksekliğinin 0,75 katından kısaysa drone eşyanın üstündedir, ölçüm alınmaz. Nested hiçbir
   uçuşta uzaklığı %17'den çok uzun bulmadı (oran en az 0,86); eşyanın üstünde oran 0,39–0,59'du. Tanık yokken gelen **ilk
   ölçümü** de sınayan tek kural budur: EuRoC V2_01'de drone bir eşyanın üstünde başlıyor (ToF 0,3 m, kamera zemini 1,5 m'de
   görüyor), ilk ölçüm sorgusuz kabul edilince ölçek yarıya düşüyordu. Üst sınır bilerek yok (aşağıda, "Masa kuralı ve alt
   sınır"). Sonra iki tanık bakar:
   - Barometre: "ToF − barometre" farkı zeminin farkından 15 cm'den çok ayrılıyorsa ToF sıçramıştır. Zeminin farkı
     son 15 kabul edilmiş ölçümün ortancasıdır; barometrenin kaymasını (dakikada 0,2–0,3 m) böyle izler. Kurallar
     (sahibinin kararı, 2026-12-14):
     - İlk ölçüm zemindir.
     - Hafızaya yalnız kabul edilen ölçümler girer. Önceden reddedilenler de giriyordu; drone eşyanın üstünde uzun
       bekleyince (bir 360 tarama, ~30 ölçüm) hafıza eşyaya kayıyor, eşya "zemin" diye kabul ediliyordu (ICL'de
       keşif: yükseklik 34,5 cm kaydı). Zemin görünmeyen okuma (Nested'in zemini yok) tanığa hiç gelmez; kabul edilen
       ölçüm hafızaya bir kez girer, bekleyen uzun okuma yalnız uzun okumaların listesine (2026-12-17'deki incelemede
       bulundu: zemin görünmeyen ilk okuma "zemin" diye yazılıyor, kabul edilince bir kez daha ekleniyordu).
     - Eşya hep zeminin üstündedir. ToF birden kısalırsa altta eşya var: tanık "eşya" der, hafıza değişmez.
     - ToF birden uzarsa ve bu `RESET_SAMPLES` (3) ölçüm sürerse önceki "zemin" eşyaymış (ör. drone bir masanın
       üstünden kalktı): hafıza yeni düzeye döner (`Scale.resets`), zincir yükseklik çapasının zeminini unutur ve
       sonraki güvenilir ölçümle yeniden kurar. O üç ölçüm boyunca tanık susar; tek bir hatalı uzun okuma zemini
       değiştiremez.
   - Nested: zemine yüksekliği o anki ölçekle çarpılınca ToF'u 15 cm içinde tutuyor mu. Ölçek taşınıyorsa (madde 7)
     "o anki ölçek" çapalardan taşınandır; ToF'un ilk kabul edilen ölçümüyle düzeltildikten sonra tanıklık eder
     (2026-12-18). Önceden yalnız benzer bakıştan 3 ölçüm birikince tanıktı. O arada barometre kayarsa (gerçek
     uçuşlarda ToF sabitken dakikada 20–40 cm) tek tanık barometre "eşya" diyor, reddedilen ölçüm hafızayı
     güncellemediği için kilit hiç açılmıyordu: 29 Ekim'de kamera yere −47°'de bakarken 13 anahtar karenin 12'si
     ölçüm vermedi, harita hiç başlamazdı. Yeni tanıkla aynı yerde 11'i verdi (aşağıda, "Barometrenin kilidi").

   Biri ToF'u doğrularsa ölçüm alınır; biri tutmuyor ve öbürü doğrulamıyorsa alınmaz. İlk ölçümde tanık yoktur; oran
   `RAW_MIN`'in altında değilse alınır. Barometre "eşya" derken alınan ölçüm ölçeğe girer ama yükseklik çapasına girmez (`Scale.grounded` →
   `Placement.floor`; 2026-12-19): ToF ile kamera aynı eşyayı ölçmüş olabilir. Barometre yalnız kaymışsa birkaç ölçümde
   yetişir, çapa yeniden kurulur.
4. **Ölçek, benzer bakıştan:** Nested'in ölçeği bakışa göre değişiyor (C'de aşağı bakarken uzaklığı %17 fazla, D'de
   ileri bakarken yolu %14 kısa buluyor). Her oran bakışın ufka göre açısıyla saklanır; o anki bakışa 20°'den yakın
   açılardaki son ölçümlerin ortancası ölçektir (son 61 ölçüm, ~1–2 dakikalık uçuş). Benzer bakıştan en az 3 ölçüm
   yoksa çarpan yavaşça 1'e döner: Nested'e güvenilir. Tek bir yanlış ölçüm (ör. eşyanın üstündeki ilk ölçüm) ortancayı
   kaydıramaz; sonraki doğru ölçümler onu geçersiz kılar (`test_first_reading_over_low_furniture_heals`).
   Bir bakışta henüz 3 ölçüm yokken gelen ölçüm, öbür bakışların (±20° dışı) ortancasından %35'ten çok ayrılırsa
   alınmaz: eğik bakışta ToF drone'un tam altını, kamera çevreyi ölçer; zemin düz değilse (dışarıda basamak,
   eğim) ikisi farklı yüzeydir (D uçuşu; sahibinin onayıyla, 2026-12-09). Öbür bakıştan ölçüm yoksa
   karşılaştırılmaz; aynı bakışın ölçümleri birbirini tanıklarla düzeltir.
5. **Zincirde** (`Chain(..., scale=Scale())`): her pencerenin derinlikleri ve yer değişimleri zincire uygulanan
   çarpanla (`Scale.factor`) çarpılır. Çarpan kestirime yavaşça yaklaşır: en az 3 ölçüm toplanmadan 1'de kalır, sonra
   anahtar kare başına en çok %2 değişir. Benzetme: dümeni bir anda kırmak yerine yavaşça çevirmek; ölçek birden
   sıçrarsa eski ölçekle yerleşmiş çapalar yeni ölçekli pencereyi tutmaz, zincir bölünür ("Ölçüm"). Ölçüm, kare yerine
   konduktan sonra alınır; şüpheli kareden ölçüm alınmaz.
6. **Yükseklik çapası** (`Chain(..., anchor=Anchor())`; karar 0011): zemin zincirde sabit bir düzeydir, drone zeminin
   üstündeyken kameranın yüksekliği ToF'tan gelir; dikey kayma birikmez. Benzetme: merdivende basamak sayarken arada bir
   kaçıncı katta olduğuna bakmak. Zeminin düzeyi her parçada ilk kabul edilen ölçümle kurulur (o ana kadar biriken
   birkaç cm'lik kayma pay olarak kalır, sonra büyümez). Her kabul edilen ölçümde farkın yarısı düzeltilir: ToF'un
   0,1 m'lik adımları titremeye dönüşmesin.
7. **Ölçeği çapalardan taşımak** (`Scale(carry=True)`; sahibinin kararları: simülasyonda 2026-12-15'ten, gerçek
   uçuşta 2026-12-17'den açık). Nested'in ölçeği pencereden pencereye değişir. Simülasyonda yukarı bakışta %34 kısa; ToF o bakışta zemini
   göremediği için ölçemiyor, tek çarpan da bütün bakışlara uymuyor. Gerçek görüntüde bu kısalma yok (ICL'nin kendi
   görüntüleri, TUM, ETH3D'nin tavanı; DURUM, soru 11): sorun simülasyonun çiziminde, nedeni bulunamadı.
   - **Taşıma:** şüphesiz yerleşen her karenin ölçeklenmiş derinliği "dayanak" olarak saklanır (her 4. satır ve
     sütun). Yeni pencerede çapalar da var: aynı kare iki kez ölçülmüş. Dayanağın bu penceredeki derinliğe oranlarının
     ortancası (0,2–6 m'deki noktalar) pencerenin çarpanıdır; böylece yeni kare çapaların ölçeğini alır. Benzetme:
     bayrak yarışı; ölçek elden ele geçer, Nested'in o pencerede neyi kısa gördüğü önemsizleşir. Döngünün doğrulama
     penceresi de iki karesinden taşır ([DONGU](DONGU.md)).
   - **ToF'un düzeltmesi:** kare yerleşince ToF'un ölçümü kabul edilirse taşınan ölçeğin hatası ölçülür: ToF'un
     yüksekliği bölü karenin derinliğinden bulunan yükseklik. ToF 0,1 m'lik adımla okuduğu için derinliğin
     yüksekliği okumanın ±5 cm'si içindeyse hata yok sayılır (yuvarlamanın payı ölçülemez; yoksa ölçek her ölçümde o
     pay kadar kayardı: ideal algıyla bile %2). Dışındaysa karenin dayanağı hatanın yarısı kadar düzeltilir (en çok
     %20; yükseklik çapasının kuralı gibi); sonraki kareler düzeltilmiş ölçeği taşır. Ölçeğin kalan hatası ToF'un
     adımı kadar: 1,2 m'de en çok %4.
   - **Dayanak yoksa** (yeni parçanın ilk penceresi) çarpan eskisi gibi `factor`. Ölçeğin bakışa göre kestirimi
     (madde 4–5) hep öğrenilir: hem bu başlangıç için hem de taşınan ölçek daha ToF'la düzeltilmemişken Nested
     tanığı için (madde 3).
   - **İlk bayrak** (sahibinin kararı, 2026-12-17: "ilk bayrağın doğru olduğundan emin olmak için elimizden gelen her
     önlemi almalıyız"): uçuşun başında dayanaklar Nested'in ham ölçeğindedir (31 Ekim'de %15 kısa). Ölçek doğrulanana
     dek (`Scale.ready`) ToF'un kabul edilen ölçümü hatanın tamamını, en çok %50 düzeltir ve bunu bütün dayanaklara
     uygular: hepsi aynı doğrulanmamış ölçekte, harita da henüz çizilmiyor. Taşınan ölçek art arda 3 ölçümde ToF'un
     adımı (±5 cm) ya da yüksekliğin %4'ü içinde kalınca hazırdır (aşağıda, "İlk bayrağın ölçütü"); o ana dek istasyon
     haritayı çizmez ([ISTASYON](ISTASYON.md)), otopilot yere bakarak doğrulatır ([OTOPILOT](OTOPILOT.md)), elle
     uçuşta öğüt "kamerayı yere eğ ve yavaşça dön" der ([UYARI](UYARI.md)). Sonra kural yukarıdaki gibi (yarısı, en çok
     %20). ToF 10 anahtar karedir yoksa (menzil dışı, ToF'suz platform) beklenmez: sistem ToF'suz da çalışır. Yerdeki 0
     okuma "yok" sayılmaz.
   - **Aralıklı yere bakış** (sahibinin isteği: "periyotları birbirine çok yakın tutmadan"): her yere bakış, zemin ve
     ToF birlikte görülünce taşınan ölçeği ToF'un adımı içine çeker (halı yoluyla zemin eğimden etkilenmez). Otonom
     uçuşta her duraktaki taramanın aşağı bakışları bunu kendiliğinden yapar; elle uçuşta ToF'un son kabul edilen
     ölçümü 60 s'den eskiyse öğüt "ölçek tazelenmeli" der.
   - **Neden böyle (2026-12-15'in sınamaları, DURUM):**
     - İlk sürümde ToF hataların ortancasıyla kare başına en çok %2 düzeltiyordu. Nested arada bir pencereyi bozuk
       veriyor (simülasyonda üç taramanın üçünde de aynı bakışta yeni kare çapalarından %30–35 kısaydı). Hata
       taşındı; hafızadaki eski "doğru" ölçümler düzeltmeyi bastırdı, ölçek taramanın sonuna dek 0,65–0,85'te kaldı.
       Şimdiki kuralla 4 karede 0,9'a dönüyor.
     - Bakışa göre ToF kestirimine çekmek denendi, bırakıldı: Nested'in ham ölçeği yalnız yeni karenin bakışına değil,
       penceredeki öbür karelere de bağlı (düz bakış aşağıdan gelince 0,91, yukarıdan gelince 0,66).
     - Yeni karenin ölçeğini çapalarla örtüşen yüzeylerden bulmak denendi, bırakıldı: bozuk pencerede Nested pozu
       da şaşırıyor, düzeltmedi.

Seçilmeyen yol: ölçeği her pencereye ayrı uygulamak (yalnız o anın ToF'uyla). ToF 0,1 m adımla geliyor ve eşyada
sıçrıyor; tek ölçüm gürültülü. Karar 0011 "son geçerli ölçümlerin ortancası" diyor.

Yükseklik çapası zincirdedir (madde 6): zincirin koordinatı haritanın koordinatı olduğu için haritanın zemini de onunla
sabit kalır ([HARITA](HARITA.md)).

## Önemli işlevler

- `scale.floor_height(depth, intrinsics, attitude, up)`: kameranın zemin düzlemine dik uzaklığı ya da None (zemin
  görünmüyor).
- `scale.Scale.add(tof, altitude, floor)`: bir ölçüm; alındıysa True. `value`: ölçeğin kestirimi (ortanca);
  `factor`: zincire uygulanan çarpan; `count`: ortancadaki ölçüm.
- `scale.Anchor.correct(segment, height, measured)`: yükseklik çapasının düzeltmesi.
- `scale.scaled(result, factor)`: pencerenin sonucu, derinlikleri ve yer değişimleri çarpılmış; yönler aynı.
- `scale.Scale.apply(result)`: pencerenin ölçeklenmiş sonucu ve uygulanan çarpan (taşımada çapalardan, yoksa
  `factor`). `scale.Scale.keep(result, error)`: taşımada yerleşen karenin dayanağı ve ToF'un ölçtüğü hata.
  `scale.tof_error(tof, floor)`: taşınan ölçeğin ToF'la hatası (okumanın yarım adımı içinde 1).

## Ayarlar

Kodda sabit (`kasif.scale`); eşikler başlangıç değeridir, veriyle iyileştirilir (AGENTS):

| Sabit | Değer | Anlamı |
|---|---|---|
| `FLAT_DEG` | 15° | yatay sayılan yüzeyin yukarıyla en büyük açısı |
| `FLOOR_SHARE` | %5 | zemin düzeyinin geçerli noktalar içindeki en küçük payı |
| `MIN_BELOW_M` | 0,2 m | zemin kameradan en az bu kadar aşağıda aranır |
| `WIDE_M` | 15 cm | zemin düzlemi önce düzeyin bu kadar çevresindeki noktalarla (eğim kayıkken uzaktaki zemin düzeyden ayrılır) |
| `TIGHT_M` | 3 cm | ... sonra düzleme bu kadar yakın noktalarla yeniden (eşyanın kenarı ve gürültü dışarıda) |
| `TOF_RANGE_M` | 8 m | ToF'un menzili |
| `TOF_OFFSET_M` | 2,3 cm | kameranın ToF algılayıcısından yüksekliği (C kaydı) |
| `RAW_MIN` | 0,75 | ToF'un yüksekliği / Nested'in ham yüksekliği bundan küçükse drone eşyanın üstünde (madde 3) |
| `LOWER_M`, `LOWER_SHARE` | 15 cm, %1 | düzlemin bu kadar altında noktaların bu payı görünüyorsa düzlem eşya (madde 1) |
| `JUMP_M` | 15 cm | tanıkların ToF'u tutma payı (dikey denetimdeki `CLIMB_M` gibi) |
| `SAMPLES` | 61 | ortancadaki son ölçüm sayısı (15 yolu büküyordu; "Ölçüm") |
| `MIN_FLOOR_DEG` | 20° | zemin noktası ufkun en az bu kadar altında görülmeli (yatık zemin kısa bulunuyor) |
| `VIEW_DEG` | 20° | ölçek benzer bakıştan: bakışın açısı bundan yakın ölçümler |
| `NEW_VIEW_JUMP` | 0,35 | yeni bakışın ilk ölçümleri öbür bakışların ölçeğinden bundan çok ayrılamaz (D uçuşu) |
| `GAP_SAMPLES` | 15 | barometre tanığının ortancası: kabul edilmiş ölçümlerden (barometrenin kaymasını izler) |
| `RESET_SAMPLES` | 3 | ToF bu kadar ardışık ölçümde zeminden uzun okursa önceki "zemin" eşyaymış (tek hatalı okuma yetmez) |
| `READY_SAMPLES` | 3 | bu kadar ölçüm toplanmadan zincirin çarpanı 1 |
| `FACTOR_STEP` | %2 | çarpanın anahtar kare başına en büyük değişimi |
| `ANCHOR_GAIN` | 0,5 | yükseklik çapası: farkın her ölçümde düzeltilen payı |
| `CARRY_STRIDE` | 4 | taşımanın dayanağı derinliğin her 4. satırı ve sütunu (kare başına ~35 KB) |
| `CARRY_RANGE_M` | 0,2–6 m | taşıma yalnız bu derinlikteki noktalarla (haritanınki; uzak derinlik oynak) |
| `CARRY_GAIN` | 0,5 | ToF'un kabul edilen ölçümü taşınan ölçeğin hatasının bu kadarını düzeltir |
| `CARRY_STEP` | %20 | ... bir ölçümde en çok (%10'da bozuk pencereden dönüş 9 kare, %20'de 4 kare) |
| `TOF_STEP_M` | 0,1 m | ToF'un adımı: derinliğin yüksekliği okumanın ±yarısı içindeyse hata yok (soru 7: gerçek drone'un 17 kaydında 0,1 m) |
| `CONFIRM_SAMPLES` | 3 | ilk bayrak: taşınan ölçek art arda bu kadar ölçümde tutunca hazır |
| `CONFIRM_SHARE` | %4 | ... tutmak: hata ToF'un adımı (±5 cm) ya da yüksekliğin bu payı içinde |
| `FIRST_STEP` | %50 | ... o ana dek ToF hatanın tamamını, bir ölçümde en çok bu kadar düzeltir |
| `ABSENT_SAMPLES` | 10 | ToF bu kadar anahtar karedir yoksa doğrulama beklenmez (ToF'suz çalışma) |

Taşıma (`carry`) istasyonun ayarıdır (`Settings.carry`, [ISTASYON](ISTASYON.md)): açık (simülasyonda ve gerçek
uçuşta); veri testinde `--tasima`.

## Hata durumları

- Zemin görünmüyorsa (yukarı ya da ufka bakış, zemin payı az) ölçüm yok; ölçek eskisi gibi kalır.
- ToF yoksa (DJI kullanmıyor), sıfırsa (drone yerde) ya da 8 m'den uzaksa ölçüm yok.
- Hiç ölçüm yoksa ölçek 1: zincir Nested'in ölçeğiyle çalışır (ToF'suz platform, menzil dışı).

## Testler

Birim (`tests/unit/test_scale.py`; derinlik sahte motorun kutu odasından, kusursuz):

- `test_takeoff_over_a_table_teaches_no_wrong_scale`: uçuş masanın üstünde başlarsa yanlış ilk ölçüm hiç alınmaz.
- `test_a_very_short_model_is_still_corrected`: Nested dışarıdaki gibi 2,2 kat kısa bulsa da ölçek düzelir ve doğrulanır
  (oranın üst sınırı yok).
- `test_measuring_the_same_table_says_nothing_about_the_floor`: ToF ve kamera aynı masayı ölçünce ölçek ölçümü alır,
  kare "zemini ölçtü" sayılmaz (yükseklik çapası yok).
- `test_a_table_top_with_lower_surfaces_in_view_is_not_the_floor`: kadrajı masa doldurur, zemin dar bir kenarda görünür: ölçüm
  yok; hiç görünmüyorsa masa düzlemi döner (bilinen sınır).
- `test_floor_height_from_depth`: 20° aşağı bakan kamerada yükseklik 1,5 m (±1 cm); derinlik 1,2 katına çıkınca 1,8 m;
  dümdüz aşağı bakışta da doğru.
- `test_floor_right_below_the_camera`: zemine 21–30 cm kala da hesap sürer.
- `test_floor_is_the_lowest_crowded_level_not_a_table`: odanın ortasında 0,7 m'lik masa varken zemin seçilir.
- `test_no_floor_when_looking_up`: yukarı bakışta None.
- `test_floor_ignores_a_wrong_attitude` (0°, 1°, 3°): eğim kayıkken de zemin 1,2 m (±2 mm); eski izdüşüm 1,177,
  1,156, 1,140 m buluyordu. `test_a_wrong_attitude_does_not_move_the_carried_scale`: gecenin hatası; aşağı bakışa inen
  karede eğim 3° kayık, taşınan ölçek kaymıyor (izdüşümle ~%3 kayıyordu).
- `test_scale_is_the_median_of_trusted_ratios`: ortanca; ToF yokken, menzil dışında, zemin yokken ölçüm alınmaz.
- `test_furniture_below_is_rejected`: masanın üstünde ToF 0,7 m azalınca ölçüm alınmaz; barometre kayınca Nested ToF'u
  doğrular, ölçüm alınır.
- `test_first_reading_over_low_furniture_heals`: ilk ölçüm alçak (25 cm; oran `RAW_MIN`'in üstünde) bir eşyanın üstündeyse zemin
  sayılır; zemine geçince ToF birden
  uzar, üç ölçümde barometre tanığının zemini yeni düzeye döner (`resets` 1), ortanca düzelir.
- `test_long_hover_over_furniture_does_not_become_floor`: eşyanın üstünde 30 ölçüm: hiçbiri alınmaz, eşya zemin
  sayılmaz; zemine dönünce ölçüm yine alınır (önceden ~8 ölçümde eşya zemin sanılıyordu).
- `test_takeoff_over_low_furniture_heals_when_the_floor_shows_up`: uçuş alçak bir eşyanın üstünde başlar, ölçek yanlış öğrenilir;
  zemine geçince iki ölçüm reddedilir, üçüncüde zemin yeni düzeye döner ve doğru ölçümler alınır.
- `test_one_long_reading_does_not_move_the_floor`: tek bir hatalı uzun ToF okuması zemini değiştirmez.
- `test_barometer_remembers_only_accepted_measurements`: zemin görünmeyen okumalar (masanın ve zeminin üstünde)
  hafızaya girmez, sıfırlama sayılmaz; kabul edilen ilk ölçüm hafızaya bir kez girer.
- `test_anchor_forgets_its_floor`: yükseklik çapası zeminin düzeyini unutup sonraki ölçümle yeniden kurar.
- `test_chain_takes_its_scale_from_tof`: motor yolu %20 uzun buluyor; ToF'la zincirin adımları gerçeğin %1 içinde
  (çarpan yavaşça yaklaşır, zincir tek parça, şüpheli kare yok), ToF'suz %20 uzun.
- `test_factor_moves_slowly`: 3 ölçümden önce çarpan 1; sonra anahtar kare başına %2.
- `test_grazing_floor_is_not_trusted`: Mini 3'ün görüşüyle 2,2 m'de ufka bakınca ölçüm yok, 45° aşağı bakınca var.
- `test_scale_comes_from_similar_views`: aşağı bakışta oran 0,86; ileri bakışta ölçüm yok, çarpan 1'e döner.
- `test_new_view_must_agree_with_other_views`, `test_first_view_has_nothing_to_compare`: yeni bakışın ilk ölçümü
  öbür bakışlardan %35'ten çok ayrılırsa alınmaz (D uçuşu gibi); öbür bakış yoksa karşılaştırılmaz.
- `test_anchor_pulls_height_back_to_tof`, `test_chain_height_stays_on_tof`: motor her adımda 3 cm yükselirken çapayla
  kayma büyümez, çapasız her adımda büyür.
- `test_scaled_result_keeps_rotations`.
- Taşıma (sahte motor, 360 taramanın bakışlarıyla): `test_carry_is_off_by_default`;
  `test_carry_takes_the_scale_of_the_anchors` (dayanaksız pencere `factor`'la; sonraki pencere dayanağın ölçeğini
  alır, yeni parçanın ilk karesi de dayanak olur); `test_tof_corrects_half_of_the_carried_error` (hatanın yarısı, en
  çok %20; hatasız ölçüm değiştirmez); `test_tof_heals_a_bad_window` (bir pencerede yeni kare %30 kısa: hata taşınır,
  aşağı bakışların ToF'u düzeltir, 8 kare sonra her bakış ToF'un adımı içinde, aşmaz); `test_tof_error_ignores_the_step`
  (okumanın ±5 cm'si içinde hata yok); `test_first_baton_is_confirmed_by_tof` (ilk bayrak: %15 kısa ölçek tek ölçümde
  bütün dayanaklarda düzelir, üç tutan ölçümde hazır; taşımasız ölçek hep hazır);
  `test_first_baton_tolerance_grows_with_the_height` (2,3 m'de %3'lük hata tutar, %6 sayacı sıfırlar; 1,2 m'de ±5 cm);
  `test_scale_is_ready_without_tof`
  (ToF 10 karedir yoksa hazır, yerdeki 0 sayılmaz);
  `test_carried_scale_keeps_every_view_true` (pencerenin ölçeği içeriğine bağlı motor, simülasyondaki gibi:
  taşımasız zincirde kimi bakış %15'ten çok yanlış, taşımayla ikinci turda her bakış gerçeğe %3 içinde; zincir
  kopmuyor, şüpheli kare yok).

Veri testi (`scripts/veri_testi.py --zincir --olcek`): EuRoC'ta ToF odanın lazer taramasından üretilir (drone'un
altındaki ilk yüzey; eşyanın üstünde eşya; 0,1 m adımlı; `euroc.Ground`). Sonuç aşağıda, "Ölçüm".

## 25010

- İşlevsel doğruluk: yolun konum hatası (katı hizalamayla ATE) ve Nested'in ölçeği ([KALITE](../KALITE.md)).
- Güvenilirlik (hata toleransı): eşya, barometrenin kayması ve ToF'un kesilmesi ölçeği bozmaz (testler).

## Ölçüm

**İlk koşu ve ders (2026-12-08):** ölçek ilk ölçümle doğrudan uygulanınca zincir bölündü. EuRoC'un 6 dizisinin
5'inde 4. anahtar karede yeni parça başladı; sorunlar tam orada: "ortak kare" ve "dikey". Ölçek 1'den 1,25–1,45'e
birden sıçrıyordu; çapalar eski ölçekle yerleşmişti, yeni ölçekli pencereyi tutmadılar. O koşuda bile 1 m'lik yoldaki
kayma her dizide yaklaşık yarıya indi (%14–23 → %7,5–13). Düzeltme: çarpan en az 3 ölçüm toplanmadan değişmez, sonra
anahtar kare başına en çok %2 değişir (`test_chain_takes_its_scale_from_tof`: motor %20 şaşarken zincir tek parça, hiç
şüpheli kare yok).

**Zemin yöntemi ne kadar doğru (tanı, `data\araclar\olcek_20261208\tani.py`):** EuRoC'ta her anahtar karede üç pencere
ölçeği yan yana: zeminden (gerçek yükseklik / Nested'in zemin yüksekliği), pencerenin derinliğinden (gerçek derinlik /
Nested'in derinliği, ortanca) ve pencerenin yolundan (Nested'in yerlerini gerçeğe oturtan ölçek).

| Dizi | Zeminden (ortanca; karelerin yarısı) | Derinlikten | Yoldan | Bütün zincirin (ToF'suz) |
|---|---|---|---|---|
| V1_01 | 1,14 (1,05–1,22) | 1,21 | 1,18 | 1,15 |
| V1_02 | 1,20 (1,13–1,28) | 1,26 | 1,25 | 1,15 |
| V2_01 | 1,13 (1,09–1,23) | 1,22 | 1,21 | 1,30 |
| V2_03 | 1,36 (1,18–1,53) | 1,42 | 1,40 | 1,12 (bölünmüş) |

- Pencerenin içinde Nested tutarlı: derinliğin ve yolun ölçeği 1–2% içinde aynı.
- Zemin yöntemi pencerenin ölçeğinden düzenli olarak %3–7 düşük çıkıyor (zemin yüksekliği derinliğin geneline göre
  biraz büyük). Tek kare gürültülü (çeyrekler ±%8), ortanca kararlı. Hata %15–40'tan birkaç yüzdeye iner.
- **Ortancaya kaç ölçüm girsin** (tek değişken; EuRoC, ToF'lu zincir, `olcek_ornek.py`): Nested'in pencere ölçeği
  pencereden pencereye %9–14 oynuyor; zemin oranı bunu ancak kısmen izliyor (ilişki r = 0,27–0,98). Ortanca kısa
  olunca kendisi de oynuyor (15 ölçümde V2_03'te %18) ve yolun parçalarını farklı oranda gerip şeklini bozuyor.
  Bütün yolun konum hatası (ATE, katı hizalama), cm:

  | Dizi | ToF'suz | 15 ölçüm | 61 ölçüm | bütün uçuş |
  |---|---|---|---|---|
  | V1_01 | 40,5 | 50,7 | 35,3 | 34,8 |
  | V1_02 | 47,4 | 44,1 | 44,0 | 43,7 |
  | V1_03 | 43,5 | 31,2 | 34,6 | 34,5 |
  | V2_01 | 62,0 | 50,0 | 46,6 | 46,7 |
  | V2_02 | 62,7 | 80,6 | 58,9 | 56,4 |
  | V2_03 | 61,0 | 159,5 | 119,6 | 121,2 |
  | ortanca | 54,2 | 50,4 | 45,3 | 45,2 |

  61 ölçümde altı dizinin beşi ToF'suzdan iyi; 1 m'deki kayma %14–23'ten %7–13'e iniyor. Seçilen: 61 (bütün uçuşla
  aynı sonuç, ama canlıda ~1–2 dakikalık hafızayla uyum sağlar). Barometre tanığının ortancası 15'te kaldı: barometrenin
  kaymasını izlemeli. V2_03 (hızlı, zor uçuş) kötüleşiyor: orada zincir yolu pencerelerin ölçeğinden %20 kısa
  topluyor (aşağıda); ölçek doğrulandıkça bu uzunluk farkı açığa çıkıyor.
- **D uçuşunun dersi (`d_olcek.py`, 2026-12-08):** dış mekânda kamera 109 s boyunca 2,2 m'de ileri bakıyor; zemin
  ancak 6 m'den ötede, ufkun ~20° altında görünüyor. İlk kuralla ToF'la ölçek 1,42 çıktı: zincirin yolu 48,7 m (DJI'ın
  hızlarına göre 41,6 m; ToF'suz zincir 35,8 m), başa dönüşte yatay hata 1,86 m'den 3,94 m'ye çıktı (dikey hata 22
  cm'den 4 cm'ye indi). İki kural eklendi: zemin ufkun en az 20° altında görülmeli; ölçek benzer bakıştan alınır.
  Yeni kurallarla D'de yalnız 2 ölçüm alındı (zeminin dik göründüğü anahtar kare az): çarpan 1'de kaldı, sonuç ToF'suzla
  aynı (yol 35,8 m, başa dönüşte yatayda 1,86 m). İleri bakan dış uçuşta ToF'la ölçek kendiliğinden devre dışı kalıyor;
  zarar vermiyor, yardım da etmiyor.
- **Son kurallarla** (61 ölçüm, dik zemin, benzer bakış; `data\veri_testi\20261209_000007`): EuRoC'ta yolun hatası
  V1_01 34,4, V1_02 44,5, V1_03 35,2, V2_01 46,6, V2_02 58,5, V2_03 101,8 cm; ortanca 45,5 cm (ToF'suz 54,2). 1 m'de
  kayma %6,8–13 (ToF'suz %14–23). Haritada tamlık 18–39 cm'den 10–17 cm'ye indi ([HARITA](HARITA.md), "Ölçüm").
- **Yükseklik çapası** (`--capa`, `d_olcek.py ... capa`): EuRoC'ta yol hatasının ortancası 45,5 → 44,8 cm, kayma
  biraz arttı (dizilerin üçünde iyi, üçünde kötü); D'de ToF ölçümü olmadığı için etkisiz. Belirgin kazanç da zarar da yok;
  EuRoC'un uçuşları kısa (1,5–2,5 dk), dikey kayma birikmiyor. İlk öneri "canlıda kapalı"ydı; sahibinin itirazıyla
  (2026-12-09) öneri "açık": önce kendi uçuşumuzda açık ve kapalı karşılaştırılır, sonra tahtayla iç mekânda (DURUM).
- **Yükseklik çapası, kendi uçuşumuzda** (31 Ekim, 11,7 dk, iki kip; 2026-12-09; `data\araclar\goz_20261209\`): zinciri,
  köprünün dönmesini ve parça içi kaymayı değiştirmiyor. Düzeltmelerin ortancası 1,3–1,4 cm, en büyüğü 16–19 cm; bir
  parça boyunca toplamları 17–31 cm (zincirin dikeyi kayıyor). İlk parçanın zemini ToF'un düzeyine oturuyor (zemin ilk
  kameranın altında: çapasız 1,40–1,44 m, çapalı 1,31–1,33 m; ToF 1,32 m). Ama çapa her parçanın zeminini ayrı kurduğu
  için iki parçanın zeminleri arasında 7–11 cm basamak açılıyor (çapasız 1–2 cm): köprünün dikey hatası artık
  örtülmüyor. Zeminin dalgası (yatay yüzeylerin orta yarısı ~20 cm'lik bantta) değişmiyor: kameranın yüksekliğinden
  gelmiyor; bandın çoğu gerçek cisimler (yerde bilerek bırakılmış eşyalar; sahibinin bilgisi, 2026-12-10). Öneri:
  tek zeminli çapa (bütün parçalar ilk parçanın zeminine bağlı), Faz 5'te poz grafiğinde.
- **D uçuşunun ölçek pürüzü** (kayıttan kipte 7 ölçümün ortancası 1,58; 2026-12-09, sahibinin isteğiyle;
  `data\araclar\olcek_20261209\olcek_dikey.py`): neden dikey hız değil (7 ölçümün hepsi |dikey hız| ≤ 0,2 m/s;
  "dikeyde durgunken ölç" kuralı hiçbir ölçümü atmıyor). İyi iki ölçüm tam aşağı bakışta (−90°; oran 1,02–1,10),
  bozuk beşi eğik bakışta (−24…−73°; oran 1,45–1,71). ToF − barometre sürekli ~0,5 m: drone kalkış yerinden alçak bir
  zeminin üstündeydi; eğik bakışta ToF tam alttaki alçak zemini, kamera çevredeki daha yüksek yüzeyi ölçtü. İç mekânda
  (31 Ekim) zemin düz, oranlar tutarlı (1,11–1,27). Kural (sahibinin onayıyla koda girdi, 2026-12-10; yukarıda, 4): bir bakışta henüz 3 ölçüm
  yokken gelen ölçüm, öbür bakışların (±20° dışı) ortancasından %35'ten çok ayrılırsa alınmaz. Yeniden ölçüm: D'nin
  kayıttan kipinde bozuk beş ölçümün dördü atılıyor (−72,8°'deki tam aşağı bakışın ±20°'sinde, aynı bakış sayılıyor),
  ölçek 1,58 → 1,10 (canlı kip 1,06); 31 Ekim değişmedi (65 ölçüm, 1,174); EuRoC'ta yol hatası değişmedi (ortanca
  45,5 cm; `data\veri_testi\20261209_210203`).
- **Kendi drone'umuzda (C kaydı, `c_olcek.py`):** drone yerdeki tahtanın 1,06 m üstünde, kamera aşağı bakıyor; 134
  ölçümün hepsinde zemin bulundu. Tahtanın gerçek yüksekliği / Nested'in zemin yüksekliği = 0,86 (karelerin yarısı
  0,83–0,99): Nested aşağı bakışta zemine uzaklığı %17 fazla buluyor. Faz 3'te tahtayla bağımsız ölçülen derinlik
  oranıyla (0,86) aynı. ToF + 2,3 cm tahtayı 1 mm içinde tutuyor (pay C'den ölçüldüğü için bu bir tutarlılık
  denetimi). Yani bizim drone'da ToF'la ölçek Nested'in bu bakıştaki hatasını kaldırır.
- Bütün zincirin ölçeği pencerelerinkinden ±%10–20 ayrılıyor. Neden ölçek değil, zincirin biriken yön kayması: kıvrılan
  yol gerçeğe oturtulurken ölçek gibi görünür. Bunu döngü kapama düzeltir (Faz 5). ToF'la ölçeğin doğru ölçütü bu
  yüzden kısa yoldaki kayma ve haritanın kendisi.

### İlk bayrağın ölçütü (2026-12-18; gerçek uçuşlar)

1 Kasım'ın dış mekân uçuşu (2,3 m'de, kamera −38°) bugünkü istasyona oynatılınca ölçek 33 anahtar karede, 60 saniyede
doğrulandı. Neden: "tutuyor" demek ±5 cm idi. Bu, tasarlandığı 1,2 m'de yüksekliğin %4'ü; 2,3 m'de yalnız %2'si. Nested'in
kareden kareye oynaması %2–5: art arda üç kez %2'nin içinde kalmak şansa bağlıydı. Ölçek bir oran olduğu için ölçüt de
oran oldu: ±5 cm **ya da** yüksekliğin %4'ü (`CONFIRM_SHARE`). 1,25 m'nin altında hiçbir şey değişmez.

Dört gerçek uçuş 13 ayrı yerden başlatılarak sınandı (1 Kasım dışarıda; 29 Ekim, 31 Ekim ve 5 Kasım odada). Ölçütleri
karşılaştırmaya yetecek ToF ölçümü olan 6 başlangıç aşağıda (dördü 1 Kasım'dan, ikisi 31 Ekim'den). Koşudaki hatalardan
her aday ölçütün sonucu, sistemin kendi düzeltme kuralıyla yeniden hesaplandı
(`data/araclar/ucus_hazirlik_20261218/olcut_karsilastir.py`):

| Ölçüt (art arda) | Hazır: anahtar kare, ortanca / en çok | Süre, ortanca | Sonra çizilen karelerin ölçek hatası: ortanca / %90 |
|---|---|---|---|
| 3 kez ±5 cm (eski) | 14 / 34 | 19 s | %2,4 / %6,4 |
| 3 kez ±5 cm ya da %3 | 8 / 13 | 13 s | %2,4 / %5,1 |
| **3 kez ±5 cm ya da %4** | **6 / 11** | **11 s** | **%2,5 / %5,1** |
| 3 kez ±5 cm ya da %5 | 6 / 11 | 9 s | %2,0 / %5,0 |
| 2 kez ±5 cm ya da %4 | 5 / 10 | 7 s | %2,0 / %4,6 |

Sıkı ölçüt haritayı daha doğru yapmıyor, yalnız bekletiyor: doğrulamadan sonra da her yere bakış ölçeği düzeltiyor, kalan
hata Nested'in kareden kareye oynaması. %4 seçildi, çünkü 1,2 m'de zaten kabul edilen pay bu; daha gevşeği ve iki ölçümle
yetinmek sahibinin "her önlemi almalıyız" kararına uymazdı (tek bir şanslı ölçüm çifti yeterdi).

### Barometrenin kilidi (2026-12-18; gerçek uçuşlar)

Dört gerçek uçuşun sekiz aralığı, her biri sıfırdan başlatılarak, eski ve yeni tanıkla (madde 3) işlendi. Hücrelerde:
kabul edilen ToF ölçümü / zeminin göründüğü kare; ölçeğin doğrulandığı an.

| Uçuş, aralığın başı | Anahtar kare | Eski tanık | Yeni tanık |
|---|---|---|---|
| **29 Ekim, oda, 140. s** | 13 | **1 / 12; doğrulanmadı** | **11 / 12; 47 s** |
| 5 Kasım, oda, 80. s | 14 | 2 / 12; doğrulanmadı | 6 / 10; doğrulanmadı |
| 5 Kasım, oda, 300. s | 6 | 3 / 5; doğrulanmadı | 2 / 5; doğrulanmadı |
| 31 Ekim, oda, 120. s | 16 | 15 / 15; 45 s | 15 / 15; 45 s |
| 31 Ekim, oda, 240. s | 6 | 1 / 1; doğrulanmadı | 1 / 1; doğrulanmadı |
| 31 Ekim, oda, 560. s | 22 | 17 / 17; 12 s | 17 / 17; 12 s |
| 1 Kasım, dışarıda, 95. s | 36 | 23 / 34; 8 s | 24 / 34; 8 s |
| 1 Kasım, dışarıda, 200. s | 32 | 26 / 27; 19 s | 27 / 27; 19 s |

- Barometrenin ilk ölçümden sonra kaydığı uçuşta (29 Ekim) kilit açıldı; kaymadığı yerlerde sonuç aynı.
- Doğruluk bozulmadı: doğrulamadan sonraki ölçümlerde ölçeğin hatası ortanca %2,5 → %2,6, %90'ı %13 → %9.
- 5 Kasım'ın 80. saniyesinden sonra drone eşyanın üstünden geçiyor (ToF 2,0 m'den 0,7–1,2 m'ye iniyor, barometre
  değişmiyor): yeni tanık o kareleri yine reddediyor.
- Doğrulanmayan üç aralıkta neden kural değil, uçuş: drone bir dakikada 6 anahtar karelik yer gördü ya da eşyanın
  üstündeydi. Pilota öğüt: zemini görerek yavaşça dön ([UCUS_PLANI](../UCUS_PLANI.md), "iki altın kural").

### Masa kuralı ve alt sınır (2026-12-19; EuRoC ve gerçek uçuşlar)

Aynı Nested pencereleriyle, yalnız kural değiştirilerek (`masa_dizi.py`, `masa_olc.py`). Hücrelerde: yolun hatası (ATE) ve
parça sayısı; ölçeğin gerçek derinliğe göre ortalama hatası.

| Dizi | Uçulan kod | Yalnız masa kuralı | Masa kuralı + alt sınır (bugünkü) |
|---|---|---|---|
| V1_01 | 13,9 cm; %4,1 | 14,8 cm; %4,2 | 14,8 cm; %4,2 |
| V1_02 | 27,5 cm, 2 parça; %4,8 | 28,3 cm, 2 parça; %5,0 | 27,8 cm, 1 parça; %4,0 |
| V1_03 | 29,6 cm; %4,8 | 29,6 cm; %4,8 | 28,7 cm; %4,2 |
| V2_01 | 23,7 cm; %6,9 | **39,1 cm; %10,4** | 23,7 cm; %5,6 |
| V2_02 | 19,5 cm; %4,0 | 20,4 cm; %4,0 | 19,5 cm; %3,2 |
| V2_03 | **72,4 cm, 2 parça; %9,9** | 35,7 cm; %4,6 | 35,7 cm; %4,6 |
| ToF eşyayı okurken alınan ölçüm (toplam) | 13 | 10 | 1 |

- Yalnız masa kuralıyla V2_01 kötüleşmişti (gerileme denetimi buldu). Neden kuralın kendisi değil, uçuşun başıydı: drone
  bir eşyanın üstünde başlıyor, ilk ölçüm ölçeği yarıya düşürüyordu. Eski kod oradan yine yanlış ölçümlerle (minderler)
  kurtuluyordu; kural onları atınca ölçek 15 kare yarıda kaldı. Alt sınır yanlış başlangıcı hiç almıyor.
- **Denenip bırakılan üst sınır (1,6):** dünkü uçuşta "kamera masayı zemin sandı" ölçümlerini (1,8–2,4) de ayırıyordu. Ama
  Nested dışarıda uzaklığı gerçekten 1,6–2,3 kat kısa buluyor: 1 Kasım uçuşunun 95–150. saniyesinde 36 karenin yalnız 3'ü
  ölçüm verdi, ölçek hiç doğrulanmadı, harita başlamadı (üst sınırsız 24 ölçüm, 8 s'de hazır). Masayı masa kuralı ayırıyor.
- Yolun gürültüsü (ölçümlerin %5'i rastgele atılmış 8 koşu): V1_01'de 14,7–15,6, V2_01'de 23,4–26,3 cm. V1_01'deki 1 cm'lik
  fark gürültünün boyunda.
- Gerçek uçuş (351 anahtar kare): çarpanın en büyüğü 1,62 → 1,42; drone'un geçtiği yerde sahte engel %17 → %0; iki haritada
  dikey yayılım 0,67 ve 0,71 m → 0,22 ve 0,18 m. 31 Ekim uçuşunda fark yok (101 kare, 2 parça, 14 döngü).
- "Barometrenin kilidi"ndeki sekiz gerçek uçuş aralığı bugünkü kodla yeniden: beşi birebir aynı, 31 Ekim 560. s'de bir ölçüm
  eksik (aynı anda hazır), 1 Kasım 200. s'de iki ölçüm eksik (2,6 s geç hazır); 5 Kasım 80. s'de, eşyanın üstünde, 6 ölçüm
  yerine 2.

## Bilinen sınırlar

- Eğik bakışta ToF ile kamera farklı yerleri ölçer: ToF tam altı, kamera ileriyi ve çevreyi. Zemin düz değilse
  (dışarıda basamak, eğim) oran yanlış çıkar (D uçuşu, 2026-12-09). Yeni bakışın ilk ölçümleri artık öbür
  bakışlarla karşılaştırılıyor; uçuşun ilk ölçümleri ve hep aynı bakışla geçen bir uçuş bundan korunmaz.
- Yükseklik çapasında zeminin düzeyi her parçada ayrı ve parçanın ilk kabul edilen ölçümüyle kuruluyor (ilk ölçümde
  tanık yok). İki sonucu var: parçalar arasında zemin basamağı (31 Ekim'de 7–11 cm; köprünün dikey hatası örtülmüyor)
  ve drone eşyanın üstünden başlarsa düzeyin eşyanın boyu kadar yanlış kurulması (31 Ekim'de ilk ölçüm sonrakilerin
  ortancasından en çok 1,4 cm ayrıydı). İkincisi 2026-12-14'ten beri zemine geçince düzeliyor (barometre tanığı
  zemini yeni düzeye döndürünce çapa da unutur); ama o ana dek alınan yükseklik düzeltmeleri geri alınmaz. Çözüm:
  bütün parçalar için tek zemin, birçok ölçümün ortancasıyla.
- ToF 0,1 m adımla geliyor (çerçeveler arasında doğrusal ara değerle). Drone sabit yükseklikte uzun süre durursa
  adımın yanlılığı (en çok ±5 cm, 1 m'de ±%5) ortancada kalır; yükseklik değiştikçe ortalanır.
- `TOF_OFFSET_M` tek bir kayıttan (C); tahtanın dört denemesiyle yeniden ölçülmeli (sahibinin açık işleri, 1).
- Kadrajda yalnız masanın üstü varsa (altında hiçbir yer görünmüyorsa) düzlem zemin sanılır; ortanca ve Nested tanığı bunu
  çoğunlukla ayırır, ama hepsini değil.
- ToF'suz veri setlerinde (TUM, ETH3D, ICL-NUIM) ölçek düzeltilmez: dünyanın yukarısı ve ToF yok.
- Taşıma (madde 7) gerçek veride EuRoC'un 6 dizisinde iyileştirdi (ToF'suz dizilerde karışık; 2026-12-17 gecesi), kendi
  gerçek uçuşumuzda henüz sınanmadı. Zayıf yanları:
  - Nested'in bozuk verdiği bir pencerenin hatası, ToF zemini görene dek sonraki karelere taşınır.
  - ToF zemini uzun süre görmezse (hep yukarı ya da ileri bakış) taşınan ölçeğin küçük hataları birikebilir.
    Simülasyonun kamerasında dikey görüş 41°: zemini yalnız aşağı bakış (−35°) görüyor, düz bakış görmüyor.
  - Döngünün penceresi iki karenin ölçeği ayrıysa ikisinin arasını alır.

  Simülasyonu gerçek hattan bu kadar ayırır.
