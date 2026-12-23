"""ToF'la ölçek düzeltmesi (karar 0011, "ToF'un yeri"; docs/bilesenler/OLCEK.md).

Nested derinliği metreyle verir, ama ölçeği sahneye göre şaşabilir (EuRoC'ta yol gerçeğinden %10–25 kısa). ToF ise
drone'un tam altındaki ilk yüzeye uzaklığı doğrudan ölçer. Benzetme: Nested'in cetveli biraz esnek; ToF tek bir noktada
doğru ölçen ikinci bir cetvel. İkisi aynı şeyi (kameranın zemine yüksekliğini) ölçünce oranları esnemeyi verir.

- Nested'in yüksekliği (floor_height): karenin derinliğinden noktalar çıkarılır, gimbalin yönüyle dünyaya döndürülür
  (kamera merkezde kalır). Yukarı bakan ve ufkun en az MIN_FLOOR_DEG altında görülen yüzeyler arasında en alçak
  kalabalık düzey zemindir. O düzeyin noktalarına bir düzlem uydurulur; kameranın yüksekliği düzleme dik uzaklıktır
  ("halı yolu"; sahibinin kararı, 2026-12-17). Düzlemin altında görünen bir yer varsa o düzlem zemin değil eşyadır
  (masa): ölçüm yok. İlk gerçek uçuşta (2026-12-18) masalar taşınan ölçeği dört karede 1,06'dan 1,62'ye şişirdi.
  Gimbalin eğimi yalnız noktaları seçer: birkaç derece kayık olsa da uzaklık değişmez. Eskiden yükseklik gimbalin
  yukarısına izdüşümdü; video ile telemetri arasındaki farkın payı bilinmezken gimbal eğilince eğim ~2° kayıyor, zemin
  1,2 m'de ~5 cm kısa çıkıyordu (simülasyon, 2026-12-17). Zemin yeterince görünmüyorsa ölçüm yok.
- ToF'un yüksekliği: ToF + TOF_OFFSET_M (algılayıcı kameradan biraz aşağıda).
- Oran (Scale.add) yalnız güvenilir anda alınır: ToF geçerli ve menzil içinde; altta eşya yok. ToF Nested'in ham
  yüksekliğinden çok kısaysa (RAW_MIN) drone kesin eşyanın üstündedir; tanık yokken gelen ilk ölçümü de bu sınar.
  Gerisini iki tanık söyler:
  ToF'un barometreye göre farkı zemindeki değerinden sıçradıysa, ya da Nested'in zemini (o anki ölçekle) ToF'u
  tutmuyorsa. İkisinden biri ToF'u doğruluyorsa ölçüm alınır. Taşımada "o anki ölçek" çapalardan taşınandır; ilk kabul
  edilen ölçümden sonra tanıklık eder. Önce yalnız benzer bakıştan üç ölçüm birikince tanıklık ediyordu: barometre o
  arada kayarsa (gerçek uçuşlarda dakikada 20–40 cm) her ölçüm "altta eşya" diye reddediliyor, hafıza güncellenmediği
  için kilit hiç açılmıyordu (29 Ekim uçuşu: zemin kadrajdayken art arda 11 ret; 2026-12-18).
- Barometre "eşya" derken alınan ölçüm ölçek için geçerli (ToF ile kamera aynı eşyayı ölçmüş olabilir), yükseklik çapası
  için değil (grounded): ilk gerçek uçuşta böyle dört kare drone'u haritada 0,7 m aşağı çekti.
- Barometre tanığının zemini (sahibinin kararı, 2026-12-14): ilk ölçüm zemindir; hafızaya yalnız kabul edilen ölçümler
  girer. Eşya hep zeminin üstündedir: ToF birden kısalırsa altta eşya var (hafıza değişmez). Birden uzarsa ve
  RESET_SAMPLES ölçüm sürerse önceki "zemin" eşyaymış: hafıza yeni düzeye döner (resets artar; zincir yükseklik
  çapasının zeminini yeniden kurar). Önceden reddedilen ölçümler de hafızaya giriyordu: drone eşyanın üstünde uzun
  bekleyince (360 tarama) eşya zemin sanılıyordu (simülasyon, 2026-12-14).
- Ölçek, benzer bakıştan alınmış son geçerli oranların ortancasıdır: tek bir yanlış ölçüm ölçeği kaydıramaz. Zincir her
  pencerenin derinliğini ve yer değişimlerini, ona yavaşça yaklaşan bir çarpanla çarpar (kasif.chain).
- Ölçeği çapalardan taşımak (carry; sahibinin kararı, 2026-12-15: şimdilik yalnız simülasyonda açık): Nested'in ölçeği
  pencereden pencereye değişir; simülasyonda yukarı bakışta %34 kısa (gerçek görüntüde bu boyda değil; DURUM, soru 11).
  Şüphesiz yerleşen her karenin ölçeklenmiş derinliği "dayanak" olarak saklanır. Benzetme: bayrak yarışı; ölçek elden
  ele geçer.
  - Pencerenin çarpanı: çapaların bu penceredeki derinliğinin dayanaklarına oranı (aynı kare iki kez ölçülmüş; yalnız
    CARRY_RANGE_M içindeki noktalar).
  - ToF: kare yerleşince ToF'un kabul edilen ölçümü taşınan ölçeğin hatasını ölçer (ToF'un yüksekliği / karenin
    derinliğinden bulunan yükseklik); karenin dayanağı hatanın CARRY_GAIN'i kadar düzeltilir (yükseklik çapası gibi),
    sonraki kareler düzeltilmiş ölçeği taşır. Nested arada bir pencereyi bozuk verir (simülasyonda bir pencerede yeni
    kare çapalarından %30 kısaydı); hata taşınır, ToF birkaç aşağı bakışta düzeltir. Bakışa göre kestirim (value_at)
    burada kullanılmaz: Nested'in ham ölçeği yalnız bakışa değil, penceredeki öbür karelere de bağlı (simülasyonda düz
    bakış aşağıdan gelince 0,91, yukarıdan gelince 0,66).
  - Dayanak yoksa (yeni parçanın ilk penceresi) pencere factor'la.
  - İlk bayrak (sahibinin kararı, 2026-12-17): uçuşun başında taşınan ölçek Nested'in ham ölçeğidir, doğrulanmamıştır.
    ToF'un kabul edilen ölçümleri hatanın tamamını bütün dayanaklarda düzeltir; CONFIRM_SAMPLES ardışık ölçüm ToF'un
    adımı ya da yüksekliğin CONFIRM_SHARE'i içinde kalınca ölçek hazırdır (ready). O ana dek istasyon haritayı çizmez.
    ToF yoksa beklenmez."""

