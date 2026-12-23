"""Emniyet denetçisi (Faz 6b; docs/bilesenler/EMNIYET.md; KALITE "Emniyet"; karar 0011).

Canlı hattın durumuna (kasif.station.Status) ve haritanın sorgularına bakar; tehlikeyi sezince uyarır, otonom uçuşta
durdurur. Benzetme: direksiyon eğitmeni. Öğrenci (pilot) sürerken yalnız uyarır; ama ikinci fren pedalı ondadır: otonom
uçuşta "dur" komutunu o verir.

Düzeyler: tamam < uyarı < yavaşla < dur. Elle uçuşta düzey yalnız gösterilir: pilot karar verir, DJI'ın kendi
korumaları da sürer. Otonom uçuşta "yavaşla" hız sınırı, "dur" köprüye dur komutu demektir.

Kurallar ve eşikler (başlangıç değerleri; veriyle iyileştirilir; Thresholds):
- bağlantı: telemetri 0,5 s gecikirse uyarı; 1,5 s'de dur (köprünün bekçisi de o an sanal çubuğu bırakır);
- görüntü: 1 s kare gelmezse uyarı, 3 s'de dur;
- harita geride: sıradaki anahtar kare 2 s beklerse yavaşla, 5 s'de dur;
- konum: son bilinen yerden beri alınan yol (DJI hızının tümlevi) 1 m'yi aşarsa yavaşla, 2 m'de dur. Yol bilinmiyorsa
  5 s'de uyarı. Harita iş parçacığı durduysa dur. Önceden yol "o anki hız × geçen süre" sayılıyordu: bir süre duran
  drone kalkınca bir anda 60 cm ileride sanılıyor, "dur" geliyor, durunca tehlike kalkıyordu (ilk gerçek uçuş,
  2026-12-18);
- zincir: zincir koptuysa (canlı motor) harita yeniden bağlanana kadar durur: elle uyarı, otonomda dur;
- motor: pencere hata verdiyse uyarı (süreç kendini yeniden başlatır);
- karanlık: seçici karanlık kare reddettiyse uyarı;
- refleks: engel kuralının haritasız hâli. Son karenin kendi derinliğinde, gidilen yönde drone'un geçeceği koridorda
  yüzey varsa (durma yolu ve kareden beri alınan yol düşülür) aynı eşikler. Yer yanlış sanılırsa harita duvarı başka
  yerde gösterir; refleks drone'un gördüğüne bakar (şato, 2026-12-19: yer 2,9 m yanlıştı, drone duvarın dibine gitti);
- engel: durma yolunda (gecikme + fren) engel 0,5 m'den yakınsa yavaşla, 0,25 m'den yakınsa dur; yol bilinmeyen yere
  giriyorsa uyarı (bilinmeyen yer, yatay yolun ilerisinde ve uçuş yüksekliğinin ±0,3 m'sinde engel sayılır; durulan
  yerde ve yükselirken yalnız dolu küpler);
- alttaki boşluk: ToF 0,7 m'den alçaksa uyarı (DJI'ın refleks eşiği 0,5 m'ye 0,2 m pay); otonomda alçalma yasak;
- IMU: son üç anahtar karenin ikisinde yön denetimi tutmadıysa uyarı; otonomda dur;
- batarya: %20'de uyarı, %10'da dur;
- güven: son anahtar kare şüpheliyse uyarı.
Uçmuyorken (DJI "yerde" diyorsa) yalnız bağlantı ve batarya bakılır. Haritalama kapalıyken (pilotun düğmesi; kalkış
bitmeden de bekler) harita, konum ve engel kuralları işlemez: tek bir uyarı bunu söyler (2026-12-18)."""

from __future__ import annotations

import json
import math
import threading
import time
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import numpy.typing as npt

from kasif.advisor import Advice, Advisor
from kasif.mapping import FREE, OCCUPIED, UNKNOWN
from kasif.replay import NED_TO_UP
from kasif.station import Station, Status

LEVELS = ("tamam", "uyarı", "yavaşla", "dur")  # artan ağırlıkla
MANUAL, AUTONOMOUS = "elle", "otonom"
OFF_TEXT = {  # haritalama kapalıyken (Status.mapping) tek uyarı: konum ve engeller izlenmiyor
    "kapalı": "Haritalama kapalı: konum ve engeller izlenmiyor.",
    "bekliyor": "Haritalama kalkış bitince başlayacak: konum ve engeller henüz izlenmiyor.",
}

