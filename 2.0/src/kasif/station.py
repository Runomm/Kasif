"""Yer istasyonu: canlı hat ve izleme (Faz 6a; docs/bilesenler/ISTASYON.md).

Kaynak (canlı köprü ya da gerçek hızda oynatılan kayıt) → kare seçici (canlı kip) → motor → zincir, döngü kapama, alt
haritalar. Kaynak saniyede 30 kare verir; motor bir pencereye ~0,6 s harcar. Bu yüzden iki iş parçacığı çalışır:
- giriş: kareleri okur, seçiciden geçirir, anahtar kareyi sıraya koyar;
- harita: sıradan alır, motoru çalıştırır, haritayı günceller.
Benzetme: garson ve aşçı. Garson masaları bekletmez; siparişler fişte birikir. Fiş birikirse harita dünyayı geriden
görür; pilot yavaşlamalıdır (kasif.advisor).

Aşçı pişen yemeği vitrine koyar (Shown): harita iş parçacığı her anahtar kareden sonra haritanın değişmez bir
görünüşünü yayınlar. Emniyet, otopilot ve pencere yalnız vitrine bakar, haritayı beklemez. İlk gerçek uçuşta
(2026-12-18) harita sorguları istasyonun kilidi altında 0,8–2 s sürüyordu; görüntü ve çubuk komutu da bekliyordu.

Harita iki durumda baştan başlar: pilot isteyince (renew) ve zincir, haritaya hiçbir şey çizilmeden kopunca
(process). İkincisinin nedeni: canlı motorda kopan zincir, ilk kareye bağlanana dek durur; bu kural çizilmiş haritayı
korur. Çizilmiş bir şey yokken korunacak da yok: 4 Aralık'taki dış mekân uçuşunda zincir üçüncü karede (kamera yerden
ufka kalkınca) koptu ve 210 saniyelik uçuştan haritaya tek küp çıkmadı (2026-12-18).

Zaman köprünün saatiyle tutulur (Frame.t): canlıda PC'nin saati + saat farkı, kayıtta oynatmanın saati. İzleme
(Status) her verinin yaşını, motorun süresini, sırayı ve zincirin durumunu verir; emniyet denetçisi ve arayüz yalnız
Status'a ve haritanın sorgularına bakar (Station.clearance)."""

from __future__ import annotations

import bisect
import itertools
import json
import math
import threading
import time
import traceback
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import numpy.typing as npt

from kasif import config, protocol, recording
from kasif.chain import UP_NED, Chain, Placement, clues
from kasif.engine import Engine, Floats, Image, Result, scale_intrinsics
from kasif.engine_process import EngineError
from kasif.graph import LOOP
from kasif.loop import Loops
from kasif.loop import Settings as LoopSettings
from kasif.occupancy import View
from kasif.replay import NED_TO_UP, recorded_camera
from kasif.scale import Scale
from kasif.selector import LIVE, Keyframe, Limits, Selector
from kasif.source import Frame, RecordingSource
from kasif.submaps import Atlas

if TYPE_CHECKING:
    from kasif.visual import DataRecorder

TRUSTED = frozenset({"güvenilir", "yeniden ölçüldü"})  # konumu bilinen hükümler (kasif.chain)
DOUBTFUL = frozenset({"şüpheli", "atlandı"})  # haritaya güvenilir giremeyen bakış: yeniden bakılmalı
REVISIT_DEG = 20.0  # sonraki güvenilir kare bu kadar yakın bir yöne bakınca yeniden bakılacak yön silinir
AIRBORNE_M = 0.5  # yer koruması: yerden bu kadar yükselmeden anahtar kare alınmaz (DJI 0,5 m'de alçalmayı durdurur)
SETTLED_MPS = 0.15  # ... ve dikey hız bunun altına inmeden (kalkış bitti, drone havada duruyor)
STREAM_SIZE = (1280, 720)  # köprünün yayınının boyu (kayıtların kamerası bu boyda)
UNKNOWN_POSE = np.full((4, 4), np.nan)  # poz grafiğinin bilmediği anahtar kare
NOTHING = np.zeros((0, 3))
GLANCE_STEP = 8  # refleks: son karenin derinliğinin her bu kadar pikselinden biri (63 × 35 nokta)
GLANCE_M, GLANCE_S = 4.0, 10.0  # ... bu uzaklığa dek; bundan eski kare refleks sayılmaz
CORRIDOR_M, CORRIDOR_UP_M = 0.35, 0.25  # drone'un geçeceği koridorun yarı genişliği ve yarı yüksekliği
GLANCE_POINTS = 10  # koridorda en az bu kadar nokta: tek tük piksel engel sayılmaz
TRACK_S = 60.0  # alınan yolun (hızın tümlevi) geçmişi: bir karenin anındaki değeri kare haritaya girince aranır
JOURNAL_PERIOD_S = 0.5  # izleme günlüğüne bu aralıkla bir satır


@dataclass(frozen=True)
class Settings:
    """Canlı hattın ayarları."""

    limits: Limits = LIVE  # kare seçicinin kipi: canlıda titiz (karar 0011)
    tof: bool = True  # ToF'la ölçek ve yükseklik çapası
    # Ölçeği çapalardan taşımak (kasif.scale): simülasyonda 2026-12-15'ten, gerçek uçuşta 2026-12-17'den açık (sahibinin
    # kararları; gerçek veride EuRoC'un 6 dizisinde de iyileştirdi). Harita, ölçek ToF'la doğrulanınca çizilir.
    carry: bool = True
    # Poz grafiği ve döngü kapama (Faz 5). Canlı motorda kopan zincir yamanmaz: parça köprüsü yok, yeni parça bir
    # döngüyle bağlanana kadar haritaya girmez (sahibinin kararı, 2026-12-13).
    loops: LoopSettings = field(default_factory=lambda: LoopSettings(bridge=False))
    colors: bool = False  # harita karelerin renkleriyle (yalnız görmek için; arayüzün üstten görünüşü renksiz)
    # Haritalamanın düğmesi (sahibinin isteği, 2026-12-18): canlı uçuşta kapalı başlar, pilot haritalamak istediği
    # yerde başlatır ve istediğinde durdurur (kayıtta ve ölçümde açık başlar).
    mapping: bool = True
    # Yalnız havadaki kareler (canlı uçuşta açık): yerdeki ve kalkıştaki kareler anahtar kare olmaz. Yedi sim
    # oturumunun hepsinde zincir yerdeki kareyle başlayıp kalkıştan sonra koptu (2026-12-18). Kayıtta kapalı: elde
    # taşınarak çekilen kayıtlarda drone hiç uçmuyor.
    airborne: bool = False


