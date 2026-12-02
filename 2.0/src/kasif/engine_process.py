"""Ekran kartı süreci: derinlik motoru ayrı bir süreçte çalışır (docs/bilesenler/MOTOR.md; PLAN, mimari).

Neden ayrı süreç: ekran kartında bellek taşması ya da sürücü hatası motoru çökertebilir; bu, arayüzü ve kaydı
düşürmemeli. Benzetme: mutfak ile salon. Aşçı (motor süreci) yemeği (pencereyi) pişirir; mutfakta yangın çıkarsa salon
(ana süreç) açık kalır, yeni aşçı çağrılır.

- Başlarken motor süreci modeli yükler, istenirse bir ısınma penceresi işler ve "hazır" der: yükleme ve ısınma
  süresi, pencereler için kullanılabilir bellek. Isınma gerekli: yeni başlamış motorda ilk pencere ekran kartının
  hesap çekirdeklerini yükler ve iki kat sürer (2026-12-01: 3 kare 1,27 s; sonrakiler 0,61 s). Isınmayla bu bedel
  "hazır"dan önce ödenir; çöküp yeniden başlayan motorun ilk penceresi de bütçede kalır.
- Her pencere bir istek; yanıt sonuç ya da hata. Yanıt timeout_s içinde gelmezse süreç takılmış sayılır: öldürülür,
  yeniden başlatılır ve o pencere için EngineError verilir.
- Süreç ölürse (çökme, sürücü hatası) yeniden başlatılır; o pencere için EngineError verilir.
- Motorun kendi hatası (Python istisnası) süreci öldürmez; o pencere için EngineError verilir, süreç sürer.
Pencere yeniden denenmez: karar çağırana aittir, çünkü aynı pencere aynı hatayı yineleyebilir."""

from __future__ import annotations

import contextlib
import logging
import math
import multiprocessing
import time
from dataclasses import dataclass
from multiprocessing.process import BaseProcess
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from kasif.engine import Engine, Result, Window

log = logging.getLogger(__name__)

TIMEOUT_S = 60.0  # bir pencere bundan uzun sürerse süreç takılmış sayılır (taşan pencereler 15 s'ye kadar sürdü)
START_TIMEOUT_S = 180.0  # süreç bu sürede hazır olmazsa başlatma başarısız
CLOSE_TIMEOUT_S = 10.0  # kibarca kapanması için beklenen süre; sonra zorla


class Spec(Protocol):
    """Motoru motor sürecinde kurmanın tarifi; süreçten sürece taşınabilmeli (pickle)."""

    def build(self) -> Engine: ...


class Link(Protocol):
    """İki süreç arasındaki boru; Windows'ta PipeConnection, öbür sistemlerde Connection."""

    def send(self, obj: Any) -> None: ...

    def recv(self) -> Any: ...

    def poll(self, timeout: float | None = ...) -> bool: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class NestedSpec:
    """Nested motorunun tarifi."""

    models: Path
    precision: str = "bf16"

    def build(self) -> Engine:
        from kasif.nested import NestedEngine  # torch yalnız motor sürecinde yüklenir

        return NestedEngine(self.models, self.precision)


class EngineError(RuntimeError):
    """Pencere işlenemedi: motorun hatası, çökmesi ya da takılması."""


@dataclass
class Health:
    """Motor sürecinin sağlığı."""

    windows: int = 0  # başarıyla işlenen pencere
    failures: int = 0  # motorun hatası (süreç sürdü)
    crashes: int = 0  # süreç öldü
    hangs: int = 0  # süreç takıldı (yanıt gelmedi)
    restarts: int = 0  # ilk başlatmadan sonraki başlatmalar
    load_s: float = math.nan  # son başlatmada motorun kurulması (motor sürecinin kendi ölçümü)
    warmup_s: float = math.nan  # son başlatmada ısınma penceresinin süresi; ısınma yoksa nan
    start_s: float = math.nan  # son başlatmanın toplam süresi: süreç açılması, içe aktarma ve kurulum
    available_gb: float = math.nan  # motorun bildirdiği, pencereler için kullanılabilir bellek


def warmup_window(count: int = 3, height: int = 720, width: int = 1280) -> Window:
    """Isınma penceresi: drone'un karesi boyunda siyah kareler. İçerik önemsiz; ekran kartında işlenen biçim önemli."""
    return Window([np.zeros((height, width, 3), np.uint8)] * count, list(range(-count, 0)))


