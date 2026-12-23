# Durum

> Canlı dosya: şu anki durum, iş bölümü ve sıradaki işler; her oturumun sonunda güncellenir. Son güncelleme:
> 2026-12-23 akşamüstü, Claude (Opus 5.6). Geçmiş (biten fazların işleri, eski kararlar, kapanmış
> hatırlatmalar, eski günlük): [GECMIS.md](GECMIS.md).

## Özet

- **Şu an (2026-12-23 akşamüstü; Claude Opus 5.6):** gecenin işi sahibinin onayıyla `main`'e birleşti ve GitHub'a gitti
  (`225b727`). Üstüne sahibinin dört isteği yazıldı: eşyanın üstünden, üstünde en az 1 m boşluk varsa geçer; hep zeminle
  tavanın ortasında uçar; brave hiç girmediği geçidi de dener; yerdeyken "Başlat" drone'u kaldırır, bitince indirir.
  Dalda commit'li, simülasyonda sınandı, **gerçek drone'da denenmedi**. Sırada: birleştirme onayı ve dördüncü uçuş
  ([UCUS_PLANI](UCUS_PLANI.md)). Ayrıntı "Gündüz çalışması (2026-12-23)"de.
- **Önceki (2026-12-22 gece; Claude Opus 5.5, sahibi uyurken):** 20 Aralık'ın iki uçuşu incelendi
  ([UCUS_20261220](raporlar/UCUS_20261220.md)). Sahibinin gördüğü "kırmızı masanın üstünden geçmeye cesaret edemedi"nin
  nedeni, 20 Aralık gecesi koyduğum "eşyanın üstünden hiç geçilmez" kuralıydı; artık üstü drone'un en az 0,5 m altındaki
  eşyanın üstünden geçiliyor (brave'in 8,9 m uzakta biten dönüşünü de bu kural kesmişti). Pencere görülmemiş yeri
  "Engel" diye yazıyordu: düzeldi. Sahibi 2026-12-23'te onayladı. Ayrıntı "Gece çalışması (2026-12-22)"de.
- **Önceki (2026-12-20 akşam):** sahibi yeni kodla iki gerçek uçuş yaptı (dalından açılan istasyon, köprü 3.0.3).
- **Daha önce (2026-12-20 akşamüstü):** sahibi uçarken gördüklerini yazdı; yedisi de ele alındı. En
  önemlisi benim yanlış okuduğum: otopilotta drone **kendiliğinden alçalıyordu** (DJI masa kenarında 20–50 cm indiriyor);
  yüksekliği artık otopilot tutuyor. **Brave** kipi yazıldı, pencerenin kipleri sadeleşti, üç gerçek dış mekân sahnesi
  geldi, telefon uygulamasında drone'un pili büyük yazıyla. Hepsi dalda; **gerçek drone'la denenmedi**, köprü 3.0.3
  kurulmadı. Ayrıntı "Gündüz çalışması (2026-12-20)"de.
- **Önceki (2026-12-20 gece; sahibi uyurken):** 19 Aralık akşamının dört gerçek uçuşu incelendi
  ([UCUS_20261219](raporlar/UCUS_20261219.md)), yedi neden bulunup düzeltildi. En önemlileri: DJI hızı eksik söylüyor (yer hatası
  18–21'den 5–8 cm'ye, [HIZ](bilesenler/HIZ.md)); telefonla bağlantı kopunca keşif bitiyordu (köprü 3.0.3 derlendi, **telefona
  kurulmadı**); her başlatmada çevre baştan taranıyordu. Hepsi dalda, gerçek drone'la denenmedi. Sahibinin uçarken gördüğü
  hatalar daha yazılmadı. Ayrıntı "Gece çalışması (2026-12-20)"de.
- **Önceki (2026-12-19 akşam):** sahibinin şato denemesinde gördüğü üç sorun (duvara gitme, eksik kalan
  yer, donan 3B pencere) ve sahte engelin asıl nedeni düzeltildi; dün geceki uçuşun kaydında ve şatoda ölçüldü. Dalda
  commit'li, `main`'e birleşmesi sahibinin onayında. Ayrıntı "Akşam çalışması (2026-12-19)"da.
- **Önceki (2026-12-19 öğleden sonra):** gecenin işi sahibinin onayıyla `main`'e birleşti ve GitHub'a
  gitti (`96d5c69`); köprü 3.0.2 telefona kuruldu, USB'den el sıkışma geçti. Yapay odalar kaldırıldı, yerlerine gerçekçi
  sahneler geldi; o da `main`'de ve GitHub'da (`a8a9ef6`). Kararlar ve sorular "Sahibin kararları (2026-12-19)"da.
- **Önceki (2026-12-19 gece; sahibi uyurken):** ilk gerçek otonom uçuş (2026-12-18 22:05, 20 dk;
  [UCUS_20261218](raporlar/UCUS_20261218.md)) incelendi. Keşif'in ilerlememesinin ve donukluğun altı nedeni bulundu,
  düzeltildi; gerçek drone'la denenmedi. Ayrıntı "Gece çalışması (2026-12-19)"da.
- **Önceki (2026-12-18 gece; Claude Opus 5.5, devralan oturum):** uçuş hazırlığının kodu ve belgeleri bitti,
  commit'li; tam kapıda yalnız bilinen istisna kaldı. Sıra sahibinde.
  - Hepsi `main`'de (ileri sarma, sahibinin onayıyla, 2026-12-18 gece); istasyon artık asıl klasörden açılır.
    GitHub'a 2026-12-19'da gönderildi.
  - Tam kapı (kalan tek test bilinen istisna, yeniden başlama süresi ≤ 10 s; sahibi kabul etti, 2026-12-09):
    - devralınan hâl (`66e18e7`): 745/746, 11,8 s, kapsam %95,59;
    - bu oturumun son hâli: 766/767, tek başına yinelenince 11,1 s, kapsam %95,70.
  - **Uçarken bağlantı Wi-Fi'dan**, USB'den değil: telefonun tek USB ucunu kumanda kullanır.
  - Gerçek kayıtlar bugünkü istasyona oynatıldı; haritayı hiç başlatmayan iki tuzak bulundu ve kapatıldı (kopan zincirin
    ardından boş harita; kayan barometrenin kilitlediği ölçek).
  - Sıradaki adımlar: [UCUS_PLANI](UCUS_PLANI.md) (masa → açık alan → oda). Bu oturumun işi "Akşam çalışması
    (2026-12-18)"de; sahibinin son kararları "Sahibin kararları (2026-12-18)"de.
- **Fazlar:** 0, 1 ve 2 bitti; raporları ve sunumları `raporlar\` altında, hepsi `main`'de ve GitHub'da. Faz 3'ün
  (konum) bitti (2026-12-07, sahibinin onayıyla): rapor [FAZ3.md](raporlar/FAZ3.md), sunum `raporlar\FAZ3.pdf`,
  tam kapı geçti. Ertelenenler: arka plan katmanı ve ToF'la ölçek Faz 4a'ya, poz grafiği Faz 5'e, hız ve yatay denetim
  Faz 6'ya. Faz 3, 4 ve 5 de 2026-12-10'da `main`'e birleştirilip GitHub'a gönderildi (sahibinin onayıyla bu
  oturumda; önceki karar "ilk hesap birleştirir"di).
- **Public kopya (2026-12-10):** `github.com/Runomm/Kasif`; yalnız 2.0, geçmişi 25 Kasım'dan. Asıl depo özel
  kalır (geçmişinde gizlilik kuralına aykırı görüntüler var). Güncelleme yolu AGENTS.md'de, "Public kopya".
- **Faz 5 bitti (2026-12-10; sahibinin gece talimatıyla, indirmesiz):** alt
  haritalar (5a), poz grafiği ve döngü kapama (5b). Raporlar [FAZ5A.md](raporlar/FAZ5A.md),
  [FAZ5B.md](raporlar/FAZ5B.md), sunum `raporlar\FAZ5.pdf`; commit'li ve `main`'de (sahibinin isteği, 2026-12-10). Veri setlerinde ATE'nin ortancası EuRoC 45,6 → 23,9 cm;
  EuRoC dışında yanlış döngü yok; 31 Ekim'de çift duvar 16,5 → 12,1 cm; D'de döngü 5°'lik yön sınırında elendi,
  10°'de başa dönüş 1,87 → 0,60 m. Açık sorun: hızlı EuRoC uçuşlarında yol düzelirken harita kötüleşiyor. Kapı:
  471 testin 470'i, kapsam %98,00; kalan tek test yeniden başlama süresi (10,2 s; kabul edilen aşım). Sahibinin kararını bekleyenler: "Sahibine sorulacaklar".
- **Faz 4 bitti (2026-12-09; 4b ve 4c sahibinin talimatıyla gece, indirmesiz):** harita boş, dolu ve bilinmeyeni
  ayırıyor, sarı alanı işaretliyor, engel mesafesini ve güvenlik sorgusunu veriyor; raporlar
  [FAZ4B.md](raporlar/FAZ4B.md), [FAZ4C.md](raporlar/FAZ4C.md), sunum `raporlar\FAZ4BC.pdf`. Kapı: 433 testin
  432'si, kapsam %98,37; kalan tek test ortama bağlı yeniden başlama süresi (11,0 s > 10 s; sahibi kabul etti,
  2026-12-09). Sahibi göz denetimini yaptı ve bütün kararlarını
  verdi (2026-12-09/10; FAZ4C, "Sahibin kararları (Faz 4)"). 4b–4c'nin işi bu dalda, sahibinin isteğiyle
  commit'li (`94b0cd4`).
- **Faz 4a bitti (2026-12-09):** ToF'la ölçek ve tek parça TSDF haritası; rapor [FAZ4A.md](raporlar/FAZ4A.md), sunum
  `raporlar\FAZ4A.pdf`. Kapı: 428 testin 427'si, kapsam %98,44; kalan tek test ortama bağlı yeniden başlama süresi
  (10,4 s > 10 s; sahibi kabul etti, 2026-12-09). Göz denetimi yapıldı; kalan kararlar "Sahibin kararını
  bekleyenler"de. Faz 4a'nın işi bu dalda, sahibinin isteğiyle commit'li (`0738a94`).
- **Çalışma düzeni (2026-12-05'ten):** iş iki Claude hesabı arasında sırayla sürer; aynı anda tek oturum çalışır.
  Geçişler aşağıda, "Devir"; kurallar AGENTS.md'de, "Oturumlar ve hesaplar arası geçiş". Hafıza yalnız depoda.
- **Faz 3'te son durum:**
  - Pencere zinciri (`kasif.chain`, [ZINCIR](bilesenler/ZINCIR.md)) ve taban çizgisi (2026-12-07): TUM'un masa, oda ve ofis dizilerinde yolun konum hatası (ATE) ortancası 7,1 cm (yol ortancası 8,7 m), Nested'in ölçeği düzeltilince 4,8 cm, 1 m'de kayma %4,9; ETH3D'de 14,6 cm; EuRoC'un drone uçuşlarında 53,7 cm (yol ~72 m, ölçek 1,18). Tablo VERI_TESTI'de, "Zincir: sonuç".
  - Kalibrasyon 2026-12-03'te yeniden çekildi: odak 963,0 px, hata 0,18 px; dosya
    `kalibrasyon\mini3-01_1280x720.json`.
  - Çekim penceresi (`scripts\cekim.py`, [CEKIM](bilesenler/CEKIM.md)): gimbal düğmeleri, kayıt, tahta denetimi,
    canlı konum, ToF ve barometre, uçuş kipi.
  - Veri testi (`scripts\veri_testi.py`, [VERI_TESTI](bilesenler/VERI_TESTI.md)): diskte ETH3D'nin 8, TUM'un 14
    dizisi (paket 1'in TUM'u 2026-12-05'te tamamlandı; EuRoC sonra).
  - Dış mekân denemeleri (2026-12-04, C ve D): tahta iyi bir ölçü aleti; ToF tahtayla ~2 cm içinde; Nested'e
    kalibrasyon verilmeli (yere dik bakışta odağı %42 yanlış), kalibrasyonla derinlik %14 kısa ama tutarlı; D'de
    drone başladığı yerin 2,5 cm yanına döndü. Ayrıntı: Faz 3, madde 2, 3, 6, 10.
- **Faz 6A bitti (2026-12-12; sahibinin talimatlarıyla, 11 Aralık gece ve 12 Aralık):** canlı hat, emniyet bekçisi,
  pilot öğütleri, sade arayüz, sözleşme 3 (imzalı satır ve video), fark taraması, hız ve yatay denetimleri, uçuş planı;
  TensorRT denendi (öneri: PyTorch kalsın); bulunup düzeltilenler: OpenBLAS, Nested'in ışın kolu, poz grafiğinin seyrek
  çözümü, bekçinin harita sorgusu, yollanamayan dur komutu. Rapor [FAZ6A.md](raporlar/FAZ6A.md), değerlendirme
  [25010_DEGERLENDIRME.md](raporlar/25010_DEGERLENDIRME.md), sunum `raporlar\FAZ6A.pdf`. Kapı: 551 testin hepsi geçti, kapsam %97,33 (data/araclar/faz6_20261211/kapi2.log). Uzun
  oynatma: 0 çökme (31 Ekim × 10 tur: 118 dk kayıt, 1010 anahtar kare, 312 döngü; bellek anahtar kare başına ~10 MB, en çok 10,4 GB; en uzun döngü adımı 10,5 s). Kapandı (sahibinin onayı, 2026-12-13): commit'lendi, `main`'e birleştirildi ve
  GitHub'a gönderildi.
- **Sıradaki (2026-12-13):** köprü 3.0.0'ın kurulumu (sahibi telefonu bağlayınca); 31 Ekim'in göz denetimi ve eğim
  çapası; pusula çapasının bütün kayıtlarda sınanması; ICP'nin silinmesi; 6B (test uçuşları,
  [UCUS_PLANI](UCUS_PLANI.md)) ve Faz 7 (otonom tarama, önce simülasyonda). Ayrıntı: "Sahibin kararları
  (2026-12-13)".
- **Faz 7 (2026-12-14 gece; sahibinin talimatı: "kaldığın yerden devam et"):** 7a (simülasyon), 7b (otopilot, 360
  kipinde bir durakta tarama), 7c (planlayıcı; 360 ve curious kipleriyle keşif) ilk sürümleri ve 7d'nin analiz aracı
  hazır; ayrıntı aşağıda, "Gece çalışması (2026-12-14)". 2026-12-17'de sahibinin onayıyla `main`'e birleştirildi,
  asıl depoya (GitHub, özel) ve süzgeçle public kopyaya (`Runomm/Kasif`, `6cc28c8..128177c`) gönderildi.
- **Sahibin kararını bekleyenler:** aşağıda, aynı adlı bölümde; bu gecenin soruları "Gece çalışması (2026-12-14)"de.
- **1.0 yalnız arşiv:** 2.0 hiçbir şeyi 1.0'dan okumaz; 1.0 yalnız eski hatalardan ders çıkarmak için duruyor.

## Git

- **Asıl klasör:** `C:\Projects\DroneHaritalama`, `main` dalında. Her oturumun işi kendi dalında commit'lenir ve
  sahibinin onayıyla `main`'e birleştirilir: `main` her zaman son hâldir, yeni oturum oradan başlar. GitHub'a gönderim
  ayrıca onaylanır. Eski commit'lerin hikâyesi [GECMIS.md](GECMIS.md)'de, kesin kimlikler `git log`'da.
- **Etkin çalışma kopyası:** "Devir" tablosunun son satırında yazar. `.claude\worktrees\sleepy-newton-1d052f`
  klasörünün adı Faz 0'dan kalma ama kendisi eski değil: 2026-12-05'ten beri ikinci hesabın etkin çalışma kopyası
  (dal `claude/kasif-project-continuation-feb56e`); uygulama oturumu orada açtı. O dal 2026-12-18 akşamı `66e18e7`'de
  kaldı; iş ondan `claude/droneharitalama-devam-cbdb18`'e geçti, o da aynı gece `main`'e birleşti (ileri sarma).
- **`claude/ucus-tarama`** (`.claude\worktrees\ucus-tarama`, `08548e3`, 2026-12-18 10:27; devir notunda yoktu):
  `main`'den ayrılmış tek commit, eski pencereye "Tarama (yerinde 360)" düğmesi. Aynı iş yeni pencerede var
  (`Pilot.scan`); alınacak bir şey kalmadı. Silinmesi sahibinin kararı.
- **Eski, tarih için kalanlar** (sahibinin kararı, 2026-12-05; silinmez, içlerinde çalışılmaz; hepsi `main`'in
  geçmişinde var):
  - Faz 0'ın geçmişi: dal `claude/sleepy-newton-1d052f` (`6a87c9e`);
  - 1.0 döneminin 24 yerel dalı (`feat/*`, `fix/*`) ve GitHub'daki `claude/desktop-hud-motor-camera`.
- **Public kopya:** `github.com/Runomm/Kasif`, asıl depodan süzülerek (AGENTS.md, "Public kopya"). Asıl deponun
  dallarını oraya doğrudan gönderme.
- **Git dışı:** `2.0\.venv`, `2.0\models`, `2.0\data`, `2.0\kurulum.log`, `2.0\kasif.local.toml`.
- **İstasyon asıl klasörden açılır** (yeni istasyon 2026-12-18 gece `main`'e birleşti):
  `cd C:\Projects\DroneHaritalama\2.0; .venv\Scripts\python scripts\istasyon.py`.
  **`sleepy-newton-1d052f`'ten gerçek köprüye bağlanılamaz:** oradaki `kasif.local.toml`'da köprü anahtarı yok
  (2026-12-18'de bulundu); simde sorun değil.

## Devir (oturumlar ve hesaplar arası geçiş)

Sahibinin kararı (2026-12-05): kullanım sınırı yüzünden iş iki Claude hesabı arasında sırayla sürer. Aynı anda tek
oturum çalışır; her geçişte giden oturum işini commit'leyip `main`'e birleştirir, gelen oturum `main`'den başlar.
Adımlar AGENTS.md'de, "Oturumlar ve hesaplar arası geçiş". Her geçiş bu tabloya bir satır ekler.

| Tarih | Giden oturum (hesap) | Gelen oturum (hesap) | Geçişte `main` | Not |
|---|---|---|---|---|
| 2026-12-05 | `peaceful-ptolemy-c9a182`, dal `claude/droneharitalama-devam-cbdb18` (ilk hesap) | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | `c3e8677` | "Sıradaki işler" 1'den başlar. Uygulama bu oturumu Faz 0'ın eski çalışma kopyasının klasöründe açtı (yukarıda, "Git") |
| 2026-12-05 gece | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap; kullanım sınırı) | Sıradaki oturum | `main` hâlâ `c3e8677`; iş dalda (1. ve 2. iş, 3. işin kodu commit'li). `main`'e birleştirme sahibinin onayıyla | 3. iş: `DARK_MEAN`'i karartma özetinden seç ("Sıradaki işler" 3), sonra 5. işin planı (sahibine sorulmadı) |
| 2026-12-06 | Aynı oturum (`sleepy-newton-1d052f`) öbür hesapla sürdü | — | `main` hâlâ `c3e8677`; dalda 3. iş bitti | `main`'e birleştirme sahibinin onayını bekliyor; sonra "Sıradaki işler" 4 |
| 2026-12-07 | Aynı oturum (`sleepy-newton-1d052f`); 2026-12-06 20:38'de kullanım sınırında durdu, 03:00'te sürdü | — | `main` hâlâ `c3e8677`; Faz 3'ün işleri dalda (dalın son commit'i (git log)) | Sahibinin Faz 3 kararları (kapanış, ertelenenler, `main`), sonra Faz 4a |
| 2026-12-07 öğle | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 3 kapandı | Bir önceki model (ilk hesap; son oturumu `peaceful-ptolemy-c9a182`, dal `claude/droneharitalama-devam-cbdb18`) | `main` hâlâ `c3e8677`; Faz 3'ün bütün işi bu dalda | Sahibinin kararı: `main`'e birleştirmeyi ve GitHub'a gönderimi o yapar; kendi eski hafızasıyla bu dalın işi arasında köprü kurar. Sonra "Sıradaki işler" 10 (Faz 4a) |
| 2026-12-09 | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 4a bitti | Sıradaki oturum | `main` hâlâ `c3e8677`; Faz 3 ve Faz 4a'nın işi bu dalda, commit'li (Faz 4a sahibinin isteğiyle, 2026-12-09) | Sahibinin Faz 4a kararları, göz denetimi, kapının yeniden başlama testi (makine dinlenikken), sonra Faz 4b ("Sıradaki işler" 12) |
| 2026-12-09 sabah | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 4 bitti | Sıradaki oturum | `main` hâlâ `c3e8677`; Faz 3, 4a (`0738a94`) ve 4b–4c (dalın son commit'i: git log) bu dalda, sahibinin isteğiyle commit'li | Sahibinin bütün Faz 4 kararları (birlikte), `main`'e birleştirme (bir önceki model), sonra Faz 5 ("Sıradaki işler" 13) |
| 2026-12-09 akşam | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 4'ün kararları verildi | Sıradaki oturum (ilk hesap: `main`'e birleştirme) | `main` hâlâ `c3e8677`; Faz 3, 4a, 4b–4c ve Faz 4'ün kararları bu dalda, commit'li (dalın son commit'i: git log) | `main`'e birleştirme (ilk hesabın modeli), sonra Faz 5 ("Sıradaki işler" 13) |
| 2026-12-10 sabah | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 5 bitti | Sıradaki oturum | `main` hâlâ `c3e8677`; dalın son commit'i `311918a`; köprü karesinin kalıcı hâli, Faz 4'ün kapanışı ve Faz 5'in bütün işi bu dalda, sahibinin isteğiyle commit'li (dalın son commit'i: git log) | Sahibinin kararları ("Sahibine sorulacaklar"), göz denetimi; sonra Faz 6 |
| 2026-12-10 öğleden sonra | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap); Faz 5'in kararları bekliyor | Sıradaki oturum | `main` = dalın son commit'i; sahibinin onayıyla birleştirildi, asıl depoya ve public kopyaya (`Runomm/Kasif`) gönderildi | Sahibinin kararları ("Sahibine sorulacaklar"), göz denetimi; sonra Faz 6 |
| 2026-12-11 gece | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | Aynı oturum: Faz 6 başladı (sahibinin gece talimatı) | `main` = `785ba71` (asıl depo ve GitHub); Faz 6'nın işi commit'lenmemiş, çalışma kopyasında | "Faz 6 işleri"nde ilk açık madde |
| 2026-12-12 akşam | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (Opus 5.5; ikinci hesap); Faz 6A bitti | Sıradaki oturum | `main` = `origin/main` = `785ba71`; Faz 6'nın bütün işi çalışma kopyasında, commit'lenmedi | Sahibinin kararları ("Sahibine sorulacaklar (Faz 6; topluca)"); sonra commit ve birleştirme, köprü 3.0.0'ın kurulumu, 6B |
| 2026-12-14 gece | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (Opus 5.5) | Aynı oturum sürüyor (sahibi uyurken; kullanım sınırı dolarsa yenilenince sürer) | `main` = `origin/main` = `8af27cb`; 2026-12-13'ten beri bütün iş çalışma kopyasında, commit'lenmedi | "Sıradaki işler" 7: Faz 7c (planlayıcı) |
| 2026-12-14 sabah | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (Opus 5.5) | Sıradaki oturum (ya da sahibi uyanınca aynı oturum) | `main` = `origin/main` = `8af27cb`; 2026-12-13'ten beri bütün iş çalışma kopyasında, commit'lenmedi | Sahibinin 12 sorusu ("Gece çalışması (2026-12-14)"), sonra commit (onayla); "Sıradaki işler" 7 |
| 2026-12-15 | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (Opus 5.5) | Sıradaki oturum (ya da sahibi yanıtlayınca aynı oturum) | `main` = `origin/main` = `8af27cb`; dalda 13 Aralık kararları, Faz 7a–7d, sahibinin 2026-12-14 kararlarının ve (11)'in (ölçek taşıma) uygulaması commit'li (dalın son commit'i: git log) | Pazartesi (2026-12-21) sunumu; sahibinin (12b) seçeneği kararı ("Sahibin kararları (2026-12-15)"); bu gece kuyruğun kalanı (`data\araclar\simulasyon\yeniden_kosu_gece.sh`, akış `yeniden_kosu\sira.log`), bitince sonuçların incelemesi (`tasima_karsilastir.py`, `tasima_veri_karsilastir.py`); keşfin iki sorunu (Sıradaki işler 6a) |
| 2026-12-16 akşam | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap; kullanım sınırı) | Sıradaki oturum | `main` hâlâ `8af27cb`; görselleştirme (`kasif.sim.visual`, `--gorsel`, `--ciz KOŞU`) ve istasyonun hızlı `cells`'i bu dalda commit'li; hızlı kapı bu commit için çalıştırılmadı (ruff, mypy, test_sim_visual, test_station'ın yeni testi geçti). Yeni çizimle kareler: `data/simulasyon/kosular/20261216_171357/gorsel` (113 kare; ilk sürüm 22 kayıp kareye yol açtı, nedeni SIMULASYON.md'de) | 6d sürüyor: (1) doğrulama taramasının sonucu `data/araclar/simulasyon/gorsel_tarama3.log` (kayıp kare 0 olmalı; `kayit/meta.json` içinde `cost_ms`); (2) hızlı kapı; (3) iki odada keşif `--kesif 600 --kip curious --ideal --sahne iki_oda --gorsel` (sahibinin 10 dk'lık testi de bu); (4) veri setleri: zincir ve harita anlık görüntüleri (`datasets.chains`'e kayıt), son harita; Gaussian splatting için sahibinden indirme onayı: gsplat 1.5.3 (PyPI, py3-none-any, 6,5 MB) + ninja 0,3 + jaxtyping 0,06 + wadler-lindig 0,02 + rich 0,3 + markdown-it-py 0,1 + mdurl 0,01 MB (~7,3 MB), CUDA kodu ilk çalışmada derlenir (CUDA 12.4 + VS 2022); (5) bu gece `yeniden_kosu_gece.sh` |
| 2026-12-16 gece | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | Sıradaki oturum | `main` hâlâ `8af27cb`; görselleştirme ve Gaussian splatting dalda commit'li (dalın son commit'i: git log); hızlı kapı geçti (`kapi_gorsel3.log`). gsplat sanal ortamda, CUDA kodu derlenmiş (`.venv\Lib\site-packages\gsplat\csrc.pyd`) | Bu gece veri testleri A/B (`data\araclar\simulasyon\yeniden_kosu_gece.sh`, ilerleme `yeniden_kosu\sira.log`); bitince `tasima_veri_karsilastir.py` ile karşılaştırma ve sahibine soru 11'in gerçek veri sonucu. Sonra sunum (6b), videonun onayı (6d), 6g/6f/soru 9 pazartesiden sonra, perşembe tam kapı ve `main`'e birleştirme |
| 2026-12-17 sabah | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap; gece çalışması) | Sıradaki oturum | `main` hâlâ `8af27cb`; bütün iş dalda commit'li (dalın son commit'i: git log); tam kapı `a728edf` için geçti sayılır (673/674; kalan ortama bağlı yeniden başlama süresi) | Sahibinin kararları: "Sahibin kararını bekleyenler"in ilk maddesi (eğilme kuralı ve seçenekleri, taşıma gerçek uçuşta, soru 3). Sonra 6b (pazartesi sunumu), 6g/6f/soru 9 pazartesiden sonra, perşembe tam kapı ve `main`'e birleştirme (onayla) |
| 2026-12-17 öğleden sonra | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | Sıradaki oturum (ya da sahibi yanıtlayınca aynı oturum) | `main` hâlâ `8af27cb`; kararlar uygulandı ve dalda commit'li (dalın son commit'i: git log); tam kapı `84873cf` için 678/680 (kalanlar: ortama bağlı yeniden başlama süresi; sim testinin düzeltmesi tek başına geçti) | Sahibinin seçimi: inceleme yolu (yerel `/code-review` ya da süzülmüş kopyada ultrareview; "Gündüz çalışması (2026-12-17)"), sonra `main`'e birleştirme ve gönderim (onayla), pazartesi sunumu |
| 2026-12-17 gece | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | Sıradaki oturum (aynı dalda devam) | `main` = `origin/main` = `54c6a08`; dal ondan ileride, her şey dalda commit'li (son commit: git log). Simülasyonlu istasyon yarıda: panel testleri eski yapıda, kapı geçmez | "Şimdi sıradaki" 1'in "Sıradaki adım"ı: panel testleri, uçtan uca deneme, sonra 3B pencere, yeni odalar, belgeler, tam kapı |
| 2026-12-17 akşam | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (ikinci hesap) | Sıradaki oturum (`main`'in son hâlinden) | `main` = `origin/main` = dalın son commit'i (ileri sarma; sahibinin onayıyla birleştirildi ve gönderildi). Yerel inceleme ve altı düzeltme dahil; tam kapı 688/689 (kalan ortama bağlı yeniden başlama süresi) | Public kopyanın güncellenmesi (sahibinin onayıyla), pazartesi (2026-12-21) sunumu, sonra 6f/6g/soru 9 (sahte engeller), Faz 7'nin kalanı ve raporu |
| 2026-12-18 akşam | `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (Claude Opus 5.5, ikinci hesap; kullanım sınırı, salıya dek yenilenmiyor) | Sıradaki oturum (başka hesap ya da model; ilk mesajı aşağıda) | `main` = `origin/main` = `54c6a08`; dal ondan ileride (simülasyonlu istasyon, klavye, köprü 3.0.1, haritalama düğmesi, devir notu), hepsi commit'li; `main`'e birleştirilmedi: tam kapı bu dalın son hâli için çalıştırılmadı (hızlı kapı geçti: 723 test, kapsam %91,76) | "Şimdi sıradaki (2026-12-18 akşam)" 1: gerçek uçuşa hazırlık (tam kapı → onayla `main`'e birleştirme ve gönderim → masa testi → uçuş planı). Sonra 2 (haritanın güncellenmesi), 3 (sentetik sahnelerden kurtulma), 4 (ICL gibi gerçekçi sahneler), 5 (belgeler) |
| 2026-12-18 gece | Önceki satırın oturumu | `peaceful-ptolemy-c9a182`, dal `claude/droneharitalama-devam-cbdb18` (Claude Opus 5.5, ilk hesap; 17:15'te devraldı) | `main` = dalın son commit'i (ileri sarma, sahibinin onayıyla); `origin/main` = `54c6a08`. Devralınan dal (`66e18e7`) ileri sarılarak alındı, üstüne bu oturumun commit'leri | Sahibinin gönderim onayı, sonra masa testi ve uçuş ([UCUS_PLANI](UCUS_PLANI.md)); ardından "Şimdi sıradaki" 2 |
| 2026-12-19 gece | Aynı oturum (`peaceful-ptolemy-c9a182`; sahibi uyurken) | — | `main` = `9587e31`, `origin/main` = `54c6a08`; gecenin işi dalda commit'li (son commit: git log) | Sabah soruları, birleştirme, köprü 3.0.2, ikinci uçuş, pazartesi sunumu |
| 2026-12-19 öğleden sonra | Aynı oturum (`peaceful-ptolemy-c9a182`) | — | `main` = `origin/main` = `96d5c69`; sonrası (gerçekçi odalar, belgeler) dalda commit'li | "Sahibin kararını bekleyenler" 4, 6, 8; ikinci uçuş; pazartesi sunumu |
| 2026-12-19 akşam | Aynı oturum (`peaceful-ptolemy-c9a182`) | — | `main` = `origin/main` = `a8a9ef6`; akşamın işi dalda commit'li (son commit: git log) | Birleştirme onayı; ikinci uçuş; pazartesi sunumu |
| 2026-12-20 gece | Aynı oturum (`peaceful-ptolemy-c9a182`; sahibi uyurken) | — | `main` = `origin/main` = `a8a9ef6`; iki akşamın işi dalda commit'li (son commit: git log) | "Gece çalışması (2026-12-20)"in sabah soruları; köprü 3.0.3; üçüncü uçuş; pazartesi sunumu |
| 2026-12-20 akşamüstü | Aynı oturum (`peaceful-ptolemy-c9a182`) | — | `main` = `origin/main` = `a8a9ef6`; iki akşamın ve bugünün işi dalda commit'li (son commit: git log) | Birleştirme onayı; köprü 3.0.3'ün kurulumu; üçüncü uçuş (UCUS_PLANI); dışarıda harita kayması; pazartesi sunumu |
| 2026-12-20 akşam | Aynı oturum (`peaceful-ptolemy-c9a182`) | — | `main` = `origin/main` = `a8a9ef6`; her şey dalda commit'li; köprü 3.0.3 telefonda; iki yeni uçuş kaydı | İki uçuşun incelenmesi ("Akşam çalışması (2026-12-20)"); birleştirme onayı; pazartesi sunumu |
| 2026-12-22 gece | Aynı oturum (`peaceful-ptolemy-c9a182`; sahibi uyurken) | — | `main` = `origin/main` = `a8a9ef6`; her şey dalda commit'li (son commit: git log) | Sahibinin onayları ("Gece çalışması (2026-12-22)", sabah soruları); masanın üstünden ilk gerçek geçiş |
| 2026-12-23 akşamüstü | Aynı oturum (`peaceful-ptolemy-c9a182`; model Claude Opus 5.6) | — | `main` = `origin/main` = `225b727`; bugünün işi dalda commit'li (son commit: git log) | Birleştirme ve gönderim onayı; dördüncü uçuş ([UCUS_PLANI](UCUS_PLANI.md)): otomatik kalkış ve iniş, masa geçişi, ikinci geçit |

### Kullanılmış devir istemi (2026-12-18 akşam; kayıt için)

Kullanıldı (2026-12-18 17:10). **3c'deki "telefon USB'de, istasyonda USB ile bağlan" adımı yanlıştı:** kumanda takılıyken
USB boş değildir; doğrusu [UCUS_PLANI](UCUS_PLANI.md)'nda.

```text
Kâşif projesinde (C:\Projects\DroneHaritalama) önceki oturumdan (Claude Opus 5.5, 2026-12-18 akşam) devir alıyorsun.

1. Önce kök AGENTS.md'yi, sonra 2.0/docs/DURUM.md'nin şu bölümlerini oku:
   - "Özet"in ilk maddesi;
   - "Devir" tablosunun son satırı;
   - "Sıradaki işler"in başındaki "Şimdi sıradaki (2026-12-18 akşam)";
   - "Sahibin kararları (2026-12-18)";
   - "Gündüz çalışması (2026-12-18)".
   Kurallar AGENTS.md'de:
   - Türkçe yaz; sahibinin söylediklerini tartış, katılmadığın yeri gerekçesiyle söyle.
   - Commit yalnız sahibinin isteğiyle; dalda konu konu commit için sürekli onayı var. `main`'e birleştirme ve her
     gönderim (push) için yeni onay iste.
   - İndirme yalnız onayla: dosyayı, kaynağı ve boyutu söyleyerek sor.
   - Gizlilik ve anahtar kuralları: oda görüntüsü depoya girmez; DJI ve köprü anahtarları yazdırılmaz, commit'lenmez.
   - Gerçek uçuşu sen başlatmazsın; otopilotu sahibi başlatır.
2. İş `claude/kasif-project-continuation-feb56e` dalında. Çalışma kopyası:
   C:\Projects\DroneHaritalama\.claude\worktrees\sleepy-newton-1d052f
   - Dal `main`'den ileride, hepsi commit'li, `main`'e birleştirilmedi.
   - Sanal ortam, model ağırlıkları ve veriler asıl klasörde (C:\Projects\DroneHaritalama\2.0\.venv, models, data).
     Komutları çalışma kopyasının 2.0 klasöründe şu yorumlayıcıyla çalıştır:
     C:\Projects\DroneHaritalama\2.0\.venv\Scripts\python
   - Yeni bir çalışma kopyası açtıysan önce bu dalı al (AGENTS.md, "Başlarken" ve "Çalışma kopyaları").
3. Sahibinin önceliği: bir an önce gerçek uçuş testi. Sırayla:
   a) Tam kalite kapısı: scripts\kalite.py, ekran kartı boşken. Kalan hataları düzelt; ortama bağlı yeniden başlama
      süresi testi bilinen istisna.
   b) Sahibine sor: dal `main`'e birleşsin mi, GitHub'a gönderilsin mi? İkisi ayrı onay.
   c) Masa testi, sahibiyle: drone ve kumanda açık, POCO telefon USB'de, köprü 3.0.1 kurulu.
      - İstasyonda "USB" ile bağlan (adb forward kendiliğinden kurulur).
      - Görüntü, telemetri, R/F ile gimbal, klavyenin sanal çubuğu (drone yerdeyken pervanesiz ya da hiç kaldırmadan,
        sahibinin kararıyla) ve "Haritalamaya başla" düğmesini dene.
      - Yardımcı betik: 2.0\data\araclar\hali_yolu_20261217\masa_testi.py
   d) Uçuş planını sahibiyle netleştir (2.0/docs/UCUS_PLANI.md): hangi işlevler gerekli, nerede uçulacak.
4. Sonra DURUM'daki sırayla:
   - haritanın güncellenmesi: uzaktan dolu çizilen yer yakından boş görülünce silinmeli (ICL'deki kanepenin arkası);
   - sentetik sahnelerin (kutu, iki oda, ev, büyük oda) kaldırılması;
   - ICL gibi gerçekçi sahnelerin bulunması ya da üretilmesi;
   - belgelerin güncellenmesi;
   - yarı otonom elle uçuş.
5. Her adımda DURUM.md'yi güncelle. Bitirirken AGENTS.md'deki "Bitirirken" adımlarını uygula ve "Devir" tablosuna satır
   ekle. Her yanıtın sonunda sahibinin açık işlerini kısaca hatırlat (DURUM, "Sahibin açık işleri").
```

## Sıradaki işler (sırayla)

Her oturum buradan devam eder: biten işin yanına [x] ve tarih, yarım kalanın yanına nerede kaldığı yazılır.

**Şimdi sıradaki (2026-12-19; Claude Opus 5.5):**

1. [x] **Birleştirme, gönderim, köprü 3.0.2** (Claude, 2026-12-19; sahibinin onayıyla). Kalan kararlar: "Sahibin kararını
   bekleyenler"in ilk maddesi.
2. [x] **İkinci gerçek uçuş** (sahibi, 2026-12-19 21:31–22:19, dört kayıt): yön, ölçek ve akıcılık düzeltmeleri tuttu
   ([UCUS_20261219](raporlar/UCUS_20261219.md)). Sıradaki: köprü 3.0.3'ün kurulumu ve **üçüncü uçuş** ([UCUS_PLANI](UCUS_PLANI.md)).
3. [x] **Pazartesi (2026-12-21) sunumu** ([PROJE.html](sunum/PROJE.html)); geçti.
3a. [x] **Üçüncü uçuş günü** (sahibi, 2026-12-20, iki kayıt) ve incelemesi (Claude, 2026-12-22;
   [UCUS_20261220](raporlar/UCUS_20261220.md)).
3b. [ ] **Dördüncü uçuş** (sahibi; [UCUS_PLANI](UCUS_PLANI.md), "Dördüncü uçuş"): 2026-12-23'ün işinin ilk gerçek denemesi
   ("Gündüz çalışması (2026-12-23)"): kendisi kalkar ve iner, ortadan uçar, masanın üstünden ve ikinci geçitten geçer.
   Önce birleştirme onayı.
4. [x] **Görsel odometri** (sahibinin sorusu, 2026-12-19; Claude, 2026-12-20): yeni uçuşta yeniden ölçüldü, **eklenmedi**.
   Hata VO 16,5 cm (%46'sında izi kayboluyor), düzeltilmiş DJI hızı 12,6 cm ([ISTASYON](bilesenler/ISTASYON.md), "Görsel odometri").
5. [x] **Keşfin eve dönüşü** (Claude, 2026-12-20): gerçek uçuşta iki kez görüldü ("bitti" 790 ve 518 s kala). Başlangıca en
   yakın güvenli yer yetiyor; duvar ya da masa dibinde kalan drone oradan çıkabiliyor ([PLANLAYICI](bilesenler/PLANLAYICI.md)).
6. Sonra aşağıdaki listenin kalanı: 6 (zincir), 7–9.

**Önceki sıra (2026-12-18 akşam)** (devir, Claude Opus 5.5). Sahibinin kararları: "Sahibin kararları
(2026-12-18)". Öncelik gerçek uçuş testi: sahibi bir an önce uçmak istiyor.

1. [~] **Gerçek uçuşa hazırlık** ("bir an önce gerekli işlevleri gerçekleştir ki gerçek uçuş testini yapabileyim"):
   - [x] **Tam kalite kapısı** (Claude, 2026-12-18 gece): devralınan hâl 745/746, uçuş hazırlığıyla 766/767 (kapsam
     %95,70). İkisinde de kalan tek test bilinen istisna: yeniden başlama süresi. Günlük
     `data\araclar\ucus_hazirlik_20261218\kapi_son.log`. `kapi_paralel.py` (aynı klasörde) bütün testleri paralel
     parçalarda koşturur: 23 dk yerine 7 dk.
   - [x] **Uçuşu etkileyen hatalar** (Claude, 2026-12-18 gece): "Akşam çalışması (2026-12-18)".
   - [x] **`main`'e birleştirme** (Claude, 2026-12-18 gece; sahibinin onayı: "evet, birleştir"): ileri sarma.
   - [x] **GitHub'a gönderim** (Claude, 2026-12-19; sahibinin onayı: "evet, birleştir ve github'a gönder"): `96d5c69`.
   - [x] **İlk gerçek otonom uçuş** (sahibi, 2026-12-18 22:05; masa testi atlandı, sahibinin acelesi vardı).
   - [~] **Masa testi** (uçuş yerini büyük ölçüde tuttu: bağlantı, görüntü, gimbal, sanal çubuk, çubukla devralma çalıştı;
     klavye denenmedi) ([UCUS_PLANI](UCUS_PLANI.md), 1. basamak): telefon kumandada,
     dizüstü telefonun hotspot'unda, istasyonda "Wi-Fi".
   - [ ] **Uçuş planı** ([UCUS_PLANI](UCUS_PLANI.md); 2026-12-18'de yeniden yazıldı, öneri): önce açık alan (komutlar ve
     emniyet), sonra oda (haritalama). Yeri ve hangi işlevlerin gerektiğini sahibine sor.
     - "Gerekli işlevler" belirsiz; dalda hazır olanlar:
       - Wi-Fi bağlantısı (USB yalnız kumandasız deneme için);
       - klavyeyle uçuş (Mod 2) ve Boşluk'la DUR;
       - haritalama düğmesi;
       - Tarama ve Keşif (360/curious);
       - 3B harita, emniyet bekçisi, kayıt.
     - Gerçek drone'la sınanmamış olanlar:
       - klavye, düğme ve 3B pencere;
       - simde bulunan zincir kopmaları (düz duvar bakışları; madde 6).
     - Dış mekânda ToF'un menzili ~8 m; gökyüzü Nested'e derinlik vermez.
2. [x] **Haritanın güncellenmesi** (Claude, 2026-12-19; [DOLULUK](bilesenler/DOLULUK.md); payın değeri sahibinin onayında)
   (sahibinin kararı): uzaktan arkası dolu çizilen cisim (ICL'deki kanepe) yakından
   yeniden tarandığında boş görülen küpler silinmeli. Bu, soru 9'daki ışın boyunca boşluk oyma.
   - **Neden, koddan** (Claude, 2026-12-18 gece; ölçülmedi). Boş gözlem dolu küpü iki ayrı yerde silemiyor:
     - **Alt haritalar arasında:** `Atlas.state` parçaların en büyüğünü alıyor (biri dolu derse dolu; temkinli kural,
       Faz 5a), `Atlas.obstacles` dolu küpleri birleştiriyor. Yeni parçanın "boş"u eskisinin "dolu"sunu hiç silmez.
     - **Parçanın içinde:** küp, oylarının ortalaması 0,99'un altındaysa dolu sayılıyor (`mapping.FREE_TSDF`): 10
       oydan biri "dolu" derse küp dolu kalır; silmek için ~100 boş oy gerekir. 6f'nin "doluluk eşiği" bu.
     - Dikkat: iki kural da bilerek temkinli (yanlış boş drone'u çarptırır). Düzeltme iki hatayı birlikte ölçmeli:
       sahte engel ve yanlış boş (`mapping.compare_space`).
   - Başlangıç: [HARITA](bilesenler/HARITA.md), [ALT_HARITA](bilesenler/ALT_HARITA.md); simde ICL'de kanepeye uzaktan,
     sonra yakından bakan bir koşu.
   - Ölçü: karnedeki "sahte engel %" (`kasif.sim.run.Scorecard`) ve `--ciz3b`.
3. [x] **Sentetik sahnelerden kurtul** (Claude, 2026-12-19; sahibinin kararı: "şuanki oluşturduğumuz haritalardan kurtul
   hiçbir işe yaramıyorlar"): kutu oda, iki oda, doğal dokulu ev ve eşyalı büyük oda istasyonun listesinden ve
   `scripts\simulasyon.py`'den çıktı; `kasif.sim.homes`, `kasif.sim.textures` ve testleri silindi. Eski sonuçlar
   [OTOPILOT](bilesenler/OTOPILOT.md)'ta "yapay" diye işaretli.
   - Kutu oda yalnız testlerin düzeneği (`tests\conftest.py`); kalıp kalmayacağı sahibinin kararında.
4. [x] **ICL gibi gerçekçi sahneler bul ya da üret** (Claude, 2026-12-19; sahibinin kararı: "sorun büyük oranda veride"):
   Replica dairesinin iki yerleşimi ve gerçek bir yerin taraması olan şato salonu ([SIMULASYON](bilesenler/SIMULASYON.md),
   "Odalar"). Nested'in tek karede gördüğü uzaklık / gerçek (ortanca): kutu 0,54, iki oda 0,70, ICL 0,87, Replica 0,82 ve
   0,88, şato 0,92 (`data\araclar\oda_hiz_20261219\gercekcilik.py`).
   - [x] **Replica dairesi** eklendi (Claude, 2026-12-19; [SIMULASYON](bilesenler/SIMULASYON.md), "Odalar"): gerçek bir dairenin
     kopyası, 7,7 MB, CC BY 4.0; istasyonun oda listesinde ve `--sahne replica`. Başka yerleşimler aynı kaynaktan.
   - Adaylar; her indirme onayla (dosya, kaynak, boyut):
     - ICL-NUIM'in ofis modeli (aynı veri seti; `kasif.sim.icl` okur);
     - Replica (Meta; gerçek odaların taranmış ağları, dokulu);
     - Habitat-Matterport 3D (anlaşma ister);
     - 3D-FRONT/3D-FUTURE (eşyalı evler);
     - SceneNet RGB-D.
   - Gerçekçilik ölçüsü: tek karede Nested'in derinliği / gerçek oranı. ICL'de ortanca 0,90, en küçük 0,65; iki
     odada 0,63 / 0,33. Araç `data\araclar\arka_duvar_20261218\duvar_isik.py`.
5. [x] **Belgeler** (simülasyonlu istasyon işinin kalanı; Claude, 2026-12-18 gece): ARAYUZ, SIMULASYON, ISTASYON,
   EMNIYET, UYARI, OTOPILOT, KOPRU, KAYNAK, SOZLUK, UCUS_PLANI, `scripts\istasyon.py`; yeni
   [ELLE_UCUS](bilesenler/ELLE_UCUS.md). `--ciz3b`'nin ortak çizicisi SIMULASYON'da. Sentetik odalar kaldırılınca (3)
   SIM_ISTASYONU ve SIMULASYON'un "Odalar"ı yeniden yazılır.
6. [ ] **Zincir kopmaları ve sahte engeller** (6f, soru 9, 6g):
   - Zincir kuralı şimdilik değişmeyecek (sahibinin kararı).
   - Önce 2 ve 4; sonra gerçekçi sahnelerde yeniden ölçülecek.
   - Bulgu ve öneriler (a–d) "Gündüz çalışması (2026-12-18)"de.
7. [ ] **Yarı otonom elle uçuş** (2026-12-17 isteği; aşağıdaki eski listede 2).
8. [ ] **Eksik inceleme** (simülasyon, görselleştirme, Gaussian splatting, testler) ve **DURUM'un temizliği** (yapılan
   maddeler silinmez, "[x] (kim, tarih)" diye işaretlenir).
9. [ ] **Faz 7'nin kalanı:** iki kipin gerçekçi sahnelerde karşılaştırması, hızın etkisi; rapor, PDF, kapı.

**Şimdi sıradaki (2026-12-17 akşam; sahibinin istekleri, "Sahibin kararları (2026-12-17 akşam)"; hedef: pazartesiden
önce simülasyonda eğitim ve ilk gerçek uçuş):**
1. [~] **Simülasyonlu istasyon** (sahibinin onayı: "evet başla"). Kalanlar yeni listede: belgeler (5), tam kapı ve
   birleştirme (1), sentetik odaların kaldırılması (3). 2026-12-18'de yapılanlar "Gündüz çalışması (2026-12-18)"de:
   - [x] testler ve uçtan uca deneme (Claude, 2026-12-18);
   - [x] 3B harita ve karne (Claude, 2026-12-18);
   - [x] iki yeni oda (Claude, 2026-12-18; sahibinin kararıyla kaldırılacak);
   - [x] haritalama düğmesi (Claude, 2026-12-18).
   İlk tanım: sim kipi (sol üstte; açılınca kapanmaz; uçuşta
   açılamaz), 5 test odası ve kalkış noktası seçimi, klavyeyle uçuş (simde ve gerçek uçuşta), otopilot düğmesi (tarama ve
   keşif), haritanın durumunu gösteren pencere. Köprüye USB'den bağlanma.
   **Yarıda kaldı** (Claude, 2026-12-17 gece; sahibi "durabileceğin en yakın noktada dur" dedi). Tasarım
   [SIM_ISTASYONU](SIM_ISTASYONU.md). Yapılanlar:
   - [x] oda kataloğu (`kasif.sim.rooms`: kutu, iki oda, ICL; plan, kalkış denetimi); sanal drone yerde başlar
     (`0a09ff4`);
   - [x] köprü 3.0.1 USB (`78a0b1f`);
   - [~] commit'li ama sınanmamış (dalın son commit'i):
     - `kasif.manual` (klavye);
     - `kasif.session` (Console, Session, Pilot; USB'de adb forward);
     - `kasif.sim.run.station_session`;
     - yeni `kasif.panel` (bağlantı satırı, sim kipi, oda seçimi, klavye, Tarama/Keşif düğmeleri).
   Sim testleri yeni kurulumla geçti (9/9); ruff ve mypy temiz.

   **Sıradaki adım:**
   1. `tests/unit/test_panel.py`'yi yeni yapıya göre yeniden yaz (Pilot artık `kasif.session`'da; Dashboard(console);
      `start` → `scan`/`explore`). `test_manual.py` ve `test_session.py`'yi yaz.
   2. Uçtan uca dene: `data\araclar\sim_istasyonu_20261217\sim_istasyon_dene.py`
      (çalışma kopyasının 2.0 yolu ve çıktı klasörü argüman). İlk deneme sahibinin isteğiyle durduruldu; sonucu yok.
   3. Kalanlar:
      - 3B harita penceresi (`kasif.view3d`) ve simde karne;
      - yeni iki oda (doğal dokulu ev, eşyalı büyük oda);
      - belgeler: ARAYUZ, SIMULASYON, yeni ELLE_UCUS;
      - tam kapı.
2. [ ] **Yarı otonom elle uçuş:** istasyon pilota nereye gideceğini söyler; pilot gider, bakışları (aşağı, ileri,
   yukarı, sağa sola dönüş) drone kendisi yapar; öğütler (yavaşla, yavaş dön, zincir koptu: son konuma dön).
3. [ ] **Sahte engeller** (6f doluluk eşiği, soru 9 ışın boyunca boşluk oyma, 6g gerçek veri) simülasyonla.
   **Sahibinin gözlemi ve ölçüm** (2026-12-18; araçlar ve görüntüler `data\araclar\arka_duvar_20261218\`):
   - Gözlem: iki odanın başlangıcında arkadaki duvar "insana bile çok yakın" görünüyor; istasyon "engel 0,42–0,50
     m'de" dedi.
   - Ölçüm: duvar gerçekte 2,0 m, en yakın duvar 1,5 m. Sahnenin geometrisi doğru.
   - Neden: arkaya bakışta kadrajı yalnız düz duvar dolduruyor (dikey görüş 41°: 2 m'de zemin ve tavan görünmez).
     Tek karede Nested güneye bakışta oranı 0,33 buluyor (2 m'yi 0,66 m sanıyor).
   - Sınanan iki olası neden bunu açıklamıyor:
     - Doku ölçeği: gerilmiş ortanca 0,63, dünyaya göre 0,60.
     - Basit ışık: ortanca 0,63 → 0,79, ama güney yine 0,35.
   - ICL'de aynı bakışlar bağlamlı (perde, pencere, köşe); ortanca 0,90, en küçük 0,65.
   - Yere bakışlarda (−35°) oran 0,74–0,96: zemin görünür. İstasyonun ToF'la düzeltilmiş haritasında anahtar
     karelerin ortancası 1,01. Engelleri yakına çizen, yalnız bağlamsız düz duvar bakışları (oran 0,44–0,45).
   - Gerçek uçuşta da aynısı olur (gerçek veride sahte engel %75). Bu yüzden 6f'nin düzeltmesi bu durumu kapsamalı:
     - bakışın ölçeği öteki bakışların haritasıyla çelişiyorsa engel çizilmez;
     - sonraki bakışlar boşluğu oyar (soru 9).
   - Simin gerçekçiliği ayrı bir iş: sahibinin kararı bekleniyor (yanıtta).
4. [ ] **Köprü:** [x] 3.0.0 POCO'ya kuruldu (Claude, 2026-12-17). [x] USB'den bağlanma (G1; sahibinin kararı): köprü
   3.0.1 derlendi (Kotlin testleri 13/13), kuruldu; USB'den el sıkışma geçti, drone kapalıyken 20 s'de 200 telemetri
   (Claude, 2026-12-17; [KOPRU](bilesenler/KOPRU.md)). [ ] Drone ve kumandayla görüntü, telemetri, gimbal komutu
   (sahibi drone'u açınca).
4a. [ ] **Eksik inceleme** (sahibinin isteği): simülasyon, görselleştirme, Gaussian splatting ve testler ayrıntılı.
4b. [ ] **DURUM'un temizliği:** yapılmış maddeler silinmez, "[x] (kim, tarih)" diye işaretlenir.
5. [ ] Sahibinin simülasyonda eğitimi; ilk gerçek otonom uçuş (yerinde 360 tarama; sahibinin kararı).
6. [ ] **Faz 7'nin kalanı:** iki kipin farklı sahnelerde karşılaştırması, doğal dokulu çok odalı sahne, hızın hataya
   etkisi; Faz 7'nin raporu, PDF sunumu ve kalite kapısı.

**Önceki liste (2026-12-13):**
1. [x] Sahibinin kararları (2026-12-13): çoğu verildi; açıklama istenenler ve kalanlar "Sahibin kararları
   (2026-12-13)"de.
2. [x] Commit, `main`'e birleştirme ve GitHub'a gönderim (sahibinin onayı, 2026-12-13).
3. Köprü 3.0.0'ın telefona kurulumu (asıl klasörde; sahibi telefonu bağlayınca) ve masada el sıkışma.
4. [x] 31 Ekim'in göz denetimi (2026-12-13; döngülüde yalnız yatak çift). Eğim çapası (14): karşılaştırma açıldı,
   sahibinin yanıtı bekleniyor.
5. Yön (pusula) çapası: bütün kayıtlarda ve birleşimlerde sınama; her durumda kötüleştiriyorsa kapalı kalır.
6. [x] ICP inceltmesi silindi (2026-12-13); yön sınırı 10° oldu; TensorRT paketleri kaldırıldı. Commit bekliyor.
6a. [x] **Zincir ilkesi** canlı motorda uygulandı (2026-12-13; "Sahibinin ikinci yanıtları"): parça köprüsü yok,
   zincir koparsa haritalama yeniden bağlanana kadar durur. Kayıt motoru değişmedi. Commit bekliyor.
7. Faz 7, otonom tarama ([OTONOMI_PLANI](OTONOMI_PLANI.md)): plan onaylandı (2026-12-13).
   - [x] 7a, simülasyon (2026-12-14): sanal köprü, sanal drone, sahne; canlı kipte kalibrasyon hello'dan.
   - [x] 7b, otopilotun 360 kipi, bir durakta tarama (2026-12-14): ideal algıyla ve Nested'le 25 bakış, zincir
     kopmadan ([OTOPILOT](bilesenler/OTOPILOT.md)).
   - 7c, planlayıcı ve keşif (2026-12-14 gece; [PLANLAYICI](bilesenler/PLANLAYICI.md)): 360 kipi ve curious kipi
     (FUEL'in katmanları) ilk sürümleri hazır; ideal algıyla iki odalı sahnede sınanıyor. Kalan: iki kipin
     karşılaştırması, doğal dokulu çok odalı sahne (Nested'le koşu için), istasyon penceresinden başlatma. **Şu an
     burada.**
   - 7d, Nested'le koşuların analizi (ilk bulgular: sahte yakın dolu küpler, pencereye bakan bakışlar, ToF'un 0,1 m'lik
     adımı, yordamsal odalarda Nested; "Gece çalışması (2026-12-14)"). Analiz aracı hazır (2026-12-14 sabah;
     `kasif.sim.analysis`, `scripts/simulasyon.py --analiz`): her anahtar karenin hatası koşullarıyla kaydediliyor.
     İlk sonuç: yukarı bakışta (+20°) Nested'in derinliği %27–37 kısa (soru 11); otopilotta düzelmeyen "dur"daki
     kilitlenme bulundu ve düzeltildi (soru 12).
   - **Sahibinin 2026-12-14 kararlarından doğan işler** ("Sahibin kararları (2026-12-14)"), sırayla:
     1. [x] Commit (onaylandı): dalda üç parça, `f0bffff` (13 Aralık kararları), `1da2e5b` (7a), `3094639` (7b–7d).
     2. [x] Soru 11'in doğrulaması ("Sahibin kararları (2026-12-14)", 11): kısalma yalnız bizim çizimimizde.
        Sıradaki: öneri yalnız simülasyonda açılan bir ayar olarak (sahibinin talimatı); sonra gerçek veride sınama.
     2a. Kapı (hızlı), soru 2 ve 8'den sonra: 599 test geçti, kapsam %94,76 (`data\araclar\simulasyon\kapi_karar.log`).
     3. Soru 2 [x] (30 s kuralı yalnız aynı parçada; karar 0012 güncellendi). Soru 8 [x] kod ve sınır testleri
        (yolda kıyı yalnız ±0,3 m bandında; `shore_band_m`); kalan: simülasyonda tavana yakın engelli sahne ve OPTI
        gibi inip çıkan drone. Soru 10 [x] kod ve birim testleri (ikinci tur: "eşya hep zeminin üstündedir"; ilk
        ölçüm zemin); kalan: simülasyonda iki senaryo.
     3a. [x] Soru 2'nin testleri (ikinci tur): her durum için birim testleri, kopma senaryosu, veri setlerinde eski ve
        yeni kod. Kalan: Nested'le simülasyonda kopma (simülasyon düzelince).
     3b. [x] Soru 11 onaylandı ve uygulandı (2026-12-15; "Sahibin kararları (2026-12-15)"): ölçek çapalardan
        taşınıyor, simülasyonda açık. [x] Gerçek veride sınama (2026-12-17 gecesi, A/B; "Gece günlüğü"): EuRoC'ta
        6/6 dizide iyileştiriyor, ToF'suz dizilerde karışık. [x] **Sahibinin kararı (2026-12-17):** gerçek uçuşta da
        açık; ilk bayrak için her önlem, yere aralıklı bakış. [x] Uygulama (`84873cf`; "Gündüz çalışması (2026-12-17)"):
        31 Ekim'de ToF ile derinliğin uyumu iki kat sıkı. [x] Bütün simülasyon testleri baştan (sahibinin isteği; 2026-12-17 gecesi,
        "Gece günlüğü"): bulunan ölçek kayması düzeltildi (6h).
     4. [ ] Soru 9: 6 m'den uzak ışınlar boyunca 4 m'ye kadar boşluk oyu; koşuların görselleştirmesi (kuş bakışı ve
        drone'un bakışı, duvar ve engellerle).
     5. [x] Soru 7 (ToF'un adımı; 2026-12-17 gecesi): gerçek drone'un 17 kaydında adım 0,1 m. [x] Soru 3 (gimbal
        ile kamera arasındaki eğim farkı): tahtayla ~2° (C ve D; montaj mı zeminin eğimi mi ayrılamadı); düz oda
        zemininde (31 Ekim, Nested) 1°'den büyük sabit fark yok ("Gece günlüğü" 02:51). Sahibinin onayı (2026-12-17):
        düzeltme sabiti yok, eğim çapası kapalı; uçuşsuz masa testi "Sahibin açık işleri" 7'de.
     6. [x] Soru 12 (a) onaylandı (uygulanmıştı). [x] (b) önerildiği gibi reddedildi, değiştirilerek onaylandı ve
        uygulandı (2026-12-16; 6c).
     6a. [x] Keşfin iki sorunu incelendi (2026-12-16; "Sahibin kararları (2026-12-16)"): ideal algıdaki dönüş yolu ve
        13 cm düzeldi; Nested'le ikinci durak yokluğu sahnenin ve sahte yakın engellerin sonucu (karar bekliyor).
     6b. [ ] Pazartesi (2026-12-21) sunumu: sahibi projeyi sunacak. `PROJE.html` ve `PROJE.pdf` 17 Aralık hâlinde;
        eksikleri (Claude, 2026-12-18 gece): test sayısı (680 → 767), yeni istasyon (sim kipi, klavye, haritalama
        düğmesi, 3B harita) ve ilk uçuşun yeni sırası (önce açık alan, sonra oda).
     6c. [x] 12b (onaylandı ve uygulandı, 2026-12-16; [OTOPILOT](bilesenler/OTOPILOT.md)): IMU sınaması, tavana
        +10°'de bir kez yeniden bakış, yine tutmazsa o tavan atlanır; sınama geçmezse bırakma. Kapı: 622 test
        (`data\araclar\simulasyon\kapi_12b.log`). 30°/s Nested taramasında (`20261216_150720`) alarm çıkmadı;
        simülasyonda gözlem sürüyor.
     6f. [ ] Sahte yakın engeller (Nested): harita kesme payı içindeki küpleri de dolu sayıyor (`FREE_TSDF` 0,99);
        Nested'in derinliği oynadıkça pay duvarların önüne yayılıyor. Doluluğu yüzeye daha yakın bir eşikle tanımlamak
        ölçülecek; emniyet paylarını değiştirdiği için sahibinin kararı. Sahibi: "Sonraya bırak" (2026-12-16):
        pazartesiden sonra.
     6d. [x] Görselleştirme (onaylandı, 2026-12-16; [GORSEL](bilesenler/GORSEL.md)): simülasyonda ve veri setlerinde
        drone'un gözünde sanal duvarlar, kuş bakışı, haritalama süreci; veri setlerinin son haritası Gaussian
        splatting'le (canlıda değil). Sonuçlar "Akşam çalışması (2026-12-16)"da. Video (sahibinin isteği, 2026-12-16
        akşam: "ikisi birden"): [x] iki boyutlu dört video `data\sunum_video\`; [ ] üç boyutlu (FUEL'in Rviz
        görüntüsü gibi) ve 31 Ekim kaydı: bu gece ("Bu gecenin işleri").
     6e. [x] İki odalı curious keşfi (10 dk, ideal, görselleştirmeyle; 2026-12-16 akşam). [x] Veri testleri A/B
        (`yeniden_kosu_gece.sh`; 2026-12-16/17 gecesi; sonuç 3b'de).
     6g. [ ] **Gerçek veride sahte engeller** (2026-12-16 akşam, görselleştirmeyle bulundu; "Akşam çalışması"):
        TUM fr3/long_office'te kameranın yüksekliğindeki bantta istasyonun engel hücrelerinin %75'i gerçek yüzeye
        0,3 m'den uzak, kamera yolunun 0,3 m yakınında 554 hücre. Gerçek uçuştan önce 6f (doluluk eşiği) ve soru 9
        (ışın boyunca boşluk oyma) birlikte ele alınmalı; sahibinin kararı ("Sonraya bırak": pazartesiden sonra).
     6h. [x] **Gimbal eğilirken yanlış zemin ölçümü** (2026-12-17 gecesi; "Gece günlüğü" 02:05–02:17): ideal
        algıdaki ölçek kaymasının nedeni. Düzeltme `a728edf`: gimbal 5°/s'den hızlı eğilirken zemin ölçülmüyor
        (`chain.TILT_DPS`). [x] Sahibinin kararı (2026-12-17): kuralın yerine zemin yüksekliği düzleme uzaklıkla
        ("halı yolu"), pazartesiyi beklemeden. [x] Uygulama (`d6f46e9`; "Gündüz çalışması (2026-12-17)").
     7. [ ] `main`'e birleştirme: kararlar uygulanıp tam kapı geçince; GitHub'a gönderme ayrıca onayla. [x] İnceleme
        (2026-12-17): yerel `/code-review high`, altı bulgu düzeltildi ("Gündüz çalışması (2026-12-17)"). [x]
        Birleştirme ve gönderim (sahibinin onayı, 2026-12-17: "main'e birleştir ve github'a gönder"): `main` ileri
        sarıldı, asıl depoya gönderildi. [x] Public kopya (sahibinin onayı, 2026-12-17: "Evet, güncelle"): AGENTS'taki
        süzgeçle, ileri sarma `6cc28c8..128177c` (59 commit). Denetim: görseller yalnız `2.0/docs/sunum/gorsel/`'deki
        7 görsel, 1.0 yok, gizli dosya yok, kişisel iz yok; yeni satırlardaki tek 64 haneli dizi köprü testinin sabit
        test vektörü (test anahtarı 0…31 baytları), gerçek anahtarlarla eşleşmiyor.
   - **Sonraki oturum için sırayla (eski liste):**
     1. [x] Sahibinin yanıtları (2026-12-14; "Sahibin kararları (2026-12-14)").
     2. 7c'nin kalanı: iki kipin birkaç sahnede karşılaştırılması (rastgele yerleşimli iki ve üç oda). Taramanın
        ortasında süre denetimi ve istasyon penceresinden otopilot (başlat, bırak, durum) yapıldı (2026-12-14 sabaha
        karşı).
     3. Doğal dokulu çok odalı sahne: Nested'le çok duraklı keşif için.
     4. 7d'nin analiz aracı: hatanın hızla, dönüşle, bakış açısıyla, duvara uzaklıkla değişimi; engel sorgusunda "en
        az 2 kare" şartının etkisi; ToF adımının kendi kayıtlarımızdaki etkisi. [x] Araç ve dönüş hızıyla ilk koşular
        (2026-12-14 sabah, "Gece çalışması" 15). Kalan: hızın etkisi (yol boyunca uçan koşular; ICL'de Nested'le
        keşif önce sahte yakın engellere takılıyor), "en az 2 kare", ToF adımı (soru 7).
     5. 7e: DJI'ın simülatörüyle masada (sahibiyle).
8. 6B, test uçuşları ([UCUS_PLANI](UCUS_PLANI.md)); uçuştan sonra `--ozet`, `--olc`, eşiklerin ayarı, FAZ6B raporu.

1. [x] **Kapının iki GPU testi ortama bağlı** (küçük; güvenilir kapı her işin ön koşulu). Bitti 2026-12-05 (ikinci
   hesap): ölçüldü; taşma testi ortamdan bağımsız oldu; tam kapı geçti (351 test, kapsam %98,91). Yeniden başlamanın
   eşiği (≤ 10 s) kalıyor (sahibinin kararı; dayanağı KALITE'de, "Eşiklere notlar"). Sayılar MOTOR.md'de:
   "Başlamanın süresi", "Büyük pencerede bellek ve süre", "Yerini doldurarak taşma". Ölçüm betikleri ve sonuçları
   `data\araclar\motor_20261205\` (git dışı).
   - **Yeniden başlama** (`test_process_restarts_after_a_crash`; kalışlar: 2026-12-03 11,2 s, 2026-12-05 sabahı iki
     kez 13,2 s): adım adım ölçüldü. İlk başlama (soğuk) 14,5 s, çökmeden sonraki (sıcak) 8,6–9,1 s. Sahibinin
     soğuk-sıcak denemesine göre fark diskten okumada (ağırlık dosyası önbellekte değilse yerleşme +4,2 s), ekran
     kartında değil. Sıcakta hedef (≤ 10 s) ~1 s payla tutuyor; kalışlar büyük olasılıkla kısmen soğuk başlama ya da
     makineyi kullanan başka uygulamalar. Testin iletisi artık kurulumu ve ısınmayı ayırıyor.
   - **Taşma** (`test_overflowing_window_shrinks`): 10 kare artık taşmıyor, çünkü bu kartta büyük pencere taşmıyor.
     Bellek kuralı (kare başına 0,54 GB) 8 kareye kadar geçerli, sonrasında bellek az büyüyor; kare başına süre ise
     hesaptan artıyor (kartın gücü 56–80 W: kart beklemiyor, hesaplıyor). Sahibinin önerisi (pencere boyunu bellek
     kuralından hesaplamak) bu yüzden kesin taşma vermedi: 15 kareyle geçerdi, ama taşmadan değil hesaptan. Bunun
     yerine test, öteki uygulamalar gibi kartta yer tutuyor: bellek kuralına göre 6 karelik pencere kalan belleği
     2 GB aşacak kadar (bugün 2,02 GB). Gerçek taşma: pencere 4,7 kat yavaş, kartın gücü ~45 W; pencere 6'dan 4'e
     iniyor (iki koşuda aynı). Küçülmenin mantığı ayrıca sahte motorla, donanımsız sınanıyor (`test_sizer.py`;
     sahibinin isteği).
2. [x] **Madde 6: Mini 3'ün kalibrasyonu Nested'e** (küçük; ölçümle kanıtlı). Bitti 2026-12-05 (ikinci hesap):
   dört yol ölçüldü (madde 6, "Dört yolun ölçümü"; fr3 dahil); sahibi (b) kırpmayı seçti. Kalibrasyon Nested'in
   kamerasının yerine geçmez, odağını ±%10'a kırpar (`nested.clamped`, `CLAMP` = 0,10). `calibration.find` (çekim
   penceresi de onu kullanıyor), kalite testine "uçuş n3 kamera"; testler (`test_camera_clamp.py`, `test_nested.py`'nin
   kamera testleri, `test_capture.py`, `test_quality.py`); MOTOR, KALIBRASYON, KALITE_TESTI. Tam kapı geçti.
3. [x] **Karanlık ve az ışık: dayanıklılık testi, kare seçiciye parlaklık sınırı** (sahibinin isteği, 2026-12-05).
   Bitti 2026-12-06:
   - Çıkış noktası: ETH3D einstein_global_light_changes_1'de ışık sönünce parlaklık 0–2'ye (255 üzerinden) iniyor,
     Nested'in yer hatası 140 cm'ye çıkıyordu; seçici o kareleri "düz duvar" sayıp kabul ediyordu.
   - Yapılanlar: `kasif.darkness` (ışık doğrusal uzayda kısılır; `karanlik` ve `kazanc` kipleri), veri testine
     `--karart KİP [--kat ...]` (her katta anahtar karelerin parlaklığı), `tum.load(undistort=True)` (TUM fr1/fr2'nin
     bozulması giderilir; veri testi böyle okur), seçicide `brightness` ve "karanlık" reddi (`DARK_MEAN` = 25);
     testler; VERI_TESTI ve SECICI. ETH3D'nin altı karanlık dizisi indi.
   - Sonuç (VERI_TESTI, "Karanlık ve az ışık: sonuç"): Nested, pencerenin parlaklığına göre gerçek karanlık karelerde
     (ETH3D'nin ışığı değişen ve fener dizileri) ve karartılmış aydınlık karelerde aynı davranıyor: 10'un altında
     çöküş (gerçekte 15–97 cm), 10–15'te hafif bozulma, 15'ten yukarı sağlam. Eşik 25 (sahibinin istediği pay;
     2026-12-05'te önce 15 seçilmişti). Kendi dokuz uçuş kaydımızda hiçbir kare 30'un altında değil (en karanlığı 37):
     seçici en ufak kararmada susmaz, ışık ~4 durak azalınca susar. Kazanç kipinde Nested dayanıklı (5 durak az ışıkta
     derinlik hatası %20–45 arttı, yer hatası değişmedi).
   - Gerçek karanlığın taklidi (sahibinin sorusu): ETH3D'nin gerçek karanlık kareleri gürültülü değil (gürültü 0,3–0,7;
     kamerası kazancı artırmıyor); `karanlik` kipi onu tutuyor. Mini 3'ün otomatik ISO'su az ışıkta kazancı artırır:
     onun taklidi `kazanc` kipi, gürültünün miktarı Mini 3'ün gerçek loş kaydıyla ayarlanmalı ("Sıradaki işler" 7).
   - Karanlık kare zayıf kare olarak da gitmiyor (seçici karanlıkta susuyor): sahibi bunu son rötuşa bıraktı
     ("Son rötuş", aşağıda). Kod şimdilik böyle.
   - Sonuçlar: `data\veri_testi\20261205_232726\` (karanlık), `…_235609\` (kazanç), `20261206_182616\` (gerçek loş
     diziler); özetler, gürültü ve parlaklık taramaları, betikler `data\araclar\karanlik_20261205\`.
4. [x] **Madde 5: pencere zinciri ve sağlamlık.** Bitti 2026-12-07 ([ZINCIR](bilesenler/ZINCIR.md)): `kasif.chain`
   (canlı katman: sıçrama kuralı, iki çapadan yer, ortak kare, yön ve dikey denetimleri, birini çıkar, şüpheli kare,
   parça köprüsü); seçicinin anahtar karesine kaba yer değişimi (`Keyframe.moved`); veri testine `--zincir` (ATE,
   kayma, hükümler; telemetri gerçek yoldan). Ölçümle bulunan bir hata düzeltildi: şüpheli kare son 3'e sayılmıyordu,
   eski bir çapa havuzda takılı kalıp her pencereyi bozuyordu (ETH3D large_loop). Sonuç madde 10'da. D'nin başa
   dönüşü: 36 m'de yatayda 1,86 m (DJI'ın kaba ölçümü 1,36 m). Yapılmayanlar (öneriler "Sahibin kararını
   bekleyenler"de): arka plan katmanı, poz grafiği, hız ve yatay denetim. Betikler ve sonuçlar:
   `data\araclar\zincir_20261206\`, `data\analiz\zincir\`, `data\veri_testi\`.
5. [x] **Madde 2: tahtanın duruşunu ölçen bileşen.** Bitti 2026-12-06: `kasif.board`, `scripts\tahta_olc.py`
   ([TAHTA](bilesenler/TAHTA.md)); 3 test. C ve D'nin sayıları bileşenle yeniden üretildi (C: durma yatayda std 0,9 cm,
   dikeyde 4,6 cm, ToF − tahta −2,3 cm; D: başa dönüş 2,5 cm, +6,7 cm). E kaydı yok (uçuş sahibinin). Sonuçlar
   `data\analiz\tahta\`.
6. [x] **Madde 9: veri setleri.** Bitti 2026-12-07: EuRoC okuyucusu (`kasif.euroc`; 5 test; bozulma giderilince
   pikseller kare: OpenCV'nin seçtiği kamera yatayda 356, dikeyde 418 px idi, görüntü dikeyde gerilirdi; TUM fr1/fr2'de
   aynı düzeltme odağı %0,7 değiştiriyor); bütün diziler (TUM 14, ETH3D 15, EuRoC 6) zincirle ölçüldü
   ([VERI_TESTI](bilesenler/VERI_TESTI.md), "Zincir: sonuç"). Pencere kipinde (3 kare) bütün diziler ayrıca koşulmadı:
   taban çizgisi zincirle. EuRoC'un makine salonu gerekirse sonra (12,7 GB).
7. [ ] **Sahibiyle, onun vakti olunca:** E uçuşu (tahtanın üstünde yanlamasına kaydırma; hareketten ölçek, madde 3);
   odada OPTI'de konum tutma (ölçülünce yeniden başlamanın eşiğine yeniden bakılır: KALITE, "Eşiklere notlar");
   madde 2'nin masa denemeleri (kaydırma, menzil, aşağı bakış); Mini 3'ün loş kaydı (uçuş gerekmez: drone masada,
   oda ışığı adım adım kısılır; kazanç kipinin gürültüsü ve H.264 onunla ayarlanır, VERI_TESTI).
8. [x] Madde 7 (köprü karesi ve eşikler veriyle ölçüldü; kural değişikliği sahibinin), 8 (IMU: koşul doğmadı), 10
   (taban çizgisi), 11 (Faz 3 raporu, sunum, tam kapı). Bitti 2026-12-07.
9. [ ] **`main`'e birleştirme ve köprü** (sahibinin kararı, 2026-12-07): bu dalı (`claude/kasif-project-continuation-feb56e`)
   bir önceki model (ilk hesap) `main`'e birleştirir ve GitHub'a gönderir (gönderim ayrıca sahibinin onayıyla). O
   modelin hafızası daha eski: DURUM'u, GECMIS'i ve bu dalın commit'lerini okuyup iki geçmiş arasında köprü kurar. Bu
   oturum birleştirmez. Faz 3'ün kapanışı ve ertelenenlerin yeri onaylandı (2026-12-07).
10. [x] **Faz 4a** (sahibinin onayıyla; 2026-12-08/09): [FAZ4A.md](raporlar/FAZ4A.md), `raporlar\FAZ4A.pdf`.
    - İndirmeler (sahibinin izniyle): Open3D ve içe aktarılırken istediği paketler (kilit dosyasında;
      [karar 0013](karar/0013-harita-kutuphanesi.md)), ICL-NUIM oturma odası (4 dizi ve yüzey modeli, ~2,2 GB;
      `data\veri_setleri\icl\`, betik `data\araclar\icl_indir.sh`, SHA-256'lar `indirme.log`'da).
    - Kod (testli): `kasif.scale` (ToF'la ölçek: zemin yüksekliği, benzer bakıştan ortanca, yavaş çarpan; yükseklik
      çapası), `kasif.mapping` (TSDF, karşılaştırma), `kasif.replay` ve `scripts\harita.py` (kayıttan harita),
      `kasif.icl`, `euroc.Ground` (taramadan ToF'un taklidi), veri testine `--olcek`, `--capa`, `--harita`. Belgeler:
      [OLCEK](bilesenler/OLCEK.md), [HARITA](bilesenler/HARITA.md), VERI_TESTI, SOZLUK, KALITE, PLAN.
    - ToF'la ölçek dört turda (her biri ölçümle; OLCEK, "Ölçüm"): yavaş çarpan (zincir bölünüyordu), 61 ölçüm (15 yolu
      büküyordu), dik zemin (D'de yatık zemin yanılttı), benzer bakış (Nested'in ölçeği bakışa bağlı: C'de aşağı +%17,
      D'de ileri −%14). EuRoC'ta ATE ortancası 54 → 45 cm, 1 m'de kayma yarıya; C'de Nested'in hatası kalkıyor; D'de
      devre dışı.
    - Harita (HARITA, "Ölçüm"): gerçeğe ortanca uzaklık TUM 9,1, ICL-NUIM 10,3, EuRoC 30,5 cm; hatayı en çok zincirin
      kayması getiriyor. Pencere boyu (yer gerçek): 1 kare 17,8, 3 kare 11,5, 6 kare 11,0 cm (F %34, %37, %41).
      Yükseklik çapası belirgin kazanç vermedi.
    - Kapı: stil, biçim, tip temiz; 428 testin 427'si geçti, kapsam %98,44. Kalan tek test ortama bağlı yeniden başlama süresi (`test_process_restarts_after_a_crash`, eşik ≤ 10 s): bugün dört koşuda 10,4–12,8 s (kurulum 8,3–10,6 s; 2026-12-05'te sıcak 8,6–9,1 s). Faz 4a'nın kodu motor sürecinin yoluna dokunmuyor (içe aktarmalar aynı, Open3D yüklenmiyor, yeni açılış dosyası yok). Kabulü sahibinin kararı; makine dinlenikken yeniden denenebilir.
    - Ölçüm betikleri ve günlükler `data\araclar\olcek_20261208\` (sıralar `gpu_sira*.sh`, `sira.log`, `ozet.py`,
      `tani.py`, `c_olcek.py`, `d_olcek.py`, `olcek_ornek.py`, `gorsel.py`); sonuçlar `data\veri_testi\20261208_*`,
      `20261209_*`, `data\analiz\zincir\` (`olcek_tani.json`, `c_olcek.json`, `d_olcek_*.json`),
      `data\analiz\harita\` (kendi uçuşlarımız; depo dışı).
11. [x] **Döngü kapamanın yolu kararlaştı** (2026-12-07, sahibinin kararı; [karar 0012](karar/0012-dongu-kapama-yolu.md)):
    yol A, Map2SLAM'in yöntemi ve göz olarak Nested. Faz 5'te uygulanır; faz sırası değişmez (önce Faz 4). LingBot-Map
    karşılaştırması (C) şimdi yok: indirme ister, sahibi mobil veriden çalışıyor.

12. [x] **Faz 4b ve 4c** (sahibinin talimatı, 2026-12-09 gece; indirme yok): [FAZ4B.md](raporlar/FAZ4B.md),
    [FAZ4C.md](raporlar/FAZ4C.md), sunum `raporlar\FAZ4BC.pdf` (Faz 4'ün kapanış özetiyle).
    - Kod (testli, `kasif.mapping`): ışın boyunca blok açılır, küp durumu bilinmiyor/boş/dolu (`Map.state`); sarı alan
      (`Map.weak_points`; kayıttan harita `_sari.ply` yazar); engel (dolu + bilinen bölgenin kıyısı), engel mesafesi ve
      güvenlik sorgusu (`Map.obstacles`, `clearance`, `safe`; arama ağacı önbellekte: sorgu 0,1 ms); gerçeğe göre
      ölçüler (`compare_space`, `compare_clearance`; veri testinde `space_*`, `clear_*`; `datasets.truth_map`).
    - Ölçüm (`data\veri_testi\20261209_040635`; HARITA, "Ölçüm"): yanlış boş TUM %5,2, ICL-NUIM %4,2, EuRoC %6,1; boşun
      kesinliği %94–97; yanlış güven (30 cm) %0–1; engel mesafesi hatası TUM 10,8, ICL-NUIM 11,6, EuRoC 38,5 cm.
      31 Ekim uçuşunda zayıf kare çıkmadı: sarı alan yalnız birim testlerle sınandı.
    - Kapı: 433 testin 432'si geçti, kapsam %98,37; kalan tek test ortama bağlı yeniden başlama süresi (11,0 s > 10 s; sahibi kabul etti, 2026-12-09: ek test yok).
    - Betikler ve günlükler `data\araclar\harita_20261209\` (sıra 7).
13. [ ] **Faz 5** (sahibinin Faz 4 kararlarından sonra): alt haritalar ve döngü kapama, karar 0012'nin yolu A.
    Kendi uçuşumuzdaki sınaması: 31 Ekim haritasının çift duvarı (göz denetimi, 2026-12-09; iki parça, kaba telemetri
    köprüsü). Yön çapası (yönü DJI'ın pusulasına bağlamak) döngü kapamayla birlikte denenir (sahibinin isteği,
    2026-12-09). Çapalar poz grafiğinde birer kısıt (yükseklik ve yön sahibinin kararı, eğim öneri; 2026-12-09): yükseklik (ToF; bütün parçalar için tek
    zemin), yön (pusula), eğim (yerçekimi, gimbal). Ölçüleri: 31 Ekim'in çift duvarı, parçalar arası zemin basamağı,
    zeminin dalgası (~20 cm).
## Fazlar

| Faz | Durum | Rapor |
|---|---|---|
| 0. Temel | Bitti; GitHub'da | [FAZ0.md](raporlar/FAZ0.md), [FAZ0.pdf](raporlar/FAZ0.pdf) |
| 1. Kaynak ve kayıt | Bitti; GitHub'da | [FAZ1.md](raporlar/FAZ1.md), [FAZ1.pdf](raporlar/FAZ1.pdf) |
| 2. Nested motoru | Bitti (2026-12-01); `main`'e birleştirildi ve GitHub'a gönderildi (2026-12-02, `84e4ef4`) | [FAZ2.md](raporlar/FAZ2.md), [FAZ2.pdf](raporlar/FAZ2.pdf) |
| 3. Konum | Bitti (2026-12-07, sahibinin onayıyla); `main`'e birleştirme bir önceki modelde | [FAZ3.md](raporlar/FAZ3.md), [FAZ3.pdf](raporlar/FAZ3.pdf) |
| 4. Harita (4a–4c) | Bitti ve kapandı (2026-12-09/10): sahibinin kararları verildi (FAZ4C, "Sahibin kararları (Faz 4)") | [FAZ4A.md](raporlar/FAZ4A.md), [FAZ4A.pdf](raporlar/FAZ4A.pdf), [FAZ4B.md](raporlar/FAZ4B.md), [FAZ4C.md](raporlar/FAZ4C.md), [FAZ4BC.pdf](raporlar/FAZ4BC.pdf) |
| 5. Döngü kapama (5a–5b) | Bitti (2026-12-10); `main`'de; kararların çoğu verildi (2026-12-13); göz denetimi, eğim ve yön çapası bekliyor | [FAZ5A.md](raporlar/FAZ5A.md), [FAZ5B.md](raporlar/FAZ5B.md), [FAZ5.pdf](raporlar/FAZ5.pdf) |
| 6. Sistem ve uçuş | 6A bitti ve kapandı (2026-12-12; kapı geçti; sahibinin onayıyla bölündü, `main`'de ve GitHub'da, 2026-12-13); 6B (test uçuşları) sahibiyle | [FAZ6A.md](raporlar/FAZ6A.md), [25010_DEGERLENDIRME.md](raporlar/25010_DEGERLENDIRME.md), [FAZ6A.pdf](raporlar/FAZ6A.pdf) |
| 7. Otonom tarama | Simülasyonda sürüyor: 7a–7d yazıldı (sanal köprü, otopilot 360 ve curious, planlayıcı, hata analizi); sahibinin 2026-12-14/15 kararları uygulandı; `main`'de ([OTONOMI_PLANI](OTONOMI_PLANI.md)) | — |

## Faz 6 işleri

Sahibinin gece talimatıyla başladı (2026-12-11). Kapsam PLAN'ın Faz 6 satırı ve öncesinden Faz 6'ya bırakılanlar
(canlıda köprü karesi, yavaş dönüş uyarısı, karanlık uyarısı, hız ve yatay denetimler, DJI refleksleri, yeniden
başlamanın hızlandırılması). Uçuş gerektirenler bir uçuş gününde sahibiyle yapılır; gece yalnız masada sınanabilenler.

1. [x] **6a, canlı hat ve izleme** (`kasif.station`, `scripts/istasyon.py`; ISTASYON): kaynak (canlı köprü ya da
   gerçek hızda kayıt) → kare seçici (canlı kip) → motor → zincir, döngü kapama, alt haritalar. İki iş parçacığı:
   giriş ve harita. İzleme (Status): her verinin yaşı, işlenme süresi ve parçaları, sıra, konumun yaşı, yeniden
   bakılacak yönler; günlük (JSONL, 0,5 s). 11 test. Ölçüm (2026-12-11, 31 Ekim, gerçek hızda, Nested ayrı süreçte,
   döngü kapama açık): 101 anahtar karenin hepsi işlendi; karenin haritaya girdiği andaki yaşı ortanca 1,7 s, %95'i 5,5
   s, en çok 9,6 s; bir karenin işlenmesi ortanca 0,94 s, %95'i 4,5 s, en çok 9,3 s; sıra en çok 3, zamanın %19'unda
   dolu; 2 s'den çok geride kalış toplam 40 s / 708 s; dönüş yüzünden reddedilen 112 kare. Ekran kartı ortalamada
   yetişiyor, 4–9 s'lik sıçramalar var (kaynağı parçalı ölçümle aranıyor). Günlük ve çıktı:
   `data\analiz\istasyon\`, `data\araclar\faz6_20261211\`.
2. [x] **6b, emniyet denetçisi** (`kasif.safety`; EMNIYET): bağlantı, görüntü, harita geride, konumun yaşı (yol
   olarak: hız × süre), konum bilinmiyor, motor, karanlık, durma yolunda engel (gecikme telafisiyle), bilinmeyen yere
   gidiş, alttaki boşluk (DJI'ın refleks eşiği + 0,2 m), IMU şüphesi, batarya, şüpheli son bakış → düzey (tamam,
   uyarı, yavaşla, dur). Elle uçuşta yalnız gösterir; otonomda dur komutu, hız sınırı, alçalma yasağı. 13 test.
3. [x] **6c, pilot uyarıları** (`kasif.advisor`; UYARI): yavaş dön (bakışın dönüş hızı, gimbalin açılarından; ya da
   dönüş yüzünden reddedilen kare), harita geride, bu yöne yeniden bak (zayıf, şüpheli ya da işlenemeyen bakışlar). 7
   test.
4. [x] **6d, sade arayüz** (`kasif.panel`, `scripts/istasyon.py`; ARAYUZ): Tk penceresi: görüntü, üstten harita
   (drone'un katmanındaki engeller açık, yol, yeniden bakılacak yönler, drone), renkli emniyet şeridi, öğütler, durum
   satırları. Emniyet pencerede değil: bekçi (`kasif.safety.Watch`) kendi iş parçacığında 10 Hz; pencere donsa da
   sürer, otonomda dur komutunu o yollar. Kipler: kayıt gerçek hızda (pencereli), `--olc` (ölçüm), `--canli IP
   [--kaydet]`. 10 test (gizli Tk penceresi dahil).
5. [x] **6e, her mesajın imzalanması** (sözleşme 3; KOPRU, "İmzalı satırlar ve video"): oturum anahtarı (iki
   sorudan), her satır `<sıra> <imza> <json>`, her video karesine 16 baytlık imza; tutmayan satır ya da kare bağlantıyı
   bitirir. PC (`kasif.protocol.Channel`, `live`, `fake_bridge`) ve köprü (Kotlin; sürüm 3.0.0) birlikte; ortak örnek
   değerleri iki tarafın testleri karşılaştırır. Kotlin 12/12 (çevrimdışı Gradle), Python sözleşme ve uçtan uca
   testleri geçti. Telefona kurulum ve el sıkışma sahibiyle (sorulacaklar).
6. [x] **6f, otomatik fark kalibrasyonu** (`kasif.sweep`; FARK, "Faz 6: otomatik tarama"): kalkıştan 2 s sonra
   gimbal 30° aşağı, 1,5 s sonra geri (komutla; bekçi çağırır); fark 60 s'den eskiyse pilota öğüt. Otonom gövde
   dönüşü (sanal çubuk) yazılmadı: sahibinin onayı (sorulacaklar). 4 test.
7. [x] **6g, hız ve yatay denetimler** (karar 0011): köprü 3.0.0 kumanda çubuklarını (`rc`), DJI'ın konum kaynağını
   (`pos_src`: GPS, MVO, RTK) ve görüşü (`vision`) yollar (Kotlin derlendi; MSDK'nın anahtar adları kitaplıktan
   doğrulandı). Seçici "ne zamandan beri güvenilir / konum tutuyor" izler; zincire iki denetim: hız (Nested'in yatay
   yolu ≤ DJI'ınkinin 1,5 katı + 0,3 m) ve yatay (konum tutulurken 0,4 m'lik çember + kameranın dönüş payı). Yalnız
   koşul iki kare boyunca sürdüyse: eski kayıtlarda ve veri setlerinde devre dışı (473 birim testi değişmeden geçti).
   DJI refleksleri: emniyette (alçak uyarısı, otonomda alçalma yasağı); dikey denetimin "altta eşya" tanıması Faz
   4'ten beri vardı (ToF sıçraması). Uçuşta sınanacak (uçuş planı). 9 test.
   **Bulgu (2026-12-11):** numpy'ın OpenBLAS'ı bu bilgisayarda çok iş parçacığıyla ~25 kat yavaş (600 × 600 çözüm:
   207 ms → tek iş parçacığıyla 8 ms). Poz grafiğinin döngü kapanınca saniyelerce sürmesinin nedeni buydu; Faz 5'in
   EuRoC ölçümlerinin saatler sürmesi de büyük olasılıkla. `kasif/__init__.py` numpy'dan önce tek iş parçacığına
   ayarlar. 31 Ekim'in canlı ölçümü yeniden (sonuç aynı: 14 döngü, aynı kararlar): karenin haritaya girdiği andaki
   yaşı %95'te 5,5–6,1 s → 2,5 s, en çok 9,6–10,1 → 3,1 s; harita 5 s'den çok geride ("dur") 10–12 s → 0
   ([ISTASYON](bilesenler/ISTASYON.md), "25010").
8. [x] **6h, TensorRT** (sahibinin onayıyla indirildi, 2026-12-12: TensorRT 10.15 CUDA 12, Torch-TensorRT 2.11; sanal
   ortamda 3,2 GB, kilit dosyasında değil): Nested parça parça çevrildi ([MOTOR](bilesenler/MOTOR.md), "Işın kolu ve
   TensorRT denemesi"). Yerel dikkat 1,41 kat, küresel dikkat 0,94 kat (yavaş), başlıklar 1,3–1,4 kat; toplam kazanç
   tahmini %22, bedeli bellekte ikinci kopya, ~10 dk kurulum, yeniden başlamanın payı. Öneri: PyTorch kalsın (karar 0003'ü
   sahibi değiştirir). Denerken bulunan: Nested'in göreli başlığı kullanılmayan bir ışın kolu hesaplıyordu; budandı
   (`kasif.nested._depth_only`; başlık 140 → 62 ms, pencere 589 → 520 ms, derinlik bit bit aynı).
   Ayrıca **poz grafiği seyrek çözülüyor** (scipy 1.18.1 eklendi, kilit dosyasında; `kasif.graph._normal`): yoğun
   çözüm düğüm sayısının kübüyle büyüyordu (800 düğümde 11,8 s → 1,0 s; [POZ_GRAFIGI](bilesenler/POZ_GRAFIGI.md)).
9. [x] **6i, uçuş planı** ([UCUS_PLANI](UCUS_PLANI.md)): hazırlık (köprü 3.0.0), yedi adım (masada el sıkışma ve
   bağlantı kopması; ilk havalanma ve fark taraması; odada konum tutma; yavaş tur ve yatay kayma; altta eşya; uçtan uca
   oda uçuşu), başarı ölçütleri; uçuştan sonra `scripts/istasyon.py <kayıt> --ozet` (canlı kayıtla yazılan iki
   günlüğün özeti) ve `--olc`. Sanal çubuk bu planda yok (planlama ve keşifle; önce simülatörde).
10. [x] **Kapanış (6A):** rapor [FAZ6A](raporlar/FAZ6A.md), bütün sistemin 25010 değerlendirmesi
    ([25010_DEGERLENDIRME](raporlar/25010_DEGERLENDIRME.md)), sunum `docs/sunum/FAZ6A.html` → `raporlar/FAZ6A.pdf`,
    KALITE ve PLAN güncellendi, SOZLUK'a 12 terim. Kapı: 551 testin hepsi geçti, kapsam %97,33 (data/araclar/faz6_20261211/kapi2.log).
11. [x] **Kapanışta bulunanlar** (2026-12-12):
    - **Bekçinin harita sorgusu** ([ALT_HARITA](bilesenler/ALT_HARITA.md), "Sorguların önbelleği"): uzaklık sorgusu
      harita her değiştiğinde engel ağacını baştan kuruyordu (yapay odada 26 parçada 4,6 s; istasyonun kilidi
      tutulurken). Ölçüm kipinde bekçi çalışmadığı için canlı ölçümlere girmemişti. Artımlı kıyı ve parça başına
      engel ağacı: her kareden sonra 0,2–0,8 s, parça sayısıyla büyümüyor; sonuç aynı (test).
    - **Uzun oynatma** (`scripts/istasyon.py 20261031_000429_514 --olc --hiz 4 --tekrar 10`): 0 çökme (31 Ekim × 10 tur: 118 dk kayıt, 1010 anahtar kare, 312 döngü; bellek anahtar kare başına ~10 MB, en çok 10,4 GB; en uzun döngü adımı 10,5 s).
12. [ ] **6B, test uçuşları** (sahibiyle; [UCUS_PLANI](UCUS_PLANI.md)).

## Faz 5 işleri

Sahibinin gece talimatıyla başladı (2026-12-10). Tasarım karar 0005 ve 0012'ye göre; ayrıntısı bileşen belgelerinde.

- **5a, alt haritalar** (`kasif.submaps`): her alt harita bir TSDF (`Map`) ve bir taban pozu. Alt harita en çok 10
  anahtar kare; zincirin yeni parçasında ve döngü kapanınca yenisi açılır. Kare, alt haritaya tabanına göre işlenir.
  Döngü kapanınca taban, üye karelerin yeni pozlarına katı olarak uydurulur: parçanın içi bozulmaz. Sorgular bütün alt
  haritalardan: durum (dolu > boş > bilinmiyor), engeller (kıyı birleşik durumda), uzaklık. Ağ ve sarı alan, bütün
  karelerin güncel pozlarla yeniden işlenmesiyle (birleşik harita).
- **5b, poz grafiği** (`kasif.graph`): anahtar kare başına SE(3). Ölçek metrik (Nested ve ToF): Nested her pencerenin
  ölçeğini ayrı bulduğu için ölçek hatası birikmiyor, Sim(3) gerekmiyor. Kenarlar: zincir (çapadan yeni kareye), parça
  köprüsü (gevşek yay), döngü (GNC-TLS: kırılabilir yay). Çapalar: yükseklik (ToF, tek zemin), yön (pusula), eğim
  (yerçekimi; öneri). Çözücü kendimiz: Gauss-Newton, numpy (GTSAM ve scipy kurulu değil). İlk anahtar kare sabit.
- **5b, döngü kapama** (`kasif.loop`): parmak izi Nested'in metrik kolundan. O kol (ViT-L) kareleri tek tek işler, iz
  pencereden bağımsızdır; kanca ek hesap istemez. Aday: en az 30 s eski, bakış 45° içinde, benzerlik eşiği aşılmış, en
  iyi 3. Doğrulama: 2 karelik Nested penceresi; iki yönlü derinlik tutarlılığı (%10 içinde, iki yönde ≥ %40, ≥ 50
  piksel); yön (gimbal); dikey (barometre, ToF); kayma sınırı (düzeltme ≤ 0,5 m + aradaki yolun %25'i). Sonra GNC.
- Dünyanın koordinatı: ilk anahtar karenin kamerası, yönleri gimbale göre (KDA). Harita dışa doğu-kuzey-yukarı yazılır.

Adımlar:
1. [x] 5a: alt haritalar (`kasif.submaps`, 7 test; `Map.edges`, `mapping.clearance`, `mapping.Space`). Kabul
   ölçümü veri setlerinde (adım 4'teki koşu: döngüsüz alt haritalı harita = tek parça harita); fr3 long_office'te
   denendi: aynı (F %22).
2. [x] Poz grafiği (`kasif.graph`, 9 test; bilerek yanlış döngü: GNC atıyor, GNC'siz yol bükülüyor).
3. [x] Parmak izi: Nested'in metrik kolunun 23. katmanına kanca (`NestedEngine._catch`, `Result.fingerprints`; sahte
   motorda `fake_engine.fingerprint`). Deney: `data\araclar\faz5_20261210\parmak_izi.py` (ilk 1 %72, ilk 5 %90; ortalaması çıkarılmış
   izle ilk 3'te %79).
4. [x] Döngü kapama (`kasif.loop`, 7 test; `datasets --dongu`, 2 test; `replay`'de varsayılan, 1 test). Bütün veri
   setlerinde koştu (sonuç `data\veri_testi\20261210_043752\zincir.json`, tablo aracı `data\araclar\faz5_20261210\dongu_tablo.py`):
   ATE'nin ortancası EuRoC 45,6 → 23,9 cm (V2_03 101,8 → 31,3), ETH3D 22,5 → 11,1, ICL 10,7 → 9,7, TUM 9,8 → 8,1;
   EuRoC dışında yanlış döngü yok (EuRoC'ta 166 döngünün 15'inin ölçümü gerçekten > 30 cm ya da 5° ayrı). 5a'nın kabulü
   geçti: döngüsüz alt haritalı harita bütün dizilerde tek parçayla aynı. Döngülü harita çoğunda iyileşti (ICL traj3 F
   %36 → %60; EuRoC V1'de yanlış boş %8 → %3), ama EuRoC V1_03, V2_02, V2_03'te kötüleşti (V2_03 24,8 → 70,1 cm), fr3
   long_office'te yanlış boş %3 → %6. Düzeltme (2026-12-10 sabah): düzeltme parçanın içinde katı değilse alt harita
   saklanan karelerinden yeniden kuruluyor (`Atlas.move`, `RIGID_M`, `RIGID_DEG`; 1 test). Bu dizilerde yeniden
   ölçülüyor (sıra aşağıda).
   - ICP inceltmesi (`Settings.refine`, deneme, varsayılan kapalı): kutu odada düz duvarda 48 cm kaydı; dejenerelik
     denetimi eklendi (`ICP_SPREAD`). Veride kötü (ölçüm hatası 3 kat): kapalı, kaldırılması sahibine soruluyor.
   - Harita alt kümesi son kodla (`data\veri_testi\20261210_100140\zincir.json`): yeniden kurma EuRoC V1_03, V2_02,
     V2_03'teki harita bozulmasını çözmedi (V2_03 72 cm); yol düzelirken harita kötüleşiyor. Teşhis için ölçüye
     kameraların yön hatası eklendi (`loop_score`: `turn_before_deg`, `turn_after_deg`); karşılaştırma koşusu ölçüyor.
5. [x] Kendi uçuşlarımız (`data\araclar\faz5_20261210\ucus_dongu.py`). D: dış mekânda hiç döngü kurulamadı (adaylar derinlik ve yön
   denetiminde elendi), başa dönüş 1,87 m (değişmedi). 31 Ekim (ICP'li ara kodla, sonuç `..._dongu_ara_kod.json`): iki
   yarı arası 16,6 → 10–11 cm, yarılar arası dönme 4,2° → 2,8° (eğim çapasıyla 0,5°), zemin aralığı 50 → 14–23 cm
   (çapasız 61 cm). Son kodla (2026-12-10 08:32; `data\analiz\harita\faz5_20261210\20261031_000429_514_kayit_dongu.json`):
   12 döngü, GNC hiçbirini atmadı, 16 parça yeniden kuruldu; iki yarı arası 16,5 → 12,1 cm (ICP'li 11,2; ICP'yle
   çakıştırınca 7 cm: kalan payın yarısı gitti), yarılar arası dönme 4,25° → 3,3° (pusula ve eğimle 1,7°). Zemin
   (yatay yüzeylerin yükseklik dağılımı, `data\araclar\faz5_20261210\zemin_kalinlik.py`): düzey ToF'unkine oturuyor (−1,42 → −1,33 m), ama
   kalınlık düzelmiyor (%10–%90 aralığı 20,8 → 23,8 cm; eğim çapasıyla 30,8). parca_olcumu'nun kare tabanlı zemin
   ölçüsü bu koşuda kararsız (döngülüde 3 kare kaldı); kullanılmadı.
   - **Sıra** (`data\araclar\faz5_20261210\sira6.sh`, günlük `sira6.log`; 10:01'de yeniden başladı: GNC hızlandı): harita alt kümesi (V2_03, V2_02, V1_03,
     fr3 long_office, ICL traj3; döngüsüz, döngülü, ICP'li; `harita_alt.log`) → karşılaştırma (doğrulamasız, GNC'siz;
     8 dizi; `karsilastir.log`) → D'de yön sınırı 10° (`ucus_d_yon.log`) → tam kapı (`kapi.log`) → 31 Ekim canlı
     (`ucus2_canli.log`). Sonuçlar `data\veri_testi\<zaman>\zincir.json` ve
     `data\analiz\harita\faz5_20261210\`. Önceki sıralar (sira3, sira5) yeniden kurmanın yavaşlığı yüzünden
     durduruldu: yeniden kurma artık tembel (parça eskir, ilk sorguda bir kez kurulur). 09:11'deki koşu da durduruldu:
     ICP'li değişkede GNC her döngüde baştan onlarca aşama koşuyordu (EuRoC'ta saatler). Çözücü artık önceki
     ağırlıklarla başlıyor, sınıflama tutarlıysa GNC'ye girmiyor; aşama başına en çok 5 adım (`kasif.graph`, 1 test).
6. [x] Belgeler, raporlar (FAZ5A, FAZ5B), sunum (`raporlar\FAZ5.pdf`), kapı (471 testin 470'i, kapsam %98,00; kalan yeniden başlama 10,2 s). Önceki not: ALT_HARITA,
   POZ_GRAFIGI, DONGU yazıldı; HARITA, MOTOR, ZINCIR, VERI_TESTI, SOZLUK güncellendi.
   Kalanlar: ölçüm sonuçları belgelere, KALITE'nin eşikleri (öneri), FAZ5A ve FAZ5B raporları, FAZ5 sunumu ve PDF,
   tam kapı (GPU testleri dahil; parmak izinin GPU testi `test_nested.py`'de yazıldı, henüz koşmadı).

## Faz 3 işleri

Başladı: 2026-12-02 (sahibinin onayıyla). Çıkış ölçütü (PLAN): kalibrasyon raporu; başa dönüş hatası ve veri
setlerinde konum hatası ölçülmüş (taban çizgisi). Sıra:

1. [x] **Kamera kalibrasyonu (çekim ve rapor)**: bitti (2026-12-03), tam kapı geçti (334 test, kapsam %99,12).
   - Çekim: kâğıt düz bir yüzeye bantlı, drone elde; gimbal PC'deki pencereden. Kayıtlar `20261203_144650_834` (yakın)
     ve `20261203_145752_099` (uzak).
   - Sonuç: 83 + 20 doğrulama görünümü (5072 duran kareden), kapsama %92, hata 0,18 px, doğrulama 0,19 px; odak
     963,0 / 961,1 px (±1,0), merkez (642, 371), yatay görüş 66,6°, kenarda ~7 px bozulma. Dosya
     `kalibrasyon\mini3-01_1280x720.json` (depoya girer; commit sahibinin isteğiyle).
   - Sınamalar: tahta düz (en çok 0,21 mm); odak modele duyarsız (961–966 px); uzaklık odağı değiştirmiyor (yakın
     962,4, uzak 962,7 px); 1.0'ın kaydıyla 0,5 px fark; uçuş kenarları kalibrasyonla düzleşiyor. 27 Kasım'ın ekran
     kenarları daha zayıf bozulma istiyor; açık soru.
   - Kayıt 2 tek başına zayıf (iki sütuna köşe düşmedi, "üst kenar" eğikliği yok). 1,3 m'de eğik tahta zor sezildi;
     −45° zordu (sahibinin deneyimi). Dersler KALIBRASYON'da, "Bilinen sınırlar".
   - Önceki geçmiş (2 Aralık'ın geçersiz çekimi ve 1.0'ın kaydı) aşağıda. Ayrıntı:
   [KALIBRASYON](bilesenler/KALIBRASYON.md), "Sonuçlar".
   - 2 Aralık çekimi (`20261202_195451_861` yakından, `20261202_200827_024` uzaktan ve eğik) geçersiz: karton tahta
     ~3 mm bükükmüş (ortası köşelerine göre kabarık). Tahta düz kabul edilince sahte bir yastık bozulması (kenarda
     ~31 px) ve %9 uzun bir odak (1043,5 px) çıktı; hata yine 0,39 px'ti. Kalibrasyon dosyası depodan çıkarıldı
     (`data\kalibrasyon_gecersiz\`, git dışı).
   - Nasıl anlaşıldı: çekül denemesi. Başka kayıtlardaki gerçekte düz kenarlar (27 Kasım'da ekran çerçevesi, 31 Ekim
     ve 5 Kasım uçuşlarında oda kenarları) düzeltmesiz hâlde düz; kalibrasyonla düzeltilince büküldüler. Tahtanın
     biçimi serbest bırakılınca (`cv2.calibrateCameraRO`) kubbe doğrudan göründü, hata 0,39'dan 0,23 px'e indi.
   - Düzeltilmiş tahmin (aynı kayıtlardan, kavis hesaba katılarak): odak 954–956 px (bozulma modeline göre 929–956),
     yatay görüş açısı ~67°, bozulma küçük (kenarda 2–9 px). Nested'in uçuştaki tahminiyle (952–957 px) uyumlu.
   - 2 Aralık'taki "iyi, tekrar gerekmiyor" değerlendirmesi yanlıştı: doğrulama ve yeniden örnekleme her görünümde
     aynı olan hatayı (bükük tahta) göremez.
   - Geçerli kalanlar: seçim grup başına 5 görünüm, birden çok kayıt (`kalibre.py <kayıt> <kayıt>`), bozulmayı hesaba
     katan görüş açısı; 6 test.
   - 1.0'ın 28 Ekim kaydı (`20261028_174449_299`; 1.0'ın A4 tahtası, 5 × 7 kare, kare 28 mm; sahibinin önerisi,
     2026-12-03). 2.0'ın aracıyla, tahtanın tanımı geçici bir betikte değiştirilerek yeniden hesaplandı:
     - tahta düz (en çok 0,45 mm);
     - hata 0,29 px, doğrulamada 0,30 px;
     - odak 963,5 ± 3,6 px (tahtanın biçimiyle 966,7), yatay görüş 66,5°;
     - 2 Aralık'ın düzeltilmiş tahminiyle ve Nested'le %1 içinde. Kare 30 mm sanılsa da iç parametreler aynı.

     Ayrıntı: KALIBRASYON, "Sonuçlar". Betik depo dışında (oturumun geçici klasörü); sayılar belgede.
   - Sıradaki: yeni çekim (sahibinin kararı, 2026-12-03). Senaryo KALIBRASYON'da ("Nasıl yapılır"): iki kayıt, yakın
     (0,7 m, 13 duruş) ve uzak (1,3 m, 13 duruş ve isteğe bağlı 2 m); kâğıt düz bir yüzeye bantlı, drone elde, dikey
     eğiklik PC'deki düğmelerle. Çekim penceresi (sahibinin isteği, 2026-12-03; geçici araç, depo dışında:
     `data\araclar\kalibrasyon_kaydi.py`): beş düğme (gimbal +45°, 0°, −45°; kaydı başlat, bitir), canlı önizleme,
     3 × 3 ızgara, duran tahta ve eğiklik göstergesi. Kayıt `kasif.recorder` biçiminde, I-kareyle başlar; sahte
     köprüyle sınandı; aynı gün testleriyle depoya alındı ([CEKIM](bilesenler/CEKIM.md)). Önceki plan: Claude
     kaydı sahibinin sözüyle başlatıp durdurur. Sonra:
     - kalibrasyon;
     - tahtanın düzlüğü (tahta serbest kalibrasyon);
     - odağın modele duyarlılığı, yakın ve uzak kaydın ayrı odağı;
     - çekül denemesi ve 1.0'ın sayılarıyla karşılaştırma;
     - iyiyse `--yaz`.
   - Tahta ölçüldü (sahibi, 2026-12-02): 100 mm'lik çizgi 100 mm, kare 30 mm, 5 kare yatayda ve dikeyde 150 mm.
   - Çekim sırasında köprüde takılı bir süreç bağlantıyı kabul etmiyordu; kablosuz adb ile yeniden başlatıldı.
2. [ ] **Kalkış tahtası ölçü aleti olarak** (PLAN, "Ölçüm ve gerçek değer"): tahtanın kameraya göre duruşunu ölçen
   bileşen; dört doğrulama testi (baskı ölçeği; tekrarlanabilirlik ≤ 3 mm; 10 cm'lik bilinen kaydırmalar ±5 mm;
   menzil). Cetvel ya da mezura gerekir. Sonra DJI'ın konum tutması (tahtanın üstünde 1 dakika).
   - Fiziksel denemelerin planı (2026-12-03, sahibinin isteğiyle düzenek hazırken):
     - **Deneme 1, kaydırma:** drone masada, kamera duvardaki tahtaya ~1 m. 10 s durağan; cetvel boyunca 10 cm
       adımlarla yana (0–40 cm) ve geri; tahtaya doğru 10 cm adımlarla (1,0 → 0,6 m) ve geri.
     - **Deneme 2, menzil:** drone elde; 0,5 m'den 0,25 m adımlarla 2,5 m'ye kadar geri.
     - **Deneme 3, aşağı bakış** (isteğe bağlı): tahta yerde, gimbal −90°; 0,5–2,0 m yükseklik.
     - Baskı ölçeği cetvelle yeniden ölçülür.
     - **Ertelendi** (sahibinin vakti yok, 2026-12-03); çekim penceresi hazır.
   - **Dış mekân denemeleri** (2026-12-04, sahibinin uçuşu; GPS'li, 28–32 uydu, sinyal 5): C `20261204_164540_115`
     (tahtanın üstünde 1 m'de 80 s, 1,5 m'ye çıkış ve iniş), D `20261204_165344_682` (başa dönüş rotası). Tahta 2
     Aralık'ın bükük kartonu, yerde. Betikler `data\araclar\analiz_20261204\`, tablolar
     `data\analiz\20261204_disari\` (git dışı; görüntü ve koordinat yok, GPS yalnız başlangıca göre metre).
     - Tahta ölçü aleti olarak: C'nin 4042 karesinin 4008'inde bulundu; yeniden izdüşüm hatası ortancası 0,21 px
       (bükük karton sorun olmadı). Kareden kareye oynama: uzaklıkta 0,3 mm, yanlamasına ~3 mm (p99 ~2 cm: dik
       bakışta tahtanın eğimi ile yan konumu birbirine karışıyor; ortalama alınınca küçülür). Yukarıdan menzil
       ~1,8 m.
     - DJI'ın konum tutması (dışarıda, GPS'li): 1 m'de 80 s; yatayda std 0,9 cm (en uzak iki nokta 9,2 cm), dikeyde
       std 4,6 cm (aralık 17 cm). Aynı sürede GPS'in bildirdiği konum 35 cm std oynadı: alçakta konumu asıl alt
       kameralar tutuyor. İç mekândaki (OPTI) tutma ayrıca ölçülecek.
     - Çekim penceresine iki satır eklendi (sahibinin isteği): Yükseklik (ToF, barometre) ve Konumlama (DJI'ın
       uçuş kipi, uydu, GPS sinyali). Telemetrideki "Tripod" konumlama değil, Cine (C) uçuş kipi.
   - Çekim penceresine eklendi: −90° düğmesi; kalibrasyonla hesaplanan canlı konum (X, Y, uzaklık, açı, hata);
     "Konumu sıfırla" ve ona göre kayma. Yalnız yol göstermek için; asıl ölçüm kayıttan.
   - Pencere testleriyle depoya alındı (2026-12-03; 5 birim, 4 entegrasyon testi; [CEKIM](bilesenler/CEKIM.md)).
     Yukarı düğmesi artık +20°: köprü yukarıyı +20°'de sınırlıyor (`DroneLink.kt`). 3 Aralık kayıtlarında gimbal
     −47° ile +20° arasında; düğmedeki +45° yanıltıcıydı. KALIBRASYON düzeltildi.
   - Sonra (Claude): tahtanın duruşunu ölçen bileşen (testleri ve belgesiyle), kayıtların çözümlemesi, dört
     denemenin raporu. DJI'ın konum tutması ve madde 3 (ölçek, ToF) uçuş ister; sahibinin kararı.
   - **Bileşen bitti** (2026-12-06; [TAHTA](bilesenler/TAHTA.md)): C ve D'nin sayılarını yeniden üretti. Dört fiziksel
     deneme ve E uçuşu sahibinin vaktine.
3. [ ] **Tahtayla ölçek testi:** Nested'in metrik ölçeği tahtaya göre (Faz 2'de TUM'da %5–10 kısa); ToF'la ölçek
   düzeltmesinin sınanması (karar 0011).
   - 2026-12-03'ten (sahibinin kararı): önce veri setlerinde, gerçek yola göre ölçek hatası. ToF düzeltmesi gerçek
     yoldan üretilen ToF'la sınanır (DJI'ın adımıyla, 0,1 m). Tahtalı ölçüm uçuşlar başlayınca.
   - **İlk tahtalı ölçüm** (2026-12-04, C): Nested'in derinliği, tahtanın kapladığı piksellerde tahta düzlemine
     göre: kamera bilgisiz 1,22 (çeyrekler 1,13–1,35), Mini 3'ün kalibrasyonuyla 0,86 (0,851–0,868). Kalibrasyonla
     ölçek tutarlı ama %14 kısa (Faz 2'de TUM'da %5–10 kısaydı). Hareketten ölçek tutarsız çıktı: yalnız dikey
     40 cm'lik iki hareket var, düz zemine dik bakarken optik eksen boyunca hareket Nested için en zor durum.
     Yanlamasına hareketli bir kayıt gerekecek.
   - **ToF ve barometre, tahtaya göre:** ToF − tahta ortanca −2,3 cm, |fark| p90 6 cm (0,9–1,5 m; ToF 0,1 m
     adımlı). Barometre ~1 m kayık (ortanca −101 cm) ama değişimi iyi veriyor (yükselme: tahta 45,6, ToF 42,7,
     barometre 40,5 cm). ToF'la ölçek düzeltmesi (karar 0011) bu yükseklikte ~%2 doğrulukla mümkün görünüyor.
4. [x] **Kare seçici** (karar 0011), 2026-12-02: `kasif.selector` ([SECICI](bilesenler/SECICI.md)), 12 test.
   - Kural: 30°/s (±0,15 s), vakit 15° / yatay 0,4 m / dikey 0,3 m, ilk iyi kareden 0,4 s içinde en net, zayıf kare
     (2 s), netlik düşükse fiziksel neden (0,5 m'den yakın, yakında hızlı).
   - Kaynağın karelerine hız, yükseklik ve ToF eklendi (seçici yer değiştirmeyi onlardan buluyor; KAYNAK).
   - 31 Ekim uçuşunda: 101 anahtar kare (eski seçim 102), dönerken alınan 0 (eskisi 5), zayıf 0; adım ortancası
     15,3°, 45°'yi aşan 2 adım (iki hızlı dönüş; sıçrama kuralı pencerede). Kaynakla kare başına 5 ms.
   - Açık: netlik eşiği (`SHARP_RATIO`) TUM ve kendi kayıtlarımızla ayarlanacak; sahnenin uzaklığı pencere
     zincirinden verilecek (madde 5).
   - Karar 0011'deki "15° / 0,4 m / 0,3 m" Claude'un 30 Kasım'daki eşik tablosundan; uzunlukların yönü hiçbir yerde
     yazılmamıştı. 2026-12-02'de karar 0011'de netleştirildi: yatayda 0,4 m, dikeyde 0,3 m.
5. [x] **Pencere zinciri ve sağlamlık** (2026-12-06/07; [ZINCIR](bilesenler/ZINCIR.md)): canlı katman (3 kare,
   sıçrama kuralı), ortak kare, yön ve dikey denetimleri, birini çıkar, yeni parça ve telemetri köprüsü. Arka plan
   katmanı, poz grafiği, hız ve yatay denetim yapılmadı (öneriler "Sahibin kararını bekleyenler"de).
6. [ ] **Kamera bilgisi yeniden:** Mini 3'ün kalibrasyonuyla (Faz 2'de TUM'un kalibrasyonu zararlıydı).
   - Bozulma düzeltmesi (PLAN'daki "tek olası ek iş") büyük olasılıkla gerekmiyor: düzeltilmiş tahminle bozulma
     küçük, Nested'in 504 px'lik girişinde kenarda 1–3,5 px. Temiz çekimden sonra kesinleşir. 2 Aralık'taki "büyük"
     sonucu bükük tahtadan çıkmıştı (madde 1).
   - Karelerin motora gidişi incelendi (2026-12-03): düzeltme gerekirse pencere kurulmadan önce ana süreçte yapılır;
     motorun arayüzü değişmez.
   - **Kamera bilgisi verilmeli** (2026-12-04, C): yere dik bakışta Nested odak uzaklığını %42 büyük buldu (504
     px'lik girişte 538 px; gerçeği 379). TUM'da fark %2'ydi; dik bakışta görüntüde kaçış çizgisi yok. Kalibrasyon
     verilince derinlik ölçeğinin dağılımı ±%1'e indi (madde 3).
   - **Dört yolun ölçümü** (2026-12-05, ikinci hesap; 6 karelik pencere, uçuşta ve C'de 3; betikler ve sonuçlar
     `data\araclar\kalibrasyon_20261205\`). Yollar: (c) hiç verilmez; (a) her zaman (bugünkü `_forward`: bilinen
     kamera ölçeklemeye ve sonuca); (b) yalnız Nested'in odağı çok saparsa: geçiş (>%10 sapınca bilinen) ya da
     kırpma (odak bilinenin ±%10'u içine); (d) modele girdi. DA3 iç parametreyi yalnız pozla birlikte alıyor
     (`cam_enc`: konum, yön ve görüş açısı bir karede tek işaret; poz yoksa iç parametre okunmuyor); bu yüzden (d) iki
     geçişle denendi: Nested'in kendi pozu ve bilinen kamera ikinci geçişte koşul.
     - TUM (fr1 desk, 360, fr2 desk; bozulması giderilmiş): derinlik hatası (c) %6,9, (a) %8,3, (d) %8,3; duvar
       kalınlığı 2,95 / 3,54 / 3,30 cm. Ham karelerde de aynı sıra ((c) %8,5, (a) %9,9): Faz 2'nin "kalibrasyon zarar
       etti" sonucu bozulmadan değil. Nested'in odağı kalibrasyondan %2–4 büyük; bu, metrik dalın derinliği kısa bulma
       eğilimini kısmen dengeliyor.
     - ETH3D (6 dizi; bozulmasız, kamera kesin, derinliksiz): ölçek hatası (c) %9,8, (a) %8,2, (d) %6,4; duvar
       kalınlığı 5,2 / 8,5 / 8,4 cm. Nested'in odağı ±%3 içinde.
     - 31 Ekim oda uçuşu (3 kare): odak sapması −%1; gimbale göre yön ve dikey hareket aynı; kalınlık (c) 2,00,
       (a) 2,13, (d) 2,22 cm.
     - C (yere dik): odak sapması +%42; derinlik hatası (c) %24,4, (a) %13,6, (b) geçiş %13,5, (b) kırpma %6,3, (d)
       %12,8; kalınlık 0,59 / 0,42 / 0,42 / 0,46 / 0,42 cm. Kırpmanın %6'sı kısmen rastlantı: metrik dalın %14'lük
       kısalığını odağın %10 uzun kalması dengeliyor; ölçeği asıl ToF düzeltecek (karar 0011).
     - (b) geçiş ve kırpma TUM, ETH3D ve uçuşta (c) ile aynı (yalnız ETH3D ceiling_1'in 2 penceresi ve bozulması
       giderilmiş uçuşun 6 penceresi sınırı aştı). (d) 3 karede 1,04 s: bütçeyi (≤ 0,7 s) aşıyor.
     - Neden: Nested pozu ve derinliğin biçimini kendi kamerasıyla buluyor; başka bir kamerayla geri izdüşürülünce
       yüzeyler üst üste oturmuyor ("iki cetvel"). Kamera yalnız Nested çok yanıldığında (dik bakış) kazandırıyor.
     - Mercek bozulması: Mini 3'te etkisi küçük ve karışık (uçuşta 3 karede yön artığı 0,45° → 0,35°, 6 karede
       kalınlık 1,79 → 1,85 cm; C'de değişmiyor): ön işlemeye düzeltme gerekmiyor. TUM fr1 ve fr2'de belirgin: Nested
       giderilmiş karelerde iyi (fr1 360: %9,1 → %6,8); veri testi bunları düzeltmeli ("Sıradaki işler" 6).
     - TUM fr3 (bozulmasız, kamera kesin; 5 dizi): long_office_household'da Nested'in odağı −%0,6; derinlik hatası
       (c) %7,8, (a) %7,2, (d) %7,1; kalınlık 3,63 / 3,83 / 3,55 cm; kırpma (c) ile aynı. Dokusuz düzlemde
       (nostructure_notexture_far, 2 pencere) odak −%31,5: (c) %56, (a) %36, kırpma %42. Uzak düz sahnelerde
       (structure_texture_far, nostructure_texture_far) Nested ölçeği 2,5–3,3 kat yanlış; kamera değiştirmiyor.
       Kalibrasyonun etkisinin yönü Nested'in odak hatasının yönüne bağlı (büyükse kalibrasyon kötüleştiriyor,
       küçükse biraz iyileştiriyor); ±%4 içinde fark 1–2 puan. Sahibinin fr1 kuşkusu: bozulmayı gidermek Nested'i
       iyileştiriyor, ama fr1/fr2'deki zararın nedeni bozulma değil, Nested'in odağının orada büyük kalması.
     - Seçilen yol (sahibinin kararı, 2026-12-05): (b) kırpma; uygulandı ("Sıradaki işler" 2). fr3 de bunu
       destekliyor: kırpma iki yöndeki büyük yanılgıyı (yere dik +%42, dokusuz −%31) sınırlıyor.
7. [x] **Köprü karesi denemesi ve sıçrama eşikleri** (2026-12-06, veri setleriyle; ZINCIR, "Ölçüm"): sınır 45° ile
   70° arasında tutarlı fark yok; hızlı dönüşte çekilen kareler atılınca zincir 2–15 parçaya bölünüyor, bütün yol aynı
   ya da daha kötü: köprü karesi konumu bozmuyor. Kuralın değişmesi sahibinin kararı.
8. [x] **IMU** (koşullu): koşul doğmadı; gimbal ve telemetri yetti.
9. [x] **Veri setleri** (sahibinin kararıyla öne alındı, 2026-12-03: testler önce veriyle, otomatik; uçuş yalnız
   veri yetmezse). İndirmeden önce boyutlarıyla onay. Bitti 2026-12-07: EuRoC okuyucusu, bütün dizilerde zincir
   (VERI_TESTI, "Zincir: sonuç").
   - **Paket 1 (Faz 3):** ~26 GB arşiv. Sahibinin onayı (2026-12-03): önce TUM ve ETH3D, EuRoC sonra. Arşiv
     açılınca silinir, SHA-256 değeri aşağıda.
     - TUM RGB-D, 12 dizi, 10,8 GB: fr1 room, desk2, floor, xyz, rpy; fr2 desk, large_with_loop; fr3
       long_office_household, structure_texture_far, nostructure_texture_far, nostructure_notexture_far,
       walking_xyz.
     - ETH3D SLAM, 8 dizi (mono), 3,2 GB: large_loop_1, repetitive, kidnap_1, camera_shake_1,
       einstein_global_light_changes_1, sofa_1, ceiling_1, table_3. Boyutlar sunucudan okundu.
     - EuRoC MAV, 8 dizi, ~12 GB (tahmin): MH_01, MH_03, MH_05, V1_01–03, V2_01–02. Gerçek drone uçuşu, IMU,
       odaların lazer taraması. Dosyalar artık ETH Research Collection'da; sayfası 2026-12-03'te hata veriyordu,
       kesin boyut indirmeden önce okunur.
   - **İndirilenler** (2026-12-03, ~3 MB/s; 4 337 383 540 bayt arşiv): `data\veri_setleri\<küme>\<dizi>`
     (git dışı). Her dizinin klasöründeki `.tamam` dosyasında da arşivin SHA-256'sı var.
       - eth3d/camera_shake_1: 106 906 542 bayt, `e065e9ada5af5ec7adfe2a2c106e4a63206aaaa623dcb058078249d1876f7903`
       - eth3d/kidnap_1: 320 119 367 bayt, `f82005f5d7995b02386b896426b9ef397990b6ba806683180ccb0c3aaa46ead8`
       - eth3d/einstein_global_light_changes_1: 251 918 420 bayt,
         `44cdf876f9c06ce498750e0624269ba9efd72877230b1ca4b10167d0b416b96b`
       - eth3d/sofa_1: 339 881 034 bayt, `ea9b48eaf9df3929fe21fd5587e0f07d0cd96fab7e3b9a216f204f60aaff700d`
       - eth3d/table_3: 452 879 157 bayt, `130ab07369dca399d8962e0388d10f89d007e62f5cc5d7f6b8d6a50b8226c286`
       - eth3d/large_loop_1: 489 542 109 bayt, `8adaeb039f04ed9265fdafd619f3e1dfe608326127b445935b3409ac708ddab4`
       - eth3d/ceiling_1: 564 197 627 bayt, `8b7f5bde7a3719f6fe02d7d348a44cd551aaf7459aa19bee6a0add74080d031f`
       - eth3d/repetitive: 680 112 829 bayt, `ecd5a0a32e7a674f9bfa06e20fcbd8cd2bff88f2f221ebc208c6f0ec5ddd90ce`
       - tum/freiburg1_room: 782 381 450 bayt, `5ace47a1d2e53696bc939a84999293a04a7226958e848a609666691fd3cc38da`
       - tum/freiburg1_desk2: 349 445 005 bayt, `a569e4cb453a3cd9285bc985fcb109e65f055c75b33a4b155acd9a68d96b77d2`
       - tum/freiburg1_floor: 734 599 281 bayt, `16f8e7f13e0fc3983711b5d9db8ee663c73a5e29225b64dbe5ccaa9257e082bb`
       - tum/freiburg1_xyz: 448 204 271 bayt, `a0236d97b8c30cd93b653656d2b6c293ff7c982a4130ef2a1a8beecdb124ef98`
       - tum/freiburg1_rpy: 410 268 381 bayt, `78103722a25873dbbb4de027eaa8c810a6382100691f02b6cf95c3adc91c4ac1`
       - tum/freiburg2_desk: 1 893 351 095 bayt, `1a0756d72510a26e26e2a02bf0b6c69c2796619fca531e176fc2e5110173807c`
       - tum/freiburg2_large_with_loop: 2 854 319 051 bayt,
         `03e3dbd0ca859440d0547918a5cb2ab95af002ef505833e6de393a5edb84aa1d`
       - tum/freiburg3_long_office_household: 1 483 556 251 bayt,
         `c7cd8e1afb87c80e5744a356214819b110fa09b4744fa4ba0cc2382f9ba59e9c`
       - tum/freiburg3_structure_texture_far: 520 806 553 bayt,
         `3f58c707f54c93b68fecd77293630e96a76d7b0f2703eb8ad9cff45ba4bbb81a`
       - tum/freiburg3_nostructure_texture_far: 211 008 272 bayt,
         `e4a921052d342fd52fac74509bb75f65149acbda3d31b25f36402041625fdba9`
       - tum/freiburg3_nostructure_notexture_far: 194 031 752 bayt,
         `223fa14e7c8ed4dc2ee7f4992ef28cdea317b3ebb4e7e25d8b84e51ac0f8f608`
       - tum/freiburg3_walking_xyz: 527 550 055 bayt, `1459e9488ac0e61a2ec80dfbc35cfb77942f6d8eabded1c8d26a70be650d0e1d`
       - ETH3D'nin karanlık dizileri (2026-12-05, sahibinin onayıyla; 3. iş; betik `data\araclar\karanlik_indir.sh`):
         - eth3d/sofa_dark_2: 55 847 312 bayt, `ea1ee8816c62c593623fcbf9e6ebf429611a83b879d906bc8e73916eb3a4d233`
         - eth3d/kidnap_dark: 112 871 805 bayt, `da8aa4b4c3ca574ad7b60145c770bbc46e3ec7ed0e7f75d366f4a0e35e4f3d62`
         - eth3d/plant_dark: 226 716 095 bayt, `46f64152e1e4af5d01889e22efe93b68817a2a95070cbc339f47250359183dda`
         - eth3d/sofa_dark_3: 241 444 228 bayt, `74dd6c18b2fcd4b86b94b08649c992c07c6565437d625f5a2e6dfac99c352edb`
         - eth3d/sofa_dark_1: 326 236 588 bayt, `32ba828cd929c1ba98cdcdde3e1d6c5437a63b1b32b2afb9aa3ab0e499bb4d5a`
         - eth3d/einstein_dark: 407 849 403 bayt, `99be77b15a29b501c366657f5cae3d6981772765b7dd091d4fd83498546c50f3`
         - eth3d/einstein_flashlight (sahne yalnız elde tutulan bir fenerle aydınlık; sahibinin isteği):
           584 311 811 bayt, `c631bdd75ebb8ae2fedae6d60399290b5aaed036ccf5d48f94cfec0cec3e0c92`. Betik aynı, dizi adı
           argüman: `bash karanlik_indir.sh einstein_flashlight`.
   - **EuRoC'un yeri** (2026-12-05): eski sunucu (robotics.ethz.ch) kapalı, ASL'nin sayfası başka sayfaya yönlendiriyor.
     Dosyalar ETH Research Collection'da (DOI 10.3929/ethz-b-000690084); dizi dizi değil, paket hâlinde. Paketler
     (boyutlar kaydın arayüzünden, `server/api/core/bundles/063c4c7c-e88a-4d83-bb3a-eec4da733511/bitstreams`):
     machine_hall.zip 12 683 729 426 bayt (MH_01–05), vicon_room1.zip 6 042 263 426 (V1_01–03), vicon_room2.zip
     6 013 384 949 (V2_01–03), calibration_datasets.zip 4 416 030 888, euroc_mav_dataset.pdf 368 358. Sunucu yarım
     kalanı sürdürmeye izin veriyor (Accept-Ranges). Listedeki 8 dizi için üç paket gerekiyor: 24,7 GB (tahmin ~12 GB
     idi). Sahibinin kararı (2026-12-05): iki Vicon odası (12,1 GB; iç mekân, Vicon'la mm doğruluğunda gerçek konum)
     ve belge; makine salonu gerekirse sonra. İndirme 20:47'de başladı (`data\araclar\euroc_indir.sh`; yarım kalırsa
     aynı komut kaldığı yerden sürer: `bash /c/Projects/DroneHaritalama/2.0/data/araclar/euroc_indir.sh`). Paketler
     `data\veri_setleri\euroc\` altına açılır; içteki dizi zip'leri de açılır. EuRoC ASL biçiminde: veri testi onu
     görmez (`rgb.txt` yok), okuyucusu 6. işte.
     - **İndi** (20:47–20:59, ~20 MB/s): euroc/vicon_room1: 6 042 263 426 bayt,
       `fe73c27be6dc8ac00493b78b750d36b144daf49eea7fdf3163e934527c1b5297`; euroc/vicon_room2: 6 013 384 949 bayt,
       `6daf2cbc2de9a6bc4e02866c99ed01c29a5c7c164756f06c4f72656192977cfc`; belge `euroc_mav_dataset.pdf` (368 358 bayt).
     - Dizi başına (`euroc\vicon_roomN\VN_0K_…\VN_0K_…\mav0\`): cam0 ve cam1 (iki kamera), imu0, vicon0,
       state_groundtruth_estimate0 (gerçek konum), pointcloud0 (odanın lazer taraması: Faz 4'te haritanın doğruluğu
       için), body.yaml. cam0 kare sayıları: V1_01 2912, V1_02 1710, V1_03 2149, V2_01 2280, V2_02 2348, V2_03 1922.
     - Her dizinin yanında aynı verinin ROS biçimi (`.bag`, toplam ~9,9 GB) de var; okuyucu kullanmayacak. Yer
       gerekirse silinebilir (sahibinin kararı). macOS'un ekleri (`__MACOSX`, `.DS_Store`) zararsız.
   - **Paket 1'in TUM'u tamam** (2026-12-05, sahibinin onayıyla 19:43–19:49; ~10 MB/s): 3 Aralık'taki indirme 20:34'te
     durmamış, fr1 floor, xyz, rpy ve fr2 desk'i de indirmiş, fr2 large_with_loop'ta (21:07) kalmıştı; o ve fr3'ün 5
     dizisi şimdi indi. Komut, Git Bash'te: `bash /c/Projects/DroneHaritalama/2.0/data/araclar/veri_indir.sh`.
     Biten diziyi atlar, yarımı sürdürür; günlük `data\veri_setleri\indirme.log`. Bitince tam veri testi:
     `.venv\Scripts\python scripts\veri_testi.py` (~20–40 dakika tahmin), sonuç VERI_TESTI'ye ve buraya.
   - **Veri testi** (2026-12-03): `kasif.datasets`, `scripts/veri_testi.py`; TUM okuyucusu TUM biçimindeki her
     diziyi okuyor (Freiburg 1–3'ün kamerası, ETH3D'nin `calibration.txt`'i, derinliksiz dizi). 6 test; hızlı kapı
     geçti (338 test, kapsam %96,65); tam kapı indirme bitince. Hızlı deneme (5 dizi, dizide 4 pencere): uçtan
     uca çalıştı; TUM'un sayıları Faz 2'ninkilerle aynı, ETH3D camera_shake_1 ve kidnap_1'de yer hatası 2–6 cm.
   - **Bulgu (karanlık kare):** ETH3D einstein_global_light_changes_1'de ışık sönüyor, karelerin parlaklığı 0–2
     (255 üzerinden); Nested'in yer hatası 140 cm'ye, ölçeği 0,28'e çıktı. Kare seçici netliği ~0 olan kareyi düz
     duvar sayıp kabul ediyor, karanlık kareyi de kabul eder. Madde 5'te karanlık kare denetimi eklenecek.
   - **Paket 2 (Faz 4):** ICL-NUIM oturma odası (gerçek yüzey modeliyle harita doğruluğu), TartanAir V2'den küçük
     bir parça (alt kameranın derinliğinden yapay ToF, doluluk haritası).
   - **Paket 3 (Faz 5):** 7-Scenes ve ETH3D'nin öteki döngü dizileri.
   - **İş:** ortak dizi arayüzü (TUM biçimi TUM, ETH3D ve ICL-NUIM'i okur; EuRoC'a ayrı okuyucu);
     `scripts/veri_testi.py`: bütün dizilerde konum hatası, ölçek ve sağlamlık, JSON ve özet; kapıda küçük bir alt
     küme. Telemetriye dayanan denetimler için gerçek yoldan telemetri üretilir (DJI'ın adımlarıyla: hız
     0,1 m/s, ToF 0,1 m).
10. [x] **Taban çizgisi** (2026-12-07): TUM'un masa, oda ve ofis dizilerinde yolun konum hatası (ATE) ortancası 7,1 cm (yol ortancası 8,7 m), Nested'in ölçeği düzeltilince 4,8 cm, 1 m'de kayma %4,9; ETH3D'de 14,6 cm; EuRoC'un drone uçuşlarında 53,7 cm (yol ~72 m, ölçek 1,18). Tablo VERI_TESTI'de, "Zincir: sonuç". Kendi uçuşumuzda (D) başa dönüş: 36 m'de yatayda 1,86 m,
    dikeyde 22 cm hata (tahtaya göre; DJI'ın kaba ölçümü 1,36 m). Önceki tanım: veri setlerinde konum hatası (sahibinin
    2026-12-03 kararıyla asıl ölçü); kendi uçuşumuzda başa dönüş hatası (tahtayla).
   - **İlk başa dönüş kaydı** (2026-12-04, D, `20261204_165344_682`): 186 s; DJI'ın hızlarına göre 38,9 m yol,
     başlangıçtan en çok 13,5 m; kamera 109 s ileri baktı, 2,2 m'de. Tahtaya göre drone başladığı yerin 2,5 cm
     yanına, 6,7 cm yukarısına döndü: zincirin başa dönüş hatası buna göre ölçülecek. Karşılaştırma: GPS'in bulduğu
     79 cm hatalı; DJI'ın hızlarının toplamı yatayda 135 cm (yolun %3,5'i), dikeyde 55 cm; barometre +17 cm, ToF
     +8 cm (gerçek +6,7 cm).
11. [x] **Faz 3 raporu, PDF sunumu ve kalite kapısı** (2026-12-07): [FAZ3.md](raporlar/FAZ3.md),
    `raporlar\FAZ3.pdf`; tam kapı geçti: 397 test, kapsam %98,80.

## Sahibin kararları (2026-12-14)

Sahibi gecenin 12 sorusunu ("Gece çalışması (2026-12-14)", "Sahibine sorular") yanıtladı; önce her birinin basit
anlatımını ve önerinin gerekçesini istedi.

- **Verilenler:**
  - (1) Emniyet: durulan noktada yalnız dolu küpler engel; yolun ilerisinde kıyı engel. Onaylandı (uygulanmıştı).
  - (2) Karar 0012'nin 30 s kuralı yalnız aynı parçadaki döngü adaylarına uygulanır. Onaylandı.
  - (3) Eğim çapası kapalı kalır; önce gimbal ile kamera arasındaki sabit eğim farkı kayıtlarımızdan ölçülür.
    Sahibinin notu: "daha sonrasında hatırlat fark varsa açarız" ("Hatırlatmalar").
  - (4) Commit onaylandı: dalda, konuya göre parçalar. `main`'e birleştirme kararlar uygulanıp tam kapı geçince;
    GitHub'a gönderme ayrıca onayla.
  - (5) 0,8 m'nin yorumu (uçuş bandında yatay 0,8 m, her yönde 0,5 m) onaylandı. Sahibinin notu: simülasyonda güven
    artarsa ileride kısaltılabilir.
  - (6) Keşif şimdilik tek odada. Sahibinin sözü: "şimdilik tek odayı bizim isterlerimize göre engellerden kaçınarak
    tutarlı şekilde taraması bile yeterli."
  - (7) ToF'un 0,1 m'lik adımı önce kendi kayıtlarımızda ölçülür (uçuşsuz). Onaylandı.
  - (8) Yolda bilinmeyenin kıyısı yalnız uçuş yüksekliğinin bandında sayılır. Sahibinin şartı: sınır değerleriyle
    simülasyonda sınanmalı; drone tavana fazla yaklaşmamalı. Gerçek uçuşta DJI'ın konum tutması (OPTI) drone'u
    kendiliğinden yükseltip alçaltabilir; "düz gidiyoruz" sanırken drone inip çıkabilir. Bant bu yalpalamayı
    kapsamalı.
  - (9) Uzak derinlikte boşluk oyu: 6 m'den uzak derinlikli ışınlar boyunca 4 m'ye kadar (gece yeni veriyle 4,8
    m'den küçültüldü). Sahibinin isteği: testleri görmek: drone'un simülasyonda nasıl hareket ettiği, kuş bakışı ve
    drone'un bakışı, ikisinde de duvar ve engellerin görselleştirmesi.
  - (10) Barometre tanığının ortancasına yalnız kabul edilen ölçümler girer. Onaylandı. Sahibinin sorusu: ölçümler
    neye göre kabul ediliyor (yanıt yazışmada; kural [OLCEK](bilesenler/OLCEK.md)'te).
    - **Uygulanmadı, sahibine yeniden soruldu (2026-12-14 öğle):** reddedilen ölçümün hafızaya girmesi bilerek
      konmuştu. Uçuşun ilk ölçümleri eşyanın üstünde alınırsa hafıza zemine böyle "iyileşiyor"
      (`test_first_reading_over_furniture_heals`). Yalnız kabul edilenler girerse bu iyileşme bozulur: drone eşyanın
      üstünden kalkarsa ölçek bütün uçuş boyunca yanlış kalabilir.
    - **Önerim:** "eşya hep zeminin üstündedir" kuralı. ToF birden kısalırsa altta eşya var: bu ölçüm hafızaya
      girmez. ToF birden uzarsa hafızadaki "zemin" aslında eşyaymış: yeni ölçüm zemin sayılır, hafıza ona döner.
      Barometrenin yavaş kayması yine izlenir.
- **Bekleyenler:**
  - (11) Sahibi hipotezin güçlendirilmesini istedi. Nested gerçek dünya verisiyle eğitildi; simülasyonun görüntüsünde
    şaşabilir ("elma tadımcısına ayva tattırmak"). Kendi veri setlerimizde (gerçek görüntü, gerçek derinlik) yukarı
    bakışta aynı sapma var mı, doğrulanacak.
    - **Doğrulandı (2026-12-14 öğle; `data\araclar\simulasyon\yukari_bakis.py`, sonuç `data\analiz\yukari_bakis\`):**
      Nested'in ham ölçeği (d̂/g, ToF'suz; 3 karelik pencere, 0,2–6 m) üç kaynakta, eğime göre:

      | Kaynak | Aşağı (< −25°) | Hafif aşağı | Düz (±8°) | Yukarı (> 8°) |
      |---|---|---|---|---|
      | Bizim simülasyon (ICL'nin modeli, Open3D) | 0,888 | 0,908 | 0,899 | 0,659 (+20°: 0,616) |
      | ICL-NUIM'in kendi görüntüleri (aynı oda, POV-Ray) | — | 0,901 | 0,956 | 1,050 |
      | TUM RGB-D (gerçek Kinect; eğim ivmeölçerden) | 0,960 | 0,954 | 0,908 | 0,877 |

      Aynı odanın gerçekçi çizimlerinde ve gerçek görüntüde yukarı bakışta büyük kısalma yok; TUM'da hafif bir eğilim
      var (aşağıdan yukarıya %8). Kısalma bizim çizimimizden: hipotez doğrulandı. Pencere sayıları: sim 80, ICL 149,
      TUM 324.
    - **Çizimin hangi yanı:** yumuşatma (2 kat büyük çizip küçültmek), aydınlatma (gama 0,6) ve ICL'nin 4:3 kamerası
      kısalmayı gidermedi: +20°'de düze göre oran 0,66; değişkelerle 0,67–0,70 (`cizim_deneme.py`, `cizim_oran.py`).
      Kalan farklar: Open3D'nin pişmiş ışık dokularıyla çizimi ile POV-Ray'in ışık hesabı ve bakış yerleri (bizim
      iki noktamız, ICL'nin yolları). Kesin ayrım için çizimimizi ICL'nin kendi pozlarında karşılaştırmak gerekir
      (pozların hizalanması gerekiyor).
    - **Sıradaki (sahibinin talimatı):** öneri (yeni pencerenin ölçeğini çapalardan taşımak) yalnız simülasyonda
      açılan bir ayar olarak uygulanır. ToF'un ölçemediği bakışlarda (yukarı) çarpan 1'e dönmek yerine çapalardan
      gelir. Sonra gerçek veride (veri setleri, kayıtlar) sınanır ve sahibine hatırlatılır.
    - Yalnız simülasyondaysa öneri (pencerenin ölçeğini çapalardan taşımak) yalnız simülasyonda uygulanır:
      simülasyon testlerine güvenle devam edilsin.
    - Gerçek veride de işe yararsa sonra düşünülür; sahibine testlerden sonra hatırlatılacak.
  - (12) Sahibi düzelmeyen "dur" ve IMU şüphesinin adım adım açıklamasını istedi; karar ondan sonra.

## Sahibin kararları (2026-12-14), ikinci tur

Sahibi 2, 10, 11 ve 12'yi yeniden yanıtladı:

- **(2)** "bu değişikliğin herhangi bir soruna sebep olmadığını doğrulamak için test gerçekleştir. ve istendiği gibi
  çalıştığını her koşul için test et." Yapıldı:
  - birim testleri, her durum ayrı: aynı parçada 5 s önceki aday değil; tam 30 s ve 40 s önceki aday; öbür parçada
    5 s ve 40 s önceki aday;
  - kopma senaryosu (canlı motor, parça köprüsü yok): zincir bir sıçramada kopar, drone geri döner. Yeni parça 30 s'den
    yeni bir eski kareye bağlanır, bütün kareler haritaya girer ve gerçeğe 5 cm içinde oturur; aynı parçanın yeni
    kareleri denenmez;
  - veri setleri, eski ve yeni kod (`veri_testi.py --zincir --dongu`): ETH3D kidnap_1, large_loop_1, camera_shake_1'de
    döngü sayısı ve yolun hatası aynı, yanlış döngü yok. kidnap_1'de yeni kural daha çok aday denedi (doğrulama 1 s'den
    5 s'ye), hiçbirini kabul etmedi.
  - Kalan: Nested'le simülasyonda kopma ve geri bakış (simülasyon düzelince; aşağıda, 12).
- **(10)** "onaylıyorum testlere tabii tut beklendiği gibi çalışıyorsa bu şekilde devam edelim. her zaman ilk yükseklik
  verisi zemin kabul edilsin sonradan ani bir artış ya da azalış olursa senin önerini dikkate alırız." Uygulandı
  ([OLCEK](bilesenler/OLCEK.md)): ilk ölçüm zemin; hafızaya yalnız kabul edilen ölçümler; ToF birden kısalırsa eşya,
  birden uzarsa ve 3 ölçüm sürerse önceki "zemin" eşyaymış (hafıza yeni düzeye döner, yükseklik çapası zemini
  yeniden kurar). Birim testleri: eşyanın üstünde 30 ölçüm (eşya zemin sayılmıyor), eşyanın üstünden kalkış (üç
  ölçümde iyileşiyor), tek hatalı uzun okuma (zemin değişmiyor), çapanın zemini unutması. Kalan: simülasyonda iki
  senaryo (eşyanın üstünde uzun bekleme, eşyanın üstünden kalkış).
- **(11)** "senin önerin nedir sadece simülasyonda oluşan bu hata için?"
  - Gerçek yukarı bakışta kısalma yok, üçüncü bir kaynakla da: ETH3D ceiling_1 (gerçek bir tavana ~+34°) ölçek 0,944;
    aşağı bakan sofa_1 0,918, table_3 0,980 (`data\araclar\simulasyon\eth3d_olcek.py`; gerçek derinlik yok, gerçek
    yol var: pencerede derinlik ve yer değişimi aynı ölçekte).
  - Çizimin nedeni bulunamadı. Elenenler: kenar basamakları, karanlık, en-boy oranı, algılayıcı gürültüsü, ince yüzey
    dokusu (`cizim_deneme.py`, `cizim_oran.py`, `cizim_doku.py`). Çizimlerimiz çok pürüzsüz (8 × 8 blokta sapma
    0,06–0,23; ICL 1,4–2,0; TUM 3,8), ama doku ve gürültü eklemek kısalmayı gidermedi. ICL'nin pozlarını sahneye
    oturtup aynı pozda karşılaştırma denendi; ICP hizalaması tutmadı (`ayni_poz.py`).
  - Önerim yanıtta (çapalardan ölçek taşıma, simülasyonda açık bir ayar olarak; gerçek veride sınanır).
- **(12)** "bu sorun nested'ın simülasyon ortamındaki yanlış ölçümünden kaynaklanıyor olabilir mi? bunun tespit et,
  test et. net bir cevap alalım ondan sonra (a) ve (b) onayını bana tekrar sor. ayrıca gerçekleştirdiğimiz testlerin
  hepsini yanlış kabul edip baştan test gerçekleştir çünkü nested sim ortamını doğru ölçmüyordu."
  - Nested'in dönüş hatası (zincirin yön denetimi gibi, sınır 5°), 3 karelik pencerelerde, ortanca / %90 ve 5°'yi
    aşan pencere:

    | Kaynak | Aşağı | Düz | Yukarı |
    |---|---|---|---|
    | Bizim simülasyon | 0,40 / 0,53°, %0 | 0,46 / 1,35°, %0 | +20°: 0,81 / 3,95°; yukarının %6'sı > 5° |
    | ICL'nin kendi görüntüleri | 0,27 / 0,94°, %0 | 0,21 / 0,97°, %0 | 0,15 / 0,42°, %0 |
    | TUM (gerçek; +8…+18°) | 0,83 / 2,35°, %0 | 0,97 / 1,78°, %0 | 1,03 / 2,05°, %0 |
    | ETH3D ceiling_1 (gerçek tavan, +34°) | — | — | 1,64 / 4,64°, %8 > 5° |

  - Yanıt: kısmen. Simülasyondaki kısalma çizimden; ama tavana bakan gerçek görüntüde de dönüş hatası zaman zaman
    5°'yi aşıyor. Yanlış "IMU şüpheli" alarmı gerçek uçuşta da olabilir; +20°'de gerçekte daha seyrek olması
    beklenir (TUM'un +18°'ye kadar yukarı bakışında hiç yok).
  - (a) ve (b) sahibine yeniden soruldu.
  - **Bütün simülasyon testleri baştan yapılacak** (sahibinin isteği): Nested'li koşuların sonuçları geçersiz sayılır;
    simülasyon düzeltildikten sonra (11) 7b, 7c ve 7d'nin koşuları yinelenir. İdeal algının koşuları Nested'e bağlı
    değil, ama onlar da yinelenecek.

## Sahibin kararları (2026-12-15)

- **(11)** "11'i onaylıyorum". Uygulandı: ölçek çapalardan taşınıyor ([OLCEK](bilesenler/OLCEK.md), madde 7).
  - Ayar: istasyonun `Settings.carry`; canlı hatta kapalı, simülasyonda açık (`kasif.sim.run`); veri testinde
    `--tasima`.
  - Nasıl: her pencerenin çarpanı, penceredeki çapaların derinliğinin kendi pencerelerindeki (ölçeklenmiş)
    derinliklerine oranından. ToF'un kabul edilen ölçümü taşınan ölçeğin hatasını ölçer; hataların ortancası her yeni
    karenin dayanağını en çok %2 düzeltir. Dayanak yoksa (yeni parça) eski ToF çarpanı.
  - Birim testleri (`test_scale.py`, beşi yeni): pencerenin ölçeği içeriğine bağlı bir motorla (simülasyondaki gibi)
    iki 360 taramada taşımasız zincirde kimi bakış %15'ten çok yanlış; taşımayla ikinci turda her bakış gerçeğe %3
    içinde, zincir kopmuyor.
  - Kapı (hızlı): 615 test geçti, kapsam %94,74 (`data\araclar\simulasyon\kapi_tasima2.log`). Commit `5e086e3` (ilk
    sürüm).
  - **İlk sınamalar ve düzeltme (2026-12-15 akşam):**
    - İlk Nested taraması (20°/s) taşımayla uçtan uca sorunsuz: tek parça, emniyet olayı yok, harita %90 30 cm (eski
      koşularda 41–49). Yukarı bakışın derinlik oranı 0,74–0,76'dan 0,93'e çıktı.
    - Ama üç taramada da (10, 20, 30°/s) 136° yönünde yukarıdan düze geçişte ölçek birden %20–35 düştü ve taramanın
      sonuna dek toparlanmadı (0,65–0,85).
    - Teşhis (`data\araclar\simulasyon\ic_tutarlilik.py`, sonuç `data\analiz\ic_tutarlilik\`): karışık ve tek
      bakışlı 56 pencerede Nested kareleri birbirine göre çoğunlukla tutarlı (yeni / çapalar ortanca 0,994–1,008),
      ama 2 pencere bozuk (biri 0,71). Simülasyonun kamerasında dikey görüş 41°: zemini yalnız aşağı bakış görüyor.
    - Oynatma (`tasima_tekrar.py`; aynı bakışlarla zincir yeniden): düşüş aynen üredi, o pencerede yeni kare
      çapalarından %30 kısa. Hafızalı yavaş düzeltme (son 15 hatanın ortancası, kare başına %2) hatayı
      kapatamıyordu: eski "doğru" ölçümler düzeltmeyi bastırıyordu.
    - Düzeltme: ToF'un kabul edilen ölçümü karenin dayanağını hatanın yarısı kadar (en çok %20) düzeltiyor
      ([OLCEK](bilesenler/OLCEK.md), madde 7). Aynı oynatmada bozuk pencereden 4 karede 0,9'a dönüş; 30°/s'de
      taramanın geri kalanı 0,92–0,98 (%10'luk sınırla 9 kare, 0,81–0,94).
    - ToF 0,1 m adımla okuduğu için derinliğin yüksekliği okumanın ±5 cm'si içindeyse düzeltme yok: ideal algıyla
      kutu odada yuvarlamanın payı ölçeği %2 kaydırıyor, haritanın hatası 1 cm'den 3,3 cm'ye çıkıyordu (kapı
      `kapi_tasima3.log`). Ölçeğin kalan hatası ToF'un adımı kadar (1,2 m'de en çok %4).
    - Kapı (hızlı): 616 test geçti, kapsam %94,73 (`kapi_tasima4.log`).
    - Denenip bırakılanlar: bakışa göre ToF kestirimine çekmek (Nested'in ham ölçeği penceredeki öbür karelere de
      bağlı: düz bakış aşağıdan gelince 0,91, yukarıdan gelince 0,66) ve yeni karenin ölçeğini çapalarla örtüşmeden
      bulmak (bozuk pencerede pozu da şaşıyor, düzeltmedi).
    - Kuyruk keşiflerden önce durduruldu; yarıda kalan `20261215_195435` geçersiz. İlk sürümle yapılan taramalar
      (`20261215_194645`, `_194827`, `_194945`, `_195143`, `_195316`) de geçersiz; yinelenecek.
  - Sırada: bütün simülasyon testleri baştan (7b, 7c, 7d; Nested ve ideal) ve gerçek veride sınama (veri setleri).
    Sonuç sahibine hatırlatılır ("Hatırlatmalar"). Sıra `data\araclar\simulasyon\yeniden_kosu.sh`'ta: 5 tarama, 6
    keşif, sonra veri testi A (`--zincir --olcek`) ve B (aynısı, `--tasima`); günlükler `yeniden_kosu\`, akış
    `sira.log`. İnceleme: `tasima_karsilastir.py KOŞU ...` (simülasyon, eğime göre) ve
    `tasima_veri_karsilastir.py A B` (veri setleri).
- **(12)** Sahibi baştan ve sade bir anlatım istedi ("12. Maddeyi 7 yasindaymisim gibi bastan anlatir misin");
  yazışmada anlatıldı. Sonra sahibinin kararı: "12a'yı onaylıyorum ancak 12b'de tavanı atlama fikrini beğenmedim."
  - (a) onaylandı: zincir dışı "dur" 30 s'de düzelmezse otopilot bırakır (uygulanmıştı). 30°/s taramada çalıştı: IMU
    alarmında kilitlenmedi, "emniyet durdurdu: imu" ile bitti (`20261215_204644`).
  - (b) önerildiği gibi (sınama geçince tarama yukarı bakışı atlayarak sürer) uygulanmaz. Claude'un seçenek önerisi
    (sahibine soruldu): sınama geçince aynı yukarı bakış bir kez yeniden denenir; yine tutmazsa o yön "yeniden
    bakılacak" listesine girer, tavan atlanmaz.
- **Sunum:** sahibi projeyi pazartesi (2026-12-21) sunacak; projenin durumunu sordu (yanıt yazışmada).
- **Bütün simülasyon koşuları baştan** (ölçek taşımanın son hâliyle; `data\araclar\simulasyon\yeniden_kosu\`, akış
  `sira.log`):
  - ICL'de tarama, Nested: 10, 20, 30°/s'de harita hatası ortanca 6,3–6,4 cm, %90 18–20 cm (eski koşularda 10–12
    ve 41–49 cm). Derinliğin gerçeğe oranı (20°/s) aşağı 0,95, düz 0,96, yukarı 0,97 (eskisi 0,92 / 0,81–0,93 /
    0,74–0,76). İdeal algı: ICL'de 0,1 cm, kutu odada 0,0 cm.
  - Keşif, ICL, Nested: 360 ve curious kipi ilk taramadan sonra ikinci durak bulamadı (27,5 m²; harita 7,8–8,0 cm).
  - Keşif, ICL, ideal algı, 360 kipi: 3 durak, 2,2 m yol, sonra "dönüş yolu bulunamadı"; harita hatası ortanca
    13 cm (ideal algıda olmamalı; incelenecek).
  - Oturum kapanınca curious kipinin ideal keşfinde durdu; kalanı `yeniden_kosu_devam.sh` ile sürdü: ICL curious
    ideal ve iki odada 360 ideal bitti. Sahibinin isteğiyle ("bu testleri bu gece yapalım şuan çıkmam lazım") 21:12'de
    durduruldu; iki odada curious ideal yarıda kaldı. **Gece koşulacak:** `data\araclar\simulasyon\yeniden_kosu_gece.sh`
    (iki odada curious ideal, veri testleri A ve B).

## Sahibin kararları (2026-12-16)

- **Keşfin iki sorunu:** "bir an önce analiz et, sorun bul ve çöz". Teşhis (`data\araclar\simulasyon\kesif_teshis.py`,
  koşular `data\simulasyon\kosular\teshis_*`):
  - **İdeal algıda 13 cm ve "dönüş yolu bulunamadı"** iki ayrı hataydı:
    - Sanal drone verilen başlangıç dizisini kopyalamadan konumu olarak kullanıyordu; dizi uçarken değişiyordu.
      Rapor haritayı drone'un son yerine göre ölçüyordu: keşiflerde harita hatası şişkin çıkıyordu (yerinde
      taramalar etkilenmedi). Pozlar ve derinlik gerçeğe eşitti. Düzeltildi (drone konumunu kopyalar); gerçek hata
      ortanca 3,3 cm.
    - Başlangıcın hücresi haritada engelden yatayda 0,70 m görünüyordu (0,2 m'lik ızgara ve küp payı; gerçekte
      ~0,9 m): 0,8 m kuralı yüzünden başlangıca yol yoktu. Artık yol başlangıca ulaşılabilen en yakın güvenli hücrede
      biter ("başlangıcın 0,2 m yakınına dönüldü").
    - Eşyanın zemin sanılması bu koşularda olmadı: eşyanın üstündeki bütün ToF ölçümleri reddedildi.
  - **Nested'le ikinci durak yok:** planlayıcıda hata değil. ICL odasında drone'un bölgesi uçuş yüksekliğinde
    neredeyse her yanından kapalı; ideal algıda bile en iyi aday 1,04 m² gösteriyor (eşik 1 m²). Nested'in haritasında
    dolu hücrelerin %23'ü sahte (gerçek yüzeye 30 cm'den uzak), duvarların iç yüzünde 20–40 cm; kalan aralıkları
    kapatıyor, en iyi aday 0,0 m². Seçenekler sahibine soruldu ("en az 2 kare" şartı, sahne).
  - Simülasyonun ToF'u artık kameranın 2,3 cm altından ölçüyor (gerçek drone gibi). Rapor haritayı ilk anahtar karenin
    gerçek yerine oturtuyor (başlangıç yerine değil).
  - Kapı (hızlı): 618 test geçti (`data\araclar\simulasyon\kapi_kesif2.log`).
  - [x] İncelemenin (`kasif.sim.analysis`) ideal koşularda konum ve adım hatası sütunları anlamsızdı (metrelerce;
    Nested koşularında doğru). Nedeni yukarıdaki başlangıç dizisi hatasıymış: 2026-12-16 akşamki ideal koşuda
    (`20261216_194728`) adım ve yer hatası ~1e-16 m. Eski ideal koşuların `kareler.csv`'leri bozuk: incelemede
    (`--analiz`) yalnız 2026-12-16 akşamından sonraki koşular verilmeli.
- **Görselleştirme:** onaylandı. Harita, haritalama süreci, drone'un gördüğü sanal duvarlar; simülasyondan ve veri
  setlerinin kayıtlarından. Veri setlerinin son haritası gaussian splatting'le (canlıda değil). "videoya benden onay
  almadan başlama".
- **12b:** "onaylıyorum yeniden bakışta kamera biraz daha aşağı baksın (örn +20 dereceyse +10 dereceye düşsün) hala
  IMU geçmezse o zaman oradaki tavanı atlarız."
- **Testler:** uzun veri testleri akşam; 10 dakikalık iki odalı keşif yukarıdakilerden sonra.
- **Uçuş testi:** sahibi en az bir uçuş istiyor (yeni kurallarla, yavaş dönüşlü, tam otonom), önce simülasyonda
  mükemmelleştirilmiş olarak; "sürekli in kalk debug yapamayız". Yanıt yazışmada.
- **Soru:** Visual Studio'daki "agent" ve Claude'un IDE eklentisi (yanıt yazışmada).
- **İndirme onayı:** "devam et gaussian splatting için indirme onayını veriyorum" (gsplat 1.5.3 ve yardımcıları,
  ~7,3 MB, PyPI). Sahibi bir arka plan işini (hızlı kapı) yanlışlıkla durdurdu; yeniden başlatıldı.

## Sahibin kararları (2026-12-17)

- **Eğilme kuralının yerine düzleme uzaklık ("halı yolu"; 6h):** "şuan yapmamız gereken başka bir iş var mı? acelesi
  olan vs? yoksa halı yolu önerini şimdiden uygula pazartesiyi beklememizi gerektirecek bir şey var mı? yoksa şimdi
  başla, varsa açıkla." Bekletecek bir neden yok: sunum hazır, iş dalda kalır, `main`'e kapıdan ve incelemeden sonra.
  Zemin yüksekliği düzleme uzaklıkla ölçülür; eğilme kuralı (`a728edf`) kalkar.
- **Taşıma gerçek uçuşta da açık (3b):** "evet gerçek uçuşta da açılsın. ama ilk bayrağın doğru olduğundan emin olmak
  için elimizden gelen her önlemi almalıyız. eğer ki mesafe gözü yeri her gördüğünde bayrak doğru şekilde
  hesaplanabiliyorsa, periyodik olarak (periyotları birbirine çok yakın tutmadan yapalım çünkü sürekli yere bakıp bakıp
  durmak çok vakit kaybettirir.) yere bakalım ve bayrağı sürekli güncelliyerek devam edelim."
- **Soru 3 onaylandı:** düzeltme sabiti yok, eğim çapası kapalı. "masa testini de diğer yapılacaklar
  hatırlatılıcaklara ekle": "Sahibin açık işleri" 7.
- **Sorular:** sırada kalan işler ve ultrareview'a hazırlık (yanıt yazışmada; aşağıda, "Gündüz çalışması").

## Gündüz çalışması (2026-12-17)

Kararların uygulaması (dalda commit'li) ve sınaması. Betikler, günlükler ve kodun iki anlık kopyası
`data\araclar\hali_yolu_20261217\` (`hali_yolu.sh`, `tasima_onlem.sh`, özetler `hali_yolu_ozet.py`, `t2_ozet.py`).
Simülasyonun sayıları yalnız fikir verir.

- **Halı yolu** (`d6f46e9`): zemin yüksekliği, en alçak kalabalık düzeyin noktalarına uydurulan düzleme dik uzaklık
  (`scale.floor_height`, `WIDE_M` 15 cm, `TIGHT_M` 3 cm); eğilme kuralı (`a728edf`) geri alındı. Birim testte eğim 3°
  kayıkken zemin 1,199 m (gerçek 1,2; eski izdüşüm 1,140). Simülasyon: tarama ×10 ideal temiz (gece 4/10'da hiç ToF
  ölçümü yoktu, şimdi hepsinde 1–2); curious ×3 ideal temiz, düzeltme yok (16–17 kabul edilen ölçüm); ICL 360 Nested
  ×2: harita 6,4 / 5,4 cm (gece kuralla 7,7 / 6,5). 31 Ekim (taşımasız): yapı aynı (101 anahtar kare, 2 parça,
  14 döngü, ölçek 1,1728), zemin ölçümü 58 → 74, ToF/zemin MAD 0,066.
- **Taşıma gerçek uçuşta, ilk bayrakla** (`84873cf`): `station.Settings.carry` açık. Ölçek ToF'la doğrulanana dek
  (`Scale.ready`: art arda 3 ölçüm adımın içinde) harita çizilmez; o ana dek düzeltme hatanın tamamı (en çok %50) ve
  bütün dayanaklara. ToF 10 anahtar karedir yoksa beklenmez. `Status.scale_ready`, `Status.scale_age_ms`. Otopilot
  ilk taramadan önce yere bakar (`_settle`, 45°'de bir, en çok bir tur). Öğüt: "kamerayı yere eğ"; doğrulandıktan sonra
  60 s ToF ölçümü yoksa "ölçek tazelenmeli" (`advisor.SCALE_STALE_MS`, başlangıç değeri).
  - Simülasyon: tarama ×5 ideal temiz (5–6 ToF ölçümü); curious ×2 ideal temiz, ölçek 2 bakışta, 4. anahtar karede
    hazır (~6 s); ICL 360 Nested ×2: 3 bakışta, 5. karede hazır (~10 s), harita 5,2 / 6,0 cm, tek parça, aşağı
    bakışın derinlik oranı 0,95 → 0,99 (ilk bayrağın tam düzeltmesi).
  - 31 Ekim (kendi uçuşumuzda taşımanın ilk sınaması): yapı aynı (101 anahtar kare, 2 parça, 14 döngü). ToF/zemin
    ortanca 1,002, MAD 0,032 (taşımasız 1,009 ve 0,066: iki kat sıkı). Ölçek 8. anahtar karede hazır: ilk 7 kare
    çizilmedi (elle uçuş; pilot başta yere bakmamıştı).
- **Soru 3, yeni sayılar:** kuralsız ölçümle 31 Ekim'de 75 zemin ölçümü; kameraya bağlı x +1,15°, y +0,75° (gece 58
  ölçümle +0,90°, +0,94°). x yöne göre −0,3° ile +1,8° arasında oynuyor (kalan saçılma 1,8°): sabit montaj farkı gibi
  değil; y tutarlı ama tahtanın ters işaretinde. Karar değişmedi; masa testi ("Sahibin açık işleri" 7) kesin cevabı
  verir.
- **Tam kapı** (`84873cf`; `kapi_tam.log`): 680 testin 678'i geçti, kapsam %96,06. Kalanlar: motorun yeniden
  başlaması 10,7 s (eşik 10 s; kurulum 8,7 s; önceki kapılarda kabul edilen ortama bağlı aşım) ve curious keşfinin
  simülasyon testi: otopilot günlüğünün ilk olayını keşif sanıyordu, artık ilk olay ölçek bakışı. Test düzeltildi, tek
  başına geçti (226 s).
- **Pazartesi sunumu:** `sunum\PROJE.html`'de taşımanın "karar bekliyor" cümleleri ve test sayısı güncellendi, PDF
  yeniden üretildi.
- **Ultrareview** (sahibinin sorusu): resmi belgeye göre yerel depodan inceleme "for a full clone, the bundle includes
  your repository history across all branches" (code.claude.com, claude-code-on-the-web). Asıl deponun geçmişinde 1.0'dan
  kalma oda görüntüleri var: bu depodan çalıştırılmaz. Ayrıca dalın farkı 90 dosya, ~10.500 satır; ultrareview'un
  varsayılan sınırı 500 dosya ve 8.000 satır. Yollar: yerel `/code-review` (bulut yok) ya da public kopyanın süzgeciyle
  ayrı bir kopyada, fark iki parçaya bölünerek ultrareview.
  - **Sahibinin kararları:** "1.0'a codereview atmaya gerek [yok], sadece 2.0'ın olduğu bir kopya hazırla." Sonra
    (Faz 0–6 neden dışarıda diye sorunca): "sadece bugünkü halini inceleyelim şuan çalışan code-base'de ne varsa o
    review edilir eski halini review etmenin bir anlamı yok." Bu yüzden ilk hazırlanan kopya (süzülmüş geçmişle, yalnız
    13 Aralık'tan beri değişenler) silindi.
  - **Kopya:** `C:\Projects\Kasif_inceleme\grup1`, `grup2`, `grup3`; her biri geçmişsiz, iki commit'lik ayrı bir depo
    (yapılışı AGENTS'ta, "Bulutta kod incelemesi"; betik `data\araclar\hali_yolu_20261217\grup_kur.sh`). Ağaç dalın
    `1e2850f` hâli. Denetim: kodun 94 dosyasının (src, scripts, köprü) her biri tam bir grupta; görseller yalnız
    `2.0/docs/sunum/gorsel/`'deki 7 görsel (simülasyon, TUM, EuRoC, ICL); gizli dosya ve 1.0 yok; uzak depo yok; yazar
    yapay.
  - **Gruplar:** 1, algılama ve konum (motor, Nested, kare seçici, zincir, ölçek, döngü kapama, harita, kayıt): 21
    dosya, 5.125 satır. 2, istasyon, emniyet, otopilot, planlayıcı, köprü (Kotlin dahil): 35 dosya, 6.560 satır. 3, veri
    setleri, ölçüm, kalibrasyon, simülasyon, görselleştirme, betikler: 38 dosya, 6.560 satır. Testler (~11.600 satır)
    ve belgeler dışarıda; testler istenirse iki grup daha (ücretli).
  - **Çalıştırma (sahibi):** her klasörde ayrı bir oturum; `grupN` klasöründe `/code-review ultra taban-N`. Üç koşu,
    3 ücretsiz hakkın hepsi. Bulgular bu çalışma kopyasında düzeltilir; kopyalarda iş yapılmaz, inceleme bitince
    silinebilir.
  - **Sahibi ultrareview'dan vazgeçti:** "ultrareviewdan vazgeçtim sen buradan high review den devam et". Kopyalar
    silindi; `C:\Projects\Kasif_inceleme` boş klasör olarak kaldı (başka bir süreç tutuyordu), elle silinebilir.
    Gerekirse `grup_kur.sh` yeniden kurar.
- **Yerel inceleme** (`/code-review high`; dalın `main`'e göre farkı, güvenlikle ilgili dosyalar satır satır; büyük
  simülasyon, görselleştirme ve Gaussian splatting dosyalarına yalnız göz atıldı). Altı bulgu, sahibinin onayıyla
  ("evet, altısını da düzelt") hepsi düzeltildi:
  1. Planlayıcı: başlangıç kesitin (8 m) dışındaysa kenara kırpılıyordu; dönüş süresi kenardan ölçülüyor, dönüş yolu
     kenarda bitiyordu. `survey(..., reach=home)`: kesit başlangıcı 1 m payla kapsar.
  2. İlk bayrak: ToF okuyup ölçek hiç doğrulanmazsa harita hiç çizilmiyor, otopilot haritasız taramayı sürdürüyordu.
     Doğrulanmamış ölçekle çizmek yerine (sahibinin ilk bayrak kuralı): bir turluk ölçek bakışından sonra ToF okuyor
     ama ölçek doğrulanmadıysa otopilot görevi başlatmaz, "ölçek doğrulanamadı" deyip bırakır. ToF yoksa tarama sürer.
     Elle uçuşta öğüt "kamerayı yere eğ" der (harita yine çizilmez).
  3. Barometre tanığı: zemin görünmeyen okumalar hafızayı değiştiriyordu (ilk okuma "zemin" oluyordu), kabul edilen
     ilk fark iki kez sayılıyordu. Zemin görünmeyen okuma artık tanığa gelmez; ölçüm bir kez girer; bekleyen uzun okuma
     yalnız uzun okumaların listesinde (masadan kalkışta sıfırlama ve yükseklik çapasının "unut"u korunuyor).
  4. Otopilot: dönüşte zaman sınırı yoktu. Kalan açının en yüksek hızla süresinin 2 katı + 5 s etkin sürede bitmezse
     `StuckError`: otopilot nedeniyle bırakır ("dur"da beklenen süre sayılmaz). Yolda ilerleme (`_go`) harita geride
     kalınca bilerek bekliyor; ona aynı sınır konmadı.
  5. Öğüt: otonom kipte de "kamerayı yere eğ" diyordu. Bekçi kipi öğüde verir; otonomda "otopilot yere bakıyor",
     tazeleme öğüdü yok.
  6. Ölçüm kipi: ToF'suz eski kayıtlarda ilk 10 anahtar kare çizilmiyordu. Kayıtta ToF yoksa (`recorded_tof`) ölçek ve
     ilk bayrak kullanılmaz.
  Birim testleri ve belgeler (PLANLAYICI, OTOPILOT, OLCEK, UYARI, ISTASYON) güncellendi. Tam kapı
  (`data\araclar\hali_yolu_20261217\kapi_tam_inceleme.log`): 689 testin 688'i geçti, kapsam %96,06; kalan tek test
  ortama bağlı yeniden başlama süresi (11,0 s; kurulum 8,9 s).

## Sahibin kararları (2026-12-17 akşam)

- **Sunuma "simülasyonun yakaladığı hata" kutusu:** "gerek yok" (hatanın ne olduğu yazışmada açıklandı).
- **Simülasyonlu istasyon (yeni iş, en önce):** sahibi simülasyonda kendisi uçup sistemi öğrenmek istiyor ("nasıl ki
  f-16, f-15, f35 pilotları ayrı ayrı eğitimden geçiyorsa benimde sistemi kullanmayı öğrenmem lazım"). İstekler:
  1. 5 test odası; oyun gibi oda seçilir, kalkış noktasını sahibi seçer.
  2. Elle uçuş ve otopilot arasında geçiş; otopilotun iki kipi: tarama (`6_sim_icl_tarama_3b.mp4` gibi) ve keşif
     (`5_sim_iki_oda_kesif_3b.mp4` gibi). Gerçek uçuştaymış gibi haritalama.
  3. Mevcut istasyonun üstüne kurulur (2.0'ın istasyonu, `kasif.panel`); elle ya da otonom, haritanın durumunu
     gösteren bir pencere eklenir (`5_sim_iki_oda_kesif_3b.mp4`'teki gibi).
  4. Simülasyon istasyona tümleşik: istasyon açılınca sol üst köşede "sim kipi" (DJI'ın kendi simülatöründen
     bağımsız). Açılınca görüntü penceresine simülasyonun görüntüsü gelir; açıldıktan sonra istasyon kapatılıp açılana
     dek kapatılamaz; uçuş sırasında sim kipine geçmek kesinlikle yasak.
- **Sahte engeller (6f, soru 9, 6g):** "kesinlikle hemen yeni sim istasyonu oluşturulduktan sonra sim yardımıyla
  çözülmesi gerekiyor". Sahibinin görüşü: nedeninin çoğu verinin istasyonun beklediği gibi gelmemesi (ani dönüşler,
  yalnız yere bakarak hareket vb.); bunu sınamak için yakında bir test uçuşu yapacak.
- **Yarı otonom elle uçuş:** istasyon gerçek uçuşa hazır olmalı ve pilotu yönlendirmeli ("yavaşla", "yavaş dön",
  "zincir koptu, son konuma dön" …). Daha iyisi: "drone bana nereye gitmemi istediğini söyleyecek ve ben (manuel pilot)
  gideceğim ardından drone kendisi aşağı, ileri ve yukarı bakma sağa sola dönme işlevlerini kendisi gerçekleştirecek
  (yani manuel mod bile yarı otonom olmalı çünkü verinin kalitesi bizim için çok kritik)".
- **Faz 7'nin kalanı:** "kesinlikle katılıyorum bunu da yapılacaklarda ekle" (iki kipin karşılaştırması, doğal dokulu
  çok odalı sahne, hızın etkisi, rapor, sunum ve kapı).
- **Köprü:** "poco laptopa bağlı kurulumu gerçekleştir ve gerekli testleri yap." Köprü 3.0.0 POCO X3 Pro'ya kuruldu
  (2026-12-17 20:15; 2.0.1'in üstüne, `adb install -r`). USB üzerinden el sıkışma (`adb forward`) köprünün G1 kuralıyla
  reddedildi ("yerel ağdan gelmeyen bağlantı"; bilerek, gevşetilmedi). Telefon ve bilgisayar ayrı ağlardaydı
  (10.190.153.x ve 10.196.72.x): el sıkışma, bilgisayar telefonun hotspot'una bağlanınca denenecek; drone ve kumanda
  açıkken görüntü, telemetri ve gimbal komutu da. Betik: `data\araclar\hali_yolu_20261217\masa_testi.py`.
- **İlk gerçek otonom uçuş pazartesiden önce** (sahibinin isteği), simülasyonda eğitimden sonra. Claude'un önerisi: ilk
  uçuş yerinde 360 tarama (simde en çok sınanan iş). Sahibinin sonraki kararı: otonom keşfi de isterse yapar, yazılımda
  kilit yok (aşağıda, "ikinci tur"; AGENTS, "Uçuş").
- **Küçük kararlar** (poz grafiğinin döngüsüz çözülmesi, "ölçek tazelenmeli"nin 60 s'si, kalkış tahtasının ilk
  bayrağa tanıklığı) ve "dürüst not": sahibi basitçe açıklanmasını istedi (yanıt yazışmada).
- **İstasyonun bugünkü hâli gösterildi** (sahibinin isteği): simülasyonla açılıp iki ekran görüntüsü yollandı (iki oda,
  otopilot 360; Nested'le zincir bir kez koptu, bekçi "dur" dedi, otopilot bilinen bakışlara döndü). Araç
  `data\araclar\hali_yolu_20261217\istasyon_goster.py`.

## Sahibin kararları (2026-12-17 akşam, ikinci tur)

- **İstasyonu kendisi açacak** ("ben görmedim? nasıl açacağımı gösterirsen sen çalışırken ben arka planda kendim onunla
  uğraşabilirim"): komutlar yazışmada (`scripts\simulasyon.py --sahne iki_oda`, sonra `scripts\istasyon.py --canli
  127.0.0.1`; asıl klasörün 2.0'ında). İstasyon açıkken ekran kartı onda: Claude bu sırada Nested'li test koşmaz.
- **Simülasyonun yakaladığı hatanın açıklaması:** onaylandı.
- **Klavyeyle komut gerçek uçuşta da:** "gerçek uçuşta da klavyeden komut verilebilmeli 1.0'da olduğu gibi".
- **Köprü USB'den de bağlansın:** "usb üzerinden bağlanmayı kabul etsin o kadarına gerek yok". G1 değişti: özel ağdaki
  aynı alt ağın yanında telefonun içinden (127/8, `adb forward`) gelen bağlantı da kabul edilir; kimlik doğrulaması her
  durumda gerekir ([KOPRU](bilesenler/KOPRU.md)).
- **Sahte engeller:** "hem veri sıkıntılı hem de harita da bir sorun var gibi gözüküyor" (gerçek veride %75, simde %23).
  Önce haritanın kuralı simle düzeltilir, sonra hem veri setiyle hem gerçek uçuş verisiyle sınanır.
- **Kalite önce:** "pazartesiden önce bitirme hedefi seni kaliteden ödün vermeye itmesin her zaman tam ve doğru çözümü
  uygula kısa yola sapıp kaliteden ödün verme" (AGENTS, "Kalite önce").
- **Otonom keşif için kilit yok:** "otonom keşfi ben istersem yaparım ancak yarı-otonomda da belirttiğin gibi çubuklara
  dokunulduğunda kontrol bana geçer. drone'a herhangi bir kilit koyma" (AGENTS, "Uçuş" güncellendi).
- **Poz grafiğinin döngü beklemeden çözülmesi:** Claude'un önerisi onaylandı: yeni simle denenip karar verilecek.
- **"Ölçek tazelenmeli" 60 s:** "tamam", ama ileti daha bilgilendirici olacak ("bir an yere bak, ölçek tazelenmeli"
  gibi).
- **Eksik inceleme:** göz atılan yerler (simülasyon, görselleştirme, Gaussian splatting, testler) de ayrıntılı
  incelenecek, "eksik bir yer kalmasın".
- **DURUM'un temizliği:** "yapılmış olanları silme ama yapıldı diye işaretle … kim tarafından ne zaman yapıldı
  şeklinde"; daha iyi öneriye açık.
- **Simülasyonlu istasyon:** "evet başla" (klavyeyle elle uçuş, 5 oda).

## Sahibin kararları (2026-12-18)

Sahibinin sözleri aynen; sonraki iş "Şimdi sıradaki (2026-12-18 akşam)"de.

- **Haritalama düğmesi** (Claude'un otomatik kalkış kuralının yerine): "onun yerine istasyona haritalamaya başla diye
  bir buton verebilirsin gerçek uçuşta da işe yarar, haritalamaya başlamak istediğim konuma gidene kadar gereksiz
  veri kaydetmemiş olur, istediğim zaman başlatıp durdurabileceğim bir buton olsa daha iyi olur gibi".
  - [x] Yapıldı (Claude, 2026-12-18; `2651c63`).
  - Claude'un iki eki yanıtta açıklandı; sahibi itiraz etmedi:
    - yerde basılınca harita kalkış bitince başlar;
    - durdurup başka yerde başlatınca yeni kısım bilinen bir yeri görünce bağlanır.
- **Sorun büyük oranda veride; sentetik sahnelerden kurtul; zincir kuralı değişmesin:** "ICL ile test ettim dediğin
  gibi bu sorun yaşanmıyor, sorun büyük oranda veride, o yüzden ICL gibi başka veri setleri bul ya da üret. şuanki
  oluşturduğumuz haritalardan kurtul hiçbir işe yaramıyorlar. zincir kuralını şidilik değiştirmeye gerek yok."
  - "Haritalar": sentetik sahneler (kutu oda, iki oda, doğal dokulu ev, eşyalı büyük oda).
  - Bu karar sabahki soruyu da yanıtlıyor: "kutu ve iki oda 'zor oda' olarak mı kalsın?"
- **Haritanın güncellenmesi:** "haritanın sürekli güncellenmesi gerek veya sürekli olmasa da belli bir oranda
  güncellenme şart çünkü uzaktan gördüğü bir cismi haritaya arkası da doluymuş gibi çizebiliyor (ICL'deki kanepenin
  arkası) ki bu o açıdan bakıldığında doğru bir karar sorun değil ancak ardından yanına gidip tekrar taradığında
  önceden çizdiği küpleri "aa burası boşmuş diyip güncellemiyor"." Kalıcı kural olarak AGENTS'a ("Haritalama").
- **Gerçek uçuş:** "gerçek uçuş testi gerçekleştirmek istiyorum bir an önce bugün hava çok güzel, bir an önce gerekli
  işlevleri gerçekleştir ki gerçek uçuş testini yapabileyim."
- **Devir:** "kullanımın bitmek üzere artık seninle kullanımını salı yenilene kadar devam edemeyiz. DEVİR işlevi
  gerçekleştireceğiz … DÜZGÜN ve MÜKEMMEL bir DEVİR istiyorum. yapılmış, yapılacak ve yarım kalmış vb. her işi not
  etmeni istiyorum. bana bir de DEVİR alacak model için prompt hazırlamanı istiyorum."
  - İstem "Devir"in altında.
- **Daha önce, aynı gün:**
  - Tarama, Keşif, 360 ve curious'un ne işe yaradığı soruldu (yanıtta açıklandı).
  - Deneme hatası bildirildi (Claude'un deneme betiğinde `if __name__ == "__main__"` koruması yoktu; düzeltildi).
  - Arka duvar gözlemi (ölçümü eski listede, 3).

## Gündüz çalışması (2026-12-18)

Claude Opus 5.5, ikinci hesap; dal `claude/kasif-project-continuation-feb56e`.

**Yapılanlar** (commit'ler sırayla; hepsi dalda):
- `4d520fe`: pencere, klavye ve oturum testleri (`test_panel`, `test_manual`, `test_session`). Sim oturumunun
  entegrasyon testi (`tests\integration\test_sim_station.py`, ideal algı, ekran kartısız).
- **Uçtan uca deneme:** `data\araclar\sim_istasyonu_20261217\sim_istasyon_dene.py`.
  - İlk koşuda Windows'un spawn'ı betiği yeniden çalıştırdı: ikinci pencere açıldı, Nested yüklenmedi. Betiğe
    `if __name__ == "__main__"` eklendi; `scripts\istasyon.py`'de zaten vardı.
  - Tuşlar artık odak çalınmadan doğrudan işleyicilere gidiyor.
- `d77d042`:
  - **3B harita penceresi:** `kasif.view3d.Live`, kendi iş parçacığında Filament; fareyle döner. `--ciz3b` de aynı
    çiziciyi kullanıyor (`kasif.view3d.Renderer`). Ekran kartı testi geçti.
  - **Simde karne:** `kasif.sim.run.Scorecard` (süre, yol, alan, hücrelerin yüzeye uzaklığı, sahte engel %, çarpışma,
    zincir kopması).
  - **İki yeni oda:** `kasif.sim.homes`, `kasif.sim.textures`. Sahibinin kararıyla kaldırılacak.
  - **Klavye:** gimbal komutları en az 1 s arayla. Art arda basışlar gimbali 40°/s döndürüp zinciri koparıyordu (sim
    testinde bulundu).
  - **Ölçek öğüdü:** "kamerayı yere eğ ve yavaşça dön". Yalnız yere bakınca yeni kare alınmıyor, ölçek
    doğrulanmıyordu.
- `3551813`, arka duvar ölçümü: düz duvar kadrajı doldurunca Nested yarı uzaklık görüyor. Ayrıntı eski listede, 3;
  araçlar `data\araclar\arka_duvar_20261218\`.
- `2651c63`, sahibinin oturumlarında zincirin her odada kopması:
  - **Neden:** 7 oturumun 7'sinde ilk parça yerdeki (4 cm) kareyle başladı, kalkıştan sonra koptu. Bekçi "son
    bilinen yere bak" deyip durdu; o yer zeminin dibiydi.
  - **Çözüm:** "Haritalamaya başla/durdur" düğmesi (sahibinin önerisi). Canlı uçuşta kapalı başlar
    (`Settings(mapping=False, airborne=True)`).
  - **Yer koruması:** yerdeki ve kalkıştaki kareler anahtar kare olmaz. Harita yerden 0,5 m'de, dikey hız 0,15
    m/s'nin altına inince başlar.
  - **Kapalıyken:** bekçi tek uyarı verir ("Haritalama kapalı: konum ve engeller izlenmiyor"), öğüt yok. Otopilot
    haritalamayı kendisi açar.
  - Simde yerden kalkışta zincir tek parça kalıyor (entegrasyon testi).
- **Curious keşifte iki odada 3 kopma** (sahibinin ekran görüntüsü; oturum
  `data\simulasyon\istasyon\20261218_125719_595_iki_oda`):
  - **Ne oldu:** kopmalar güneydoğu ve güneybatıdaki düz duvar bakışlarında (0…+20°) oldu.
    - Zincirin "dikey" denetimi 4–6 kare üst üste tutmadı: drone yerinde dönerken Nested'in derinliği yanlış, konum
      adımı dönüşü dikey yer değişimi sanıyor.
    - Şüpheli kareler son üç karelik havuzu doldurup sağlam çapaları düşürdü.
    - Yeni parça kötü bakıştan başladı.
  - **Önerilen (a–d):**
    - a: yer değiştirmemişken şüpheli kare çapa düşürmesin;
    - b: duvara yakın yönlerde bakış aşağıdan;
    - c: yeni parça yalnız zemini gören bakıştan;
    - d: çelişen bakış engel çizmesin, boşluk oyulsun.
  - **Sahibinin kararı:** zincir kuralı şimdilik değişmeyecek, sorun büyük oranda veride.
- Devir notu (bu bölüm, "Sahibin kararları (2026-12-18)", yeni sıra, istem) ve AGENTS'ın "Haritalama" ve "Simülasyon"
  kuralları.

**Sınamalar:**
- Etkilenen modüllerin birim ve entegrasyon testleri geçti: istasyon, emniyet, öğüt, seçici, pencere, oturum, klavye,
  kaynak ve sim istasyonu (127 test). Ekran kartı testleri de geçti: canlı 3B harita, `--ciz3b`.
- **Hızlı kapı geçti** (bu dalın son hâli, `d750423`; ekran kartı ve yavaş testler hariç):
  - 723 test geçti, 23'ü seçilmedi; kapsam %91,76 (eşik %90);
  - ruff, biçim ve mypy (62 kaynak dosya) temiz;
  - günlük `data\araclar\devir_20261218\kapi_hizli.log`.
- Tam kapı çalıştırılmadı (sıradaki ilk iş).
- Bilinen küçük konu: `tests\unit\test_station.py:207`, mypy'de "comparison-overlap". Dosya tek başına
  denetlenince çıkıyor, önceki commit'te de vardı; kapı görmüyorsa sorun değil.

**Yarım kalanlar ve bilinenler:**
- Belgeler güncellenmedi (yeni listede, 5).
- Gerçek drone'la denenmedi: klavye, haritalama düğmesi, USB'den görüntü ve gimbal, 3B pencere.
- Karnenin "hücrelerin yüzeye uzaklığı" 10 cm'lik engel hücreleriyle ölçülüyor (kaba). Anahtar karelerin kesin hataları
  oturum kapanınca `kareler.csv`'de.

**Yerler:**
- Sahibinin sim oturumları (gerçek değerler, izleme, emniyet, elle uçuş, otopilot, `kareler.csv`):
  `data\simulasyon\istasyon\`.
- Görseller ve geçici klasörlerden taşınanlar: `data\araclar\devir_20261218\`.
- Arka duvar deneyleri: `data\araclar\arka_duvar_20261218\`.
- Hızlı kapının günlüğü: `data\araclar\devir_20261218\kapi_hizli.log`.

## Akşam çalışması (2026-12-18)

Claude Opus 5.5, ilk hesap (devralan oturum); dal `claude/droneharitalama-devam-cbdb18`. Amaç: gerçek uçuşa hazırlık.
Günlükler ve betikler `data\araclar\ucus_hazirlik_20261218\`.

**Bulgular:**
- **Uçarken USB olmaz.** Köprü, kumandaya (RC-N1) USB'yle takılı telefonda çalışır; telefonun tek ucu dolu. Drone'lu bütün
  eski kayıtlar Wi-Fi'dan, USB'den olan tek kayıt sahte köprünün. 3.0.1'in USB'si 17 Aralık'ta drone kapalıyken
  denendiği için fark edilmemişti (KOPRU, "Bağlantı yolları").
- **Sanal çubuğun yönleri doğru.** Drone'un kendi uçuş denetleyicisi, DJI'ın simülatöründe iki kez (26 ve 28 Ekim
  kayıtları): yollanan +20°/s dönüş, +0,5 m/s ileri, sağ, yukarı; ölçülen aynı eksende, aynı işarette, öteki eksenler 0.
  Köprüdeki eşleme o günden beri aynı. Klavye için pervane söküp simülatör denemesi şart değil.
- **Kumanda bağlantısı sağlam:** 28 Ekim – 4 Aralık, ~53 dakikalık gerçek uçuşta uçarken FAILSAFE 0 s, bağlantı kalitesi
  100; görüntü 30 kare/s, iki boşluk (7 s ve 2,5 s).
- **Zayıf GPS kilidi** (DJI'ın `BACKUP_COMMUNICATE_FAIL`'i) 2.0 döneminde de var (5 ve 27 Kasım, 2 Aralık). 2.0'ın
  istasyonunda açacak bir yol yoktu: iç mekânda kalkış reddedilebilirdi.
- **Dış mekân provası** (gerçek kayıtlar bugünkü istasyona, Nested ve bekçiyle, gerçek hızda):
  - D (4 Aralık, 210 s), eski kodla: haritaya **tek küp çıkmadı**. Kamera −90°'den birden 0°'ye kalkınca zincir üçüncü
    karede koptu; hat, boş haritanın ilk karesine bağlanmayı bekledi. Ölçek de doğrulanmadı: ufka bakarken zemin yok.
  - C (4 Aralık, 136 s): drone aynı yere bakarak durdu, 3 anahtar kare; harita yok (beklenen).
  - 1 Kasım (301 s; süresinin %93'ünde kamera −25…−55°), yeni kodla: harita 60. ve 92. saniyelerde kendiliğinden baştan başladı. Ölçek eski ölçütle 152. saniyede (33 anahtar kare), yeni ölçütle 136. saniyede (10 anahtar kare) doğrulandı; harita çizildi (180 s'de 73 489 engel küpü). Zincir 166–169. saniyede koptu: uçuş hızlıydı (2,8 m/s'ye kadar; sırada 23–42 kare).
  - D'nin ilk 100 saniyesi, yeni kodla: zincir tek parça kaldı (1 baştan başlama), 49 bilinen konum. Harita yine çizilmedi: kamera ufka bakıyor, zemin kadrajda değil (UCUS_PLANI, "iki altın kural").

**Düzeltmeler** (hepsi testli; düzeltmeler tek tek geri alınınca testler kaldı: 17 bozmanın 17'si yakalandı):
1. **Bağlantı:** Wi-Fi varsayılan; adres, dizüstünün ağının kapısından (telefonun hotspot'u) kendiliğinden; "Bağlan"
   beklerken "Vazgeç"; bağlanamamanın nedeni pencerede sade dille.
2. **Klavye:** kumanda devraldıktan sonra basılı kalmış tuş drone'u geri alamaz; iniş sıradaki kamera basışlarını
   beklemez, önce sanal çubuk kapanır; DUR bekleyen inişi iptal eder; kamera eski hedefe sıçramaz; DJI sanal çubuğu
   kapatırsa (Duraklat, eve dönüş) klavye ve otopilot bırakır; reddin DJI'daki nedeni yazar.
3. **DUR 3B pencerede de:** 3B harita öndeyken Boşluk hiçbir şey yapmıyordu.
4. **GPS'siz kalkış (U):** pilotun onayıyla DJI'ın kilidi açılır; DJI'ın kalkışı reddetme nedeni yazar.
5. **Harita baştan başlar:** haritaya hiçbir şey çizilmeden zincir koparsa kendiliğinden; "Yeni harita" düğmesiyle pilot
   isteyince. Zincirin kuralları değişmedi (sahibinin kararı). Çizilmiş harita eskisi gibi korunur.
6. **İlk ölçek yüksekliğe göre doğrulanır:** "ToF tutuyor" ±5 cm ya da yüksekliğin %4'ü. Yalnız ±5 cm iken 2,3 m'de
   doğrulama 60 s sürüyordu (OLCEK, "İlk bayrağın ölçütü").
7. **Barometre kayınca ölçek kilitlenmez:** barometre ToF sabitken dakikada 20–40 cm kayıyor; eşya kuralı bunu "altta
   eşya" sanıp her ToF ölçümünü reddediyordu (29 Ekim'in odasında harita hiç başlamazdı). Taşınan ölçek artık ikinci
   tanık (OLCEK, "Barometrenin kilidi"): aynı yerde 12 ölçümün 1'i yerine 11'i alınıyor. 5 Kasım'ın iki, 31 Ekim'in bir aralığında ölçek yine doğrulanmıyor: drone eşyanın üstünde ya da neredeyse kımıldamıyor; pilot zemini görerek yavaşça dönmeli.

**Sınamalar:** etkilenen birim ve entegrasyon testleri, ruff, biçim ve mypy geçti (son değişiklikte ölçek, zincir, döngü ve oynatma testleri). Son hâlin tam kapısı 766/767 (kalan tek test aynı bilinen istisna; tek başına yinelenince 11,1 s > 10 s), kapsam %95,70; kapıdan sonra yalnız bir yorum ve DURUM değişti.

**Denenmeyenler:** hepsi gerçek drone'la (masa testi); dizüstü pildeyken ekran kartının hızı (fişten çekilip ~1 dk ölçülecek:
`data\araclar\ucus_hazirlik_20261218\pil_olcum.py`).

## Sahibin kararları (2026-12-19)

Sahibinin sözleri aynen; açık kalanlar "Sahibin kararını bekleyenler"de.

- **Birleştirme ve gönderim:** "evet, birleştir ve github'a gönder."
- **Köprü 3.0.2:** "evet, poco usb ile bağlı şuan."
- **Ağ güvenliği** (soru): telefon kurumun Wi-Fi'ına bağlıyken dizüstüye hotspot verdi; sorun var mı, ikisi de
  kurum ağına bağlansa olur mu, "isteyen herkes drone'a erişebilir mi?" Yanıt [KOPRU](bilesenler/KOPRU.md), "Hangi
  ağda uçulur": hotspot güvenli ve önerilen; komut anahtarsız hiçbir ağda verilemez, ama görüntü şifrelenmiyor.
- **Doluluk payı:** "bunu onaylamadanönce ne değişiklikler yaptığını, bunun potansiyel yan etkilerini ve neden önerdiğini
  mantıklı bir şekilde açıklamanı ve beni ikna etmeni istiyorum."
- **Hız:** "evet ama neden 0.2 m/s? daha hızlı gidemez miyiz? 0.5 m/s belki?"
- **Kutu sahne:** "bu basit kutu sahne testinin amacı nedir? ben neden görmeyeyim? oda simlerinde neden kullanmayalım ki?"
- **Tam kapı** (2026-12-19 15:16, yapay odalar kaldırıldıktan sonra; `oda_hiz_20261219\kapi.txt`): 781 testin **hepsi** geçti
  (yeniden başlama süresi de), kapsam %96; ruff, biçim ve mypy temiz. Test sayısı 786'dan düştü: kaldırılan odaların
  testleri gitti, yenileri geldi.
- **Önbellek:** "şimdilik kalabilir ihtiyacımız olursa tekrar hesaplamak vakit alacaktır."
- **Sim odaları:** "neden sim odaları dün gece istediğim gibi güncellenmemiş? hala aynı eski odalar mevcut". Claude'un
  hatası: gece yalnız bir oda eklenmiş, eskiler "kutu kalsın mı" sorusunu bekliyor diye listede bırakılmıştı. Aynı gün
  düzeltildi ("Sıradaki işler", eski liste 3 ve 4).

## Sahibin kararları (2026-12-19, ikinci tur)

Sahibinin sözleri aynen; öğleden sonra ~16:05.

- **Pay %20:** "onaylıyorum. peki boş yer sahte engel yüzünden kapalı olma oranını daha ne kadar düşürebiliriz?" ve "sweet
  spot'ı bulmaya çalışalım": yanıt ve grafik [DOLULUK](bilesenler/DOLULUK.md), "Sahte engeli azaltmak".
- **Hız:** "önerdiğin gibi, 0.2 m/s'de kalalım, haritanın gecikmesi neyden kaynaklanıyor? nasıl düşürebiliriz?"
- **Yeni odalar:** "evet. GitHub'a da gönder." Yapıldı.
- **Kutu oda:** "tamam ama testleri de yanıltacaktır … eğer yanıltmıyorsa sim odalarına \"(eski)\" takısı eklenerek
  eklenebilir." Haklı: dokusuz kutuda Nested uzaklığın 0,54'ünü görüyor. Koşulu tutmadığı için listeye eklenmedi; yalnız
  Nested'siz (ideal algılı) testlerin düzeneği.
- **Görsel odometri** (soru): "çıkarmamız ile eklememiz arasında bir fark söz konusu mu?" [ISTASYON](bilesenler/ISTASYON.md).
- **Gaussian splat** (soru): "ne zaman çalışıyor … sim sonuçlarını görmek istiyorum." [GORSEL](bilesenler/GORSEL.md).

## Gündüz çalışması (2026-12-23)

**Sahibinin yanıtları ve istekleri** (aynen):
- **Birleştirme ve gönderim:** "birleştir ve gönder." Yapıldı: `main` = `origin/main` = `225b727`.
- **Üstünden geçme:** "cisimlerin üzerinden geçerkende cisimlerin zeminden ne kadar yüksekte olduğunun değil üzerlerinde
  tavan ile veya herhangi bir engel ile (avize vb) ne kadar boş mesafe olduğu önemli (en az 1m boşluk olmalı)."
- **Ortadan uçuş:** "tavanla zeminin her zaman tam ortasında durmaya çalışacak (tavan her zaman engelsiz oalcak diye bir
  şey yok o yüzden avize, vb engellere göre de konum almalı)".
- **İkinci geçit:** "o açıklığın ilerisinde yol tıkanıyor ama bunu oraya gitmeden bilemez yani oraya girmeyi de denemesi
  gerek."
- **Kalkış ve iniş:** "drone yerdeyken kip seçip(curious veya brave) başla dediğimde önce kendisi otomatik kalkış yapıp,
  başladığı yükseklikten tarama yapmaya başlayacak".
- **2. uçuştaki üç devralma:** yanlışlıkla dokunma, beklememek için, brave hep aynı geçide gittiği için
  ([UCUS_20261220](raporlar/UCUS_20261220.md), "Sahibin yanıtları").

**Yapılanlar** (dalda; hiçbiri gerçek drone'da denenmedi):
1. **Üstünde 1 m boşluk** (`planner.GAP_M`; [PLANLAYICI](bilesenler/PLANLAYICI.md), 2): her yerin sütunu zeminden tavana
   sorulur; en az 1 m'lik, **tamamı görülmüş** bir boşluk varsa geçilir. 22 Aralık'taki "0,5 m altındaki eşya" kuralı kalktı.
   İki gerçek uçuşun haritasında ulaşılan alan yaklaşık üçte bir büyüdü. Kural keskin değil: gerçek boşluk 0,92 m'ye dek hiç
   geçmiyor, 1,08 m'den sonra hep geçiyor (harita 8 cm'lik kutulardan).
2. **Ortadan uçuş:** her doğru parça tek yükseklikte, altındaki en yüksek ve üstündeki en alçak şeyin ortasında uçulur;
   yükseklik yalnız dururken değişir. Tavan görülmediyse (açık alan) yükseklik değişmez.
3. **Brave hiç girilmemiş yere de gider** (`planner.unentered`): uzaktan görmek girmek sayılmaz. Sahibinin sarıyla
   işaretlediği geçidi iki uçuşun haritasında beş ayrı anda seçiyor; uçan sürüm hiç seçmiyordu.
4. **Kendisi kalkar, kendisi iner** ([OTOPILOT](bilesenler/OTOPILOT.md), "Kalkış ve iniş"): yalnız kendisi kalktıysa ve
   başladığı yere döndüyse iner. Pencere yerdeyken Başlat'ta sorar. Telefona yeni bir şey gerekmiyor (köprü 3.0.3 yeterli).
5. **Yolda bulunanlar:**
   - drone'un görmediği kendi yakın çevresi ("kör cep") dikeyde 0,3 m sayılıyordu, emniyetin bandıyla aynı: drone 10 cm
     oynayınca 1. uçuşun haritasında yönlerin %29'una kadarı "görülmemiş yer" diye kapanıyordu. Artık 0,5 m
     ([DOLULUK](bilesenler/DOLULUK.md), "Kör cebin boyu");
   - emniyet görülmemiş yere yalnız yatay giderken bakıyor; yükselirken yalnız dolu şey durdurur ([EMNIYET](bilesenler/EMNIYET.md));
   - zemin kameraya 24 cm'den yakınken harita iş parçacığı çöküyordu: gerçek inişte haritayı durdurabilirdi
     ([OLCEK](bilesenler/OLCEK.md)); istasyon hatası artık dosya ve satırıyla yazılıyor;
   - DJI 1 m'nin altında bırakırsa drone eşyaların arasında kalıyor, taramadan sonra hemen iniyordu: artık kalkışı 1,2 m'ye
     tamamlayıp çevresine bir kez daha bakıyor (~1 dk).

**Simülasyon** (kusursuz algı, `data\simulasyon\kosular\`): hepsi "başlangıca dönüldü, indi", çarpma yok.

| Koşu | Sahne, kip | Kalkış | Süre | "dur" | Yol | Görülen alan |
|---|---|---|---|---|---|---|
| `20261223_162600` | ICL salonu, curious | 1,2 m | 277 s | 0 | 12,6 m | 35,7 m² |
| `20261223_163243` | Replica dairesi, brave | 1,2 m | 246 s | 1 | 19,7 m | 71,3 m² |
| `20261223_164942` | ICL salonu, curious | 0,6 m; taramadan sonra 1,2 m'ye çıktı | 221 s | 0 | 5,9 m | 29,0 m² |

- Sahnenin gerçek yüzeylerine göre (`orta_dogrula.py`): ICL'de yolda gerçek ortadan sapmanın ortancası 7 cm; sehpanın ve
  kanepenin üstünden üç kez geçti (üstleri 0,45–0,66 m, toplam boşluk 1,83–2,04 m). Dairede sapma 18 cm.
- Dairede brave uzaktan gördüğü ama girmediği odayı (2 m²) hedef seçip içine girdi (`brave_bak.py`). Tek "dur" orada, 0,23 m'deki
  engel için; geri çekilip sürdü.
- ICL koşusunda harita hatası 7 cm (öncekilerde 0,5–2,8): DJI'ın yüksekliği 0,1 m'lik adımlarla veriyor, sabit yükseklikte
  yuvarlama ölçeği ~%4 kaydırıyor. Bilinen sınır, yeni kodla ilgisi yok.

**Sahibine söylenecek sınırlar** (UCUS_PLANI, "Dördüncü uçuş"):
- kalkış 0,5 m'de değil çoğunlukla ~1,2 m'de biter (DJI'ın kararı; kayıtlarda 0,6–1,3 m);
- drone tam üstünü göremez: kalkış yerinin üstünde avize olmamalı; ortaya ancak 1–2 m gittikten sonra çıkar;
- DUR ve "Bırak" başlamış kalkışı ve inişi kesemez, kumandanın gazı keser;
- 2 m'lik rafın üstünden ~2,5 m'de geçmeyi seçebilir; DJI'ın orada yüksekliği nasıl tuttuğu bilinmiyor: önce masa.

**Kapı:** tam kapı parçalar paralel çalıştı (`kapi_paralel.py`, 7,7 dk): stil, biçim, tip temiz; 886 testin 885'i geçti,
  kapsam %96. Kalan `test_process_restarts_after_a_crash` (modelin süreci çökünce yeniden başlar; ekran kartı): dosyası tek başına
  yinelenince geçti (öteki parçalar aynı anda bilgisayarı yüklüyordu; bu dosyaya bugün dokunulmadı).

**Betikler:** `data\araclar\ucus_20261223\` (`OKU.md`'de tek tek), çıktıları `data\analiz\ucus_20261223\`.

**Sahibine:** bugünün işi `main`'e birleşip GitHub'a gönderilsin mi?

## Gece çalışması (2026-12-22)

Sahibinin isteği (uyurken): "en son kaldığımız yerden devam et, videoyu analiz edecektin … gerekli gördüğün her şeyi
yap, detayları sabaha tartışırız ve ben de onaylarım ya da onaylamam". Gördüğü sorun: "ne brave ne de curious kırmızı
masanın üstünden uçmaya cesaret edemedi". Rapor: [UCUS_20261220](raporlar/UCUS_20261220.md).

**Yapılanlar (dalda; sahibinin onayına):**
1. **Eşyanın üstünden geçiş** (`planner.OVER_M` = 0,5 m): üstü drone'un en az 0,5 m altındaki eşyanın (masa) üstünden
   geçilir; daha yüksek eşyanın (dolap, raf) yanından dolanılır. Önceki kural (eşyanın üstünden hiç) 20 Aralık gecesi
   benim kararımdı, sahibine sorulmamıştı. 20 Aralık'ın anlık haritasında masanın yanında: gidilebilen alan brave'de
   37 → 47, curious'ta 11 → 22 m²; brave'in dönüş yolu yeniden var. Yükseklik tutma masa geçişinde birim testiyle
   sınandı (kenar 0,3–3 s, DJI öbür kenarda 0,3 m alçaltınca: zeminden 1,24–1,52 m). **Gerçek drone'da denenmedi.**
2. **Emniyetin iletisi**: en yakın şey dolu küp değilse "Görülmemiş yer 0.22 m'de: dur" (davranış aynı). Üçüncü uçuşta
   üç "Engel 0.22–0.24 m"nin üçünde de en yakın dolu küp 0,66–0,78 m'deydi.
3. Uçuşların yeniden işlenmesi: Nested önbelleği `data\araclar\ucus_20261220\pencereler_1.pkl` (1,2 GB) ve
   `pencereler_2.pkl` (1,0 GB), 25 anlık harita `anlik_1.pkl`, `anlik_2.pkl`; planlayıcı ve emniyet denemeleri ekran
   kartsız saniyeler sürer (`ucus_20261219\anlik.py`). Pencere videosundan ve kameradan kareler, harita çizimleri yalnız
   sahibine: `data\analiz\ucus_20261220\`.

**Yapılmayanlar, nedeniyle:**
- Cam kapı (2. uçuş): önce açıklık gibi çizildiğini sandım, anlık haritalar doğrulamadı (çerçeve dolu, arkası
  bilinmeyen). Brave arkasına bakmak için yaklaşıyor, iki bakıştan sonra bırakır; değiştirilmedi.
- "Harita geride" uyarısının eşiği (2,0 s; harita ortanca 2,1–2,3 s geride): uyarı yanıp sönüyor ama hızı etkilemiyor.
- Görsel odometri: sahibinin sorusu raporda yanıtlandı (17 → 7 cm, DJI hızı düzeltilmeden önceki ölçümdü).

**Simülasyon** (kusursuz algı, 4 dk, `data\araclar\gece_20261222\`): Replica, şato ve ICL'de brave ve curious; 1,2 m ve
gerçek uçuştaki gibi 1,5 m'den (`sim_yuksek.py`; `OVER_M=10` ortam değişkeni eski kuralı kurar). On koşu, çarpma yok;
masanın üstünden yalnız ICL'de curious geçti (38 s, zeminden 1,32–1,58 m). Tablo raporda.

**Kapı** (2026-12-22): hızlı 823/823 (kapsam %93,6; ruff, biçim, mypy temiz), yavaş 6/6, ekran kartı 17/17: 846 test.
Yavaşlardan biri yeni kaydın bilinen tek görüntü boşluğu (590 ms) yüzünden kaldı; kayıtların bilinen boşluk listesine
eklendi (`test_recordings.py`). Günlükler `data\araclar\gece_20261222\`.

**Sabah sahibine:** (1) eşya kuralının yeni hâli onaylanıyor mu; (2) emniyet iletisi; (3) `main`'e birleştirme ve
GitHub'a gönderme; (4) ikinci uçuştaki üç devralmanın nedeni.

## Akşam çalışması (2026-12-20)

Üçüncü gerçek uçuş günü: sahibi birleştirmeden önce dünkü salonda uçmak istedi ("her şeyin kaydını tut"). İstasyon
çalışma kopyasından, asıl klasörün ortamıyla açıldı. Uçuştan önce, sahibinin onayıyla: köprü 3.0.3 telefona kuruldu,
dizüstünün kurum ağına kendiliğinden bağlanması kapatıldı, hotspot 5 GHz'e alındı ve telefonun kendi Wi-Fi'ı kapatıldı.
Öncesinde telefon hem kurum ağına bağlıydı hem 2,4 GHz'den hotspot veriyordu (144 Mbit/s; sonra 867).

| Kayıt (`data\kayitlar`) | Havada | Pil | Otopilot | Bağlantı | Harita |
|---|---|---|---|---|---|
| `20261220_204657_495` | 14,4 dk | %86 → 49 | 4 koşu: curious, brave, brave, curious; üçü kendisi bitti | Telemetri boşluğu **yok**; ping ortanca 5 ms, en uzun 67 | `harita_1.npz` |
| `20261220_210512_995` | 10,0 dk | %100 → 56 | 3 koşu, üçünü de pilot kesti | 21:13:40–21:15:45 arası 28 s'ye varan boşluklar: telefon dizüstünden uzaklaştı, hız 6 Mbit/s'ye düştü | `harita.npz` |

İlk uçuşa hızlı bakış (inceleme değil):
- **Kendiliğinden alçalma yok:** dört koşuda da yere uzaklık (ToF) 1,4–1,6 m. Altimetre son koşuda 1,3'ten 0,9'a kaydı,
  yükseklik denetimi ToF'u izledi.
- **Brave:** ilk koşuda 20 m yol, 11,7 m uzağa. Dönüşte yol kapandı ("bilinmeyen 0,22 m"), başlangıcın 8,9 m yakınında
  bitti. Emniyet üç kez durdurdu (engel 0,22–0,24 m; 5:34, 6:16, 7:14), drone geri çekilip sürdü.
- Harita 9:45'ten sonra sık sık ~2 s geride kaldı; 14:22'den sonra "konum eskiyor" uyarıları var.

**Yan kayıt** (bu uçuşla başladı; `data\araclar\ucus_20261220\`): `ucus_kaydi.py` istasyonun penceresinin videosunu
(`kayit_20261220_204317\pencere_*.mkv`, saniyede bir kare, üstünde PC saati) ve dizüstünün günlüğünü (`gunluk.csv`: ping,
Wi-Fi hızı, ekran kartı) tutar; `kasif_ucus.sh` telefonda köprünün günlüğünü, ısıyı, pili (`telefon_20261220\`).
`canli_izle.py` uçuşun başını ve sonunu bildirir, `son_denetim.py` videonun bütünlüğünü denetler.

**Dikey komut gerçek drone'da denenmişti** (19 Aralık 22:02 kaydı, W tuşu): iki basışta 0,3 m/s, 0,9 → 1,1 m; yön doğru.

**Sıradaki:** (1) sahibine gördüklerini sor, iki uçuşu incele (önce ilk kaydın brave koşuları: 5:34, 6:16, 7:14'teki
durmalar ve 7:15'te kapanan dönüş yolu; sonra ikinci kayıtta pilotun neden üç kez kestiği); (2) birleştirme ve gönderim
onayı; (3) pazartesi sunumu (2026-12-21).

## Gündüz çalışması (2026-12-20)

Sahibinin uçarken gördükleri üzerine ([UCUS_20261219](raporlar/UCUS_20261219.md), "Sahibinin gördükleri"). Betikler
`data\araclar\ucus_20261220\`, yalnız sahibine görüntüler `data\analiz\ucus_20261220\`.

| Sahibinin sözü | Yapılan | Ölçü |
|---|---|---|
| "Alçalmaya başladı kendi kendine" | `Autopilot._climb`, `_level`; istasyon dikeyde altimetreyi izler; sanal drone'a aynı huy verildi | Kayıtta 21 ve 47 cm iniş; yeni denetim ikinci uçuşta devralmadan 29 s önce düzeltirdi |
| "Bu sefer Wi-Fi telefona bağlı kaldı" | İki neden ayrıldı (dizüstü ağdan çıktı / ağ tıkandı); pencere hangisi olduğunu söyler | Tıkanınca telefon veriyi her 0,1 s'de üretmiş, 1–6 s geç varmış |
| "Uygulamada drone'un bataryası" | Köprü 3.0.3'ün ekranında büyük yazı | Kotlin testleri 15/15; APK derlendi, kurulmadı |
| "Brave … sürekli ileri gitmek isteyecek" | `planner.next_far`, `BOLD`, `TOLL`; [PLANLAYICI](bilesenler/PLANLAYICI.md) 9 | Gerçek uçuşun haritasında kahverengi, sarı (1,07 m) ve yeşil yeri seçti |
| "Mod seçimlerimizi daha net" | Tek Başlat, üç kip, altında ne yapacağı; keşfin 360 kipi pencereden kalktı (koşularda var) | — |
| "3 farklı dış mekân haritası" | `avlu`, `bahce`, `koy` (Zenodo, CC BY 4.0; indirme onaylı, 371 MB; Peirene seçilmedi) | [SIMULASYON](bilesenler/SIMULASYON.md), "Odalar" |

**Dış mekân sahneleri üç tuzak gösterdi, üçü de gerçek dış uçuşunda çıkardı:** (1) Nested göğe yakın duvarların uzaklığını
yazıyor: gök artık sonsuz ([MOTOR](bilesenler/MOTOR.md)); (2) yukarı bakış yalnız gök görüyor, zincir kopuyor: GPS varken
yukarı bakılmıyor; (3) o zaman drone'un hemen üstü görülmemiş kalıyor: taramadan sonra 0,3 m alçalıyor
([OTOPILOT](bilesenler/OTOPILOT.md), "Açık alan").

| Brave, gerçek bir yerin sahnesinde | Algı | Süre | En uzak | Yol | Çarpma | Sonu |
|---|---|---|---|---|---|---|
| Altburg köyü | İdeal | 4 dk | 7,8 m | 15,6 m | 0 | Başlangıca döndü |
| Mannheim avlusu | İdeal | 4 dk | 7,8 m | 15,3 m | 0 | Başlangıca döndü |
| Londra bahçesi | **Gerçek motor** | 5 dk | 9,6 m | 18,0 m | 0 | Başlangıcın 5,0 m yakınında bitti |
| Şato (oda), brave / curious | İdeal | 5 dk | 8,3 / 7,1 m | 25,7 / 20,3 m | 0 / 0 | Başlangıca döndü |

**Açık sorun: dışarıda gerçek motorla harita kayıyor.** Bahçede yer hatası ortanca 1,6 m (şatoda 5–15 cm), haritanın
gerçek yüzeye uzaklığı ortanca 33 cm. Uçuş bundan etkilenmedi (yükseklik artık haritaya bakmıyor, çarpma yok) ama harita
kaba. Olası nedenler: sahnenin dokusu bulanık; düz bakışta Nested uzaklığı %25–35 kısa görüyor. Öneri: açık alanda GPS
konumunu poz grafiğine çapa yapmak; önce 4 Aralık'ın gerçek dış uçuşunda (D) ölçülür.

**Sınama:** 845 testin hepsi geçti, üç parça hâlinde: hızlı kapı 822 (biçim ve tip denetimi temiz, kapsam ekran kartı testleri hariç %93), yavaş 19, ekran kartı 4. Hızlı kapıdan sonra dört küçük düzeltme yapıldı (alçalma sonrası kare, yokuşta kalkış, açıklama satırı, belgeler); ilgili testler yinelendi. Kotlin 15/15.

## Gece çalışması (2026-12-20)

Sahibi uyurken, "gerisi sende" talimatıyla; indirme yapılmadı. Rapor: [UCUS_20261219](raporlar/UCUS_20261219.md). Betikler ve
önbellek `data\araclar\ucus_20261219\` (dört uçuşun pencereleri `pencereler_N.pkl`, izleri `iz_N.pkl`: denemeler ekran kartı
istemez).

| Ne | Neden | Ölçü |
|---|---|---|
| DJI hızı düzeltildi (`kasif.motion`) | 0,1 m/s basamağa kesik, GPS'siz %15 kısa; otopilot hedefini geçiyordu | Yer hatası ortanca 18 → 5 cm, en çok 64 → 29 (son uçuş); denetim uçuşunda 21 → 8, 84 → 51 |
| Yol izleme: noktanın hizası (`_go`) | Geçilen noktaya dönüp 13 s dolanıyordu | Şatoda (sanal drone'a gerçek DJI'ın huyları verildi) hedeften 73 → 5–9 cm ötede duruyor |
| Köprü 3.0.3 | Telefonla kopma 13 otopilot uçuşunun 8'ini bitirdi | Sim: 3 ve 8 s'lik kopmada keşif kendiliğinden sürdü, 14 s'likte "Keşif"le kaldığı yerden |
| Bakılmış yere yeniden bakmama, keşfin hafızası | 13 tarama, 797 s; son üçünde her yer biliniyordu | Yeniden başlatmada 25 yerine 5 bakış (sim) |
| Dönüş yolu ve sınırın içinden çıkma (`_closest`, `passable`) | İki keşif 790 ve 518 s kala "bitti" | Uçuşun o anındaki haritada yeniden hesaplandı: gidecek 3 küme varmış |
| Eşyanın üstünden geçmeme (`planner.low`) | Masanın kenarında drone komuttan 1,5–1,9 kat hızlı gidiyor; iki devralma da orada | Salonda ulaşılan alan 29 → 17 m², bakılabilen küme aynı |
| "Yeni harita" eskisini saklıyor | İkinci uçuşun üç haritası kayboldu | `harita_1.npz`, … |
| Zayıf bağlantı uyarısı | Kopma öncesi pingler yavaşlıyor | 21:31 uçuşunda ilk kopmadan 84 s önce uyarırdı; sağlam uçuşlarda hiç |

**Simülasyon artık gerçek DJI gibi:** sanal drone çubuğa 1,15 kat hızlı uyuyor, hızı kesik söylüyor. Eski kod bu drone'la
şatoda uçuştaki gibi yalpaladı (ilerlerken yer hatası ortanca 56 cm), yeni kod 7–15 cm.

**Sınama:** tam kapı 815/818, kalan üçü düzeltildi ve geçti (biri gerçek açık: istasyon kapanırken "sanal çubuğu kapat"
yollanamayabiliyordu); bugün 819 test, kapsam %96. Kotlin testleri geçti. Sunum (`PROJE.html`, `PROJE.pdf`) yenilendi.

**Sabah sahibine (2026-12-20):** (1) dal `main`'e birleşsin, GitHub'a gitsin mi; (2) köprü 3.0.3 telefona kurulsun mu;
(3) dar geçit: 0,8 m kuralı 1,7 m'den dar yerden geçirmiyor, salondaki geçit ~1,2 m. Öneri: kural kalsın, üçüncü uçuşta
hız düzeltmesi tutarsa 0,5 m'ye izin konuşulur; (4) uçarken gördüğü hatalar.

## Akşam çalışması (2026-12-19)

Claude Opus 5.5, aynı oturum. Sahibinin şato denemesinden (15:32 ve 15:49) üç gözlemi ve sorularıyla. Betikler ve ölçümler
`data\araclar\sato_20261219\`.

**Üç sorun, nedenleri ve çözümleri:**

1. [x] **"drone kamerayı geride bırakıp duvara doğru dümdüz ilerlemeye devam etti, ve dibine kadar girdi":** 3B pencere
   istasyonu 128 kez dondurdu (515 saniyenin 115'i). Simülasyon donma boyunca kaçan adımları birden attı, drone 3 s'de 1,8 m
   gitti; istasyonun sandığı yer 2,9–3,7 m şaştı. Dört katlı çözüm: çizim ayrı süreçte; simülasyon kaçan adımı ödemiyor;
   otopilot yeri şüpheliyken gitmiyor; emniyetin haritasız refleksi ([EMNIYET](bilesenler/EMNIYET.md)).
2. [x] **"hiç tarama ihtiyacı bile hissetmedi ve oralar jagged ve boşluklu kaldı":** planlayıcı yalnız uçuş yüksekliğindeki
   kesite bakıyordu; 11 dakika süresi varken keşfi bitirdi. Yüzey turu eklendi ([PLANLAYICI](bilesenler/PLANLAYICI.md), 8).
3. [x] **"3B haritayı çevirmek istediğimde doğru çalışmıyor, ayrıca çok donuyor":** dikey sürükleme tersti, küplerin kurulması
   1,7 s sürüyordu; 60 ms'ye indi, sağ tuşla kaydırma eklendi ([ARAYUZ](bilesenler/ARAYUZ.md)).
4. [x] **Yanlış döngü** (Claude buldu, aynı sonucu doğuran ayrı bir hata): salonun iki eş pencere bölmesi "aynı yer" sanıldı,
   istasyon yerini 34 s boyunca 2,2 m yanlış bildi (41 sim uçuşunda bir kez). Yarım metreden çok taşıyan döngü artık
   çevredeki eski karelere soruluyor ([DONGU](bilesenler/DONGU.md), "Neden haritaya da soruluyor?").

**Ölçülen sonuç** (şato, Nested'le, 15 dk, 3B pencere açık; sahibinin ilk denemesi → bugünkü kod): istasyonun 0,75 s'yi
aşan donması 97 → 0; sandığı yerin en büyük hatası 3,7 → 0,44 m; yüzeye en çok 39 → 51 cm yaklaştı; yüzeyin çizilen payı
yüzey turuyla %81 → %96 (bir önceki koşuda %88 → %99); çarpma 0, başlangıca döndü.

**Sahte engel:** asıl neden bulundu: Nested aynı duvarı kareden kareye %3–15 farklı uzaklıkta görüyor. Ölçek grafiği
([OLCEK_GRAFIGI](bilesenler/OLCEK_GRAFIGI.md)) ve ince ön bantla kapalı görünen boş yer %32 → %20 (eski kuralda %44).

**Harita gecikmesi:** kare haritaya ortanca 1,64 s'de giriyor (3B pencere açık; sahibinin denemesinde 2,39). Kare artık döngü
aramasını beklemiyor. Kalanın çoğu Nested'in 0,6 s'si; seçicinin beklemesini kısaltmak denendi, yalnız kareyi bulanıklaştırıyor
([ISTASYON](bilesenler/ISTASYON.md), "Haritanın gecikmesi nereden geliyor?").

**Dün geceki uçuş, yeni kodla:** [UCUS_20261218](raporlar/UCUS_20261218.md), "Aynı uçuş": son yerinden gidilebilir alan 36 →
115 → 127 m²; geçilen yerde sahte engel %17 → %0.

**Tam kapı:** (2026-12-19 21:04; `kapi_tam.txt`): 799 testin 798'i geçti, kapsam %96; ruff, biçim ve mypy temiz. Kalan test eski
davranışı bekliyordu (artan kısa sürede yerinde durmak); yüzey turuna göre yazıldı ve tek başına geçti (`test_sure.txt`).

## Gece çalışması (2026-12-19)

Claude Opus 5.5, aynı oturum; sahibi uyurken. Onayı (02:33): uçuşu incele, köprü ve kayıt işini bitir, sunumu güncelle,
bulduğun hataları düzelt, yalnız dala commit'le; "çok büyük bir indirme yapma limit 1.5gb". Betikler ve ölçümler
`data\araclar\ucus_20261218\` (ilerleme notu `GECE.md`).

**Sahibinin uçuştan gözlemleri (sözleri):**
1. "drone otonom hareket ederken sabit ve yavaş bir şekilde gidemiyor; %100 gaz veriyor ardından çok hızlandığını fark
   edip %0 a çekiyor, örn sabit %10 throttle vermeli."
2. "duvarlara fazla yaklaşıyor … nested onları olduğundan fazla yakın zannediyor ve olduğu yerde durmasına rağmen duvarı
   onun dibinde belirdiği için hareket etmeye korkup sabit yerinde takılı kalıyor."
3. "lapotop'u prize taktım zannediyordum takamamışım … ancak bütün suç güçte değil programda çok yavaş çalışıyor ve çok
   ağır … telefondaki görüntü çok akışkanken istasyondaki çok daha donuk ve yavaştı aynı sorun sim'de de vardı."

**Bulunan altı neden ve düzeltmeler** (ayrıntı ve sayılar [UCUS_20261218](raporlar/UCUS_20261218.md)):
1. [x] **İki kuzey:** gimbalin ve gövdenin yönü arasında uçuştan uçuşa rastgele bir açı (bu uçuşta 78°). Otopilot gövdenin,
   harita gimbalin yönünü kullanıyordu: Keşif hedefinin yanına uçtu. Hız ve burun yönü artık haritanın eksenlerinde
   ([ILETISIM](bilesenler/ILETISIM.md)). OTOPILOT'un "Bilinen sınırlar"ında yazılıydı, uçuştan önce ölçülmemişti.
2. [x] **Masa zemin sanılıyordu:** masanın üstündeki dört ölçüm drone'u haritada 0,7 m aşağı çekti (yoldaki sahte engelin
   asıl nedeni), masayı gören dört ölçüm ölçeği 1,06'dan 1,62'ye şişirdi. Üç kural: altı görünen düzlemden ölçüm yok;
   ToF, Nested'in ham yüksekliğinin 0,75 katından kısaysa ölçüm yok (ilk ölçüm dahil); barometre "eşya" diyorsa yükseklik
   çapası yok ([OLCEK](bilesenler/OLCEK.md), "Masa kuralı ve alt sınır"). Gerileme denetimi iki yan etki yakaladı, ikisi de
   aynı gece düzeltildi: masa kuralı tek başına EuRoC V2_01'i bozuyordu; denenen bir üst sınır dış mekânı kilitliyordu.
3. [x] **Kör cep:** drone'un kendi yeri "bilinmiyor"du; üçüncü Keşif bu yüzden hemen bitti ([DOLULUK](bilesenler/DOLULUK.md)).
4. [x] **Dur-kalk döngüsü:** otopilot yola çıkmadan bakar, sabit 0,2 m/s ve rampayla gider, engelin dibinden geldiği yoldan
   çekilir ([OTOPILOT](bilesenler/OTOPILOT.md)).
5. [x] **Tek kilit:** emniyetin ilk sorgusu 785 → 3 ms; istasyon "vitrin"den okur ([ISTASYON](bilesenler/ISTASYON.md)).
6. [x] **Yavaş çizim:** ekrana gelen kare 4,5 → 29,7/s, prizde, Nested ve pencereyle ([ARAYUZ](bilesenler/ARAYUZ.md)).

**Akşamdan kalan iş bitti:** köprü 3.0.2 (çubuk itilince telefon kontrolü kendisi bırakır; Kotlin 14/14, derlendi,
kurulmadı), kayda giden komutlar ve son harita ([KAYIT](bilesenler/KAYIT.md)).

**Tam kapı** (2026-12-19 07:52; `kapi_alt.txt`): 786 testin 785'i geçti, kapsam %96; ruff, biçim ve mypy temiz. Kalan
tek test bilinen istisna (motorun yeniden başlama süresi ≤ 10 s; tek başına 11,3 s). Yeni davranışların testleri eski kodda
kalıyor (ör. otopilotun üç testi gövde yönüyle kalır).

**Simülasyon** (iki oda, ideal algı, 5 dk): curious keşif 5 durak, 11,3 m yol, çarpışma 0; düzeltmelerden önce aynı koşuda 1 durak, 0 m.

**Nested'le, gerçekçi sahnede** (Replica dairesi, curious, 6 dk; 2026-12-19, üç koşu): 3–4 durak, 8,6–9,3 m yol, 86–88 m² bilinen
alan, çarpışma 0, zincir tek parça, başlangıca döndü; haritanın gerçek yüzeye uzaklığı ortanca 4,4–5,5 cm. Son koşu iki ayrı
kuzeyli simülasyonda. ICL odasında tek durak yetiyor (29 m², çarpışma 0). Simülasyon yalnız fikir verir.

**Simülasyon artık iki kuzeyli** (2026-12-19): gövdenin kuzeyi haritanınkinden 78° ayrı; ilk uçuştaki yön hatası geri konunca
keşif testi kalıyor ([SIMULASYON](bilesenler/SIMULASYON.md)).

## Gece günlüğü (2026-12-16/17)

**Sabah özeti (2026-12-17, 05:2x):**
- "Bu gecenin işleri"nin beşi de bitti: üç boyutlu videolar, Gaussian splatting turu ve çevrimdışı görüntüleyici,
  31 Ekim kaydı (oynatma, Gaussian splatting, videolar), A/B veri testleri, pazartesi sunumu (`raporlar\PROJE.pdf`).
  Videolar `data\sunum_video\` (7 video) ve `data\sunum_video_oda\` (2 video; oda görüntüsü, paylaşılmaz).
- Simülasyon testleri baştan koşuldu. İdeal algıda ölçek kayması bulundu; kök nedeni bulunup düzeltildi (`a728edf`):
  gimbal eğilirken karenin eğimi, video ile telemetri arasındaki farkın yanlış bilinen payı kadar kayık alınıyordu.
- Tam kapı: 674 testin 673'ü geçti, kapsam %96,08. Kalan tek test ortama bağlı yeniden başlama süresi (10,8 s).
- Soru 7 kapandı: ToF adımı 0,1 m. Soru 3: gimbal ile kamera arasında 1°'den büyük sabit fark görünmüyor; eğim
  çapası kapalı kalsın. Kesin ölçüm uçuşsuz yapılabilir (drone masa kenarında, tahta altında yerde, 4 yön).
- Kararını bekleyenler: "Sahibin kararını bekleyenler"in ilk maddesi (dört soru).
- Hiçbir şey `main`'e birleştirilmedi, GitHub'a gönderilmedi; iş dalda commit'li.

Sahibinin talimatı (2026-12-16, 23:2x): "gece, sabaha kadar sürecek olan işleri başlat, mobil verideyiz 100mb'den büyük bir şey indirme. sabaha kadar gerekli gördüğün ve yapabileceğin her işi yapmaya devam et, testler bitince bitti diye bekleme, kullanımın bitince yenilenmesini bekle ardından kaldığın yerden devam et." Sürdürme: oturuma bağlı zamanlayıcı (CronCreate, her saatin 7., 27. ve 47. dakikası); oturum kapanırsa yok olur, iş bitince silinir. Sıra: 31 Ekim için kayıt kodu, üç boyutlu video, TUM'un Gaussian splatting turu ve görüntüleyicinin açılışı, sunum PDF'i; A/B bitince 31 Ekim'in oynatması (Nested), Gaussian splatting'i ve videoları; A/B karşılaştırması.
- 23:28 A/B veri testleri başladı (`data\araclar\simulasyon\yeniden_kosu_gece.sh`, ilerleme `yeniden_kosu\sira.log`). Eski yarım koşunun klasörü `data\veri_testi\20261216_202329` (20:23, oturum bitince yarıda kaldı; kullanılmaz).
- 23:4x Kendi kayıtlarımızda görselleştirme (`scripts\istasyon.py <kayıt> --olc --gorsel`; `Station.watch`, renkli harita; gerçek konumsuz çizim) commit `cdbc106`. Gaussian splatting'e `--genislik`, `--yalniz-tur` ve `splat.ply` okuma: `c0d1f8f`.
- 23:5x 31 Ekim sırası kuruldu: `data\araclar\gece\sonra_31ekim.sh` A/B bitince (sira.log'da yeni 'hepsi bitti') istasyonun oynatmasını `--olc --gorsel`le, sonra Gaussian splatting'i (`--genislik 960`) çalıştırır; ilerleme `data\araclar\gece\sira.log`. Çıktılar depo dışında (`data\analiz\istasyon\gorsel\20261031_000429_514`).
- 00:05–00:40 Üç boyutlu çizim (`--ciz3b`; FUEL'in Rviz görüntüsü gibi) yazıldı ve commit'lendi (`5773f15`). Videolar: `data\sunum_video\5_sim_iki_oda_kesif_3b.mp4` (30 s), `6_sim_icl_tarama_3b.mp4` (16 s). Yolda iki Filament huyu (boş görüntü, sıfır uzunluklu çizgi) ve küplerin yüz eksenlerindeki bir hata bulundu, düzeltildi.
- 00:23 A/B bitti (A `data\veri_testi\20261216_232825`, B `20261216_235549`; karşılaştırma `data\araclar\simulasyon\ab_karsilastirma.txt`). **Soru 11'in gerçek veri sonucu:** EuRoC'ta (ToF'lu; drone'a en benzeyen) taşıma 6 dizinin 6'sında yol hatasını azaltıyor (V1_01 0,344 → 0,186 m; V1_02 0,444 → 0,298; V1_03 0,348 → 0,293; V2_01 0,449 → 0,247; V2_02 0,587 → 0,236; V2_03 1,165 → 0,807). ToF'suz dizilerde karışık (ör. repetitive 0,328 → 0,089 ama fr2 large_with_loop 0,233 → 0,307). Toplam: katı ATE B/A ortanca 1,02 (39 dizinin 14'ünde iyi), ölçekli ATE ortanca 0,74 (25'inde iyi). Not: EuRoC'un ToF'u lazer taramasından üretilmiş (0,1 m adım). Önerim: gerçek uçuşta taşıma ToF'la açılsın; sahibinin kararı.
- 00:23 31 Ekim'in yeniden oynatması (`--olc --gorsel`) kendiliğinden başladı; ardından Gaussian splatting.
- 00:30–00:35 Pazartesi sunumu: `docs\sunum\PROJE.html` → `docs\raporlar\PROJE.pdf` (10 bölüm: ne yapıyor, nasıl, fazlar, veride ölçüler, drone'un gözü ve kuş bakışı, simülasyonda keşif, Gaussian splatting, sahte engeller, sıradakiler, kalite). Görseller yalnız simülasyondan ve TUM'dan (`docs\sunum\gorsel\`); AGENTS'taki herkese açık kopyanın görsel denetimi buna göre güncellendi. Commit `3fb5cb4`.
- 00:36 31 Ekim'in oynatması bitti: 101 anahtar karenin hepsi işlendi, 100'ünün pozu biliniyor; 99 kare çizildi (`data\analiz\istasyon\gorsel\20261031_000429_514\kareler`); harita renkli (277 bin üçgen). Video `data\sunum_video_oda\1_31ekim_haritalama.mp4` (26 s; odanın görüntüsü: depoya ve sunum PDF'ine girmez). Kareler gizlilik gereği yalnız sayıyla denetlendi (parlaklık, sayı), görüntüye bakılmadı.
- 00:40 Çevrimdışı görüntüleyicinin başlatıcısı: `data\araclar\splat_goruntuleyici\hazirla.py KAYIT AD` lekeleri hızlı `.splat` biçimine çevirir (TUM: 91 → 12,4 MB) ve `AD_ac.bat` yazar (yerel sunucu + Edge, güzel açılış bakışıyla). TUM için `tum_ofis_ac.bat` denendi: masaya bakarak açılıyor, saniyede 60 kare. Akıcı tur videosu `data\sunum_video\7_tum_gaussian_tur_akici.mp4` (240 bakış, 11,5 s).
- 00:50 31 Ekim'in Gaussian splatting'i: 100 kare (12 sınama), 1,13 milyon leke, 11 dk. Sınama PSNR'ı lekelerle 23,8 dB, ağla 18,4 dB (hizalamasız lekeler 19,7 dB); poz düzeltmesi ortanca 2,6 cm, 0,9°. Çıktı `data\analiz\istasyon\gorsel\20261031_000429_514\splat\`; görüntüleyici `data\araclar\splat_goruntuleyici\oda_31ekim_ac.bat` (36 MB); tur videosu `data\sunum_video_oda\2_31ekim_gaussian_tur.mp4`. Hepsi depo dışında (oda).
- 00:5x Simülasyon testleri baştan (sahibinin isteği; `data\araclar\gece\sim_yeniden.sh`: 5 tarama, 5 keşif; görselleştirmesiz) ve ardından tam kalite kapısı sıraya kondu; ilerleme `data\araclar\gece\sira.log`, günlükler `gece\sim\`.
- 00:55 Video aracı depoda (`kasif.visual.video`, `scripts\video.py`; testli), sunumda kullanım GORSEL'de: commit `1b6a0f8`. Simülasyonun ilk tekrar taraması (Nested 20°/s, `kosular\20261217_005209`): 41 anahtar kare, tek parça, 1 döngü, harita ortanca 5,9 cm (%90 25,9), kayıp kare 0. Sıra sürüyor (9 koşu ve tam kapı, ~2 saat).
- 01:17 Simülasyon testleri baştan bitti (10 koşu, hepsi çıkış 0; `data\araclar\gece\sim\`; yalnız fikir verir): taramalar ideal 0,1 cm, kutu 0,0; Nested 10°/s 7,8, 20°/s 5,9, 30°/s 6,4 cm. ICL keşifleri dördü de başlangıca döndü (Nested 360 4,6 cm, curious 7,4; ideal 360 4,5); iki oda 360 ideal: 7,7 dk, 5 durak, 14,6 m, 49,5 m², harita 0,0 cm. Kayıp kare hiçbirinde yok.
- 01:30 **Bulgu: ölçek taşıması ideal algıda bozuldu.** ICL curious ideal (`kosular\20261217_010621`): harita %90'ı 57 cm. Anahtar karelerin derinlik oranı 78–84. s'de 1,00 → 1,33'e çıktı (ideal derinlik kusursuzken), adım hataları %33, yer hatası 17 cm; sonra 1,05'e döndü. İdeal algıda ölçeği değiştiren yalnız ToF düzeltmesi ve taşıma: drone hareket ederken (eşya üstünden geçerken?) yanlış bir ToF ölçümü kabul edilmiş olmalı. Taşımayı gerçek uçuşta açma kararını ilgilendiriyor; kapıdan sonra tanı betiğiyle (`data\araclar\simulasyon\kesif_teshis.py`) incelenecek.
- 01:36 **Tam kapı kaldı**: 669 test geçti, kapsam %96; iki test kaldı (`data\araclar\gece\kapi_tam.log`): (1) motorun yeniden başlama süresi 10,4 s (eşik 10 s; ortama bağlı, eskiden de sınırda); (2) simülasyon tarama testi: ideal algıda harita 3,7 cm (eşik 1 cm), bu kez makine boşken. İkincisi ölçek bulgusunun küçük hâli olabilir: ToF düzeltmesi ideal algıda ara sıra tetikleniyor. Tanı koşusu 01:37'de başladı (`kosular\teshis_20261217_013712`).
- 01:39 Tanı koşusu (ICL curious ideal, ToF kaydıyla; `kosular\teshis_20261217_013712`) sorunu yeniden üretmedi (harita ortanca 0,1, %90 1,3 cm): 61 ToF ölçümünün 16'sı kabul, hepsinde ToF ile zemin 5 cm içinde; ama 3'ü Nested tanığı yokken yalnız barometreyle kabul edilmiş (bu yolda düzeltme %20'ye kadar çıkabilir).
- 01:50 Tarama testi 5 koşuda 1 kez kaldı; kalınca hata her seferinde tam 3,712749 cm (tam kapıdakiyle aynı): ya hep olan ya hiç olmayan bir olay. Olası neden: ToF'un 0,1 m'lik adımı. Drone 1,2 m'de konum tutarken birkaç cm inince okuma 1,2'den 1,1'e atlar (yuvarlama sınırı 1,173 m); karenin anındaki zeminle fark ±5 cm'lik ölü bölgeyi biraz aşar, ölçek ~%3 düzeltilir. Curious'taki büyük sapma (%33) ayrı bir şey olabilir (zemin kestirimine giren eşya). Kanıt için ToF kaydıyla 3 curious koşusu daha (`gece\teshis_curious_*.log`).
- 02:05 **Kök neden bulundu; 01:50'deki yuvarlama tahmini yanlıştı.** Tarama testindeki 3,7 cm ile curious'taki ölçek kayması aynı olay. Simülasyonda görüntü telemetriden 120 ms geç geliyor; istasyon bu farkı uçuşun ilk dönüşünü ölçene dek 185 ms sayıyor (köprünün masa ölçümü). Bu yüzden gimbal 30°/s eğilirken karenin eğimi 65 ms önceki telemetriden, ~2° kayık alınıyor (curious'ta kare 31: istasyon −25,2°, gerçek −27°). Kayık eğimle derinlikten bulunan zemin kısa çıkıyor (1,2 m'de −35° bakışta her 1° ~2,2 cm). ToF'la fark ±5 cm'lik ölü bölgeyi aşınca taşıma tek ölçümle ölçeği %3–4 düzeltiyor; sonraki ölçümler ölü bölgenin içinde kaldığı için hata geri dönmüyor. Kanıt: gecikme tahmini 120 ms'den başlatılınca tarama 8/8, curious 4/4 temiz; önce 2/8 ve 2/3 bozuktu (`gece\tarama_teshis*.jsonl`, `gece\teshis_curious_*.log`; betikler `data\araclar\simulasyon\tarama_teshis.py`, `kesif_teshis.py`). Gerçek uçuşta da olabilir: fark uçuştan uçuşa 95–190 ms.
- 02:17 **Düzeltme** (dalda, `a728edf`): kare seçici her anahtar karede gimbalin eğilme hızını da veriyor (`Keyframe.tilt_dps`, ±0,15 s'deki en hızlısı); zincir, gimbal 5°/s'den (`chain.TILT_DPS`) hızlı eğilirken zemini ölçmüyor. İki yeni test; belgeler OLCEK, SECICI, ZINCIR. Sonuç (varsayılan 185 ms'yle): tarama 10/10 temiz (0,02 cm; `gece\tarama_teshis_duzeltme.jsonl`), curious 3/3 temiz (0,1 cm). Yan etki: bakışa inerken çekilen anahtar kare artık ölçülmüyor. Curious'ta zeminli ölçüm koşu başına 16–20'den 14–17'ye indi; tek yönlü taramada 10 koşunun 4'ünde hiç ToF ölçümü kalmadı (ideal algıda zararsız; Nested'le ölçek o koşuda ToF'suz kalırdı). Gerçek kayıtlarda gimbalin titreşimi kuralı tetiklemiyor: telemetri 0,1° adımlı, dururken eğilme hızı %90'da 1–2,8°/s; işaretlenen kareler gerçek gimbal hareketleri (31 Ekim'de %9,7; `gece\egilme_gercek.py`, `egilme_gercek.txt`). Bir curious koşusu tek durakta bitti: ICL'de ikinci durağın kazancı 1,5 m², eşik 1 m² (`MIN_GAIN_M2`); sınırdaki bir karar, düzeltmeyle ilgisi görünmüyor.
- 02:13 **Soru 7 (ToF'un adımı) kapandı:** gerçek drone'un ToF'lu 17 kaydının hepsinde değerler 0,1 m'nin katı, ayrı değerler arası en küçük fark 0,1 m, değişimlerin çoğu tek adım (`data\araclar\soru7\tof_adim.py`, `tof_adim.jsonl`). Tek istisna (0,01 m) sahte köprünün kaydı (5 Kasım, `sanal-mini3`). Simülasyonun varsayımı doğru.
- 02:15 **Soru 3 (gimbal ile kameranın eğim farkı), ilk ölçüm:** C ve D'de tahtanın PnP pozu (kamera dik aşağı, gimbal −89,6…−90°) gimbalin "yukarı"sından ortanca 2,3° ve 1,6° ayrı: kameranın x ekseninde +2,2° ve +1,8°, y'de −0,6° ve −0,5° (`data\araclar\soru3\egim_farki.py`, `egim_farki.txt`). Drone neredeyse dönmediği için (3° ve 10°) kameraya bağlı fark ile zeminin eğimi ayrılamıyor. Sıradaki: düz oda zemininde (31 Ekim, dönüşlü) Nested'in zemin normaliyle aynı karşılaştırma. Fark kameradaysa 1,2 m'de −35° bakışta zemin ~4 cm kayar, ToF ölçeği ~%3 yanlış olur (bu gecenin bulgusuyla aynı tür).
- 02:18 Tam kapı (`a728edf`) başladı: `gece\kapi_tam2.log`.
- 02:38 **Tam kapı** (`a728edf`; `gece\kapi_tam2.log`): 674 testin 673'ü geçti, kapsam %96,08; simülasyon tarama testi geçti. Kalan tek test motorun yeniden başlama süresi: 10,8 s (eşik 10 s; kurulum 8,8 s, ilk başlama da 10,7 s). Ortama bağlı, önceki kapılarda kabul edilen aşım (Faz 4–5). Sırada (`gece\sonra_kapi2.sh`): soru 3'ün oda ölçümü (31 Ekim, Nested), ardından düzeltmeyle Nested'li üç simülasyon koşusu.
- 02:51 **Soru 3, oda zemini** (31 Ekim, Nested; `data\araclar\soru3\oda_zemin.py`, özet `oda_zemin_31ekim_ozet.txt`): 58 zemin ölçümü, gimbal −48…−59°, 12 farklı 30°'lik yön dilimi; Nested'in zemini düz (düzlem std 0,3 cm). Zemin normali ile gimbalin yukarısı arasında ortanca 1,6°. Kameraya bağlı ve dünyaya bağlı diye ayrılınca: kamerada x (eğim yönü) +0,9°, y +0,9°; kalan saçılma x'te 1,9°, y'de 0,5°. x yönle ve uçuşun yarısına göre oynuyor (−0,2° / +1,0°): Nested'in bakışa göre yanılgısı. y tutarlı (~+0,7°) ama tahtadakiyle ters işaretli (−0,5°). **Sonuç:** tahtanın 2°'lik x farkı odada doğrulanmadı; büyük ihtimalle dış mekân zemininin eğimi (C ve D aynı yerde, aynı yönde). Gimbal ile kamera arasında 1°'den büyük sabit fark görünmüyor; daha küçüğünü Nested'le ayırmak mümkün değil. Düzeltme sabiti önermiyorum; eğim çapası kapalı kalsın. Kesin ölçüm uçuşsuz yapılabilir: drone masanın kenarında, gimbal −90°, tahta altında yerde; drone elle 4 yöne çevrilip her yönde birkaç saniye kayıt. `egim_farki.py` montajı zemin eğiminden ayırır. **Yan bulgu:** zemin yüksekliği düzleme uzaklıkla ölçülünce ToF'la biraz daha tutarlı: ToF/yükseklik MAD 0,065, gimbalin yukarısına izdüşümle 0,073; iki yöntemin oranı ortanca 1,007. Düzleme uzaklık eğim hatasından etkilenmez (sentetik denemede 2°'lik hatada da 1,199 m): eğilme kuralının yerine geçebilir, eğilirken çekilen kareler de ölçülür. Öneri; sahibinin kararı.
- 02:56 Düzeltmeyle Nested'li üç simülasyon koşusu (`gece\sim\*_duz.log`; yalnız fikir verir). Tarama 20°/s: 5,9 → 7,9 cm (zincir 1 → 2 parça). ICL 360: 4,6 → 7,5 cm (öncekinde de 2 parça). Curious: 7,4 → 7,5 cm. İki keşif de öncekiler gibi tek durakta bitti (Nested'in sahte yakın engelleri, 6f/6g). Anahtar karelerin derinlik oranı (istasyon/gerçek; aşağı, düz, yukarı bakış): tarama 0,94/0,96/0,97 → 0,91/0,85/0,96; ICL 360 0,96/0,98/0,99 → 0,92/0,95/0,95; curious değişmedi. **Yan etki doğrulanıyor gibi:** eğilme kuralı aşağı bakışın gimbal varır varmaz çekilen tek anahtar karesini ölçmüyor, taşıma daha az ToF düzeltmesi alıyor ve Nested'in ölçek hatası kalıyor.
- 04:51 Oturum 02:56–04:51 arası durmuş (kullanım sınırı); sürdü. Karşılaştırma başladı (`gece\uc_yol.sh`, günlükler `gece\uc_yol_*.log`): A kural açık, B kural kapalı, C kural kapalı ve zemin yüksekliği düzleme uzaklıkla (`kesif_teshis.py`'ye `egilmesiz`, `duzlem` seçenekleri). Önce C ideal algıyla (curious ×3), sonra ICL 360 Nested'le A, B, C ×2.
- 05:10 **Karşılaştırma** (`gece\uc_yol_ozet.txt`; yalnız fikir verir). İdeal algıda C (kural kapalı, zemin yüksekliği düzleme uzaklıkla) curious 3/3 temiz: yanlış düzeltme 0, zeminli ölçüm 14–30. Yani düzleme uzaklık gecikme hatasını kural olmadan da gideriyor ve ölçüm kaybetmiyor. ICL 360 Nested ×2: A (kural açık) 7,7 / 6,5 cm, zeminli ölçüm 13 / 12. B (kural kapalı) 6,5 / 7,0 cm, zeminli 17 / 14, ikisinde de zincir 2 parça. C 8,4 / 7,7 cm, zeminli 15 / 15. Aşağı bakışın derinlik oranı üçünde de 0,91–0,94. Nested'de üç yol koşudan koşuya oynamanın içinde; 02:56'daki "yan etki" de bu oynamanın içinde kaldı. Kuralın bedeli zeminli ölçümlerin ~%15–25'i. Veri testlerini etkilemiyor: orada ipuçları doğrudan kuruluyor (`datasets.py`), eğilme hızı 0; eğim gerçek pozdan, gecikme yok.
- 05:25 Gerçek kayıtta gerileme yok: soru 3 için düzeltilmiş kodla (`a728edf`) yapılan 31 Ekim oynatması önceki oynatmayla (00:23) aynı yapıda: 101 anahtar karenin hepsi haritada, 2 parça, 14 döngü, motor hatası 0; ToF ölçeği 1,1744 → 1,1728 (%0,13). Belgeler: FARK ve SIMULASYON'a ilk dönüşe dek kayık açılar ve eğilme kuralı eklendi. Gece işleri bitti; sürdürme zamanlayıcısı silindi, arka planda iş yok.

## Bu gecenin işleri (2026-12-16 gece; sahibi yatarken başlatacak)

Sahibinin sözü: "akşama hem bu 1-2 saatlik videoyu hem de 1-2 saatlik testi yaparız sabaha kadar". Sahibi
başlatmadan uzun iş başlatılmaz ("saatler sürecek testi şimdi başlatma"). İndirme yok: internet güvenilmez,
sahibinin mobil verisi az. Gerekenlerin hepsi yerinde (2026-12-16 akşam denetlendi): derlenmiş gsplat, PyAV'ın
libx264'ü, Open3D'nin ekransız çizicisi (Filament, ekran kartında çalışıyor), veri setleri, 31 Ekim kaydı.

1. [x] **Üç boyutlu video, simülasyon** (FUEL'in Rviz görüntüsü gibi; 2026-12-17 gecesi: `--ciz3b`, videolar 5 ve 6): yukarıdan eğik bakış; sahnenin gerçek modeli
   yarı saydam gri, istasyonun her andaki haritası yüksekliğe göre renkli küpler, drone'un görüş konisi ve yolu.
   Girdi: iki odalı keşfin kaydı (`data\simulasyon\kosular\20261216_194728\kayit`; sahne `MeshScene.two_rooms()`),
   istenirse ICL taraması (`20261216_172106`). Çizici: `open3d.visualization.rendering.OffscreenRenderer`.
2. [x] **Veri setleri, Gaussian splatting'le** (2026-12-17 gecesi: akıcı tur videosu 7, görüntüleyici) (sahibinin isteği: istasyonun haritası sahte engellerle karışık
   görünmesin diye): TUM fr3/long_office'in son haritasının akıcı turu (daha çok bakış; öğrenilmiş lekeleri saklamak
   ya da `splat.ply`'yi okumak gerekir), istenirse haritalama süreci.
3. [x] **31 Ekim kaydı** (2026-12-17 gecesi; "Gece günlüğü") (`data\kayitlar\20261031_000429_514`, 889 MB; sahibinin isteği): istasyonun yeniden oynatması
   görselleştirmeyle (drone'un gözü istasyonun pozundan, kuş bakışında istasyonun engelleri ve yolu; gerçek yüzey
   yok), son haritanın Gaussian splatting'i ve tur videosu. **Gizlilik:** sahibinin odası; bütün çıktılar `data\`
   altında kalır, depoya, belgelere ve sunum PDF'ine girmez, yüklenmez.
4. [x] **Veri testleri A/B** (2026-12-17 gecesi; sonuç "Sıradaki işler" 3b'de) (`data\araclar\simulasyon\yeniden_kosu_gece.sh`): saatler sürer, en sona; bitince
   `tasima_veri_karsilastir.py` ile karşılaştırma ve soru 11'in gerçek veri sonucu.

5. [x] **Çevrimdışı Gaussian splatting görüntüleyicisi** (sahibinin onayıyla indirildi, 2026-12-16 gece; antimatter15/splat,
   GitHub `raw.githubusercontent.com/antimatter15/splat/main/`, MIT, 4 dosya 69 KB): `data\araclar\splat_goruntuleyici\`.
   `index.html` tarayıcıda açılır, `.ply`/`.splat` sürükle-bırakla yüklenir (internet gerekmez). Denendi: TUM'un
   `splat.ply`'si (386 bin leke, 91 MB, kopyası `tum_long_office.ply`) saniyede 53 karede. Yapılacak: görüntüleyici
   y'si aşağı eksenler bekliyor ve açılış kamerası kendi örnek sahnesine göre; haritayı onun eksenlerine çevirip
   (merkez, yukarı −y) güzel bir açılış bakışı hazırlamak (sunumda canlı döndürmek için). [x] Yapıldı: `hazirla.py`
   ve `*_ac.bat` (görüntüleyicinin kamera kuralı bizimkiyle aynı; açılış bakışı adresteki matristen). Not: `?url=` göreli adı
   huggingface'e yönlendirir; yerelde tam adres ya da sürükle-bırak kullanılır.

Ekran kartında aynı anda tek ağır iş: önce 1–3 (Nested ve Gaussian splatting sırayla), sonra 4.

## Akşam çalışması (2026-12-16)

Görselleştirme ve Gaussian splatting ([GORSEL](bilesenler/GORSEL.md)). Bütün kareler simülasyondan ya da açık veri
setinden (TUM); sahibinin odası yok.

- **Simülasyon** (`scripts\simulasyon.py --gorsel`, `--ciz KOŞU`): kayıt ilk sürümde koşuyu bozuyordu (22 kayıp
  kare; istasyonun üstten görünüşü harita değiştikçe ~1 s, `np.unique(axis=0)`; engeller her anlık görüntüde
  sıkıştırılarak yazılıyordu). Düzeltildi: `station.cells` 7 kat hızlı (canlı pencere de yararlanır), engeller yalnız
  değişince. Doğrulama: ICL taraması kayıp kare 0 (`kosular\20261216_172106`).
- **İki odalı keşif** (curious, ideal, 10 dk bütçe; `kosular\20261216_194728`, 346 kare, özet `ozet.png`): 5,2
  dakikada bitti ve başlangıca döndü; 8 durak, 13,5 m yol, bilinen alan 51 m² (60 s: 24, 120 s: 39, 181 s: 47);
  180 anahtar kare, tek parça, 10 döngü; çarpışma ve dur komutu 0, kayıp kare 0. Kaydın yükü bu büyük haritada
  koşunun ~%29'u (üstten görünüş; kayıp kare yine 0).
- **Veri seti** (`scripts\veri_testi.py --zincir --gorsel --dizi long_office`; `data\veri_testi\20261216_193505`):
  TUM fr3/long_office, 75 anahtar kare, tek parça, 6 döngü (yol hatası 15,4 → 11,8 cm; ölçekli 6,9 cm). 75 kare,
  özet `gorsel\tum_freiburg3_long_office_household\ozet.png`.
- **Bulgu (6g):** kuş bakışında istasyonun engelleri kameranın yüksekliğindeki bantta odayı dolduruyor. Ölçüm:
  bantta 10 384 engel hücresinin %75'i Kinect'in gerçek yüzeyine 0,3 m'den, %33'ü 1 m'den uzak (kameraya 3 m'den
  yakın olanlarda da %75); kamera yolunun 0,3 m yakınında 554 hücre (kesin sahte). Bir kısmı Kinect'in ölçemediği
  yüzeyler olabilir (siyah ekran, cam); yol yakınındakiler olamaz. Simülasyonda (Nested) aynı ölçü %23'tü. Neden:
  TSDF yalnız ölçülen yüzeyin kesme payı içini günceller; tek bir kötü derinlik haritasının bıraktığı sahte yüzeyi
  sonraki bakışlar silemez. Çözüm adayları 6f (doluluk eşiği) ve soru 9 (ışın boyunca boşluk oyma).
- **Gaussian splatting:** gsplat'in CUDA kodu bu bilgisayarda derlendi (`scripts\gsplat_derle.py`; üç Windows engeli
  GORSEL'de: GCC bayrağı, `small` makrosu, eksik Visual Studio 2022 kurulumu → 2019 Build Tools). Öğrenme 7000 adım
  (~7 dk). Sınama karelerinde (her 8.) PSNR:

  | Sürüm | Lekeler | Ağ (TSDF) |
  |---|---|---|
  | İlk: istasyonun pozlarıyla | 16,9 dB | 11,3 dB (gri ağ) |
  | Pozlar lekelerle birlikte inceltilir, sınama pozu hizalanır | 18,5 dB | 11,4 dB (gri ağ) |
  | + ağ karelerden boyanır | **19,4 dB** | **13,8 dB** |

  Poz düzeltmeleri ortanca 2,7 cm ve 0,6°. Çıktı `...\splat\` (`splat.ply`, karşılaştırma ve tur görüntüleri,
  `tur_ozet.png`); ilk iki sürüm `splat_ilk`, `splat_iki`. Lekeler kameraların gördüğü yerde nesneleri seçilir
  gösteriyor; sınama karelerinde birkaç kırık parça (floater) kaldı.
- Kapılar (hızlı): 642 test (`data\araclar\simulasyon\kapi_gorsel2.log`); son hâl 644 test, kapsam %94
  (`kapi_gorsel3.log`). İlk kapıda simülasyon testi 3,8 cm'yle kalmıştı: aynı anda paket kuruluyordu; tek başına ve
  makine boşken geçiyor (yük altında oynak).
- Gece kuyruğu (`yeniden_kosu_gece.sh`): iki odalı keşif çıkarıldı (yukarıda koşuldu); kalan veri testleri A ve B.
- **İki boyutlu videolar** (`data\sunum_video\`; `data\araclar\gorsel\video.py`, H.264): ICL taraması (16 s),
  iki odalı keşif (36 s), TUM fr3/long_office'in haritalama süreci (26 s), Gaussian splatting turu (10 s). Kareler
  son çizimle yeniden çizildi. Özet ızgaralar `ozet.png` (`data\araclar\gorsel\ozet.py`).
- Gaussian splatting'in son sonucu `...\splat\` (üçüncü sürüm), ilk ikisi `splat_ilk`, `splat_iki`.

## Gece çalışması (2026-12-14)

Sahibinin talimatı (2026-12-14 gece): "ben uyumaya gidiyorum, 100mb'dan büyük bir şey indirme kullanımın biterse
yenilenince kaldığın yerden devam et. benim vermem gereken kararları daha sonra bana belirtirsin." Bu oturumun
zamanlanmış bir sürdürme komutu var (02:37–09:37 arası saatte bir; yalnız bu oturumda, uygulama kapanınca biter).

**Yapılanlar:**

1. **Canlı kipte kalibrasyon** (7a'da bulunan eksik): istasyon (`istasyon.py --canli`) köprüyü 120 s bekler, kamerayı
   hello'daki drone adından bulur (`calibration.for_hello`); sanal drone için `kalibrasyon/sanal_1280x720.json`.
2. **Sanal gimbal** gerçek köprü gibi her açıya 1 s'de döner (önce 120°/s'ydi).
3. **İdeal algı** (`kasif.sim.truth`): Nested'in yerine sahnenin gerçek derinliği ve konumu; ekran kartısız.
4. **Otopilot, 360 kipi** (`kasif.autopilot`, [OTOPILOT](bilesenler/OTOPILOT.md)): bir durakta 8 yön × 3 bakış yılan
   düzeninde ve ilk bakışa dönüş (25 bakış). Sanal çubukla yalnız dönüş (en çok 20°/s), gimbal komutla, her bakışta
   1 s bekleme ve haritanın yetişmesi. Emniyet: "dur"da bekler; zincir koparsa bilinen bakışlara dönüp yönü gezdirir
   (geri bakış); pilot çubuklara dokununca bırakır.
5. **Uçtan uca koşu** (`kasif.sim.run`, `python scripts/simulasyon.py --tarama [--ideal]`): sanal köprü, istasyon,
   bekçi ve otopilot aynı süreçte; sonunda haritanın gerçek yüzeye uzaklığı. Günlükler `data\simulasyon\kosular\<an>\`.
6. **Sonuçlar** (yalnız fikir verir): ideal algıyla kutu odada ve ICL'de 25 bakış ~63 s, zincir tek parça, son bakışta
   döngü kapandı. Nested'le ICL'de 25 bakış 69 s, zincir tek parça, 1 döngü, emniyet olayı yok; haritanın gerçek
   yüzeye uzaklığı ortanca 12,4 cm (%90 48,9 cm).
7. **Yolda bulunup düzeltilenler:**
   - Emniyet, drone'un durduğu yerde gördüğü bölgenin kıyısını engel sayıyordu: kamera yalnız önünü gördüğü için
     yerinde dönen drone hep kıyıdadır; Nested'le ilk koşuda üçüncü bakışta "Engel 0,01 m" ile durdu (en yakın dolu küp
     0,8 m'deydi). Artık durulan noktada yalnız dolu küpler sayılıyor; durma yolunun ilerisinde kıyı yine engel
     ([EMNIYET](bilesenler/EMNIYET.md)). **Sahibinin onayı gerekli** (aşağıda, soru 1).
   - Sahnede pencerenin dışı siyahtı; pencereye bakan iki bakışta Nested'in pozu telemetriyle tutmadı ve zincir koptu.
     Dış artık ICL-NUIM'in görüntülerindeki gibi gök ve tuğla duvar; zincir kopmadı.
   - Geri bakış bağlayamıyordu: döngünün adayı en az 30 s önce çekilmiş olmalı (karar 0012), son bilinen kare ise
     birkaç saniyelikti ve yerinde bekleyen drone yeni kare üretmiyordu. Karara dokunmadan düzeltildi: drone önce son
     bilinen bakışa, sonra taramanın (en eski) ilk bakışına döner, yönü ±20° gezdirir.
8. **7d için ilk bulgular:** Nested'in haritasında drone'un 0,5 m yakınında sahte dolu küpler (16 kez "yavaşla: engel";
   gerçek en yakın engel 1 m'den uzak); %90'lık hata 35–49 cm (uzak ve pencere çevresi). Tanı betiği:
   `data\araclar\simulasyon\engel_tanisi.py`.

9. **7c, keşif** (`kasif.planner`, [PLANLAYICI](bilesenler/PLANLAYICI.md); otopilotun keşif görevi): süre verilince
   drone tarar, haritanın uçuş yüksekliğindeki kesitinden sonraki hedefi seçer, güvenli yoldan gider, yeniden tarar;
   hedef kalmayınca ya da süre yetmeyince başlangıca döner. İki kip: 360 (en iyi tek durak) ve curious (sınır kümeleri,
   global tur, yerel inceltme; yalnız kümeye bakış). Yeni sahne: iki oda (5 × 9 m, 2,2 m'lik geçiş). `python
   scripts/simulasyon.py --kesif 8 --sahne iki_oda --ideal --kip 360|curious`.
   - İdeal algıyla 360 kipi: 2 durak (ikincisi geçişin önü), 186 s, başlangıca dönüldü; bilinen alan 48,5 m², yol
     3,9 m, çarpışma yok; istasyonun bildiği yer gerçeğinden ortanca 1,7 cm.
   - Yolda düzeltilenler: drone'un yanı başındaki görülmemiş cepten çıkış (`passable`); umutsuz hücre için iki bakış
     (tek bakışta öbür oda umutsuz sayılıyordu: harita 6 m'den uzak yüzeye giden ışını işlemiyor); aynı yere yeniden
     durak konmaması.
   - **İki kipin karşılaştırması** (iki oda, ideal algı, 8 dakikalık bütçe; aynı kod): curious 260 s'de başlangıca
     döndü, 53,8 m², 1 tarama + 6 bakış, zincir tek parça; 360 409 s'de, 51,6 m², 4 tarama, zincir 2 kez koptu ve
     geri bakışla bağlandı. 120 s'de curious 48 m², 360 37 m². 360'taki kopmaların nedeni (bakışta kare alınıp
     alınmadığının kare sayısıyla ölçülmesi) sonra düzeltildi: artık son karenin bakışına bakılıyor. Son kodla
     yeniden: 360 412 s'de 53,5 m², zincir tek parça, hiç dur komutu yok; curious 186 s'de 45,8 m², bu kez kuzeydeki
     odaya girmedi (soru 9). Ayrıntı: [OTOPILOT](bilesenler/OTOPILOT.md), "Testler".
10. **Yeni bulgular (7d'ye):**
   - **ToF'la ölçek:** ideal algıda bile 1,000'dan 1,022'ye kaydı. DJI ToF'u 0,1 m'lik adımla veriyor; drone sabit
     yükseklikte durunca bu yuvarlama (ve kameranın ToF'tan 2,3 cm yukarıda olduğunun eklenmesi) ölçeğe sabit bir
     sapma getiriyor: 1,2 m'de %±4'e kadar. Gerçek uçuşlarımızda da olabilir.
   - **Nested yordamsal kutu odalarda kötü:** iki odalı sahnede ölçek 1,24, harita hatası ortanca 28 cm; drone'un 1,5
     m çevresindeki dolu küplerin %93'ü sahte. Rastgele gürültü dokuları gerçek bir odaya benzemiyor (ICL'de 12 cm).
     Nested'le çok duraklı keşif için doğal dokulu bir sahne gerekli; o zamana dek keşif ideal algıyla sınanıyor.
   - **Sahte yakın engeller** (ICL'de Nested): planlayıcının güvenli hücrelerini azaltıyor; haritada "en az 2 kare"
     şartı (bugün 1, sahibinin onayıyla) engel sorgusu için düşünülebilir.

11. **Kalite kapısı (hızlı):** 587 test geçti, kapsam %94,70 (2026-12-14 sabaha karşı; günlük
   `data\araclar\simulasyon\kapi_7c.log`); pencere ve süre denetiminden sonra yeniden: 589 test, %94,66
   (`kapi_7c2.log`). Simülasyonun yavaş testleri (tam tarama, iki odada keşif, curious kipi)
   ayrıca çalıştırıldı: üçü de geçti (tam tarama 72 s, iki odada keşif 76 s, curious 191 s).

12. **Depo dışındaki araçlar ve sonuçlar:** `data\araclar\simulasyon\`: `engel_tanisi.py` (Nested'le yanlış engelin
   tanısı), `kesif_tanisi.py` (iki odada Nested'in haritası; sonucu `kesif_tanisi_nested\`), `kesit_deney.py`
   (planlayıcının kesiti), `kesif_analiz.py` (istasyonun yeri ve ölçek, gerçeğe göre), `izleme_ozet.py` (izleme
   günlüğünün özeti), `bakislar.py` ve `pencere.py` (sahnenin bakışları; veri setinde pencere), kapının günlüğü. Bütün
   koşuların günlükleri `data\simulasyon\kosular\<an>\` altında (karşılaştırma: `20261214_050259` 360,
   `20261214_051005` curious).

13. **Sabaha karşı (zamanlanmış sürdürmeyle):** otopilot, bakışta kare alınıp alınmadığına kare sayısıyla değil son
    karenin bakışıyla bakıyor (`Status.key_view`); keşifte taramanın ortasında süre denetimi (`_overdue`); istasyon
    penceresinden otopilot: kip, süre, "Keşfi başlat", "Bırak", durum satırı (`panel.Pilot`; [ARAYUZ](bilesenler/ARAYUZ.md)).
    Pencere testleri tek Tk penceresiyle (kapatılıp yeniden açılan Tk bu bilgisayarda Tcl'yi bulamıyor).
14. **ICL'de keşif** (5,5 × 9 m; tek taramada ~29 m²'si görülüyor): ideal algıyla 360 kipi 2 durak yaptı, sonra yükseklik
    çapası yüzünden konum 34,5 cm kaydı ve dönüş yolu bulunamadı (soru 10). Nested'le ilk taramadan sonra durak
    bulunamadı (26 m²; haritanın gerçek yüzeye uzaklığı ortanca 10,9 cm): sahte yakın engeller güvenli hücreleri
    azaltıyor (madde 10'daki bulgu). İki odalı yordamsal sahnede ideal algıyla keşif tamamdı; ICL gerçekçi algının ve
    eşyalı odanın zorluklarını gösterdi.

15. **7d'nin analiz aracı** (`kasif.sim.analysis`; [SIMULASYON](bilesenler/SIMULASYON.md), "Hatanın analizi"; sabah,
    zamanlanmış sürdürmeyle). Her otopilotlu koşunun sonunda her anahtar kare `kareler.csv`'ye bir satır olarak
    yazılıyor.
    - **Koşullar:** dronun hızı, kameranın dönüşü ve eğimi, görülen yüzeyin uzaklığı, en yakın yüzey, zincirin kareyi
      bağladığı çapadan beri adım.
    - **Hatalar:** zincirin adımı (yer ve yön; çapaya göre, çapanın kendi hatası karışmaz), poz grafiğinin son
      hâlinde yer, yükseklik ve yönelim, derinlik (oran, şekil, uzaklık dilimleri).
    - **İnceleme:** `python scripts/simulasyon.py --analiz` koşuları algıya göre birleştirir. Her hata ile her koşulun
      sıra ilişkisini (Spearman ρ) ve dörde bölünen koşul dilimlerindeki ortancaları verir; çıktı
      `data\simulasyon\analiz.md`. Otopilotun dönüş hızı analiz koşuları için ayarlanabilir oldu (`--donus`, en çok
      sahibinin 30°/s sınırı).

    Koşular: ICL'de bir durakta tarama, Nested; yalnız fikir verir. İki tur koşuldu. İlk turda adım bir önceki
    kareye göre ölçülüyordu; önceki kare şüpheliyse onun hatası sonrakine karışıyordu. Ölçü çapaya göre düzeltildi,
    koşular yinelendi. İlk turun kayıtları `kareler_eski_adim.csv` adıyla duruyor.

    | Dönüş | 1. tur | 2. tur (çapaya göre adım) |
    |---|---|---|
    | 10°/s | 93 s, tek parça, harita 10,4 / 43,0 cm | 101 s, tek parça, 11,5 / 42,7 cm |
    | 20°/s | 114 s, 3 parça, 1 geri bakış, 9,9 / 49,1 cm | 21. bakışta takıldı (aşağıda), 13,7 / 44,1 cm |
    | 30°/s | 68 s, tek parça, 12,0 / 53,3 cm | 69 s, tek parça, 10,3 / 40,7 cm |

    Harita hatası ortanca / %90. Koşular: 1. tur `20261214_090849`, `_091052`, `_091316`; 2. tur `_100919`,
    `_101130`, `_102658`; ideal algıyla karşılaştırma `_091452` ve `_102838`.

    - **Yukarı bakış:** en güçlü ilişki derinlik hatası ile eğim arasında (iki turda ρ = +0,66 ve +0,60).
      - Derinlik hatası −35°'de %6–9, +20°'de %33–39. +20°'de derinlik oranı 0,63–0,73, şekil hatası %3–5: altı
        koşuda da aynı.
      - Zincirin adım hatası da +20°'de büyüyor: yer 0,9'dan 2,4 cm'ye, yön 0,4'ten 0,9°'ye (2. tur, ortanca).
      - Kopmalar ve şüpheli kareler hep +20°'de. Nedeni ve öneri: soru 11.
    - **Kopma (1. tur, 20°/s):** zincir güneye bakan +20°'lik bakışta, iki çapanın birbirini tutmamasıyla ("ortak
      kare") koptu. Geri bakış önce son bilinen bakışı (yine +20°) ~20 s gezdi; o kareler 30 s'den yeni olduğu için
      döngü adayı olamazdı. Döngü ancak taramanın ilk bakışına (−35°) dönünce kapandı. Soru 2 onaylanırsa son bilinen
      bakış hemen işe yarar; onaylanmazsa geri bakış onu atlamalı.
    - **Takılma (2. tur, 20°/s; bir hata bulundu ve düzeltildi):** batıya +20°'de iki kare 66 cm ve 6–7° yanlış
      yerleşti, zincir onları şüpheli saydı. Son üç karenin ikisinde yön denetimi tutmadığı için bekçi "IMU şüpheli,
      dur" dedi. Simülasyonda IMU kusursuz; yanlış olan Nested'di. Drone durunca yeni anahtar kare gelmedi, bulgu hiç
      temizlenmedi. Otopilot 14 dakika bekledi, koşu 900 s'lik sınırla durduruldu (kilitlenme). Düzeltme: zincir
      dışı "dur" 30 s'de düzelmezse otopilot bırakır ("emniyet durdurdu: imu"), pilot devralır. Zincir kopmasındaki
      90 s'lik kuralın aynısı (`STOP_S`; soru 12).
    - **Dönüş hızı:** sahibinin sınırı içinde (≤ 30°/s), zincirin adım hatasıyla ilişkisi yok (ρ −0,03 ve −0,07).
      Son konum hatası en hızlı dilimde biraz büyük (ortanca 7 cm, öbürlerinde 3–4 cm). Simülasyonda bulanıklık yok;
      gerçek uçuşta etki daha büyük olabilir. Seçicinin "dönüş" diye reddettiği kare sayısı dönüşle artıyor (61, 57,
      84).
    - **Uzaklık:** derinlik hatası 4 m'ye kadar %12–16, 4–6 m'de %23–26. Soru 9'daki 4,8 m'lik boşluk oyu payı bu
      yüzden sınırda; uygulanırsa pay büyütülmeli.
    - **Yükseklik:** poz grafiğinin son hâlinde yükseklik hatası zamanla 1–2 cm aşağı kayıyor (ρ −0,54 ve −0,34).
    - **İdeal algı:** bütün hatalar ~0; yalnız ToF'un 0,1 m'lik adımından ölçek %1–2 uzun (madde 10'daki bulgu).
    - **Hız:** bu koşularda drone yerinde döndü; hızın etkisi için yol boyunca uçan koşular gerekli.
    - **Kapı (hızlı):** 594 test geçti, kapsam %94,74 (`data\araclar\simulasyon\kapi_7d.log`); adım ölçüsü ve otopilot
      düzeltmesinden sonra yeniden: aşağıda, madde 16.
16. **Kapı (hızlı), son:** adım ölçüsü ve otopilotun bırakma düzeltmesinden sonra 596 test geçti, kapsam %94,74
    (`data\araclar\simulasyon\kapi_7d2.log`). Arka planda iş yok; ekran kartı boş.

**Sahibine sorular (sabah; topluca):**

1. **Emniyet kuralı:** drone'un durduğu noktada bilinmeyen bölgenin kıyısı engel sayılmıyor, yalnız dolu küpler;
   durma yolunun ilerisinde kıyı engel sayılmaya devam ediyor. Gerekçe: bilinmeyen yer ancak oraya gidilirse tehlike;
   eski kuralla otopilot yerinde dönerken durup kalıyordu. Uygulandı; onaylıyor musun?
2. **Karar 0012'nin 30 s kuralı:** zincir koptuğunda öbür parçadaki kareler 30 s beklemeden döngü adayı olabilsin mi?
   Şimdi geri bakış en eski bakışa dönüp kuralın içinde çalışıyor (zincir koptuğunda en az ~30 s kaybı). Önerim: kural
   yalnız aynı parçadaki adaylara uygulansın (gerekçesi "yakın geçmiş zincirle zaten bağlı"; kopan zincirde bu doğru
   değil). Dokunmadım.
3. **Eğim çapası (14):** önerim kapalı kalması ve önce gimbal ile kamera arasındaki sabit eğim farkının kendi
   kayıtlarımızdan ölçülmesi; yanıtını bekliyorum.
4. **Commit:** `8af27cb`'den beri her şey (ICP'nin silinmesi, 10°, zincir ilkesi, Faz 7a, 7b ve 7c'nin ilk sürümü)
   çalışma kopyasında.
5. **0,8 m kuralının yorumu:** planlayıcı bunu yatayda, uçuş yüksekliğinin ±0,3 m bandındaki engellere uyguluyor; her
   yönde (3B) en az 0,5 m. Gerekçe: 3B uzaklıkla 1,2 m'de uçan drone için 0,75 m'lik bir masa bile engel; ICL
   odasında boş hücrelerin yalnız %17'si 0,8 m'yi tutuyordu. Onaylıyor musun?
6. **Dar kapı:** 0,8 m kuralıyla drone 1,6 m'den dar bir geçişten geçemez; ev kapıları 0,8–0,9 m. Kapıdan geçiş için
   ayrı bir kural mı olsun (ör. kapının ortasından, daha yavaş), yoksa keşif şimdilik tek odada mı kalsın?
7. **ToF'un 0,1 m'lik adımı:** ölçek hesabında bu yuvarlama hesaba katılsın mı? Önce kendi kayıtlarımızda ToF'un
   adımını ve ölçeğe etkisini ölçmeyi öneriyorum (uçuşsuz, kayıtlardan).
8. **Yolda bilinmeyenin kıyısı (emniyet):** bekçi durma yolunun ilerisinde bilinmeyenin 3B kıyısını engel sayıyor.
   Giderken kamera önün üstünü göremediği için drone yeni bir bölgeye girerken dur-kalk yapıyor: iki odalı keşifte
   kuzeydeki odaya geçerken 5 s'de 5 kez "dur: engel 0,20–0,25 m", gerçek engel 1 m'den uzaktaydı. Önerim: yolda kıyı
   yalnız drone'un boyu kadar bir bantta (uçuş yüksekliğinin ±0,15 m'si) sayılsın; dolu küpler her yönde sayılmaya
   devam etsin. Dokunmadım.
9. **Uzak derinlikte boşluk oyu (harita):** harita 6 m'den uzak derinliği hiç işlemiyor (Faz 4'te onayladığın "en uzak
   derinlik 6 m"). Bu yüzden uzak yüzeye giden ışın boyunca boşluk da işlenmiyor; büyük odada drone uzak duvara 6 m'den
   yaklaşmadan oranın boş olduğunu öğrenemiyor. Curious kipi iki odalı sahnede bu yüzden bir koşuda kuzeydeki odaya hiç
   girmedi. FUEL'de menzili aşan ışın menzile kadar boş sayılır. Önerim: 6 m'den uzak derinlikli ışınlar boyunca 4,8
   m'ye kadar (Nested'in %25'lik hatasına pay) boşluk oyu verilsin, yüzey yine yazılmasın. Simülasyonda sınarım,
   Nested'le duvar aşınması olursa geri alırım. Dokunmadım.
10. **Yükseklik çapası eşyanın üstünü zemin sanıyor (ölçek modülü):** ICL odasında ideal algıyla keşifte ikinci durak
    0,54 m'lik bir eşyanın üstündeydi (ToF 0,79 m). Barometre tanığı her ToF ölçümünü, kabul edilmese de son 15'lik
    ortancasına katıyor; drone 360 tarama boyunca (~30 ölçüm) eşyanın üstünde beklerken ortanca eşyanın düzeyine
    kayıyor ve eşyayı "zemin" diye doğruluyor (Nested'in zemini itiraz etse de: kural bir tanığın doğrulamasını yeterli
    sayıyor). Ölçüm kabul edilince yükseklik çapası drone'u eşyanın üstüne göre yerleştiriyor; döngü kapanınca graf
    drone'u 34,5 cm aşağı çekti (yatay hata 2,6 cm kaldı), harita kaydı, başlangıca dönüş yolu bulunamadı.
    31 Ekim'in göz denetiminde döngülü haritada çiftliğin yalnız yatakta kalması aynı nedenden olabilir. Önerim:
    barometre tanığının ortancasına yalnız kabul edilen ölçümler girsin (üç satırlık değişiklik); ölçeğin kayıtlardaki
    sonuçları biraz değişebilir, veri testleri yeniden ölçülür. Dokunmadım. Tanı: `data\araclar\simulasyon\sicrama.py`.
11. **Yukarı bakışın ölçeği (ölçek modülü; madde 15'teki bulgu):** +20°'lik bakışta zemin görünmediği için ToF o
    bakışın ölçeğini hiç ölçmüyor; çarpan benzer bakıştan (±20°) ödünç alınıyor, o da yoksa 1'e dönüyor (Faz 4a).
    ICL'de üç Nested koşusunda +20°'lik karelerin derinliği gerçeğinden %27–37 kısa, şekli doğru (%3–5): sorun
    yalnız ölçekte. Harita bu kareleri de alıyor; yüzeyler drone'a olduğundan yakın çiziliyor (sahte yakın engellerin
    olası bir nedeni, madde 10). Önerim: pencerenin ölçeğini çapalardan taşımak. Penceredeki çapaların derinliği,
    kendi pencerelerinde ölçeklenmiş derinlikleriyle karşılaştırılır; aradaki oran yeni pencerenin ölçeğini
    düzeltir. ToF zemini gördükçe genel ölçeği yine düzeltir. Önce simülasyonda sınarım, sonra kayıtlarda. Gerçek
    görüntüde bu etkinin boyu bilinmiyor; ICL'nin pişmiş ışığında tavan köşeleri koyu. Yukarı bakışta yalnız ölçek
    değil, kimi zaman yön de bozuluyor (madde 15'teki takılma: iki kare 6–7° yanlış). Dokunmadım.
12. **Düzelmeyen "dur" ve IMU şüphesi (otopilot; madde 15'teki takılma):** iki konu.
    - **Bırakma (uygulandı, onayın gerekli):** zincir dışı "dur" 30 s'de düzelmezse otopilot bırakır, pilot devralır.
      Önceden sonsuza dek bekliyordu: IMU şüphesi drone dururken hiç temizlenmediği için kilitleniyordu. Drone
      yerinde durur (DJI'ın konum tutması).
    - **IMU şüphesinin sınaması (öneri):** yön denetimi yukarı bakışta Nested'in hatasından da tutmayabiliyor;
      bekçi IMU'yu Nested'den ayıramıyor. Önerim: "IMU şüpheli" gelince otopilot gimbali −35°'ye indirip birkaç
      kare alsın. Yön denetimi orada tutarsa IMU sağlam sayılır, tarama yukarı bakışı atlayarak sürer; tutmazsa
      bırakır. Bu, senin "IMU şüphesinde dur ve uyar" kuralına bir istisna olur; o yüzden sormadan yapmadım.

## Sahibin kararları (2026-12-13)

Sahibi 2026-12-13'teki toplu listeyi yanıtladı (numaralar o listenin: 1–5 öncelikliler, 6–12 Faz 6, 13–19 Faz 5):

- **Verilenler:**
  - (1) Faz 6'nın işi commit'lendi, `main`'e birleştirildi ve GitHub'a gönderildi.
  - (2) Faz 6 bölündü: 6A kapandı; 6B (test uçuşları) uçuş planıyla yürür.
  - (3) Köprü 3.0.0'ın kurulumu ilk iş: sahibi telefonu bağlayınca.
  - (4) **Ticari hedef yok:** Kâşif bir okul projesi. Nested'in CC BY-NC 4.0 ağırlıkları kullanılabilir; Apache
    lisanslı modele geçme gereği kalktı (karar 0003'ün notu; "Sahibin açık işleri" 5 kapandı).
  - (7) Kumanda Mod 2'de (sahibi: "normal mod", hep öyle). Sahibinin notu: otonom uçuşta komut moddan bağımsız
    verilir (1.0'da da öyleydi; köprü hız komutu alıyor). Mod yalnız pilotun çubuklarını yorumlarken gerekiyor: kare
    seçicinin "konum tutuyor" sayması ve yatay denetim sağ çubuğa bakıyor.
  - (9) Döngü kapama harita iş parçacığında kalır.
  - (10) Eşikler başlangıç değeri olarak onaylandı; 6B'de veriyle iyileştirilir.
  - (12) Uzun oturumun sınırları şimdi önemsiz (sahibi: 30 dakikalık uçuş bile uç bir senaryo); iş listeden çıktı.
  - (16) ICP inceltmesi silinir.
- **Koşullu:** (15) yön (pusula) çapası bütün kayıtlarda ve birleşimlerde yeniden sınanır; her durumda
  kötüleştiriyorsa kapalı kalır (sahibinin şartı).
- **Sırada:** (13) 31 Ekim'in göz denetimi (sahibi bakıyor); (14) eğim çapası ondan sonra yeniden sorulur.
- **Açıklama istenenler** (açıklandı, karar bekliyor): (5) TensorRT'nin bedeli, (6) otonom gövde dönüşü, (8) canlıda
  köprü karesi, (11) scipy, (17) Faz 5'in kalite eşikleri, (18) döngünün yön sınırı, (19) hızlı uçuşta haritanın
  bozulması.

### Sahibinin ikinci yanıtları (2026-12-13 akşam)

- **(13) Göz denetimi:** döngüsüz haritada her yerde çift yüzey (koltuk, duvar, yatak); döngülüde büyük hata yalnız
  yatakta (çift yatak ve arkasındaki çift duvar), başka küçük hatalar da var. Döngü kapama belirgin iyileştiriyor.
- **(14) Eğim çapası:** 31 Ekim'in döngülü ve döngülü + eğimli haritaları yan yana açıldı; sahibinin yanıtı bekleniyor.
- **(5) TensorRT:** PyTorch kalır; TensorRT paketleri sanal ortamdan kaldırıldı (karar 0003, MOTOR).
- **(6) Otonom gövde dönüşü:** yazılmaz (otonom taramada drone her durakta zaten dönüyor; elle uçuşta öğüt yeter).
- **(8) Zincir ilkesi** (sahibinin sözü): "artık kopan zinciri bağlamaya ya da yamalamaya çalışmayacağız, o zincir en
  başında kopmayacak, ve bunu sağlamak için ne gerekiyorsa yapılacak, zincir koparsa, o zincir tekrar bağlanana kadar
  haritalama duracak." Uygulama planı (Faz 7a'dan önce yapılır):
  1. Yamalar kalkar: köprü karesi (kayıttan kipte de) ve parçalar arası telemetri köprüsü (`kasif.loop`'taki köprü
     yayı).
  2. Zincir koparsa yeni parça haritaya çizilmez: poz grafiğinde ilk kareye bağlı değildir. Döngü kapamanın tanıması
     onu eski haritaya doğrulanmış bir döngüyle bağlayınca ("yeniden bağlanma") haritalama sürer.
  3. İstasyon: "zincir koptu, haritalama durdu" durumu ve öğüt ("dur, son bilinen yere bak"). Otopilot: durur, son
     bilinen anahtar karenin yönüne bakar, yeniden bağlanmayı bekler; olmazsa başlangıca döner.
  4. Önleme: hız ve dönüş sınırları (0,3 m/s, 30°/s); kare seçici 15°'de bir kare alır; harita geride kalırsa drone
     bekler.
  5. Ölçüm: 31 Ekim, D ve veri setleri yeni kuralla yeniden işlenir; kaybolan harita payı ve çift duvarın değişimi
     raporlanır.
  **Sahibinin düzeltmesi:** ilke yalnız canlı motorda geçerli; eski kayıtlar kayıt motoruyla (bugünkü hâliyle,
  köprülerle) haritalanır, boşluk bedeli ödenmez (iki motor: kayıt ve canlı). **Uygulandı (2026-12-13):**
  `kasif.loop.Settings.bridge` (kayıt motorunda açık, istasyonda kapalı), `Status.paused` (zincir koptu, harita
  durdu), bekçide "zincir" bulgusu (elle uyarı, otonomda dur); testler ve belgeler (DONGU, ISTASYON, EMNIYET,
  karar 0011). Otopilotun yeniden bağlanma davranışı Faz 7'de.
- **(11) scipy:** sahibi sıfırların neden hesaplanmadığını sordu; açıklandı (sıfırlar ölçüm olmayan yerler; seyrek
  çözüm aynı sonucu verir). Sahibi onayladı: scipy kalır, sıfırlar hesaplanmaz.
- **(15) Pusula:** sahibi hangi veriyle sınandığını sordu (kendi 12 uçuş kaydımız; veri setlerinde pusula yok).
  Karar: yön (pusula) çapası bir sonraki emre kadar kapalı; ayrıntılı sınamaya gerek yok.
- **(17) Faz 5'in kalite eşikleri** onaylandı (KALITE).
- **(18) Döngünün yön sınırı 10°** (koda girdi: `kasif.loop.LOOP_TURN_DEG`; DONGU).
- **(19) Hızlı uçuşta haritanın bozulması:** ayrı iş açılmaz. Sahibinin sözü: "bizim projemiz için veri her şeyi
  belirliyor ve bu veri seti bizim için çok da iyi değil".
- **Otonomi planı onaylandı.** Planın soruları:
  1. süre dolunca başlangıca döner;
  2. "taranan alan" yok: otopilota **yalnız süre** verilir;
  3. sınırlar onaylandı (0,3 m/s, 30°/s, engelden en az 0,8 m, yerden ~1,2 m);
  4. yukarı bakış **+20°** (sahibi: pervane görüntüye girmiyor; köprünün sınırı yetiyor);
  5. alan sınırı yok.
- **FUEL:** depo incelendi ([inceleme/FUEL.md](inceleme/FUEL.md)): GPL-3.0, ROS 1, sürekli hızlı uçuş için. Önerim:
  kodunu kopyalamak değil, yöntemini (sınır kümeleri, global tur, yerel inceltme) Kâşif'e kendi kodumuzla taşımak.
- **Mini 3 Pro çalışması:** rapor [inceleme/SELIUNINA_2025.md](inceleme/SELIUNINA_2025.md); makale tarayıcıda
  açıldı.
- **Veri seti haritaları:** sahibi her veri setinden bir örnek istedi; TUM fr1/room, ICL-NUIM dizi 2, ETH3D sofa_1
  (bu dizide gerçek yüzey yok; harita ayrıca kuruldu), EuRoC V1_02 sırayla açıldı.

### Sahibinin dördüncü yanıtları (2026-12-13 gece)

- **Otopilotun iki kipi:** "360" (her durakta tam tarama, sonraki durak en iyi tek durak) ve "curious" (FUEL'in
  katmanları: sınır kümeleri, global tur, yerel inceltme; durakta yalnız hedef kümeye bakılır). Simülasyonda
  karşılaştırılır ([OTONOMI_PLANI](OTONOMI_PLANI.md), "Otopilot kipleri").
- **Köprünün telefona kurulumu ertelendi:** öncelik simülasyon (sahibinin sözü). Köprü 3.0.0 derli; APK asıl klasörde.
- **(14) Eğim çapası:** sahibi açıklama ve öneri istedi; verildi. Önerim: kapalı kalsın; önce gimbalin bildirdiği eğim
  ile kameranın gerçek eğimi arasındaki sabit fark kendi kayıtlarımızdan ölçülsün (zemine bakan karelerde Nested'in
  zemini ile gimbalin "aşağı"sı); fark varsa düzeltilip açılır. Sahibinin kararı bekleniyor.
- **Simülasyonun ilk adımı (7a):** ICL-NUIM oturma odası Open3D'yle (Filament, Vulkan, RTX 4060) Mini 3'ün kamerasıyla
  çiziliyor: renk ~25–35 ms, derinlik ~20 ms. Işık haritaları (EXR, yarım duyarlıklı, ZIP) kendi okuyucumuzla PNG'ye
  çevrildi (OpenCV'nin bu sürümünde EXR yok). Hazır sahne `data\simulasyon\icl_oturma_odasi\`; deneme aracı
  `data\araclar\simulasyon\sahne_deneme.py`. Sıradaki: sanal köprü (sahte köprünün sözleşme 3 sunucusu üstüne;
  H.264 kodlama PyAV'nin libx264'üyle).

- **Simülasyon, 7a'nın ilk sürümü (2026-12-14):** `kasif.sim` (sanal köprü, sanal drone, ışın izlemeli sahne, ICL
  hazırlığı), `scripts/simulasyon.py`, `LiveSource.stick` ve `protocol.stick`; sahte köprünün sunucusu `BridgeServer`
  olarak ayrıldı. Belge [SIMULASYON](bilesenler/SIMULASYON.md); 17 yeni test (birim ve bütünleşik).
  - Open3D'nin ekran kartı çizicisi (Filament, Vulkan) çizimlerin yaklaşık yarısında tamamen siyah kare döndürdü;
    yerine ışın izleme (işlemcide, kararlı, testlerde çalışır; yarım boyda kare başına ~50 ms).
  - Uçtan uca deneme: sanal ICL odasında gerçek istasyon (Nested), drone yerinde üç gimbal açısında döndü; 60
    anahtar kare, zincir bir kez koptu, haritanın gerçek yüzeye uzaklığı ortanca 8,3 cm (yalnız fikir verir). Araç
    `data\araclar\simulasyon\uctan_uca.py`, sonuç `data\simulasyon\kosular\uctan_uca_1\`.
  - **Bulunan eksik:** canlı kipte (`istasyon.py --canli`) istasyona kameranın kalibrasyonu verilmiyor (`panel.run`;
    kayıttan oynatmada veriliyor); Nested kamerayı kendisi kestiriyor. Düzeltilecek: hello'daki drone adıyla
    `calibration.find`; sanal köprü için de bir kalibrasyon dosyası.
  - Sıradaki: 7b (360 kipinde tarama ve otopilot), sonra 7c (curious kipi).

### Nihai hedef: otonom tarama (sahibinin isteği, 2026-12-13)

- Otopilot açılırken yalnız süre verilir; süre dolunca başlangıca döner (sahibinin ikinci yanıtı: alan hedefi ve alan
  sınırı yok).
- **Her durakta tarama:** ilk bakılan yönden (anlatımda "kuzey") başlayıp saat yönünde sekiz yön (45°'de bir); her
  yönde üç bakış: aşağı (−30…−45°), düz (0°), yukarı (+20…+30°); her bakışta tara ve haritala. Açılar başlangıç
  değeri: simülasyonda ve uçuşta ayarlanabilir.
- **Sonraki durak:** oluşan haritayla bir sonraki en verimli tarama yeri seçilir (algoritma araştırılıp seçilir;
  sahibinin isteği), oraya gidilir ve yeniden taranır.
- **Önce simülasyon, sonra gerçek uçuş.** Simülasyonun hata oranları yalnız fikir verir; sahibi aksini söylemedikçe
  kararlarda dikkate alınmaz (gerçek dünyanın kaydı simülasyonunkinden farklı). Ama kayıtları tutulur ve analiz
  edilir: hata neye göre artıyor, neye göre azalıyor.
- **Bugünkü durum:** köprü (sözleşme 3) uçuş komutlarını taşıyor (kalkış, iniş, eve dönüş, sanal çubukla hız, dur,
  gimbal) ve DJI'ın simülatörünü açabiliyor; ama yer istasyonunda otopilot yok (Python tarafı yalnız gimbal ve dur
  komutu yolluyor) ve 2.0'ın kendi simülasyon ortamı yok (1.0'dakiler arşiv). Köprünün gimbal sınırı +20°
  (`DroneLink.kt`); +30° istenirse yükseltilir.

### Bugünkü işler (2026-12-13)

- **Commit ve gönderim:** `8af27cb` (Faz 6A ve kararlar); `main` = `origin/main`.
- **Köprü 3.0.0** asıl klasörde derlendi, birim testleri geçti (`data\araclar\oturum_20261213\kopru_derleme.log`). Telefon USB'yle
  bağlanınca kendiliğinden kurulacak (`data\araclar\oturum_20261213\kopru_kurulum.log`); sonra masada el sıkışma.
- **Göz denetimi (13):** 31 Ekim'in döngüsüz ve döngülü haritaları yan yana açıldı (`data\araclar\oturum_20261213\yan_yana.py`; iki renk:
  uçuşun ilk yarısı kırmızı, ikinci yarısı mavi). Sahibinin yanıtı bekleniyor; sonra eğim çapası (14) sorulur.
- **Pusula sınaması (15):** 12 uçuş kaydı (odada 10, dışarıda 1 Kasım ve D) × iki kip × 12 değişke: döngüsüz, 5° ve
  10° yön sınırlı döngü; her biri pusulasız ve pusulalı, eğimsiz ve eğimli. Araç `data\araclar\oturum_20261213\pusula_sinama.py` (Faz 5'in
  `ucus_dongu.py`'sinden; kod asıl klasörün `main`'inden okunur, sınama sürerken değişmesin); sıra `pusula_sira.sh`;
  sonuçlar `data\analiz\harita\pusula_20261213\`. Uygun kayıtların dökümü `data\araclar\oturum_20261213\kayit_taramasi.log`.
  - **Bulgu:** poz grafiği yalnız bir döngü kapanınca çözülüyor. Döngü kapanmazsa çapalar (yükseklik, pusula, eğim)
    hiç etki etmiyor: D'de dört döngüsüz değişke bire bir aynı. Faz 5'teki "pusula döngüsüz etkisiz" sonucu bu
    yüzden; araç artık uçuşun sonunda grafiği bir kez çözüp ayrıca ölçüyor ("son"). Canlıda grafiğin döngü
    beklemeden de çözülmesi (ör. birkaç anahtar karede bir) ayrı bir karar konusu.
  - **Bellek:** aracın ilk sürümü her değişkenin alt haritalı haritasını koşu boyunca bellekte tutuyordu; uzun
    uçuşlarda süreç 20 GB'a çıktı (sahibi Görev Yöneticisi'nde fark etti, 2026-12-13). Sıra durduruldu, araç
    düzeltildi: derinlikler bir kez saklanıyor, haritalar en sonda değişke değişke kurulup siliniyor; süreç 10 GB'ı
    aşarsa koşu kendini durduruyor. Yeni sürüm D'de ~3 GB. İlk sürümün altı koşusunun sonuçları
    `data\analiz\harita\pusula_20261213\v1\`; sıra yeni sürümle baştan (20:22).
  - **Sahibinin isteğiyle durduruldu** (2026-12-13, 20:35). Yeni sürümle yalnız D'nin iki koşusu (kayıttan ve canlı
    kip) bitti; ilk sürümle D, 31 Ekim ve 5 Kasım (v1 klasörü). Kalan kayıtlar sınanmadı; yön çapasının kararı (15)
    bekliyor. Sürdürmek için `pusula_sira.sh`'deki listeden biten kayıtlar çıkarılıp sıra yeniden başlatılır.
- **ICP inceltmesi silindi (16):** `kasif.loop`, `kasif.datasets` (`--icp`), testi ve DONGU.md. Commit'lenmedi.
- **Otonomi:** araştırma ve plan, [OTONOMI_PLANI](OTONOMI_PLANI.md); PLAN'a Faz 7 eklendi. İlk gerçekçi sahne
  diskte: ICL-NUIM oturma odasının dokulu ve ışıklı modeli (`data\veri_setleri\icl\living_room_model`).

## Sahibin kararları (2026-12-10 öğleden sonra)

- **Depo herkese açık, ama yeni ve temiz bir kopyayla** (CV'deki bağlantı için): `github.com/Runomm/Kasif`; yalnız
  2.0 ve kök belgeler, geçmişi 2.0'ın ilk commit'inden. Denetimde anahtar çıkmadı; GPS olarak yalnız simülatörün
  İstanbul varsayılanı var. Ama asıl deponun geçmişinde gizlilik kuralına aykırı üç görüntü var (1.0, 28 Ekim; sonra
  silindi): asıl depo özel kalır.
- **`main`'e birleştirme ve gönderim:** Faz 3–5'in dalı `main`'e birleştirildi (ileri sarma), asıl depoya ve
  public kopyaya gönderildi (sahibinin onayı; önceki "ilk hesap birleştirir" kararının yerine).
- **Lisans:** Kâşif'in kodu Apache 2.0 (kökte `LICENSE`; public kopyanın süzgecine eklendi). README'nin "Lisans" bölümü
  DA3'e atıf yapıyor: kodu Apache 2.0, Kâşif'in kullandığı DA3NESTED-GIANT-LARGE-1.1 ağırlıkları CC BY-NC 4.0 (Lin vd.,
  2025, arXiv:2511.10647). Ticari hedef açık kalıyor ("Sahibin açık işleri" 5): ticari olursa Apache lisanslı
  DA3-Base/Small ile DA3Metric-Large'a geçmek ya da ByteDance'tan lisans almak gerekir.

## Sahibin kararları (2026-12-10 öğle)

- **Commit:** köprü karesinin kalıcı hâli, Faz 4'ün kapanışı ve Faz 5'in bütün işi commit'lendi (sahibinin isteği;
  dalın son commit'i: git log). Push ayrıca onay ister.
- **31 Ekim'in zemini düz değil:** sahibi yere bilerek eşya bırakmış; zemindeki "dalga" ve "kalınlık" gerçek cisimler,
  hata değil. Bu kayıtta zeminin düzlüğü ölçü olarak kullanılmaz (FAZ4C, OLCEK, HARITA, FAZ5B ve sunum düzeltildi).
- Sahibi kalan önerilerin gerekçelerini sordu; yanıtlandı. Kararlar "Sahibine sorulacaklar"da bekliyor. Gerekçeler
  için D'de pusula çapası da denendi (`data\araclar\faz5_20261210\ucus_d_pusula.log`).

## Sahibin kararları (2026-12-10)

- **Ölçek kuralı ve belgeler commit'lendi** (`311918a`, sahibinin isteğiyle).
- **Köprü karesi kayıttan kipte kalıcı:** hızlı dönüş kareleri zinciri bağlar, haritaya çizilmez; şüpheli ya da
  bağlanamazsa hiç alınmamış sayılır (`kasif.chain`, `kasif.replay`, `Map.add(draw=False)`; ZINCIR, HARITA, karar
  0011). Canlı kipte karar Faz 6'da. Kodla ölçüldü (31 Ekim, kayıttan kip): tek parça, 108 anahtar kare, 9 köprü karesi
  (2'si atlandı); iki yarı yine 4,2° ayrı (döngü kapamayı bekliyor). Tam kapı 439/440: kalan tek test yeniden
  başlama (11,0 s; sahibinin 2026-12-09'da kabul ettiği aşım).

## Yatırımcı tanıtımı (2026-12-13)

Sahibinin isteği: "yatırımcı olmayı düşünen birisini etkilemek için elimizdeki verilerden birkaç çıktı". claude.ai'de
sahibine özel bir sunum (Slides türü, 12 slayt; sahibi Kâşif'e özel görünümü seçti): sorun, çözüm, dört kanıt (derinlik,
harita, döngü kapamalı yol, kendi uçuşlarımızın sayıları), canlı sistem, ölçülen kalite, aşama, riskler (lisans dahil),
sonraki adım. Görseller yalnız herkese açık veri setlerinden (gizlilik kuralı):
- TUM fr1/desk kare 300: Nested'in derinliği Kinect'e göre ham hâlde piksellerin %96'sında %10 içinde, ölçek
  düzeltilince ortanca hata %0,7 (`data\tanitim\tum_masa_*.png`);
- TUM fr1/room: 92 anahtar kare, döngü kapamayla yolun hatası 11,5 → 8,0 cm, 8 döngü (`data\tanitim\tum_oda_yol.json`);
- ICL-NUIM'in harita karşılaştırması (`docs\sunum\gorsel\faz4a_icl_traj2.jpg`).
Betikler ve sunumun dosyalarının kopyası `data\araclar\tanitim_20261212\`. Sunumda sahibinin dolduracağı iki yer var:
pazar büyüklüğü ve kaynağı (sorun slaytı), aranan yatırım, kullanım ve iletişim (kapanış).

## Sahibin talimatı (2026-12-11 gece)

Sahibinin sözü: "şimdilik bu kararları erteleyelim ... faz 6 bitince faz 6 kararlarıyla birlikte incelerim. şimdi faz 6
bitene kadar durma, 100mb'den büyük indirme yapma, kullanımın biterse yenileninceye kadar bekle ardından devam et ...
bana sorman gereken onayımı almak gereken bir şey olursa yarın tek seferde hepsini bana sorarsın".

- Faz 5'in yedi kararı ("Sahibin talimatı (2026-12-10 gece)" altındaki liste) ertelendi: Faz 6'nın kararlarıyla birlikte
  sorulur.
- Faz 6 bitene kadar çalışılır; kullanım sınırında yenilenince kaldığı yerden sürer. İndirme 100 MB'ı geçmez.
- Onay gerektiren her şey aşağıdaki listeye yazılır, yarın topluca sorulur. Commit yalnız sahibinin isteğiyle: iş
  çalışma kopyasında birikir. Uçuş, telefona köprü kurulumu ve dron gerektiren her şey sahibiyle yapılır.

### Sahibine sorulacaklar (Faz 6; topluca; yanıtlandı 2026-12-13: "Sahibin kararları (2026-12-13)")

Sahibinin 2026-12-12 talimatı: "gerekli her şeyi indir ve faz 6 bitene kadar devam et ardından benim tarafımdan
verilmesi gereken kararları listele". İndirmeler yapıldı (TensorRT 2,19 GB, scipy 37 MB). Kararlar:

1. **Commit ve `main`'e birleştirme:** Faz 6'nın bütün işi çalışma kopyasında (dal
   `claude/kasif-project-continuation-feb56e`), commit'lenmedi. GitHub'a gönderme ayrıca onay ister.
2. **Köprü 3.0.0'ın telefona kurulumu ve 6B uçuşlarının zamanı** ([UCUS_PLANI](UCUS_PLANI.md)): eski köprü (2.0.1)
   yeni istasyonla bağlanmaz (sözleşme 3). Kurulum `main`'e birleşince asıl klasörde (`gradlew installDebug`).
3. **TensorRT ve karar 0003** ("sürüm TensorRT'ye çevrilir"): denendi, toplam kazanç tahmini %22, bedeli büyük
   ([MOTOR](bilesenler/MOTOR.md)). Önerim: karar 0003 "PyTorch kalır; TensorRT ekran kartı değişince yeniden
   denenir" diye güncellensin ve TensorRT paketleri sanal ortamdan kaldırılsın (3,2 GB; kilit dosyasında yoklar).
4. **Faz 6'nın ikiye bölünmesi:** 6A (yazılım, masa ve kayıt testleri; rapor FAZ6A, kapı geçti) ve 6B (test uçuşları).
   Önerim: evet; 6A kapanır, 6B uçuş planıyla yürür.
5. **Otonom gövde dönüşü** (fark kalibrasyonu): 60 s dönüşsüz geçerse sanal çubukla kısa bir gövde dönüşü (2026-11-27
   kuralın). Önerim: sanal çubuk planlama ve keşifle gelsin (önce simülatörde); o zamana kadar pilota öğüt.
6. **Kumandanın modu:** hız ve yatay denetimleri sağ çubuğu yatay hareket sayıyor (Mod 2, DJI'ın varsayılanı).
   Kumanda başka moddaysa söyle.
7. **Canlıda köprü karesi** (Faz 3'ten kalan): önerim kapalı kalsın; hızlı dönüşü "yavaş dön" öğüdü önlüyor.
8. **Döngü kapamayı ayrı iş parçacığına almak:** önerim gerek yok (OpenBLAS düzeltmesi ve seyrek çözümle döngü adımı
   en çok 2,1 s, ortanca 6 ms).
9. **Eşikler** (başlangıç değerleri; uçuşta veriyle iyileştirilecek): hız denetimi (Nested'in yatay yolu ≤ DJI'ınkinin
   1,5 katı + 0,3 m), yatay denetim (0,4 m + kameranın dönüş payı 0,16 m), emniyet eşikleri
   ([EMNIYET](bilesenler/EMNIYET.md)), "yavaş dön"ün 30°/s'si.
10. **Bilgi:** scipy kilit dosyasına eklendi (poz grafiğinin seyrek çözümü için); itiraz yoksa kalır.
11. **Uzun oturumun sınırları** (uzun oynatma, FAZ6A): istasyonun belleği anahtar kare başına ~10 MB (2 saatte ~10 GB),
    döngü adımı grafikle uzuyor (1000 karede en çok 10,5 s). Mini 3'ün bir pilinde (~30 dk) ~2,5 GB ve en çok ~4 s.
    Önerim: 6B'den sonra ayrı bir iş (kapanmış alt haritaları sıkıştırmak, döngüde yalnız etkilenen bölgeyi çözmek).

Ertelenen Faz 5 kararları aşağıda ("Sahibin talimatı (2026-12-10 gece)"): eğim çapası, yön çapası, ICP kodu, Faz 5'in
eşikleri, döngünün yön sınırı, 31 Ekim haritasına göz denetimi, hızlı uçuşta haritanın bozulması.

## Sahibin talimatı (2026-12-10 gece)

Sahibinin sözü: "faz 5 bitene kadar durma, 100mb'den büyük indirme yapma, kullanımın biterse yenileninceye kadar devam
et ... bana sorman gereken onayımı almak gereken bir şey olursa yarın tek seferde hepsini bana sorarsın".

- Faz 5 (alt haritalar ve döngü kapama) bitene kadar çalışılır; kullanım sınırında yenilenince kaldığı yerden sürer.
- İndirme 100 MB'ı geçmez; daha büyüğü gerekirse iş orada bekler ve yarın sorulur.
- Onay gerektiren her şey aşağıdaki listeye yazılır, yarın sahibine topluca sorulur. Commit yalnız sahibinin isteğiyle:
  iş çalışma kopyasında birikir.

### Sahibine sorulacaklar (topluca; sahibi gerekçeleri sordu, 2026-12-10 öğle; yanıtlandı 2026-12-13: "Sahibin kararları (2026-12-13)")

1. **Eğim çapası** (öneri: yerçekimi, gimbalden): ölçüler iki yönlü. 31 Ekim'de yarılar arası dönme 3,3° → 2,4°
   (pusulayla 1,7°); D'de dış zeminin eğimi 2,1° → 0,5°, dikey başa dönüş tahtaya yakın (+9 → +19 cm; tahta +26). Ama 31
   Ekim'de zeminin tepe noktası yayılıyor (±5 cm içindeki pay %44 → %28; yerdeki eşyalar iki haritada da aynı, fark
   karelerin zeminlerinin birbirini daha az tutmasından olabilir). Önerim: göz denetiminde döngülü ile döngülü+eğim
   haritalarını karşılaştır; zeminde ve masada çift yüzey görmüyorsan açılsın.
2. **Yön çapası** (pusula): 31 Ekim'de küçük iyileşme (dönme 3,3° → 2,9°); D'de tek başına etkisiz (başa dönüş 1,87 m),
   döngüyle kötüleştiriyor (0,60 → 0,70 m): pusula ile görüntü D'de ~9° anlaşamıyor. Önerim: kapalı kalsın.
3. **ICP inceltmesi** (deneme, kapalı): veri setlerinde döngünün ölçüm hatası 3 kat büyüdü (EuRoC 8–12 → 31–33 cm),
   ATE kötüleşti. Önerim: kod kaldırılsın (FAZ5B, "ICP inceltmesi").
4. **KALITE'nin Faz 5 eşikleri** (öneri, KALITE "Eşiklere notlar"): gerileme koruması (döngülü ATE döngüsüzden en çok 1
   cm kötü), ATE ortancası (TUM ≤ 10, ICL ≤ 12, ETH3D ≤ 15, EuRoC ≤ 30 cm), yanlış yer döngüsü 0.
5. **Döngünün yön sınırı:** D'de doğru görünen döngüler yön denetiminde (8,5–9,3° > 5°) elendi; sınır 10° olunca tek
   döngü başa dönüş hatasını 1,87 m'den 0,60 m'ye indirdi. Önerim: 10° (`kasif.loop.LOOP_TURN_DEG`).
6. **31 Ekim'in döngülü haritasına göz denetimi** (çift duvar azaldı mı?). `C:\Projects\DroneHaritalama\2.0\data\analiz\harita\faz5_20261210\` altında: `..._kayit_dongulu.ply`
   (Faz 5'in varsayılanı), `_dongusuz.ply` (karşılaştırma), `_dongulu_iki_yari.ply` (iki renk: uçuşun ilk yarısı
   kırmızı, ikincisi mavi), `_dongulu_egim.ply` (eğim çapasıyla). Açmak için: `& C:\Projects\DroneHaritalama\2.0\.venv\Scripts\python.exe C:\Projects\DroneHaritalama\.claude\worktrees\sleepy-newton-1d052f\2.0\scripts\harita.py --ac
   C:\Projects\DroneHaritalama\2.0\data\analiz\harita\faz5_20261210\20261031_000429_514_kayit_dongulu.ply`
7. **Hızlı uçuşta haritanın bozulması** (açık sorun; EuRoC V1_03, V2_02, V2_03): ayrı bir iş olarak incelensin mi?

## Sahibin kararları (2026-12-09, akşam)

- **Yükseklik çapası:** tek zeminli çapa (bütün parçalar ilk parçanın zeminine bağlı) Faz 5'te poz grafiğinde kurulur;
  o zamana dek kodda kapalı. Parçalar arası zemin basamağı sahibine sade anlatıldı.
- **Köprü kareleri** ("Faz 3'ten kalan sorular" 2): hızlı dönüş kareleri haritaya işlenmez, ama zinciri koparmamak için
  basamak olarak kullanılabilir; sahibi sınanmasını istedi (31 Ekim, canlı kip; betik
  `data\araclar\goz_20261209\parca_olcumu.py`, kip `canli_kopru`). Sonuç: 353. saniyedeki kopma kalktı (dört hızlı
  kare zinciri tutarlı taşıdı), ama 470. saniyedeki dönüşün iki hızlı karesi şüpheli çıktı ve zincir orada koptu: yine
  iki parça (61 ve 47 kare), köprü 2,9° dönük, iki kopya arası 20 cm. Hızlı kareleri haritaya çizmemek ilk parçanın iç
  tutarlılığını iyileştirdi (yarılar arası dönme kayıttan kipte 5,6°, böyle 3,4°, canlıda 2,6°; kaba ölçü).
- **Haritanın başlangıç değerleri:** onaylandı (küp 4 cm, en uzak derinlik 6 m, en az 1 kare; başlangıç değerleri,
  veriyle iyileştirilir).
- **İnsan tespiti:** plana aday iş olarak girdi; Faz 5'in yanında değil, en son rötuşta yapılacak ("Son rötuş").
  Canlıdaki süreli "şu an burada biri var" katmanı Faz 6'nın emniyet denetçisine önerildi.
- **`main`'e birleştirme:** ilk hesaptaki model yapacak.
- **Commit:** günün belge değişiklikleri sahibinin isteğiyle commit'lendi.
- **D uçuşunun ölçek pürüzü:** sahibinin isteğiyle ölçüldü. Neden dikey hız değil; eğik bakışta ToF ile kamera farklı
  yüzeyleri ölçüyor (dışarıda zemin düz değil). Önerilen kural benzetimde D'yi düzeltiyor (1,58 → 1,06), 31 Ekim'e
  dokunmuyor (OLCEK, "Ölçüm"); koda girmesi sahibinin kararında ("Sahibin kararını bekleyenler", Faz 4, 8).
- **70°'lik sıçrama sınırı:** sahibinin isteğiyle sınandı (köprü kareleriyle canlı kip): yardım etmedi; kopma 3,7 s
  kaydı (474,7 s), çift duvar aynı (köprü 3,4°, kopyalar arası 18,7 cm). Neden: 470. saniyedeki dönüşün üç karesi art
  arda şüpheli çıktı ve "son 3 kare" kuralı eski çapaları havuzdan düşürdü. 45° kalıyor. Sıradaki deneme önerisi:
  şüpheli çıkan köprü karesi çapa havuzunu boşaltmasın ("Sahibin kararını bekleyenler", Faz 4, 9).
- **Ölçek kuralı ve köprü havuzu denemesi:** sahibi ikisini de onayladı. Sonuç (2026-12-10):
  - Ölçek kuralı koda girdi (`kasif.scale`, `NEW_VIEW_JUMP` 0,35; iki test; OLCEK): D'nin kayıttan kipinde ölçek
    1,58 → 1,10; 31 Ekim (1,174) ve EuRoC (yol hatası ortancası 45,5 cm) değişmedi. Tam kapı: 435 testin 434'ü,
    kapsam %98,38; kalan yeniden başlama 10,1 s (sahibinin kabulü içinde). Betikler `data\araclar\olcek_20261209\`.
  - Köprü havuzu denemesi (31 Ekim, canlı kip; kod değişmedi): zincir uçuşun tamamında kopmadı (108 kare tek parça,
    iki köprü karesi atlandı), zeminin eğimi 3,0° → 1,8°. Ama uçuşun iki yarısı yine 4,2° ve 16 cm ayrı: çift duvarın
    asıl kaynağı köprü değil, zincirin biriken dönme kayması (öğleden sonraki yorumun düzeltmesi). İlacı döngü kapama.
    Haritası `data\analiz\harita\goz_denetimi_20261209\20261031_000429_514_canli_kopru_tut_yarilar.ply` (iki yarı iki
    renk).

## Sahibin kararları (2026-12-09, öğleden sonra)

Sahibi göz denetimini yaptı ve Faz 4'ün kararlarından bir kısmını verdi:

- **Göz denetimi** (31 Ekim oda uçuşu, iki kip): iki haritada da bir duvar ve önündeki kanepe iki kez çizilmiş, biri
  öbürünün önünde. Kayıttan kipte kapılı duvar ve bir köşenin duvarları kaymış; canlı kipte aynı duvarlar öbür
  duvarlarla hizalı. Claude'un yorumu:
  - Çift duvar: iki kipte de zincir bir kez kopuyor (2 parça). İkinci parça eskisine telemetri köprüsüyle bağlanıyor
    (DJI'ın hızının toplamı ve barometre; hız 0,1 m/s adımla, kaba; ZINCIR, "Parça köprüsü"). Köprünün birkaç on
    cm'lik hatası aynı duvarı ikinci kez, kaymış çizdirir; parça içindeki kayma da katkı verebilir. İkisinin ilacı
    döngü kapama (Faz 5); bu uçuş Faz 5'in kendi uçuşumuzdaki sınaması olur.
  - Kayıttan kipin fazladan kayması: gevşek sınırlarla (dönüş sınırı yok, netliğe bakılmaz) canlıda reddedilen hızlı
    dönüş kareleri de zincire giriyor; o bölgede yerleri bozmuş olabilir (ya da kipler farklı yerde koptu ve köprü o
    duvarlara denk geldi). Karar 0011'in koşulu tutmadı: kayıttan kipin sınırları daha da gevşetilmez.
  - Ölçüm (2026-12-09, sahibinin onayıyla; `data\araclar\goz_20261209\parca_olcumu.py`, haritalar
    `data\analiz\harita\goz_denetimi_20261209\`): uçuş 11,7 dk. Canlı kip 353. saniyedeki çok hızlı dönüşün (87–171
    °/s) karelerini reddetti; sonraki kare 87° ötede kaldı, zincir koptu (parçalar 51 ve 50 kare). Kayıttan kip o
    dönüşü dört hızlı kareyle tutarlı geçti (ortak kare farkı ≤ 3 cm), ama 470. saniyedeki ikinci dönüşün (40 °/s) iki
    karesi şüpheli çıktı (13 ve 61 cm) ve zincir orada koptu (61 ve 47 kare). Köprü ikinci parçayı canlıda 4,5°,
    kayıttan kipte 2,9° dönük koydu; iki kopya arasındaki uzaklığın ortancası 13 ve 20 cm, ICP'yle çakıştırılınca ~7 cm
    (döngü kapamanın kaba önizlemesi; düzeltilmiş haritalar klasörde). Parça içinde ilk parçanın iki yarısı arasında
    canlıda 2,6°, kayıttan kipte 5,6° (yarılar az örtüştüğü için kaba).
  - Yorum (2026-12-10'da düzeltildi: asıl kaynak köprü değil, zincirin biriken dönme kayması; "Sahibin kararları
    (2026-12-09, akşam)"): çift duvarın asıl kaynağı parça köprüsü; sahibi iki renkli haritada doğruladı: odanın iki
    yarısı iki ayrı parça, birleşme yerlerinde kayma var; ICP'yle düzeltilmiş haritada koltuk doğru yerine geçti.
    Kayıttan kipte kayan duvarlar da büyük olasılıkla o kipin kendi kopmasından (470. saniye) sonra görülenler; canlı
    kip orada kopmadığı için hizalı. Hızlı dönüş kareleri karışık: 353. saniyede köprü
    işini gördü, 470. saniyede şüpheli çıktı (denetimler yakaladı).
- **Yeniden başlama testi:** Faz 4 kapısındaki 11,0 s kabul; ek test yok. Sahibinin gerekçesi: o sırada arka planda
  kendi işleri çalışıyordu; uçuşta böyle bir gecikme beklenmiyor, olsa da 1 s önemli değil. Eşik 10 s olarak yazılı
  kalır (KALITE); kapıda bu kadarlık aşım bu kararla kabul.
- **6 karelik arka plan katmanı:** öneriye katıldı: asıl sorun kayma; döngü kapamadan sonra yeniden değerlendirilir.
- **Güvenlik payı:** öneriye katıldı: sorgunun yarıçapı drone'un kendi yarıçapı (Mini 3'te pervaneleriyle ~20 cm)
  artı en az 30 cm, yani ~50 cm; döngü kapamadan sonra yeniden.
- Yükseklik çapası ve ToF'la ölçek için daha sade anlatım, üç küçük madde (başlangıç değerleri, `main`'e birleştirme,
  sarı alanın sınanması) için açıklama istedi (anlatıldı; kararlar bekliyor).
- **ToF'la ölçek:** öneriye kesinlikle katıldı: açık (dik zemin ve benzer bakış kurallarıyla). Sorusu: bunu ileride
  VO'yla yapmayı planlamamış mıydık? Yanıt: VO'nun plandaki işi Nested'in 0,6 s'lik aralarını doldurmak (PLAN, karar
  0004). Tek kamera mutlak boyu bilemez; zemindeki deseni izleyen VO pikseli metreye çevirmek için zemine uzaklığı
  bilmeli, onu ToF verir. VO ölçeği ToF'tan alır, onun yerini tutmaz; ToF kameradan bağımsız olduğu için kameranın
  düştüğü yerde (karanlık, bulanık, desensiz) de ölçer.
- **Yatay hata:** döngü kapamadan sonra değerlendirilecek.
- **Yön ve kuzey:** sahibine göre hatanın çoğu dönüşte ve bu yalnız kuzeyi şaşırtır; her uçuşun başında kuzeyi söylemek
  haritayı döndürür. Claude'un yanıtı: haritayı kuzeye çevirmek zaten otomatik (DJI'ın pusulası: x doğu, y kuzey) ve
  sabit bir dönme zararsız. Ama yol hatası bütün yol gerçeğe en iyi oturtulduktan sonra ölçülüyor; kalan, uçuş boyunca
  biriken yön kayması: göreli konumu bozar (3°'lik yön hatası 5 m'de ~26 cm), çift duvarı da o yapar. İlacı döngü
  kapama; öneri olarak "yön çapası" (yönü pusulaya bağlamak; pusula iç mekânda zayıf, PLAN) Faz 5'te denenebilir.
- **Yükseklik çapası:** kapalı kalmasına itiraz etti; dikey hatadan yatay hatanın tahmin edilip edilemeyeceğini sordu.
  Yanıt: dikey hata ölçek hatasını yakalar (ToF'la ölçek bunu kullanıyor), yön kaymasını yakalayamaz (drone dönünce
  yüksekliği değişmez); yatay hatanın çoğu yön kaymasından. Dikey düzeltmenin büyüklüğü zincirin sağlığı için uyarı
  ışığı olabilir (ölçülmeli). Öneri "açık"a döndü ("Sahibin kararını bekleyenler", Faz 4, 1).
- **Göz denetiminin ölçümü doğrulandı:** sahibi iki renkli haritalarda gördü: odanın iki yarısı iki ayrı parça,
  birleşme yerlerinde kayma; ICP'yle düzeltilmiş haritada koltuk doğru yerine geçti. Onayladıkları: asıl çözüm döngü
  kapama (Faz 5); daha az kopma için yavaş dönüş uyarısı ve "dur, bak" (Faz 6). Hızlı dönüş karelerinin köprü olması
  ("Faz 3'ten kalan sorular" 2) sade anlatıldı; kararı Faz 6'da.
- **Yön çapası:** sahibinin isteği: DJI'ın pusulasına da çapa atılsın; döngü kapama sınanırken denensin (Faz 5).
- **Yükseklik çapası:** 31 Ekim'de açık ve kapalı karşılaştırması onaylandı ve yapıldı: parça içinde zemin ToF'un
  düzeyine oturuyor, parçalar arasında 7–11 cm basamak açılıyor ("Sahibin kararını bekleyenler", Faz 4, 1; OLCEK).

## Sahibin kararları (2026-12-09, gece)

- **Faz 4 tamamen bitene kadar devam** (4b ve 4c): "kullanımın biterse yenilenince kaldığın yerden devam et". Sahibi
  uyuyor; sorular not edilip sona bırakılır.
- **İndirme sınırı:** bilgisayar mobil veride. ~100 MB'a kadar sorun yok, 124–130 MB da olur, **200 MB asla geçilmez**.
  İndirmesiz ilerlenemiyorsa orada durulur ve sahibine bildirilir (TartanAir V2 bu yüzden yok; boşun gerçeği TUM ve
  ICL-NUIM'in gerçek derinliğinden).
- **Faz 4a'nın kararları Faz 4 bitince** (yukarıda, "Sahibin kararını bekleyenler").

## Sahibin kararları (2026-12-08)

- **İndirme serbest** (hızlı internette): "indirme gerektiren her şeyi yapabiliriz." İndirilenler: Open3D ve
  paketleri (~111 MB'ın ~103 MB'ı; Jupyter paketleri gereksiz, kurulmadı), ICL-NUIM oturma odası (~2,2 GB).
- **Döngü kapamanın yolu değişmiyor:** "A yolundan hiç bir değişiklik yapmadan devam edebilirsin." Faz sırası da aynı:
  önce Faz 4a.

## Sahibin kararları (2026-12-07, akşam)

- **Döngü kapamanın yolu: A** ([karar 0012](karar/0012-dongu-kapama-yolu.md)): Map2SLAM'in yöntemi (parmak izi, benzer eski
  kare, çifte kontrol, kırılabilir yaylar), göz olarak Nested. Faz 5'te.
- **Şimdilik indirme yok:** sahibi mobil veriden çalışıyor. Faz 4a diskteki verilerle (TUM'un Kinect derinliği, EuRoC
  odalarının lazer taraması) yapılır; paket 2 (ICL-NUIM, TartanAir V2) sonra.

- **Kare seçicinin amacı ve iki kipi** (karar 0011'e eklendi): amaç kalitesiz alanı boş bırakmak değil, sezip yeniden
  çektirmek. Canlıda titiz; kayıttan işlerken gevşek (risk yok, yolda boşluk kalmasın; sonuç insan gözüyle denetlenir,
  sorun yoksa daha da gevşetilir). Uygulandı: `selector.LIVE` ve `selector.REPLAY` (SECICI, "İki kip").
- **Deney yöntemi:** tek değişken; Nested ya da zincir sınanırken seçicinin sınırları kaldırılabilir, kendi uçuş ve
  sistem testlerinde seçici canlı kipte.
- **Eşikler onaylandı, kalıcı değil:** ortak kare 10 cm / 3°, yön 5°, dikey 15 cm, sıçrama 45° başlangıç değerleri;
  iş ilerledikçe iyileştirilir. Sahibinin önerisi: ortak kare 15 cm'ye çekilebilir, sınansın. Sonuç (ZINCIR,
  "Ölçüm"): karışık; tavanda ve tekrarlı dokuda daha az şüpheli kare, yere bakan kamerada, döngülü TUM'da ve EuRoC'un
  zor dizisinde 2–4 cm kötü. Sınır 10 cm kaldı; kendi uçuşlarımız ve harita gelince yeniden.
- **Seçicinin iki kipi D kaydında** (tek değişken): kayıttan kip 8 anahtar kare fazla işledi (73 ret → 0); parça
  sayısı ve başa dönüş hatası bu uçuşta değişmedi (yatayda 186 → 199 cm). Tek uçuş; asıl ölçüt harita (Faz 4).
- **Açık işler her fırsatta hatırlatılır** (yukarıda, "Sahibin açık işleri"; AGENTS).
- **Faz 5'in yolu:** karar vermeden önce sahibi sade bir kıyas ve mimari raporu istedi:
  [inceleme/DONGU_KAPAMA.pdf](inceleme/DONGU_KAPAMA.pdf) (kaynağı `sunum\DONGU_KAPAMA.html`).

## Sahibin kararları (2026-12-07)

- **Faz 3 kapandı.** Ertelenenlerin yeri onaylandı: 6 karelik arka plan katmanı ve ToF'la ölçek düzeltmesi Faz 4a'ya,
  poz grafiği Faz 5'e (döngü kapamayla), hız ve yatay denetimler Faz 6'ya (köprü kumanda çubuklarını okuyunca).
- **`main`'e birleştirme ve GitHub'a gönderim bir önceki modelde** (ilk hesap): "senin yaptıklarınla senden önceki
  geçmiş arasında bir köprü olacak, onun hafızası daha eski." Bu oturum birleştirmez.
- **Döngü kapama için LingBot-Map 2.0 düşünülüyor** (sahibinin planı). İnceleme:
  [inceleme/LINGBOT_MAP2SLAM.md](inceleme/LINGBOT_MAP2SLAM.md). Karar Faz 5'in başında.
- **Sahibinin notu (köprü karesi):** elimizdeki veriler bu sistem için ideal değil. Son üründe otomatik pilot,
  sistemin gereklerine göre çeker; elle uçuşta pilota yönlendirme yapılır.

## Sahibin kararları (2026-12-05)

- **Depoya düzen:** DURUM ikiye bölündü; eskisi [GECMIS.md](GECMIS.md)'de (hiçbir satır kaybolmadan, satır satır
  denetlendi).
- **Sırayla çalışma:** kullanım sınırı yüzünden iş iki Claude hesabı arasında sırayla sürer; aynı anda tek oturum.
  Sahibinin koşulu: kalite ve hafıza kaybı olmasın, 1.0'daki kopukluk (iç içe çalışma kopyaları) yaşanmasın. Önlem:
  hafıza yalnız depoda; her geçişte commit ve `main`; "Devir" tablosu; AGENTS'taki başlarken ve bitirirken adımları.
  Claude'un önerdiği iki şeritli eşzamanlı çalışma bu yüzden kullanılmadı.
- **Eski dallar ve çalışma kopyası kalıyor:** geçmiş hakkında bilgi verdikleri için silinmez (Git bölümü).
- **1.0:** bizi ilgilendirmiyor; yalnız eski hatalardan ders çıkarmak için duruyor.
- **Karanlık ortam testi:** ETH3D'deki karanlık kare bulgusu üzerine görüntüler bilerek karartılıp sistemin nereye
  kadar dayandığı ölçülecek; sonuca göre kare seçiciye parlaklık sınırı eklenecek ("Sıradaki işler" 3).
- **Yeniden başlamanın eşiği ≤ 10 s kalıyor** ("Sıradaki işler" 1; sıcak yeniden başlama 8,6–9,1 s). Hızlandırma
  (bekleyen yedek süreç, ağırlığın karta daha hızlı taşınması) Faz 6'da düşünülecek. Sahibinin notu: eşiğin
  dayanağı, drone'un bu sürede DJI'ın konum tutmasıyla yerinde durması. İç mekânda konumu yalnız alt kameralar (OPTI)
  tutar ve düz zeminde kayabilir; iç mekândaki OPTI ölçümü ("Sıradaki işler" 7) yapılınca eşiğe yeniden bakılacak
  (KALITE, "Eşiklere notlar").
- **Kamera bilgisi: (b) kırpma ±%10** ("Sıradaki işler" 2, madde 6). Kalibrasyon Nested'in kamerasının yerine geçmez,
  odağını kırpar. Sahibinin istediği gerekçeler belgede (MOTOR, "Kamera bilgisi verilirse"): eşik neden ±%10 (normal
  bakışta sapma en çok %4, yere dik bakışta %42; arada geniş, güvenli bir bant); kırpma ölçeği düzeltmez, asıl
  düzeltme ToF (karar 0011); ToF gelince kırpmaya yeniden bakılacak.
- **Kalan TUM dizileri indirildi** (~3,2 GB; madde 9). AGENTS'a tuzak: arka plan işini durdururken betiği de durdur.

## Sahibin kararları (2026-12-03)

- **Kalibrasyon yeni çekimle.** Üç yol karşılaştırıldı (sayılar KALIBRASYON'da, "Sonuçlar"); sahibi yeni çekimi
  seçti. Senaryo: KALIBRASYON, "Nasıl yapılır".
  - **Yöntem (sahibinin önerisi):** 1.0'daki gibi kâğıt düz bir yüzeye (kapı, dolap, ayna, pürüzsüz duvar)
    bantlanır, drone elde gezdirilir. 1.0'ın duvar tahtası düz ölçüldü (en çok 0,45 mm). Gimbal kamerayı düz tuttuğu
    için dikey eğiklik gimbal tekerleğiyle verilir; 1.0'da gimbal −53° ile +56° arasında eğdirilmişti. Tahta görüntüde
    yan yatırılamaz; gerekmiyor.
  - Kalkış tahtası (madde 2) ayrıca düşünülecek: kâğıt düz bir zemine bantlanabilir ya da sert bir levhaya
    yapıştırılır.
  - **1.0'ın 28 Ekim kaydı:** tahta düz; odak 960–964 px ve bozulma modeline duyarsız. Küçük A4 tahta, yalnız
    yakından (~0,5 m). Resmî dosya için araca tahta seçeneği gerekirdi.
  - **2 Aralık kayıtları:** sonuç (1043 px) geçersiz, kayıtlar değil. Kubbe iki kayıtta aynı (~2 mm); biçimi hesaba
    katınca odak 955–966 px. Araç bunu yapamıyor; yöntemin kendi payı ~%1.
  - **Yeni çekim:** en temiz; araç olduğu gibi çalışır. Sert tahta kalkış tahtası için zaten gerekiyor.
  - Bozulmadaki ayrılığı (tahtalar kenarda 8–14 px, düz kenarlar 2–3 px diyor) hiçbir yol büyük olasılıkla çözmez;
    bozulma her durumda küçük.
  - Sahibinin "5 m" isteği: tahta ~1,5 m'den uzakta okunmuyor (işaret hücresi 2 m'de ~1,5 px). 2 m isteğe bağlı
    denenir.
- **Kullanılmayan altı kayıt silindi** (sahibinin onayıyla; Geri Dönüşüm Kutusu'na taşındı, toplam ~124 MB):
  2 Aralık'ın yarım denemeleri `20261202_200250_731`, `_200534_208`, `_200727_565` ve 3 Aralık'ın kısa denemeleri
  `20261203_143312_385`, `_143337_002`, `_144530_338`. Kalan: iki kalibrasyon kaydı (3 Aralık), 2 Aralık'ın iki
  kaydı (bükük tahtanın kanıtı) ve `20261202_195329_024` (kayıp kare korumasının gerçek örneği; testler biliyor).
- **Çekim penceresi depoya** ("testleriyle depoya al"): `kasif.capture` ve `scripts/cekim.py`; 5 birim ve 4
  entegrasyon testi (sahte köprüyle), belgesi [CEKIM](bilesenler/CEKIM.md). Geçici araç
  (`data\araclar\kalibrasyon_kaydi.py`) artık gereksiz; depo dışında duruyor.
- **Madde 2'nin fiziksel denemeleri ertelendi:** sahibinin şu an vakti yok.
- **Gerçek bir haritalama uçuşu** (1.0'daki gibi elle tutulur): yakında isteniyor; acil değil, öncelik her zaman
  kalite. Sahibi yakında dersin hocasıyla görüşecek; önce raporlardan çalışacak.
- **Pencere boyu ve haritanın ayrıntısı** (sahibinin sorusu): "Hatırlatmalar"da; Faz 4a'da ölçülecek.
- **Testler önce veri setleriyle** (sahibinin isteği: uçuşlar her aşamada süreci yavaşlatıyor, hava da kötü). Açık
  veri setleri bulunur, testler onlarda otomatik çalışır; veri setleri yetmezse sahibinden uçuş istenir. Claude'un
  notları:
  - Oda uçuşları havaya bağlı değil, sahibinin vaktine bağlı.
  - Veriyle doğrulanamayanlar: Mini 3'e özgü davranış (video sıkıştırması, gimbal ve telemetri zamanlaması, ToF,
    DJI'ın konum tutması) ve uçtan uca sistem ve emniyet (Faz 6).
  - Elimizdeki kayıtlar gerçek Mini 3 görüntüsü olarak yeni uçuş olmadan kullanılır.
  - Faz 3'ün çıkışında taban çizgisi veri setlerinden; kendi uçuşumuzda başa dönüş hatası uçuşlar başlayınca.
- **Alttan bakışın kolaylığı** (sahibinin gözlemi): büyük ölçüde açıdan; kamera en çok +20° yukarı baktı, aşağı
  bakış −45°'ydi. KALIBRASYON'a yazıldı; kalibrasyonun sonucunu etkilemiyor.

## Sahibin kararını bekleyenler

- **2026-12-23'ün işi** `main`'e birleşip GitHub'a gitsin mi? **Bekliyor** ("Gündüz çalışması (2026-12-23)").
- **Sabah soruları (2026-12-19; tek tek):**
  1. [x] Gecenin dalı `main`'e: "evet, birleştir ve github'a gönder" (yapıldı, `96d5c69`).
  2. [x] GitHub: aynı yanıt (yapıldı).
  3. [x] Köprü 3.0.2: "evet, poco usb ile bağlı şuan" (kuruldu, doğrulandı).
  4. [x] Doluluk haritasının payı %20: "onaylıyorum" (2026-12-19).
  5. [x] İkinci uçuş 0,2 m/s ile: "evet" ("önerdiğin gibi, 0.2 m/s'de kalalım").
  6. [x] Kutu sahne yalnız testlerde (aşağıda, "Sahibin kararları (2026-12-19, ikinci tur)").
  7. [x] Ölçüm önbelleği (`data\araclar\ucus_20261218\onbellek`, 2,6 GB): "şimdilik kalabilir ihtiyacımız olursa tekrar
     hesaplamak vakit alacaktır". Kalıyor.
  8. [x] Yeni odalar `main`'e: "evet. GitHub'a da gönder." (yapıldı, `a8a9ef6`).
  9. [x] 19–22 Aralık'ın işi `main`'e ve GitHub'a: "birleştir ve gönder" (2026-12-23; `225b727`).
  10. [x] Köprü 3.0.3 telefona kuruldu (2026-12-20).
  11. [x] Dar geçit: temkinli kiplerde kural kalıyor ("temkinli hareketlerinden memnunum"), brave ~1 m'den geçer
     (2026-12-20).
- **Gerçek uçuş (2026-12-18 gece):**
  1. [x] Dal `main`'e birleşsin mi? Evet (2026-12-18 gece; yapıldı). [x] GitHub'a gönderildi (2026-12-19).
  2. İlk uçuş nerede? Önerim önce açık alan (klavye ve otopilot gerçek drone'u ilk kez sürecek), sonra oda.
  3. Uçuş planı uygun mu ([UCUS_PLANI](UCUS_PLANI.md))? "Yeni harita" ve U (GPS'siz kalkış) Claude'un eki: kalsın mı?
  4. `claude/ucus-tarama` dalı ve kopyası silinsin mi ("Git")?
- **`claude-mem` eklentisi Kâşif'te kapansın mı?** (2026-12-18 gece) Claude'un her araç çağrısını ~0,3 s bekletiyor
  (17 Aralık'tan beri 1.866 çağrı); 2.0'da içinde hiç arama yapılmadı. Claude kapatmadı: oturumların kaydını tutuyor,
  kararı ve kapatması sahibinde (çalışma kopyasında `claude plugin disable claude-mem@thedotmack --scope project`).
- [x] **Gece bulguları (2026-12-17):** dördü de karara bağlandı ("Sahibin kararları (2026-12-17)"): düzleme uzaklık
  (b) şimdiden, taşıma gerçek uçuşta açık, soru 3 onaylandı. (a) seçeneği (otopilot duruşta yeni kare ister)
  gerekmedi.
- **Faz 4'ün kalan kararları** ([FAZ4A.md](raporlar/FAZ4A.md), [FAZ4C.md](raporlar/FAZ4C.md); verilenler yukarıda,
  "Sahibin kararları (2026-12-09, öğleden sonra)"). Yükseklik çapası, karşılaştırma bitene dek kodda kapalı.
  1. Yükseklik çapası: 31 Ekim'de açık ve kapalı karşılaştırıldı (sahibinin onayıyla, 2026-12-09; OLCEK, "Ölçüm"):
     çapa parça içindeki dikey kaymayı düzeltiyor (zemin ToF'un düzeyine oturuyor; çapasız harita zemini ~10 cm aşağıda
     çiziyor), ama her parçanın zeminini ayrı kurduğu için parçalar arasında 7–11 cm basamak açıyor; zinciri, yatay
     doğruluğu ve zeminin dalgasını (~20 cm) değiştirmiyor. Claude'un önerisi: tek zeminli çapa (bütün parçalar ilk
     parçanın zeminine bağlı), Faz 5'te poz grafiğinde yön ve eğim çapalarıyla birlikte; o zamana dek kodda kapalı.
     Karar verildi (sahibi, 2026-12-09 akşam): tek zeminli çapa Faz 5'te poz grafiğinde.
  2. ToF'la ölçek: karar verildi, açık (yukarıda, "Sahibin kararları (2026-12-09, öğleden sonra)"). Kendi
     uçuşumuzdaki sınaması: odanın gerçek boyu ("Sahibin açık işleri" 6).
  3. Haritanın başlangıç değerleri: küp 4 cm, en uzak derinlik 6 m, en az 1 kare. Karar verildi (sahibi,
     2026-12-09 akşam): onaylandı.
  4. Faz 4'ün kapanışı ve `main`'e birleştirme: ilk hesaptaki model yapacak (sahibinin sözü, 2026-12-09;
     "Sıradaki işler" 9).
  5. (4b) Sarı alanın gerçek uçuşta sınanması: 31 Ekim'de zayıf kare çıkmadı; zayıf kare çıkacak bir kayıtta (ör. loş
     kayıt, "Sahibin açık işleri" 4).
  6. Çift duvarın ölçümü yapıldı (yukarıda, "Göz denetimi"): asıl kaynak zincirin biriken dönme kayması (2026-12-10). Önerileri: (a) döngü kapama
     (Faz 5) parçaları bağlasın; ICP önizlemesi iki kopya arasını 13–20 cm'den ~7 cm'ye indiriyor; (b) daha az kopma:
     yavaş dönüş uyarısı ve "dur, bak" (Faz 6); hızlı dönüş kareleri denetimden geçerse köprü olarak alınsın ("Faz 3'ten
     kalan sorular" 2'ye yeni veri). Sahibi döngü kapamayı ve yavaş dönüş uyarısıyla "dur, bak"ı onayladı
     (2026-12-09); hızlı dönüş karelerinin köprü olması Faz 6'nın kararı.
  7. **İnsan tespiti** (sahibinin fikri, 2026-12-09; karar verildi: plana aday iş, en son rötuşta, "Son rötuş"): insan tespit edilince haritaya kalıcı cisim (kolon) gibi
     yazılmasın, sarı gibi işaretlensin. Claude'un önerisi, üç parça: (a) insanın pikselleri kalıcı haritaya yazılmaz
     (kolon da iz de kalmaz; kayıttan haritada tek başına güvenli); (b) insan ayrı, süreli bir "şu an burada biri var"
     katmanına girer: güvenlik sorgusu ona da bakar, daha büyük payla (ör. 1 m), birkaç saniye görülmezse silinir;
     canlı görüntüde saniyede birkaç kez çalışmalı (Faz 6'nın emniyet denetçisi; canlı uçuşta (a) tek başına açılmaz,
     o an orada duran insanı boş gösterir); (c) insanın arkası bilinmiyor kalır, sonra yeniden bakılır. Sarı
     önerilmedi: yürüyen insan sarı bir iz bırakırdı ve sarı "yeniden çek" demek olduğu için keşif drone'u insana
     yöneltirdi. Model: küçük bir bölütleme ağı (ör. torchvision'ın MobileNet'li ağları, ~13–42 MB; torchvision
     kurulu değil; YOLO'nun yaygın sürümü AGPL lisanslı, ticari karar açıkken seçilmez). Ölçüm: fr3_walking_xyz
     (diskte; 4c'nin en kötü dizisi, yanlış güven %11–20); gerçek haritadan da insan çıkarılmalı (Kinect'in derinliği
     de insanı taşır).
  8. Ölçek kuralı (D'den): sahibinin onayıyla koda girdi (2026-12-10; OLCEK).
  9. Köprü kareleri: deneme yapıldı (2026-12-10): şüpheli ya da bağlanamayan köprü karesi hiç alınmamış sayılınca 31
     Ekim kopmadan geçti. Kalıcı hâli: öneri kayıttan haritada şimdi (hızlı kareler zinciri bağlar, haritaya çizilmez),
     canlı kipte Faz 6'da (hızlı dönüşte saniyenin altında ~4 kare gelir, Nested her birine ~0,6 s harcar; ekran
     kartının yetişmesi ölçülerek). Karar (sahibi, 2026-12-10): kayıttan kipte kalıcı oldu; canlıda Faz 6'da.

- **Faz 3'ten kalan sorular** (2026-12-07; kapanış ve `main` kararlaştı, yukarıda "Sahibin kararları"):
  1. **Döngü kapamanın yolu** ("Sıradaki işler" 11): öneri, Map2SLAM'in tasarımını Nested'le kurmak (inceleme, bölüm 5
     ve 6). İstenirse karşılaştırma deneyi: LingBot-Map 1.0, WSL2'de (indirme: ağırlık 4,63 GB ve PyTorch ortamı
     ~3–4 GB; onayla). Ayrıca: son ürün ticari olacak mı? Nested de LingBot-Map 2.0 de ticari kullanıma kapalı.
  2. (Eski 3) **Köprü karesi:** hızlı dönüşte çekilen kareler (bulanık olabilir) zincire köprü olarak alınsın mı?
     Sahibinin notuyla öneri değişti (2026-12-07): kural şimdi değişmesin. Otonom uçuşta "dur, bak" (15°'de bir durup
     çekmek) hızlı dönüş karesi bırakmaz; elle uçuşta "yavaş dön" uyarısı çoğunu önler. Kalanlar için karar Faz 6'da,
     gerçek elle uçuş kayıtlarıyla; veri setinin sonucu (köprü kareleri konumu bozmadı) kayıtta. İlk gerçek veri
     (31 Ekim, 2026-12-09): canlı kip 353. saniyedeki çok hızlı dönüşün karelerini reddetti, zincir koptu ve köprü
     ikinci parçayı 4,5° dönük koydu (çift duvar); kayıttan kip aynı dönüşü dört hızlı kareyle tutarlı geçti. 470.
     saniyedeki dönüşte ise iki hızlı kare şüpheli çıktı (denetimler yakaladı). Deneme (2026-12-09 akşam, sahibinin
     isteğiyle; canlı kip, hızlı kareler basamak, haritaya çizilmez): 353. saniyedeki kopma kalktı, 470. saniyedeki
     kaldı (yukarıda, "Sahibin kararları (2026-12-09, akşam)"). Havuz kuralıyla 31 Ekim kopmadan geçti; kayıttan
     kipte kalıcı oldu (sahibinin kararı, 2026-12-10); canlıda Faz 6.
  3. (Eski 4) **Şüpheli kare ve harita:** karar 0011'e göre çizilmez (öneri: böyle kalsın; yeri yanlış olabilecek bir
     kare sarı da çizilse duvarı yanlış yere koyabilir, 31 Ekim'deki çift duvar gibi).
  4. (Eski 5) **Denetimlerin eşikleri:** ortak kare 10 cm / 3°, yön 5° (ilk değer 3°; 3°'de yanlış alarm iki kat),
     dikey 15 cm (veriyle başlangıç değerleri; Faz 6'da gerçek uçuşla yeniden bakılır).
  5. (Eski 6) **Sıçrama sınırı 45° kalsın mı** (70° ile fark yok, 45° temkinli; öneri: kalsın).
  6. (Eski 7) **Kalkış tahtasının dört fiziksel denemesi ve E uçuşu:** sahibinin vaktine ("Sıradaki işler" 7; Faz 3,
     madde 2 ve 3). Faz 4a'yı beklemez.
- **Veri seti paketi 1'in kalanı (Faz 3, madde 9):** TUM'un, ETH3D'nin hepsi ve EuRoC'un iki Vicon odası indi
  (2026-12-05). EuRoC'un makine salonu (12,7 GB) gerekirse sonra; liste madde 9'da.
- **Dayanıklılık deneyinin iki önerisi (madde 10):** sezme eşiği pencere boyuna göre (6 karede sabit 2° dar); sezilen
  pencerede önce birini çıkar, suçlu yeni kareyse yeni kare haritaya girmez. 2026-12-07: ikincisi zincirde uygulandı
  (şüpheli kare çapa olmaz, haritaya girmez; yukarıda 4); birincisi 6 karelik arka plan katmanıyla birlikte.
- **Köprünün gimbal sınırı (soru):** köprü gimbali −90…+20°'ye sınırlıyor (`DroneLink.kt`, 1.0'dan gelen sınır;
  1.0'ın kalibrasyon çekiminde gimbal +56°'ye çıkmıştı). Kalibrasyon +20°'yle yetti; kalkış tahtası denemeleri 0°
  ve −90° istiyor. Yukarı bakan çekimler gerekirse sınır yükseltilir; köprü yeniden derlenip telefona kurulur.
  Şimdilik gerek yok.
- **Uçuşta ekran kartını kullanan uygulamalar (öneri):** hareketli duvar kâğıdı (Wallpaper Engine) ve tarayıcı
  kartı kullanınca Nested'in süreleri ±%50 oynuyor; uçuşta kapalı olmalı.
- **Köprünün de kanıtlaması:** sahibinin onayladığı öneride yalnız PC kimliğini kanıtlıyordu. Claude, köprünün de
  kanıtlamasını ekledi: PC, anahtarı bilmeyen bir cihazın telemetrisine ve görüntüsüne güvenmesin. Sahibine bildirildi;
  itiraz ederse çıkarılır.

- **Saat eşitlemesi:** sahibinin görüşü: "saat kaymasından etkilenen bileşen yoksa yarım saniyede bir sormaya gerek
  yok". Ona sunulan gerekçe:
  - Ping köprünün bekçisi için zaten şart; saat farkı ona eklenen tek bir sayı.
  - Saat farkını kullanacak bileşenler var: kayıt cihazı, ölçüm aracı, gecikme telafisi (KAYNAK.md'de listeli).

  Sahibi aksini söylemezse böyle kalıyor.

## Sahibin açık işleri (her fırsatta hatırlat)

Sahibinin isteği (2026-12-07): bunlar her fırsatta, en azından her işin sonunda hatırlatılır (AGENTS). Hiçbiri Faz 4a'yı
beklemez; sahibi ilk uygun zamanında ilgilenir.

0. [~] **Masa testi:** ilk gerçek uçuş yerini büyük ölçüde tuttu (2026-12-18); kalan yalnız klavye (M5–M8).
1. **Kalkış tahtasının dört denemesi** (cetvel ya da mezura; Faz 3 madde 2): baskı ölçeği (basılı karelerin boyu
   cetvelle); tekrarlanabilirlik (drone tahtanın önünde kımıldamadan; ölçüm 3 mm içinde aynı); bilinen kaydırmalar (drone
   masada cetvel boyunca 10 cm adımlarla; tahta ±5 mm içinde bulmalı); menzil (drone elde, 0,5 m'den 2,5 m'ye geri).
2. **E uçuşu:** tahtanın üstünde yana doğru kayma; Nested'in ölçeği harekete göre tahtayla sınanır (Faz 3 madde 3).
3. [x] **Odada konum tutma (OPTI)** (2026-12-19, ilk gerçek uçuştan ölçüldü): 80 s'lik dört taramada yatayda en çok 32 cm,
   dikeyde 25 cm; 40 cm'lik çemberin içinde ([UCUS_20261218](raporlar/UCUS_20261218.md)). İlk tanım: drone odada bir yerde durur; iç mekânda DJI'ın konum tutması ölçülür (yeniden
   başlamanın ≤ 10 s eşiği buna dayanıyor; KALITE, "Eşiklere notlar").
4. **Mini 3'ün loş kaydı:** uçuş gerekmez; drone masada, oda ışığı adım adım kısılır (karanlık taklidinin ayarı).
5. [x] **Ticari hedef:** yok; Kâşif bir okul projesi (sahibinin kararı, 2026-12-13). Nested'in CC BY-NC ağırlıkları
   kullanılabilir (karar 0003'ün notu).
6. **Odanın gerçek boyu** (metreyle; ToF'la ölçeğin kendi uçuşumuzdaki sınaması): 31 Ekim haritası ToF'la ölçekle
   6,6–7,0 × 8,7–8,9 m, yüksekliği 3,3 m çıktı (çarpan 1,17: Nested tek başına odayı ~%15 küçük görüyordu). Gerçek boy
   bunu tutuyorsa ToF'la ölçek kendi uçuşumuzda da doğru. Göz denetimi yapıldı ("Sahibin kararları (2026-12-09, öğleden sonra)").
   Haritayı yeniden açmak için (`main`'e birleşene dek; öbür kip için `_kayit` yerine `_canli`):
   `& C:\Projects\DroneHaritalama\2.0\.venv\Scripts\python.exe C:\Projects\DroneHaritalama\.claude\worktrees\sleepy-newton-1d052f\2.0\scripts\harita.py --ac C:\Projects\DroneHaritalama\2.0\data\analiz\harita\20261031_000429_514_kayit.ply`.
7. **Masa testi (soru 3; sahibinin isteği, 2026-12-17):** uçuş gerekmez. Drone masanın kenarında, gimbal −90°, tahta
   altında yerde; drone elle 4 yöne çevrilir, her yönde birkaç saniye kayıt. Fark drone'la dönerse kamera yamuk,
   dönmezse zemin eğik (`data\araclar\soru3\egim_farki.py` ikisini ayırır). Sonuç eğim çapasının kararına girer
   ("Hatırlatmalar").

## Son rötuş (6 faz bittikten sonra)

Sahibinin kararı (2026-12-06): bunlar şimdi değil, altı faz bitince düşünülecek.

- **Karanlık kare ve zayıf kare** ("Sıradaki işler" 3): karar 0011'in "asla susmama" kuralına göre vakit geldikten 2 s
  sonra iyi kare yoksa zayıf kare gönderilir; ama karanlık kare (parlaklık < 25) zayıf kare olarak da gitmez, çünkü
  içinde bilgi yok ve Nested'e gitse bozuk poz döner. Karanlıkta seçici susar, nedeni sayaçta ("karanlık"). Kod
  şimdilik böyle; sistemin karanlığı bilip uyarması Faz 6'nın emniyet denetçisinde.
- **İnsan tespiti** (sahibinin fikri ve kararı, 2026-12-09; "Sahibin kararını bekleyenler", Faz 4, 7): insan kalıcı
  haritaya yazılmaz (kolon ve iz kalmaz), arkası bilinmiyor kalır ve sonra yeniden bakılır. Küçük bir bölütleme ağı
  (lisansı ticari karara uygun; indirme onayla). Canlıdaki süreli "şu an burada biri var" katmanı Faz 6'nın emniyet
  denetçisine önerildi.

## Hatırlatmalar

- **Eğim çapası** (sahibinin notu, 2026-12-14): gimbal ile kamera arasındaki sabit eğim farkı ölçülünce hatırlat;
  fark varsa düzeltilip açılır. Oda zemininde ölçüldü (2026-12-17): 1°'den büyük fark yok, daha küçüğü Nested'le
  ayrılamıyor; çapa kapalı (sahibinin onayı). Masa testinden ("Sahibin açık işleri" 7) sonra yeniden hatırlat. Açılırsa
  gimbal eğilirken çekilen karelere çapa konmamalı: gecikmenin payı bilinmezken o karelerin eğimi ~2° kayık olabilir.
- [x] **Yukarı bakışın ölçeği** (sahibinin notu, 2026-12-14): çapalardan ölçek taşıma gerçek veride sınandı (EuRoC
  6/6) ve sahibi gerçek uçuşta açtı (2026-12-17).
- **0,8 m kuralı** (sahibinin notu, 2026-12-14): simülasyonda güven artarsa kısaltılabilir.
- **Pencere boyu ve haritanın ayrıntısı** (sahibinin sorusu, 2026-12-03): Faz 2'de 3, 4, 6 ve 8 karelik pencereler
  konumda neredeyse aynıydı; haritada da öyle mi, harita kare sayısıyla ayrıntılanmaz mı? Canlıda sahibinin ölçütü:
  seyir, engelden kaçış ve rota için yeterli mi. Claude'un yanıtı:
  - Haritanın ayrıntısını pencere boyu değil, küp boyu, görüntünün çözünürlüğü (Nested'in girişi 504 px), uzaklık
    ve bir yerin kaç kez, kaç açıdan görüldüğü belirler. Harita bütün anahtar karelerden birikir; pencere, her
    karenin derinliği ve yeri bulunurken birlikte bakılan kare sayısı.
  - Doğruluğa küçük bir etkisi olabilir: kalite testinde derinlik hatası büyük pencerede biraz düşük (masada
    %7,2'den %5,9'a); canlı düzende bu kazanç anlamlı çıkmadı (FAZ2). Rastgele gürültüyü harita zaten ortalar;
    ölçek hatasını (Nested yolu %5–10 kısa buluyor) pencere değil ToF ve tahta düzeltir.
  - Canlıda gecikme önemli: 3 kare 0,59 s, 6 kare 1,23 s; 1 m/s'de drone o arada 0,6 m'ye karşı 1,2 m yol alır.
    Arka plan katmanı (6 kare) haritayı sonradan iyileştirir (karar 0011).
  - Ölçülecek (Faz 4a): TUM'da aynı dizinin haritası 3 ve 6 karelik pencereyle kurulur, Kinect'in derinliğiyle
    karşılaştırılır: yüzey hatası, eksik yüzey, ince cisimler, hayalet küpler. Faz 4c'de engel uzaklığının (ESDF)
    hatası da. Fark seyir için önemsizse canlı katman 3 karede kalır.
- **TUM görselleri** (2026-12-03, sahibinin isteğiyle; ürün kodu değil, harita değil). `data\tum_gorsel\` (git dışı):
  - `tum_<masa|360>_veri.mp4`: dizinin kendisi, gerçek hızında (renkli kare, Kinect derinliği, kuşbakışı gerçek yol;
    anahtar kareler turuncu).
  - `tum_<masa|360>_nested.mp4`: Nested'in anahtar karelerdeki derinliği (3 karelik pencere), Kinect'le farkı ve
    kendi adımları uç uca eklenmiş "zincir". `tum_<masa|360>_3b.html`: üç nokta bulutlu 3B önizleme (Kinect + gerçek
    konum, Nested + gerçek konum, Nested + zincir).
  - Araç aynı klasörde (`tum_gorsel.py`; `veri`, `nested`, `cikti` adımları), sayılar `ozet.json`'da.
  - Derinlik sonuçları Faz 2'nin 3 karelik sonuçlarıyla aynı (masa: göreli hata %7,1, oran 0,95, şekil %3,5; 360:
    %10,1, 0,93, %4,3). Düzeltmesiz zincir: masada 8,8 m yolda sonda 0,09 m, en çok 0,15 m kaydı; 360'ta 6,0 m yolda
    0,15 m ve 0,22 m. Zincirin ölçeği 1,06–1,07, yani Nested yolu %6–7 kısa buluyor. Bu kayma ölçüsü değil, yalnız
    gösterim: pozların ölçümü Faz 3'ün taban çizgisinde (madde 10).
- **Pencere boyu ölçümü (2026-11-30, bu laptop, 504 × 280):**
  - İlk ölçüm sırasında sahibi bilgisayarı güç tasarrufuna almıştı; ölçüm yinelendi. Yinelenen ölçüm prizde,
    "En iyi performans" kipinde: kart hep en yüksek saat hızındaydı (2580–2595 MHz), güç ve ısı sınırına takılmadı.
  - Her boy iki geçişte ölçüldü, önce artan sonra azalan sırayla (5 çalıştırmanın ortancası); kartın gücü aynı anda
    `nvidia-smi` ile kaydedildi. Ayrılan: o anda kullanılan bellek; tutulan: PyTorch'un karttan alıp elinde tuttuğu.

  | Kare | Süre (artan / azalan) | Kare başına | Ayrılan / tutulan | Kartın gücü |
  |---|---|---|---|---|
  | 2 | 0,40 / 0,40 s | 0,20 s | 4,13 / 4,66 GB | 78 W |
  | 4 | 0,80 / 0,79 s | 0,20 s | 4,73 / 5,80 GB | 80–82 W |
  | 6 | 1,28 / 1,22 s | 0,20–0,21 s | 5,33 / 6,88 GB | 78–81 W |
  | 7 | 2,01 / 1,51 s | 0,22–0,29 s | 5,63 / 7,43 GB | 69–81 W |
  | 8 | 3,49 / 2,48 s | 0,31–0,44 s | 5,93 / 7,96 GB | 44–60 W |
  | 10 | 7,76 / 5,18 s | 0,52–0,78 s | 6,06 / 8,25 GB | 29–32 W |
  | 12 | 9,04 / 4,89 s | 0,41–0,75 s | 6,20 / 8,36 GB | 30–55 W |
  | 16 | 10,42 / 10,96 s | 0,65–0,69 s | 6,49 / 8,42 GB | 31–32 W |

  - Yavaşlama güç kipinden değil, bellek taşmasından (doğrulandı):
    - Kartta 8 GB var; boştayken başka uygulamalar 1,3 GB kullanıyor. 6 karede kart doluyor, yavaşlama 7 karede
      başlıyor (büyük olasılıkla önce PyTorch'un boş tuttuğu bölümler taşınıyor; bu zararsız).
    - Taşınca Windows fazlasını sistem belleğine koyuyor, kart veriyi PCIe üzerinden bekliyor. Kanıtı: 10–16 karede
      kart %100 meşgul görünürken gücü ~80 W'tan ~30 W'a düşüyor; hesap yapmıyor, bekliyor.
    - Taşmanın bedeli düzensiz: aynı boy iki geçişte 2 kata varan farkla sürdü (12 kare: 9,04 ve 4,89 s). Canlıda en
      tehlikelisi bu.
  - Hesabın kendisi kare sayısıyla doğru orantılı (~0,2 s/kare); bu laptopta sınır hesap değil, bellek.
  - Küçük pencereler ilk ölçümden %7–10 hızlı (6 kare: 1,38 s → 1,22–1,28 s); bu farkı güç kipi açıklayabilir.
  - Uçuşta yer istasyonunun görüntüsü ve 3B görünümü de kartın belleğini kullanacak; sınır 6 karenin altına inebilir.
  - Faz 2'de denenecek:
    - ayrılan ile tutulan arasındaki fark (8 karede 2 GB; PyTorch belleği parçalıyor);
    - ana gövde dışındaki katmanların da bf16'ya çevrilmesi;
    - motorun başlarken boş belleğe göre pencere boyu seçmesi; kare başına süre beklenenin çok üstüne çıkarsa
      taşmayı sezip pencereyi küçültmesi;
    - NVIDIA Denetim Masası'ndaki "CUDA - Sysmem Fallback Policy" varsayılan kalıyor, taşmaya izin veriyor (sahibinin
      kararı, 2026-11-30): uçuş sonrası katmanın büyük penceresi yavaş da olsa çalışır. Taşmayı motor kendisi sezer.
  - Betik `data\nested_deneme\pencere_olcum.py`; sonuçlar ve kartın kaydı `data\nested_deneme\pencere_olcum\`.
- **Telemetrideki hız DJI'dan 0,1 m/s adımla geliyor** (köprü yuvarlamıyor; `DroneLink.kt` değeri olduğu gibi
  yolluyor).
  - 31 Ekim uçuşunda yalnız 7 farklı değer var; uçarken örneklerin %83'ü tam 0.
  - Bu yüzden yavaş hareket görünmez, hızın tümlevi yer değiştirmeyi eksik ölçer.
  - Büyük tutarsızlığı yakalamaya yeter (1,75 m'ye karşı 0,11 m), ölçeği sınamaya yetmez.
  - Zamanla büyüyen kaba aralık işe yaramaz: k50–k55 penceresi 117 s; "her saniye ±0,05 m" ±5,9 m eder ve 1,75 m'yi
    kabul eder. DJI'ın konum tutması (±0,3 m) aralığı ancak drone'un gerçekten durduğu biliniyorsa sınırlar: hız 0
    okunurken de drone kımıldayabiliyor (aşağıda, "Dikey hareket").
  - 0 okunan hız "±0,05 m/s" demek değil: ~0,07 m/s'lik bir tırmanış da 0 okundu; büyük olasılıkla ±0,1 m/s.
  - Köprü uçuş kipini okuyor (`KeyFlightModeString`; bu uçuşta `OPTI`, görüntüyle konum tutma); kumanda çubuklarının
    konumunu ve pozlama süresini okumuyor.
  - Barometrik yükseklik kalkış noktasına göre (sahibinin uyarısı: çatıdan kalkışta eksi olur) ve zamanla kayıyor:
    kayıtlarda ToF sabitken yükseklik dakikada 0,2–0,3 m'ye kadar kaydı (28 Ekim 21:28'de 90 s'de 0,3 m; 22:51'de
    2 dakikada 0,5 m; 29 Ekim'de 2,5 dakikada 0,5 m; 31 Ekim'de 12 dakika boyunca ±0,2 m). Kısa aralıktaki farkı
    güvenilir, uzun aralıkta payı büyür. Eksi yükseklik kayıtlarda da var (28 Ekim, −1,1 m'ye kadar).
  - ToF'un menzili ~8 m (sahibi ve 1.0 notu; 2026-12-01'de ~5 m'den düzeltildi). DJI Mini 3'te ToF için ayrı bir sayı
    yayımlamıyor. Köprü DJI'ın "ToF kullanılıyor" bilgisini (`KeyIsUltrasonicUsed`) okuyor. Kayıtlarda drone hiç
    3,6 m'nin üstüne çıkmadı (ToF en çok 4,2 m); menzil bizim verimizle sınanmadı.
  - ToF kızılötesi ışıkla ölçer (uçuş süresi: ışığın gidip dönmesi). DJI'ın kitindeki adı (`KeyUltrasonicHeight`)
    eski drone'lardaki ses dalgalı (sonar) algılayıcıdan kalma.
  - DJI Mini 3 teknik verileri (dji.com/mini-3/specs): konum tutma yatayda ±0,3 m (görüntüyle) ya da ±1,5 m (GNSS),
    dikeyde ±0,1 m (görüntüyle); en yüksek yatay hız 16 m/s; rüzgâr dayanımı 10,7 m/s; odak sabit, 1 m–sonsuz.
    Alt görüş sistemi (görüntüyle konum tutma) 0,5–10 m yükseklikte; desenli, yansıtıcılığı %20'nin üstünde bir
    yüzey ve 15 lux'ün üstünde ışık ister (sahibinin aktardığı DJI verisi, 2026-12-01).

## Oturum günlüğü

| Tarih | Model | Ne yapıldı |
|---|---|---|
| 2026-12-03 | Claude (Opus 5.5) | Faz 3 madde 6'ya başlarken kalibrasyon tahtadan bağımsız sınandı (çekül denemesi: gerçekte düz kenarlar). 27 Kasım ekran çerçevesi (563 kenar), 31 Ekim ve 5 Kasım uçuşları düzeltmesiz hâlde düz; kalibrasyonun düzeltmesi onları büküyordu. Nedeni: karton tahta ~3 mm bükük (cv2.calibrateCameraRO ve 3 parametreli kavisle bulundu; hata 0,39 → 0,23–0,25 px). 2 Aralık kalibrasyonu geçersiz (odak %9 uzun, sahte yastık bozulması); dosya depodan çıkarıldı (data\kalibrasyon_gecersiz). Düzeltilmiş tahmin: odak ~955 px, görüş açısı ~67°, bozulma küçük; bozulma düzeltmesi büyük olasılıkla gereksiz. Önceki "iyi, tekrar gerekmiyor" değerlendirmesi yanlıştı. Madde 1 yeniden açıldı; yeniden çekim sahibinin kararını bekliyor. KALIBRASYON, DURUM, SOZLUK (çekül denemesi), PLAN, OLCUM; calibration.py'de bir yorum. Hızlı kapı geçti (323 test). Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle TUM görselleri (ürün kodu değil): iki dizinin videosu, Nested'in anahtar kare çıktısının videosu ve 3B önizleme (`data\tum_gorsel\`, git dışı; "Hatırlatmalar"). Nested yeniden çalıştırıldı; derinlik sonuçları Faz 2'yle aynı. Kalibrasyonun yeniden çekimi için yerel hatırlatıcı kuruldu (3 Aralık 12:00). Kod ve testler değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin önerisiyle 1.0'ın 28 Ekim kalibrasyon kaydı (`20261028_174449_299`, 2.0'ın kayıtlarında) 2.0'ın aracıyla, tahtanın tanımı geçici betikte değiştirilerek ölçüldü: tahta düz (en çok 0,45 mm), hata 0,29 / doğrulama 0,30 px, odak 963,5 px (tahtanın biçimiyle 966,7), 2 Aralık'ın düzeltilmiş tahminiyle ve Nested'le %1 içinde; yeterli. Kare 28 mm (sahibinin hatırladığı doğru); 30 mm sanılsa da iç parametreler aynı. Çekül denemesinde iki tahta da bozulmayı 27 Kasım kenarlarına göre fazla buluyor (yöntem ayrılığı, tahta değil). Kullanılması sahibinin kararını bekliyor. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin sorusu üzerine üç kalibrasyon yolu karşılaştırıldı: 1.0'ın kaydında odak bozulma modeline duyarsız (960–961 px); 2 Aralık'ın kubbesi iki kayıtta aynı (~2 mm), biçimi hesaba katınca odak 955–966 px, düz sanılınca 989–1133 px; yeni çekim en temiz. Öneri: 1.0'ın sayıları geçici, yeni çekim kalkış tahtasıyla. KALIBRASYON ve DURUM güncellendi. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin kararı: kalibrasyon yeni çekimle (sert ve düz tahta; aynı tahta kalkış tahtası olacak). Çekim senaryosu adım adım KALIBRASYON'a yazıldı: hazırlık (yapıştırma, ölçüm, düzlük denemesi), yakın kayıt 0,7 m'de 17 duruş, uzak kayıt 1,3 m'de 13 duruş, isteğe bağlı 2 m. 5 m olmaz: tahta ~1,5 m'den uzakta okunmuyor. "Sahibin kararları (2026-12-03)" bölümü eklendi. Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin önerisiyle çekim yöntemi değişti: kâğıt 1.0'daki gibi düz bir yüzeye bantlanacak, drone elde gezdirilecek. 1.0 kaydında doğrulandı: o duvar tahtası düzdü, gimbal −53° ile +56° arasında eğdirilmiş ve 243 görünüm yukarı ya da aşağı eğik. Gimbal kamerayı düz tuttuğu için dikey eğiklik gimbal tekerleğiyle, yatay eğiklik drone'u döndürerek. Senaryo KALIBRASYON'da yeniden yazıldı (yakın 13, uzak 13 duruş). Kod değişmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle kalibrasyon çekim penceresi (geçici araç, depo dışında, `data\araclar\kalibrasyon_kaydi.py`): gimbal +45°, 0°, −45° ve kaydı başlat, bitir düğmeleri; canlı önizleme, 3 × 3 ızgara, duran tahta ve eğiklik göstergesi (eğiklik yönleri yapay tahtayla doğrulandı). Sahte köprüyle uçtan uca sınandı: kayıt I-kareyle başlıyor, drone'un adı kayıtta, kalibrasyon aracı okuyor. Pencere telefonun köprüsüne (10.230.177.104) bağlı açıldı; çekim sahibinde. Kod depoya girmedi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Gerçek köprüde bulunan hata düzeltildi: `kasif.lag` bağlanınca ilk telemetrideki eski gimbal anını (gimbal 20 s'den uzun kımıldamamışsa) geçmişe alıp budarken geçmişi boşaltıyor ve IndexError'la çöküyordu; canlı kaynağın kare okuyucusu duruyordu (önizleme gelmedi). Eski açı artık geçmişe girmiyor; test `test_stale_first_angle_is_skipped`. Hata ilk denemede iki kısa kayıt bıraktı (`20261203_143312_385`, `_143337_002`; 152 ve 435 kare): kalibrasyona yaramaz, silinmeleri sahibine sorulacak. Kapı çekimden sonra çalıştırılacak. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Faz 3 madde 1 bitti: kalibrasyon iki kayıtla yeniden çekildi (kâğıt düz bir yüzeye bantlı, drone elde, gimbal PC penceresinden). Odak 963,0 / 961,1 px, hata 0,18 px, doğrulama 0,19 px, kapsama %92, tahta düz (en çok 0,21 mm), odak modele ve uzaklığa duyarsız; 1.0'ın kaydıyla 0,5 px fark. `scripts/kalibre.py ... --yaz` ile `kalibrasyon/mini3-01_1280x720.json` yazıldı. Tam kapı geçti (334 test, kapsam %99,12; bugünün kayıtları dahil). KALIBRASYON ve DURUM güncellendi. Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin onayıyla kullanılmayan altı kayıt silindi (Geri Dönüşüm Kutusu, ~124 MB). KALIBRASYON'a sahibinin deneyimi yazıldı: yatay eğiklik ve alttan bakış sorunsuz, yukarıdan bakış zor (büyük olasılıkla tavan ışığının mürekkepte parlaması); uzak kayıtta alttan bakışın hiç tutmaması uzaklıktan. Sahibinin isteğiyle commit. |
| 2026-12-03 | Claude (Opus 5.5) | Commit `534bd70` (oturum dalı; Faz 3: kare seçici, kalibrasyon, lag düzeltmesi, belgeler). Madde 2'nin fiziksel denemeleri planlandı (kaydırma, menzil, aşağı bakış); çekim penceresine −90° düğmesi ve canlı konum ölçümü eklendi (bugünkü kayıtla sahte köprüde sınandı). Pencere açık, köprüyü bekliyor. Commit sonrası değişiklik yalnız DURUM. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin isteğiyle çekim penceresi testleriyle depoya alındı: `kasif.capture`, `scripts/cekim.py`, belgesi CEKIM, sözlükte "Çekim penceresi"; KALIBRASYON'un çekim adımları pencereye göre yazıldı. `calibration`'a kameranın tahtaya göre yeri (`place`; PnP ITERATIVE, IPPE tahtaya dik bakışta kararsızdı), dosya adı ve okuma eklendi; canlı kaynağa `Sink` arayüzü; testlere yeri bilinen sentetik tahta kamerası (`BoardCamera`). 5 birim, 4 entegrasyon testi; komut satırı testi sahte pencereyle (bir süreçte ikinci Tk bir kez açılamadı). Bulgu: köprü gimbali yukarıda +20°'de sınırlıyor (`DroneLink.kt`); 3 Aralık kayıtlarında gimbal −47° ile +20° arasında, düğmedeki +45° yanıltıcıydı: düğme +20° oldu, KALIBRASYON düzeltildi. Madde 2'nin fiziksel denemeleri ertelendi (sahibinin vakti yok); pencere boyu ve haritanın ayrıntısı sorusu Hatırlatmalar'a, ölçümü Faz 4a'ya yazıldı. Tam kapı: ilk çalıştırmada üç GPU süre testi kaldı (3 kare p95 0,81–0,86 s, yeniden başlama 11,2 s; Wallpaper Engine ve tarayıcılar kartı kullanıyordu, motor kodu değişmedi), tek başına yinelenen test geçti; ikinci tam çalıştırma geçti: 343 test, kapsam %98,95. Sahibinin isteğiyle commit. |
| 2026-12-03 | Claude (Opus 5.5) | Commit `adc4edd` (oturum dalı; çekim penceresi, testleri ve belgeleri). Gönderimden önce denetlendi: 27 dosya, hepsi 2.0'da; ikili dosya, görüntü, kayıt, model ağırlığı ve anahtar yok. Sahibinin onayıyla `534bd70` ve `adc4edd` asıl klasördeki `main`'e ileri sarılarak birleştirildi ve GitHub'a gönderildi (`84e4ef4..adc4edd`); dal, `main` ve GitHub aynı. Commit sonrası değişiklik yalnız DURUM. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin kararı: testler önce açık veri setleriyle, otomatik; uçuş yalnız veri yetmezse. Veri setleri araştırıldı (TUM RGB-D, ETH3D SLAM, EuRoC MAV, ICL-NUIM, TartanAir V2, drone veri setleri); paket 1 önerildi (~26 GB), onay bekliyor. EuRoC artık ETH Research Collection'da; sayfası hata veriyordu, boyutu tahmin. Faz 3'ün madde 3, 7, 9 ve 10'u ile PLAN'ın ölçüm bölümü ve Faz 3 çıkışı buna göre yazıldı. KALIBRASYON'a alttan bakışın kolaylığının nedeni eklendi (açı: +20°'ye karşı −45°). Commit yok. |
| 2026-12-03 | Claude (Opus 5.5) | Sahibinin onayıyla paket 1'in TUM ve ETH3D kısmı indirilmeye başlandı (EuRoC sonra): ETH3D'nin 8 dizisi ve TUM'un fr1 room ile desk2'si indi (4 337 383 540 bayt arşiv; SHA-256'ları madde 9'da). Sahibi çıkacağı için kalan 10 TUM dizisi (~9 GB) durduruldu; fr1 floor yarım, kaldığı yerden sürer; betik `data/araclar/veri_indir.sh`. Veri testi yazıldı: `kasif.datasets`, `scripts/veri_testi.py`, belgesi VERI_TESTI, sözlükte ETH3D SLAM ve Veri testi; TUM okuyucusu TUM biçiminin hepsini okuyor. Hızlı deneme (5 dizi) uçtan uca çalıştı. Bulgu: ETH3D einstein_global_light_changes_1'in karanlık kareleri Nested'i bozuyor, kare seçici onları reddetmiyor (madde 5). Hızlı kapı geçti (338 test, %96,65); tam kapı ve tam veri testi indirme bitince. Commit yok. |
| 2026-12-04 | Claude (Opus 5.5) | Sahibi dışarıda C ve D'yi uçtu (GPS'li, 28–32 uydu); isteğiyle çekim penceresine Yükseklik (ToF, barometre) ve Konumlama (kip, uydu, GPS sinyali) satırları eklendi, 11 test, pencere iki kez kayıtsızken yeniden açıldı. Çözümleme (madde 2, 3, 6, 10): tahta her karede, hata 0,21 px; DJI'ın 1 m'de tutması yatayda 0,9 cm std (GPS'in bildirdiği 35 cm); ToF tahtaya göre −2,3 cm; barometre ~1 m kayık; Nested'in derinliği kalibrasyonla 0,86 (tutarlı), bilgisiz 1,22 (odağı %42 yanlış); hareketten ölçek bu kayıtla ölçülemedi; D'de drone başladığı yerin 2,5 cm yanına döndü, GPS 79 cm, DJI'ın hızları 135 cm hatalı. Betikler `data/araclar/analiz_20261204/`. Commit yok. |
| 2026-12-05 | Claude (Opus 5.5), Şerit A | Sahibinin isteğiyle depoya düzen ve ikinci modele hazırlık: DURUM ikiye bölündü (975 satır: DURUM 416, yeni GECMIS 621; hiçbir satır kaybolmadı, taşınan bölümlere giden iki bağlantı düzeltildi). DURUM'a "İki model birlikte" (iş bölümü önerisi: A veri ve ölçüm, B konum çekirdeği), AGENTS'a "Birden çok model aynı anda" (şerit, dal, GPU kilidi `data/GPU_KILIDI.txt`, köprü, ortak veri) ve çalışma kopyası notları (ortamın yolu, köprü anahtarı) eklendi. Silinebilecek eski dallar ve çalışma kopyası bekleyenlere yazıldı. Commit yok. |
| 2026-12-05 | Claude (Opus 5.5), Şerit A | Tam kapı: stil, biçim, tip temiz; 348 test geçti, kapsam %98,97; iki GPU testi kaldı ve yinelenince de kaldı (yeniden başlama 13,2 s > 10 s; 10 karelik pencere artık taşmıyor, çünkü ekranı tümleşik kart sürüyor ve ekran kartının belleği boş). Kod değişikliğiyle ilgisiz; Şerit B'nin ilk işi olarak "İki model birlikte"ye yazıldı. Commit yok. |
| 2026-12-05 | Claude (Opus 5.5), ilk hesap | Sahibinin isteğiyle sırayla çalışmaya geçildi (iki şerit kullanılmadı: kullanım sınırı yüzünden iki hesap sırayla çalışacak). DURUM'a "Devir" tablosu ve tek sıralı "Sıradaki işler"; AGENTS'a "Oturumlar ve hesaplar arası geçiş" (başlarken, bitirirken) ve "Bu bilgisayarda bilinen tuzaklar". Eski dallar ve çalışma kopyası tarih için kalıyor (sahibinin kararı). 4–5 Aralık'ın işi üç commit'te, sahibinin isteğiyle ("temiz bir geçiş için ne gerekiyorsa yap") `main`'e birleştirildi. |
| 2026-12-05 | Claude (Opus 5.5), ilk hesap | Sahibinin isteğiyle karanlık ve az ışık dayanıklılık testi "Sıradaki işler"e 3. madde olarak eklendi: karartma katları ve sensör gürültüsüyle TUM ve ETH3D'de ölçüm, ETH3D'nin karanlık dizileri (onayla), sonuçta kare seçiciye parlaklık sınırı. Zincir 4. maddeye kaydı. |
| 2026-12-05 | Claude (Opus 5.5), ikinci hesap | Devir alındı: `sleepy-newton-1d052f`, dal `claude/kasif-project-continuation-feb56e` (uygulama oturumu Faz 0'ın eski klasöründe açtı; "Git"). Hızlı kapı geçti (340 test, %96,67). Sahibinin isteğiyle DURUM'un Git düzeltmesi commit'lendi (`a476888`). "Sıradaki işler" 1: yeniden başlama adım adım ölçüldü (soğuk 14,5 s, sıcak 8,6–9,1 s; fark diskten okumada). Büyük pencerede bellek kuralının 8 kareden sonra geçersiz olduğu, yavaşlamanın hesaptan geldiği bulundu (kartın gücü). Taşma testi kartta yer tutarak taşmayı kendisi kuruyor (bellek kuralından, bugün 2,02 GB; pencere 6'dan 4'e). Küçülme ayrıca sahte motorla sınanıyor. MOTOR.md, `sizer`'ın açıklaması. Tam kapı geçti: 351 test, kapsam %98,91. Ölçüm betikleri `data\araclar\motor_20261205\`. Sahibinin kararı: yeniden başlamanın eşiği ≤ 10 s kalıyor, hızlandırma Faz 6'da; dayanağı (DJI'ın konum tutması; iç mekânda OPTI ölçülünce yeniden bakılacak) KALITE'de, "Eşiklere notlar". 1. iş sahibinin isteğiyle commit'lendi. |
| 2026-12-05 | Claude (Opus 5.5), ikinci hesap | "Sıradaki işler" 2: DA3'ün kamera girişi incelendi (iç parametre yalnız pozla birlikte); dört yol TUM (ham ve bozulması giderilmiş), ETH3D, 31 Ekim uçuşu ve C'de ölçüldü (madde 6). Sahibi (b) kırpmayı seçti; motorda kırpma, `calibration.find`, kalite testine "uçuş n3 kamera", testler (koşulmadı: sahibinin ekran kartı ve belleği başka işte), MOTOR, KALIBRASYON, KALITE_TESTI. İndirme düzeltmesi (3 Aralık'taki indirme 20:34'te durmamıştı) ve sahibinin onayıyla kalan 6 TUM dizisi indi (~3,2 GB). AGENTS'a tuzak (arka plan işini durdururken betiği de durdur). Yalnız ruff çalıştı (temiz). Commit yok; 2. iş kapı ve fr3 ölçümünden sonra kapanacak. |
| 2026-12-05 | Claude (Opus 5.5), ikinci hesap | Ekran kartı sahibinin başka işinde: sahibinin isteğiyle ekran kartı istemeyen işe geçildi. "Sıradaki işler" 3 (karanlık ve az ışık; sahibinin onayıyla): `kasif.darkness` (karanlık ve kazanç kipleri), veri testine `--karart`, TUM fr1/fr2'nin bozulmasının giderilmesi (`tum.load(undistort=True)`), seçiciye parlaklık ve "karanlık" reddi (karanlık kare zayıf kare de olmaz; onay bekliyor), testler (koşulmadı), VERI_TESTI, SECICI. ETH3D'nin altı karanlık dizisi indi (1,37 GB; betik `data\araclar\karanlik_indir.sh`). PyAV'ın YUV → gri çevirisinin siyahı 0'a açtığı denendi. Yalnız ruff (temiz). Commit yok. |
| 2026-12-06 | Claude (Opus 5.5), öbür hesap (aynı oturum) | Ekran kartı boşalınca: tam kapı (mypy'de bir tip hatası ve bir test düzeltildi; 366 test, %98,94), fr3'te kamera ölçümü (kırpma kararını destekliyor), 2. iş commit'lendi (`f7e964d`). Karartma ölçüldü (5 dizi, 6 kat, iki kip); ETH3D'nin karanlık dizilerinin parlaklığı tarandı; `DARK_MEAN` = 15; 3. iş bitti (VERI_TESTI, SECICI). Kullanım sınırında 3. işin kodu `d4e62da`'da commit'lenmişti. |
| 2026-12-06 | Claude (Opus 5.5), öbür hesap (aynı oturum) | Sahibinin isteğiyle karanlık eşiği yeniden: gerçek loş ETH3D dizilerinde Nested (pencere parlaklığına göre; taklitle aynı: 10'un altı çöküş, 10–15 hafif, 15 üstü sağlam), gerçek karanlık karelerin gürültüsü (gürültüsüz; `karanlik` kipi tutuyor, Mini 3 için `kazanc` kipi ve loş kayıtla ayar önerisi), kendi dokuz uçuşumuzun parlaklığı (hiçbir kare 30'un altında değil). `DARK_MEAN` = 25 (sahibinin istediği pay). Karanlık-zayıf kare konusu son rötuşa (sahibinin kararı). |
| 2026-12-05 | Claude (Opus 5.5), ikinci hesap | Sahibinin isteğiyle (hızlı internetteyken) indirmeler: ETH3D einstein_flashlight (584 MB) ve EuRoC. EuRoC'un eski sunucusu kapalı; ETH Research Collection'da yalnız paketler var (8 dizi için 24,7 GB). Sahibi iki Vicon odasını seçti: 12,1 GB, 6 dizi; iki kamera, IMU, Vicon'la gerçek konum, odanın lazer taraması. Betikler `data\araclar\euroc_indir.sh` ve `karanlik_indir.sh` (dizi adı argüman). SHA-256 değerleri madde 9'da. Commit yok. |
| 2026-12-06 | Claude (Opus 5.5), öbür hesap (aynı oturum) | Sahibinin isteğiyle ("faz 3 bitene kadar durma, sorularını not et") 4. iş: pencere zinciri (`kasif.chain`: sıçrama kuralı, iki çapadan yer, ortak kare, yön ve dikey denetimleri, birini çıkar, şüpheli kare, parça köprüsü), veri testine `--zincir` (ATE, kayma, hükümler; telemetri gerçek yoldan), EuRoC okuyucusu (`kasif.euroc`; bozulma giderilince pikseller kare), seçicinin anahtar karesine kaba yer değişimi, tahta bileşeni (`kasif.board`, `scripts\tahta_olc.py`; C ve D'nin sayıları yeniden üretildi), sıçrama eşiği ve köprü karesi deneyi, D'nin başa dönüşü (36 m'de 1,86 m). Ölçümle bulunan hata düzeltildi: şüpheli kare son 3'e sayılmıyordu. 20:38'de kullanım sınırında durdu; commit yok. |
| 2026-12-07 | Claude (Opus 5.5), aynı oturum | 03:00'te sürdü: son kodla bütün dizilerde zincir (taban çizgisi), belgeler (ZINCIR, TAHTA, VERI_TESTI, SOZLUK), Faz 3 raporu ve PDF sunumu, tam kapı (geçti: 397 test, kapsam %98,80). Commit: dalın son commit'i (git log). Sahibinin kararını bekleyenler: Faz 3'ün kapanışı, ertelenenler, köprü karesi, `main`. |
| 2026-12-07 | Claude (Opus 5.5), aynı oturum | Sahibinin kararları: Faz 3 kapandı, ertelenenlerin yeri onaylandı; `main`'e birleştirmeyi bir önceki model yapacak (Devir). Sahibinin isteğiyle LingBot-Map (1.0, 2.0) ve Map2SLAM incelendi (README, kod, üç makale, 8 GB çatalı; hiçbir şey indirilmedi): `docs\inceleme\LINGBOT_MAP2SLAM.md`. Bulgu: yayımlanan 2.0'da GCR yok, döngü kapamaz; Map2SLAM 1.0'la döngü kapıyor ama Linux ve 24 GB istiyor; öneri Map2SLAM'in tasarımını Nested'le kurmak. PLAN'ın faz tablosu ertelenenlerle güncellendi. |
| 2026-12-07 | Claude (Opus 5.5), aynı oturum | Sahibinin isteğiyle: sade dille döngü kapama raporu (`docs\inceleme\DONGU_KAPAMA.pdf`: kayma, LingBot 1.0 ve 2.0, GCR, Map2SLAM, Kâşif, kıyas, öğrendiklerimiz, Faz 5'in yolları); kare seçiciye canlı ve kayıttan kipleri (karar 0011'e ek; testli); ortak kare 15 cm deneyi (karışık, 10 cm kaldı); D kaydında iki kip (bu uçuşta fark yok); açık işleri hatırlatma kuralı (AGENTS, DURUM). |
| 2026-12-08 | Claude (Opus 5.5), aynı oturum | Sahibinin izniyle ("indirme gerektiren her şeyi yapabiliriz"; "A yolundan hiç bir değişiklik yapmadan devam") Faz 4a: Open3D (karar 0013) ve ICL-NUIM indi; ToF'la ölçek, harita, kayıttan harita, ICL-NUIM okuyucusu, veri testine harita; EuRoC'ta ToF'la ölçek zinciri böldü (birden sıçrama), tanı ve düzeltme. Kullanım sınırında bir kez durdu; commit yok. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Faz 4a bitti: ToF'la ölçek dört turda (yavaş çarpan, 61 ölçüm, dik zemin, benzer bakış), C ve D ile kendi drone'umuzda sınandı; veri setlerinde haritanın doğruluğu, pencere boyu (1/3/6) ve yükseklik çapası ölçüldü; kendi uçuşlarımızın haritaları (göz denetimi sahibinde); rapor, sunum, PDF; kapı: 427/428 test (ortama bağlı yeniden başlama süresi 10,4 s > 10 s), kapsam %98,44. Sahibinin isteğiyle commit'lendi (dalın son commit'i). |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin talimatıyla ("faz 4 tamamen bitene kadar devam"; indirme ≤ ~130 MB) Faz 4b ve 4c, indirmesiz: boş, dolu, bilinmeyen; sarı alan; engel mesafesi ve güvenlik sorgusu (arama ağacı önbellekte, sorgu 0,1 ms); veri setlerinde yanlış boş %4–6, yanlış güven (30 cm) %0–1; raporlar FAZ4B, FAZ4C, sunum FAZ4BC.pdf; kapı: 433 testin 432'si geçti, kapsam %98,37; kalan tek test ortama bağlı yeniden başlama süresi (11,0 s > 10 s; 4a'daki durumun aynısı, kabulü sahibinin). Sahibinin isteğiyle bu dalda commit'lendi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin isteğiyle 4b–4c commit'lendi (`94b0cd4`). Sahibinin sorusuyla Faz 4'ün bekleyen kararları sade dille açıklandı. Güvenlik payı önerisi düzeltildi: drone'un kendi yarıçapı (~20 cm) + en az 30 cm, yani ~50 cm (ilk yazımda drone'un boyu unutulmuştu; HARITA, SOZLUK, FAZ4C, FAZ4BC). Göz denetiminin komutu düzeltildi (`harita.py` henüz yalnız bu dalda). Sahibinin insan tespiti fikri değerlendirildi ("Sahibin kararını bekleyenler", Faz 4, madde 9). Bu düzeltmeler commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin göz denetimi ve Faz 4 kararlarının bir kısmı işlendi (DURUM, "Sahibin kararları (2026-12-09, öğleden sonra)"; HARITA; karar 0011; KALITE): çift duvar iki kipte (zincir 2 parça, telemetri köprüsü kaba; döngü kapama düzeltecek), kayıttan kip bazı duvarlarda canlıdan kötü (sınırlar daha da gevşetilmez); yeniden başlama 11 s kabul (ek test yok); 6 karelik katman döngü kapamadan sonra; güvenlik payı ~50 cm kabul. Yükseklik çapası, ToF'la ölçek ve üç küçük madde sade anlatıldı. Açık iş 6 artık odanın gerçek boyu. Göz denetiminde Open3D penceresinin ekran görüntüleri (P tuşu; 10 PNG, 10 kamera dosyası) çalışma kopyasının köküne düşmüştü: `2.0\data\analiz\harita\goz_denetimi_20261209\`e taşındı, kök `.gitignore`'a kural eklendi. Commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin kararları: ToF'la ölçek açık; yatay hata döngü kapamadan sonra. Yükseklik çapasında öneri sahibinin itirazıyla "açık"a döndü (önce 31 Ekim'de açık ve kapalı karşılaştırması). Kuzey, yön kayması, dikey hatadan yatay hata ve VO'nun rolü açıklandı. Göz denetiminin ölçümü (`data\araclar\goz_20261209\parca_olcumu.py`) önceki oturum kapanınca yarıda kalmıştı, yeniden başlatıldı. Commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Göz denetiminin ölçümü (sahibinin onayıyla; `data\araclar\goz_20261209\parca_olcumu.py`; haritalar `data\analiz\harita\goz_denetimi_20261209\`): iki kipte de zincir bir kez kopuyor (canlı 353. saniyedeki çok hızlı dönüşte, kayıttan kip 470. saniyede iki şüpheli hızlı kareden sonra); köprü ikinci parçayı 2,9–4,5° dönük koyuyor; iki kopya arası 13–20 cm, ICP'yle ~7 cm. Çift duvarın ve kayıttan kipteki kaymanın kaynağı büyük olasılıkla parça köprüsü (iki renkli haritayla sahibi doğrulayabilir). Commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin onayıyla yükseklik çapası 31 Ekim'de açık ve kapalı karşılaştırıldı (iki kip; `data\araclar\goz_20261209\parca_olcumu.py`, zemin ölçüsü eklendi): parça içinde zemin ToF'un düzeyine oturuyor (çapasız ~10 cm aşağıda), parçalar arasında 7–11 cm basamak açılıyor (her parçaya ayrı zemin); zincir, yatay doğruluk ve zeminin dalgası (~20 cm) değişmiyor. Öneri: tek zeminli çapa, Faz 5'te poz grafiğinde. ICP ve köprü karesi sahibine anlatıldı; sahibi çift duvarın nedenini doğruladı, döngü kapamayı ve daha az kopmayı onayladı, yön çapasını Faz 5'e not ettirdi. Commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin kararı: tek zeminli yükseklik çapası Faz 5'te poz grafiğinde (DURUM, PLAN); zemin basamağı şekille anlatıldı. Sahibinin isteğiyle köprü kareleri sınandı (31 Ekim, canlı kip, `canli_kopru`): 353. saniyedeki kopma kalktı, 470. saniyedeki kaldı (iki hızlı kare şüpheli); hızlı kareleri haritaya çizmemek parça içini iyileştirdi. Faz 4'te kalanlar sahibine sıralandı. Commit'lenmedi. |
| 2026-12-09 | Claude (Opus 5.5), aynı oturum | Sahibinin kararları: başlangıç değerleri onaylandı, insan tespiti son rötuşta, `main`'e birleştirme ilk hesabın modelinde, commit. Sahibinin isteğiyle D'nin ölçek pürüzü ölçüldü (`data\araclar\olcek_20261209\olcek_dikey.py`): neden dikey hız değil, eğik bakışta ToF ile kameranın farklı yüzeyleri ölçmesi; önerilen kural benzetimde 1,58 → 1,06, 31 Ekim'e dokunmuyor. 70°'lik sıçrama sınırı yardım etmedi (üç şüpheli kare çapa havuzunu boşalttı). Günün belge değişiklikleri commit'lendi. |
| 2026-12-10 | Claude (Opus 5.5), aynı oturum | Sahibinin onayıyla ölçek kuralı koda girdi (`kasif.scale`, iki test): D 1,58 → 1,10, 31 Ekim ve EuRoC değişmedi; tam kapı 434/435 (yeniden başlama 10,1 s, kabul içinde). Köprü havuzu denemesi: 31 Ekim kopmadan geçti; ama uçuşun iki yarısı yine 4,2° ayrı, çift duvarın asıl kaynağı köprü değil biriken dönme kayması (düzeltildi: DURUM, HARITA, ZINCIR, karar 0011). Commit'lenmedi. |
| 2026-12-10 gece | Claude (Opus 5.5), aynı oturum | Sahibinin kararıyla köprü karesi kayıttan kipte kalıcı (`kasif.chain` atlandı hükmü, `Map.add(draw=False)`, `kasif.replay`; 5 yeni test; ZINCIR, HARITA, SOZLUK, karar 0011). 31 Ekim kayıttan kip tek parça (108 kare, 9 köprü karesi, 2 atlandı); iki yarı yine 4,2° ayrı. Tam kapı 439/440 (yeniden başlama 11,0 s, kabul). Faz 4'ün kapanışı: kararlar FAZ4C ve FAZ4A'ya, FAZ4BC sunumuna (PDF yeniden), DURUM ve PLAN. Sahibinin gece talimatıyla Faz 5'e geçildi. Günlükler `data\araclar\kopru_20261210\`. |
| 2026-12-10 sabah | Claude (Opus 5.5), aynı oturum (kullanım sınırından sonra 08:10'da sürdü) | Faz 5: alt haritalar (`kasif.submaps`), poz grafiği (`kasif.graph`), döngü kapama (`kasif.loop`; parmak izi Nested'in metrik kolundan), veri testi `--dongu`, kayıttan harita döngülü. Bütün veri setlerinde koştu: ATE EuRoC 45,6 → 23,9 cm; 5a'nın kabulü geçti. Haritanın EuRoC V2'de bozulması için alt haritaların yeniden kurulması eklendi; ICP inceltmesi deneme olarak kapalı. D'de döngü yok; 31 Ekim'de çift duvar 16,6 → ~10 cm. Son kodla sıra sürüyor (`data\araclar\faz5_20261210\sira3.sh`). |
| 2026-12-10 öğle | Claude (Opus 5.5), aynı oturum | Faz 5'in son ölçümleri ve kapanışı: alt haritaların tembel yeniden kurulması, GNC'nin hızlanması (önceki ağırlıklarla), veri testinde ara kayıt ve yön hatası; ICP inceltmesi veride kötü (kapalı, kaldırılması soruluyor); karşılaştırma (doğrulama tekrarlı dokuda şart, GNC'siz aynı); D'de yön sınırı 10°'de başa dönüş 1,87 → 0,60 m; hızlı EuRoC'ta haritanın bozulması açık sorun. Raporlar FAZ5A, FAZ5B, sunum FAZ5.pdf; kapı: 471 testin 470'i, kapsam %98,00; kalan yeniden başlama 10,2 s. Commit sahibinin onayını bekliyor. |
| 2026-12-10 öğleden sonra | Claude (Opus 5.5), aynı oturum | Sahibinin isteğiyle depo public için denetlendi: anahtar yok, GPS olarak yalnız simülatörün İstanbul varsayılanı; geçmişte gizlilik kuralına aykırı üç görüntü (1.0, 28 Ekim) bulundu. Sahibinin kararıyla temiz geçmişli public kopya `Runomm/Kasif` (yalnız 2.0, `6a87c9e`'den); dal `main`'e birleştirilip gönderildi; güncelleme yolu AGENTS.md'de; süzgeç iki kez kuruldu, iki kurulum aynı kimliği verdi. Betikler (tam geçmiş denetimi, kurulum): `data\araclar\public_20261210\`. |
| 2026-12-10 öğleden sonra | Claude (Opus 5.5), aynı oturum | Sahibinin kararıyla kodun lisansı Apache 2.0 (`LICENSE`, standart metin); README'ye DA3'ün lisansı (Nested-1.1 ağırlıkları CC BY-NC 4.0) ve atfı; public kopyanın süzgecine `LICENSE` eklendi. |
| 2026-12-11 gece | Claude (Opus 5.5) | Faz 6 (sahibinin gece talimatı): 6a–6g; 6g'nin PC tarafı; OpenBLAS ölçümü; dur komutunun yeniden denenmesi; hata enjeksiyonu testleri; karar günlüğü; TensorRT'nin boyutları. Kullanım sınırında durdu. |
| 2026-12-12 | Claude (Opus 5.5) | Sahibinin talimatı ("gerekli her şeyi indir ve faz 6 bitene kadar devam et"): TensorRT indirildi ve denendi (öneri PyTorch), Nested'in ışın kolu budandı, poz grafiği seyrek (scipy), bekçinin harita sorgusu önbellekli, uzun oynatma (`--tekrar`), uçuş günlükleri ve özeti (`--ozet`), uçuş planı, FAZ6A raporu, 25010 değerlendirmesi, sunum, kapı (551 testin hepsi geçti, kapsam %97,33 (data/araclar/faz6_20261211/kapi2.log)). Betikler `data\araclar\faz6_20261211\`. |
| 2026-12-13 | Claude (Opus 5.5) | Sahibinin isteğiyle yatırımcı tanıtımı: claude.ai'de 12 slaytlık özel sunum; herkese açık TUM verisinden derinlik karşılaştırması ve döngü kapamalı yol (betikler `data\araclar\tanitim_20261212\`). |
| 2026-12-13 | Claude (Opus 5.5) | Sahibinin kararları (19 madde; "Sahibin kararları (2026-12-13)"): Faz 6A kapandı; commit, `main`'e birleştirme ve GitHub'a gönderim; ticari hedef yok (okul projesi); nihai hedef otonom tarama, önce simülasyon. AGENTS: ticari hedef, simülasyon kuralı, Open3D tuzağı. İstasyon penceresiyle 31 Ekim oynatıldı; Open3D'nin D tuşuyla depo klasörüne düşen dört derinlik görüntüsü depo dışına taşındı; 31 Ekim'in göz denetimi için iki harita yan yana açıldı (`data\araclar\oturum_20261213\yan_yana.py`). |
| 2026-12-13 akşam | Claude (Opus 5.5) | Sahibinin ikinci ve üçüncü yanıtları: TensorRT paketleri kaldırıldı (PyTorch kalır), döngünün yön sınırı 10°, Faz 5 eşikleri onaylandı, pusula çapası kapalı, scipy kalır; zincir ilkesi canlı motorda uygulandı (parça köprüsü yok, `Status.paused`, bekçide "zincir"); FUEL ve Mini 3 Pro çalışması incelendi (`docs/inceleme/`); otonomi planı yalnız süreye göre güncellendi; veri seti haritaları ve eğim karşılaştırması gösterildi. Pusula sınaması sahibinin isteğiyle durdu (ilk sürüm 20 GB bellek kullanıyordu; düzeltildi). |
| 2026-12-14 gece | Claude (Opus 5.5) | Sahibinin dördüncü yanıtları: iki otopilot kipi (360 ve curious), köprünün kurulumu ertelendi (öncelik simülasyon), eğim çapası açıklandı (öneri: önce gimbal-kamera eğim farkını ölç). Faz 7a'nın ilk sürümü: `kasif.sim` (sanal köprü, sanal drone, ışın izlemeli sahne, ICL hazırlığı), `scripts/simulasyon.py`, `LiveSource.stick`; sahte köprünün sunucusu `BridgeServer` olarak ayrıldı; SIMULASYON belgesi; 17 yeni test; hızlı kapı geçti (553 test, %95,59). Uçtan uca deneme: sanal ICL odasında gerçek istasyonun haritası gerçek yüzeye ortanca 8,3 cm. Filament'in siyah kareleri yüzünden çizim ışın izlemeyle. Canlı kipte kalibrasyonun istasyona verilmediği bulundu. |
| 2026-12-14 gece (2) | Claude (Opus 5.5) | Sahibinin gece talimatıyla (kararlar sabaha; 02:24'te kullanım sınırı yenilendi, 04:30'da bir kez daha): canlı kipte kalibrasyon hello'dan; sanal gimbal 1 s; ideal algı (`kasif.sim.truth`); otopilotun 360 kipi (`kasif.autopilot`, OTOPILOT.md); uçtan uca koşu (`kasif.sim.run`, `simulasyon.py --tarama`); emniyetin kıyı kuralı (durulan yerde yalnız dolu küp); sahnede pencerenin dışı gök ve tuğla; geri bakış. ICL'de Nested'le 25 bakış, zincir tek parça. 7c: planlayıcı (`kasif.planner`), keşif görevi (360 ve curious kipleri), iki odalı sahne, `--kesif`; bulgular: ToF'un adımı ölçeği kaydırıyor, Nested yordamsal odalarda kötü. İki kipin karşılaştırması (iki oda, ideal): curious 260 s'de 53,8 m², 360 409 s'de 51,6 m². Hızlı kapı 587 test, %94,70; yavaş simülasyon testleri (3) geçti. |
| 2026-12-14 sabah | Claude (Opus 5.5) | Zamanlanmış sürdürmeyle, sahibi uyurken: 7d'nin analiz aracı (`kasif.sim.analysis`; her anahtar karenin hatası koşullarıyla `kareler.csv`'ye, inceleme `--analiz`), ideal algının kare zamanı koşudan, otopilotta ayarlanabilir dönüş hızı (≤ 30°/s). ICL'de Nested'le üç dönüş hızında tarama: yukarı bakışta (+20°) derinlik %27–37 kısa (ToF o bakışın ölçeğini ölçemiyor; soru 11). Commit yok. |
| 2026-12-14 sabah (2) | Claude (Opus 5.5) | Zamanlanmış sürdürmeyle: analizde adım artık zincirin çapasına göre (şüpheli önceki kare karışmıyordu); koşular yinelendi. 20°/s'deki kopma yukarı bakışta; ikinci 20°/s koşusunda otopilot "IMU şüpheli, dur"da 14 dakika kilitlendi (Nested'in yukarı bakıştaki yön hatası); düzeltme: zincir dışı dur 30 s'de düzelmezse otopilot bırakır. Soru 12. Commit yok. |
| 2026-12-14/15 | Claude (Opus 5.5) | Sahibinin 12 yanıtı: commit üç parça (13 Aralık, 7a, 7b–7d); soru 2 (30 s kuralı yalnız aynı parçada; her durumun testi, veri setlerinde eski/yeni aynı) ve soru 8 (yolda kıyı ±0,3 m bandında) uygulandı. Soru 11: kısalma simülasyonun çiziminden (ICL'nin görüntüleri, TUM ve ETH3D ceiling_1'de yok); nedeni beş denemede bulunamadı. Soru 10: "eşya hep zeminin üstündedir", ilk ölçüm zemin (birim testleri). Soru 12: tavana bakan gerçek görüntüde de dönüş hatası zaman zaman 5°'yi aşıyor (ETH3D %8); (a) ve (b) yeniden soruldu. |
| 2026-12-15 | Claude (Opus 5.5) | Sahibi 11'i onayladı, 12'nin baştan sade anlatımını istedi. Ölçeğin çapalardan taşınması uygulandı (`Scale(carry=True)`; istasyonda `Settings.carry`, yalnız simülasyonda açık; veri testinde `--tasima`), beş birim testi; 12 yazışmada anlatıldı, (a) ve (b) kararı bekleniyor. İlk Nested taramaları yukarı bakışı düzeltti (0,75 → 0,93), ama bozuk bir pencereden sonra ölçek düştü ve toparlanmadı; teşhis (`ic_tutarlilik.py`) ve oynatmayla (`tasima_tekrar.py`) nedeni bulundu, ToF'un düzeltmesi hatanın yarısı (en çok %20) oldu. Bütün simülasyon koşuları ve gerçek veri sınaması yeniden sıraya kondu (`data\araclar\simulasyon\yeniden_kosu.sh`, günlükler `yeniden_kosu\`). |
| 2026-12-15 (2) | Claude (Opus 5.5) | Sahibi 12a'yı onayladı, 12b'de tavanı atlamayı beğenmedi (seçenek soruldu); pazartesi (2026-12-21) sunumu için projenin durumunu sordu. Simülasyon koşuları ölçek taşımanın son hâliyle: taramalarda harita hatası ortanca 6,3 cm (eskisi 10–12); keşifte Nested'le ikinci durak yok, ideal algıyla dönüş yolu bulunamadı. Kuyruğun kalanı `yeniden_kosu_devam.sh`'ta. |
| 2026-12-16 | Claude (Opus 5.5) | Keşfin iki sorunu (drone başlangıç dizisini kopyalamıyordu; başlangıca en yakın güvenli hücreye dönüş), 12b (IMU sınaması, tavana +10°'de yeniden bakış), görselleştirme (simülasyon ve veri setleri; `kasif.visual`, `kasif.sim.visual`), istasyonun üstten görünüşü 7 kat hızlı, Gaussian splatting (`kasif.splat`; gsplat derlendi; TUM fr3/long_office'te sınama PSNR'ı 19,4 dB, ağ 13,8 dB), iki odalı keşif (ideal, 5,2 dk, 8 durak, 51 m²). Bulgu: gerçek veride sahte engeller (6g). Kapı: 644 test. |
| 2026-12-16/17 gece | Claude (Opus 5.5), ikinci hesap | Sahibinin gece talimatıyla (zamanlanmış sürdürme; 02:56–04:51 arası kullanım sınırı): üç boyutlu çizim ve videolar, video aracı, Gaussian splatting turu ve çevrimdışı görüntüleyici, 31 Ekim'in oynatması ve Gaussian splatting'i (depo dışında), A/B veri testleri (EuRoC'ta taşıma 6/6 iyi), pazartesi sunumu (`raporlar\PROJE.pdf`), simülasyon testleri baştan. İdeal algıdaki ölçek kaymasının kök nedeni (gimbal eğilirken eğimin gecikme payı kadar kayık alınması) bulundu ve düzeltildi (`a728edf`, iki test); tam kapı 673/674 (%96,08). Soru 7 kapandı (ToF adımı 0,1 m); soru 3 ölçüldü (1°'den büyük sabit fark yok). Eğilme kuralının seçenekleri karşılaştırıldı (önerim: zemin yüksekliği düzleme uzaklıkla). Ayrıntı "Gece günlüğü (2026-12-16/17)". Push yok. |
| 2026-12-17 | Claude (Opus 5.5), ikinci hesap | Sahibinin kararları uygulandı: zemin yüksekliği düzleme uzaklıkla, eğilme kuralı kalktı (`d6f46e9`); taşıma gerçek uçuşta açık, ilk bayrak ToF'la doğrulanmadan harita çizilmez, otopilot önce yere bakar, pilot öğüdü (`84873cf`); soru 3 onaylandı, masa testi açık işlere. Sınama: simülasyon temiz, 31 Ekim'de ToF ile derinliğin uyumu iki kat sıkı (MAD 0,066 → 0,032). Tam kapı 678/680 (biri ortama bağlı süre, biri düzeltilen sim testi). Pazartesi sunumu güncellendi. Ultrareview incelendi: bu depodan çalıştırılmaz (geçmiş buluta gider, fark sınırı aşıyor). |
| 2026-12-17 akşam | Claude (Opus 5.5), ikinci hesap | Sahibinin isteğiyle yerel inceleme (`/code-review high`; ultrareview'dan vazgeçildi), altı bulgu düzeltildi (kesit başlangıcı kapsar, doğrulanmayan ölçekte otopilot bırakır, barometre hafızası, dönüş sınırı, otonom öğüt, ToF'suz kayıt); tam kapı 688/689. Sahibinin onayıyla `main`'e birleştirildi (ileri sarma) ve asıl depoya gönderildi; public kopya güncellenmedi. |
| 2026-12-17 gece | Claude (Opus 5.5), ikinci hesap | Sahibinin ikinci tur kararları AGENTS'a ve DURUM'a yazıldı (kilit yok, kalite önce); ölçek öğüdü bilgilendirici. Köprü 3.0.1: USB'den bağlantı, POCO'ya kuruldu, USB'den el sıkışma geçti. Simülasyonlu istasyon: tasarım belgesi, oda kataloğu, klavye, oturum ve yeni pencere yazıldı; sahibinin isteğiyle yarıda durduruldu (panel testleri ve uçtan uca deneme sırada). |
| 2026-12-18 | Claude (Opus 5.5), ikinci hesap | Simülasyonlu istasyonun testleri; 3B harita (`kasif.view3d`), simde karne, iki doğal dokulu oda (sahibinin kararıyla kaldırılacak); klavyede gimbal aralığı, ölçek öğüdü; arka duvar ölçümü (düz duvar kadrajı doldurunca Nested yarı uzaklık görüyor); sahibinin oturumlarında zincirin kalkışta kopması → "Haritalamaya başla/durdur" düğmesi (sahibinin önerisi) ve yer koruması; curious keşifteki kopmaların çözümlemesi. Sahibinin kararları (sentetik sahnelerden kurtul, gerçekçi veri, haritanın güncellenmesi, gerçek uçuş) ve devir notu. `main`'e birleştirilmedi. |
| 2026-12-18 gece | Claude (Opus 5.5), ilk hesap | Devir alındı; tam kapı devralınan hâl için geçti (745/746 (kalan tek test bilinen istisna: yeniden başlama 11,8 s > 10 s), kapsam %95,59). Uçuş hazırlığı: uçarken USB'nin kullanılamayacağı bulundu (telefonun ucu kumandada), istasyon Wi-Fi'ya göre düzenlendi (adres kendiliğinden, vazgeçme, sade neden); klavyede ve DUR'da emniyet düzeltmeleri; GPS'siz kalkış izni (U); gerçek kayıtların provasında haritanın hiç başlamadığı iki durum bulundu: çizilmeden kopan zincirde harita artık baştan başlıyor ("Yeni harita" düğmesi de var), kayan barometre ölçeği kilitlemiyor, ilk ölçek yüksekliğe göre doğrulanıyor. Sanal çubuğun yönleri eski DJI simülatörü kayıtlarından doğrulandı. UCUS_PLANI yeniden yazıldı, ELLE_UCUS yeni, kalan belgeler güncellendi. Tam kapı son hâl için 766/767 (kalan tek test aynı bilinen istisna; tek başına yinelenince 11,1 s > 10 s), kapsam %95,70. Dalda konu konu commit; `main` ve GitHub sahibinin onayını bekliyor. |
| 2026-12-18 gece (2) | Claude (Opus 5.5), ilk hesap | Sahibinin onayıyla uçuş hazırlığı `main`'e birleştirildi (ileri sarma); GitHub'a gönderilmedi. Sahibinin isteğiyle gereksiz skill'ler yalnız bu projede kapatıldı (`.claude/settings.json`: 8 eklenti, 32 kişisel skill; ponytail'in kopyaları sahibinin `/` menüsünde kalıyor). Ölçüm: 2.0 başladığından beri (25 Kasım) hiçbiri çağrılmamıştı. `claude-mem` ve ponytail eklentisi açık. |
| 2026-12-19 gece | Claude (Opus 5.5), ilk hesap | Sahibinin gece talimatıyla (05:20–07:30 arası kullanım sınırı) ilk gerçek otonom uçuş incelendi ([UCUS_20261218](raporlar/UCUS_20261218.md)): altı neden bulundu ve düzeltildi (iki kuzey, masa, kör cep, dur-kalk, tek kilit, yavaş çizim); uçuş için doluluk haritası (`kasif.occupancy`), köprü 3.0.2 (kurulmadı), komut kaydı, Replica sahnesi (7,7 MB), simülasyonda ayrı gövde kuzeyi, pazartesi sunumu. Gerileme denetimi ölçek kuralının iki yan etkisini yakaladı: EuRoC V2_01'in başlangıcı (alt sınırla düzeldi) ve denenen üst sınırın dış mekânı kilitlemesi (kaldırıldı). Ölçek değişince çalıştırılacak araçlar: `data\araclar\ucus_20261218\masa_olc.py` (altı EuRoC dizisi, işlemcide), `data\araclar\ucus_hazirlik_20261218\olcek_inceleme.py` (gerçek uçuş aralıkları). Hepsi dalda; `main`, GitHub ve telefon değişmedi. |
| 2026-12-19 öğleden sonra | Claude (Opus 5.5), aynı oturum | Sahibinin sabah kararlarıyla: gecenin işi `main`'e ve GitHub'a (`96d5c69`); köprü 3.0.2 telefona kuruldu, yanlış anahtarın reddi gerçek telefonda ilk kez sınandı (8/8). Dört yapay oda kaldırıldı (`kasif.sim.homes`, `kasif.sim.textures`); Replica'nın ikinci yerleşimi ve şato salonu (gerçek tarama; dosyanın 1,6 katlık ölçek hatasını Nested yakaladı) eklendi; oda planı süslü tavanda ve oynak zeminde de okunuyor. Nested'le şatoda keşif: 7 durak, 23 m, çarpma yok, başlangıca döndü. Sahibinin sorularına ölçümler: doluluk payının emniyete etkisi, hızın etkisi, ağ güvenliği (DOLULUK, OTOPILOT, KOPRU). İndirme: 106 MB (44 MB'ı kalıyor; işe yaramayan üç sahne silindi). Betikler ve günlükler `data\araclar\oda_hiz_20261219\`. Tam kapı 781/781, kapsam %96. |
| 2026-12-19 akşam | Claude (Opus 5.5), aynı oturum | Sahibinin şato denemesindeki üç sorun çözüldü (3B çizim ayrı süreçte, refleks, yeri şüpheliyken gitmeme, yüzey turu). Sahte engelin asıl nedeni (karelerin ölçek farkı) bulundu: ölçek grafiği ve ince ön bant; pay eğrileri ve tatlı nokta grafiği. Döngü araması çizimden sonraya alındı. Yanlış döngü (iki eş pencere) yakalandı ve denetim eklendi. Görsel odometri denendi (eklenmedi), şatonun Gaussian splat'i çıkarıldı (28,0 dB), dün geceki uçuş üç kodla yeniden ölçüldü. Tam kapı 799/799 (biri uyarlanıp tek başına yinelendi), kapsam %96. |
| 2026-12-20 gece | Claude (Opus 5.5), aynı oturum | 19 Aralık akşamının dört gerçek uçuşu incelendi ([UCUS_20261219](raporlar/UCUS_20261219.md)): DJI hızının eksik okunması (`kasif.motion`), yol noktasına geri dönme, kopan bağlantı (köprü 3.0.3 derlendi, kurulmadı), baştan tarama, erken biten keşif, masa kenarında hızlanma ve silinen haritalar bulundu ve düzeltildi. Görsel odometri yeni kayıtta ölçüldü, eklenmedi. Sanal drone gerçek DJI'ın hız huylarını aldı. Betikler `data\araclar\ucus_20261219\`. Hepsi dalda; `main`, GitHub ve telefon değişmedi; indirme yok. |
| 2026-12-20 akşamüstü | Claude (Opus 5.5), aynı oturum | Sahibi uçarken gördüklerini yazdı. Kendiliğinden alçalma bulundu (DJI masa kenarında iniyor; ilk raporda yanlış okunmuştu), yükseklik denetimi yazıldı. Brave kipi, pencerenin sadeleşen kipleri, köprüde pil ekranı, dönüş yolunun yeniden planlanması. Zenodo'dan dört tarama indirildi (371 MB, onaylı), üçü sahne oldu; gök, yukarı bakış ve üst bant tuzakları bulundu ve kapatıldı. Dışarıda gerçek motorla harita kayması açık kaldı. |
| 2026-12-20 akşam | Claude (Opus 5.5), aynı oturum | Üçüncü gerçek uçuş günü: hazırlık (köprü 3.0.3, 5 GHz hotspot, yan kayıt), iki uçuşun kaydı alınıp denetlendi; inceleme sahibinin isteğiyle sonraya kaldı ("Akşam çalışması (2026-12-20)") |
| 2026-12-22 gece | Claude (Opus 5.5), aynı oturum | 20 Aralık'ın iki uçuşu incelendi ([UCUS_20261220](raporlar/UCUS_20261220.md)): kırmızı masa ve brave'in kesilen dönüşü eşya kuralından (artık 0,5 m yukarıdan geçilir), emniyetin "Engel" iletisi görülmemiş yer için düzeldi, cam kapı ve devralmalar incelendi. Uçuşlar Nested'le yeniden işlendi (önbellek ve anlık haritalar). Simülasyon: Replica, şato, ICL |
| 2026-12-23 akşamüstü | Claude Opus 5.6 | Sahibinin dört isteği yazıldı ve simülasyonda sınandı: eşyanın üstünde 1 m boşluk kuralı, zeminle tavanın ortasından uçuş, brave'in hiç girmediği geçidi denemesi, otomatik kalkış ve iniş (alçak kalkışı 1,2 m'ye tamamlar). 19–22 Aralık'ın işi `main`'e birleşip GitHub'a gitti (`225b727`). Gerçek drone'da denenmedi; birleştirme onayı bekleniyor. |
