"""Sanal köprü (docs/bilesenler/SIMULASYON.md): simülasyondaki drone'u telefondaki köprü gibi yayınlar.

Yer istasyonu ona gerçek köprüye bağlanır gibi bağlanır (sözleşme 3: kimlik, imzalı satırlar, H.264 video). Kimlik,
tek yer istasyonu ve imzalar sahte köprünün sunucusundan (kasif.fake_bridge.BridgeServer); burada yayın:
- fizik PHYSICS_HZ'te: sanal çubuk komutu, gimbal, kalkış ve iniş (kasif.sim.drone); çarpışma denetimi;
- telemetri TELEMETRY_HZ'te (DJI'ınki gibi);
- video fps'te: sahneden render_scale boyunda çizilir, yayının boyuna büyütülür ve libx264'le H.264'e kodlanır
  (Nested görüntüyü zaten 504 × 280'e küçültüyor; tam boyda ışın izleme kare başına ~200 ms, yarım boyda ~50 ms).
  Görüntü telemetriden lag_ms geç varır (gerçek uçuşta 95–190 ms; fark tahmincisi bunu bulmalı).
- köprünün bekçisi: stick 0,5 s gelmezse drone havada durur; yer istasyonu koparsa 1 s sonra sanal çubuk bırakılır.
Gerçek değerler (konum, yön, gimbal, hız, olaylar) satır satır günlüğe yazılır: simülasyonun analizi için."""

from __future__ import annotations

import json
import math
import threading
import time
from collections import deque
from fractions import Fraction
from pathlib import Path
from typing import IO, Any

import av
import cv2
import numpy as np

from kasif.fake_bridge import BridgeServer
from kasif.sim.drone import STICK_TIMEOUT_S, Drone, Floats
from kasif.sim.scene import Image, View

PHYSICS_HZ = 30  # fizik adımı
TELEMETRY_HZ = 10  # DJI'ın telemetrisi
SIZE = (1280, 720)  # Mini 3'ün yayını
CAMERA = np.array([[962.962, 0.0, 642.418], [0.0, 961.113, 370.713], [0.0, 0.0, 1.0]])  # kalibrasyon/mini3-01
DRONE_RADIUS_M = 0.15  # yüzeye bundan yaklaşan drone çarpmış sayılır
LIFT_M = 0.03  # kalkışta ve inişte gövde alttaki yüzeyin DRONE_RADIUS_M'den bu kadar üstünde denetlenir: 30°'ye dek
# yokuşta zemin yandan çarpma sayılmasın (bahçede drone hiç kalkamıyordu, 2026-12-20)
RELEASE_S = 10.0  # yer istasyonu koptuktan bu kadar sonra sanal çubuk bırakılır (köprünün bekçisi, Protocol.kt)
# nogps_lock etkisiz (sanal drone kilitsiz kalkar); pilot iç mekân kalkışının sırasına simde de alışsın diye var
COMMANDS = frozenset({"gimbal", "stop", "vs_enable", "vs_disable", "takeoff", "land", "land_confirm", "nogps_lock"})


