"""Kare seçici (docs/bilesenler/SECICI.md; karar 0011).

Kaynak saniyede 30 kare verir; Nested'e saniyede ~1 anahtar kare gider. Seçici hangisinin gideceğine karar verir.
Benzetme: fotoğrafçı. Yeni bir manzara görünce deklanşöre basar, ama elleri titrerken değil; titreme geçince en net pozu
alır. Titreme çok uzun sürerse yine de bir poz alır ve "bulanık olabilir" diye not düşer.

- Vakit: kamera son anahtar kareden beri 15° başka yere bakıyor ya da drone yatayda 0,4 m, dikeyde 0,3 m yer
  değiştirdi.
- İyi kare: çekildiği anın ±0,15 s çevresinde bakış 30°/s'den yavaş dönüyordu, açıları biliniyor ve karanlık değil.
  Netliği düşükse fiziksel nedeni aranır (0,5 m'den yakın sahne ya da yakında hızlı gidiş); neden yoksa (düz duvar)
  iyidir.
- Seçim: vakit geldikten sonraki ilk iyi kareden başlayıp 0,4 s içinde gelen iyi karelerin en neti. Dönüşte reddedilen
  karenin yerine böylece dönüş bitince gelen ilk iyi kare geçer.
- Asla susmama: vakit geldikten 2 s sonra hâlâ iyi kare yoksa eldekilerin en iyisi "zayıf" anahtar kare olur. Karanlık
  kare bunun dışında: içinde bilgi yok, Nested'e gitse bozuk poz döner (ETH3D'de yer hatası 140 cm). Karanlıkta seçici
  susar; nedeni sayaçta ("karanlık").

İki kip (sahibinin kararı, 2026-12-07; Limits). Seçicinin amacı kalitesiz alanı haritada boş bırakmak değil, onu sezip
yeniden çektirmek: kalitesiz karenin yerine boşluk bırakmak, kalitesiz kareyi kullanmaktan daha kötü sonuç verebiliyor
(veri testi: hızlı dönüşte çekilen kareler atılınca yol parçalanıp aynı ya da daha kötü çıktı).
- Canlı (LIVE): titiz. Kalitesiz kare reddedilir ve o bakış yeniden çekilir; canlıda yanlış bir yer kazaya götürebilir.
- Kayıttan (REPLAY): gevşek. Risk yok, drone çoktan yerde: daha çok kare işlenir, yolda boşluk kalmaz. Sonuç insan
  gözüyle denetlenir (ör. odanın ortasında duvar belirdi mi); sorun yoksa sınırlar daha da gevşetilir."""

from __future__ import annotations

import math
from collections import Counter, deque
from dataclasses import dataclass

import cv2
import numpy as np
import numpy.typing as npt

from kasif.engine import Floats
from kasif.evaluation import camera_rotation
from kasif.source import Frame

TURN_DPS = 30.0  # bundan hızlı dönerken çekilen kare reddedilir
TURN_SPAN_MS = 150.0  # karenin dönüş hızı: ±0,15 s çevresindeki en yüksek değer
STEP_DEG = 15.0  # bakış son anahtar kareden bu kadar dönünce vakit gelir
MOVE_M = 0.4  # yatayda bu kadar yer değiştirince
CLIMB_M = 0.3  # dikeyde bu kadar
SETTLE_MS = 400.0  # ilk iyi kareden sonra en netini seçmek için beklenen süre
DRIFT_DEG = 5.0  # beklerken bakış ilk iyi kareden bundan uzağa giderse beklenmez (adım büyümesin; sıçrama kuralı)
SILENCE_MS = 2000.0  # vakit geldikten sonra bu kadar iyi kare gelmezse zayıf kare alınır
NEAR_M = 0.5  # sahne bundan yakınsa düşük netliğin fiziksel nedeni var
SHARP_RATIO = 0.5  # netlik, son iyi anahtar karelerin ortancasının yarısının altındaysa "düşük" (veriyle ayarlanacak)
SHARP_MEMORY = 5  # ortanca için son kaç iyi anahtar kare; 3'ten azsa netliğe bakılmaz
SHARP_WIDTH = 320  # netlik bu genişliğe küçültülmüş gri görüntüde ölçülür
DOWN_DEG = -60.0  # kamera bundan dik aşağı bakıyorsa sahnenin uzaklığı ToF'tan bulunur
DARK_MEAN = 25.0  # küçültülmüş gri görüntünün ortalaması (0–255) bundan düşükse kare karanlık. Ölçüm (2026-12-06;
# VERI_TESTI, "Karanlık ve az ışık: sonuç"): Nested gerçek ve taklit karanlık karelerde 10'un altında çöküyor, 10–15'te
# hafif bozuluyor, 15'ten yukarı sağlam. Sahibinin istediği pay: 25. Kendi uçuşlarımızda hiçbir kare 30'un altında yok.
RELIABLE = frozenset({"GPS", "MVO", "RTK"})  # DJI'ın konum kaynağı güvenilir: hızı ve konum tutması gerçek
STICK_DEAD = 0.05  # çubuk bundan az itilmişse ortada sayılır (DJI'ın ölü bölgesi)
REPLAY_DARK_MEAN = 15.0  # kayıttan işlerken karanlık sınırı: aynı ölçüme göre Nested 15'ten yukarı sağlam (pay yok)