from __future__ import annotations

import dataclasses
from collections import deque

import numpy as np

from kasif.engine import Floats, Floats32, Result

FLAT_DEG = 15.0  # normali yukarıyla bundan küçük açı yapan yüzey yatay sayılır
BIN_M = 0.02  # yükseklik dağılımının dilimi
FLOOR_SHARE = 0.05  # zemin düzeyi, derinliği geçerli noktaların en az bu kadarını toplamalı
WIDE_M = 0.15  # zemin düzlemi önce bulunan düzeyin bu kadar çevresindeki noktalarla kurulur: eğim kayıkken uzaktaki
# zemin düzeyden ayrılır, dar bant onu keserdi
TIGHT_M = 0.03  # ... sonra düzleme bu kadar yakın noktalarla yeniden (eşyanın kenarı ve gürültü dışarıda)
MIN_BELOW_M = 0.2  # zemin kameradan en az bu kadar aşağıda aranır
LOWER_M, LOWER_SHARE = 0.15, 0.01  # bulunan düzlemin bu kadar altında noktaların bu payı görünüyorsa düzlem eşyadır:
# ilk gerçek uçuşta (351 anahtar kare) masalarda pay %6–18, gerçek zeminde %0,00 (145 ölçümün %98'i)
RAW_MIN = 0.75  # ToF'un yüksekliği / Nested'in ham yüksekliği bundan küçükse drone eşyanın üstünde: Nested uzaklığı en
# çok %17 uzun buldu (0,86; aşağı bakış), eşyanın üstünde oran 0,39–0,59'du (ilk gerçek uçuş). Üst sınır yok: dışarıda
# Nested 1,6–2,3 kat kısa buluyor (1 Kasım uçuşu), masayı zemin sanmakla (1,8–2,4) karışır
MIN_FLOOR_DEG = 20.0  # zemin noktası ufkun en az bu kadar altında görülmeli: D uçuşunda kamera 2,2 m'de ileri
# bakarken zemin 6 m'den ötede yatık görünüyordu, Nested onu kısa buldu, ölçek 1,42 çıktı (doğrusu ~1,08); aşağı bakışta
# (C) doğru
TOF_RANGE_M = 8.0  # ToF'un menzili (karar 0011)
TOF_OFFSET_M = 0.023  # kamera ToF algılayıcısından bu kadar yukarıda: C'de ToF tahtaya göre 2,3 cm az okudu (TAHTA)
TOF_STEP_M = 0.1  # DJI ToF'u bu adımla verir: gerçek uzaklık okumanın ±yarısı içinde (soru 7: kayıtlarda ölçülecek)
JUMP_M = 0.15  # ToF bunu aşan bir farkla öbür tanıkları tutmuyorsa altta eşya var (dikey denetimdeki CLIMB_M gibi)
SAMPLES = 61  # ölçek bu kadar son geçerli oranın ortancası: 15'te ortancanın kendisi oynayıp yolu büküyordu (EuRoC'ta
# V2_03'te %18), 61'de yarısı; bütün uçuşun ortancasıyla aynı sonuç, ama canlıda hâlâ uyum sağlar (OLCEK, "Ölçüm")
GAP_SAMPLES = 15  # barometre tanığının ortancası daha kısa: barometrenin kaymasını izlemeli
RESET_SAMPLES = 3  # ToF bu kadar ardışık ölçümde zeminden uzun okursa önceki "zemin" eşyaymış (tek bir hatalı uzun
# okuma zemini değiştiremesin)
READY_SAMPLES = 3  # bu kadar ölçüm toplanmadan zincirin ölçeği değişmez
FACTOR_STEP = 0.02  # zincire uygulanan ölçek anahtar kare başına en çok bu oranda değişir
VIEW_DEG = 20.0  # ölçek benzer bakıştan: bakışın ufka göre açısı bundan yakın ölçümler (Nested'in ölçeği bakışa bağlı)
NEW_VIEW_JUMP = 0.35  # yeni bakışın ilk ölçümleri öbür bakışların ölçeğinden bundan çok ayrılamaz (Nested'in bakışa
# bağlı farkı ~%30: C'de aşağı bakış 0,86, D'de ileri bakış 1,16; D'nin farklı yüzey ölçümleri %37–58 ayrıydı)
ANCHOR_GAIN = 0.5  # yükseklik çapası: ToF'la zincirin yüksekliği arasındaki farkın her karede düzeltilen payı
CARRY_STRIDE = 4  # taşımanın dayanağı derinliğin her 4. satırı ve sütunu (bellek: kare başına ~35 KB)
CARRY_RANGE_M = (0.2, 6.0)  # taşıma yalnız bu derinlikteki noktalarla (haritanınki; uzak derinlik pencereden pencereye
# oynuyor, simülasyonda pencerenin dışı derinliksiz)
CARRY_GAIN = 0.5  # ToF'un kabul edilen ölçümü taşınan ölçeğin hatasının bu kadarını düzeltir (ANCHOR_GAIN gibi: ToF'un
# 0,1 m'lik adımı titremeye dönüşmesin)
CARRY_STEP = 0.20  # ... bir ölçümde en çok bu oranda: yanlış bulunmuş bir zemin ölçeği birden kaydıramasın. %10'da
# bozuk bir pencereden sonra ölçek 9 karede, %20'de 4 karede 0,9'a döndü (simülasyon, 30°/s, 2026-12-15)
CONFIRM_SAMPLES = 3  # ilk bayrak: taşınan ölçek bu kadar ardışık kabul edilen ToF ölçümünde tutunca doğrulanır; o ana
# dek harita çizilmez (sahibinin kararı, 2026-12-17: "ilk bayrağın doğru olduğundan emin olmak için elimizden gelen her
# önlemi almalıyız")
CONFIRM_SHARE = 0.04  # ... tutmak: hata ToF'un adımı (±5 cm) ya da yüksekliğin bu payı içinde. Ölçek bir orandır: ±5 cm
# 1,2 m'de %4, 2,3 m'de %2. Yalnız adıma bakınca dışarıda (2,3 m) doğrulama 33 anahtar kare sürdü; oranla 10. Çizilen
# karelerin ölçek hatası iki ölçütte aynı (gerçek uçuşlar, 2026-12-18; OLCEK). 1,25 m'nin altında fark yok
FIRST_STEP = 0.5  # doğrulanmadan önce ToF'un ölçümü hatanın tamamını, en çok bu oranda düzeltir: harita henüz
# çizilmiyor, titreme zararsız. Nested'in ham ölçeği 31 Ekim'de %15 kısaydı, simülasyonda yukarı bakışta %34
ABSENT_SAMPLES = 10  # ToF bu kadar ardışık anahtar karede yoksa (menzil dışı, ToF'suz platform) doğrulama beklenmez:
# sistem ToF'suz da çalışır (AGENTS). Yerdeki 0 okuma "yok" sayılmaz