Floats = npt.NDArray[np.float64]
Query = Callable[[Floats], npt.NDArray[np.generic]]


class Clearance(Protocol):
    """Haritanın engel mesafesi sorgusu (kasif.station.Station.clearance); shore: bilinen bölgenin kıyısı da engel;
    band: kıyı yalnız noktanın yüksekliğinin ±band içinde."""

    def __call__(self, points: Floats, shore: bool = True, band: float | None = None) -> npt.NDArray[np.generic]: ...


@dataclass(frozen=True)
class Thresholds:
    """Kuralların eşikleri: başlangıç değerleri (sahibinin kuralı: eşikler veriyle iyileştirilir)."""

    telemetry_warn_ms: float = 500.0
    telemetry_stop_ms: float = 1500.0  # kasif.protocol.CLIENT_SILENCE_MS: köprünün bekçisi
    video_warn_ms: float = 1000.0
    video_stop_ms: float = 3000.0
    backlog_slow_ms: float = 2000.0
    backlog_stop_ms: float = 5000.0
    drift_slow_m: float = 1.0  # son bilinen yerden beri tahmini yol
    drift_stop_m: float = 2.0
    stale_warn_ms: float = 5000.0  # hız bilinmezken konumun yaşı
    obstacle_slow_m: float = 0.5
    obstacle_stop_m: float = 0.25
    shore_band_m: float = 0.3  # yolda bilinmeyenin kıyısı yalnız uçuş yüksekliğinin bu kadar altında ve üstünde engel:
    # dronun boyu ve DJI'ın konum tutmasının (OPTI) kendiliğinden inip çıkması için pay (sahibinin şartı, 2026-12-14;
    # OPTI ölçülünce ayarlanır). Dolu küpler her yönde sayılır.
    reaction_s: float = 1.0  # dur kararından drone'un frene başlamasına: hat gecikmesi + komutun yolu
    brake_mps2: float = 1.5  # temkinli fren ivmesi
    step_m: float = 0.2  # durma yolunun örnek aralığı
    floor_warn_m: float = 0.7  # DJI'ın refleks eşiği (0,5 m, ConfirmLandingHeight) + 0,2 m pay
    battery_warn: float = 20.0
    battery_stop: float = 10.0
    recent_ms: float = 2000.0  # karanlık ve dönüş gibi olaylar bu kadar süre gösterilir
    imu_window: int = 3  # son kaç anahtar karenin yön denetimine bakılır
    imu_count: int = 2  # ... kaçında tutmazsa IMU şüpheli
    slow_mps: float = 0.3  # "yavaşla"nın otonomdaki hız sınırı


@dataclass(frozen=True)
class Finding:
    """Tek bir kuralın bulgusu."""

    level: str  # "uyarı", "yavaşla" ya da "dur"
    code: str  # kısa ad: "bağlantı", "görüntü", "harita geride", "konum", "motor", "karanlık", "engel", "bilinmeyen",
    # "alçak", "imu", "batarya", "güven", "zincir"
    text: str  # pilota gösterilen cümle


@dataclass(frozen=True)
class Verdict:
    """Denetçinin kararı."""

    level: str  # bulguların en ağırı; bulgu yoksa "tamam"
    findings: tuple[Finding, ...]  # ağırdan hafife
    command: str | None  # otonomda "stop" (köprünün dur komutu); elle uçuşta hep None
    speed_mps: float | None  # otonomda hız sınırı ("yavaşla"); sınır yoksa None
    descend: bool  # otonomda alçalmaya izin var mı (zemine yakınken yok)


