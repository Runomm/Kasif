"""Video ile telemetri arasındaki zaman farkı (docs/bilesenler/FARK.md).

Kare, aynı anın telemetrisinden daha geç damgalanır: görüntü daha uzun yoldan gelir (sıkıştırma, radyo, kumanda, USB).
Fark seanstan seansa değişiyor; gerçek uçuşlarda 95–190 ms. Kamera döndüğünde görüntü kayar ya da döner, telemetri
de dönüşü açı olarak söyler. İkisini en iyi örtüştüren kaydırma, aradaki farktır.

- Kaynak farkı uçarken öğrenir (LagEstimator): kamera her döndüğünde o dönüşün farkını bulur. Her kalkışta yeniden
  öğrenir; son ölçüm 60 s'den eskiyse söyler.
- Ölçüm aracı aynı hesabı kayıtların tamamında yapar (kasif.measure)."""

from __future__ import annotations

import logging
import math
from collections import deque
from dataclasses import dataclass

import av
import cv2
import numpy as np
import numpy.typing as npt

from kasif import protocol

log = logging.getLogger(__name__)

Floats = npt.NDArray[np.float64]
Gray = npt.NDArray[np.uint8]
Motion = tuple[float, float, float, float, float]  # önceki karenin anı, karenin anı, dx, dy, dönme

INITIAL_MS = (
    185.0  # ilk dönüş ölçülene kadarki fark: köprü 2.0.1'in (K1) masa testlerinde 180–188 ms, seanstan bağımsız
)
PLAUSIBLE_MS = (0.0, 400.0)  # bunun dışındaki fark yanlış ölçülmüştür: görüntü telemetriden önce gelemez
RECENT = 5  # tahmin, son 5 kabul edilen dönüşün medyanı: tek bir yanlış ölçüm tahmini kaydırmasın
STALE_MS = 60_000.0  # sahibinin kuralı (2026-11-27): uçarken fark en geç 60 s'de bir yeniden ölçülmeli
HISTORY_MS = 20_000.0  # uçarken tutulan geçmiş; bir dönüş penceresi bundan kısadır
MOTION_DEG_S = 5.0  # bundan hızlı dönüş tarama sayılır
MIN_SAMPLES = 3  # tarama en az 3 telemetri (0,3 s) sürmeli
MARGIN_MS = 1000.0  # pencere, taramanın iki yanında bu kadar genişler: başı ve sonu da görülsün
YAW_MIN_PITCH = -30.0  # kamera bundan yukarı bakarken gövde dönüşü görüntüyü kaydırır, aşağı bakarken döndürür
SMALL = (320, 180)  # kayma ve dönme bu boyuta küçültülmüş gri görüntüde ölçülür
MIN_RESPONSE = 0.1  # faz ilişkisinin bundan zayıf olduğu kare çifti (bulanık, başka sahne) kullanılmaz
CORNERS = 200  # dönme için izlenen en çok köşe noktası
MIN_POINTS = 10  # bundan az nokta izlenebilirse dönme ölçülmez
RANSAC_PX = 1.5  # bundan çok sapan nokta (kımıldayan nesne, yanlış eşleşme) dönme hesabına girmez
MIN_SHARE = 0.5  # izlenen noktaların en az yarısı aynı dönmeye uymalı: kayıtlarda en az %66, ilgisiz karelerde %4–8
MAX_STEP_DEG = 4.0  # iki kare arasında bundan büyük dönüş (gimbal sıfırlama) bulanık görüntü demek; kullanılmaz
MIN_PAIRS = 20  # pencerede en az bu kadar kare çifti olmalı
LAGS_MS = np.arange(-200.0, 505.0, 5.0)  # denenen farklar
STRONG_R = 0.8  # bundan zayıf ilişkili pencere kullanılmaz
# Her pencere türünde kare çiftinin hangi ölçüsü kullanılır ve telemetriyle ilişkisinin işareti:
# - pitch (gimbal taraması): dikey kayma; kamera yukarı dönünce sahne aşağı kayar;
# - yaw (kamera önüne bakarken gövde dönüşü): yatay kayma; sağa dönünce sahne sola kayar;
# - spin (kamera aşağı bakarken gövde dönüşü): dönme; sağa dönünce sahne ekranda saat yönünün tersine döner.
COLUMNS = {"pitch": 3, "yaw": 2, "spin": 4}
SIGNS = {"pitch": 1.0, "yaw": -1.0, "spin": -1.0}
HANN = cv2.createHanningWindow(SMALL, cv2.CV_32F)  # kenarlardaki süreksizlik sahte kayma gibi görünmesin


