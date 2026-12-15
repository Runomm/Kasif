"""ToF'la ölçek düzeltmesi (karar 0011, "ToF'un yeri"; docs/bilesenler/OLCEK.md).

Nested derinliği metreyle verir, ama ölçeği sahneye göre şaşabilir (EuRoC'ta yol gerçeğinden %10–25 kısa). ToF ise
drone'un tam altındaki ilk yüzeye uzaklığı doğrudan ölçer. Benzetme: Nested'in cetveli biraz esnek; ToF tek bir noktada
doğru ölçen ikinci bir cetvel. İkisi aynı şeyi (kameranın zemine yüksekliğini) ölçünce oranları esnemeyi verir.

- Nested'in yüksekliği (floor_height): karenin derinliğinden noktalar çıkarılır, gimbalin yönüyle dünyaya döndürülür
  (kamera merkezde kalır). Yukarı bakan ve ufkun en az MIN_FLOOR_DEG altında görülen yüzeyler arasında en alçak
  kalabalık düzey zemindir; kameranın yüksekliği o düzeye uzaklıktır. Zemin yeterince görünmüyorsa ölçüm yok.
- ToF'un yüksekliği: ToF + TOF_OFFSET_M (algılayıcı kameradan biraz aşağıda).
- Oran (Scale.add) yalnız güvenilir anda alınır: ToF geçerli ve menzil içinde; altta eşya yok. Eşyayı iki tanık söyler:
  ToF'un barometreye göre farkı zemindeki değerinden sıçradıysa, ya da Nested'in zemini (o anki ölçekle) ToF'u
  tutmuyorsa. İkisinden biri ToF'u doğruluyorsa ölçüm alınır.
- Barometre tanığının zemini (sahibinin kararı, 2026-12-14): ilk ölçüm zemindir; hafızaya yalnız kabul edilen ölçümler
  girer. Eşya hep zeminin üstündedir: ToF birden kısalırsa altta eşya var (hafıza değişmez). Birden uzarsa ve
  RESET_SAMPLES ölçüm sürerse önceki "zemin" eşyaymış: hafıza yeni düzeye döner (resets artar; zincir yükseklik
  çapasının zeminini yeniden kurar). Önceden reddedilen ölçümler de hafızaya giriyordu: drone eşyanın üstünde uzun
  bekleyince (360 tarama) eşya zemin sanılıyordu (simülasyon, 2026-12-14).
- Ölçek, benzer bakıştan alınmış son geçerli oranların ortancasıdır: tek bir yanlış ölçüm ölçeği kaydıramaz. Zincir her
  pencerenin derinliğini ve yer değişimlerini, ona yavaşça yaklaşan bir çarpanla çarpar (kasif.chain).
- Ölçeği çapalardan taşımak (carry; sahibinin kararı, 2026-12-15: şimdilik yalnız simülasyonda açık): Nested'in ölçeği
  pencereden pencereye değişir; simülasyonda yukarı bakışta %34 kısa (gerçek görüntüde bu boyda değil; DURUM, soru 11).
  Taşımada pencerenin çarpanı, penceredeki çapaların bu penceredeki derinliğinin kendi pencerelerinde ölçeklenmiş
  derinliklerine oranından gelir: aynı kare iki kez ölçülmüş, oran iki pencerenin ölçek farkıdır. Benzetme: bayrak
  yarışı; ölçek elden ele geçer. ToF zemini gördükçe taşınan ölçeğin hatasını ölçer; son ölçümlerin ortancası her yeni
  karenin dayanağını en çok FACTOR_STEP kadar düzeltir. Dayanak yoksa (yeni parçanın ilk penceresi) çarpan factor."""

from __future__ import annotations

import dataclasses
from collections import deque

import numpy as np

from kasif.engine import Floats, Floats32, Result