@dataclass
class Supervisor:
    """Durumdan karara. Önceki çağrılardan sayaçları hatırlar (karanlık kare, motor hatası, yön denetimi)."""

    mode: str = MANUAL
    limits: Thresholds = field(default_factory=Thresholds)
    _dark: tuple[int, float] = (0, -math.inf)  # (karanlık sayacı, son artışın anı)
    _errors: tuple[int, float] = (0, -math.inf)  # (motor hatası, son artışın anı)
    _mapped: int = 0
    _turns: deque[bool] = field(default_factory=deque)  # son anahtar karelerde yön denetimi tutmadı mı

    def check(
        self,
        status: Status,
        clearance: Clearance | None = None,
        state: Query | None = None,
        ahead: Callable[[Floats], float] | None = None,
    ) -> Verdict:
        """status: canlı hattın durumu; clearance ve state: haritanın sorguları (kasif.station.Station.clearance ve
        state; doğu, kuzey, yukarı); ahead: son karenin gidilen yönde gördüğü uzaklık (Station.ahead). Sorgular
        verilmezse engel ve refleks kuralları atlanır."""
        self._remember(status)
        found = self._link(status) + self._battery(status)
        sample = status.telemetry
        if sample is None or sample.flying is not False:
            found += self._below(status)
            if status.mapping != "açık":  # pilot haritalamayı kapattı ya da kalkış bitmedi: harita ve konum izlenmiyor
                found.append(Finding("uyarı", "harita kapalı", OFF_TEXT[status.mapping]))
            else:
                found += self._mapping(status) + self._place(status) + self._recent(status)
                if clearance is not None and state is not None:
                    found += self._obstacles(status, clearance, state)
                if ahead is not None:
                    found += self._reflex(status, ahead)
        found.sort(key=lambda f: -LEVELS.index(f.level))
        level = found[0].level if found else "tamam"
        autonomous = self.mode == AUTONOMOUS
        low = any(f.code == "alçak" for f in found)
        return Verdict(
            level=level,
            findings=tuple(found),
            command="stop" if autonomous and level == "dur" else None,
            speed_mps=self.limits.slow_mps if autonomous and level == "yavaşla" else None,
            descend=not (autonomous and low),
        )

    def _remember(self, status: Status) -> None:
        dark = status.rejected.get("karanlık", 0)
        if dark > self._dark[0]:
            self._dark = (dark, status.t)
        if status.engine_errors > self._errors[0]:
            self._errors = (status.engine_errors, status.t)
        if status.mapped > self._mapped:
            self._mapped = status.mapped
            self._turns.append("yön" in status.problems)
            while len(self._turns) > self.limits.imu_window:
                self._turns.popleft()

    def _link(self, status: Status) -> list[Finding]:
        lim = self.limits
        age = status.telemetry_age_ms
        if age > lim.telemetry_stop_ms:
            return [Finding("dur", "bağlantı", f"Bağlantı koptu: telemetri {_seconds(age)} gelmiyor.")]
        if age > lim.telemetry_warn_ms:
            return [Finding("uyarı", "bağlantı", f"Telemetri gecikiyor ({_seconds(age)}).")]
        return []

    def _battery(self, status: Status) -> list[Finding]:
        battery = None if status.telemetry is None else status.telemetry.battery
        if battery is None:
            return []
        if battery <= self.limits.battery_stop:
            return [Finding("dur", "batarya", f"Batarya %{battery:.0f}: in.")]
        if battery <= self.limits.battery_warn:
            return [Finding("uyarı", "batarya", f"Batarya %{battery:.0f}: dönüşü düşün.")]
        return []

    def _mapping(self, status: Status) -> list[Finding]:
        lim = self.limits
        found = []
        if status.error is not None:
            found.append(Finding("dur", "konum", f"Harita durdu ({status.error}); konum ve engeller bilinmiyor."))
        if status.frame_age_ms > lim.video_stop_ms:
            found.append(Finding("dur", "görüntü", f"Görüntü gelmiyor ({_seconds(status.frame_age_ms)})."))
        elif status.frame_age_ms > lim.video_warn_ms:
            found.append(Finding("uyarı", "görüntü", f"Görüntü gecikiyor ({_seconds(status.frame_age_ms)})."))
        if status.wait_ms > lim.backlog_stop_ms:
            found.append(Finding("dur", "harita geride", f"Harita {_seconds(status.wait_ms)} geride."))
        elif status.wait_ms > lim.backlog_slow_ms:
            found.append(Finding("yavaşla", "harita geride", f"Harita {_seconds(status.wait_ms)} geride: yavaşla."))
        return found

    def _place(self, status: Status) -> list[Finding]:
        """Konumun yaşı: son bilinen yerden beri ne kadar yol alınmış olabilir."""
        lim = self.limits
        if status.mapped == 0 or status.segments == 0:
            return []  # henüz harita yok: kalkışın ilk anları ya da pilot yeni harita başlattı
        if status.position is None:
            level = "dur" if self.mode == AUTONOMOUS else "uyarı"
            return [Finding(level, "konum", "Konum bilinmiyor: zincir haritaya bağlanamadı.")]
        found = []
        if status.paused:
            level = "dur" if self.mode == AUTONOMOUS else "uyarı"
            found.append(Finding(level, "zincir", "Zincir koptu, harita durdu: son bilinen yere doğru yavaşça bak."))
        road = status.moved_m
        if road is None:
            if status.lost_ms > lim.stale_warn_ms:
                found.append(Finding("uyarı", "konum", f"Konum {_seconds(status.lost_ms)} önce bilindi."))
        elif road > lim.drift_stop_m:
            found.append(Finding("dur", "konum", f"Konum kayboldu: son bilinen yerden beri ~{road:.1f} m gidildi."))
        elif road > lim.drift_slow_m:
            found.append(Finding("yavaşla", "konum", f"Konum eskiyor (~{road:.1f} m): yavaşla."))
        if status.verdict == "şüpheli":
            found.append(Finding("uyarı", "güven", "Son bakışın yeri şüpheli: haritaya girmedi."))
        return found

    def _recent(self, status: Status) -> list[Finding]:
        lim = self.limits
        found = []
        if status.t - self._dark[1] <= lim.recent_ms:
            found.append(Finding("uyarı", "karanlık", "Karanlık: görüntü haritaya girmiyor; ışığı artır."))
        if status.t - self._errors[1] <= lim.recent_ms:
            found.append(Finding("uyarı", "motor", "Derinlik motoru hata verdi; yeniden başlıyor."))
        if sum(self._turns) >= lim.imu_count:
            level = "dur" if self.mode == AUTONOMOUS else "uyarı"
            found.append(Finding(level, "imu", "IMU şüpheli: görüntünün dönüşü pusula ve gimbale uymuyor."))
        return found

    def _below(self, status: Status) -> list[Finding]:
        tof = None if status.telemetry is None else status.telemetry.tof
        if tof is not None and tof < self.limits.floor_warn_m:
            return [Finding("uyarı", "alçak", f"Zemine {tof:.1f} m: DJI 0,5 m'de alçalmayı durdurur.")]
        return []

    def _obstacles(self, status: Status, clearance: Clearance, state: Query) -> list[Finding]:
        """Durma yolunda (braking) en yakın engel. Bilinmeyen yer ancak oraya gidilirse tehlike: bilinen bölgenin kıyısı
        yalnız yolun ilerisinde ve uçuş yüksekliğinin ±shore_band_m'sinde engel sayılır (giderken kamera önün üstünü
        görmez; kıyı her yönde sayılınca drone yeni bir bölgeye girerken dur-kalk yapıyordu, simülasyon 2026-12-14);
        durulan yerde yalnız dolu kutular. Kamera yalnız önünü gördüğü için yerinde dönen drone gördüğü bölgenin
        kıyısında durur (arkası görülmedi); kıyı orada engel sayılsaydı otopilot hiç ilerleyemezdi. İleti, en yakın şey
        dolu kutu değilse "görülmemiş yer" der: üçüncü uçuşta pencere üç kez "Engel 0.22 m" yazdı, en yakın dolu kutu
        0,66–0,78 m'deydi (2026-12-20). Görülmemiş yere yalnız yatay gidişte, drone'un şimdiki yüksekliğinde bakılır:
        kamera tam üstünü görmez, yükselen drone'un üstü hep görülmemiştir. Çıkacağı yüksekliğin görülmüş olmasını
        planlayıcı sağlar (planner.survey). Dikey hız da yola katılınca, kendiliğinden alçalıp eski yerine çıkan drone
        bile duruyordu (simülasyon, 2026-12-23: bir keşifte 9 kez)."""
        if status.position is None:
            return []
        lim, velocity, here = self.limits, _velocity(status), np.array(status.position)
        if velocity is not None and status.telemetry is not None and status.telemetry.tof is not None:
            velocity[2] = max(velocity[2], 0.0)  # alçalırken altı ToF izler (_below); kamera tam altını hiç görmez
        points = braking(here, velocity, lim)
        flat = braking(here, None if velocity is None else velocity * np.array([1.0, 1.0, 0.0]), lim)
        road, ahead = np.concatenate([points, flat]), slice(1, len(points))
        kinds = np.asarray(state(road))
        if np.any(kinds[: len(points)] == OCCUPIED):
            return [Finding("dur", "engel", "Yolda engel var.")]
        free = kinds == FREE
        solid = np.asarray(clearance(road, shore=False), dtype=np.float64)
        distance = np.concatenate([solid[: len(points)], room(flat, clearance, lim)])
        nearest = float(distance[free].min()) if free.any() else math.inf
        found = []
        if nearest < lim.obstacle_slow_m:
            what = "Engel" if float(solid[free].min()) <= nearest + 0.01 else "Görülmemiş yer"
            level = "dur" if nearest < lim.obstacle_stop_m else "yavaşla"
            found.append(Finding(level, "engel", f"{what} {nearest:.2f} m'de: {level}."))
        if np.any(kinds[ahead] == UNKNOWN):
            found.append(Finding("uyarı", "bilinmeyen", "Gidilen yer haritada bilinmiyor: önce oraya bak."))
        return found

    def _reflex(self, status: Status, ahead: Callable[[Floats], float]) -> list[Finding]:
        """Son karenin gidilen yönde gördüğü yüzey, durma yolu düşülünce eşiklerden yakın mı (modülün başında)."""
        lim, velocity = self.limits, _velocity(status)
        if velocity is None or float(np.linalg.norm(velocity)) <= 0.1:  # duruyor (0,1: DJI hızının adımı)
            return []
        left = ahead(velocity) - _reach(float(np.linalg.norm(velocity)), lim)
        if left < lim.obstacle_stop_m:
            return [Finding("dur", "engel", "Son karede gidilen yönde çok yakın bir yüzey var: dur.")]
        if left < lim.obstacle_slow_m:
            return [Finding("yavaşla", "engel", "Son karede gidilen yönde yakın bir yüzey var: yavaşla.")]
        return []