def floor_height(depth: Floats32, intrinsics: Floats, attitude: Floats, up: Floats) -> float | None:
    """Kameranın zemin düzlemine dik uzaklığı (derinliğin biriminde) ya da zemin yeterince görünmüyorsa None. depth:
    (h, w), optik eksen boyunca; intrinsics: 3 × 3, derinliğin boyunda; attitude: kameradan dünyaya dönme (gimbal;
    yalnız zemin noktalarını seçer); up: dünyada yukarı (birim vektör)."""
    h, w = depth.shape
    v, u = np.mgrid[0:h, 0:w]
    z = np.where(np.isfinite(depth), depth, 0.0).astype(np.float64)  # gök sonsuz
    points = np.stack(
        [(u - intrinsics[0, 2]) / intrinsics[0, 0] * z, (v - intrinsics[1, 2]) / intrinsics[1, 1] * z, z], axis=-1
    )
    valid = z > 0
    # Yüzeyin yönü komşu noktalardan: sağdaki ve alttaki komşuların farklarının dik vektörü, kameraya doğru çevrilmiş.
    across = points[1:-1, 2:] - points[1:-1, :-2]
    down = points[2:, 1:-1] - points[:-2, 1:-1]
    normals = -np.cross(across, down)
    lengths = np.linalg.norm(normals, axis=-1)
    inner = valid[1:-1, 1:-1] & valid[1:-1, 2:] & valid[1:-1, :-2] & valid[2:, 1:-1] & valid[:-2, 1:-1]
    world_up = attitude.T @ up  # dünyanın yukarısı kameranın ekseninde
    with np.errstate(invalid="ignore", divide="ignore"):
        flat = inner & (normals @ world_up > np.cos(np.radians(FLAT_DEG)) * lengths)
    floor = points[1:-1, 1:-1][flat]
    heights = floor @ world_up  # kameraya göre, yukarı artı
    across_m = np.linalg.norm(floor - heights[:, None] * world_up, axis=1)  # yatay uzaklık
    steep = np.degrees(np.arctan2(-heights, across_m)) >= MIN_FLOOR_DEG  # yatık bakılan zemine güvenilmez
    keep = (heights < -MIN_BELOW_M) & steep
    floor, heights = floor[keep], heights[keep]
    need = max(FLOOR_SHARE * int(valid.sum()), 3)  # düzlem en az üç noktayla
    if heights.size < need:
        return None
    edges = np.arange(heights.min(), -MIN_BELOW_M + 2 * BIN_M, BIN_M)
    counts = np.convolve(np.histogram(heights, edges)[0], np.ones(3))[1:-1]  # üç dilimlik kayan toplam; "same" iki
    # dilimlik dağılımı üçe uzatır
    above = np.flatnonzero(counts >= need)
    if above.size == 0:
        return None
    peak = int(above[0])
    while peak + 1 < counts.size and counts[peak + 1] >= counts[peak]:  # en alçak kalabalık düzeyin tepesine çık
        peak += 1
    level = (edges[peak] + edges[peak + 1]) / 2
    chosen = floor[np.abs(heights - level) <= WIDE_M]
    for _ in range(2):  # düzlemi uydur, ona yakın noktalarla yeniden: uzaklık artık gimbalin eğimine bağlı değil
        center, normal = _plane(chosen)
        chosen = floor[np.abs((floor - center) @ normal) <= TIGHT_M]
        if chosen.shape[0] < need:
            return None
    center, normal = _plane(chosen)
    if abs(normal @ world_up) < np.cos(np.radians(FLAT_DEG)):  # düzlem yatay değil: zemin değil
        return None
    distance = float(abs(center @ normal))  # kameranın (merkez) düzleme dik uzaklığı
    seen = points[::3, ::3][valid[::3, ::3]]  # her yönde yüzey (duvar, masa altı) sayılır; dokuzda biri yeter
    height = seen @ world_up
    across_m = np.linalg.norm(seen - height[:, None] * world_up, axis=1)
    lower = (height < -distance - LOWER_M) & (np.degrees(np.arctan2(-height, across_m)) >= MIN_FLOOR_DEG)
    return None if np.mean(lower) > LOWER_SHARE else distance  # daha aşağısı görünüyor: bu düzlem eşya


