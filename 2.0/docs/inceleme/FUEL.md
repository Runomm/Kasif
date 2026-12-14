# FUEL'in incelemesi: kendi drone'umuzla gerçekleştirmek

> Sahibinin isteği (2026-12-13): "FUEL için GitHub reposunu buldum, repoyu incele. Nihai hedefimiz bunu kendi
> drone'umuz ile gerçekleştirmek. Reposunu forklayıp/kopyalayıp üzerine gerekli eklemeleri yapabilir miyiz?"
>
> Okunanlar (2026-12-13; kod indirilmedi): [depo](https://github.com/HKUST-Aerial-Robotics/FUEL), README, LICENSE,
> `exploration.launch`, `algorithm.xml`, `simulator.xml`; makale [arXiv 2010.11561](https://arxiv.org/abs/2010.11561).

## Kısaca

Kopyalamak hukuken mümkün, ama işe yaramaz: FUEL'in kendisi bizim drone'umuzda çalışmaz.

- **Lisans:** GPL-3.0. Kodu Kâşif'in içine alırsak, dağıtıldığında Kâşif'in tamamı GPL olmak zorunda kalır. Bugün
  Apache 2.0 ve public kopyası da öyle.
- **Varsayımlar:** FUEL'in neredeyse her parçası bizimkinden farklı bir drone varsayıyor:
  - saniyede 15–30 derinlik görüntüsü;
  - kaymayan bir konum kaynağı;
  - sabit, öne bakan bir kamera;
  - itme ve tutum düzeyinde komut.

  Bunların hepsini değiştirince geriye FUEL'den çok az şey kalıyor.

**Önerim:** FUEL'in yöntemini Kâşif'e kendi kodumuzla taşımak. Yöntem makalede açıkça anlatılıyor ve fikirler
telifli değil:
- sınırları artımlı kümelemek;
- her kümeye bakış noktası seçmek;
- hepsini dolaşan en kısa turu kurmak;
- turu yerelde inceltmek.

Kodu okuruz, kopyalamayız. Mini 3 Pro için yapılan çalışma da tam bunu yapıyor ([SELIUNINA_2025](SELIUNINA_2025.md)):
FUEL'in yapısını alıp tüketici drone'una uydurmuş.

## FUEL nedir

Zhou, Zhang, Chen ve Shen (HKUST), RA-L 2021: hızlı drone keşfi. Yayımlandığında öncekilerden 3–8 kat hızlıydı.
Dört katlı bir yapısı var:

```mermaid
flowchart LR
    d["Derinlik + konum"] --> h["Harita (SDF, 10 cm)"]
    h --> s["Sınır bilgi yapısı: sınırlar kümelenir, artımlı güncellenir"]
    s --> b["Her kümeye bakış noktaları (1,5–2,5 m'lik halkalarda, 15° adımla)"]
    b --> t["Global tur: bütün kümeleri dolaşan en kısa tur (ATSP, LKH)"]
    t --> y["Yerel inceltme: yakın kümelerin bakışları birlikte"]
    y --> p["En kısa süreli yol (B-spline) ve yön planı"]
    p --> c["Konum komutu → SO3 denetleyicisi"]
```

Benzetme: bir postacı. Bütün kapıları (sınır kümelerini) bir kez dolaşacak en kısa turu çizer, yürürken yeni kapı
çıktıkça turu günceller. Yalnız en yakın kapıya gitmek (açgözlü seçim) sık sık geri dönmeye yol açar.

## Depo (2026-12-13)

| | |
|---|---|
| Lisans | GPL-3.0 |
| Ortam | Ubuntu 18.04 (ROS Melodic) ve 20.04 (ROS Noetic); catkin; C++ |
| Bağımlılıklar | NLopt 2.7.1 (kaynaktan derlenir), Armadillo; TSP için LKH (koşulları ayrıca bakılmalı) |
| Paketler | `fuel_planner`: `active_perception` (sınırlar, bakış), `exploration_manager`, `plan_env` (harita), `path_searching`, `bspline`, `bspline_opt`, `plan_manage`, `poly_traj`, `traj_utils`; `uav_simulator`: harita üretici, SO3 drone benzeticisi, derinlik çizici |
| Etkinlik | Son commit 19 Kasım 2024; 64 açık konu; ROS 2 desteği yok. ROS Noetic'in desteği Mayıs 2025'te bitti. |

**Girdi ve çıktı** (launch dosyalarından):
- **Girdi:**
  - odometri (benzeticide 200 Hz) ve sensörün pozu;
  - derinlik görüntüsü (640 × 480, benzeticide 15 Hz) ya da nokta bulutu; derinlik 0,2–5 m;
  - kamera iç değerleri (fx = fy ≈ 387 px).
- **Harita:** FUEL'in kendi SDF haritası (10 cm). Keşif kutusu zorunlu; varsayılanı 20 × 30 × 2 m.
- **Çıktı:** konum komutu (`planning/pos_cmd`: konum, hız, ivme, yön), SO3 denetleyicisine.
- **Varsayılan sınırlar:** hız 2 m/s, ivme 2 m/s², yön hızı 60°/s.
- **Benzetici:** nokta bulutu haritasından derinlik çiziyor; renkli kamera görüntüsü yok.

## Kâşif'le uyuşmazlıklar

| FUEL varsayıyor | Kâşif'te | Sonuç |
|---|---|---|
| Saniyede 15–30 derinlik, 100 Hz'den sık odometri | Nested saniyede ~1–1,5 anahtar kare; kare haritaya 0,5–2,4 s geç giriyor | FUEL'in sürekli yeniden planlaması eski haritaya göre uçar; 2 m/s'de tehlikeli |
| Kaymayan odometri | Zincir kayar; döngü kapanınca alt haritalar yerinden oynar | FUEL'in haritası yeniden yerleşmeyi bilmiyor |
| Sabit, öne bakan derinlik kamerası (~80° görüş) | Gimbal: aşağı (−45°), düz, yukarı (+20°); 67° görüş | FUEL'in bakış ve yön planı gimbali bilmiyor; senin dur-bak taramanla çakışır |
| SO3 denetleyicisi: itme ve tutum | DJI sanal çubuk: yalnız hız komutu (köprü, en çok 3 m/s, 60°/s) | Yolun hız komutuna çevrilmesi gerekir |
| Keşif kutusu bitene kadar uçar | Senin hedefin: verilen süre, süre dolunca başlangıca dönüş | Süre bütçesi ve dönüş koşulu yok |
| ROS 1 + Linux | İstasyon Windows'ta, Nested ekran kartında | WSL2 + Ubuntu 20.04 + ROS Noetic ve iki dünya arasında köprü |
| GPL-3.0 | Kâşif Apache 2.0 | Kod Kâşif'e kopyalanamaz; ayrı süreçteki bir fork GPL kalabilir |

## Seçenekler

**A. Fork + WSL2 + ROS köprüsü.**
- Ne gerekir: FUEL'i WSL2'de derlemek; Kâşif'in derinlik ve pozunu ROS'a aktaran bir köprü; FUEL'in komutunu DJI'ın hız
  komutuna çeviren bir izleyici.
- Sonuç: yukarıdaki tablonun her satırı FUEL'in bir parçasını değiştirtiyor (hız, kamera modeli, gimbal, harita, denetim,
  bitiş). Geriye FUEL'in kabuğu kalır; iki dil, iki işletim sistemi ve bakımı biten bir ROS sürümü.

**B. FUEL'in yöntemini Kâşif'e taşımak (önerim).**
- FUEL'in planlama katmanları Python'da yeniden yazılır, bizim haritamızın (TSDF + ESDF, alt haritalar) üstünde.
- Bizim emniyet bekçimiz, dur-bak taramamız, süre bütçemiz ve başlangıca dönüş koşulumuzla birlikte çalışır.
- Kod bizim, Apache kalır. FUEL'in kodu ayrıntıları doğru anlamak için okunur (ör. sınır kümelerinin bölünmesi, bakış
  noktasının kapsama sayımı), kopyalanmaz.

