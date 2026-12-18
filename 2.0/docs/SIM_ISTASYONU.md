# Simülasyonlu istasyon ve klavyeyle uçuş (tasarım)

> Sahibinin istekleri (2026-12-17 akşam) ve onayı ("evet başla"). Bu belge tasarımdır; her parça bitince kendi bileşen
> belgesine geçer ([ARAYUZ](bilesenler/ARAYUZ.md), [SIMULASYON](bilesenler/SIMULASYON.md),
> [ELLE_UCUS](bilesenler/ELLE_UCUS.md)). Sahibinin kalıcı kuralı: kalite önce, kısa yol yok (AGENTS, "Kalite önce").
>
> **2026-12-18 güncellemesi** (sahibinin kararları; [DURUM](DURUM.md), "Sahibin kararları (2026-12-18)"):
> - **Odalar:** kendi kurduğumuz sentetik odalar yanıltıcı bulundu ve kaldırılacak: kutu, iki oda, doğal dokulu ev,
>   eşyalı büyük oda. Yalnız ICL gibi gerçekçi sahneler kalır. Aşağıdaki "Odalar" bölümü buna göre yeniden yazılacak.
> - **Haritalama:** canlı uçuşta "Haritalamaya başla/durdur" düğmesiyle; yapıldı (`2651c63`).
> - **Bu belgede bitenler:**
>   - sim kipi, oda seçimi, kalkış noktası;
>   - klavye;
>   - otopilot düğmeleri;
>   - 3B harita;
>   - karne.
> - **Kalanlar:** belgeler ve tam kapı.

## Amaç

- **Sahibinin eğitimi:** gerçek uçuştan önce aynı istasyonla simülasyonda uçmak ("F-16 pilotları gibi"). Uçuş kararı
  ve kip seçimi sahibinin; yazılımda kip kilidi yok, kumandanın çubuğuna dokununca kontrol pilota geçer (AGENTS, "Uçuş").
- **Tek istasyon:** gerçek uçuştaki istasyon (`kasif.panel`) ve simülasyon aynı pencere. Sahibinin sözleri:
  - "istasyon uygulaması açıldığında sol üstte 'sim modu'";
  - "açıldığında video penceresinde sim görüntüsü";
  - "açıldıktan sonra istasyon yeniden başlatılana kadar kapatılamaz";
  - "uçuş sırasında sim moduna geçmek kesinlikle yasak".
- **5 test odası**, "oyun gibi" seçilir; kalkış noktasını sahibi seçer.
- **Elle uçuş ve otopilot**, aralarında geçilebilir. Otopilotun iki kipi:
  - tarama (`6_sim_icl_tarama_3b.mp4` gibi);
  - keşif (`5_sim_iki_oda_kesif_3b.mp4` gibi).
- **Haritalama gerçek uçuştaki gibi:** aynı hat, aynı Nested, aynı emniyet.
- **Klavyeyle komut gerçek uçuşta da** ("1.0'da olduğu gibi").
- **Haritanın durumunu gösteren pencere:** 3B videodaki gibi canlı; elle ve otonom kipte.

## Akış

```text
scripts\istasyon.py (argümansız) ── pencere hemen açılır; Nested arka planda yüklenir
   │
   ├─ [Sim modu] ──→ oda seçimi (5 oda) ──→ planda kalkış noktası ──→ Başla
   │                    sanal köprü (aynı süreçte, 127.0.0.1, boş bir kapı) + gerçek değerlerin günlüğü
   │
   └─ Köprü: (•) USB  ( ) Wi-Fi [IP]  [☑ Kaydet]  [Bağlan]
                        USB: istasyon `adb forward`ı kendisi kurar, 127.0.0.1'e bağlanır
   │
   ▼
Oturum: kaynak (LiveSource) → hat (Station) → bekçi (Watch) → otopilot (Pilot) ve elle uçuş (Manual)
   │
   ▼
Pencere: görüntü │ üstten harita │ emniyet şeridi │ öğütler │ durum │ otopilot satırı │ klavye satırı
         + [3B harita] penceresi (canlı)          + simde karne (süre, yol, alan, haritanın hatası, çarpışma)
```