FLAT_DEG = 15.0  # normali yukarıyla bundan küçük açı yapan yüzey yatay sayılır
BIN_M = 0.02  # yükseklik dağılımının dilimi
FLOOR_SHARE = 0.05  # zemin düzeyi, derinliği geçerli noktaların en az bu kadarını toplamalı
FLOOR_BAND_M = 0.05  # zeminin yüksekliği, bulunan düzeyin bu kadar çevresindeki noktaların ortancası
MIN_BELOW_M = 0.2  # zemin kameradan en az bu kadar aşağıda aranır
MIN_FLOOR_DEG = 20.0  # zemin noktası ufkun en az bu kadar altında görülmeli: D uçuşunda kamera 2,2 m'de ileri
# bakarken zemin 6 m'den ötede yatık görünüyordu, Nested onu kısa buldu, ölçek 1,42 çıktı (doğrusu ~1,08); aşağı bakışta
# (C) doğru
TOF_RANGE_M = 8.0  # ToF'un menzili (karar 0011)
TOF_OFFSET_M = 0.023  # kamera ToF algılayıcısından bu kadar yukarıda: C'de ToF tahtaya göre 2,3 cm az okudu (TAHTA)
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


def floor_height(depth: Floats32, intrinsics: Floats, attitude: Floats, up: Floats) -> float | None:
    """Kameranın zemine yüksekliği (derinliğin biriminde) ya da zemin yeterince görünmüyorsa None. depth: (h, w),
    optik eksen boyunca; intrinsics: 3 × 3, derinliğin boyunda; attitude: kameradan dünyaya dönme (gimbal); up:
    dünyada yukarı (birim vektör)."""
    h, w = depth.shape
    v, u = np.mgrid[0:h, 0:w]
    z = depth.astype(np.float64)
    points = np.stack(
        [(u - intrinsics[0, 2]) / intrinsics[0, 0] * z, (v - intrinsics[1, 2]) / intrinsics[1, 1] * z, z], axis=-1
    )
    valid = np.isfinite(z) & (z > 0)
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
    heights = heights[(heights < -MIN_BELOW_M) & steep]
    need = FLOOR_SHARE * int(valid.sum())
    if heights.size < max(need, 1):
        return None
    edges = np.arange(heights.min(), -MIN_BELOW_M + 2 * BIN_M, BIN_M)
    counts = np.convolve(np.histogram(heights, edges)[0], np.ones(3), "same")  # üç dilimlik kayan toplam
    above = np.flatnonzero(counts >= need)
    if above.size == 0:
        return None
    peak = int(above[0])
    while peak + 1 < counts.size and counts[peak + 1] >= counts[peak]:  # en alçak kalabalık düzeyin tepesine çık
        peak += 1
    level = (edges[peak] + edges[peak + 1]) / 2
    band = heights[np.abs(heights - level) <= FLOOR_BAND_M]
    return float(-np.median(band))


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
        self.resets = 0  # barometre tanığının zemini kaç kez yeni düzeye döndü (yükseklik çapası bunu izler)
        self.factor = 1.0  # zincire uygulanan çarpan (taşımada yalnız dayanağı olmayan pencereye)
        self.carry = carry
        self._depths: dict[int, Floats32] = {}  # kare → ölçeklenmiş, seyreltilmiş derinliği: taşımanın dayanağı
        # taşınan ölçeğin ToF'la ölçülen hataları (ToF'un yüksekliği / derinliğin yüksekliği); düzeltmeler düşülmüş
        self._errors: deque[float] = deque(maxlen=GAP_SAMPLES)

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

    def add(self, tof: float | None, altitude: float | None, floor: float | None, pitch: float | None = None) -> bool:
        """Bir anahtar karenin ölçümü: ToF (m), barometrik yükseklik (m; bilinmiyorsa None), Nested'in zeminden bulduğu
        yükseklik (Nested'in kendi ölçeğinde) ve bakışın ufka göre açısı (°). Güvenilirse ortancaya girer ve True
        döner. Her çağrıda uygulanan çarpan bu bakışın kestirimine (yoksa 1'e) bir adım yaklaşır."""
        accepted = self._take(tof, altitude, floor, pitch)
        target = self.value_at(pitch)
        goal = 1.0 if target is None else target
        self.factor = float(np.clip(goal, self.factor / (1 + FACTOR_STEP), self.factor * (1 + FACTOR_STEP)))
        return accepted

    def apply(self, result: Result) -> tuple[Result, float]:
        """Pencerenin ölçeği düzeltilmiş sonucu ve uygulanan çarpan. Taşımada çarpan, penceredeki dayanağı olan
        karelerin dayanak derinliğinin bu penceredeki derinliğine oranlarının ortancası; dayanak yoksa (ya da taşıma
        kapalıysa) factor. Dayanaksız pencerede taşıma yeniden başlar: eski hatalar o ölçeğe ait."""
        factor = self._carried(result) if self.carry else None
        if factor is None:
            factor = self.factor
            self._errors.clear()
        return scaled(result, factor), factor

    def keep(self, result: Result, error: float | None = None) -> None:
        """Taşımada (yoksa bir şey yapmaz): şüphesiz yerleşen karenin (pencerenin sonuncusu) ölçeklenmiş derinliği
        dayanak olur; penceredeki dayanaksız kareler de (yeni parçanın ilk karesi) bu pencereden alır. error: ToF'un
        kabul edilmiş ölçümünde taşınan ölçeğin hatası (ToF'un yüksekliği / derinliğin yüksekliği). READY_SAMPLES
        ölçümden sonra hataların ortancası yeni karenin dayanağını en çok FACTOR_STEP kadar düzeltir; düzeltme
        hafızadaki hatalardan da düşülür (aynı hata iki kez düzeltilmesin). Benzetme: geri kalan saati her gün en
        çok bir dakika ileri almak ve aldığını defterdeki ölçümlerden düşmek."""
        if not self.carry:
            return
        if error is not None:
            self._errors.append(error)
        nudge = 1.0
        if len(self._errors) >= READY_SAMPLES:
            nudge = float(np.clip(np.median(self._errors), 1 / (1 + FACTOR_STEP), 1 + FACTOR_STEP))
            self._errors = deque((e / nudge for e in self._errors), maxlen=GAP_SAMPLES)
        for frame, depth in zip(result.ids[:-1], result.depth[:-1], strict=True):
            self._depths.setdefault(frame, _thin(depth))
        self._depths[result.ids[-1]] = _thin(result.depth[-1]) * np.float32(nudge)

    def _carried(self, result: Result) -> float | None:
        ratios = []
        for frame, depth in zip(result.ids, result.depth, strict=True):
            known = self._depths.get(frame)
            mine = _thin(depth)
            if known is None or known.shape != mine.shape:
                continue
            valid = np.isfinite(known) & np.isfinite(mine) & (known > 0) & (mine > 0)
            ratios.append(known[valid] / mine[valid])
        joined = np.concatenate(ratios) if ratios else np.empty(0)
        return float(np.median(joined)) if joined.size else None

    def _take(self, tof: float | None, altitude: float | None, floor: float | None, pitch: float | None) -> bool:
        if tof is None or not 0 < tof <= TOF_RANGE_M:
            return False
        height = tof + TOF_OFFSET_M
        gap = None if altitude is None else tof - altitude
        barometer = None if gap is None else self._barometer(gap)
        if floor is None or floor <= 0:
            return False
        near = self.value_at(pitch)
        nested = None if near is None else abs(floor * near - height) <= JUMP_M
        if (barometer is False and nested is not True) or (nested is False and barometer is not True):
            return False  # altta eşya: ToF zemini değil eşyanın üstünü ölçüyor
        ratio = height / floor
        if self._other_views_disagree(pitch, ratio):
            return False
        self._ratios.append((pitch, ratio))
        if gap is not None:
            self._gaps.append(gap)
        return True

    def _barometer(self, gap: float) -> bool | None:
        """Barometre tanığı: ToF'un barometreye göre farkı zeminin farkını tutuyor mu. Hafıza boşsa bu ilk ölçümdür ve
        zemin sayılır. Fark birden küçülürse (ToF kısa) altta eşya: False. Birden büyürse (ToF uzun) RESET_SAMPLES
        ölçüm boyunca tanık susar (None); sürerse önceki "zemin" eşyaymış: hafıza yeni düzeye döner, True."""
        if not self._gaps:
            self._gaps.append(gap)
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


def _thin(depth: Floats32) -> Floats32:
    """Derinliğin seyreltilmiş kopyası (taşımanın dayanağı; kopya: büyük dizi bellekte kalmasın)."""
    return np.ascontiguousarray(depth[::CARRY_STRIDE, ::CARRY_STRIDE])


def scaled(result: Result, factor: float) -> Result:
    """Pencerenin sonucu, ölçeği factor'la düzeltilmiş: derinlikler ve yer değişimleri çarpılır, yönler aynı."""
    poses = result.poses.copy()
    poses[:, :3, 3] *= factor
    depth = result.depth * np.float32(factor)
    return dataclasses.replace(result, depth=depth, poses=poses, scale=result.scale * factor)
