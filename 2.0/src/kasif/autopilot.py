"""Otopilot, 360 kipi: bir durakta tarama (Faz 7b; docs/bilesenler/OTOPILOT.md; docs/OTONOMI_PLANI.md).

Drone yerinde durur, sekiz yöne (45°'de bir, saat yönünde) döner, her yönde gimballe üç bakış alır: aşağı (−35°), düz
(0°), yukarı (+20°). Bakışlar yılan düzeninde: bir yönde aşağıdan yukarıya, sonrakinde yukarıdan aşağıya; yönler arası
dönüş aynı bakışta ve yavaş yapılır. Böylece ardışık anahtar kareler hep ortak bir görüş paylaşır (sıçrama kuralı,
kasif.chain) ve zincir kopmaz. Tarama ilk bakışa dönerek biter: aynı yer yeniden görülür, küçük bir döngü kapanır.

Benzetme: karanlık bir odada durup el feneriyle dört bir yana bakmak; feneri bir yönde aşağıdan yukarı, sonrakinde
yukarıdan aşağı gezdirmek.

Kalkış ve iniş (sahibinin isteği, 2026-12-23):
- Drone yerdeyken başlatılırsa otopilot önce kalkar (_takeoff). Kalkışı DJI yapar (~1 m'ye çıkar); havada durunca ve
  kalkıştaki gimbal taraması (kasif.sweep) bitince görev o yükseklikte başlar.
- Kendisi kalktıysa kendisi iner (_land): yalnız başladığı yere döndüyse ve altında zemin varsa. Başka her bitişte
  (pilot devraldı, emniyet durdurdu, bağlantı koptu, dönülemedi) drone havada kalır, inişe pilot karar verir.

Nasıl uçar:
- Önce ölçek bakışı (_settle; sahibinin kararı, 2026-12-17): ölçek ToF'la doğrulanmadıysa harita çizilmez; drone
  aşağı bakıp taramanın yönlerinde döner, doğrulanınca tarama başlar.
- Sanal çubuk (kasif.live.LiveSource.stick) saniyede 10 kez yollanır: yalnız dönüş hızı; yatay ve dikey hız sıfır.
  Durağı drone'un kendi konum tutması tutar (DJI'ın görsel konumlama sistemi). Köprünün bekçisi 0,5 s çubuk gelmezse
  drone'u durdurur.
- Dönüş hızı yöne kalan açıyla orantılı, en çok turn_dps (TURN_DPS; sahibinin sınırı 30°/s, analiz koşuları sınırın
  içinde değiştirebilir); kare seçici dönerken 15°'de bir kare alır. Gimbal komutla döner (köprü 1 s'de). Her
  bakışta DWELL_S beklenir: seçici o bakışın karesini alır.
- Harita geride kalırsa beklenir: sırada QUEUE_MAX'tan çok kare varken sonraki bakışa geçilmez; tarama sıra boşalınca
  biter.
- Yüksekliği otopilot tutar (_climb): tuttuğu yükseklikten ayrılınca çubukla geri çıkar ya da iner. DJI'a bırakılınca
  drone masa kenarında 20–30 cm alçalıp öyle kalıyordu; sahibi ikinci akşam iki kez bu yüzden devraldı (2026-12-19).
- Zeminle tavanın (altındaki eşyayla üstündeki avizenin) ortasında uçar: planlayıcının yolu her parçanın yüksekliğini de
  söyler; drone parçanın başında durur, o yüksekliğe çıkar ya da iner (_shift), sonra gider (sahibinin kuralı,
  2026-12-23).
- Giderken sabit ve yavaş (CRUISE_MPS); hız bir anda değil RAMP_MPS2 ivmesiyle değişir (_ease). Harita geride kalırsa
  durmaz, yavaşlar (_pace). Önündeki yol kapanırsa (_blocked) hiç gitmeden yeniden planlar. İlk gerçek uçuşta
  (2026-12-18) hız 0,3 ile 0 arasında gidip geliyordu: emniyet giderken "dur" diyor, durunca "tamam" diyor, otopilot
  aynı yere yeniden gidiyordu (sahibi: "%100 gaz veriyor … ardından %0'a çekiyor").
- Yerini bilmeden gitmez: son bakışın yeri tutmadıysa (şüpheli) durur, aynı yere yeniden bakar (_again).

Emniyet (kasif.safety.Watch; otopilot uçarken denetçi otonom kipte):
- "dur": çubuk sıfır, tarama bekler; STOP_S'de düzelmezse otopilot bırakır. Yalnız engel yüzündense geldiği yoldan
  yavaşça geri çekilir (_retreat): geçtiği yerin boş olduğu kesin. Yalnız zincir koptuysa ("zincir"): drone
  son bilinen anahtar karenin yönüne ve eğimine yavaşça döner, döngü kapamanın tanımasıyla yeniden bağlanmayı RELINK_S
  bekler; bağlanmazsa otopilot bırakır (zincir ilkesi; OTONOMI_PLANI). Yalnız IMU şüpheliyse ("imu") IMU sınanır
  (_probe, _resume): beklemek çözmez, drone dururken yeni kare gelmez. "yavaşla": dönüş yarı hızda.
- Pilot çubuklara dokunursa (PILOT_STICK) ya da DJI sanal çubuğu kapatırsa (kumandada Duraklat, eve dönüş, düşük pil;
  dropped) otopilot hemen bırakır. Telemetri eskiyse çubuk sıfır.
- Bırakırken: çubuk sıfır, sanal çubuk kapanır (kumanda drone'u yeniden yönetir), denetçi elle kipe döner."""

from __future__ import annotations

import functools
import itertools
import json
import logging
import math
import re
import threading
import time
from collections import Counter
from collections.abc import Callable, Generator, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from kasif import planner, protocol
from kasif.mapping import UNKNOWN
from kasif.safety import AUTONOMOUS, MANUAL, Verdict, Watch, braking, room
from kasif.scale import TOF_RANGE_M
from kasif.station import DOUBTFUL, Station, Status
from kasif.sweep import HOLD_MS, SETTLE_MS