class SimBridge(BridgeServer):
    def __init__(
        self,
        scene: View,
        start: Floats,
        *,
        yaw_deg: float = 0.0,
        key: bytes | None = None,
        host: str = "127.0.0.1",
        ports: tuple[int, int] = (0, 0),
        fps: int = 10,
        lag_ms: float = 120.0,
        camera: Floats = CAMERA,
        size: tuple[int, int] = SIZE,
        render_scale: float = 0.5,
        log: Path | None = None,
        offset_ms: float = 0.0,
        flying: bool = True,
        gps: bool = False,
    ) -> None:
        """scene: çizilen ve ışınla sorgulanan sahne; start: kalkış noktası (KDA, m); fps: video; lag_ms: görüntünün
        telemetriden gecikmesi; log: gerçek değerlerin günlüğü (JSONL); flying: drone havada başlar (koşular) ya da
        yerde, motorları kapalı (istasyonun sim kipi; kalkış takeoff komutuyla); gps: açık alan."""
        self.scene = scene
        self.drone = Drone(np.asarray(start, np.float64), yaw_deg=yaw_deg, flying=flying, gps=gps)
        self.collisions = 0  # çarpışma: drone durduruldu
        self.frames = 0  # yollanan kare
        self.truth: dict[int, Floats] = {}  # karenin köprüye varış anı (ms; başlıktaki) → gerçek kamera pozu (KDA)
        self._fps, self._lag_ms, self._camera, self._size = fps, lag_ms, camera, size
        self._render_scale = render_scale
        self._physics = threading.Lock()  # dronun durumu: komutlar dinleme iş parçacığından gelir
        self._outbox: deque[tuple[float, bytes, bool]] = deque()  # (köprüye varacağı an, kare, I-kare)
        self._log: IO[str] | None = None if log is None else log.open("w", encoding="utf-8")
        self._gone_at: float | None = None  # yer istasyonunun koptuğu an (köprü saati, ms)
        super().__init__(key=key, offset_ms=offset_ms, host=host, ports=ports, drone_id="sanal")
        self._start(self._run)

    def __enter__(self) -> SimBridge:
        return self

    def close(self) -> None:
        super().close()
        if self._log is not None:
            self._log.close()

    def _command(self, message: dict[str, Any]) -> tuple[bool, str | None]:
        name, args = message.get("name"), message.get("args") or {}
        if name not in COMMANDS:
            return False, f"sanal köprüde yok: {name}"
        with self._physics:
            drone = self.drone
            if name == "gimbal":
                drone.aim(float(args.get("pitch", -90.0)))
            elif name == "stop":
                drone.hover()
            elif name in ("vs_enable", "vs_disable"):
                drone.virtual_stick = name == "vs_enable"
                drone.hover()
            elif name == "takeoff":
                drone.takeoff()
            elif name in ("land", "land_confirm"):
                drone.land()
        self._note({"event": "komut", "name": name, "args": args})
        return True, None

    def _stick(self, message: dict[str, Any]) -> None:
        forward, right, up, turn = (float(message.get(key, 0.0)) for key in ("fwd", "right", "up", "yaw_rate"))
        if not all(math.isfinite(v) for v in (forward, right, up, turn)):
            return
        with self._physics:
            self.drone.stick(forward, right, up, turn, self.now() / 1000.0)

    def _run(self) -> None:
        """Fizik, telemetri ve video döngüsü."""
        encoder: Any = None
        period = 1.0 / PHYSICS_HZ
        video_every = max(1, round(PHYSICS_HZ / self._fps))
        telemetry_every = max(1, round(PHYSICS_HZ / TELEMETRY_HZ))
        tick, wake = 0, time.monotonic()
        while not self._closed.is_set():
            now = self.now()
            with self._physics:
                self._watchdog(now)
                below = self.scene.below(self.drone.position)
                before = self.drone.position.copy()
                self.drone.step(period, now / 1000.0, below)
                if self._hits():
                    self.drone.position = before
                    self.drone.velocity[:] = 0.0
                    self.drone.hover()
                    self.collisions += 1
                    self._note({"event": "çarpışma"})
                pose = self.drone.camera()
                state = self._state(now)
                telemetry = self.drone.telemetry(now, below) if tick % telemetry_every == 0 else None
            if telemetry is not None:
                self.send(telemetry)
            if tick % video_every == 0 and self._video is not None:
                image = self._render(pose)
                encoder = encoder or _encoder(self._size, self._fps)
                frame = av.VideoFrame.from_ndarray(image, format="rgb24")
                for packet in encoder.encode(frame):  # zerolatency: her kare hemen tek paket
                    self.truth[round(now + self._lag_ms)] = pose
                    self._outbox.append((now + self._lag_ms, bytes(packet), bool(packet.is_keyframe)))
                self._note(state)
            while self._outbox and self._outbox[0][0] <= now:
                stamp, payload, keyframe = self._outbox.popleft()
                self._send_frame(stamp, payload, keyframe, self._size)
                self.frames += 1
            tick += 1
            wake = max(wake + period, time.monotonic() - STICK_TIMEOUT_S)  # program donduysa kaçan adımlar ödenmez:
            # gerçek drone çubuk kesilince 0,5 s'de durur. Ödenince sanal drone donma boyunca komutla uçmuş gibi bir
            # anda ileri atılıyordu (şatoda 3 s'de 1,8 m, duvarın dibine; 2026-12-19)
            if self._closed.wait(max(0.0, wake - time.monotonic())):
                return

    def _hits(self) -> bool:
        """Drone bir yüzeye DRONE_RADIUS_M'den yakın mı (çarpma)? Yerde duran drone çarpmaz. Kalkışta ve inişte alttaki
        yüzeye yakın olmak olağandır: alçaktaki drone, gövdesi alttaki yüzeyin DRONE_RADIUS_M üstüne kaldırılarak
        denetlenir; yandaki duvar ve eşya yine çarpmadır. Öteki uçuşta zemine bu kadar inmek de çarpmadır."""
        drone = self.drone
        if not drone.flying:
            return False
        probe = drone.position
        if drone.climb_to is not None:
            below = self.scene.below(probe)
            if below is not None and below < DRONE_RADIUS_M + LIFT_M:
                probe = probe - np.array([0.0, 0.0, DRONE_RADIUS_M - below + LIFT_M])  # KDA: yukarı eksi
        return self.scene.clearance(probe) < DRONE_RADIUS_M

    def _render(self, pose: Floats) -> Image:
        """Sahneden görüntü: render_scale boyunda çizilir, yayının boyuna büyütülür."""
        small = (round(self._size[0] * self._render_scale), round(self._size[1] * self._render_scale))
        camera = self._camera.copy()
        camera[:2] *= self._render_scale
        image, _ = self.scene.view(pose, camera, small)
        if small == self._size:
            return image
        return np.asarray(cv2.resize(image, self._size, interpolation=cv2.INTER_LINEAR), np.uint8)

    def _watchdog(self, now: float) -> None:
        """Köprünün bekçisi: yer istasyonu RELEASE_S'den uzun yoksa sanal çubuk bırakılır; drone çubuksuz kalınca
        zaten durmuştur (STICK_TIMEOUT_S)."""
        if self.connected:
            self._gone_at = None
        elif self._gone_at is None:
            self._gone_at = now
        elif now - self._gone_at > RELEASE_S * 1000.0 and self.drone.virtual_stick:
            self.drone.virtual_stick = False
            self.drone.hover()

    def _state(self, now: float) -> dict[str, Any]:
        drone = self.drone
        return {
            "t": round(now),
            "pos": [round(float(v), 4) for v in drone.position],
            "yaw": round(drone.yaw_deg, 3),
            "gimbal": round(drone.gimbal_deg, 3),
            "vel": [round(float(v), 4) for v in drone.velocity],
            "vs": drone.virtual_stick,
            "flying": drone.flying,
        }

    def _note(self, line: dict[str, Any]) -> None:
        if self._log is not None:
            self._log.write(json.dumps(line, ensure_ascii=False) + "\n")


def _encoder(size: tuple[int, int], fps: int) -> Any:
    """libx264, gecikmesiz: B-kare yok; saniyede bir I-kare ve her I-karede parametre kümeleri (yeni bağlanan yer
    istasyonu ilk I-kareden çözebilsin)."""
    codec = av.CodecContext.create("libx264", "w")
    codec.width, codec.height = size
    codec.pix_fmt = "yuv420p"
    codec.time_base = Fraction(1, fps)
    codec.framerate = Fraction(fps, 1)
    codec.options = {
        "preset": "ultrafast",
        "tune": "zerolatency",
        "x264-params": f"keyint={fps}:min-keyint={fps}:repeat-headers=1",
    }
    return codec