def _velocity(status: Status) -> Floats | None:
    """DJI'ın hızı haritanın eksenlerinde (doğu, kuzey, yukarı), m/s; bilinmiyorsa None."""
    sample = status.telemetry
    if sample is None or sample.velocity is None:
        return None
    return np.asarray(NED_TO_UP @ np.array(sample.velocity, dtype=np.float64))


def room(road: Floats, clearance: Clearance, limits: Thresholds) -> Floats:
    """Durma yolunun her noktasında en yakın engele uzaklık: durulan yerde (ilk nokta) yalnız dolu kutular, ilerisinde
    uçuş yüksekliğinin ±shore_band_m'sindeki kıyı da engel. Emniyet de otopilot da (yola çıkmadan) bunu sorar."""
    out = np.array(clearance(road, band=limits.shore_band_m), dtype=np.float64)
    out[0] = np.asarray(clearance(road[:1], shore=False), dtype=np.float64)[0]
    return out


def braking(here: Floats, velocity: Floats | None, limits: Thresholds) -> Floats:
    """Durma yolunun noktaları (N, 3), ilki here: bu hızla giderken "dur" denirse tepki süresi ve frenle durana kadar
    geçilecek yer. Yavaşsa (0,1 m/s: DJI hızının adımı) yalnız here."""
    speed = 0.0 if velocity is None else float(np.linalg.norm(velocity))
    if velocity is None or speed <= 0.1:
        return here.reshape(1, 3)
    steps = np.arange(0.0, _reach(speed, limits) + limits.step_m, limits.step_m)
    out: Floats = here + velocity / speed * steps[:, None]
    return out