PITCHES = (-35.0, 0.0, 20.0)  # aşağı (−30…−45°), düz, yukarı (sahibinin kararı: +20°, pervane görüntüye girmiyor)
OUTDOOR_PITCHES = (-35.0, -10.0)  # açık alanda (GPS varken) yukarı bakılmaz: +20° ve +10° çoğunlukla gök görüyor,
# zincir orada kopuyor (bahçe, Nested'le: 33 karede 4 ve 2 kopma; böyle hiç; 2026-12-20)
LID_SHARE = 0.3  # drone'un çevresinde, hemen üstündeki bandın bu kadarı görülmediyse BAND_M alçalınır (_lower)
HEADINGS = 8  # 45°'de bir yön
TURN_DPS = 20.0  # dönüş hızı; seçici 30°/s'den hızlı dönerken kare almaz
TURN_LIMIT_DPS = 30.0  # sahibinin sınırı
TURN_GAIN = 2.0  # dönüş hızı = kalan açı × bu (1/s): yöne yaklaşınca yavaşlar, aşmadan durur
HEADING_TOL_DEG = 2.0  # yöne bu kadar yaklaşınca varılmış sayılır
TURN_SLACK_S = 5.0  # dönüş, kalan açının en yüksek hızla süresinin 2 katı ("yavaşla" yarı hız) + bu kadar etkin sürede
# bitmezse drone dönmüyor sayılır (StuckError): otopilot bırakır. "Dur"da beklenen süre sayılmaz
PITCH_TOL_DEG = 2.0
AIM_S = 3.0  # gimbal bu sürede açıya varmazsa beklenmez (komut yollanamamış olabilir)
AIM_STEP_DEG = 40.0  # eğim bundan çok değişecekse yarı yolda da bakılır: 45°'yi aşan sıçramada zincir kopar
DOUBTS = 3  # giderken yeri tutmayan (şüpheli) bakış bu kadar kez yinelenir; yine tutmazsa yol bırakılır
DWELL_S = 1.0  # her bakışta bekleme: görüntünün gecikmesi (~0,1 s) + seçicinin en net kareyi seçmesi (0,4 s) + pay
KEYFRAME_S = 2.0  # bakışta kare alınmadıysa seçiciden istenir ve en çok bu kadar beklenir
KEY_TOL_DEG = 5.0  # son anahtar kare şimdiki bakıştan bu kadar uzaktaysa bu bakışta alınmamış sayılır
QUEUE_MAX = 1  # sırada bundan çok anahtar kare varken sonraki bakışa geçilmez
ENABLE_S = 3.0  # sanal çubuğun açılması için köprünün yanıtı bu kadar beklenir
LET_GO_S = 1.0  # kalkış ve inişten önce sanal çubuğun kapanması en çok bu kadar beklenir
SWEEP_S = (SETTLE_MS + HOLD_MS) / 1000.0 + 1.5  # kalkıştan sonra gimbal taraması bu sürede biter ve gimbal geri döner
TAKEOFF_S = 30.0  # kalkış bu sürede bitmezse otopilot bırakır (gerçekte komuttan 3,5 s sonra havada duruyor)
LAND_S = 40.0  # iniş de (gerçekte 1,3 m'den 8 s)
LOW_M, LAUNCH_M = 1.0, 1.2  # kendi kalkışı bunun altında bittiyse drone eşyaların arasındadır; ilk taramadan sonra
# olduğu yerde DJI'ın kalkışının çoğunlukla bittiği yüksekliğe çıkar. Tam üstünü göremez: pilot "üstü açık" demişti
REFUSAL_S = 1.0  # DJI kalkışı reddedince nedeni ayrı bir olayda gelir: bu kadar beklenir
REFUSALS = {  # DJI kalkışa neden izin vermiyor: bilinen nedenler (ötekiler DJI'ın adıyla yazılır)
    "BACKUP_COMMUNICATE_FAIL": "GPS zayıf. İç mekânda U ile GPS'siz kalkışa izin ver.",
    "SIMULATOR_MODE": "DJI'ın simülatörü açık kalmış. Drone'u kapatıp aç.",
    "SIMULATOR_STARTED": "DJI'ın simülatörü açık kalmış. Drone'u kapatıp aç.",
    "ATTITUDE_ABNORMAL": "drone eğik duruyor. Düz bir yere koy.",
    "MISSING_PROPELLER": "pervane takılı değil.",
}
DROP_GRACE_S = 1.0  # açıldıktan sonra bu kadar süre telemetrinin "kapalı"sına bakılmaz (yoldaki eski örnek)
PERIOD_S = 0.1  # çubuk saniyede 10 kez (köprünün bekçisi 0,5 s)
TELEMETRY_STALE_MS = 1000.0  # telemetri bundan eskiyse çubuk sıfır
PILOT_STICK = 0.15  # kumanda çubuğu bundan çok itilirse pilot devralır (DJI'ın ölü bölgesi 0,05); köprüde de aynı
BLIND = "kumandanın çubukları görünmüyor, devralma çalışmazdı: bir çubuğu oynatıp yeniden dene"
CUT = "telefonla bağlantı koptu: drone havada bekliyor; aynı kiple yeniden başlatınca kaldığı yerden sürer"
RELINK_S = 90.0  # zincir koptuktan sonra yeniden bağlanma için beklenen süre
STOP_S = 30.0  # emniyetin "dur"u (zincir dışı) bu kadar sürerse otopilot bırakır, pilot devralır
DETAIL_PITCH = -30.0  # yüzey turunda her yönde iki bakış: aşağı (zemin ve eşyalar), sonra düz (duvar)
DETAIL_LOOKS = 2  # bu kadar bakışta da yüzeyi çıkmayan yer (cam, siyah eşya) eksik sayılmaz
KNOWN_SHARE = 0.2  # görüş alanının bundan azı yeni yer gösterecekse keşfin ilk taramasında o bakış atlanır
SWEEP_DEG = 20.0  # geri bakışta yön bu kadar sağa ve sola gezdirilir: seçici 15°'de bir kare alır, döngü aranır
PROBE_PITCH = PITCHES[0]  # IMU sınaması aşağı bakışta: orada Nested'in yön hatası hiçbir kaynakta 5°'yi aşmadı
RELOOK_PITCH = 10.0  # sınama geçince tavana bu eğimde bir kez yeniden bakılır (sahibinin kararı, 2026-12-16)
CRUISE_MPS = planner.SPEED_MPS  # giderken sabit hız
RAMP_MPS2 = 0.2  # yatay hız bu ivmeyle değişir: seyir hızına 1 s'de çıkar
RAMP_DPS2 = 40.0  # dönüş hızı da: TURN_GAIN'in en sert yavaşlaması kadar, yönü aşırtmaz
TRAVEL_PITCH = -15.0  # giderken gimbal: önü ve yeri görsün
FACE_DEG = 15.0  # gidilecek yöne bundan uzaksa önce yerinde dönülür (kamera hep gidilen yere baksın)
ARRIVE_M = 0.15  # yol noktasının hizasına bu kadar kalınca (ya da geçilince) varılmış sayılır
RETURN_TRIES = 5  # başlangıca dönerken yol kapanırsa kapanan yer atlanıp bu kadar kez yeniden planlanır
SHUT_AHEAD_M = 0.4  # yol kapalı bulununca kapanan yer drone'un bu kadar önünde sayılır (denetlenen yolun ucu)
END_M = 0.5  # yolun sonuna bu kadar kala önü kapanırsa varılmış sayılır: bakılacak yer zaten önünde, bilinmeyen
AIM_M = 0.6  # yol çizgisinin en az bu kadar ilerisine nişan alınır: noktanın dibinde burun sağa sola dönmez
SLOW_GAIN = 0.8  # yaklaşırken hız = kalan yol × bu (1/s), en çok CRUISE_MPS
MARGIN_M = 0.1  # yol, emniyetin "dur" eşiğinden bu kadar önce kapanmış sayılır: otopilot emniyeti beklemeden durur
BOLD_MARGIN_M = 0.03  # ... brave'de: 1 m'lik geçidin ortasında iki yan 0,35–0,45 m'dir
LEVEL_TOL_M = 0.07  # yükseklik farkı bunu aşınca düzeltilir (altimetrenin adımı 0,1 m)
LEVEL_GAIN, LEVEL_MPS = 1.0, 0.2  # düzeltme hızı = fark × kazanç (1/s), en çok bu
LEVEL_S = 0.5  # fark bu sürede süzülür: altimetre iki basamak arasında gidip gelir
SANK_M = 0.15  # bundan çok ayrılma günlüğe yazılır
SLOPE_M = 0.3  # alttaki yüzey bundan az değişiyorsa zeminin eğimidir, drone onu izler; bir anda çok değişirse eşyadır
FURNITURE_M = 1.0  # bir anda bundan çok alçalan yüzey eşyanın kenarı değil uçurumdur: zemin sayılmaz
SLOPE_SHARE = 0.05  # zeminin izlenmesi: her adımda farkın bu kadarı (~2 s'de yetişir)
TRAIL_M = 0.1  # geçilen yol bu aralıkla hatırlanır (geri çekilme)
RETREAT_M = 1.0  # en çok bu kadar geri çekilir
RETREAT_MPS = 0.1  # ... bu hızla
RETREAT_S = 15.0  # ... ve en çok bu sürede
FULL, CURIOUS = "360", "curious"  # keşfin kipleri (sahibinin kararı, 2026-12-13)
BRAVE = "brave"  # haritayı tamamlamak için geri dönmez, en uzağa götüren açıklığa gider (sahibinin isteği, 2026-12-20)
HOLD = (0.0, 0.0, 0.0, 0.0)

Sticks = tuple[float, float, float, float]  # ileri, sağ, yukarı (m/s), dönüş (°/s); gövde ekseninde

log = logging.getLogger(__name__)


@dataclass
class Memory:
    """Keşfin haritaya bağlı hafızası: aynı haritada yeniden başlatılan keşif bildiklerini unutmaz (kasif.session.Pilot
    saklar)."""

    attempts: Counter[planner.Cell] = field(default_factory=Counter)  # hücre kaç bakışta bilinmeyen kaldı (cam)
    tried: Counter[planner.Cell] = field(default_factory=Counter)  # yüzey turunda kaç kez bakıldı
    visited: list[planner.Point] = field(default_factory=list)  # tam taramanın yapıldığı yerler
    home: tuple[float, float, float] | None = None  # başlangıç; bağlantı kopunca yarım kalan keşif oraya döner
    launched: bool = False  # başlangıca otopilot kendisi kalktı: dönünce iner


class StuckError(Exception):
    """Drone komuta uymuyor (ör. dönüş bitmedi): otopilot nedeniyle bırakır, kumanda yönetir."""


class Link(Protocol):
    """Köprüye giden yol (kasif.live.LiveSource)."""

    last_telemetry: protocol.Telemetry | None
    acks: dict[int, dict[str, Any]]
    refusal: tuple[float, str] | None  # DJI'ın kalkışa son izin vermeyişi: (an, neden)

    def stick(self, forward: float, right: float, up: float, yaw_rate: float) -> bool: ...

    def command(self, name: str, args: dict[str, Any]) -> int | None: ...