Benzetme: arabanın gerçek gösterge paneli, sürücü kursundaki simülatöre takılır. Pano, direksiyon ve pedallar aynı;
yalnız camdan görünen yol çizimdir. Simülatörden çıkmak için arabayı yeniden çalıştırmak gerekir.

## Sim modu

- **Yeri:** pencerenin sol üstü, işaret kutusu. Açılınca oda seçimi gelir; vazgeçilirse kapalı kalır.
- **Tek yönlü:** açıldıktan sonra kutu kilitlenir; gerçek köprünün bağlantı düğmeleri de kapanır. Kapatmak için
  istasyon yeniden başlatılır.
- **Gerçek köprüye bağlıyken açılmaz.** Sahibinin kuralı "uçuşta açılamaz"dı. Claude'un önerisi daha sıkı: drone
  yerdeyken de açılmasın. Neden: istasyon aynı anda tek köprüye bağlıdır, sime geçmek gerçek drone'dan kopmak demek.
  Kopan drone 1 s sonra kumandaya döner (köprünün bekçisi), ama pilot ekranda simi görürken gerçek drone'u gözden
  kaçırabilir. Bağlanma sürerken de açılmaz.
- **Sim olduğu her an belli:** pencerenin başlığında "SİMÜLASYON: <oda>", görüntünün üstünde mor bir "SİMÜLASYON"
  etiketi. Sahibi gerçek uçuşla karıştırmasın.
- **Oda değiştirme:** sim kipinde "Odayı değiştir": oturum kapanır (otopilot bırakır, sanal köprü kapanır), oda
  seçimi yeniden açılır. Harita sıfırdan başlar; Nested yeniden yüklenmez.
- **Sanal köprü aynı süreçte** (`kasif.sim.run`'daki koşular gibi): istasyon ona gerçek köprüye bağlanır gibi bağlanır
  (sözleşme 3, imzalı satırlar, H.264). Aynı süreçte olunca 3B pencere ve karne gerçek değerleri doğrudan okur. Kapılar
  işletim sisteminin verdiği boş kapılar: USB'nin `adb forward`ıyla (9000/9001) çakışmaz.
- **Drone yerde başlar:** motorlar kapalı, kalkış noktasında. Kalkış T tuşuyla (gerçek uçuştaki gibi onay sorulur);
  sanal drone 1,2 m'ye yükselir (DJI'ın kalkışı gibi).