@dataclass(frozen=True)
class Status:
    """Canlı hattın o anki durumu: emniyet denetçisinin ve arayüzün okuduğu tek şey (haritanın sorguları dışında)."""

    t: float  # şimdi, köprü saati ms
    frames: int  # kaynaktan gelen kare
    keyframes: int  # seçilen anahtar kare
    mapped: int  # işlenmiş anahtar kare (harita baştan başlasa da artar)
    queue: int  # sırada bekleyen anahtar kare
    frame_age_ms: float  # son karenin yaşı: video akıyor mu (kare yoksa sonsuz)
    telemetry_age_ms: float  # son telemetrinin yaşı (telemetri yoksa sonsuz)
    map_age_ms: float  # haritaya en son işlenen karenin yaşı: harita dünyayı ne kadar geriden görüyor
    wait_ms: float  # sıradaki en eski anahtar karenin bekleyişi (sıra boşsa 0)
    work_ms: float  # son anahtar karenin işlenmesi (motor + harita); henüz yoksa nan
    parts_ms: tuple[float, float, float]  # ... parçaları: zincir (motor), döngü (arama, doğrulama, grafik), harita
    lost_ms: float  # konumun son bilindiği andan (station.known) beri geçen süre; hiç bilinmediyse sonsuz
    verdict: str | None  # son anahtar karenin zincirdeki hükmü
    problems: tuple[str, ...]  # son anahtar karenin tutmayan denetimleri ("ortak kare", "yön", "dikey")
    revisit: tuple[float, ...]  # yeniden bakılması gereken yönler (kuzeyden saat yönünde °), eskiden yeniye
    segments: int  # zincirin parçası
    loops: int  # kapanan döngü
    weak: int  # zayıf anahtar kare
    bridges: int  # köprü karesi
    rejected: dict[str, int]  # seçicinin reddettikleri, nedene göre
    engine_errors: int  # motorun hata verdiği pencere (süreç kendini yeniden başlatır)
    scale: float  # ToF'la bulunan ölçek (yoksa 1)
    position: tuple[float, float, float] | None  # haritada şimdiki yer (doğu, kuzey, yukarı), m: son bilinen yer +
    # o andan beri DJI'ın hızıyla alınan yol
    heading_deg: float | None  # kameranın baktığı yön, kuzeyden saat yönünde
    telemetry: protocol.Telemetry | None  # son telemetri (ToF, hız, batarya, uçuyor mu)
    finished: bool  # kaynak bitti ve sıra boşaldı (kayıtta); canlıda bağlantı kapanınca
    error: str | None  # harita iş parçacığını durduran hata; yoksa None
    paused: bool = False  # zincir koptu: son anahtar kare ilk kareye bağlı değil; haritalama bağlanana kadar durur
    mapping: str = "açık"  # haritalamanın düğmesi: "açık", "bekliyor" (açıldı, drone yerde ya da kalkışta), "kapalı"
    pitch_deg: float | None = None  # son bilinen yerde kameranın eğimi, yukarı artı (otopilot oraya geri bakar)
    key_view: tuple[float, float, float] | None = None  # son seçilen anahtar karenin bakışı (birim vektör, KDA)
    scale_ready: bool = True  # ölçek ToF'la doğrulandı (ya da ToF yok): harita çiziliyor (kasif.scale, ilk bayrak)
    scale_age_ms: float = math.inf  # ToF'un son kabul edilen ölçümünden beri geçen süre (hiç yoksa sonsuz)
    restarts: int = 0  # harita kaç kez baştan başladı
    moved_m: float | None = None  # son bilinen yerden beri alınan yolun boyu (hızın tümlevi), m; bilinmiyorsa None

    def as_dict(self) -> dict[str, Any]:
        """İzleme günlüğünün satırı: JSON'a yazılabilir (sonsuz ve nan yerine None; telemetriden yalnız zamanı)."""
        out = {name: value for name, value in asdict(self).items() if name != "telemetry"}
        out["telemetry_t"] = None if self.telemetry is None else self.telemetry.t
        return {name: _plain(value) for name, value in out.items()}