@dataclass(frozen=True)
class LagWindow:
    axis: str  # "pitch", "yaw" ya da "spin" (COLUMNS)
    t_ms: float  # taramanın başladığı an, köprü saati
    lag_ms: float  # bu pencerede görüntü ile telemetriyi en iyi örtüştüren fark
    r: float  # o farktaki ilişki (beklenen işaretle; 1 en iyisi)
    pairs: int  # ölçülen kare çifti

    @property
    def accepted(self) -> bool:
        """Güçlü (r ≥ 0,8) ve akla yatkın (0–400 ms) pencere; yalnız bunlar farkı belirler."""
        return self.r >= STRONG_R and PLAUSIBLE_MS[0] <= self.lag_ms <= PLAUSIBLE_MS[1]


def small_gray(image: av.VideoFrame) -> Gray:
    """Karenin küçültülmüş gri hâli; kayma ve dönme bunun üzerinde ölçülür."""
    gray = np.asarray(image.to_ndarray(format="gray"), dtype=np.uint8)
    return np.asarray(cv2.resize(gray, SMALL, interpolation=cv2.INTER_AREA), dtype=np.uint8)


def image_shift(previous: Gray, current: Gray) -> tuple[float, float] | None:
    """İki kare arasında görüntünün kayması (dx, dy), küçük görüntüde piksel; faz ilişkisiyle. İki kare frekans
    uzayında karşılaştırılır, kayma pikselin altında doğrulukla bulunur. Benzerlik zayıfsa None."""
    (dx, dy), response = cv2.phaseCorrelate(previous.astype(np.float32), current.astype(np.float32), HANN)
    return (dx, dy) if response >= MIN_RESPONSE else None


def image_rotation(previous: Gray, current: Gray) -> float | None:
    """İki kare arasında görüntünün dönmesi, derece (artı: ekranda saat yönünde). Köşe noktaları sonraki karede bulunur
    (Lucas–Kanade) ve ikisine dönme, kayma ve ölçek uydurulur; uymayan noktalar (kımıldayan şey, yanlış eşleşme)
    atılır. İzlenebilen nokta az ya da noktaların yarısından azı uyuyorsa (kareler birbirine benzemiyor) None."""
    points = cv2.goodFeaturesToTrack(previous, CORNERS, 0.01, 6)
    if points is None or len(points) < MIN_POINTS:
        return None
    moved, found, _ = cv2.calcOpticalFlowPyrLK(previous, current, points, None)
    tracked = found.ravel() == 1
    if tracked.sum() < MIN_POINTS:
        return None
    fit, inliers = cv2.estimateAffinePartial2D(
        points[tracked], moved[tracked], method=cv2.RANSAC, ransacReprojThreshold=RANSAC_PX
    )
    if fit is None or int(inliers.sum()) < max(MIN_POINTS, MIN_SHARE * int(tracked.sum())):
        return None
    return math.degrees(math.atan2(fit[1, 0], fit[0, 0]))


def frame_motion(previous: Gray, current: Gray) -> tuple[float, float, float] | None:
    """İki kare arasında görüntünün kayması (dx, dy) ve dönmesi (derece). Ölçülemeyen değer NaN; hiçbiri ölçülemezse
    None."""
    shift, rotation = image_shift(previous, current), image_rotation(previous, current)
    if shift is None and rotation is None:
        return None
    dx, dy = shift if shift is not None else (math.nan, math.nan)
    return dx, dy, math.nan if rotation is None else rotation


def spin_angle(pitch: Floats, yaw: Floats) -> Floats:
    """Gövde dönüşünün görüntüyü döndüren payı, derece, birikimli: her adımda yaw değişimi × sin(aşağı bakış). Kamera
    tam aşağı bakarken dönüşün hepsi görüntüyü döndürür, önüne bakarken hiçbiri."""
    steps = np.diff(yaw) * np.sin(np.radians(-(pitch[1:] + pitch[:-1]) / 2.0))
    return np.concatenate([np.zeros(min(len(yaw), 1)), np.cumsum(steps)])


def motion_windows(t: Floats, angles: dict[str, Floats]) -> list[tuple[str, float, float]]:
    """Taramalar ve dönüşler: açının saniyede 5°'den hızlı değiştiği, en az 0,3 s süren bölümler. (eksen, başlangıç,
    bitiş) ms; pencere iki yanda 1 s genişletilmiş. Gövde dönüşü kamera önüne bakarken "yaw", aşağı bakarken "spin"."""
    if len(t) < MIN_SAMPLES:
        return []
    seconds = t / 1000.0
    sweeping = np.abs(np.gradient(angles["pitch"], seconds)) > MOTION_DEG_S
    turning = np.abs(np.gradient(angles["yaw"], seconds)) > MOTION_DEG_S
    forward = angles["pitch"] > YAW_MIN_PITCH
    found = []
    for axis, moving in (("pitch", sweeping), ("yaw", turning & forward), ("spin", turning & ~forward)):
        for start, stop in _runs(moving):
            if stop - start >= MIN_SAMPLES:
                found.append((axis, float(t[start]) - MARGIN_MS, float(t[stop - 1]) + MARGIN_MS))
    return found