- **Günlükler:** `data\simulasyon\istasyon\<tarih>_<oda>\` (git dışı): gerçek değerler, izleme, emniyet, otopilot,
  elle uçuş, oturum kapanınca anahtar karelerin hataları (`kareler.csv`). Sahibinin kuralı: simin hataları kararlarda
  kullanılmaz ama kaydedilir ve analiz edilir (`scripts\simulasyon.py --analiz`).

## Odalar

| Oda | Boyu | Neyi sınar | Durum |
|---|---|---|---|
| Kutu oda | 4 × 5 m, tavan 2,6 m | ilk deneme; desenli duvarlar | var (`MeshScene.box`) |
| İki oda | 5 × 9 m, bölmede 2,2 m'lik geçiş; masa ve dolap | çok duraklı keşif, kapıdan geçiş | var (`MeshScene.two_rooms`) |
| ICL oturma odası | modelin sınırları ~9 × 5,5 m, tavan ~2,8 m; gerçek dokular (ICL-NUIM) | gerçekçi doku ve eşya | var (veri setinden; yoksa kart kapalı) |
| Doğal dokulu ev | ~10 × 8 m, 4 oda ve koridor | doğal doku (parke, sıva, halı, kumaş); çok oda | yeni |
| Eşyalı büyük oda | 7 × 9 m, tavan 3,3 m (sahibinin odasının yalnız boyu) | geniş ve yüksek oda, çok eşya | yeni |

- **Dokular:** yeni iki odada dokular programla üretilir (indirme yok): ahşap parke, sıvalı duvar, halı, kumaş,
  ahşap mobilya, fayans. Dokular dünyaya göre ölçeklenir (ör. parke tahtası ~12 cm); kutu odadaki gibi bir yüzeye
  gerilmez.
- **Gizlilik:** "eşyalı büyük oda" sahibinin odasının yalnız boyutlarını alır; yerleşim ve eşyalar uydurmadır. Oda
  ölçülünce (sahibinin açık işi) boyut güncellenir.
- **Seçim penceresi:** solda oda kartları (ad, boy, ne sınadığı), sağda seçili odanın üstten planı (uçuş yüksekliğindeki
  duvarlar ve eşyaların izi, yüksekliğe göre gölgeli). Planda tıklanan yer kalkış noktası, sürüklenen yön drone'un
  burnu. Nokta denetlenir: odanın içinde olmalı, zeminde olmalı (eşyanın üstü değil), çevresinde en az 0,5 m boşluk ve
  üstünde en az 2 m tavan olmalı. Uymazsa nedeni yazılır ve "Başla" kapalı kalır. Her odanın önerilen bir kalkış
  noktası var (bugünkü koşuların başlangıçları).

## Klavyeyle uçuş (simde ve gerçek uçuşta)

Tuşlar kumandanın Mod 2'si gibi (onaylanan plan): sol el kumandanın sol çubuğu, sağ el sağ çubuğu. Simde alışılan, gerçek
uçuşta elde tutulan kumandayla aynı olsun.

| Tuş | Ne yapar | Hız |
|---|---|---|
| W / S | yüksel / alçal | 0,3 m/s |
| A / D | sola / sağa dön | 20°/s |
| ↑ / ↓ | ileri / geri | 0,3 m/s |
| ← / → | sola / sağa kay | 0,3 m/s |
| R / F | gimbal 10° yukarı / aşağı | gimbal 1 s'de döner |
| T | kalkış (onay sorar) | |
| L | iniş (onay sorar); drone onay isterse L'ye yeniden basılır | |
| Boşluk | **DUR**: otopilot bırakır, çubuk sıfır, sanal çubuk kapanır, kumanda yönetir | |

- **Hızlar sahibinin sınırları:** yatay 0,3 m/s, dönüş 20°/s (öğüt 30°/s'de "yavaş dön" der). Eşikler kalıcı değil;
  uçuşlarla ayarlanır.
- **Nasıl gider:** klavye drone'a köprünün sanal çubuğuyla gider (otopilotunki gibi, saniyede 10 kez). İlk tuşta sanal
  çubuk açılır; tuşlar bırakılınca çubuk sıfırlanır, drone havada durur.
- **Pilotun önceliği:** kumandanın çubuğuna dokunulursa (|çubuk| > 0,15) klavye bırakır, sanal çubuk kapanır, kumanda
  yönetir (otopilotun kuralı).
- **Otopilottan geçiş:** otopilot uçarken bir hareket tuşuna basılırsa otopilot bırakır, klavye devralır ("pilot
  klavyeye dokundu").
- **Takılı tuş olmasın:** pencere odağı giderse (başka pencere, onay kutusu) basılı tuşlar unutulur ve çubuk sıfırlanır.
  1.0'da açılır listede bırakılan S tuşu basılı kalmış, sanal drone duvara uçmuştu (2026-11-02).
- **Donan pencere drone'u sürmesin:** çubuğu pencereden ayrı bir iş parçacığı yollar. Pencere 0,3 s'den uzun yanıt
  vermezse tuşlar bırakılmış sayılır. Çubuk hiç gelmezse köprünün bekçisi 0,5 s'de drone'u durdurur.
- **Kalkış ve iniş gerçek uçuşta da klavyeden** (1.0'daki gibi, onayla). Uçuş kararı pilotundur; ajanlar bu tuşlara
  basmaz (AGENTS, "Uçuş").

## Otopilot düğmeleri

- **Tarama:** bulunduğu yerde bir 360 tarama (otopilotun `duration_s=None`'u). Önce ölçek bakışı.
- **Keşif:** kip ve süre. Kip curious (sınırlara bakış) ya da 360 (her durakta tam tarama); süre 0,5–30 dakika.
- **Bırak** (kırmızı) ya da Boşluk: otopilot bırakır, kumanda yönetir. Bir hareket tuşu ya da kumandanın çubuğu da
  bırakır.
- Durum satırının başında otopilotun durumu; günlüğü oturumun klasöründe.

## 3B harita penceresi

- **Düğme:** "3B harita". Ayrı bir pencere açar, saniyede 2 kez yenilenir.
- **İçerik:**
  - istasyonun haritası: 10 cm'lik küpler, yüksekliğe göre renkli; tavana yakın olanlar kesilir, içi görünsün;
  - istasyonun bildiği yol ve kameranın görüş konisi.
  - Simde ek olarak odanın gerçek modeli, tavansız ve yarı saydam (`--ciz3b` videosundaki gibi). Bir de drone'un
    gerçek yeri: istasyonun sandığıyla arasındaki fark gözle görülür.
- **Etkileşim:** fareyle sürükleyince döner, tekerlekle yakınlaşır, çift tıklayınca başa döner.
- **Çizici:** Open3D'nin ekransız çizicisi (Filament, ekran kartında), kendi iş parçacığında. `--ciz3b`'nin
  çizimiyle ortak bir modül (`kasif.view3d`): aynı kod, aynı görünüş.
- **Eski kararın değişmesi:** ARAYUZ 3B pencereyi "seçilmeyen" diye yazmıştı (canlıda üstten görünüş yetiyor). Sahibi
  şimdi istiyor: eğitimde haritanın nasıl oluştuğunu görmek. Maliyet: ekran kartında birkaç yüz MB ve çizim süresi.
  Pencere kapalıyken hiç çizilmez.

## Simde karne

Sim kipinde durum satırlarına bir satır eklenir: süre, yol, uçuş yüksekliğinde bilinen alan, haritanın gerçek yüzeye
uzaklığı (ortanca ve %90, cm), zincir kopması, çarpışma. Hesap arka planda, 5 s'de bir (`kasif.sim.run.Sim.report`'un
parçaları). Amaç oyun gibi bir geri bildirim: pilot neyi iyi yaptığını görsün. Ölçüler simindir, yalnız fikir verir.

## Bağlantı (gerçek köprü)

> 2026-12-18: **uçarken USB olmaz**, telefonun tek USB ucunu kumanda kullanır ([KOPRU](bilesenler/KOPRU.md), "Bağlantı
> yolları"). Varsayılan Wi-Fi oldu; adres telefonun hotspot'undan kendiliğinden gelir. USB kumandasız deneme için kaldı.

- **USB:** "Bağlan"a basınca istasyon `adb forward tcp:9000 tcp:9000` ve `tcp:9001`'i kendisi kurar, 127.0.0.1'e
  bağlanır (köprü 3.0.1, [KOPRU](bilesenler/KOPRU.md)). `adb` PATH'te ya da Android SDK'nın yerinde aranır.
  Bulunamazsa ileti.
- **Wi-Fi:** IP yazılır (hotspot'ta telefonun adresi).
- **Kaydet:** işaretliyse köprüden gelen kaydedilir (`data\kayitlar`; bugünkü `--kaydet`). Varsayılanı açık: her uçuş
  veridir.
- **Komut satırı korunur:** `--canli IP` pencere açılınca kendiliğinden bağlanır. Kayıt adı verilirse kayıt oynatılır;
  bağlantı satırı yoktur. `--olc` ve `--ozet` aynı.
- **Bağlantı pencereyi dondurmaz:** bağlanma ve Nested'in yüklenmesi arka planda; pencere ne beklendiğini yazar.

## Modüller

| Modül | Ne | Yeni mi |
|---|---|---|
| `kasif.session` | Oturum: kaynak (canlı, sim ya da kayıt), hat, bekçi, otopilot, elle uçuş, günlükler; kurulması ve kapanması | yeni (`panel.run`'dan ayrılır) |
| `kasif.manual` | Klavyeyle uçuş: tuşlar → sanal çubuk; devralma, DUR, kalkış, iniş | yeni |
| `kasif.view3d` | Canlı 3B çizici (Filament); `--ciz3b` de bunu kullanır | yeni (`sim.visual.render_3d`'den) |
| `kasif.sim.rooms` | Odalar: kurulumu, planı, kalkış noktasının denetimi | yeni |
| `kasif.sim.textures` | Programla doğal dokular | yeni |
| `kasif.sim.scene` | Yeni iki odanın ağı (dünyaya göre ölçekli doku) | değişir |
| `kasif.sim.bridge` | Drone yerde başlayabilir | değişir |
| `kasif.sim.run` | Sanal köprü ile kaynağın kurulumu ortak (koşular ve istasyon) | değişir |
| `kasif.panel` | Bağlantı satırı, sim kipi, oda seçimi, klavye, otopilot düğmeleri, 3B pencere, karne | değişir |

Gereksiz kod yok: her parça yukarıdaki bir isteğe bağlı. Kısa yol yok: oturum ayrı bir modüle çıkıyor, çünkü pencere
artık bağlantıdan önce açılıyor ve oturum oda değişince yeniden kuruluyor.

## Testler

- **Birim:**
  - odalar: kurulum, plan, kalkış denetimi (zemin, eşya üstü, duvar dibi, dış);
  - dokular: ölçek, tekrar;
  - elle uçuş: sahte köprü ve sahte saatle; tuş → çubuk, ilk tuşta sanal çubuk, bırakınca sıfır, DUR, kumandanın
    devralması, odak kaybı, donan pencere, otopilotu bırakma, kalkış ve iniş onayı;
  - oturum: sim kilidi, gerçek bağlıyken sim yok, oda değişince harita sıfır, kapanınca her şey durur;
  - pencere: bağlantı satırı, sim kutusunun kilidi, tuşların elle uçuşa gitmesi, düğmeler;
  - 3B çizici: siyah olmayan kare, küplerin rengi.
- **Entegrasyon:** sim oturumu (ideal algı, ekran kartı gerekmez). Yerde başlar; klavyeyle kalkış; 2 s ileri; tarama.
  Harita büyür, çarpışma yok, günlükler yazılır.
- **Sistem (elle):** sahibinin eğitimi; ilk oturumların günlükleri analiz edilir.
- **Kalite kapısı** (`scripts\kalite.py`) geçmeden bitmiş sayılmaz.

## Sıra

1. Sim temeli: yerde başlayan sanal drone, ortak kurulum, odalar (bugünkü üç oda), plan ve kalkış denetimi.
2. Oturum, argümansız açılış, bağlantı satırı (USB, Wi-Fi), sim kipi ve oda seçimi.
3. Klavyeyle uçuş.
4. Otopilot düğmeleri.
5. 3B harita penceresi ve simde karne.
6. Yeni iki oda: doğal dokulu ev, eşyalı büyük oda.
7. Belgeler, testler, kapı.

Sonra (DURUM, "Şimdi sıradaki"):
- yarı otonom elle kip (oklarla yol gösterme; varınca bakışları drone'un kendisi yapması; "yavaşla", "yavaş dön",
  "zincir koptu → son konuma dön" uyarıları);
- sahte engellerin simle düzeltilmesi;
- sahibinin eğitimi ve ilk gerçek uçuş.

## Tartışılacaklar

- **Tuşlar:** onaylanan plan Mod 2 (kumanda gibi). 1.0'ın tuşları başkaydı (W/S ileri-geri, A/D yana, Q/E dönüş, R/F
  yukarı-aşağı). Claude'un önerisi Mod 2: gerçek uçuşta elde kumanda var, alışkanlık aynı olsun. Sahibi 1.0'ınkini
  isterse tek bir tablo değişir.
- **Sim kilidi daha sıkı:** gerçek köprüye bağlıyken (drone yerdeyken de) sim açılmaz (yukarıda, gerekçesiyle).
- **Kaydet varsayılanı açık:** her gerçek uçuş kaydedilir (oda görüntüsü içerir; kayıtlar depo dışında).
