# Planlayıcı: sonraki durak ya da bakış ve yol (`kasif.planner`)

## Ne için

Otonom keşifte (Faz 7c; [OTONOMI_PLANI](../OTONOMI_PLANI.md)) drone her durakta 360 tarama yapar
([OTOPILOT](OTOPILOT.md)). Sonra şu soruya yanıt gerekir: nereye gidilsin? Planlayıcı haritaya bakıp en verimli sonraki
durağı ve oraya güvenli bir yolu verir. Süre bütçesini de gözetir: gidip tarayıp başlangıca dönmeye süre yetmeyecekse
o durağı seçmez. Durak kalmayınca otopilot başlangıca döner.

Benzetme: karanlık bir evi el feneriyle keşfetmek. Her odada durup feneri dört bir yana çeviriyorsun; sonra en çok yeni
yer göreceğin ama en az yürüyeceğin kapıya gidiyorsun; saat daralınca eve dönüş yoluna uzak kapıları seçmiyorsun.

```mermaid
flowchart LR
    harita["Harita: durum ve engel mesafesi"] --> kesit["Kesit: uçuş yüksekliğinde 0,2 m'lik hücreler"]
    kesit --> guvenli["Güvenli ve geçilebilir hücreler"]
    kesit --> kazanc["Adayların kazancı: görülecek bilinmeyen alan"]
    guvenli --> yol["En kısa yollar: buradan ve başlangıçtan"]
    kazanc --> secim["Kazanç ÷ süre en büyük, süreye sığan aday"]
    yol --> secim
    secim --> durak["Sonraki durak ve yolu"]
```

## Girdi ve çıktı

- **Girdi:**
  - haritanın sorguları (`Station.state`, `Station.clearance`; doğu, kuzey, yukarı; m);
  - drone'un şimdiki yeri ve başlangıç yeri (haritada, m);
  - kalan süre (s);
  - umutsuz hücreler (önceki taramalardan).
- **Çıktı:**
  - `Stop`: durağın yeri, kazancı (m²), oraya gitme süresi (s), yolu (doğu, kuzey noktaları), puanı (m²/s);
  - ya da yok (aday kalmadı ya da süre yetmiyor);
  - `route`: iki nokta arasında güvenli yol (başlangıca dönüş için).

Planlama bir durakta bir kez yapılır; iki odalı sahnede son bakıştan durağın seçimine 0,3–1,3 s (haritanın sırasının
boşalması dahil).

## Nasıl çalışır