def _plane(points: Floats) -> tuple[Floats, Floats]:
    """Noktalara en küçük kareler düzlemi: üstündeki bir nokta (ağırlık merkezi) ve birim normali."""
    center = points.mean(axis=0)
    return center, np.linalg.svd(points - center, full_matrices=False)[2][2]


class Scale:
    """Ölçeğin canlı kestirimi: son geçerli (ToF, Nested) oranlarının ortancası. Nested'in ölçeği bakışa göre değişir
    (aşağı bakarken uzaklığı %17 fazla, ileri bakarken yolu %14 kısa buldu: C ve D uçuşları), bu yüzden ölçek benzer
    bakıştan alınır: her oran bakışın ufka göre açısıyla saklanır; o anki bakışa VIEW_DEG'den yakın olanların ortancası
    kestirimdir (value_at). Zincire uygulanan çarpan (factor) kestirime yavaş yavaş yaklaşır: benzer bakıştan en az
    READY_SAMPLES ölçüm yoksa 1'e döner (Nested'e güvenilir), varsa ona; anahtar kare başına en çok FACTOR_STEP kadar
    değişir. Benzetme: dümeni bir anda kırmak yerine yavaşça çevirmek. Ölçek birden sıçrarsa eski ölçekle yerleştirilmiş
    çapalar yeni ölçekli pencereyi tutmaz, zincir bölünür (EuRoC, 2026-12-08: dizilerin dördünde dördüncü anahtar karede
    yeni parça). carry: ölçeği çapalardan taşı (modülün açıklaması; apply ve keep)."""

    def __init__(self, samples: int = SAMPLES, carry: bool = False) -> None:
        self._ratios: deque[tuple[float | None, float]] = deque(maxlen=samples)  # (bakışın açısı °, oran)
        # ToF − barometre, zemindeki kabul edilmiş ölçümlerde: ortancası zeminin farkı; barometrenin kaymasını da izler
        self._gaps: deque[float] = deque(maxlen=GAP_SAMPLES)
        self._longer: list[float] = []  # zeminden birden uzun okunan ardışık farklar (önceki "zemin" eşya mıydı)
        self.grounded = False  # son kabul edilen ölçümde ToF zemini mi ölçtü: barometre "altta eşya" diyorsa ikisi aynı
        # eşyayı ölçmüştür; ölçek için geçerli, yükseklik çapası için değil
        self.resets = 0  # barometre tanığının zemini kaç kez yeni düzeye döndü (yükseklik çapası bunu izler)
        self.factor = 1.0  # zincire uygulanan çarpan (taşımada yalnız dayanağı olmayan pencereye)
        self.carry = carry
        self._depths: dict[int, Floats32] = {}  # kare → ölçeklenmiş, seyreltilmiş derinliği: taşımanın dayanağı
        # Taşımada ölçek ToF'la doğrulandı ya da ToF yok: harita çizilebilir (kasif.station). Taşımasız ölçek hep hazır.
        self.ready = not carry
        self._agreed = 0  # taşınan ölçeği tutan ardışık ToF ölçümü (doğrulanmadan önce)
        self._corrected = False  # taşınan ölçek ToF'la en az bir kez düzeltildi: zeminin tanığı olabilir
        self._anchored = False  # son pencerenin ölçeği çapalardan taşındı (dayanağı olmayan pencere tanık değil)
        self._absent = 0  # ToF'un olmadığı ardışık anahtar kare

    @property
    def value(self) -> float:
        """Bütün son geçerli oranların ortancası (bilgi için); ölçüm yoksa 1."""
        return float(np.median([ratio for _, ratio in self._ratios])) if self._ratios else 1.0

    @property
    def count(self) -> int:
        """Ortancadaki ölçüm sayısı (bütün bakışlar)."""
        return len(self._ratios)

    def value_at(self, pitch: float | None) -> float | None:
        """Bakışın ufka göre açısı pitch (°, aşağı eksi) olan pencerenin ölçeği: benzer bakıştan (VIEW_DEG) oranların
        ortancası; READY_SAMPLES'tan az ölçüm varsa None. pitch bilinmiyorsa (ya da ölçüm açısız alındıysa) bütün
        ölçümler benzer sayılır."""
        near = [r for p, r in self._ratios if pitch is None or p is None or abs(p - pitch) <= VIEW_DEG]
        return float(np.median(near)) if len(near) >= READY_SAMPLES else None

    def add(
        self,
        tof: float | None,
        altitude: float | None,
        floor: float | None,
        pitch: float | None = None,
        carried: float | None = None,
    ) -> bool:
        """Bir anahtar karenin ölçümü: ToF (m), barometrik yükseklik (m; bilinmiyorsa None), Nested'in zeminden bulduğu
        yükseklik (Nested'in kendi ölçeğinde), bakışın ufka göre açısı (°) ve aynı yükseklik taşınan ölçekte (carried;
        taşıma açıksa eşyanın tanığı). Güvenilirse ortancaya girer ve True döner. Her çağrıda uygulanan çarpan bu
        bakışın kestirimine (yoksa 1'e) bir adım yaklaşır. ToF ABSENT_SAMPLES karedir yoksa taşınan ölçek
        doğrulanmadan hazır sayılır (ToF'suz çalışma)."""
        self._absent = self._absent + 1 if tof is None or tof > TOF_RANGE_M else 0
        if self._absent >= ABSENT_SAMPLES:
            self.ready = True
        accepted = self._take(tof, altitude, floor, pitch, carried if self._corrected and self._anchored else None)
        target = self.value_at(pitch)
        goal = 1.0 if target is None else target
        self.factor = float(np.clip(goal, self.factor / (1 + FACTOR_STEP), self.factor * (1 + FACTOR_STEP)))
        return accepted

    def apply(self, result: Result) -> tuple[Result, float]:
        """Pencerenin ölçeği düzeltilmiş sonucu ve uygulanan çarpan: taşımada çapalardan (modülün açıklaması), taşıma
        kapalıysa ya da dayanak yoksa factor."""
        factor = self._carried(result) if self.carry else None
        self._anchored = factor is not None
        if factor is None:
            factor = self.factor
        return scaled(result, factor), factor

    def keep(self, result: Result, error: float | None = None) -> None:
        """Taşımada (yoksa bir şey yapmaz): şüphesiz yerleşen karenin (pencerenin sonuncusu) ölçeklenmiş derinliği
        dayanak olur; penceredeki dayanaksız kareler de (yeni parçanın ilk karesi) bu pencereden alır. error: ToF'un
        kabul edilen ölçümünde taşınan ölçeğin hatası (ToF'un yüksekliği / derinliğin yüksekliği); dayanak hatanın
        CARRY_GAIN'i kadar, en çok CARRY_STEP düzeltilir.
        İlk bayrak (ready değilken): düzeltme hatanın tamamı, en çok FIRST_STEP, ve bütün dayanaklara uygulanır (hepsi
        aynı doğrulanmamış ölçekte; harita henüz çizilmiyor). Taşınan ölçek CONFIRM_SAMPLES ardışık ölçümde ToF'un
        adımı (hata 1) ya da yüksekliğin CONFIRM_SHARE'i içinde kalınca ready olur."""
        if not self.carry:
            return
        for frame, depth in zip(result.ids[:-1], result.depth[:-1], strict=True):
            self._depths.setdefault(frame, _thin(depth))
        gain, step = (CARRY_GAIN, CARRY_STEP) if self.ready else (1.0, FIRST_STEP)
        fix = 1.0 if error is None else float(np.clip(error**gain, 1 / (1 + step), 1 + step))
        if not self.ready and fix != 1.0:
            for frame, known in self._depths.items():
                self._depths[frame] = known * np.float32(fix)
        self._depths[result.ids[-1]] = _thin(result.depth[-1]) * np.float32(fix)
        self._corrected = self._corrected or error is not None
        if error is not None and not self.ready:
            self._agreed = self._agreed + 1 if abs(1.0 / error - 1.0) <= CONFIRM_SHARE else 0
            self.ready = self._agreed >= CONFIRM_SAMPLES

    def _carried(self, result: Result) -> float | None:
        """Penceredeki dayanaklı karelerin dayanağının bu penceredeki derinliğine oranlarının ortancası; dayanak yoksa
        None."""
        low, high = CARRY_RANGE_M
        ratios = []
        for frame, depth in zip(result.ids, result.depth, strict=True):
            known = self._depths.get(frame)
            mine = _thin(depth)
            if known is None or known.shape != mine.shape:
                continue
            valid = np.isfinite(known) & (known > low) & (known < high) & np.isfinite(mine) & (mine > 0)
            ratios.append(known[valid] / mine[valid])
        joined = np.concatenate(ratios) if ratios else np.empty(0)
        return float(np.median(joined)) if joined.size else None

    def _take(
        self,
        tof: float | None,
        altitude: float | None,
        floor: float | None,
        pitch: float | None,
        carried: float | None,
    ) -> bool:
        if tof is None or not 0 < tof <= TOF_RANGE_M:
            return False
        if floor is None or floor <= 0:  # zemin görünmüyor: ölçüm yok, tanıkların hafızası da değişmez
            return False
        height = tof + TOF_OFFSET_M
        ratio = height / floor
        if ratio < RAW_MIN:
            return False
        gap = None if altitude is None else tof - altitude
        resets = self.resets
        barometer = None if gap is None else self._barometer(gap)
        near = self.value_at(pitch)
        seen = carried if carried is not None or near is None else floor * near
        nested = None if seen is None else abs(seen - height) <= JUMP_M
        if (barometer is False and nested is not True) or (nested is False and barometer is not True):
            return False  # altta eşya: ToF zemini değil eşyanın üstünü ölçüyor
        if self._other_views_disagree(pitch, ratio):
            return False
        self._ratios.append((pitch, ratio))
        self.grounded = barometer is not False
        if gap is not None and barometer is not None and self.resets == resets:
            self._gaps.append(gap)  # bekleyen uzun okuma _longer'da; sıfırlamanınki hafızaya orada girdi
        return True

    def _barometer(self, gap: float) -> bool | None:
        """Barometre tanığı: ToF'un barometreye göre farkı zeminin farkını tutuyor mu. Hafıza boşsa bu ilk ölçümdür ve
        zemin sayılır. Fark birden küçülürse (ToF kısa) altta eşya: False. Birden büyürse (ToF uzun) RESET_SAMPLES
        ölçüm boyunca tanık susar (None); sürerse önceki "zemin" eşyaymış: hafıza yeni düzeye döner (uzun
        okumalarla), True. Yalnız zemin görünen okumalar gelir (_take). Hafızaya kabul edilen ölçüm bir kez girer: ilk
        ölçüm ve olağan ölçüm _take'te, bekleyen uzun okuma yalnız _longer'da (ortancayı sıfırlamadan önce
        kaydırmasın)."""
        if not self._gaps:
            return True
        jump = gap - float(np.median(self._gaps))
        if jump <= JUMP_M:
            self._longer.clear()
            return jump >= -JUMP_M
        if self._longer and abs(gap - float(np.median(self._longer))) > JUMP_M:
            self._longer.clear()  # uzun okumalar birbirini tutmuyor: yeni bir düzey değil
        self._longer.append(gap)
        if len(self._longer) < RESET_SAMPLES:
            return None
        self._gaps.clear()
        self._gaps.extend(self._longer)
        self._longer.clear()
        self.resets += 1
        return True

    def _other_views_disagree(self, pitch: float | None, ratio: float) -> bool:
        """Bu bakışta henüz READY_SAMPLES ölçüm yoksa oran, öbür bakışların (VIEW_DEG'den uzak) ortancasından
        NEW_VIEW_JUMP'tan çok ayrılamaz. Eğik bakışta ToF drone'un tam altını, kamera çevreyi ölçer; zemin düz değilse
        (dışarıda basamak, eğim) ikisi farklı yüzeydir ve oran yanlış çıkar (D uçuşu, 2026-12-09). Öbür bakıştan ölçüm
        yoksa karşılaştırılmaz; aynı bakışın ölçümleri birbirini bugünkü tanıklarla düzeltir."""
        if pitch is None:
            return False
        similar = sum(1 for p, _ in self._ratios if p is None or abs(p - pitch) <= VIEW_DEG)
        others = [r for p, r in self._ratios if p is not None and abs(p - pitch) > VIEW_DEG]
        if similar >= READY_SAMPLES or not others:
            return False
        return abs(ratio / float(np.median(others)) - 1) > NEW_VIEW_JUMP