def _runs(mask: npt.NDArray[np.bool_]) -> list[tuple[int, int]]:
    """mask'taki art arda True bölümleri, [başlangıç, bitiş)."""
    edges = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(edges == 1).tolist(), np.flatnonzero(edges == -1).tolist(), strict=True))


def in_flight(t: Floats, flying: npt.NDArray[np.bool_], start: float, stop: float) -> bool:
    """Pencere boyunca drone havada mıydı? Yerdeyken (ör. elde taşınırken) görüntünün kayması gimbal açısına bağlı
    değil: kayıtlarda yerdeki pencereler 15–210 ms arasında dağınık çıktı, uçarkenkiler her seansta tutarlı."""
    inside = (t >= start) & (t <= stop)
    return bool(inside.any() and flying[inside].all())


def angle_change(rows: Floats, lag: float, t: Floats, angle: Floats) -> Floats:
    """Her kare çiftinde açının değişimi; telemetri lag kadar kaydırılmış (karelerin anı − lag). rows: frame_motion
    satırları; ilk iki sütun önceki karenin ve karenin anı."""
    return np.interp(rows[:, 1] - lag, t, angle) - np.interp(rows[:, 0] - lag, t, angle)


def window_lag(rows: Floats, measured: Floats, t: Floats, angle: Floats, sign: float) -> tuple[float, float] | None:
    """Bir pencerenin farkı: telemetri lag kadar kaydırılınca, iki kare arasındaki açı değişimi ile görüntüde ölçülen
    hareket en çok örtüşür. Örtüşme, ilişki katsayısıyla (r) ölçülür. Çözüm (fark, r) ya da veri yetmezse None."""
    best = None
    for lag in LAGS_MS:
        change = angle_change(rows, float(lag), t, angle)
        use = np.abs(change) < MAX_STEP_DEG
        if use.sum() < MIN_PAIRS or np.ptp(change[use]) == 0 or np.ptp(measured[use]) == 0:
            continue
        r = sign * float(np.corrcoef(measured[use], change[use])[0, 1])
        if best is None or r > best[1]:
            best = (float(lag), r)
    return best


def measure_window(rows: Floats, axis: str, start: float, t: Floats, angles: dict[str, Floats]) -> LagWindow | None:
    """Bir pencerenin ölçümü: rows o penceredeki kare çiftleri; o eksenin ölçüsü olmayan çiftler atlanır. Kare çifti az
    ya da ilişki hesaplanamazsa None."""
    usable = rows[np.isfinite(rows[:, COLUMNS[axis]])]
    if len(usable) < MIN_PAIRS:
        return None
    found = window_lag(usable, usable[:, COLUMNS[axis]], t, angles[axis], SIGNS[axis])
    return None if found is None else LagWindow(axis, start + MARGIN_MS, found[0], found[1], len(usable))