def _reach(speed: float, limits: Thresholds) -> float:
    """ "Dur"dan durana dek yol, m: tepki süresi ve fren."""
    return speed * limits.reaction_s + speed**2 / (2.0 * limits.brake_mps2)


def _seconds(ms: float) -> str:
    return "çok uzun süredir" if math.isinf(ms) else f"{ms / 1000.0:.1f} s"


PERIOD_S = 0.1  # bekçi saniyede 10 kez bakar (telemetri de 10 Hz)
RETRY_S = 1.0  # yollanamayan dur komutu (köprü bağlı değil) bu aralıkla yeniden denenir


class Watch:
    """Emniyet denetçisini ve pilot öğütlerini canlı hatta, arayüzden bağımsız bir iş parçacığında 10 Hz çalıştırır:
    pencere donsa ya da kapansa da emniyet sürer. Son durumu, kararı ve öğütleri tutar (latest). Otonomda "dur" kararı
    çıkınca köprüye bir kez dur komutu yollar (command; ör. LiveSource.command); karar düzelip yeniden "dur" olursa
    yeniden yollar. Komut yollanamadıysa (köprü bağlı değil; command None döndürür) tehlike sürdükçe her saniye yeniden
    dener: bağlantı dönünce ilk iş dur komutu gider. Kopukluk boyunca drone'u köprünün bekçisi durdurur (KOPRU.md)."""

    def __init__(
        self,
        station: Station,
        supervisor: Supervisor | None = None,
        advisor: Advisor | None = None,
        command: Callable[[str, dict[str, Any]], object] | None = None,
        period_s: float = PERIOD_S,
        helpers: Sequence[Callable[[Status], list[Advice]]] = (),
        journal: Path | None = None,
    ) -> None:
        """helpers: her bakışta durumla çağrılan yardımcılar (ör. fark kalibrasyonunun taraması, kasif.sweep); öğütleri
        pilot öğütlerine eklenir. journal: karar günlüğü (JSON satırları); karar, bulgular ya da öğütler değiştikçe bir
        satır (uçuştan sonra emniyetin ne zaman ne dediği incelensin)."""
        self.station = station
        self._helpers = list(helpers)
        self.supervisor = supervisor or Supervisor()
        self.advisor = advisor or Advisor()
        self._command = command
        self._period_s = period_s
        self.latest: tuple[Status, Verdict, list[Advice]] | None = None
        self.stops = 0  # yollanan dur komutu
        self.error: str | None = None  # denetçinin kendi hatası (o an karar "dur")
        self._journal = journal
        self._logged: tuple[Any, ...] | None = None  # günlüğe son yazılan karar (düzey, bulgular, öğütler)
        self._stopping = False  # bu tehlikenin dur komutu köprüye verildi
        self._tried_at = -math.inf  # dur komutunun son denendiği an (monotonic, s)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="kasif-emniyet", daemon=True)

    def start(self) -> Watch:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5.0)

    def check(self) -> tuple[Status, Verdict, list[Advice]]:
        """Bir bakış: durum, karar, öğütler; gerekirse dur komutu."""
        status = self.station.status()
        try:
            verdict = self.supervisor.check(status, self.station.clearance, self.station.state, self.station.ahead)
            self.error = None
        except Exception as error:  # denetçi bakamıyorsa güvenli taraf: dur
            self.error = f"{type(error).__name__}: {error}"
            finding = Finding("dur", "denetçi", f"Emniyet denetçisi bakamıyor ({self.error}).")
            stop = "stop" if self.supervisor.mode == AUTONOMOUS else None
            verdict = Verdict("dur", (finding,), stop, None, self.supervisor.mode != AUTONOMOUS)
        advice = self.advisor.advise(status, autonomous=self.supervisor.mode == AUTONOMOUS)
        for helper in self._helpers:
            advice += helper(status)
        if verdict.command != "stop":
            self._stopping, self._tried_at = False, -math.inf
        elif not self._stopping and self._command is not None:
            moment = time.monotonic()
            if moment - self._tried_at >= RETRY_S:  # kopuklukta her bakışta denenip günlüğü doldurmasın
                self._tried_at = moment
                self._stopping = self._command("stop", {}) is not None
                self.stops += self._stopping
        self.latest = (status, verdict, advice)
        self._log(status, verdict, advice)
        return self.latest

    def _log(self, status: Status, verdict: Verdict, advice: list[Advice]) -> None:
        if self._journal is None:
            return
        key = (verdict.level, [(f.level, f.code) for f in verdict.findings], [a.code for a in advice], self.stops)
        if key == self._logged:
            return
        self._logged = key
        row = {
            "t": status.t,
            "level": verdict.level,
            "findings": [[f.level, f.code, f.text] for f in verdict.findings],
            "advice": [[a.code, a.text] for a in advice],
            "command": verdict.command,
            "stops": self.stops,
        }
        with self._journal.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _run(self) -> None:
        while not self._stop.wait(self._period_s):
            self.check()