def touched(sample: protocol.Telemetry | None) -> bool:
    """Pilot kumandanın çubuğuna dokundu mu (|çubuk| > PILOT_STICK)? Otopilot da klavye de (manual) o an bırakır."""
    return sample is not None and sample.sticks is not None and max(map(abs, sample.sticks)) > PILOT_STICK


def blind(sample: protocol.Telemetry | None) -> bool:
    """Kumandanın çubukları telemetride yok (DJI daha hiç bildirmedi): pilotun devralması görülmezdi. Böyleyken ne
    otopilot ne klavye sanal çubuğu açar."""
    return sample is None or sample.sticks is None


def dropped(sample: protocol.Telemetry | None) -> bool:
    """DJI sanal çubuğu kapattı mı: pilot kumandada Duraklat'a bastı, eve dönüş ya da düşük pil. Köprü bunu telemetride
    söyler (vs.on); bilinmiyorsa hayır."""
    state = None if sample is None else sample.raw.get("vs")
    return isinstance(state, dict) and state.get("on") is False


def answer(link: Link, number: int | None, wait_s: float = ENABLE_S) -> str | None:
    """Yollanan komutun yanıtını en çok wait_s bekler (otopilot ve klavye): olduysa None, olmadıysa nedeni."""
    if number is None:
        return "köprü bağlı değil"
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        ack = link.acks.get(number)
        if ack is not None:
            return None if ack.get("ok") else reason(ack.get("err"))
        time.sleep(0.05)
    return "köprü yanıt vermedi"


def reason(error: object) -> str:
    """DJI'ın hata metninden (ErrorImp{errorType='CORE', errorCode='…', innerCode='…', description='…', …}) pilota
    kısa neden: açıklaması varsa o, yoksa iç kodu."""
    text = str(error or "köprü reddetti")
    fields = dict(re.findall(r"(\w+)='([^']*)'", text))
    known = (fields.get(name) for name in ("description", "innerCode", "errorCode"))
    return next((value for value in known if value not in (None, "", "null")), text)


def views(start_deg: float, headings: int = HEADINGS, pitches: Sequence[float] = PITCHES) -> list[tuple[float, float]]:
    """Bir duraktaki bakışlar, sırasıyla: (yön, gimbal eğimi). Yılan düzeni; son bakış ilk bakışın tekrarı (döngü)."""
    out: list[tuple[float, float]] = []
    for k in range(headings):
        order = pitches if k % 2 == 0 else tuple(reversed(pitches))
        out += [((start_deg + k * 360.0 / headings) % 360.0, pitch) for pitch in order]
    return [*out, out[0]] if headings % 2 == 0 else out  # tek sayıda yönde son bakış ilkinin eğiminde bitmez