**1. Kesit** (`survey`): harita, drone'un yüksekliğinde, her yönde 8 m'lik bir alanda 0,2 m'lik hücrelerle okunur.
Keşifte kesit başlangıcı da 1 m payla kapsar (`reach`; 2026-12-17'deki incelemede bulundu): başlangıç kesitin
dışındaysa `cell_of` onu kenara kırpıyordu; dönüşün süresi kenardan ölçülüyor, dönüş yolu kenarda bitiyordu.
Kesit sabit bir kafese oturur (köşesi hücre boyunun katında); böylece bir hücre duraktan durağa aynı adı (`key`) taşır.
Her hücrede:

- **Durum:** hücrenin içinden 3 × 3 noktayla sorulur. Biri doluysa dolu, değilse biri bilinmiyorsa bilinmiyor, yoksa
  boş. Temkinli seçim: ince bir duvar hücrenin arasından kaçmasın.
- **Yatayda engele uzaklık:** uçuş yüksekliğinin ±0,3 m bandında dolu olan en yakın hücreye. Sahibinin "engelden en az
  0,8 m" sınırı yatayda uygulanır. Ölçüm (ICL oturma odası, 1,33 m yükseklik): 3B uzaklıkla boş hücrelerin yalnız
  %17'si 0,8 m'yi tutuyor, çünkü 0,75 m'lik bir masa bile drone'a 0,6 m. Bu yorum sahibinin onayını bekliyor (DURUM).
- **Her yönde (3B) engele uzaklık:** yalnız dolu küpler; en az 0,5 m (emniyetin "yavaşla" eşiği).
- **Bilinmeyene uzaklık:** kesitte en yakın bilinmeyen hücreye (2B). Kıyının 3B uzaklığı burada işe yaramaz: drone'un
  tam üstü hiç görülmediği için yerinde duran drone'un bile kıyıya uzaklığı birkaç santimdir.

**2. Güvenli ve geçilebilir hücre:**

- güvenli: boş, yatayda engelden en az 0,8 m, her yönde en az 0,5 m, bilinmeyenden en az 0,5 m, **altında drone'a 0,5
  m'den yakın eşya yok**;
- altında yakın eşya var (`low`; 2026-12-22): zeminden 0,4 m'den yüksek bir yüzey (eşya) drone'un 0,5 m'den (`OVER_M`)
  yakın altında. Masanın üstünden geçilir, dolabın ve rafın yanından dolanılır. 1,5 m'de uçan drone 0,75 m'lik masanın
  0,75 m üstünden geçer; 0,5 m DJI'ın kendi eşiği (o kadar yakında alçalmayı durdurur). Brave de bu kurala uyar: payı
  (her yönde 0,35 m) masanın 0,35 m üstüne izin verirdi. Drone zaten bir eşyanın üstündeyse o eşyanın 1 m yakını
  serbesttir: inebilsin. Zemin bilinmiyorsa (ToF yok) kural işlemez.

  Neden değişti: 2026-12-20'den 22'ye eşyanın üstünden **hiç** geçilmiyordu. Sahibi üçüncü uçuşta gördü: "ne brave ne de
  curious kırmızı masanın üstünden uçmaya cesaret edemedi". O kuralın iki nedeni vardı. Birincisi, masanın kenarında DJI
  kendiliğinden 20–50 cm alçalıyordu; bunu artık otopilotun yükseklik tutması karşılıyor ([OTOPILOT](OTOPILOT.md),
  "Yükseklik"). İkincisi, DJI hızını alttaki yüzeye uzaklıkla ölçeklediği için yedi geçişte komuttan ortanca 1,5 kat
  hızlı gitti (zeminin üstünde oran 1,02). Bu hâlâ geçerli ama kısa sürüyor: 0,2 m/s'de kenarı geçerken 0,3 m/s. Kuralın
  bedeli büyüktü: o salonda ulaşılabilen alanı 29'dan 17 m²'ye indiriyordu;
- geçilebilir: güvenliler ve drone'un yerinin (ve başlangıcın) 0,6 m çevresindeki, engele o yerden daha yakın olmayan boş
  hücreler (`passable`). Sınırın içine sürüklenmiş drone böylece çıkabilir; 19 Aralık'ta masanın dibinde kalan drone'un
  hiçbir yere yolu çıkmamış, keşif 518 s kala bitmişti. Bilinmeyene yakınlık da orada aranmaz. Neden: kamera yalnız önünü gördüğü için drone'un yanı başında görülmemiş küçük cepler kalabiliyor (ICL'de
  pencereye bakan yönde); bilinmeyene yakınlık şartı orada aransa drone yerinden çıkamazdı. Drone'un kendi yeri haritada
  da boş sayılır (kör cep, [DOLULUK](DOLULUK.md)); ilk gerçek uçuşta bu yokken ulaşılabilir alan 0 m² çıkmış, Keşif hemen
  bitmişti.