def _serve(spec: Spec, conn: Link, warmup: Window | None = None) -> None:
    """Motor sürecinin ana döngüsü: motoru kur, istenirse ısın, "hazır" de, istekleri yanıtla; None gelince kapan."""
    start = time.perf_counter()
    try:
        engine = spec.build()
        built = time.perf_counter()
        if warmup is not None:
            engine.run(warmup)
    except Exception as error:  # kurulamadı ya da ısınamadı: pencere işleyemez; nedeni ana sürece gitsin
        conn.send(("kurulamadı", repr(error)))
        return
    available = getattr(engine, "available_gb", None)
    ready = {
        "load_s": built - start,
        "warmup_s": time.perf_counter() - built if warmup is not None else math.nan,
        "available_gb": available() if callable(available) else math.nan,
    }
    conn.send(("hazır", ready))
    while True:
        try:
            window = conn.recv()
        except EOFError:  # ana süreç gitti
            break
        if window is None:
            break
        try:
            result = engine.run(window)
        except Exception as error:  # motorun hatası süreci öldürmesin; ana süreç bilsin
            conn.send(("hata", repr(error)))
        else:
            conn.send(("sonuç", result))
    engine.close()


class EngineProcess:
    """Motoru ayrı bir süreçte çalıştırır; çökmede ve takılmada yeniden başlatır."""

    def __init__(
        self,
        spec: Spec,
        timeout_s: float = TIMEOUT_S,
        start_timeout_s: float = START_TIMEOUT_S,
        warmup: Window | None = None,
    ) -> None:
        self.spec = spec
        self.warmup = warmup  # her başlatmada "hazır"dan önce işlenen pencere (warmup_window); None: ısınma yok
        self.timeout_s = timeout_s
        self.start_timeout_s = start_timeout_s
        self.health = Health()
        # spawn: Windows'ta tek seçenek; CUDA da çatallanmış (fork) süreçte çalışmaz
        self._context = multiprocessing.get_context("spawn")
        self._process: BaseProcess | None = None
        self._conn: Link | None = None
        self._started = False

    def start(self) -> None:
        """Motor sürecini başlatır ve hazır olmasını bekler; olmazsa EngineError."""
        begin = time.perf_counter()
        parent, child = self._context.Pipe()
        process = self._context.Process(
            target=_serve, args=(self.spec, child, self.warmup), name="kasif-motor", daemon=True
        )
        process.start()
        child.close()
        self._process, self._conn, self._started = process, parent, True
        try:
            if not parent.poll(self.start_timeout_s):
                raise EngineError(f"motor {self.start_timeout_s:.0f} s içinde hazır olmadı")
            kind, payload = parent.recv()
        except (EOFError, OSError) as error:
            self._kill()
            raise EngineError(f"motor süreci kurulurken öldü: {error!r}") from error
        except EngineError:
            self._kill()
            raise
        if kind != "hazır":
            self._kill()
            raise EngineError(f"motor kurulamadı: {payload}")
        self.health.load_s = payload["load_s"]
        self.health.warmup_s = payload["warmup_s"]
        self.health.available_gb = payload["available_gb"]
        self.health.start_s = time.perf_counter() - begin
        log.info(
            "motor süreci hazır: %.1f s (kurulum %.1f s, ısınma %.1f s)",
            self.health.start_s,
            self.health.load_s,
            self.health.warmup_s,
        )

    def run(self, window: Window) -> Result:
        """Bir pencereyi motor sürecine yollar ve sonucu bekler. Süreç başlamamışsa başlatır, ölmüşse yenisini."""
        if not self._started:
            self.start()
        elif self._process is None or not self._process.is_alive():
            self.health.crashes += 1
            self._restart("süreç çalışmıyor")
        assert self._conn is not None
        try:
            self._conn.send(window)
            if not self._conn.poll(self.timeout_s):
                self.health.hangs += 1
                self._restart(f"{self.timeout_s:.0f} s yanıt yok")
                raise EngineError(f"motor takıldı ({self.timeout_s:.0f} s yanıt yok); yeniden başlatıldı")
            kind, payload = self._conn.recv()
        except (EOFError, OSError) as error:
            self.health.crashes += 1
            self._restart(f"süreç öldü: {error!r}")
            raise EngineError("motor süreci öldü; yeniden başlatıldı") from error
        if kind == "hata":
            self.health.failures += 1
            raise EngineError(f"motor hatası: {payload}")
        self.health.windows += 1
        result: Result = payload
        return result

    def close(self) -> None:
        """Motor sürecini kapatır: önce kibarca (motor belleği bıraksın), olmazsa zorla."""
        if self._conn is not None:
            with contextlib.suppress(OSError):
                self._conn.send(None)
        if self._process is not None:
            self._process.join(CLOSE_TIMEOUT_S)
        self._kill()
        self._started = False

    def _restart(self, reason: str) -> None:
        log.warning("motor süreci yeniden başlatılıyor: %s", reason)
        self._kill()
        self.health.restarts += 1
        self.start()

    def _kill(self) -> None:
        if self._process is not None and self._process.is_alive():
            self._process.kill()
            self._process.join(CLOSE_TIMEOUT_S)
        if self._conn is not None:
            self._conn.close()
        self._process, self._conn = None, None