class Autopilot:
    """Bir durakta 360 tarama. start ile kendi iş parçacığında uçar; done dolunca result nedeni söyler ("bitti" ya da
    bırakış nedeni). journal: olay günlüğü (JSON satırları)."""

    def __init__(
        self,
        station: Station,
        watch: Watch,
        link: Link,
        *,
        headings: int = HEADINGS,
        duration_s: float | None = None,
        mode: str = FULL,
        journal: Path | None = None,
        period_s: float = PERIOD_S,
        turn_dps: float = TURN_DPS,
        memory: Memory | None = None,
    ) -> None:
        """duration_s: keşfin süresi; verilmezse yalnız bulunduğu yerde bir tarama. mode: keşfin kipi, FULL (360: her
        durakta tam tarama), CURIOUS (FUEL'in katmanları: eksik kalan her yere bakış, sonra yüzey turu) ya da BRAVE
        (başlangıçtan en uzağa götüren açıklık; dar geçitten geçer, planner.BOLD). turn_dps: dönüşün
        en yüksek hızı (hatanın dönüşle değişimini ölçen koşular için; kasif.sim.analysis), en çok TURN_LIMIT_DPS."""
        if not 0.0 < turn_dps <= TURN_LIMIT_DPS:
            raise ValueError(f"dönüş hızı 0–{TURN_LIMIT_DPS:g}°/s olmalı: {turn_dps}")
        self.station, self.watch, self.link = station, watch, link
        self._turn_dps = turn_dps
        self.memory = memory or Memory()
        self._headings = headings
        self._pitches: Sequence[float] = PITCHES  # taramanın eğimleri; açık alanda OUTDOOR_PITCHES (_fly)
        self._duration = duration_s
        self._mode = mode
        self._outcome = "bitti"
        self._at_start = True  # drone başladığı yerde: görev bitince inebilir (_land)
        self._sent: Sticks = HOLD  # son yollanan çubuk (_ease buradan yürür)
        self._trail: list[planner.Point] = []  # geçilen yerler, eskiden yeniye (haritada doğu, kuzey)
        self._first: tuple[float, float] | None = None  # taramanın ilk bakışı
        self._deadline: float | None = None  # keşifte başlangıca dönmüş olmanın son anı (monotonic, s)
        self._home: tuple[float, float, float] | None = None  # keşfin başlangıcı (haritada)
        self._journal = journal
        self._period_s = period_s
        self.state = "hazır"
        self.result: str | None = None
        self.views_done = 0
        self.relinks = 0  # zincir koptuğu için yapılan geri bakış
        self.probes = 0  # IMU şüphesi için yapılan sınama
        self.scale_looks = 0  # ölçek bakışında (ilk bayrak) aşağı bakılan yön
        self._ceiling: tuple[float, float] | None = None  # son tavan bakışı (yön, eğim): IMU alarmında yeniden bakılır
        self._relooked: set[tuple[float, float]] = set()  # yeniden bakılmış tavanlar: alarm yinelenirse atlanır
        self.stops = 0  # taranan durak
        self.details = 0  # yüzey turunda bakılan yer
        self._ground = math.inf  # zemin, altimetreyle: altimetre − ToF (_climb)
        self._rise = 0.0  # zemin başlangıçtan beri azar azar bu kadar yükseldi (eksiyse alçaldı), m
        self._base: float | None = None  # tutulan yükseklik (altimetre), zemin değişmeseydi; _shift değiştirir
        self._off = 0.0  # tutulan yüksekliğin ne kadar altında (eksiyse üstünde), süzülmüş, m
        self._sank = False  # SANK_M'den çok ayrıldı (günlük için)
        self._shut: list[planner.Point] = []  # giderken kapalı bulunan yerler
        self.done = threading.Event()
        self.cut = False  # bağlantı koptuğu için bırakıldı (köprü sanal çubuğu kapattı)
        self._halt = threading.Event()
        self._thread = threading.Thread(target=self._run, name="kasif-otopilot", daemon=True)

    def start(self) -> Autopilot:
        self._thread.start()
        return self

    def stop(self) -> None:
        """Otopilotu bırakır (pilotun ya da programın isteği)."""
        self._halt.set()
        self._thread.join(timeout=5.0)

    def _run(self) -> None:
        try:
            self._fly()
        except StuckError as error:  # drone komuta uymuyor: bırak, kumanda yönetsin
            self._finish(f"bırakıldı: {error}")
        except Exception as error:  # otopilotun kendi hatası: bırak, kumanda yönetsin
            log.exception("otopilot hata verdi")
            self._finish(f"hata: {type(error).__name__}: {error}")
        finally:
            self.link.stick(*HOLD)
            self.link.command("vs_disable", {})
            self.watch.supervisor.mode = MANUAL
            self.done.set()

    def _fly(self) -> None:
        sample = self.link.last_telemetry
        if sample is not None and blind(sample):
            self._finish(f"başlamadı: {BLIND}")
            return
        if sample is not None and sample.flying is False:
            problem = self._takeoff()
            if problem is not None:
                self._finish(problem)
                return
            sample = self.link.last_telemetry
        if sample is None or sample.heading is None or sample.flying is not True:
            self._finish("drone uçmuyor ya da telemetri yok")
            return
        problem = answer(self.link, self.link.command("vs_enable", {}))
        if problem is not None:
            self._finish(f"sanal çubuk açılamadı: {problem}")
            return
        enabled = time.monotonic()
        self.watch.supervisor.mode = AUTONOMOUS
        if sample.raw.get("gps"):
            self._pitches = OUTDOOR_PITCHES
        plan = views(sample.heading, self._headings, self._pitches)
        self._first = plan[0]
        task = self._mission(plan)
        relink: Iterator[Sticks] | None = None
        stopped: float | None = None  # zincir dışı "dur"un başladığı an (monotonic)
        probe: Iterator[Sticks] | None = None  # IMU sınaması (12b)
        resume: Iterator[Sticks] | None = None  # sınama geçti: tavana yeniden bakış, sonra alarmdan önceki bakışa dönüş
        view: tuple[float, float] | None = None  # IMU alarmı geldiğinde drone'un bakışı (yön, eğim)
        retreat: Iterator[Sticks] | None = None  # engel dibinde: geldiği yoldan geri
        calm = True  # önceki bakışta "dur" yoktu
        stale = False  # telemetri kesildi; sanal çubuk açık bir örnek gelene dek
        while not self._halt.wait(self._period_s):
            sample, status = self.link.last_telemetry, self.station.status()
            if touched(sample):
                self._finish("pilot çubuklara dokundu")
                return
            latest = self.watch.latest
            if sample is None or status.t - sample.t > TELEMETRY_STALE_MS or latest is None:
                stale = True
                self._sent = HOLD
                self.link.stick(*HOLD)
                continue
            if dropped(sample) and time.monotonic() - enabled > DROP_GRACE_S:
                self.cut = stale  # kopukluktan sonraki ilk örnek: çubuğu pilot değil, köprünün bekçisi kapattı
                self._finish(CUT if stale else "DJI sanal çubuğu kapattı (kumandada Duraklat?)")
                return
            stale = False
            if retreat is None:  # geri çekilirken geçilen yol tüketilir, uzatılmaz
                self._remember()
            verdict = latest[1]
            stopping = {f.code for f in verdict.findings if f.level == "dur"}
            if stopping != {"engel"}:
                retreat = None
            if stopping and calm:
                self._sent = HOLD  # "dur" gelince hız rampayla değil bir anda kesilir
            calm = not stopping
            if stopping == {"zincir"}:
                stopped = probe = resume = view = None
                if relink is None:
                    relink = self._relink(status)
                sticks = next(relink, None)
                if sticks is None:
                    self._finish("zincir bağlanamadı")
                    return
            elif stopping == {"imu"}:  # 12b: IMU sınanır
                relink = stopped = resume = None
                if probe is None:
                    view = self._view() if view is None else view  # ikinci alarmda da ilk alarmın bakışına dönülür
                    probe = self._probe(view)
                sticks = next(probe, None)
                if sticks is None:  # sınama bitti, alarm sürüyor: IMU bozuk sayılır (12a: bırak)
                    self._finish("emniyet durdurdu: imu (aşağı bakışta da tutmadı)")
                    return
            elif stopping:
                relink = probe = resume = view = None
                stopped = time.monotonic() if stopped is None else stopped
                if time.monotonic() - stopped > STOP_S:  # düzelmeyen dur: beklemek çözmez
                    self._finish("emniyet durdurdu: " + ", ".join(sorted(stopping)))
                    return
                self.state = "durdu: " + ", ".join(sorted(stopping))
                sticks = HOLD
                if stopping == {"engel"}:
                    retreat = self._retreat() if retreat is None else retreat
                    sticks = next(retreat, HOLD)
            else:
                relink = stopped = None
                if probe is not None and view is not None:  # alarm kalktı: IMU sağlam, yanılan Nested'di
                    probe, resume = None, self._resume(view)
                step = None if resume is None else next(resume, None)
                if step is None:
                    resume = view = None
                    step = next(task, None)
                    if step is None:
                        self._land()
                        return
                sticks = _slow(step, verdict)
            forward, right, up, turn = sticks
            hold = self._climb(sample, verdict.descend)
            up = up or hold  # yükseklik değiştirilmiyorsa (_shift) tutulur
            self._sent = self._ease((forward, right, up if verdict.descend else max(up, 0.0), turn))
            self.link.stick(*self._sent)
        self._finish("durduruldu")

    def _takeoff(self) -> str | None:
        """Yerdeki drone'u kaldırır (kalkışı DJI yapar), havada durmasını ve kalkıştaki gimbal taramasını bekler.
        Olduysa None, olmadıysa nedeni. Pilot çubuğa dokunursa bırakır: DJI kalkışı bitirir, kumanda yönetir."""
        problem = self._unready()
        if problem is not None:
            return f"kalkmadı: {problem}"
        self.state, before, aloft = "kalkıyor", self.link.refusal, math.inf
        self._note("kalkış")
        problem = answer(self.link, self.link.command("takeoff", {}))
        end = time.monotonic() + (TAKEOFF_S if problem is None else REFUSAL_S)
        while not self._halt.wait(self._period_s):
            sample, refusal, now = self.link.last_telemetry, self.link.refusal, time.monotonic()
            flying = sample is not None and sample.flying is True
            if refusal is not None and refusal is not before and not flying:
                return f"kalkmadı: {REFUSALS.get(refusal[1], refusal[1])}"
            if now > end:
                return f"kalkmadı: {problem}" if problem and not flying else "kalkış bitmedi"
            if touched(sample):
                return "pilot çubuklara dokundu"
            aloft = min(aloft, now) if flying else math.inf
            if now - aloft >= SWEEP_S and self.station.status().mapping == "açık" and sample is not None:
                self._note("havada", tof=sample.tof)
                self.memory.home, self.memory.launched = None, True
                return None
        return "durduruldu"

    def _unready(self) -> str | None:
        """Kalkışı engelleyen (yoksa None): emniyetin "dur"u (bağlantı, batarya), gelmeyen görüntü, durmuş harita, itili
        çubuk. Emniyet görüntüye yerde bakmaz; kalktıktan sonra drone'u havada bekletirdi."""
        latest, status = self.watch.latest, self.station.status()
        if latest is None or status.error is not None:
            return f"harita durdu ({status.error})" if status.error else "emniyet daha bakmadı, yeniden dene"
        if status.frame_age_ms > self.watch.supervisor.limits.video_stop_ms:
            return "görüntü gelmiyor"
        if touched(self.link.last_telemetry):
            return "kumandanın çubuğu itili"
        return next((finding.text for finding in latest[1].findings if finding.level == "dur"), None)

    def _land(self) -> None:
        """Görev bitti. Kendisi kalktıysa ve başladığı yerdeyse iner (inişi DJI yapar), yoksa havada bekler. Önce sanal
        çubuğu kapatır: sürekli giden sıfır çubuk inişi durdurabilir (kasif.manual). DJI onay isterse (zemini inişe
        uygun bulmadı) onaylamaz, pilota bırakır."""
        done, sample = self._outcome, self.link.last_telemetry
        if not (self.memory.launched and self._at_start):
            self._finish(done)
            return
        tof = None if sample is None else sample.tof
        if tof is None or abs(self._above() - tof - self._ground) >= SLOPE_M:
            self._finish(f"{done}; altında zemin görünmüyor, inişi sen yap (L)")
            return
        self.state = "iniyor"
        self._note("iniş", tof=tof)
        self.watch.supervisor.mode = MANUAL  # yere yaklaşırken "dur" gidip inişi kesmesin
        self.link.stick(*HOLD)
        answer(self.link, self.link.command("vs_disable", {}), LET_GO_S)
        problem = answer(self.link, self.link.command("land", {}))
        end = time.monotonic() + LAND_S
        while problem is None:
            halted, sample = self._halt.wait(self._period_s), self.link.last_telemetry
            if sample is not None and sample.flying is False:
                self._finish(f"{done}, indi")
                return
            if halted:  # başlamış inişi köprünün komutu kesemez
                problem = "DJI sürdürüyor, kesmek için kumandada gazı yukarı it"
            elif touched(sample):
                problem = "pilot çubuklara dokundu"
            elif sample is not None and sample.raw.get("land_confirm") is True:
                problem = "DJI onay istiyor, altı uygunsa L'ye bas"
            elif time.monotonic() > end:
                problem = f"{LAND_S:.0f} s'de inmedi"
        self._finish(f"{done}; iniş bitmedi: {problem}")

    def _above(self) -> float:
        """Altimetre, m. DJI vermiyorsa 0: o zaman yükseklik yalnız ToF'tan izlenir."""
        sample = self.link.last_telemetry
        return 0.0 if sample is None or sample.altitude is None else sample.altitude

    def _level(self, here: tuple[float, float, float]) -> tuple[float, float, float]:
        """here'in (haritada) otopilotun tuttuğu yükseklikteki hâli: plan, drone'un duracağı yüksekliğe yapılır."""
        rest = 0.0 if self._base is None else self._base + self._rise - self._above()  # daha çıkılacak yol
        return here[0], here[1], here[2] + rest

    def _floor(self, here: tuple[float, float, float]) -> float:
        """Drone'un çevresindeki zeminin haritadaki yüksekliği; ToF daha ölçmediyse sonsuz."""
        return here[2] + self._ground - self._above()

    def _climb(self, sample: protocol.Telemetry, descend: bool) -> float:
        """Yerden yüksekliği koruyan dikey hız, m/s (yukarı artı). Altimetreye ve ToF'a bakar, haritaya değil: harita
        dikeyde kayınca drone da onunla 0,9 m inmişti (bahçe, Nested'le, 2026-12-20). Zemin (altimetre − ToF) azar azar
        değişirse izlenir: yokuş ya da altimetrenin kayması. Birden yükselen yüzey eşyadır; birden alçalan, eşyanın
        üstünden inilen zemin ya da (FURNITURE_M'den çoksa) uçurumdur: tutulan yükseklik ikisinde de değişmez. descend:
        alçalmaya izin var mı (emniyet, zemine yakınken vermez)."""
        now, tof = self._above() if sample.altitude is None else sample.altitude, sample.tof
        self._base = now if self._base is None else self._base
        if tof is not None and 0.0 < tof <= TOF_RANGE_M:
            step = now - tof - self._ground  # ilk ölçümde eksi sonsuz
            if abs(step) < SLOPE_M:
                self._ground += SLOPE_SHARE * step
                self._rise += SLOPE_SHARE * step
            elif -FURNITURE_M < step < 0.0 or math.isinf(step):
                self._ground = now - tof
        self._off += (self._base + self._rise - now - self._off) * min(1.0, self._period_s / LEVEL_S)
        if (abs(self._off) > SANK_M) != self._sank:
            self._sank = not self._sank
            self._note("yükseklik", off=round(-self._off, 2), tof=tof)
        if abs(self._off) <= LEVEL_TOL_M or (self._off < 0.0 and not descend):
            return 0.0
        return max(-LEVEL_MPS, min(LEVEL_MPS, LEVEL_GAIN * self._off))

    def _ease(self, target: Sticks) -> Sticks:
        """Son yollanan çubuktan hedefe bir adım: hız RAMP_MPS2, dönüş RAMP_DPS2 ivmesini aşmaz."""
        limits = (RAMP_MPS2, RAMP_MPS2, RAMP_MPS2, RAMP_DPS2)
        steps = (r * self._period_s for r in limits)
        forward, right, up, turn = (
            now + max(-step, min(step, want - now)) for now, want, step in zip(self._sent, target, steps, strict=True)
        )
        return forward, right, up, turn

    def _mission(self, plan: list[tuple[float, float]]) -> Iterator[Sticks]:
        """Önce ölçek bakışı, sonra görev (tek durakta tarama ya da keşif). Ölçek doğrulanamazsa görev başlamaz."""
        if not (yield from self._settle(plan[0][0])):
            self._outcome = "ölçek doğrulanamadı: ToF zemini görüyor ama ölçüm tutmadı, harita çizilmedi"
            return
        if self._duration is None:
            yield from self._scan(plan)
        else:
            yield from self._explore(plan, self._duration)

    def _settle(self, start_deg: float) -> Generator[Sticks, None, bool]:
        """Ölçek bakışı (sahibinin kararı, 2026-12-17: "ilk bayrağın doğru olduğundan emin olmak için elimizden gelen
        her önlemi almalıyız"). Ölçek ToF'la doğrulanana dek istasyon haritayı çizmez (kasif.scale, ilk bayrak). Drone
        aşağı bakar (PITCHES[0]) ve 45°'de bir döner (HEADINGS; tek yönlü taramada da): her bakışta bir anahtar kare,
        her karede bir ToF ölçümü. Ölçek hazırsa hiç bakılmaz. Sonuç: görev başlasın mı. Bir turda doğrulanmazsa ve ToF
        okuyorsa hayır: taramanın aşağı bakışları da aynı yerlere bakar, harita çizilmeden görev anlamsız; otopilot
        nedeniyle bırakır (pilot zemini gören bir yere götürüp yeniden başlatır). ToF yoksa evet: ölçek ToF'suz hazır
        olur (kasif.scale.ABSENT_SAMPLES)."""
        if self.station.status().scale_ready:
            return True
        self._note("ölçek bakışı")
        self.state = "ölçek bakışı: yere bakılıyor"
        yield from self._aim(PITCHES[0])
        while self.scale_looks < HEADINGS and not self.station.status().scale_ready:
            yield from self._turn(start_deg + self.scale_looks * 360.0 / HEADINGS)
            yield from self._look()
            self.scale_looks += 1
            while self.station.status().queue > 0:  # ölçüm, kare haritaya işlenince
                yield HOLD
        ready = self.station.status().scale_ready
        self._note("ölçek", ready=ready, looks=self.scale_looks)
        sample = self.link.last_telemetry
        tof = None if sample is None else sample.tof
        return ready or tof is None or not 0.0 < tof <= TOF_RANGE_M

    def _scan(self, plan: list[tuple[float, float]], skip: bool = False) -> Generator[Sticks, None, bool]:
        """Bakışları sırayla yapar. skip: haritada zaten görülmüş yere bakan bakışı atlar (_known); çoğu yapılan bir
        turda sondaki, turu kapatan bakış yine yapılır. Sonuç: çevreye bakıldı mı (en az yön sayısı kadar bakış)."""
        self._note("tarama", views=len(plan), start=round(plan[0][0], 1))
        known = self.views_done = 0
        for number, (heading, pitch) in enumerate(plan, 1):
            if self._overdue():
                self._note("süre doldu", views=number - 1)
                break
            closing = number == len(plan) and number - 1 - known >= self._headings
            if skip and not closing and self._known(heading, pitch):
                known += 1
                continue
            self.state = f"tarama: bakış {number}/{len(plan)}"
            yield from self._turn(heading)
            yield from self._aim(pitch)
            yield from self._look()
            if pitch > 0.0:
                self._ceiling = (heading, pitch)
            self.views_done = number - known
            self._note("bakış", number=number, heading=round(heading, 1), pitch=pitch)
        self.state = "tarama: harita bekleniyor"
        while self.station.status().queue > 0:
            yield HOLD
        if known:
            self._note("bakılmış yer", skipped=known)
        return len(plan) - known >= self._headings

    def _known(self, heading: float, pitch: float) -> bool:
        """Bu bakış haritada yeni bir yer göstermez (planner.unseen)."""
        here = self._where()
        return here is not None and planner.unseen(self.station.state, here, heading, pitch) < KNOWN_SHARE

    def _explore(self, plan: list[tuple[float, float]], duration_s: float) -> Iterator[Sticks]:
        """Keşif: tara, sonraki durağı seç (kasif.planner), git, yeniden tara; durak kalmayınca ya da süre yetmeyince
        başlangıca dön. Her taramadan sonra drone'un görüş alanında bilinmeyen kalan hücreler umutsuz sayılır. Aynı
        haritada yeniden başlatılan keşif (memory) ilk taramada yalnız bakılmamış yönlere bakar."""
        deadline = time.monotonic() + duration_s
        home = self.memory.home or self._where()
        self.memory.home, self._at_start = home, False
        self._deadline, self._home = deadline, home
        attempts, visited = self.memory.attempts, self.memory.visited
        refused: list[planner.Point] = []  # yolu kapanan duraklar: yeniden seçilmez
        start = None if home is None else _round(home)
        self._note("keşif", seconds=duration_s, mode=self._mode, home=start)
        full = yield from self._scan(plan, skip=True)  # iki kipte de başlangıçta tam tarama: ilk harita
        if self.memory.launched and self._base is not None and (height := self._base - self._ground) < LOW_M:
            yield from self._shift(LAUNCH_M - height)
            # yakını bu yükseklikte görülmedi: düz ve yukarı bakışlar yinelenir (tek eğim, 0,5–0,8 m'yi boş bırakıyor)
            full = (yield from self._scan(plan, skip=True)) or full
        self.stops += 1
        yield from self._lower()
        # az önce bakılan dilim (yön, yarı genişlik); bakılmadıysa None
        seen: tuple[float, float] | None = (0.0, 180.0) if full else None
        while True:
            here = self._where()
            if here is None or home is None:
                self._outcome = "bitti: konum bilinmiyor, dönülemedi"
                return
            grid = yield from _think(functools.partial(self._survey, here, home))
            if seen is not None:
                attempts.update(planner.visible(grid, grid.cell_of(here[:2]), *seen))
                if seen[1] >= 180.0:
                    visited.append(here[:2])
            hopeless = {key for key, count in attempts.items() if count >= planner.HOPELESS_LOOKS}
            remaining = deadline - time.monotonic()
            if self._mode in (CURIOUS, BRAVE):
                places, yaw, away = (grid, here[:2], home[:2]), self._view()[0], tuple(refused)
                if self._mode == BRAVE:
                    been = self.station.overview()[1]
                    plan_look = functools.partial(
                        planner.next_far, *places, remaining, hopeless, refused=away, been=been
                    )
                else:
                    plan_look = functools.partial(planner.next_look, *places, yaw, remaining, hopeless, refused=away)
                looked = yield from _think(plan_look)
                if looked is None:
                    break
                self._note(
                    "bakış noktası",
                    position=_round(looked.position),
                    heading=round(looked.heading),
                    span=round(looked.span),
                    gain=round(looked.gain_m2, 1),
                    travel=round(looked.travel_s, 1),
                    clusters=looked.clusters,
                    left=round(deadline - time.monotonic()),
                )
                self.state = f"kümeye gidiliyor ({self.stops + 1})"
                if (yield from self._go(looked.path)):
                    yield from self._gaze(looked)
                    self.stops += 1
                    seen = looked.heading, looked.span + planner.FOV_DEG / 2
                else:
                    refused.append(looked.position[:2])
                    seen = None
                continue
            choose = functools.partial(planner.best_stop, grid, here[:2], home[:2], remaining)
            stop = yield from _think(functools.partial(choose, hopeless=hopeless, visited=(*visited, *refused)))
            if stop is None:
                break
            self._note(
                "durak",
                position=_round(stop.position),
                gain=round(stop.gain_m2, 1),
                travel=round(stop.travel_s, 1),
                left=round(deadline - time.monotonic()),
            )
            self.state = f"durağa gidiliyor ({self.stops + 1})"
            if not (yield from self._go(stop.path)):
                refused.append(stop.position[:2])
                seen = None
                continue
            yield from self._scan(views(self._view()[0], self._headings, self._pitches))
            self.stops += 1
            seen = 0.0, 180.0
        if self._mode != BRAVE:  # brave'in işi taslak: eksikleri curious tamamlar
            yield from self._detail(deadline, home, refused)
        self.state = "başlangıca dönülüyor"
        self._shut.clear()
        while True:
            here = self._where()
            if here is None:
                self._outcome = "bitti: konum bilinmiyor, dönülemedi"
                return
            grid = yield from _think(functools.partial(self._survey, here, home))
            path = planner.route(grid, here[:2], home[:2], self._shut)
            gap = math.dist(path[-1][:2], home[:2])  # başlangıca ulaşılamıyorsa yol ona en yakın güvenli yerde biter
            self._note("dönüş", left=round(deadline - time.monotonic()), path=len(path), gap=round(gap, 2))
            if (yield from self._go(path)) or len(self._shut) >= RETURN_TRIES:
                break
        here = self._where() or here
        gap = math.dist(here[:2], home[:2])
        self._at_start = near = gap <= planner.CELL_M + ARRIVE_M
        self._outcome = "bitti: başlangıca dönüldü" if near else f"bitti: başlangıcın {gap:.1f} m yakınına dönüldü"

    def _lower(self) -> Iterator[Sticks]:
        """Açık alanda yukarı bakılmadığı için drone'un hemen üstündeki bant (emniyet oraya da bakar) görülmemiş kalır,
        her yol kapalı çıkardı. Altı görüldü: bant kadar (BAND_M) alçalınca uçulacak yerin tamamı görülmüş olur. Üstü
        zaten biliniyorsa (aynı haritada yeniden başlatma) alçalmaz."""
        here = self._where()
        if max(self._pitches) > 0.0 or here is None or self._base is None:
            return
        angles, reach, rise = np.meshgrid(np.radians(np.arange(0, 360, 20)), (0.7, 1.0, 1.3), (0.15, planner.BAND_M))
        ring = np.stack([reach * np.sin(angles), reach * np.cos(angles), rise], axis=-1).reshape(-1, 3) + np.array(here)
        if float(np.mean(np.asarray(self.station.state(ring)) == UNKNOWN)) <= LID_SHARE:
            return
        self.state = "gördüğü yüksekliğe iniyor"
        yield from self._shift(-planner.BAND_M)
        yield from self._look()  # dursun; sonra yeni yüksekliğin kör cebi haritaya girsin. İnerken alınan kare yarı
        yield from self._fresh()  # yolda kalıyor, plan yüksekliğinin altı görülmemiş çıkıyordu (köy, 2026-12-20)

    def _shift(self, change: float) -> Generator[Sticks, None, bool]:
        """Durduğu yerde change kadar (m; yukarı artı) yükselir ya da alçalır; bundan sonra tutulan yükseklik odur.
        Emniyet "dur" derse adım atılmaz, drone o an bulunduğu yükseklikte bekler. Süresinde varamadıysa False:
        bulunduğu yükseklik tutulur."""
        if abs(change) <= LEVEL_TOL_M:
            return True
        sample = self.link.last_telemetry
        if self._base is None or sample is None or sample.altitude is None:  # altimetre yok: yükseklik ölçülemiyor
            return False
        self._note("yükseliyor" if change > 0.0 else "alçalıyor", by=round(abs(change), 2))
        self._trail.clear()  # geri çekilme bu yükseklikte geçilmiş yoldan
        goal = self._base + change
        end = time.monotonic() + 2.0 * abs(change) / LEVEL_MPS + AIM_S
        while abs(left := goal + self._rise - self._above()) > LEVEL_TOL_M:
            self._base = self._above() - self._rise
            if time.monotonic() > end:
                self._note("yükseklik tutmadı", left=round(left, 2))
                return False
            yield (0.0, 0.0, max(-LEVEL_MPS, min(LEVEL_MPS, LEVEL_GAIN * left)), 0.0)
        self._base = goal
        return True

    def _survey(self, here: tuple[float, float, float], home: tuple[float, float, float]) -> planner.Grid:
        """Haritanın uçuş yüzeyi, kipin paylarıyla; başlangıcı da kapsar."""
        margins = planner.BOLD if self._mode == BRAVE else planner.CAREFUL
        queries = self.station.lattice, self.station.clearance
        return planner.survey(*queries, self._level(here), reach=home[:2], floor=self._floor(here), margins=margins)

    def _detail(
        self, deadline: float, home: tuple[float, float, float], refused: list[planner.Point]
    ) -> Iterator[Sticks]:
        """Yüzey turu: keşfin gezecek yeri kalmadıysa, süre yettikçe eksik yerlere (zemindeki delik, yalnız uzaktan
        görülmüş duvar) yakından bak (planner.next_detail). ToF yoksa zemin bilinmez, tur yapılmaz."""
        tried = self.memory.tried
        queries = (self.station.lattice, self.station.state, self.station.clearance, self.station.closest)
        while math.isfinite(self._ground):
            here = self._where()
            if here is None:
                return
            remaining, yaw = deadline - time.monotonic(), self._view()[0]
            done = {cell for cell, count in tried.items() if count >= DETAIL_LOOKS}
            args = (queries, self._level(here), home[:2], self._floor(here), yaw, remaining, done, tuple(refused))
            found = yield from _think(functools.partial(planner.next_detail, *args))
            if found is None:
                return
            look, cells = found
            self._note(
                "yüzey",
                position=_round(look.position),
                heading=round(look.heading),
                gain=round(look.gain_m2, 1),
                travel=round(look.travel_s, 1),
                clusters=look.clusters,
                left=round(deadline - time.monotonic()),
            )
            self.state = f"yüzey turu ({self.details + 1})"
            if not (yield from self._go(look.path)):
                refused.append(look.position[:2])
                continue
            yield from self._gaze(look, (DETAIL_PITCH, self._flat))
            self.details += 1
            tried.update(cells)

    @property
    def _flat(self) -> float:
        """Düz bakışın eğimi: odada 0°, açık alanda −10°."""
        return max(pitch for pitch in self._pitches if pitch <= 0.0)

    def _gaze(self, look: planner.Look, pitches: Sequence[float] | None = None) -> Iterator[Sticks]:
        """Curious ve brave: kümeye bak (gimbal düz; yüzey turunda aşağı ve düz); küme genişse yön kümenin iki ucuna
        süpürülür. Eğimler yılan düzeninde. Seçici 15°'de bir kare alır; sonunda harita yetişir."""
        pitches = (self._flat,) if pitches is None else pitches
        if len(pitches) == 1:
            self.state = "kümeye bakılıyor"
        offsets = (0.0, -look.span, look.span, 0.0) if look.span >= SWEEP_DEG / 2 else (0.0,)
        for k, offset in enumerate(offsets):
            for pitch in pitches if k % 2 == 0 else tuple(reversed(pitches)):
                yield from self._aim(pitch)
                yield from self._turn(look.heading + offset)
                yield from self._look()
        while self.station.status().queue > 0:
            yield HOLD

    def _go(self, path: list[planner.Place]) -> Generator[Sticks, None, bool]:
        """Yolu izle: her yol parçasında önce parçanın yüksekliğine çık ya da in (_shift; planın anına göre fark: harita
        dikeyde kaysa da drone kaymaz), sonra dön (kamera gidilen yere baksın), sonra çizgi boyunca CRUISE_MPS'le ileri;
        yaklaştıkça yavaşla. Varış, noktanın kendisine değil hizasına bakar: noktayı az geçen drone geri dönmez (ikinci
        gerçek uçuşta bir noktanın çevresinde 13 s dönmüştü). Varınca True. Öndeki yol kapalıysa (_blocked) durup bir
        kez taze bakar; yine kapalıysa False: çağıran yeniden planlar."""
        yield from self._aim(TRAVEL_PITCH)
        doubts = 0
        start: planner.Point | None = None  # yol parçasının başı: ilkinde drone'un yeri, sonra önceki nokta
        for before, target in itertools.pairwise(path):
            if not (yield from self._shift(target[2] - before[2])):
                return False
            checked = False  # bu yol parçasında kapalı görünen yola taze bir bakışla yeniden bakıldı
            while True:
                if self.station.status().verdict in DOUBTFUL:  # yerini bilmeden gitme: dur, aynı yere yeniden bak
                    doubts += 1
                    if doubts > DOUBTS:
                        self._note("yer tutmuyor")
                        yield HOLD
                        return False
                    yield from self._again()
                    continue
                here, sample = self._where(), self.link.last_telemetry
                if here is None or sample is None or sample.heading is None:
                    yield HOLD
                    continue
                start = here[:2] if start is None else start
                leg = math.dist(start, target[:2])
                way = ((target[0] - start[0]) / max(leg, 1e-9), (target[1] - start[1]) / max(leg, 1e-9))
                along = (here[0] - start[0]) * way[0] + (here[1] - start[1]) * way[1]
                left = leg - along
                if left <= ARRIVE_M:
                    break
                reach = along + max(left, AIM_M)  # nişan: yol çizgisinin üstünde, ilerideki nokta
                east, north = start[0] + way[0] * reach - here[0], start[1] + way[1] * reach - here[1]
                distance = math.hypot(east, north)
                error = _wrap(math.degrees(math.atan2(east, north)) - sample.heading)
                turn = max(-self._turn_dps, min(self._turn_dps, TURN_GAIN * error))
                if abs(error) > FACE_DEG:
                    yield (0.0, 0.0, 0.0, turn * self._pace())
                elif (closed := self._blocked(here, (east / distance, north / distance))) is not None:
                    if not checked:  # yakını o yönde hiç görülmemiş olabilir: dur, bak, harita yetişsin
                        checked = True
                        yield from self._look()
                        while self.station.status().queue > 0:
                            yield HOLD
                        continue
                    yield HOLD
                    if left + math.dist(target[:2], path[-1][:2]) <= END_M:
                        return True
                    self._note("yol kapandı", here=_round(here[:2]), target=_round(path[-1]), why=closed)
                    way = (SHUT_AHEAD_M * east / distance, SHUT_AHEAD_M * north / distance)
                    self._shut.append((here[0] + way[0], here[1] + way[1]))
                    return False
                else:
                    yield (min(CRUISE_MPS * self._pace(), SLOW_GAIN * left), 0.0, 0.0, turn)
            start = target[:2]
        return True

    def _blocked(self, here: tuple[float, float, float], way: tuple[float, float]) -> str | None:
        """way yönünde (doğu, kuzey; birim) seyir hızıyla gidilirse emniyet "dur" der miydi (kasif.safety.room)?
        Dermişse nedeni (ne, kaç metrede), yol açıksa None. Dolu
        kutuya pay da konur: "dur" eşiğinin MARGIN_M (brave'de BOLD_MARGIN_M) önünde; zaten o kadar yakınsa yalnız daha
        da yaklaşılacaksa kapalı (drone engelden uzaklaşabilsin). Bilinmeyenin kıyısına pay yok: bandın üst kenarı hep o
        kadar yakındır."""
        limits, stop = self.watch.supervisor.limits, self.watch.supervisor.limits.obstacle_stop_m
        margin = BOLD_MARGIN_M if self._mode == BRAVE else MARGIN_M
        road = braking(np.array(here), np.array([way[0], way[1], 0.0]) * CRUISE_MPS, limits)
        solid = np.asarray(self.station.clearance(road, shore=False), dtype=np.float64)
        near = float(solid[1:].min())
        if near < min(stop + margin, max(stop, float(solid[0]))):
            return f"engel {near:.2f} m"
        shore = float(room(road, self.station.clearance, limits)[1:].min())
        return f"bilinmeyen {shore:.2f} m" if shore < stop else None

    def _pace(self) -> float:
        """Hızın çarpanı: harita yetişiyorsa 1, sırada QUEUE_MAX'tan çok kare biriktikçe yarıya, sonra sıfıra iner."""
        return max(0.0, 1.0 - max(0, self.station.status().queue - QUEUE_MAX) / 2.0)

    def _retreat(self) -> Iterator[Sticks]:
        """Engelin dibinden geldiği yoldan geri (en çok RETREAT_M, RETREAT_MPS'le), dönmeden: geçtiği yer boş."""
        self._note("geri çekiliyor")
        end = time.monotonic() + RETREAT_S
        road = 0.0
        while self._trail and road < RETREAT_M and time.monotonic() < end:
            here, (yaw, _) = self._where(), self._view()
            if here is None:
                return
            east, north = self._trail[-1][0] - here[0], self._trail[-1][1] - here[1]
            distance = math.hypot(east, north)
            if distance <= TRAIL_M:
                self._trail.pop()
                road += TRAIL_M
                continue
            angle = math.atan2(east, north) - math.radians(yaw)  # geri çekilmenin gövdeye göre yönü
            yield (RETREAT_MPS * math.cos(angle), RETREAT_MPS * math.sin(angle), 0.0, 0.0)

    def _where(self) -> tuple[float, float, float] | None:
        """Şimdiki yer (haritada doğu, kuzey, yukarı; kasif.station.Status.position); bilinmiyorsa None."""
        status = self.station.status()
        return status.position if math.isfinite(status.lost_ms) else None

    def _overdue(self) -> bool:
        """Keşifte başlangıca dönüş vakti geldi mi: kalan süre, başlangıca kuş uçuşu uzaklığın 1,5 katını CRUISE_MPS'le
        gitmeye ve RESERVE_S paya yetmiyor. Planlayıcı durağı süreye göre seçer; bu denetim emniyet duraklamaları gibi
        uzayan taramalar içindir (sahibinin kararı: süre dolunca başlangıca dönüş)."""
        if self._deadline is None or self._home is None:
            return False
        here = self._where()
        if here is None:
            return False
        back = 1.5 * math.dist(here[:2], self._home[:2]) / CRUISE_MPS + planner.RESERVE_S
        return self._deadline - time.monotonic() < back

    def _remember(self) -> None:
        """Geçilen yeri TRAIL_M aralıkla hatırla."""
        here = self._where()
        if here is not None and (not self._trail or math.dist(self._trail[-1], here[:2]) >= TRAIL_M):
            self._trail.append(here[:2])

    def _turn(self, heading: float, limit: float | None = None) -> Iterator[Sticks]:
        """Yöne dön: hız kalan açıyla orantılı, en çok limit (verilmezse turn_dps). Etkin süre (dönüş komutu yollanan
        adımlar; "dur"da üreteç ilerlemez) TURN_SLACK_S'lik payı aşarsa StuckError: drone komuta uymuyor."""
        limit = self._turn_dps if limit is None else limit
        budget: float | None = None  # izin verilen adım sayısı
        steps = 0
        while True:
            sample = self.link.last_telemetry
            if sample is None or sample.heading is None:
                yield HOLD
                continue
            error = _wrap(heading - sample.heading)
            if abs(error) <= HEADING_TOL_DEG:
                return
            pace = self._pace()
            if pace == 0.0:  # dönerken 15°'de bir kare alınır: harita yetişsin (adım sayılmaz)
                yield HOLD
                continue
            if budget is None:
                budget = (abs(error) / limit * 2.0 + TURN_SLACK_S) / self._period_s
            steps += 1
            if steps > budget:
                raise StuckError(f"dönüş bitmedi ({heading:.0f}°'ye {abs(error):.0f}° kaldı)")
            yield (0.0, 0.0, 0.0, max(-limit, min(limit, TURN_GAIN * error)) * pace)

    def _aim(self, pitch: float) -> Iterator[Sticks]:
        """Gimbali açıya çevir; varana kadar (en çok AIM_S) dur. Eğim çok değişecekse (AIM_STEP_DEG) yarı yolda da
        bakılır."""
        if self._pitch_near(pitch):
            return
        now = self._view()[1]
        if abs(pitch - now) > AIM_STEP_DEG:
            yield from self._aim((pitch + now) / 2.0)
            yield from self._look()
        self.link.command("gimbal", {"pitch": pitch})
        end = time.monotonic() + AIM_S
        while time.monotonic() < end and not self._pitch_near(pitch):
            yield HOLD

    def _look(self) -> Iterator[Sticks]:
        """Bakışta dur: seçici kareyi alsın, harita yetişsin. Son anahtar kare bu bakıştan değilse seçiciden istenir.
        Neden: seçici bakış 15° değişince kare alır; kare iki bakışın arasında (gimbal dönerken) alınmışsa bakışın
        kendisi alınmaz ve sonraki dönüşle son kareden 45°'yi aşan bir sıçrama olur (simülasyonda zincir böyle koptu,
        2026-12-14). Kare sayısına bakmak yetmez: seçici kareye ~0,7 s geriden karar verir, dönerken çekilen kare
        varıştan sonra sayılabilir; bu yüzden karenin bakışına bakılır."""
        end = time.monotonic() + DWELL_S
        while time.monotonic() < end:
            yield HOLD
        if not self._key_here():
            self.station.request_keyframe()
            end = time.monotonic() + KEYFRAME_S
            while time.monotonic() < end and not self._key_here():
                yield HOLD
        while self.station.status().queue > QUEUE_MAX:
            yield HOLD

    def _again(self) -> Iterator[Sticks]:
        """Son bakışın yeri tutmadı: dururken yeni bir kare alınır."""
        self._note("yer şüpheli")
        yield from self._fresh()

    def _fresh(self) -> Iterator[Sticks]:
        """Yeni bir anahtar kare ister, haritaya girmesini bekler."""
        before = self.station.status().keyframes
        self.station.request_keyframe()
        end = time.monotonic() + DWELL_S + KEYFRAME_S
        while self.station.status().keyframes == before and time.monotonic() < end:
            yield HOLD
        yield HOLD
        while self.station.status().queue > 0:
            yield HOLD

    def _key_here(self) -> bool:
        """Son seçilen anahtar kare şimdiki bakıştan mı (gimbalin açılarıyla, KEY_TOL_DEG içinde)?"""
        view, sample = self.station.status().key_view, self.link.last_telemetry
        if view is None or sample is None or sample.gimbal is None:
            return False
        pitch, yaw = math.radians(sample.gimbal[1]), math.radians(sample.gimbal[2])
        here = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch))
        cosine = max(-1.0, min(1.0, sum(a * b for a, b in zip(view, here, strict=True))))
        return math.degrees(math.acos(cosine)) <= KEY_TOL_DEG

    def _relink(self, status: Status) -> Iterator[Sticks]:
        """Zincir koptu: bilinen bakışlara yarı hızda dön, her birinde yönü yavaşça sağa sola gezdir. Seçici yeni
        kareler alır; döngü kapama onları eski karelerle tanırsa zincir bağlanır (denetim döngüsü taramaya döner).
        Önce son bilinen anahtar karenin bakışı: kopan parçanın kareleri beklemeden döngü adayı olur (kasif.loop; karar
        0012'nin güncellemesi, 2026-12-14). Sonra taramanın ilk bakışı."""
        self.relinks += 1
        self.state = "zincir koptu: bilinen bakışlara dönülüyor"
        self._note("zincir koptu", heading=status.heading_deg, pitch=status.pitch_deg)
        known: list[tuple[float, float | None]] = []
        if status.heading_deg is not None:
            known.append((status.heading_deg, status.pitch_deg))
        if self._first is not None:
            known.append(self._first)
        end = time.monotonic() + RELINK_S
        while time.monotonic() < end:
            for heading, pitch in known:
                if pitch is not None:
                    yield from self._aim(max(-90.0, min(20.0, pitch)))
                for offset in (0.0, SWEEP_DEG, -SWEEP_DEG, 0.0):
                    yield from self._turn(heading + offset, self._turn_dps / 2)
                    yield from self._look()
                if time.monotonic() >= end:
                    return

    def _view(self) -> tuple[float, float]:
        """Drone'un şimdiki bakışı, haritanın eksenlerinde: (yön, gimbalin eğimi), derece."""
        sample = self.link.last_telemetry
        heading = 0.0 if sample is None or sample.heading is None else sample.heading
        pitch = 0.0 if sample is None or sample.gimbal is None else sample.gimbal[1]
        return heading, pitch

    def _probe(self, view: tuple[float, float]) -> Iterator[Sticks]:
        """IMU'nun sınaması (12b; sahibinin kararı, 2026-12-16). "IMU şüpheli" yön denetimi son üç karenin ikisinde
        tutmayınca gelir; tavana bakışta Nested de yanılabilir, bekçi ikisini ayıramaz. Gimbal aşağıya (PROBE_PITCH)
        iner, yön ±SWEEP_DEG gezdirilir, her bakışta kare alınır. Aşağı bakışta Nested'in yön hatası hiçbir kaynakta
        5°'yi aşmadı (DURUM, soru 12): yeni kareler denetimi geçerse alarm kendiliğinden kalkar (IMU sağlam), geçmezse
        üreteç biter ve otopilot bırakır. view: alarm geldiğindeki bakış."""
        self.probes += 1
        self.state = "IMU sınanıyor: aşağı bakış"
        self._note("imu sınaması", heading=round(view[0], 1), pitch=round(view[1], 1))
        yield from self._aim(PROBE_PITCH)
        for offset in (0.0, SWEEP_DEG, -SWEEP_DEG, 0.0):
            yield from self._turn(view[0] + offset, self._turn_dps / 2)
            yield from self._look()

    def _resume(self, view: tuple[float, float]) -> Iterator[Sticks]:
        """Sınama geçti: IMU sağlam, yanılan tavana bakan Nested'di. Son tavan bakışına RELOOK_PITCH'te (daha az yukarı)
        bir kez yeniden bakılır; aynı tavanda alarm yinelenirse o tavan atlanır. Sonra alarmdan önceki bakışa
        (view) dönülür: görev kaldığı yerden sürer."""
        self._note("imu sınaması geçti")
        ceiling = self._ceiling
        if ceiling is not None and ceiling not in self._relooked:
            self._relooked.add(ceiling)
            self.state = "tavana yeniden bakılıyor"
            self._note("tavana yeniden bakış", heading=round(ceiling[0], 1), pitch=RELOOK_PITCH)
            yield from self._aim(min(ceiling[1], RELOOK_PITCH))
            yield from self._turn(ceiling[0])
            yield from self._look()
        elif ceiling is not None:
            self._note("tavan atlandı", heading=round(ceiling[0], 1))
        yield from self._aim(view[1])
        yield from self._turn(view[0])

    def _pitch_near(self, pitch: float) -> bool:
        sample = self.link.last_telemetry
        return sample is not None and sample.gimbal is not None and abs(sample.gimbal[1] - pitch) <= PITCH_TOL_DEG

    def _finish(self, result: str) -> None:
        self.result = result
        self.state = result
        self._note("son", result=result, views=self.views_done, stops=self.stops)

    def _note(self, event: str, **fields: object) -> None:
        log.info("otopilot: %s %s", event, fields)
        if self._journal is None:
            return
        row = {"t": self.station.status().t, "event": event, **fields}
        with self._journal.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def _slow(sticks: Sticks, verdict: Verdict) -> Sticks:
    """ "yavaşla": dönüş yarı hızda; yatay hız denetçinin sınırında."""
    if verdict.level != "yavaşla":
        return sticks
    forward, right, up, turn = sticks
    limit = verdict.speed_mps
    horizontal = math.hypot(forward, right)
    if limit is not None and horizontal > limit:
        forward, right = forward * limit / horizontal, right * limit / horizontal
    return forward, right, up, turn / 2.0


def _round(values: Sequence[float]) -> list[float]:
    return [round(v, 2) for v in values]


def _think[T](work: Callable[[], T]) -> Generator[Sticks, None, T]:
    """Uzun hesabı (planlayıcı) ayrı iş parçacığında yapar; o sırada drone yerinde durur, çubuk komutu kesilmez."""
    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(work)
        while not job.done():
            yield HOLD
        return job.result()


def _wrap(angle: float) -> float:
    """Açı farkı −180…180°."""
    return (angle + 180.0) % 360.0 - 180.0
