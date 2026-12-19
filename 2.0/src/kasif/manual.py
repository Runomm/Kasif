"""Klavyeyle uçuş (docs/bilesenler/ELLE_UCUS.md; sahibinin isteği, 2026-12-17: "simde elle uçuş, gerçek uçuşta da
klavyeden komut verilebilmeli 1.0'da olduğu gibi").

Tuşlar kumandanın Mod 2'si gibi: sol el sol çubuk (W/S yüksel-alçal, A/D dön), sağ el sağ çubuk (oklar: ileri-geri,
yana kay). R/F gimbal, T kalkış, L iniş, U GPS'siz kalkışa izin, Boşluk DUR. Hareket köprünün sanal çubuğuyla gider
(otopilotunki gibi, saniyede 10 kez); ilk hareket tuşunda sanal çubuk açılır, tuşlar bırakılınca çubuk sıfır, drone
havada durur. Kalkışı ve inişi DJI kendisi yapar: klavye önce sanal çubuğu bırakır, sonra komutu yollar.

Pilotun önceliği ve emniyet:
- Kumandanın çubuğuna dokunulursa (kasif.autopilot.touched) klavye bırakır: sanal çubuk kapanır, kumanda yönetir.
  Çubuk ortalanınca klavye kendiliğinden geri almaz: basılı kalmış bir tuş drone'u sürmesin, tuşa yeniden basılır.
- DJI sanal çubuğu kapatırsa (kumandada Duraklat, eve dönüş, düşük pil) klavye de bırakır; yeniden sürmek için tuşa
  yeniden basılır.
- Otopilot uçarken bir uçuş tuşuna (hareket, gimbal, iniş) basılırsa otopilot bırakır, klavye devralır.
- Boşluk (stop): DUR. Otopilot ve klavye bırakır, çubuk sıfır, sanal çubuk kapanır; drone havada durur, kumanda yönetir.
- Pencere odağı giderse basılı tuşlar unutulur (clear). Pencere BEAT_S'den uzun yanıt vermezse (beat gelmezse) tuşlar
  bırakılmış sayılır: donan pencere drone'u sürmez. Çubuk hiç gelmezse köprünün bekçisi 0,5 s'de drone'u durdurur.
- Telemetri eskiyse (TELEMETRY_STALE_MS) çubuk sıfır.

Pencere yalnız niyeti bildirir (press, release, gimbal, takeoff, land, unlock); işleri klavyenin kendi iş parçacığı
yapar: otopilotu bırakmak ve sanal çubuğu açmak birkaç yüz ms sürebilir, pencere donmasın. DUR ise beklemeden, çağıranın
iş parçacığında gider; o anda yarıda kalan iş bir sayaçla (epoch) bunu görür ve yollamaz.

Benzetme: oyun kolu; ama kumandayı eline alan pilot her zaman önce gelir."""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any, Protocol

from kasif import autopilot, protocol
from kasif.autopilot import HOLD, PERIOD_S, TELEMETRY_STALE_MS, TURN_DPS, Sticks
from kasif.sweep import HIGHEST_DEG, LOWEST_DEG

SPEED_MPS = 0.3  # ok tuşlarının yatay hızı (sahibinin sınırı)
CLIMB_MPS = 0.3  # W/S'nin dikey hızı
GIMBAL_STEP_DEG = 10.0  # R/F'nin bir basışı
GIMBAL_GAP_S = 1.0  # gimbal komutları arası en az bu kadar; basışlar sıraya girer. Köprü açıyı 1 s'de döndürür:
# art arda basışlar tek komutta birikirse gimbal 30°/s'yi aşar, seçici kare almaz, zincir kopabilir (2026-12-18, sim)
GIMBAL_FRESH_S = 2.0  # art arda basışlar son hedefe eklenir; bundan sonra gimbalin gerçek açısına (arada kumandanın
# tekerleği, otopilot ya da kalkış taraması çevirmiş olabilir: eski hedefe sıçramasın)
LET_GO_S = 1.0  # kalkış ve inişten önce sanal çubuğun kapanması en çok bu kadar beklenir
BEAT_S = 0.3  # pencere bundan uzun yanıt vermezse tuşlar bırakılmış sayılır
MOVES: dict[str, tuple[int, float]] = {  # tuş → (çubuğun sırası: ileri, sağ, yukarı, dönüş; yön)
    "Up": (0, 1.0),
    "Down": (0, -1.0),
    "Right": (1, 1.0),
    "Left": (1, -1.0),
    "w": (2, 1.0),
    "s": (2, -1.0),
    "d": (3, 1.0),
    "a": (3, -1.0),
}
LIMITS = (SPEED_MPS, SPEED_MPS, CLIMB_MPS, TURN_DPS)  # m/s, m/s, m/s, °/s
TITLES = {  # komutun pilota görünen adı
    "gimbal": "Gimbal",
    "takeoff": "Kalkış",
    "land": "İniş",
    "land_confirm": "İniş onayı",
    "nogps_lock": "GPS'siz kalkış izni",
}
REFUSALS = {  # DJI kalkışa neden izin vermiyor: bilinen nedenler (ötekiler DJI'ın adıyla yazılır)
    "BACKUP_COMMUNICATE_FAIL": "GPS zayıf. İç mekânda U ile GPS'siz kalkışa izin ver.",
    "SIMULATOR_MODE": "DJI'ın simülatörü açık kalmış. Drone'u kapatıp aç.",
    "SIMULATOR_STARTED": "DJI'ın simülatörü açık kalmış. Drone'u kapatıp aç.",
    "ATTITUDE_ABNORMAL": "drone eğik duruyor. Düz bir yere koy.",
    "MISSING_PROPELLER": "pervane takılı değil.",
}