class Anchor:
    """Yükseklik çapası (karar 0011): zemin zincirde sabit bir düzeydir; drone zeminin üstündeyken (Scale ölçümü kabul
    ettiyse) kameranın yüksekliği ToF'tan gelir, dikey kayma birikmez. Benzetme: merdivende basamak sayarken arada bir
    kaçıncı katta olduğuna bakmak. Zeminin düzeyi her parçada ilk güvenilir ölçümle kurulur. Düzeltme farkın
    ANCHOR_GAIN kadarıdır: ToF'un 0,1 m'lik adımları yükseklikte titremeye dönüşmesin."""

    def __init__(self) -> None:
        self._floors: dict[int, float] = {}  # parça → zeminin düzeyi (parçanın koordinatında, yukarı ekseninde)

    def forget(self) -> None:
        """Zeminin düzeylerini unut: ölçek, önceki "zemin"in eşya olduğunu anladı (Scale.resets); düzey her parçada
        sonraki güvenilir ölçümle yeniden kurulur."""
        self._floors.clear()

    def correct(self, segment: int, height: float, measured: float) -> float:
        """height: kameranın zincirdeki yüksekliği (m); measured: ToF'un söylediği yükseklik (ToF + TOF_OFFSET_M).
        Sonuç: kameranın yüksekliğine eklenecek düzeltme (m)."""
        floor = self._floors.setdefault(segment, height - measured)
        return ANCHOR_GAIN * (floor + measured - height)