Gray = npt.NDArray[np.uint8]


@dataclass(frozen=True)
class Limits:
    """Kare seçicinin sınırları; LIVE ve REPLAY (yukarıda, "İki kip")."""

    turn_dps: float = TURN_DPS  # bundan hızlı dönerken çekilen kare reddedilir
    dark_mean: float = DARK_MEAN  # parlaklık bundan düşükse kare karanlık
    sharpness: bool = True  # netlik düşükse fiziksel neden aranır (yakın, yakında hızlı)


LIVE = Limits()
REPLAY = Limits(turn_dps=math.inf, dark_mean=REPLAY_DARK_MEAN, sharpness=False)


@dataclass(frozen=True)
class Keyframe:
    """Seçilen anahtar kare."""

    frame: Frame
    view: Floats  # bakış yönü, birim vektör, kuzey-doğu-aşağı
    turn_dps: float  # çekildiği anın ±0,15 s çevresindeki en hızlı dönüş, °/s
    sharpness: float  # netlik (Laplace varyansı)
    weak: bool  # iyi kare gelmedi, eldekilerin en iyisi alındı: bağlantı karesi olamaz (karar 0011)
    step_deg: float  # önceki anahtar kareye bakış açısı; ilkinde 0 (bakış sıçraması)
    reason: str  # vakti getiren: "ilk", "bakış", "yatay", "dikey"
    moved: Floats  # m, KDA: başlangıçtan beri kaba yer değişimi; yatayı hızın tümlevi, dikeyi barometreden (yoksa 0)
    steady_since: float = math.inf  # DJI'ın konum kaynağı ne zamandan beri güvenilir (köprü saati, ms); değilse sonsuz
    held_since: float = math.inf  # ... ne zamandan beri konum tutuyor: güvenilir ve sağ çubuk (yatay) ortada
    tilt_dps: float = 0.0  # çekildiği anın ±0,15 s çevresinde gimbalin en hızlı eğilmesi (aşağı-yukarı), °/s


@dataclass
class _Entry:
    frame: Frame
    view: Floats | None  # bakış yönü; gimbal açısı bilinmiyorsa None
    speed: float | None  # önceki kareden bu kareye dönüş hızı, °/s
    moved: Floats  # başlangıçtan beri yatay yer değiştirme (hızın tümlevi), m
    steady_since: float = math.inf  # Keyframe.steady_since
    held_since: float = math.inf  # Keyframe.held_since
    tilt_speed: float | None = None  # önceki kareden bu kareye gimbalin eğilme hızı, °/s
    turn: float = math.nan  # ±0,15 s'deki en hızlı dönüş; karar anında doldurulur
    tilt: float = math.nan  # ±0,15 s'deki en hızlı eğilme; karar anında doldurulur
    sharpness: float = math.nan


def shrink(gray: Gray) -> Gray:
    """Netliğin ve parlaklığın ölçüldüğü küçültülmüş gri görüntü (SHARP_WIDTH genişlikte)."""
    height = max(1, round(gray.shape[0] * SHARP_WIDTH / gray.shape[1]))
    return np.asarray(cv2.resize(gray, (SHARP_WIDTH, height), interpolation=cv2.INTER_AREA), dtype=np.uint8)


def _small(frame: Frame) -> Gray:
    if frame.image is None:
        raise ValueError(f"kare {frame.index}: görüntüsü yok")
    return shrink(np.asarray(frame.image.to_ndarray(format="gray"), dtype=np.uint8))


def _laplace(small: Gray) -> float:
    return float(cv2.Laplacian(small, cv2.CV_64F).var())


def sharpness(frame: Frame) -> float:
    """Netlik: küçültülmüş gri görüntüde Laplace varyansı (kenarların keskinliği). Düz duvarda da düşüktür; bu yüzden
    tek başına reddetmez (karar 0011)."""
    return _laplace(_small(frame))


