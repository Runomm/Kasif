# Kâşif: yapay zekâ ajanları için başlangıç

Bu dosya, bu projede çalışan her yapay zekâ modeli ve ajan içindir (Claude, Codex, Gemini…). Bir oturuma sıfırdan
başlıyorsan önce bunu, sonra durum dosyasını oku. Kaldığın yerden devam etmek için gereken her şey depoda yazılıdır.

## Proje

Kâşif, DJI Mini 3 drone'unun kamerasından derinlik, konum ve harita çıkaran bir yer istasyonudur.

| Klasör | Ne | Kural |
|---|---|---|
| `1.0/` | Eski sistem; yalnız arşiv | Dokunma. 2.0 hiçbir şeyi buradan okumaz. Testlerine ve ölçümlerine güvenme. |
| `2.0/` | Sıfırdan yazılan yeni sistem | Her şey burada: kod, belgeler, sanal ortam, model ağırlığı, veriler. |

## Önce oku (sırayla)

1. [2.0/docs/DURUM.md](2.0/docs/DURUM.md): şu anki faz, "Devir" (son geçiş), "Sıradaki işler", sahibin kararını
   bekleyenler, son günlük. Eskisi [2.0/docs/GECMIS.md](2.0/docs/GECMIS.md)'de; gerektikçe bakılır.
2. [2.0/docs/PLAN.md](2.0/docs/PLAN.md): amaç, ilkeler, mimari, fazlar.
3. [2.0/docs/karar/](2.0/docs/karar/): alınmış kararlar ve gerekçeleri. Bir kararı değiştirmeden önce sahibine sor.
4. [2.0/docs/KALITE.md](2.0/docs/KALITE.md): ISO/IEC 25010:2023 hedefleri, test düzeyleri, "bitti" tanımı.
5. Son faz raporu: [2.0/docs/raporlar/](2.0/docs/raporlar/).
6. Gerektikçe: [2.0/docs/SOZLUK.md](2.0/docs/SOZLUK.md) ve bileşen belgeleri (`2.0/docs/bilesenler/`).

## Sahibin kalıcı kuralları

- **Dil:** yanıtlar, belgeler, arayüz metinleri ve kod yorumları Türkçe; kod adları İngilizce.
- **Tartış:** sahibinin söylediği her şeyi değerlendir. Katılmadığın yeri gerekçesiyle söyle; yanlış bir varsayımı
  sessizce kabul etme. Sahibi bunu açıkça istiyor.
- **Basit anlat:** sahibi, kodda gösterilen her yerin ne yaptığını ve sistemin akışını açıklayabilmeli. Sade Türkçe
  ve benzetmeler kullan.
- **Bitti tanımı:**
  - Belgesi (`2.0/docs/sablon/BILESEN.md`) ve testi olmayan bileşen bitmiş sayılmaz.
  - Her faz üç şeyle biter: Markdown rapor (`2.0/docs/sablon/FAZ_RAPORU.md`), kapsamlı bir PDF sunum
    (`2.0/docs/sunum/` → `2.0/scripts/pdf.py`) ve kalite kapısı.
  - Kapı geçmeden sonraki faza geçilmez.
- **Gereksiz kod yok:** her satır bir ihtiyaca bağlıdır; kodda yalnız önemli yerleri açıkla.
- **Git:** commit yalnız sahibinin isteğiyle; push her seferinde yeni onayla. Ana dala doğrudan işleme. Commit ve
  PR'lara yapay zekâ imzası ya da `Co-Authored-By` ekleme.
- **İndirme:** yalnız onayla; dosyayı, kaynağı ve boyutu söyleyerek sor.
- **Gizlilik:** sahibinin odasının fotoğrafı, karesi, haritası ya da renkli nokta bulutu depoya ve belgelere girmez;
  yalnız şematik çizim. Kayıtlar depo dışında kalır.
- **DJI ve köprü anahtarı:** `android_bridge/local.properties` (1.0 ve 2.0) içindeki DJI uygulama anahtarı ve köprü
  anahtarı (`BRIDGE_KEY`), `2.0\kasif.local.toml`'daki `[bridge] key` asla commit'lenmez, yazdırılmaz. DJI Fly
  decompile edilmez.