def _plain(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


@dataclass(frozen=True)
class Shown:
    """Vitrin: harita iş parçacığının son anahtar kareden sonra yayınladığı değişmez hâl."""

    view: View = field(default_factory=lambda: View({}))  # doluluk haritası (KDA)
    obstacles: Floats = field(default_factory=lambda: NOTHING)  # dolu kutular (doğu, kuzey, yukarı), m
    path: Floats = field(default_factory=lambda: NOTHING)  # son bilinen yerler
    place: tuple[Floats, float, float] | None = None  # son bilinen yer, kameranın yönü ve eğimi (°)
    segments: int = 0
    loops: int = 0


@dataclass(frozen=True)
class Glance:
    """Son işlenen karenin kendi gördüğü: haritadaki yerinden bağımsız."""

    t: float  # karenin anı, köprü saati, ms
    points: Floats  # gördüğü yüzeyler, drone'un o anki yerine göre (KDA; yönler gimbalin), m


class Station:
    """Canlı hattın çekirdeği. push giriş iş parçacığından, process harita iş parçacığından çağrılır; status ve
    clearance herhangi bir iş parçacığından. now: köprü saatinde şimdi (ms); telemetry: son telemetriyi veren işlev."""

    def __init__(
        self,
        engine: Engine,
        now: Callable[[], float],
        telemetry: Callable[[], protocol.Telemetry | None] = lambda: None,
        camera: Floats | None = None,
        camera_size: tuple[int, int] = (1280, 720),
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self._engine = engine
        self._now = now
        self._telemetry = telemetry
        self._camera, self._camera_size = camera, camera_size
        self.selector = Selector(self.settings.limits)
        self.scale = self._new_scale()
        self.atlas = Atlas()
        self.chain: Chain | None = None
        self.loops: Loops | None = None
        self.placements: list[Placement] = []
        self._restarts = 0  # harita kaç kez baştan başladı
        self._renewed_t = -math.inf  # pilotun son "yeni harita"sı: bu andan önceki kareler yeni haritaya girmez
        self._lock = threading.Lock()
        self._pending: deque[float] = deque()  # sıradaki anahtar karelerin zamanları, eskiden yeniye
        self._revisit: list[float] = []  # zayıf, şüpheli ya da işlenemeyen bakışların yönü
        self._frames = self._keyframes = self._mapped = self._weak = self._bridges = self._engine_errors = 0
        self._last_frame_t = self._mapped_t = self._trusted_t = self._scaled_t = -math.inf
        self._work_ms = math.nan
        self._parts_ms = (math.nan, math.nan, math.nan)
        self._finished = False
        self._error: str | None = None
        self._paused = False  # zincir koptu: haritalama yeniden bağlanana kadar duruyor
        self._mapping = self.settings.mapping  # haritalamanın düğmesi
        self._aloft = False  # yer koruması: drone kalkıp havada durdu (inince sıfırlanır)
        self._latest: Frame | None = None  # son kullanılabilir kare (arayüzün görüntüsü)
        self._shown = Shown()
        self._glance: Glance | None = None
        self._track: deque[tuple[float, Floats]] = deque()  # (an, başlangıçtan beri yer değişimi: KDA ve yolun boyu)
        self._altitude: float | None = None  # son karenin altimetresi (_follow)
        self.watch: DataRecorder | None = None  # haritalama sürecinin kaydı (ölçümde --gorsel; kasif.visual)

    # --- giriş iş parçacığı ---

    def push(self, frame: Frame) -> list[Keyframe]:
        """Kaynaktan gelen kare: seçiciden geçer; seçilen anahtar kareler sıraya alınmak üzere döner."""
        with self._lock:  # seçicinin sayaçlarını status da okur
            keys = self.selector.push(frame) if self._mapping and self._airborne(frame) else []
            if frame.usable:
                self._latest = frame
            self._frames += 1
            self._last_frame_t = max(self._last_frame_t, frame.t)
            self._follow(frame)
            self._keyframes += len(keys)
            self._pending.extend(key.frame.t for key in keys)
        return keys

    def _follow(self, frame: Frame) -> None:
        """Alınan yolu DJI'ın hızıyla uzatır (anahtar kareler arasında yer tahmini). Kilit tutulurken. Dikeyde hız değil
        altimetre: drone masa kenarında 2 s'de 30 cm kendiliğinden alçalırken DJI'ın dikey hızı 0'dı (2026-12-19)."""
        before, road = self._track[-1] if self._track else (frame.t, np.zeros(4))
        seconds = (frame.t - before) / 1000.0
        step = np.zeros(4)
        if frame.velocity is not None and 0.0 < seconds < 1.0:  # uzun boşlukta hız bilinmiyor: yol saymaz
            step = np.array([*frame.velocity, math.hypot(*frame.velocity)]) * seconds
        if frame.altitude is not None:
            if self._altitude is not None:
                step[2] = self._altitude - frame.altitude  # KDA: aşağı artı
            self._altitude = frame.altitude
        road = road + step
        self._track.append((frame.t, road))
        while frame.t - self._track[0][0] > TRACK_S * 1000.0:
            self._track.popleft()

    @property
    def mapping_on(self) -> bool:
        """Haritalamanın düğmesi açık mı (kalkış bitmeyi bekliyor olsa da)."""
        return self._mapping

    def set_mapping(self, on: bool) -> None:
        """Haritalamayı başlatır ya da durdurur (pencerenin düğmesi; otopilot başlarken açar). Durunca yeni anahtar kare
        alınmaz, harita olduğu gibi kalır. Yeniden başlayınca seçici sıfırdan başlar (ilk iyi kare anahtar kare olur);
        zincir kaldığı yerden sürer: başka yerde başlatılınca yeni kısım bilinen bir yeri görünce bağlanır."""
        with self._lock:
            if on == self._mapping:
                return
            self._mapping = on
            self._fresh_selector()

    def renew(self) -> None:
        """Yeni harita (pencerenin düğmesi): eskisi bırakılır, bundan sonraki ilk iyi kare yeni haritanın ilk karesi
        olur. Sıradaki eski kareler ve o an işlenen kare yeni haritaya girmez."""
        with self._lock:
            self._renewed_t = self._last_frame_t
            self._fresh_selector()
            self._start_over(None, None, self._new_scale())

    def _new_scale(self) -> Scale | None:
        return Scale(carry=self.settings.carry) if self.settings.tof else None

    def _fresh_selector(self) -> None:
        """Seçici sıfırdan (ilk iyi kare anahtar kare olur); sayaçları sürer. Kilit tutulurken."""
        fresh = Selector(self.settings.limits)
        fresh.rejected, fresh.distance_m = self.selector.rejected, self.selector.distance_m
        self.selector = fresh

    def _start_over(self, chain: Chain | None, loops: Loops | None, scale: Scale | None) -> None:
        """Boş bir harita, verilen zincirle (None: ilk karede kurulur). Kilit tutulurken."""
        self.chain, self.loops, self.scale, self.atlas = chain, loops, scale, Atlas()
        self.placements, self._revisit, self._paused = [], [], False
        self._trusted_t = self._scaled_t = -math.inf
        self._restarts += 1
        self._shown = Shown()

    def _new_chain(self, image: Image, scale: Scale | None) -> tuple[Chain, Loops]:
        size = (image.shape[1], image.shape[0])
        intrinsics = None if self._camera is None else scale_intrinsics(self._camera, self._camera_size, size)
        up = np.array(UP_NED)
        return Chain(self._engine, intrinsics, up, scale), Loops(
            self._engine, intrinsics, up, scale, self.settings.loops
        )

    def _airborne(self, frame: Frame) -> bool:
        """Yer koruması (Settings.airborne): drone yerdeyken ya da kalkarken False. Kalkıştan sonra yerden AIRBORNE_M
        yükselip havada durunca (dikey hız SETTLED_MPS'den az) True; inince yeniden bekler."""
        if not self.settings.airborne:
            return True
        if frame.flying is False:
            self._aloft = False
            return False
        if not self._aloft:
            height = frame.tof if frame.tof is not None else frame.altitude
            climbing = frame.velocity is not None and abs(frame.velocity[2]) > SETTLED_MPS
            if (height is not None and height < AIRBORNE_M) or climbing:
                return False
            self._aloft = True
        return True

    def finish(self) -> list[Keyframe]:
        """Kaynak bitti: seçicinin elinde kalan anahtar kareler."""
        with self._lock:
            keys = self.selector.finish()
            self._keyframes += len(keys)
            self._pending.extend(key.frame.t for key in keys)
        return keys

    # --- harita iş parçacığı ---

    def process(self, key: Keyframe) -> Placement | None:
        """Anahtar kareyi yerleştirir (place), sonra bekleyen döngü aramalarını da bitirir: kayıttan sırayla işlerken.
        Canlıda Runner place'i çağırır, aramalar boş vakitte (tidy)."""
        placement = self.place(key)
        while self.loops is not None and self.loops.pending:
            self._search()
        return placement

    def place(self, key: Keyframe) -> Placement | None:
        """Anahtar kareyi zincire, poz grafiğine ve haritaya işler (motoru çalıştırır). Döngü burada aranmaz: arama ~1 s
        sürüyor, kare haritaya o kadar geç giriyordu (2026-12-19). Yalnız zincir koptuysa hemen aranır: yeni parça bir
        döngüyle bağlanmadan haritaya giremez. Motor hata verirse kare atlanır
        ve sayılır; süreç kendini yeniden başlatır (kasif.engine_process). Zincir, haritaya hiçbir şey çizilmeden
        koptuysa (ör. ölçek henüz doğrulanmadı) harita bu kareyle baştan başlar."""
        start = time.perf_counter()
        with self._lock:
            if key.frame.t <= self._renewed_t:  # "Yeni harita"dan önce seçilmiş
                self._pending.popleft()
                return None
            restarts = self._restarts
            chain, loops, scale, atlas = self.chain, self.loops, self.scale, self.atlas
        image = key.frame.rgb()
        if chain is None or loops is None:
            chain, loops = self._new_chain(image, scale)
        bridge = key.turn_dps > LIVE.turn_dps  # canlı kipte gelmez; kayıttan kipte hızlı dönüş karesi köprü olur
        seen = clues(key)
        over = False  # harita bu kareyle baştan başlıyor
        try:
            placement = chain.add(key.frame.index, image, seen, weak=key.weak, bridge=bridge)
            if placement.segment > 0 and placement.verdict == "yeni parça" and not atlas.frames:
                over, scale, atlas = True, self._new_scale(), Atlas()
                chain, loops = self._new_chain(image, scale)
                placement = chain.add(key.frame.index, image, seen, weak=key.weak, bridge=bridge)  # motor çalışmaz
            if placement.result is not None:
                self.selector.distance_m = float(np.median(placement.result.depth[-1]))
                self._glance = Glance(key.frame.t, _glanced(placement.result, seen.attitude))
            chained = time.perf_counter()
            loops.attach(placement, image, seen, key.frame.t / 1000, weak=key.weak, bridge=bridge)
            moved, broken = False, placement.verdict not in DOUBTFUL  # kopan zincirin karesi bağlanmadan çizilemez
            while broken and loops.pending and placement.id not in loops.poses:
                moved |= loops.search()
            looped = time.perf_counter()
        except EngineError:
            with self._lock:
                self._engine_errors += 1
                self._pending.popleft()
                if restarts == self._restarts:
                    self.chain, self.loops = chain, loops
                    self._revisit.append(heading(key.view))
            return None
        picture = image if self.settings.colors else None
        poses = loops.poses  # haritayı yalnız bu iş parçacığı değiştirir: kilit yalnız yayınlarken
        if moved:
            atlas.move(poses)
        if scale is None or scale.ready:  # ilk bayrak doğrulanmadan çizilen harita yanlış boyda olurdu
            atlas.add(placement, poses, picture, weak=key.weak, draw=not bridge)
        shown = self._display([placement] if over else [*self.placements, placement], loops, poses, atlas)
        if self.watch is not None:  # anahtar karenin görüntüsü, istasyonun pozu ve haritası
            pose = poses.get(placement.id, UNKNOWN_POSE)
            solid = shown.view.obstacles()  # yayınlanan harita: atlas.obstacles bekleyen bütün düzeltmeleri beklerdi
            self.watch.frame(placement.id, image, pose, loops, solid, atlas.frames, shown.segments)
        with self._lock:
            self._pending.popleft()
            if restarts != self._restarts:  # bu arada pilot yeni harita başlattı: bu kare eskisinindi
                return None
            if over:
                self._start_over(chain, loops, scale)
                self.atlas = atlas
            self.chain, self.loops, self._shown = chain, loops, shown
            if placement.floor:
                self._scaled_t = key.frame.t
            self.placements.append(placement)
            self._mapped += 1
            self._weak += key.weak
            self._bridges += bridge
            self._mapped_t = key.frame.t
            if known(placement, poses):
                self._trusted_t = key.frame.t
            if placement.verdict not in DOUBTFUL:  # şüpheli kare parçayı değiştirmez
                self._paused = placement.id not in poses
            seen_at = heading(key.view)
            if key.weak or placement.verdict in DOUBTFUL:
                self._revisit.append(seen_at)
            elif placement.verdict in TRUSTED:
                self._revisit = [old for old in self._revisit if _apart(old, seen_at) > REVISIT_DEG]
            done = time.perf_counter()
            self._work_ms = (done - start) * 1000.0
            self._parts_ms = ((chained - start) * 1000.0, (looped - chained) * 1000.0, (done - looped) * 1000.0)
        return placement

    def _search(self) -> None:
        """Bekleyen döngü aramasından bir adım; döngü kapandıysa harita kaydırılır ve yeni yerler yayınlanır."""
        with self._lock:
            restarts, loops, atlas = self._restarts, self.loops, self.atlas
        if loops is None:
            return
        start = time.perf_counter()
        try:
            moved = loops.search()
        except EngineError:
            with self._lock:
                self._engine_errors += 1
            return
        shown = None
        if moved:
            poses = loops.poses
            atlas.move(poses)
            shown = self._display(self.placements, loops, poses, atlas)
        with self._lock:
            chained, _, drawn = self._parts_ms
            self._parts_ms = (chained, (time.perf_counter() - start) * 1000.0, drawn)
            if shown is not None and restarts == self._restarts:
                self._shown = shown

    def tidy(self) -> bool:
        """Boş vakitte bir iş (harita iş parçacığı sıra boşken çağırır): önce bekleyen döngü aramasından bir aday, sonra
        yeri ya da ölçeği düzelen bir karenin oyları; hepsi bitince düzelen haritayı yayınlar. Kalan varsa True."""
        if self.loops is not None and self.loops.pending:
            self._search()
            return True
        atlas, shown = self.atlas, self._shown
        if not atlas.stale:
            return False
        if atlas.tidy(1):
            return True
        view = atlas.view()
        tidied = replace(shown, view=view, obstacles=view.obstacles() @ NED_TO_UP)
        with self._lock:
            if self.atlas is atlas:  # bu arada pilot yeni harita başlatmadı
                self._shown = tidied
        return False

    def _display(self, placements: list[Placement], loops: Loops, poses: dict[int, Floats], atlas: Atlas) -> Shown:
        """Vitrinin yeni hâli."""
        seen = [poses[p.id] for p in placements if known(p, poses)]
        place = None
        if seen:
            forward = seen[-1][:3, 2]  # kameranın bakış ekseni, KDA
            pitch = math.degrees(math.asin(max(-1.0, min(1.0, -float(forward[2])))))
            place = (NED_TO_UP @ seen[-1][:3, 3], heading(forward), pitch)
        view = atlas.view()
        return Shown(
            view,
            view.obstacles() @ NED_TO_UP,
            np.array([NED_TO_UP @ pose[:3, 3] for pose in seen]).reshape(-1, 3),
            place,
            len({p.segment for p in placements}),
            sum(e.kind == LOOP and e.weight > 0 for e in loops.graph.edges),
        )

    def close_source(self) -> None:
        """Kaynak bitti ve sıra boşaldı."""
        with self._lock:
            self._finished = True

    def fail(self, error: BaseException) -> None:
        """Harita iş parçacığı beklenmedik bir hatayla durdu: emniyet denetçisi bunu görür (konum ve harita yok).
        Hatanın satırı da yazılır: uçuştan sonra elde yalnız izleme günlüğü var."""
        where = traceback.extract_tb(error.__traceback__)[-1]
        with self._lock:
            self._error = f"{type(error).__name__}: {error} ({Path(where.filename).name}:{where.lineno})"

    # --- her iş parçacığından ---

    def status(self) -> Status:
        now = self._now()
        sample = self._telemetry()
        with self._lock:
            shown = self._shown
            position, heading, pitch, moved = self._where()
            return Status(
                t=now,
                frames=self._frames,
                keyframes=self._keyframes,
                mapped=self._mapped,
                queue=len(self._pending),
                frame_age_ms=now - self._last_frame_t,
                telemetry_age_ms=math.inf if sample is None else now - sample.t,
                map_age_ms=now - self._mapped_t,
                wait_ms=now - self._pending[0] if self._pending else 0.0,
                work_ms=self._work_ms,
                parts_ms=self._parts_ms,
                lost_ms=now - self._trusted_t,
                verdict=self.placements[-1].verdict if self.placements else None,
                problems=tuple(self.placements[-1].problems) if self.placements else (),
                revisit=tuple(self._revisit),
                segments=shown.segments,
                loops=shown.loops,
                weak=self._weak,
                bridges=self._bridges,
                rejected=dict(self.selector.rejected),
                engine_errors=self._engine_errors,
                scale=1.0 if self.scale is None else self.scale.value,
                position=position,
                heading_deg=heading,
                telemetry=sample,
                finished=self._finished,
                error=self._error,
                paused=self._paused,
                mapping="kapalı"
                if not self._mapping
                else ("açık" if self._aloft or not self.settings.airborne else "bekliyor"),
                pitch_deg=pitch,
                key_view=None if (view := self.selector.last_view) is None else (view[0], view[1], view[2]),
                scale_ready=self.scale is None or self.scale.ready,
                scale_age_ms=now - self._scaled_t,
                restarts=self._restarts,
                moved_m=moved,
            )

    def request_keyframe(self) -> None:
        """Seçiciden sıradaki iyi kareyi anahtar kare olarak ister (otopilot planlı bir bakışta; kasif.selector)."""
        self.selector.request()

    def clearance(self, points: Floats, shore: bool = True, band: float | None = None) -> Floats:
        """Noktaların (doğu, kuzey, yukarı; m) en yakın engele uzaklığı, m. Harita boşsa sonsuz. shore: bilinen
        bölgenin kıyısı da engel (kasif.mapping); band: kıyı yalnız noktanın yüksekliğinin ±band içinde (submaps)."""
        points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
        shown = self._shown
        if not shown.segments:
            return np.full(len(points), math.inf)
        return shown.view.clearance(points @ NED_TO_UP, shore, band)  # NED_TO_UP kendi tersidir: yukarıdan KDA'ya

    def closest(self, points: Floats) -> Floats:
        """Noktalardaki (doğu, kuzey, yukarı; m) yüzey en yakın kaç metreden görüldü; hiç görülmediyse sonsuz."""
        return self._shown.view.closest(np.asarray(points, dtype=np.float64).reshape(-1, 3) @ NED_TO_UP)

    def ahead(self, velocity: Floats) -> float:
        """Gidilen yönde (doğu, kuzey, yukarı; yalnız yatayı) son karenin gördüğü ilk yüzeye uzaklık, m; görmüyorsa
        sonsuz. Haritaya ve zincirin bulduğu yere bakmaz: yer yanlış sanılsa da drone'un önündekini bilir (emniyetin
        refleksi; kasif.safety). Kareden beri alınan yol düşülür."""
        way = (NED_TO_UP @ np.asarray(velocity, np.float64))[:2]  # NED_TO_UP kendi tersi
        speed, glance = float(np.hypot(*way)), self._glance
        if glance is None or speed < 1e-6 or self._now() - glance.t > GLANCE_S * 1000.0:
            return math.inf
        with self._lock:
            since = bisect.bisect_left(self._track, glance.t, key=lambda entry: entry[0])
            road = self._track[-1][1] - self._track[since][1] if since < len(self._track) else np.zeros(4)
        north, east = way / speed
        points = glance.points - road[:3]
        along = points[:, 0] * north + points[:, 1] * east
        aside = np.abs(points[:, 1] * north - points[:, 0] * east)
        inside = along[(along > 0.0) & (aside < CORRIDOR_M) & (np.abs(points[:, 2]) < CORRIDOR_UP_M)]
        if len(inside) < GLANCE_POINTS:
            return math.inf
        return float(np.partition(inside, GLANCE_POINTS - 1)[GLANCE_POINTS - 1])

    @property
    def camera(self) -> Floats | None:
        """Kameranın iç parametreleri (kalibrasyondan); yoksa None: Nested kestirir (3B haritada koni)."""
        return self._camera

    def preview(self) -> Frame | None:
        """Son kullanılabilir kare (arayüz gösterir; görüntüye çevirmek ~1 ms, çağıranın işi)."""
        with self._lock:
            return self._latest

    def overview(self) -> tuple[Floats, Floats]:
        """Üstten görünüş için engel noktaları (N × 3) ve yol (son bilinen yerler, M × 3); doğu, kuzey, yukarı, m.
        Harita değişmedikçe aynı diziler döner."""
        shown = self._shown
        return shown.obstacles, shown.path

    def state(self, points: Floats) -> npt.NDArray[np.int8]:
        """Noktaların (doğu, kuzey, yukarı; m) haritadaki durumu: kasif.mapping.UNKNOWN, FREE ya da OCCUPIED."""
        return self._shown.view.state(np.asarray(points, dtype=np.float64).reshape(-1, 3) @ NED_TO_UP)

    def lattice(self, east: Floats, north: Floats, up: Floats) -> npt.NDArray[np.int8]:
        """Üç eksenin çarpımındaki noktaların durumu, (yukarı, kuzey, doğu) dizisi: planlayıcının kesiti."""
        return self._shown.view.lattice(north, east, -np.asarray(up)).transpose(2, 0, 1)

    def _where(self) -> tuple[tuple[float, float, float] | None, float | None, float | None, float | None]:
        """Şimdiki yer (son bilinen yer + o andan beri alınan yol), kameranın son bilinen yönü ve eğimi, alınan yolun
        boyu. Kilit tutulurken."""
        place = self._shown.place
        if place is None:
            return None, None, None, None
        known, heading, pitch = place
        east, north, up = known.tolist()
        since = bisect.bisect_left(self._track, self._trusted_t, key=lambda entry: entry[0])
        if since >= len(self._track):
            return (east, north, up), heading, pitch, None
        road = self._track[-1][1] - self._track[since][1]
        shift = NED_TO_UP @ road[:3]
        here = (east + float(shift[0]), north + float(shift[1]), up + float(shift[2]))
        return here, heading, pitch, float(road[3])


def recorded_tof(rec: recording.Recording) -> bool:
    """Kayıtta ToF okuması var mı (eski kayıtların bir kısmında yok). Yoksa oynatmada ölçek kullanılmaz: ilk bayrak
    ToF'suz platformdaki gibi ABSENT_SAMPLES anahtar kareyi haritaya almadan beklerdi (kasif.scale)."""
    return any(sample.tof is not None and sample.tof > 0 for sample in rec.telemetry)


def known(placement: Placement, poses: dict[int, Floats]) -> bool:
    """Karenin haritadaki yeri biliniyor mu: poz grafiğinde ilk kareye bağlı ve şüpheli değil. Zincirin ilk karesi
    ("yeni parça") grafiğin köküdür; sonraki bir "yeni parça" ancak parça köprüsü ya da döngüyle bağlanınca bilinir."""
    return placement.id in poses and placement.verdict not in DOUBTFUL


def _glanced(result: Result, attitude: Floats) -> Floats:
    """Pencerenin son karesinin gördüğü yüzey noktaları, kameranın yerine göre (KDA)."""
    depth, camera = result.depth[-1], result.intrinsics[-1]
    v, u = np.mgrid[GLANCE_STEP // 2 : depth.shape[0] : GLANCE_STEP, GLANCE_STEP // 2 : depth.shape[1] : GLANCE_STEP]
    z = depth[v, u].astype(np.float64)
    good = np.isfinite(z) & (z > 0.0) & (z < GLANCE_M)
    u, v, z = u[good], v[good], z[good]
    rays = np.stack([(u - camera[0, 2]) / camera[0, 0] * z, (v - camera[1, 2]) / camera[1, 1] * z, z], axis=1)
    out: Floats = rays @ np.asarray(attitude, np.float64).T
    return out


def heading(view: Floats) -> float:
    """Bakış yönünün (birim vektör, KDA) pusula açısı: kuzeyden saat yönünde, 0–360°."""
    return math.degrees(math.atan2(float(view[1]), float(view[0]))) % 360.0


def _apart(a: float, b: float) -> float:
    """İki pusula açısı arasındaki fark, 0–180°."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


class Runner:
    """Canlı hattı iki iş parçacığında çalıştırır (giriş ve harita); istenirse izleme günlüğü yazar."""

    def __init__(self, station: Station, frames: Iterable[Frame], journal: Path | None = None) -> None:
        self.station = station
        self._frames = frames
        self._journal = journal
        self._queue: deque[Keyframe | None] = deque()
        self._ready = threading.Condition()
        self._stop = threading.Event()
        self._done = threading.Event()
        self._threads = [
            threading.Thread(target=self._input, name="kasif-giris", daemon=True),
            threading.Thread(target=self._mapper, name="kasif-harita", daemon=True),
        ]
        if journal is not None:
            self._threads.append(threading.Thread(target=self._write, name="kasif-izleme", daemon=True))

    def start(self) -> Runner:
        for thread in self._threads:
            thread.start()
        return self

    def wait(self, timeout_s: float | None = None) -> bool:
        """Kaynak bitip sıra boşalana (ya da hat durana) kadar bekler; zaman aşımında False."""
        return self._done.wait(timeout_s)

    def stop(self) -> None:
        """Hattı durdurur: giriş yeni kare almaz, harita sıradakini bitirip durur."""
        self._stop.set()
        self._put(None)
        for thread in self._threads:
            thread.join(timeout=30.0)

    def _put(self, key: Keyframe | None) -> None:
        with self._ready:
            self._queue.append(key)
            self._ready.notify()

    def _input(self) -> None:
        try:
            for frame in self._frames:
                if self._stop.is_set():
                    break
                for key in self.station.push(frame):
                    self._put(key)
            if not self._stop.is_set():
                for key in self.station.finish():
                    self._put(key)
        finally:
            self._put(None)

    def _mapper(self) -> None:
        try:
            while True:
                with self._ready:
                    empty = not self._queue
                if empty and self.station.tidy():  # boş vakitte: döngü araması, yeri düzelen karelerin oyları
                    continue
                with self._ready:
                    while not self._queue:
                        self._ready.wait()
                    key = self._queue.popleft()
                if key is None or self._stop.is_set():
                    break
                self.station.place(key)
            while not self._stop.is_set() and self.station.tidy():  # kaynak bitti: kalan aramalar ve düzeltmeler
                pass
            self.station.close_source()
        except Exception as error:  # hat durur; hata emniyete ve arayüze görünür (Status.error)
            self.station.fail(error)
        finally:
            self._done.set()

    def _write(self) -> None:
        assert self._journal is not None
        self._journal.parent.mkdir(parents=True, exist_ok=True)
        with self._journal.open("w", encoding="utf-8") as out:
            while not self._done.wait(JOURNAL_PERIOD_S):
                out.write(json.dumps(self.station.status().as_dict(), ensure_ascii=False) + "\n")
                out.flush()
            out.write(json.dumps(self.station.status().as_dict(), ensure_ascii=False) + "\n")


class Pace:
    """Kaydı gerçek hızda (ya da speed katı hızla) oynatır: kare, kayıttaki anına gelince verilir. now() oynatmanın
    saatinde şimdidir (köprü saati, ms); ilk kareden önce kaydın başı."""

    def __init__(self, speed: float = 1.0) -> None:
        self.speed = speed
        self._t0: tuple[float, float] | None = None  # (kaydın saati, duvar saati)

    def frames(self, frames: Iterable[Frame]) -> Iterator[Frame]:
        for frame in frames:
            if self._t0 is None:
                self._t0 = (frame.t, time.perf_counter())
            elif math.isfinite(self.speed):
                delay = self._t0[1] + (frame.t - self._t0[0]) / 1000.0 / self.speed - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
            yield frame

    def now(self) -> float:
        if self._t0 is None:
            return -math.inf
        if not math.isfinite(self.speed):
            return math.inf
        return self._t0[0] + (time.perf_counter() - self._t0[1]) * 1000.0 * self.speed


class RecordedTelemetry:
    """Kaydın telemetrisi, oynatmanın saatine göre: at() o ana kadar gelmiş son örneği verir (canlıdaki
    LiveSource.last_telemetry'nin karşılığı). period verilirse kayıt art arda oynatılıyordur (`repeated`): şimdiki
    turun örneği, anı o turun başına kaydırılarak verilir."""

    def __init__(self, rec: recording.Recording, now: Callable[[], float], period: float | None = None) -> None:
        self._samples = list(rec.telemetry)
        self._times = [sample.t for sample in self._samples]
        self._now = now
        self._period = period

    def __call__(self) -> protocol.Telemetry | None:
        moment, shift = self._now(), 0.0
        if self._period is not None and self._times and math.isfinite(moment):
            shift = max(0.0, (moment - self._times[0]) // self._period * self._period)
        index = bisect.bisect_right(self._times, moment - shift)
        if not index:
            return None
        sample = self._samples[index - 1]
        return replace(sample, t=sample.t + shift) if shift else sample


def period(rec: recording.Recording, gap_ms: float = 1000.0) -> float:
    """Kaydın bir turu, ms: ilk telemetriden (ya da kareden) son kareye, gap_ms arayla (art arda oynatma)."""
    assert rec.packets is not None
    times = [float(rec.packets.t_bridge[0]), float(rec.packets.t_bridge[-1])]
    if rec.telemetry:
        times.append(rec.telemetry[0].t)
    return max(times) - min(times) + gap_ms


def repeated(rec: recording.Recording, times: int, turn_ms: float) -> Iterator[Frame]:
    """Kaydı times kez art arda verir (uzun oynatma: güvenilirliğin ölçümü; KALITE, "2 saatlik kayıt oynatma"). Her
    turda karelerin anı turn_ms, numaraları kaydın paket sayısı kadar ileri kayar: zincirde her kare tektir. Turun
    sonunda drone kaydın başına "sıçrar"; zincir orada yeni parça başlatır, döngü kapama eski turlara bağlar."""
    assert rec.packets is not None
    count = len(rec.packets.t_bridge)
    for turn in range(times):
        for frame in RecordingSource(rec):
            yield replace(frame, t=frame.t + turn * turn_ms, index=frame.index + turn * count) if turn else frame


@dataclass(frozen=True)
class Summary:
    """Gerçek hızda oynatmanın özeti (izleme günlüğünden): ekran kartı yetişiyor mu."""

    seconds: float  # günlüğün kapsadığı süre
    keyframes: int
    mapped: int
    work_ms: tuple[float, float, float]  # bir anahtar karenin işlenmesi: ortanca, %95, en çok
    latency_ms: tuple[float, float, float]  # anahtar karenin haritaya girdiği andaki yaşı (bekleyiş + işlenme)
    queue_max: int  # sıranın en uzun hâli
    behind_s: float  # sıradaki karenin 2 s'den çok beklediği toplam süre (emniyetin "harita geride"si)
    rejected: dict[str, int]


def summarize(journal: Path) -> Summary:
    """Günlüğün satırlarından özet. Gecikme, haritaya yeni kare girdikten sonraki ilk satırdan okunur: o andaki
    haritanın yaşı, yeni karenin yaşıdır (en çok bir günlük aralığı kadar fazla). Haritanın yaşı tek başına gecikme
    değildir: dron havada dururken yeni anahtar kare gelmez, harita eskimeden yaşlanır."""
    rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines() if line.strip()]
    works = [r["work_ms"] for r in rows if r["work_ms"] is not None]
    latency = [
        r["map_age_ms"]
        for before, r in itertools.pairwise(rows)
        if r["mapped"] > before["mapped"] and r["map_age_ms"] is not None
    ]
    behind = sum(JOURNAL_PERIOD_S for r in rows if r["wait_ms"] is not None and r["wait_ms"] > 2000.0)

    def spread(values: list[float]) -> tuple[float, float, float]:
        if not values:
            return (math.nan,) * 3
        return float(np.median(values)), float(np.percentile(values, 95)), float(np.max(values))

    last = rows[-1] if rows else {}
    return Summary(
        seconds=len(rows) * JOURNAL_PERIOD_S,
        keyframes=last.get("keyframes", 0),
        mapped=last.get("mapped", 0),
        work_ms=spread(works),
        latency_ms=spread(latency),
        queue_max=max((r["queue"] for r in rows), default=0),
        behind_s=behind,
        rejected=last.get("rejected", {}),
    )


def measure(
    name: str,
    speed: float = 1.0,
    journal: Path | None = None,
    repeat: int = 1,
    watch: DataRecorder | None = None,
) -> tuple[Summary, Path]:
    """Ölçüm kipi: kaydı gerçek hızda (speed katı) oynatır, Nested'i ayrı süreçte çalıştırır; izleme günlüğünü yazar
    ve özetler. Günlük verilmezse data/analiz/istasyon/ altına (kendi kayıtlarımızdan çıkanlar depo dışında kalır).
    repeat: kayıt tek oturumda art arda kaç kez oynatılır (uzun oynatma). watch: haritalama sürecinin kaydı
    (kasif.visual; harita renkli kurulur): her anahtar karede istasyonun pozu ve haritası; kayıtta gerçek konum
    yok, çizimde kamera istasyonun pozundan bakar."""
    from kasif.engine_process import EngineProcess, NestedSpec  # ekran kartı süreci yalnız burada açılır

    paths = config.load()
    rec = recording.load(paths.recordings / name)
    camera, _ = recorded_camera(rec)
    suffix = "" if repeat == 1 else f"_x{repeat}"
    journal = journal or paths.recordings.parent / "analiz" / "istasyon" / f"{name}_izleme{suffix}.jsonl"
    turn = period(rec)
    pace = Pace(speed)
    engine = EngineProcess(NestedSpec(paths.models))
    engine.start()
    try:
        telemetry = RecordedTelemetry(rec, pace.now, turn if repeat > 1 else None)
        # ToF'suz eski kayıtta ölçek ve ilk bayrak yok: ilk anahtar kareler haritaya girsin (eski oynatmalar gibi)
        settings = Settings(tof=recorded_tof(rec), colors=watch is not None)
        station = Station(engine, pace.now, telemetry, camera, settings=settings)
        if watch is not None:
            if camera is None:
                raise ValueError(f"{name}: kamera bilgisi yok (kalibrasyon); görselleştirme çizilemez")
            station.watch = watch
            watch.begin(name, camera, STREAM_SIZE, lambda index, size: None)
        runner = Runner(station, pace.frames(repeated(rec, repeat, turn)), journal).start()
        runner.wait()
        runner.stop()
        if watch is not None and station.loops is not None:
            poses = station.loops.poses
            ids = [p.id for p in station.placements]
            seen = [poses.get(i, UNKNOWN_POSE) for i in ids]
            watch.end(ids, seen, station.loops, station.atlas, None, up=np.array(UP_NED), truth_known=False)
    finally:
        engine.close()
    return summarize(journal), journal