def tof_error(tof: float, floor: float) -> float:
    """Taşınan ölçeğin ToF'la ölçülen hatası: ToF'un yüksekliği (ToF + TOF_OFFSET_M) bölü karenin derinliğinden bulunan
    yükseklik (floor, metre). Derinliğin yüksekliği okumanın ±TOF_STEP_M/2'si içindeyse hata yok (1): adımın içindeki
    fark ölçülemez (yoksa ölçek her ölçümde yuvarlamanın payı kadar kayardı)."""
    height = tof + TOF_OFFSET_M
    return 1.0 if abs(floor - height) <= TOF_STEP_M / 2 else height / floor


def _thin(depth: Floats32) -> Floats32:
    """Derinliğin seyreltilmiş kopyası (taşımanın dayanağı; kopya: büyük dizi bellekte kalmasın)."""
    return np.ascontiguousarray(depth[::CARRY_STRIDE, ::CARRY_STRIDE])


def scaled(result: Result, factor: float) -> Result:
    """Pencerenin sonucu, ölçeği factor'la düzeltilmiş: derinlikler ve yer değişimleri çarpılır, yönler aynı."""
    poses = result.poses.copy()
    poses[:, :3, 3] *= factor
    depth = result.depth * np.float32(factor)
    return dataclasses.replace(result, depth=depth, poses=poses, scale=result.scale * factor)