def brightness(gray: Gray) -> float:
    """Parlaklık: küçültülmüş gri görüntünün ortalaması (0–255). Seçici ve veri testi aynı ölçüyü kullanır."""
    return float(shrink(gray).mean())


def _angle(a: Floats, b: Floats) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b)))))


class Selector:
    """Karelerden anahtar kare seçer. push her kare için çağrılır; bir karenin kararı ondan 0,15 s sonraki kare
    görülünce verilir. distance_m, sahnenin uzaklığıdır (ör. son pencerenin derinliğinden); bilinmiyorsa None. limits:
    canlıda LIVE (varsayılan), kayıttan işlerken REPLAY."""

    def __init__(self, limits: Limits = LIVE) -> None:
        self.limits = limits
        self.distance_m: float | None = None
        self.rejected: Counter[str] = Counter()  # reddedilen karelerin nedenleri
        self._window: deque[_Entry] = deque()  # dönüş hızı için son kareler
        self._pending: deque[_Entry] = deque()  # kararı verilmemiş kareler
        self._last: Keyframe | None = None
        self._last_moved = np.zeros(2)
        self._altitude: float | None = None  # ilk bilinen barometrik yükseklik
        self._due: tuple[float, str] | None = None  # vakit geldiyse: anı ve nedeni
        self._wanted = False  # otopilot planlı bir bakışta anahtar kare istedi (request)
        self._candidates: list[_Entry] = []  # vakit geldikten sonraki iyi kareler
        self._fallback: list[_Entry] = []  # vakit geldikten sonraki bütün kullanılabilir kareler (zayıf kare için)
        self._sharp: deque[float] = deque(maxlen=SHARP_MEMORY)

    def push(self, frame: Frame) -> list[Keyframe]:
        view = None if frame.gimbal is None else camera_rotation(frame.gimbal[1], frame.gimbal[2])[:, 2]
        previous = self._window[-1] if self._window else None
        speed = tilt = moved = None
        if previous is not None:
            seconds = (frame.t - previous.frame.t) / 1000
            if view is not None and previous.view is not None and seconds > 0:
                speed = _angle(previous.view, view) / seconds
            if frame.gimbal is not None and previous.frame.gimbal is not None and seconds > 0:
                tilt = abs(frame.gimbal[1] - previous.frame.gimbal[1]) / seconds
            velocity = frame.velocity
            step = np.zeros(2) if velocity is None or seconds <= 0 else np.array(velocity[:2]) * seconds
            moved = previous.moved + step
        steady = frame.positioning in RELIABLE
        sticks = frame.sticks
        held = steady and sticks is not None and abs(sticks[2]) < STICK_DEAD and abs(sticks[3]) < STICK_DEAD
        since = (math.inf, math.inf) if previous is None else (previous.steady_since, previous.held_since)
        steady_since = (since[0] if math.isfinite(since[0]) else frame.t) if steady else math.inf
        held_since = (since[1] if math.isfinite(since[1]) else frame.t) if held else math.inf
        entry = _Entry(frame, view, speed, np.zeros(2) if moved is None else moved, steady_since, held_since, tilt)
        if self._altitude is None:
            self._altitude = frame.altitude
        self._window.append(entry)
        self._pending.append(entry)
        out: list[Keyframe] = []
        while self._pending and self._pending[0].frame.t + TURN_SPAN_MS <= frame.t:
            out += self._decide(self._pending.popleft())
        while self._window and self._pending and self._window[0].frame.t < self._pending[0].frame.t - TURN_SPAN_MS:
            self._window.popleft()
        return out

    def finish(self) -> list[Keyframe]:
        """Akış bitti: kalan kareler karara bağlanır; bekleyen iyi aday varsa anahtar kare olur."""
        out: list[Keyframe] = []
        while self._pending:
            out += self._decide(self._pending.popleft())
        if self._candidates:
            out.append(self._emit(max(self._candidates, key=lambda e: e.sharpness), weak=False))
        return out

    def _decide(self, entry: _Entry) -> list[Keyframe]:
        span = [e for e in self._window if abs(e.frame.t - entry.frame.t) <= TURN_SPAN_MS]
        view = entry.view
        if not entry.frame.usable:
            self.rejected["kullanılamaz"] += 1
            return []
        if view is None or any(e.view is None for e in span):
            self.rejected["telemetri yok"] += 1  # dönüş hızı bilinmiyor: şüpheli
            return []
        entry.turn = max((e.speed for e in span if e.speed is not None), default=0.0)
        entry.tilt = max((e.tilt_speed for e in span if e.tilt_speed is not None), default=0.0)
        out: list[Keyframe] = []
        if self._candidates:
            first = self._candidates[0]
            assert first.view is not None  # adaylar bakışı bilinen karelerden
            if entry.frame.t - first.frame.t >= SETTLE_MS or _angle(first.view, view) > DRIFT_DEG:
                out.append(self._emit(max(self._candidates, key=lambda e: e.sharpness), weak=False))
        if self._due is None:
            reason = self._trigger(entry, view)
            if reason is None:
                return out
            self._due = (entry.frame.t, reason)
        why = self._judge(entry)
        if why != "karanlık":  # karanlık kare zayıf kare olarak da gitmez: içinde bilgi yok
            self._fallback.append(entry)
        if why is None:
            self._candidates.append(entry)
        else:
            self.rejected[why] += 1
            if not self._candidates and self._fallback and entry.frame.t - self._due[0] >= SILENCE_MS:
                best = min(self._fallback, key=lambda e: e.turn)
                if math.isnan(best.sharpness):
                    best.sharpness = sharpness(best.frame)
                out.append(self._emit(best, weak=True))
        return out

    @property
    def last_view(self) -> Floats | None:
        """Son seçilen anahtar karenin bakışı (birim vektör, KDA); henüz yoksa None."""
        return None if self._last is None else self._last.view

    def request(self) -> None:
        """Vakit gelmese de sıradaki iyi kare anahtar kare olsun. Otopilot planlı bir bakışa varıp kare alınmadığını
        görünce ister: bakışın kendisi zincire girsin, ardışık iki anahtar kare arası planlı bakışlar arasındaki açıyı
        aşmasın (sıçrama kuralı; kasif.autopilot). Herhangi bir iş parçacığından çağrılabilir."""
        self._wanted = True

    def _trigger(self, entry: _Entry, view: Floats) -> str | None:
        last = self._last
        if last is None:
            return "ilk"
        if self._wanted:
            return "istek"
        if _angle(last.view, view) >= STEP_DEG:
            return "bakış"
        if float(np.linalg.norm(entry.moved - self._last_moved)) >= MOVE_M:
            return "yatay"
        then, now = last.frame.altitude, entry.frame.altitude
        if then is not None and now is not None and abs(now - then) >= CLIMB_M:
            return "dikey"
        return None

    def _judge(self, entry: _Entry) -> str | None:
        """Kare iyi mi: iyiyse None, değilse reddin nedeni."""
        if entry.turn > self.limits.turn_dps:
            return "dönüş"
        small = _small(entry.frame)
        if float(small.mean()) < self.limits.dark_mean:
            return "karanlık"
        entry.sharpness = _laplace(small)
        low = len(self._sharp) >= 3 and entry.sharpness < SHARP_RATIO * float(np.median(self._sharp))
        if self.limits.sharpness and low:
            return self._cause(entry)
        return None

    def _cause(self, entry: _Entry) -> str | None:
        """Düşük netliğin fiziksel nedeni: sahne 0,5 m'den yakın ya da yakında hızlı gidiş (yer değiştirmenin bakışta
        yarattığı açısal hız 30°/s'yi aşıyor: dönüşle aynı bulanıklık). Neden yoksa (düz duvar) None."""
        distance = self.distance_m
        frame = entry.frame
        if distance is None and frame.tof is not None and frame.gimbal is not None and frame.gimbal[1] <= DOWN_DEG:
            distance = frame.tof / math.sin(math.radians(-frame.gimbal[1]))  # dik aşağı bakarken zemine uzaklık
        if distance is None:
            return None
        if distance < NEAR_M:
            return "yakın"
        if frame.velocity is not None and math.degrees(math.hypot(*frame.velocity) / distance) > TURN_DPS:
            return "yakında hızlı"
        return None

    def _emit(self, entry: _Entry, weak: bool) -> Keyframe:
        assert entry.view is not None  # aday ve yedekler bakışı bilinen kareler
        assert self._due is not None
        step = 0.0 if self._last is None else _angle(self._last.view, entry.view)
        altitude = entry.frame.altitude
        down = 0.0 if altitude is None or self._altitude is None else self._altitude - altitude
        moved = np.array([*entry.moved, down])
        keyframe = Keyframe(
            entry.frame,
            entry.view,
            entry.turn,
            entry.sharpness,
            weak,
            step,
            self._due[1],
            moved,
            entry.steady_since,
            entry.held_since,
            entry.tilt,
        )
        self._last, self._last_moved = keyframe, entry.moved
        if not weak:
            self._sharp.append(entry.sharpness)
        self._due, self._candidates, self._fallback = None, [], []
        self._wanted = False
        return keyframe