class LagEstimator:
    """Uçarken farkı öğrenir. Kaynak ona her telemetriyi ve her kareyi verir.
    - Her karede bir öncekine göre görüntünün kayması ve dönmesi ölçülür (~2,5 ms).
    - Telemetride bir dönüş bitince o dönüşün farkı bulunur.
    - Pencere kabul edilirse (güçlü ve akla yatkın) son 5 kabul edilen pencerenin medyanı yeni fark olur.
    Yalnız drone uçarken öğrenir (in_flight). Her kalkışta eski ölçümler bırakılır: fark o uçuş için yeniden öğrenilir;
    o zamana kadar son bilinen değer kullanılır, ilk uçuşta başlangıç değeri. learn=False: fark sabit."""

    def __init__(self, initial_ms: float = INITIAL_MS, learn: bool = True) -> None:
        self.lag_ms = initial_ms
        self.windows: list[LagWindow] = []  # ölçülen bütün pencereler
        self.flying = False  # son telemetriye göre drone havada mı
        self.measured_ms: float | None = None  # bu uçuştaki son kabul edilen ölçümün anı (köprü saati)
        self._learn = learn
        self._now = -math.inf  # son telemetri mesajının anı
        self._arrived: float | None = None  # son gimbal değerinin köprüye vardığı an (K1)
        self._recent: deque[float] = deque(maxlen=RECENT)
        self._telemetry: deque[tuple[float, float, float, bool]] = deque()  # an, gimbal pitch, açılmış yaw, havada mı
        self._rows: deque[Motion] = deque()
        self._previous: tuple[float, Gray] | None = None
        self._done = dict.fromkeys(COLUMNS, -math.inf)  # eksen başına: bu ana kadar biten pencereler işlendi

    @property
    def age_ms(self) -> float | None:
        """Son ölçümün yaşı; son kalkıştan beri ölçülmediyse None."""
        return None if self.measured_ms is None else self._now - self.measured_ms

    @property
    def stale(self) -> bool:
        """Drone uçuyor ve fark bu uçuşta hiç ölçülmedi ya da son ölçüm 60 s'den eski: bir dönüş gerekli."""
        age = self.age_ms
        return self.flying and (age is None or age > STALE_MS)

    def frame(self, t: float, image: av.VideoFrame | None) -> None:
        """Bir kare (t: köprü zamanı). Görüntüsü yoksa (kullanılamayan kare) hareket onun üzerinden ölçülmez."""
        if not self._learn:
            return
        if image is None:
            self._previous = None
            return
        current = small_gray(image)
        if self._previous is not None and (motion := frame_motion(self._previous[1], current)) is not None:
            self._rows.append((self._previous[0], t, *motion))
        self._previous = (t, current)
        while self._rows and self._rows[0][1] < t - HISTORY_MS:
            self._rows.popleft()

    def telemetry(self, sample: protocol.Telemetry) -> None:
        if not self._learn or sample.gimbal is None or sample.t <= self._now:
            return  # aynı ya da geri giden damga türevi bozar
        flying = sample.flying is True
        if flying and not self.flying:  # kalkış: fark bu uçuş için yeniden ölçülür (sahibinin kararı, 2026-11-27)
            self._recent.clear()
            self.measured_ms = None
        self.flying, self._now = flying, sample.t
        moment = protocol.placed(sample.gimbal_t, sample.t, self._arrived)  # açının yeri: kaynaktakiyle aynı kural
        self._arrived = sample.gimbal_t
        if moment < sample.t - HISTORY_MS:
            # Geçmişten eski açı geçmişe girmez; girseydi aşağıdaki budama geçmişi boşaltır ve çökerdi. Bağlanınca ilk
            # telemetride olur: gimbal uzun süredir kımıldamıyorsa değerin anı eskidir (2026-12-03, masadaki drone).
            return
        _, pitch, yaw = sample.gimbal
        if self._telemetry:
            last_t, _, last_yaw, _ = self._telemetry[-1]
            if moment <= last_t:
                return
            yaw = last_yaw + (yaw - last_yaw + 180.0) % 360.0 - 180.0  # kuzeyden geçerken atlamasın: 179 → 181
        self._telemetry.append((moment, pitch, yaw, flying))
        while self._telemetry[0][0] < sample.t - HISTORY_MS:
            self._telemetry.popleft()
        self._finish_windows(sample.t)

    def _finish_windows(self, now: float) -> None:
        """Biten dönüşlerin farkını bulur. Pencere, bitişinden 500 ms sonra işlenir: denenen en büyük fark kadar
        telemetri ve o ana kadarki kareler gelmiş olur. Drone yerdeyken geçen pencere ölçülmez."""
        table = np.array(self._telemetry, dtype=float)
        t, pitch, yaw, flying = table[:, 0], table[:, 1], table[:, 2], table[:, 3] == 1.0
        angles = {"pitch": pitch, "yaw": yaw, "spin": spin_angle(pitch, yaw)}
        for axis, start, stop in motion_windows(t, angles):
            if stop <= self._done[axis] or stop + LAGS_MS[-1] > now:
                continue
            self._done[axis] = stop
            if not in_flight(t, flying, start, stop):
                continue
            rows = np.array([row for row in self._rows if start <= row[0] and row[1] <= stop], dtype=float)
            window = measure_window(rows.reshape(-1, 5), axis, start, t, angles)
            if window is not None:
                self.add(window)
                if window.accepted:
                    self.measured_ms = now

    def add(self, window: LagWindow) -> None:
        """Bir pencerenin ölçümü. Kabul edilirse son 5 kabul edilen pencerenin medyanı yeni fark olur."""
        self.windows.append(window)
        if not window.accepted:
            return
        self._recent.append(window.lag_ms)
        self.lag_ms = float(np.median(self._recent))
        log.info("video–telemetri farkı %.0f ms (son %d dönüşten)", self.lag_ms, len(self._recent))
