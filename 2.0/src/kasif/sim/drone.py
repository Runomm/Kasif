"""Sanal drone (docs/bilesenler/SIMULASYON.md): DJI Mini 3'ün sanal çubuk komutuna tepkisinin basit modeli.

Dünya kuzey-doğu-aşağı (KDA), metre; yön kuzeyden saat yönünde, derece. Hız komutu köprünün stick mesajındaki gibi
gövde ekseninde gelir (ileri, sağ, yukarı, dönüş hızı), köprünün sınırlarıyla kırpılır ve birinci dereceden bir
gecikmeyle izlenir (RESPONSE_S): drone komuta bir anda değil, ~1 s içinde ulaşır. Komut STICK_TIMEOUT_S'den eskiyse ya
da sanal çubuk kapalıysa drone havada durur (köprünün bekçisi gibi). Gimbal, gerçek köprüdeki gibi verilen açıya
GIMBAL_S'de döner (DroneLink.rotateGimbal, duration = 1).

Benzetme: arabayı gaz pedalıyla sürmek. Pedala basınca araba hemen değil, yavaş yavaş hızlanır; ayağını çekince
yavaşlayıp durur."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import numpy.typing as npt

from kasif.motion import INDOOR, STEP_MPS
from kasif.scale import TOF_OFFSET_M

Floats = npt.NDArray[np.float64]

MAX_HORIZONTAL_MPS, MAX_VERTICAL_MPS, MAX_YAW_RATE_DPS = 3.0, 2.0, 60.0  # köprünün kırptığı (Protocol.kt)
STICK_TIMEOUT_S = 0.5  # köprünün bekçisi: bu kadar stick gelmezse havada dur
RESPONSE_S = 0.35  # hızın komuta yaklaşmasının zaman sabiti
YAW_RESPONSE_S = 0.2  # ... dönüş hızınınki
GIMBAL_S = 1.0  # gimbal yeni açıya bu sürede döner: hızı açıyla değişir (köprü, DroneLink.rotateGimbal)
GIMBAL_MIN_DEG, GIMBAL_MAX_DEG = -90.0, 20.0  # köprünün sınırı (DroneLink.kt)
CLIMB_MPS = 0.5  # kalkış ve inişte dikey hız
TAKEOFF_M = 1.2  # kalkıştan sonra yerden yükseklik
LANDED_M = 0.05  # yere bu kadar yaklaşınca indi
PARKED_M = 0.04  # yerde duran drone'un kamerası yerden bu kadar yukarıda (LANDED_M'nin altında: inmiş sayılır)
BATTERY_S = 30 * 60.0  # dolu pil bu kadar uçuşta biter
TOF_MAX_M = 8.0  # ToF'un menzili (bundan uzaksa ölçüm yok)
BODY_NORTH_DEG = 78.0  # gövdenin kuzeyi haritanınkinden (gimbalinkinden) bu kadar ayrı: gerçekte her uçuşta başka, ilk
# gerçek uçuşta 78° (ILETISIM, "İki kuzey"). İkisi aynıyken gövdenin yönüne güvenen otopilot burada kusursuz, gerçekte
# hedefin yanına uçuyordu
SENSOR_STEP = 0.1  # DJI yüksekliği ve ToF'u 0,1'lik adımla verir (hızın adımı ve kısalığı: kasif.motion)
EDGE_M = (
    0.3  # alttaki yüzey bir adımda bundan çok alçalırsa (eşyanın kenarı) drone kendiliğinden alçalır: gerçek uçuşta
)
SINK_MPS, SINK_S = 0.12, 2.0  # ... iki kez 2 s'de 20–30 cm (2026-12-19), DJI'ın dikey hızı 0 gösterdi
GRAVITY = 9.81


@dataclass
class Drone:
    """Sanal dronun durumu. step her fizik adımında çağrılır; komutlar herhangi bir iş parçacığından gelebilir (çağıran
    kilitler)."""

    position: Floats  # KDA, m
    yaw_deg: float = 0.0
    gimbal_deg: float = 0.0  # gimbalin eğimi; yukarı artı
    flying: bool = True
    velocity: Floats = field(default_factory=lambda: np.zeros(3))
    yaw_rate: float = 0.0  # °/s
    acceleration: Floats = field(default_factory=lambda: np.zeros(3))
    battery: float = 100.0
    virtual_stick: bool = False
    gimbal_target: float | None = None
    gimbal_rate: float = 0.0  # °/s: son açı komutunun dönüş hızı
    command: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # ileri, sağ, yukarı (m/s), dönüş (°/s)
    command_at: float = -math.inf  # komutun geldiği an, s
    climb_to: float | None = None  # kalkış ya da iniş: yerden hedef yükseklik, m
    gps: bool = False  # açık alanda: GPS var, DJI'ın hız cetveli doğru
    under: float | None = None  # önceki adımda alttaki yüzeye uzaklık
    sinking_until: float = -math.inf  # kendiliğinden alçalma bu ana dek sürer, s
    start: Floats = field(default_factory=lambda: np.zeros(3))  # kalkış noktası (yükseklik buna göre)

    def __post_init__(self) -> None:
        # Kopya: verilen dizi yerinde değişmesin. Önceden çağıranın başlangıç dizisi drone'la birlikte kayıyordu;
        # keşifte haritanın gerçek yüzeye uzaklığı drone'un son yerine göre ölçülüyordu (2026-12-16).
        self.position = np.array(self.position, np.float64)
        self.start = self.position.copy()

    def stick(self, forward: float, right: float, up: float, yaw_rate: float, now: float) -> None:
        """Sanal çubuk komutu (köprünün stick mesajı); köprünün sınırlarıyla kırpılır."""
        self.command = (
            _clamp(forward, MAX_HORIZONTAL_MPS),
            _clamp(right, MAX_HORIZONTAL_MPS),
            _clamp(up, MAX_VERTICAL_MPS),
            _clamp(yaw_rate, MAX_YAW_RATE_DPS),
        )
        self.command_at = now

    def hover(self) -> None:
        """Dur komutu: hız komutu sıfırlanır."""
        self.command = (0.0, 0.0, 0.0, 0.0)

    def aim(self, pitch_deg: float) -> None:
        """Gimbalin hedef açısı, sınırlar içinde."""
        self.gimbal_target = min(GIMBAL_MAX_DEG, max(GIMBAL_MIN_DEG, pitch_deg))
        self.gimbal_rate = abs(self.gimbal_target - self.gimbal_deg) / GIMBAL_S

    def takeoff(self) -> None:
        self.flying, self.climb_to = True, TAKEOFF_M

    def land(self) -> None:
        self.climb_to = 0.0

    def step(self, dt: float, now: float, below: float | None) -> None:
        """Bir fizik adımı. now: şimdi, s (komutun yaşı için); below: alttaki yüzeye uzaklık, m (iniş ve kalkış)."""
        if not self.flying:
            self.velocity[:] = 0.0
            self.yaw_rate = 0.0
            return
        target = self._target(now, below)
        blend = 1.0 - math.exp(-dt / RESPONSE_S)
        previous = self.velocity.copy()
        self.velocity += (target[:3] - self.velocity) * blend
        self.acceleration = (self.velocity - previous) / dt
        self.yaw_rate += (target[3] - self.yaw_rate) * (1.0 - math.exp(-dt / YAW_RESPONSE_S))
        self.position += self.velocity * dt
        drop = 0.0 if below is None or self.under is None else below - self.under
        if drop > EDGE_M and self.climb_to is None:
            self.sinking_until = now + SINK_S
        self.under = below
        if now < self.sinking_until:
            self.position[2] += SINK_MPS * dt  # velocity'ye girmez: DJI de bunu görmüyor
        self.yaw_deg = _wrap(self.yaw_deg + self.yaw_rate * dt)
        if self.gimbal_target is not None:
            turn = self.gimbal_target - self.gimbal_deg
            self.gimbal_deg += math.copysign(min(abs(turn), self.gimbal_rate * dt), turn)
        self.battery = max(0.0, self.battery - 100.0 * dt / BATTERY_S)
        if self.climb_to == 0.0 and below is not None and below <= LANDED_M:
            self.flying, self.climb_to = False, None
            self.velocity[:] = 0.0

    @property
    def gain(self) -> float:
        """Gerçek hız ÷ DJI'ın hızı (kasif.motion)."""
        return 1.0 if self.gps else INDOOR

    def _target(self, now: float, below: float | None) -> Floats:
        """Hedef hız (KDA) ve dönüş hızı."""
        forward, right, up, turn = self.command
        if not self.virtual_stick or now - self.command_at > STICK_TIMEOUT_S:
            forward = right = up = turn = 0.0
        yaw = math.radians(self.yaw_deg)
        north = self.gain * (forward * math.cos(yaw) - right * math.sin(yaw))  # DJI çubuğu kendi cetveliyle izler
        east = self.gain * (forward * math.sin(yaw) + right * math.cos(yaw))
        down = -up
        if self.climb_to is not None and below is not None:  # kalkış ve iniş dikey hızı kendisi seçer
            gap = self.climb_to - below
            down = -math.copysign(min(CLIMB_MPS, abs(gap) / (4.0 * RESPONSE_S)), gap)  # aşmadan (kritik sönüm)
            if self.climb_to > 0.0 and abs(gap) < 0.02 and abs(self.velocity[2]) < 0.02:
                self.climb_to = None
        return np.array([north, east, down, turn])

    def camera(self) -> Floats:
        """Kameranın pozu, dünyada (KDA): kameradan dünyaya, kamera eksenleri OpenCV'deki gibi (x sağ, y aşağı,
        z ileri). Kamera dronun ortasında sayılır."""
        yaw, pitch = math.radians(self.yaw_deg), math.radians(self.gimbal_deg)
        forward = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)])
        right = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
        down = np.cross(forward, right)
        pose = np.eye(4)
        pose[:3, :3] = np.stack([right, down, forward], axis=1)
        pose[:3, 3] = self.position
        return pose

    def telemetry(self, t_ms: float, below: float | None, baro_drift_m: float = 0.0) -> dict[str, Any]:
        """Köprünün telem mesajı (KOPRU.md); DJI'ın adımlarıyla yuvarlanır. Tutum ivmeden: drone hızlanırken
        hızlandığı yöne eğilir."""
        yaw = math.radians(self.yaw_deg)
        forward = self.acceleration[0] * math.cos(yaw) + self.acceleration[1] * math.sin(yaw)
        right = -self.acceleration[0] * math.sin(yaw) + self.acceleration[1] * math.cos(yaw)
        pitch = -math.degrees(math.atan2(forward, GRAVITY))  # öne hızlanırken burun aşağı
        roll = math.degrees(math.atan2(right, GRAVITY))
        stamp = round(t_ms)
        north, east, down = self.velocity
        turn = math.radians(BODY_NORTH_DEG)  # DJI hızı gövdenin kuzeyine göre verir
        speed = (north * math.cos(turn) - east * math.sin(turn), north * math.sin(turn) + east * math.cos(turn), down)
        height = float(self.start[2] - self.position[2]) + baro_drift_m
        return {
            "type": "telem",
            "t": stamp,
            "att": [round(roll, 2), round(pitch, 2), round(_wrap(self.yaw_deg + BODY_NORTH_DEG), 2)],
            "att_t": stamp,
            "gimbal": [0.0, round(self.gimbal_deg, 2), round(self.yaw_deg, 2)],
            "gimbal_t": stamp,
            "flying": self.flying,
            "vel": [*(math.trunc(v / self.gain / STEP_MPS) * STEP_MPS for v in speed[:2]), _step(speed[2])],
            "alt": _step(height),
            # ToF algılayıcısı kameranın TOF_OFFSET_M altında (gerçek drone'da ölçüldü; ölçek bunu ekler)
            "tof": None if below is None or below > TOF_MAX_M else _step(below - TOF_OFFSET_M),
            "bat": round(self.battery),
            "rc": [0.0, 0.0, 0.0, 0.0],
            "vs": {"on": self.virtual_stick},
            "gps": [0.0, 0.0, 14.0] if self.gps else None,  # enlem ve boylam uydurma: yalnız "GPS var" demek
            "pos_src": "GPS" if self.gps else "MVO",
            "vision": True,
        }


def _clamp(value: float, limit: float) -> float:
    return max(-limit, min(limit, float(value)))


def _wrap(degrees: float) -> float:
    """−180…180."""
    return (degrees + 180.0) % 360.0 - 180.0


def _step(value: float) -> float:
    return round(round(value / SENSOR_STEP) * SENSOR_STEP, 1)