log = logging.getLogger(__name__)


class Link(autopilot.Link, Protocol):
    """Köprüye giden yol (kasif.live.LiveSource); DJI'ın kalkışa son izin vermeyişiyle."""

    refusal: tuple[float, str] | None


class Pilot(Protocol):
    """Pencereden otopilot (kasif.session.Pilot): klavye onu bırakabilir."""

    @property
    def flying(self) -> bool: ...

    def stop(self) -> str: ...


class Manual:
    """Klavyeyle uçuş. start ile kendi iş parçacığında çalışır; close bırakır (sanal çubuk kapanır)."""

    def __init__(
        self,
        link: Link,
        pilot: Pilot | None,
        now_ms: Callable[[], float],
        journal: Path | None = None,
        *,
        period_s: float = PERIOD_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """now_ms: köprünün saati (telemetrinin yaşı için); journal: olay günlüğü (JSON satırları); clock: pencerenin
        yaşadığını ölçen saat (testlerde sahte)."""
        self.link, self.pilot = link, pilot
        self._now_ms, self._clock, self._period_s = now_ms, clock, period_s
        self._lock = threading.Lock()
        self._pressed: set[str] = set()
        self._actions: list[tuple[str, float]] = []  # yapılacaklar: ("gimbal", adım), ("takeoff"|"land"|"unlock", 0)
        self._epoch = 0  # DUR ve bırakışta artar: yarıda kalan iş yollamaz
        self._beat = clock()
        self._gimbal: float | None = None  # son gimbal hedefi
        self._gimbal_at = -float("inf")  # son gimbal komutunun anı (clock)
        self._pending: dict[int, str] = {}  # yanıtı beklenen komut → adı
        self._refusal: tuple[float, str] | None = None  # pilota söylenmiş son kalkış reddi
        self._held_at = -float("inf")  # sanal çubuğun açıldığı an (clock)
        self.holding = False  # klavye sanal çubuğu tutuyor
        self.said = ""  # son ileti (pencerede)
        self._log: IO[str] | None = None if journal is None else journal.open("a", encoding="utf-8")
        self._writing = threading.Lock()  # günlüğe iki iş parçacığı yazar (DUR pencereden)
        self._halt = threading.Event()
        self._thread = threading.Thread(target=self._run, name="kasif-klavye", daemon=True)

    def start(self) -> Manual:
        self._thread.start()
        return self

    def close(self) -> None:
        """Klavye durur; sanal çubuğu tutuyorsa bırakır (kumanda yönetir)."""
        self._halt.set()
        if self._thread.is_alive():
            self._thread.join(timeout=5.0)
        with self._lock:
            if self.holding:
                self._let_go_locked()
        with self._writing:
            if self._log is not None:
                self._log.close()
                self._log = None

    # ---- pencereden gelenler (Tk'nin iş parçacığı) -------------------------------------------

    def beat(self) -> None:
        """Pencere yaşıyor (her yenilemede)."""
        self._beat = self._clock()

    def press(self, key: str) -> None:
        if key in MOVES:
            with self._lock:
                self._pressed.add(key)

    def release(self, key: str) -> None:
        with self._lock:
            self._pressed.discard(key)

    def clear(self) -> None:
        """Basılı tuşlar unutulur (pencerenin odağı gitti)."""
        with self._lock:
            self._pressed.clear()

    def gimbal(self, step_deg: float) -> None:
        with self._lock:
            self._actions.append(("gimbal", step_deg))

    def takeoff(self) -> None:
        with self._lock:
            self._actions.append(("takeoff", 0.0))

    def land(self) -> None:
        """İniş; drone onay istiyorsa (telemetrinin land_confirm'ü) onay."""
        with self._lock:
            self._actions.append(("land", 0.0))

    def unlock(self) -> None:
        """Zayıf GPS'te kalkışa izin: DJI'ın kilidi açılır (köprünün nogps_lock'u; DJI Fly'daki "Unlock")."""
        with self._lock:
            self._actions.append(("unlock", 0.0))

    def stop(self) -> str:
        """DUR: otopilot ve klavye bırakır, çubuk sıfır, sanal çubuk kapanır; drone havada durur, kumanda yönetir.
        Beklemeden yollanır."""
        with self._lock:
            self._pressed.clear()
            self._actions.clear()
            self._let_go_locked()
        pilot = self.pilot
        if pilot is not None and pilot.flying:
            threading.Thread(target=pilot.stop, name="kasif-dur", daemon=True).start()
        self._note("DUR")
        self.said = "DUR: otopilot ve klavye bıraktı; drone havada duruyor, kumanda yönetir."
        return self.said

    def summary(self) -> str:
        state = "sanal çubukta" if self.holding else "serbest"
        return f"Klavye: {state}" + (f" · {self.said}" if self.said else "")

    # ---- klavyenin iş parçacığı -----------------------------------------------------------------

    def _run(self) -> None:
        while not self._halt.wait(self._period_s):
            try:
                self._step()
            except Exception:  # klavyenin kendi hatası: drone'u bekletir, sürmeye devam eder
                log.exception("klavye hata verdi")
                with self._lock:
                    if self.holding:
                        self.link.stick(*HOLD)

    def _step(self) -> None:
        sample = self.link.last_telemetry
        with self._lock:
            epoch = self._epoch
            fresh = self._clock() - self._beat <= BEAT_S
            keys = {key for key in self._pressed if key in MOVES} if fresh else set()
            actions, self._actions = self._actions, []
        self._answers()
        self._refused(sample)
        if autopilot.touched(sample):  # kumandanın çubuğu itiliyken klavye bir şey yapmaz
            with self._lock:
                asked = bool(actions or self._pressed)
                self._pressed.clear()
                if self.holding and epoch == self._epoch:
                    self._let_go_locked()
                    self.said = "Kumanda devraldı: klavye bıraktı."
                    self._note("kumanda devraldı")
                elif asked:
                    self.said = "Kumandanın çubuğu itili: klavyenin komutu yollanmadı."
            return
        waiting: list[tuple[str, float]] = []  # gimbalin basışları sırayla, yavaş; kalkış ve iniş onları beklemez
        for name, value in actions:
            if name == "gimbal" and (waiting or self._clock() - self._gimbal_at < GIMBAL_GAP_S):
                waiting.append((name, value))
            else:
                self._act(name, value, sample)
        with self._lock:
            if epoch != self._epoch:  # bu arada DUR geldi ya da klavye kalkış/iniş için bıraktı: sıra silindi
                return
            self._actions[:0] = waiting
            if self.holding and autopilot.dropped(sample) and self._clock() - self._held_at > autopilot.DROP_GRACE_S:
                self._pressed.clear()
                self.holding = False
                self.said = "DJI sanal çubuğu kapattı (kumandada Duraklat?): sürmek için tuşa yeniden bas."
                self._note("sanal çubuğu DJI kapattı")
                return
        pilot = self.pilot
        if pilot is not None and pilot.flying:
            if not keys:
                self.holding = False  # sanal çubuk otopilotta
                return
            pilot.stop()
            self._note("otopilot bırakıldı: pilot klavyeye dokundu")
            self.said = "Otopilot bırakıldı: klavye devraldı."
            self.holding = False
        if keys and not self.holding:
            if autopilot.blind(sample):
                self.said = f"Klavye sürmedi: {autopilot.BLIND}."
                return
            problem = autopilot.answer(self.link, self.link.command("vs_enable", {}))
            with self._lock:
                if epoch != self._epoch:  # bu arada DUR geldi
                    self.link.command("vs_disable", {})
                    return
                self.holding, self._held_at = problem is None, self._clock()
            if problem is not None:
                self.said = f"Sanal çubuk açılamadı: {problem}."
                return
            self._note("sanal çubuk açıldı")
        with self._lock:
            if not self.holding or epoch != self._epoch:
                return
            if sample is None or self._now_ms() - sample.t > TELEMETRY_STALE_MS:
                self.link.stick(*HOLD)
                self.said = "Telemetri yok ya da eski: drone bekletiliyor."
                return
            self.link.stick(*sticks(keys))

    def _act(self, name: str, value: float, sample: protocol.Telemetry | None) -> None:
        """Gimbal, kalkış, iniş ya da GPS'siz kalkış izni. Gimbal ve iniş pilotun elidir: otopilot uçuyorsa önce o
        bırakır. Kalkış ve iniş DJI'ın işi: sanal çubuk açıksa önce kapatılır, çünkü sürekli giden sıfır çubuk inişi
        durdurabilir (sınanmış sıra bu: DJI'ın simülatörü, 2026-10-26 ve 28; KOPRU)."""
        pilot = self.pilot
        taken = name in ("gimbal", "land") and pilot is not None and pilot.flying
        if taken and pilot is not None:
            pilot.stop()
            self._note(f"otopilot bırakıldı: pilotun {name} komutu")
        if name == "unlock":
            self._send("nogps_lock", {"enabled": False})
            self.said = "GPS'siz kalkışa izin istendi."
            return
        if name == "gimbal":
            base = self._gimbal if self._clock() - self._gimbal_at < GIMBAL_FRESH_S else None
            if base is None:
                base = sample.gimbal[1] if sample is not None and sample.gimbal is not None else 0.0
            self._gimbal = min(HIGHEST_DEG, max(LOWEST_DEG, base + value))
            self._send("gimbal", {"pitch": self._gimbal})
            self._gimbal_at = self._clock()
            self.said = f"Gimbal {self._gimbal:.0f}°."
            return
        if self.holding or taken:
            with self._lock:
                self._pressed.clear()
                number = self._let_go_locked()
                epoch = self._epoch
            autopilot.answer(self.link, number, LET_GO_S)  # yanıt gelmese de komut yollanır: iniş beklemez
            if epoch != self._epoch:  # bu arada DUR geldi
                return
        if name == "takeoff":
            self._send("takeoff", {})
            self.said = "Kalkış komutu yollandı."
        else:
            confirm = sample is not None and sample.raw.get("land_confirm") is True
            self._send("land_confirm" if confirm else "land", {})
            self.said = "İniş onaylandı." if confirm else "İniş komutu yollandı (drone onay isterse L'ye yeniden bas)."

    def _send(self, name: str, args: dict[str, Any]) -> None:
        number = self.link.command(name, args)
        self._note(name, args)
        if number is None:
            self.said = f"{TITLES[name]}: köprü bağlı değil, yollanamadı."
        else:
            self._pending[number] = name

    def _answers(self) -> None:
        """Yollanan komutların yanıtları: olmayan komut ve GPS'siz kalkış izni iletiye yazılır."""
        for number, name in list(self._pending.items()):
            ack = self.link.acks.get(number)
            if ack is None:
                continue
            del self._pending[number]
            if not ack.get("ok"):
                self.said = f"{TITLES[name]} olmadı: {autopilot.reason(ack.get('err'))}."
                self._note(f"{name} olmadı", {"ack": ack})
            elif name == "nogps_lock":
                self.said = "GPS'siz kalkışa izin verildi: drone yerini yalnız aşağı bakan kamerasıyla tutar."

    def _refused(self, sample: protocol.Telemetry | None) -> None:
        """DJI'ın kalkışa izin vermeme nedeni: kalkışın yanıtında yalnız bir hata numarası var, neden ayrı bir olayda
        gelir (KOPRU, takeoff_fail ve motor_fail). Kumandayla kalkış denenince de söylenir."""
        refusal = self.link.refusal
        if refusal is None or refusal is self._refusal:
            return
        self._refusal = refusal
        if sample is None or sample.flying is not True:  # havadayken gelen motor olayı kalkışla ilgili değil
            self.said = f"DJI kalkışa izin vermiyor: {REFUSALS.get(refusal[1], refusal[1])}"
            self._note("kalkış reddi", {"reason": refusal[1]})

    def _let_go_locked(self) -> int | None:
        """Sanal çubuğu bırakır (kilit tutulurken): çubuk sıfır, sanal çubuk kapanır; yarıda kalan iş yollamaz.
        Kapatma komutunun numarasını döndürür."""
        self._epoch += 1
        self.holding = False
        self.link.stick(*HOLD)
        return self.link.command("vs_disable", {})

    def _note(self, event: str, args: dict[str, Any] | None = None) -> None:
        line = {"t": round(self._now_ms()), "event": event, **({"args": args} if args else {})}
        with self._writing:
            if self._log is not None:
                self._log.write(json.dumps(line, ensure_ascii=False) + "\n")
                self._log.flush()


def sticks(keys: set[str]) -> Sticks:
    """Basılı tuşlardan sanal çubuk: ileri, sağ, yukarı (m/s), dönüş (°/s). Karşıt tuşlar birbirini siler."""
    out = [0.0, 0.0, 0.0, 0.0]
    for key in keys:
        if key in MOVES:
            index, sign = MOVES[key]
            out[index] += sign * LIMITS[index]
    return out[0], out[1], out[2], out[3]


def key_name(keysym: str) -> str:
    """Tk'nin tuş adı → klavyenin adı: harfler küçük (Caps Lock ve Shift'le de aynı tuş)."""
    return keysym.lower() if len(keysym) == 1 else keysym