**C. FUEL'i yalnız kıyas için çalıştırmak (isteğe bağlı, sonra).**
- WSL2'de kendi benzeticisinde, bizim simülasyon odalarına benzer haritalarla.
- Bizim planlayıcımızın turunun uzunluğu ve süresi FUEL'inkiyle karşılaştırılır.
- Kod Kâşif'e girmez.

## FUEL'den ne alıyoruz

| FUEL | Kâşif'teki karşılığı |
|---|---|
| Sınır bilgi yapısı: kümeler artımlı güncellenir | Haritanın boş ve bilinmeyen sınırı; alt haritaların sürümüyle yalnız değişen yerler yeniden hesaplanır (bekçinin kıyı önbelleği gibi) |
| Kümeye bakış noktaları (halka örnekleme, görülecek sınır hücresi sayısı) | Durak adayları: güvenli boşlukta, engelden en az 0,8 m; kapsama 8 yön × 3 bakışla görülecek hücreler |
| Global tur (ATSP) | Durakların sırası: küçük boyutta (≤ ~30 durak) kendi çözümümüz yeter (en yakın komşu + 2-opt; az durakta tam çözüm) |
| Yerel inceltme | Yakın 3–7 durağın yeri birlikte seçilir |
| Yön planı, B-spline yol | Gerek yok: dur-bak; duraklar arası düz yol, yavaş hız komutu (0,3 m/s) |
| Bitiş: sınır kalmadı | Süre doldu ya da dönüş vakti geldi → başlangıca dön; sınır kalmadıysa da dön |

## Plana etkisi

[OTONOMI_PLANI](../OTONOMI_PLANI.md), 7c: tek tek "en iyi sonraki durak" yerine FUEL'deki gibi global tur ve yerel
inceltme. Simülasyonda iki yol karşılaştırılır: açgözlü seçim ve tur. Ölçülen, aynı sürede taranan alan ve yolun
uzunluğu.