- **Uçuş:** uçuş kararı sahibinindir. Ajanlar gerçek uçuşu kendileri başlatmaz; otopilotu (tarama ya da keşif)
  sahibi başlatır ("Başlat" 2026-12-23'ten beri yerdeki drone'u kendisi kaldırır: gerçek köprüye bağlıyken ajan
  basmaz). Yazılımda kip kilidi yoktur; kumandanın çubuğuna dokununca kontrol pilota geçer (sahibinin kararı,
  2026-12-17: "otonom keşfi ben istersem yaparım … drone'a herhangi bir kilit koyma").
- **Kalite önce:** tarih hedefi kaliteden ödün verdirmez; her zaman tam ve doğru çözüm uygulanır, kısa yola sapılmaz
  (sahibinin sözü, 2026-12-17).
- **Simülasyon:** otonom uçuş önce simülasyonda sınanır, sonra gerçek uçuşta. Sahneler gerçekçi olmalı (ICL gibi);
  kendi kurduğumuz yapay sahneler yanıltıcıydı, kaldırıldı (sahibinin kararı, 2026-12-18: "sorun büyük oranda veride …
  ICL gibi başka veri setleri bul ya da üret"; 2026-12-19'da yapıldı). Simülasyonun hata oranları yalnız
  fikir verir; sahibi aksini söylemedikçe kararlarda dikkate alınmaz, ama kayıtları tutulur ve analiz edilir: hata
  neye göre artıyor, neye göre azalıyor (sahibinin kuralı, 2026-12-13).
- **Tanım:** Kâşif'i "tek kameralı" diye tanımlama; sahibi ikinci ve üçüncü kamera planlıyor.
- **Ticari hedef yok:** Kâşif bir okul projesi (sahibinin kararı, 2026-12-13); ticari kullanıma kapalı (CC BY-NC)
  model ağırlıkları kullanılabilir.
- **Haritalama:** esas girdi görüntü. ToF gerektiğinde haritalamada da kullanılır (sahibinin kararı, 2026-12-01);
  asıl işi ölçek düzeltmesi; yükseklik çapası ve emniyet (alttaki boşluk) için de kullanılır, çünkü yer
  yüksekliğini kaymadan ölçer. Sınırları: menzili ~8 m, tam altındaki ilk
  yüzeyi (eşyanın üstünü) ölçer. Menzil dışında ve ToF'suz platformda sistem onsuz çalışır.
  Harita yeni gözlemle güncellenir: uzaktan dolu çizilen yer (ör. kanepenin arkası) yakından boş görülünce silinir
  (sahibinin kararı, 2026-12-18). Canlı uçuşta haritalamayı pilot "Haritalamaya başla/durdur" düğmesiyle
  başlatır ve durdurur (sahibinin önerisi, 2026-12-18).
- **Açık işleri hatırlat:** DURUM'daki "Sahibin açık işleri" listesini her fırsatta, en azından her işin sonunda
  yanıtın sonunda kısaca hatırlat; sahibi ilk uygun zamanında ilgilenir (sahibinin isteği, 2026-12-07).
- **Eşikler kalıcı değil:** sahibinin onayladığı sayısal eşikler başlangıç değeridir; iş ilerledikçe veriyle
  iyileştirilir (sahibinin sözü, 2026-12-07).
- **Kare seçici canlıda titiz, kayıttan işlerken gevşek:** amaç kalitesiz alanı boş bırakmak değil, sezip yeniden
  çektirmek (karar 0011; sahibinin kararı, 2026-12-07).
- **Yerel çalış:** bulut oturumu açma, önerme.
- **pip:** bu bilgisayardaki `pip.ini` erişilemeyen bir dizin gösteriyor; her pip komutunda `PIP_CONFIG_FILE=nul`
  kullan.

## Ortam

| Ne | Nerede |
|---|---|
| Asıl klasör ve git kökü | `C:\Projects\DroneHaritalama` (Windows 11, Python 3.12.0, RTX 4060 Laptop 8 GB, sürücü 621.24) |
| Sanal ortam | `2.0\.venv` (git dışı); kurulum: [2.0/README.md](2.0/README.md) |
| Model ağırlığı | `2.0\models\DA3NESTED-GIANT-LARGE-1.1` (git dışı); ortam testi SHA-256 değerini denetler |
| Makineye özgü yollar | `2.0\kasif.local.toml` (git dışı) |
| Köprü anahtarı | `2.0\kasif.local.toml` ve `2.0\android_bridge\local.properties` (git dışı); bir kez `scripts\anahtar.py` üretir |
| Köprünün derlenmesi | JDK 25 (`C:\Program Files\Java\jdk-25`), Android SDK (`%LOCALAPPDATA%\Android\Sdk`), Gradle bağımlılıkları `~\.gradle`'da (378 MB, indirildi). `local.properties` yoksa `ANDROID_HOME` verilir. |
| Kayıtlar (veri) | `2.0\data\kayitlar` (git dışı; oda görüntüsü içerir) |
| Veri setleri | `2.0\data\veri_setleri` (git dışı). TUM RGB-D'nin fr1/desk ve fr1/360 dizileri `tum\` altında, arşiv olarak; SHA-256 değerleri DURUM.md'de |
| Sağlık denetimi | `2.0` klasöründe `.venv\Scripts\python scripts\kalite.py`. Kapı geçiyorsa ortam ve kod sağlamdır. |

## Çalışma kopyaları (worktree)

Claude Code bir oturumu `.claude\worktrees\<ad>` altında, ayrı bir git çalışma kopyasında açabilir. O zaman:

- Kod çalışma kopyasında yazılır ve commit'lenir; sonra asıl klasördeki dala birleştirilir.
- Git dışı büyük dosyalar (`.venv`, `models`, `data`) yalnız asıl `2.0` klasöründe durur. Çalışma kopyasında
  `2.0\kasif.local.toml` oluştur; `[paths]` altına şu iki satırı yaz:
  `models = "C:/Projects/DroneHaritalama/2.0/models"` ve
  `recordings = "C:/Projects/DroneHaritalama/2.0/data/kayitlar"`.
- Çalışma kopyasında `.venv` yok; komutlar asıl klasörün ortamıyla çalışır. Ör. çalışma kopyasının `2.0`'ında:
  `C:\Projects\DroneHaritalama\2.0\.venv\Scripts\python scripts\kalite.py`.
- Köprüye bağlanacaksan asıl klasörün `2.0\kasif.local.toml`'undaki `[bridge] key` satırını kendi
  `kasif.local.toml`'una kopyala; anahtarı ekrana yazdırma.
- Hangi dalın nerede olduğu, DURUM.md'nin "Git" bölümünde yazar.

## Public kopya (github.com/Runomm/Kasif)

Sahibinin kararı (2026-12-10): proje, CV'deki bağlantı için `github.com/Runomm/Kasif`'te herkese açık. Asıl depo
(`Runomm/DroneHaritalama`) özel kalır: geçmişinde gizlilik kuralına aykırı görüntüler var (1.0 dönemi; sonra silindi
ama geçmişte duruyor).

- Public kopyada yalnız `2.0/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `.gitignore` ve `LICENSE` var. Geçmişi
  2.0'ın ilk commit'inden (`6a87c9e`, 2026-11-25) başlar; 1.0 girmez.
- **Asıl deponun dallarını Kasif'e asla doğrudan gönderme; Kasif'i asıl depoya uzak (remote) olarak ekleme.** Oraya
  giden her şey aşağıdaki süzgeçten geçer.
- Güncelleme, sahibinin onayıyla ve `main` güncelken; Git Bash'te, geçici bir klasörde:

  ```bash
  git clone --no-local --single-branch --branch main C:/Projects/DroneHaritalama kasif_public && cd kasif_public
  export FILTER_BRANCH_SQUELCH_WARNING=1 ROOT=6a87c9ea6a44c4fe714218c7178671e73f0efec3
  export KEEP='^(2[.]0/|README[.]md$|AGENTS[.]md$|CLAUDE[.]md$|[.]gitignore$|LICENSE$)'
  git filter-branch --prune-empty \
    --index-filter 'git ls-files -z | grep -zvE "$KEEP" | xargs -0 -r git rm -q --cached --' \
    --parent-filter 'if [ "$GIT_COMMIT" = "$ROOT" ]; then cat >/dev/null; else cat; fi' -- main
  git log --name-only --format= | grep -iE '[.](png|jpe?g|ply|mp4)$' | sort -u
  git push https://github.com/Runomm/Kasif.git main
  ```

  Görsel listesinde yalnız `2.0/docs/sunum/gorsel/` altındaki görseller olmalı: simülasyondan ve açık veri
  setlerinden (TUM, EuRoC, ICL-NUIM, Habitat'ın şato salonu, Zenodo'nun üç dış mekânı); sahibinin odası hiçbirinde
  yok (2026-12-17'de proje sunumunun görselleri eklendi). Süzgeç aynı kaldıkça aynı commit'ler aynı kimliği alır; gönderim ileri sarmadır. Gönderim reddedilirse
  süzgeç ya da geçmiş değişmiştir: zorlama, nedenini bul.
- Köke yeni bir dosya eklenirse `KEEP` listesine de eklenir; yoksa public kopyaya girmez.

### Bulutta kod incelemesi (ultrareview)

Bulutta inceleme (`/code-review ultra`) asıl depodan çalıştırılmaz: yerel depo buluta bütün dallarıyla ve geçmişiyle
yüklenir, geçmişte 1.0'ın oda görüntüleri var (2026-12-17'de Claude Code'un belgesinden doğrulandı). İncelenen,
kodun bugünkü hâlidir; eski hâlleri incelenmez (sahibinin kararı, 2026-12-17). Kopyanın yeri ve parçaları DURUM'da.

- Bugünkü ağaç, yukarıdaki `KEEP` yollarıyla dışarı alınır (`git -c core.autocrlf=false archive <dal> 2.0 README.md
  AGENTS.md CLAUDE.md .gitignore LICENSE`); geçmiş hiç taşınmaz. Denetim: görsel listesi yukarıdaki gibi, gizli dosya
  (`*.local.toml`, `local.properties`, `.env`) ve 1.0 yok.
- Ultrareview'un varsayılan sınırı 500 dosya ve 8.000 değişen satır: kod gruplara bölünür. Her grup için depo dışında
  geçmişsiz, iki commit'lik ayrı bir depo: taban (grubun dosyaları yok) ve uç (ağacın tamamı); yazar yapay
  (`inceleme`), uzak depo yok. Komut tabanı açıkça verir (`/code-review ultra taban-N`); inceleme yalnız grubun
  dosyalarını inceler, deponun geri kalanı bağlamdır. Bulgular asıl çalışma kopyasında düzeltilir.

## Oturumlar ve hesaplar arası geçiş

İş birden çok Claude hesabı ve oturumu arasında sırayla sürer (sahibinin kararı, 2026-12-05); aynı anda tek oturum
çalışır. Bir oturumun bildiği her şey, oturum bitmeden depoya geçer: hafıza yalnız depodadır. Her geçiş DURUM.md'nin
"Devir" tablosuna bir satır ekler.

**Başlarken:**
1. Oturumu yalnız asıl klasörde aç: `C:\Projects\DroneHaritalama`. Bir çalışma kopyasının ya da `1.0`, `2.0`
   klasörünün içinde açma: iç içe çalışma kopyası oluşur (1.0'da oldu, karışıklığın nedenlerinden biriydi).
2. Bu dosyayı ve [2.0/docs/DURUM.md](2.0/docs/DURUM.md)'yi oku: "Devir" tablosunun son satırı ve "Sıradaki işler".
3. Çalışma kopyan `main`'in son hâlinden açılmış olmalı: `git log -1 --oneline` ile `git log -1 --oneline main` aynı
   olmalı. Eski bir oturuma dönüyorsan önce `git merge main` ile güncel `main`'i kendi dalına al.
4. `2.0\kasif.local.toml`'u kur (yukarıda, "Çalışma kopyaları") ve hızlı kapıyı çalıştır (`scripts\kalite.py --hizli`).
5. "Devir" tablosunun son satırına çalışma kopyanın ve dalının adını yaz.

**Bitirirken** (kullanım sınırı yaklaşınca da, işi yarıda bırakırken de):
1. DURUM.md: yaptıkların; yarım kalan işin tam yeri ve bir sonraki adım; "Sıradaki işler"; sahibin kararını
   bekleyenler; günlüğe bir satır (tarih, model ve hesap, ne yapıldı).
2. Depo dışına yazdığın betiklerin ve sonuçların yerini DURUM'a yaz. Oturumun geçici klasöründekileri
   `2.0\data\araclar\`a taşı; geçici klasör silinebilir.
3. Kalite kapısı geçmeden bir işi "bitti" diye işaretleme.
4. Sahibinin onayıyla commit ve `main`'e birleştirme (önce güncel `main`'i al, çakışmayı çöz, kapıyı geçir). GitHub'a
   gönderme ayrıca onayla. Commit'lenmemiş bir şey bırakma.
5. Arka planda çalışan işi durdur: indirme, çekim penceresi, GPU işi. Köprüye bağlı kalma.
6. "Devir" tablosuna giden oturumun satırını yaz: geçişte `main`'in hâli ve sıradaki adım.

Sonraki oturum (başka bir model, başka bir hesap ya da bağlamı sıfırlanmış sen) yalnız depoyu okuyarak kaldığın yerden
devam edebilmeli.

## Bu bilgisayarda bilinen tuzaklar

- **Bash aracında ters eğik çizgi:** heredoc'ta `\\` tek `\` olarak gider; Python kaynağında `\v`, `\a`, `\t`
  denetim karakterine döner (bir kez belgeye görünmez karakter girdi). Ters eğik çizgili betiği dosya aracıyla yaz ve
  çalıştır; sonra değişen dosyalarda denetim karakteri ara.
- **Satır sonları:** DURUM, SOZLUK, KAYIT gibi bazı belgeler CRLF, çoğu dosya LF. Düzenlerken satır sonunu koru.
- **Asıl klasöre yazma:** çalışma kopyasındaki oturumun dosya araçları asıl klasöre (ör. `2.0\data`) yazamaz; oraya
  kabukla ya da Python'la yazılır.
- **GPU süre testleri:** başka uygulamalar (Wallpaper Engine, tarayıcı) ekran kartını kullanırken ya da ekran tümleşik
  karta geçince tam kapının süre ve bellek testleri kalabilir (DURUM, "Sıradaki işler" 1).
- **`grep -P`** bu bilgisayarın yerel ayarında çalışmıyor.
- **Open3D penceresi:** D tuşu derinlik, P tuşu ekran görüntüsünü o anki klasöre kaydeder; klavye görüntüyü
  döndürmez (fare döndürür). Harita penceresini depo dışındaki bir klasörden aç: 2026-12-13'te dört derinlik
  görüntüsü depo klasörüne düştü (oda haritası; gizlilik kuralı gereği depo dışına taşındı).
- **Arka plan işini durdurmak:** yalnız alt süreci (ör. `curl`) değil, onu çalıştıran betiği de durdur; birkaç saniye
  sonra yeniden denetle. 3 Aralık'ta betik `curl`'ü 15 s sonra yeniden başlattı ve indirme, "durduruldu" yazılmasına
  rağmen sürdü.
- **Kayıtlardaki GPS:** koordinat hiçbir yere yazılmaz; yalnız başlangıca göre metre (gizlilik).
- **Ekran kartında tek Nested:** iki ölçüm aynı anda çalışırsa iki model (~2 × 3,6 GB) ve pencereleri 8 GB'ı aşar,
  süreler ve sonuçlar bozulur. Uzun ölçümleri sıraya koy: öncekinin bitişini bekleyen bir arka plan komutu
  (`until grep -q "sonuç:" <günlük>; do sleep 5; done; <sonraki>`). Kullanım sınırında oturum dursa da sıra sürer.