**3. Kazanç** (`visible`, `gains`): adaydan 90 yöne (4°'de bir) 6 m'ye kadar ışın atılır. Dolu hücrede ve uçuş
bandındaki engelde ışın durur. Işının geçtiği bilinmeyen hücreler görülecek alandır (m²). 6 m, haritaya giren en uzak
derinlik.

**4. Umutsuz hücreler:** iki ayrı bakışta görüş alanında kaldığı hâlde bilinmeyen kalan hücreler kazanca sayılmaz.
Bunlar pencereden dışarısı ve camdır; sayılsalardı planlayıcı aynı pencereye bakmak için durak seçip dururdu. Tek bakış
yetmez: harita, 6 m'den uzaktaki yüzeye giden ışında aradaki boşluğu da işlemez. Yaklaşınca görülecek yer ilk bakışta
bilinmeyen kalır. İlk sürüm tek bakışla umutsuz sayıyordu; iki odalı sahnede curious kipi öbür odayı hiç
hedeflemedi. Aynı yerde yeniden taramak yeni bir şey göstermez: önceki durakların 1 m yakınına durak konmaz.

**5. Yol ve süre:** geçilebilir hücrelerde en kısa yollar (Dijkstra, `scipy`; 8 komşu; köşeden kesmeden), biri drone'un yerinden
biri başlangıçtan. Yol doğru parçalarına kısaltılır (çizgi geçilebilir kaldıkça). Gitme süresi yol ÷ 0,2 m/s.

**6. Seçim** (`best_stop`):

- Adaylar her iki hücreden biri (0,4 m arayla) ve güvenli.
- Puan: kazanç ÷ (gitme + tarama süresi), tarama ~70 s.
- Kazancı 1 m²'den küçük aday sayılmaz.
- Koşul: gitme + tarama + başlangıca dönüş + 30 s pay ≤ kalan süre.
- Aday kalmazsa keşif biter, drone başlangıca döner.

360 kipinde FUEL'in global turu yok: her durak zaten her yöne baktığı için en iyi tek durak yeterli.

**7. Curious kipi** (`next_look`; FUEL'in katmanları, [FUEL](../inceleme/FUEL.md)): durakta tam tarama yerine yalnız
hedef sınıra bakılır.

1. **Sınır kümeleri** (`frontier_clusters`): umutsuz olmayan bilinmeyene komşu boş hücreler, bağlı kümeler hâlinde.
   Asıl ekseni boyunca 2 m'den geniş küme ortancasından ikiye bölünür (`_split`); 3 hücreden küçük küme sayılmaz.
2. **Bakış noktaları** (`_views`): kümenin ortasına 1–3 m uzak, ulaşılabilir, güvenli hücreler (0,6 m arayla). Yön
   kümenin ortasına bakar; süpürme kümenin açısal genişliğinin yarısıdır (en çok 40°). Kazanç, bu dilimde (süpürme +
   kameranın yarım görüşü, 33,5°) görülecek bilinmeyen alandır. Kümenin en iyi üç bakışı tutulur.
3. **Global tur** (`_tour`): drone'un yerinden başlayıp her kümenin en iyi bakışına bir kez uğrayan en ucuz sıra.
   Bedel: yol ÷ 0,2 m/s + yön değişimi ÷ 20°/s. 8 kümeye kadar tam çözülür (Held–Karp); fazlasında en yakın komşu ve
   2-opt.
4. **Yerel inceltme** (`_refine`): turun ilk üç kümesinde, her kümenin üç bakışı arasından toplamı en ucuz zincir
   seçilir (katmanlı en kısa yol). FUEL'deki gibi: tur kaba sırayı verir, yakın gelecek inceltilir.
5. **Koşul:** bakışa gidip bakıp (12 s) başlangıca dönmek süreye 30 s payla sığmalı; turun başı sığmazsa sıradaki
   denenir; hiçbiri sığmazsa keşif biter. Başlangıcın hücresine ulaşılamıyorsa dönüş ona en yakın ulaşılabilir hücreye
   hesaplanır (`_closest`; üç seçicide de): 19 Aralık'ta başlangıç duvara 0,8 m'den yakın kalınca dönüş yolu "yok"
   sayılmış, keşif 790 s kala bitmişti.

**8. Yüzey turu** (`next_detail`; 2026-12-19). Yukarıdaki iki kip yalnız uçuş yüksekliğindeki kesite bakar: kesitte
bilinmeyen kalmayınca keşif biterdi. Sahibinin şato denemesinde 15 dakikanın 11'i dururken keşif bitti; salonun bir yanı
"jagged" ve delikli kaldı, çünkü zemindeki delik ve yalnız uzaktan görülmüş duvar sayılmıyordu. Benzetme: odayı süpürüp
bitirdin, süren kaldı; şimdi eğilip köşelere bakıyorsun.

1. **Eksik hücreler** (`weak_cells`). Her hücrenin sütununa, zeminden uçuş yüksekliğinin 0,7 m üstüne dek bakılır. İki
   durumda eksiktir:
   - delik: hücre boş, ama altında hiç yüzey görülmemiş (zemin haritada yok);
   - uzaktan görülmüş yüzey: yüzeyinin yarısı bile 3 m'den yakından görülmemiş (`Station.closest`). Derinliğin hatası
     uzaklıkla büyür; uzaktan görülen duvar kaba ve tırtıklı çizilir.
2. **Bakış noktaları** curious kipindeki gibi (`_views`): kümenin 1–3 m uzağında, güvenli hücreler. Kazanç, oradan
   3 m'ye dek görülecek eksik alan; ışın ilk dolu hücrede durur ve onu da sayar (`facing`).
3. **Seçim:** kazanç ÷ (gitme + 30 s bakma) en büyük olan. Global tur burada yok: eksiklerin hepsine yetecek süre yoktur,
   önce büyükler kapansın.
4. **Bırakma:** iki kez bakılıp hâlâ eksik görünen hücre (cam, siyah eşya) bir daha sayılmaz; 0,4 m²'den az kazançlı
   bakışa gidilmez. Süre ya da eksik bitince başlangıca dönülür.

Ölçüm (şato salonu, Nested'le, 15 dakikalık bütçe; gerçek yüzeyin haritada çizilen payı; `sato_20261219\kapsama.py`):

| | Yüzey turundan önce | Sonra | Bakış |
|---|---|---|---|
| En kısa turla seçim (ilk deneme) | %93 (zemin 97, duvar ve eşya 89) | %96 (zemin 99, duvar ve eşya 93) | 11 |
| **Kazanç ÷ süreyle seçim**, 1. koşu | %88 (zemin 93, duvar ve eşya 85) | **%99 (zemin 100, duvar ve eşya 98)** | 7 |
| **Kazanç ÷ süreyle seçim**, 2. koşu | %81 (zemin 89, duvar ve eşya 75) | **%96 (zemin 99, duvar ve eşya 94)** | 10 |

Önceki kodla drone keşfi 5. dakikada bitirip dönüyordu. Birinci koşuda bakacak yer kalmayınca 4,5 dakika erken döndü.

**9. Brave kipi** (`next_far`; sahibinin isteği, 2026-12-20): "sürekli ileri gitmek isteyecek … gördüğü açıklıktan daha da
ileri". Curious'un sınır kümeleri burada **açıklık** sayılır; fark seçimde ve payda:

1. **Dar geçit:** engelden 0,8 değil 0,35 m (3B) yeter. Drone'un yarı genişliği 0,18 m.
2. **Ortadan geçme:** engele yakın hücrenin yolu 4 kata dek uzun sayılır (`TOLL`): yol dar yerde ortadan, açıkta
   duvardan uzaktan gider. Çizgi kısaltılırken de daha dar bir yerden geçirilmez.
3. **Seçim:** her açıklığa ulaşılabilen en yakın (ama açıkta duran) hücre bulunur. Puan = başlangıçtan oraya yol − 0,8 ×
   şimdiki yerden yol − açıklığa kalan + 0,2 × görülecek m². Önünde açıklık varken geri dönmez; önü kapanınca gördüğü
   en uygun açıklığa döner.

Sahibinin gerçek uçuşunun haritasında denendi (harita uçuşun o anındaki hâli; sahibinin işaretlediği yerler):

| An | Drone nerede | Curious nereye giderdi | Brave nereye gidiyor |
|---|---|---|---|
| 3:25 | İlk salonun ortası | 2,8 m öteye, 4 m² görmeye | **Kahverengi** açıklığa, 12 m² |
| 4:22 | Sarı geçidin önü | Olduğu yere, 1 m² | **Sarı** geçitten (1,07 m) öbür salona, 16 m² |
| 8:22 | Öbür salonda, elle geçirilmiş | 2,6 m öteye, 4 m² | **Yeşil** alana, 14 m² |

## Önemli işlevler

- `survey(state, clearance, here, reach=None)`: kesit (`Grid`: durum, yatayda engel, 3B engel, bilinmeyene uzaklık;
  `safe`, `cell_of`, `center`, `key`); `reach` (keşifte başlangıç) verilirse kesit onu da kapsar.
- `passable(grid, *anchors)`: geçilebilir hücreler.
- `distances(grid, start, mask)`, `path_to`, `shorten`: en kısa yol ve kısaltılması.
- `visible(grid, cell)`: hücreden görülecek bilinmeyen hücreler (kafesteki adlarıyla).
- `gains`, `best_stop` (360 kipi; `visited`: önceki duraklar), `route`.
- `unseen(state, here, heading, pitch)`: bir bakışın görüş alanında 3 m'ye dek bilinmeyene giren ışınların payı; otopilot
  bakılmış yere yeniden bakmasın.
- `frontier_clusters`, `_split`, `_views`, `_tour`, `_refine`, `next_look` (curious kipi; `Look`: nokta, yön,
  süpürme, kazanç, yol).
- `weak_cells`, `facing`, `next_detail` (yüzey turu): eksik hücreler, bir bakışta görülecek eksikler, sonraki bakış.
- Kullanan: `Autopilot` keşif görevi (`duration_s` ve `mode` verilince; [OTOPILOT](OTOPILOT.md)).

## Ayarlar

Kodda sabit; hepsi başlangıç değeri, veriyle iyileşir.

| Ad | Değer | Neden |
|---|---|---|
| `CELL_M`, `SAMPLES` | 0,2 m, 3 × 3 | Hücre; ince duvar kaçmasın |
| `RANGE_M` | 8 m | Kesitin drone'dan uzaklığı |
| `CLEARANCE_M` | 0,8 m | Sahibinin sınırı; yatayda, uçuş bandında |
| `BAND_M` | 0,3 m | Uçuş yüksekliğinin altında ve üstünde yatay engele giren bant |
| `NEAR_M` | 0,5 m | Her yönde en az; emniyetin "yavaşla" eşiği |
| `SHORE_M` | 0,5 m | Bilinmeyenden en az |
| `ESCAPE_M` | 0,6 m | Drone'un yerinin çevresinde bilinmeyene yakınlık aranmaz |
| `BOLD` | 0,35 m engelden (3B), 0,4 m bilinmeyenden | Brave'in payları; öbür kiplerinki `CAREFUL` |
| `TOLL` | 3 | Brave: engele yakın hücrenin yolu bu kata dek uzun sayılır |
| `AWAY_BACK`, `AWAY_GAIN` | 0,8, 0,2 m/m² | Brave: geri uçulacak yolun cezası, geniş açıklığın ödülü |
| `RAISED_M`, `OVER_M`, `LEAVE_M` | 0,4 m, 0,5 m, 1 m | Bundan yüksek yüzey eşyadır; eşyanın üstünden en az bu kadar yukarıdan geçilir; üstündeki drone'un inebileceği çevre |
| `SEE_M`, `RAYS` | 6 m, 90 | Taramanın göreceği en uzak yer (haritanın en uzak derinliği); ışın sayısı |
| `STRIDE` | 2 | Adaylar 0,4 m arayla |
| `SPEED_MPS` | 0,2 m/s | Sabit ve yavaş (sahibinin isteği, 2026-12-19; sınırı 0,3): harita yetişir |
| `REFUSED_M` | 0,5 m | Giderken yolu kapanan bakış noktasının bu kadar yakını yeniden seçilmez (`refused`) |
| `SCAN_S`, `RESERVE_S` | 70 s, 30 s | Bir taramanın süresi (simülasyonda 63–69 s); dönüşte pay |
| `MIN_GAIN_M2` | 1 m² | Bundan az yer gösterecek durağa ya da bakışa gidilmez |
| `HOPELESS_LOOKS` | 2 | Bu kadar bakışta görülüp bilinmeyen kalan hücre umutsuz |
| `REVISIT_M` | 1 m | Önceki durakların bu kadar yakınına durak konmaz |
| `REACH_MARGIN_M` | 1 m | Kesit başlangıcı bu payla kapsar: 0,8 m kuralı kesitin içinde ölçülsün |
| `VIEW_MIN_M`, `VIEW_MAX_M`, `VIEW_STRIDE` | 1–3 m, 3 | Curious: bakış noktası kümeye bu aralıkta; adaylar 0,6 m arayla |
| `CLUSTER_M`, `MIN_CLUSTER` | 2 m, 3 hücre | Curious: geniş küme bölünür; küçük küme sayılmaz |
| `VIEWPOINTS`, `REFINE`, `EXACT_TOUR` | 3, 3, 8 | Curious: kümenin bakışı, inceltilen küme, tam çözülen tur |
| `LOOK_S`, `SPAN_MAX_DEG`, `FOV_DEG` | 12 s, 40°, 67° | Curious: bakışın süresi, en çok süpürme, kameranın yatay görüşü |
| `DETAIL_M`, `DETAIL_UP_M` | 3 m, 0,7 m | Yüzey turu: bundan yakından görülmüş yüzey tamam; sütunun üstü uçuş yüksekliğinin bu kadar üstü |
| `DETAIL_GAIN_M2`, `DETAIL_S` | 0,4 m², 30 s | Yüzey turu: en az kazanç (duvarda 2 m) ve bir bakışın süresi |

## Hata durumları

- Aday yok (her yer görüldü, umutsuz ya da süre yetmiyor): `None`; otopilot başlangıca döner.
- Başlangıca yol yok: `route` başlangıca ulaşılabilen en yakın güvenli hücrede biter; otopilot oraya döner ve uzaklığı
  söyler ("başlangıcın 0,2 m yakınına dönüldü"). Neden: başlangıcın hücresi haritada 0,8 m kuralını tutmayabilir;
  0,2 m'lik ızgara ve küp payı yüzünden gerçekte ~0,9 m'lik açıklık 0,7 görünür (ICL'de ideal algıyla, 2026-12-16;
  önceden "dönüş yolu bulunamadı"). Hiçbir yere gidilemiyorsa yol drone'un yerinde biter.
- Konum bilinmiyorsa (zincir bağlı değil) planlama yapılmaz; otopilot bırakır.

## Testler

`tests/unit/test_planner.py`, yapay bir haritayla: iki oda, aralarında 2,4 m'lik geçiş; doğudaki oda bilinmiyor.

- Kesit: boş, bilinmeyen ve dolu hücreler; yatayda engele ve bilinmeyene uzaklık; başka bir yerden alınan kesitte aynı
  hücre aynı adı taşır.
- Güvenli hücreler duvardan ve bilinmeyenden uzak.
- En iyi durak geçişin önünde: doğudaki odanın çoğunu gösterir; yolu geçilebilir hücrelerden; süresi yol ÷ hız; süre
  yetmezse durak yok.
- Umutsuz hücreler kazanç getirmez.
- Yol bölme duvarını geçişten dolanır. Hedef köşede, duvarlara 0,3 m ise yol hedefe en yakın güvenli hücrede biter
  (`test_route_ends_at_the_nearest_safe_place_when_the_goal_is_too_close_to_a_wall`).
- Drone yanı başındaki görülmemiş cepten çıkabilir; geçilebilirlik olmadan çıkamazdı. Duvara 0,5 m kalmışsa da çıkar,
  çıkarken duvara daha çok yaklaşmaz (`test_the_drone_can_leave_a_place_too_close_to_a_wall`).
- Yol masanın üstünden geçer, dolabın yanından dolanır; dolabın üstündeki drone inebilir; zemin bilinmiyorsa kural yok
  (`test_the_path_goes_over_a_low_table_and_around_a_high_one`).
- Başlangıç duvarın dibindeyse üç seçici de sürer (`test_a_home_too_close_to_a_wall_does_not_end_the_exploration`).
- Bilinen yere bakışın yeni yer gösterecek payı 0, bilinmeyen odaya bakışınki büyük (`unseen`).
- Başlangıç kesitin dışındaysa yol kenarda biter; `reach` verilince kesit onu kapsar, yol başlangıca varır
  (`test_the_slice_reaches_a_far_home`; kesit burada 3 m).
- Aynı yere yeniden durak konmaz.
- Yüzey turu: zemini görülmemiş yer ve yalnız 5 m'den görülmüş duvar eksik, yakından görülmüş duvar değil; her bakış
  eksiğin 1–3 m yakınından; yakından görülünce kapanır ve tur biter; yeterince bakılmış hücreye ve süre yokken gidilmez.
- Curious: sınır kümeleri geçişin önünde, umutsuzlar sayılmaz; geniş küme bölünür; tur 8 düğümde tam (bütün sıralarla
  karşılaştırıldı), 12 düğümde sezgisel; sonraki bakış bilinmeyen odaya döner, yolu geçilebilir hücrelerden, süre
  yetmezse yok; yerel inceltme tek kümede en yakını, iki kümede zincirin ucuzunu seçer.

Simülasyon koşuları ve iki kipin karşılaştırması: [OTOPILOT](OTOPILOT.md), "Testler". Kısaca (iki oda, ideal
algı): curious 260 s'de 53,8 m², 360 409 s'de 51,6 m²; 120 s'de curious 48, 360 37 m².

## 25010

- **İşlevsel uygunluk:** sonraki durak, güvenli yol, süre bütçesi ve başlangıca dönüş.
- **Güvenlik:** yol yalnız bilinen boşluktan ve engelden uzaktan; emniyet bekçisi ayrıca her an durdurur.
- **Verimlilik:** planlama ayrı iş parçacığında (`autopilot._think`): o sırada drone durur, çubuk komutu kesilmez.
- **Test edilebilirlik:** saf işlevler; yapay haritayla, drone'suz sınanır.

## Bilinen sınırlar

- **Dar kapı:** 0,8 m'lik yatay sınırla drone 1,6 m'den dar bir geçişten geçemez; ev kapıları 0,8–0,9 m. Sahibinin
  kararı gerekiyor (DURUM). İki odalı sahnede geçiş 2,2 m.
- **Tek yükseklik:** drone hep aynı yükseklikte uçar; kesit tek. Merdiven, yükseklik değişimi yok.
- **Kazanç düzlemde:** görülecek alan uçuş yüksekliğindeki kesitte sayılıyor. Zemini ve alçak duvarı yüzey turu
  tamamlar; tavan ve yüksek duvarlar ayrıca ölçülmüyor.
- **Sahte engel:** ilk gerçek uçuştaki sahte engellerin kaynağı masaların şişirdiği ölçekti, düzeltildi ([OLCEK](OLCEK.md)).
- **Süre yalnız planlamada:** taramanın ortasında süre denetlenmiyor; emniyet duraklamaları süreyi uzatabilir (30 s pay
  bunun içindir).
