"""Sahte motor: bilinen bir sanal odadan kusursuz derinlik ve poz üretir (docs/bilesenler/MOTOR.md; KALITE.md).

Gerçek Nested'in yerine testlerde kullanılır: cevap kesin bilindiği için motoru kullanan her parça (kalite testi, GPU
süreci) kesin denetlenir. Oda, tabanı z = 0'da duran, kenarları eksenlere paralel bir kutudur (dünya: z yukarı).
Karelerin pozu kimliklerinden bulunur: test, her kimliğin kameradan dünyaya pozunu veren bir işlev verir.

Ekran kartı sürecinin testleri için gecikme (kare başına süre), bellek (kare başına GB) ve hata taklidi de yapar. Hata
belirli bir kareyi içeren pencerede çıkar (istisna, sürecin ölmesi ya da takılma); sayaçla değil kimlikle tetiklendiği
için yeniden başlatılan süreçte aynı pencere yine hata verir, başka pencere vermez."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from kasif.engine import Floats, Floats32, Result, Window, processed_size, relative, scale_intrinsics

FOCAL_RATIO = 0.75  # kamera bilgisi verilmezse odak = 0,75 × genişlik (~67° yatay görüş; Mini 3'e yakın)
PRINT_SIZE = 256  # sahte parmak izinin uzunluğu
PRINT_SCALE_M = 0.5  # sahte iz: yer ya da bakış (1 m'lik vektör) bu kadar değişince benzerlik belirgin düşer
_PRINT = np.random.default_rng(7)
_PRINT_AXES = _PRINT.normal(size=(PRINT_SIZE, 6)) / PRINT_SCALE_M
_PRINT_PHASES = _PRINT.uniform(0.0, 2 * np.pi, PRINT_SIZE)


@dataclass(frozen=True)
class Room:
    """Eksenlere paralel kutu oda, metre: x [−half_x, half_x], y [−half_y, half_y], z [0, height]."""

    half_x: float = 3.0
    half_y: float = 2.5
    height: float = 2.6

    def depth(self, pose: Floats, intrinsics: Floats, size: tuple[int, int]) -> Floats32:
        """pose'daki (kameradan dünyaya) kameranın derinlik görüntüsü: her pikselin ışını odanın yüzeyine kadar.
        Derinlik optik eksen boyunca: ışın yönünün z bileşeni 1 olduğundan ışının parametresi derinliğin kendisi."""
        width, height = size
        u, v = np.meshgrid(np.arange(width) + 0.5, np.arange(height) + 0.5)
        rays = np.stack([u, v, np.ones_like(u)], axis=-1) @ np.linalg.inv(intrinsics).T  # kamerada, z = 1
        directions = rays @ pose[:3, :3].T  # dünyada
        origin = pose[:3, 3]
        hits = np.full(u.shape, np.inf)
        bounds = ((-self.half_x, self.half_x), (-self.half_y, self.half_y), (0.0, self.height))
        for axis, (low, high) in enumerate(bounds):
            d = directions[..., axis]
            with np.errstate(divide="ignore", invalid="ignore"):
                for plane in (low, high):
                    t = (plane - origin[axis]) / d
                    hits = np.where((t > 1e-9) & (t < hits), t, hits)
        depth: Floats32 = hits.astype(np.float32)
        return depth


@dataclass
class FakeEngine:
    """kasif.engine.Engine'in sahte gerçeklemesi. poses: kimlik → kameradan dünyaya poz (4 × 4)."""

    poses: Callable[[int], Floats]
    room: Room = Room()
    seconds_per_frame: float = 0.0  # her pencere kare sayısı × bu kadar bekler (gerçek motorun süresini taklit)
    base_gb: float = 3.5  # bildirilen bellek: base_gb + kare sayısı × frame_gb (Nested: ~3,65 + 0,54 GB/kare)
    frame_gb: float = 0.54
    available: float = 6.94  # bildirilen kullanılabilir bellek, GB (Nested'de yükledikten sonra: tutulan + boş)
    fail_on: int | None = None  # bu kimlikteki kareyi içeren pencerede RuntimeError
    crash_on: int | None = None  # ... süreç ölür: sürücü çökmesi taklidi (yalnız ayrı süreçte)
    hang_on: int | None = None  # ... takılır (uzun uyku)
    overflow_above: int | None = None  # pencere bundan çok kareliyse süre overflow_factor katı: bellek taşması taklidi
    overflow_factor: float = 3.0
    closed: bool = False

    def run(self, window: Window) -> Result:
        start = time.perf_counter()
        if self.fail_on in window.ids:
            raise RuntimeError(f"sahte motor: {self.fail_on} kimlikli karede bilerek hata")
        if self.crash_on in window.ids:
            os._exit(3)
        if self.hang_on in window.ids:
            time.sleep(3600)
        height, width = window.images[0].shape[:2]
        size = processed_size(width, height)
        if window.intrinsics is not None:
            intrinsics = scale_intrinsics(window.intrinsics, (width, height), size)
        else:
            focal = FOCAL_RATIO * size[0]
            intrinsics = np.array([[focal, 0.0, size[0] / 2], [0.0, focal, size[1] / 2], [0.0, 0.0, 1.0]])
        world = np.stack([self.poses(i) for i in window.ids])
        depth = np.stack([self.room.depth(pose, intrinsics, size) for pose in world]).astype(np.float32)
        count = len(window.images)
        overflow = self.overflow_above is not None and count > self.overflow_above
        time.sleep(self.seconds_per_frame * count * (self.overflow_factor if overflow else 1.0))
        return Result(
            ids=list(window.ids),
            depth=depth,
            confidence=np.ones_like(depth),
            intrinsics=np.broadcast_to(intrinsics, (count, 3, 3)).copy(),
            poses=relative(world),
            size=size,
            scale=1.0,
            seconds=time.perf_counter() - start,
            peak_gb=self.base_gb + count * self.frame_gb,
            fingerprints=np.stack([fingerprint(pose) for pose in world]),
        )

    def available_gb(self) -> float:
        return self.available

    def close(self) -> None:
        self.closed = True


@dataclass(frozen=True)
class Orbit:
    """Testlerin yörüngesi: kamera odanın ortasında height yükseklikte, radius yarıçaplı bir çemberde ilerler. Her
    kimlikte step_deg döner ve tilt_deg aşağı bakar. Süreçten sürece taşınabilir (işlev değil, nesne)."""

    step_deg: float = 15.0
    radius: float = 0.3
    height: float = 1.5
    tilt_deg: float = 20.0

    def __call__(self, index: int) -> Floats:
        heading, tilt = np.radians(self.step_deg * index), np.radians(self.tilt_deg)
        position = np.array([self.radius * np.cos(heading), self.radius * np.sin(heading), self.height])
        ahead = np.array([np.cos(heading) * np.cos(tilt), np.sin(heading) * np.cos(tilt), -np.sin(tilt)])
        return look_at(position, position + ahead)


@dataclass(frozen=True)
class FakeSpec:
    """Sahte motoru ekran kartı sürecinde kurmanın tarifi (kasif.engine_process); alanlar FakeEngine'inkiler."""

    orbit: Orbit = Orbit()
    load_seconds: float = 0.0  # kurulurken bekler: model yüklemenin taklidi
    fail_build: bool = False  # kurulamama taklidi (ör. ağırlık dosyası yok)
    seconds_per_frame: float = 0.0
    available: float = 6.94
    fail_on: int | None = None
    crash_on: int | None = None
    hang_on: int | None = None
    overflow_above: int | None = None
    overflow_factor: float = 3.0

    def build(self) -> FakeEngine:
        time.sleep(self.load_seconds)
        if self.fail_build:
            raise RuntimeError("sahte motor bilerek kurulamadı")
        return FakeEngine(
            self.orbit,
            seconds_per_frame=self.seconds_per_frame,
            available=self.available,
            fail_on=self.fail_on,
            crash_on=self.crash_on,
            hang_on=self.hang_on,
            overflow_above=self.overflow_above,
            overflow_factor=self.overflow_factor,
        )


def fingerprint(pose: Floats) -> Floats32:
    """Sahte parmak izi: kameranın yerinin ve bakışının düzgün bir işlevi (rastgele Fourier öznitelikleri, birim
    uzunlukta). Yakın pozların izi benzer; aynı pozunki aynı."""
    values = np.cos(_PRINT_AXES @ np.concatenate([pose[:3, 3], pose[:3, 2]]) + _PRINT_PHASES)
    out: Floats32 = (values / np.linalg.norm(values)).astype(np.float32)
    return out


def look_at(position: Floats, target: Floats) -> Floats:
    """position'daki, target'a bakan kameranın pozu (kameradan dünyaya; OpenCV ekseni: x sağ, y aşağı, z ileri).
    Dünyada z yukarı; kamera ufku düz tutar. Testlerde yörünge kurmak için."""
    forward = target - position
    forward = forward / np.linalg.norm(forward)
    right = np.cross(forward, np.array([0.0, 0.0, 1.0]))
    if np.linalg.norm(right) < 1e-9:  # dümdüz aşağı ya da yukarı bakış: sağ yön keyfî seçilir
        right = np.array([1.0, 0.0, 0.0])
    right = right / np.linalg.norm(right)
    down = np.cross(forward, right)
    pose = np.eye(4)
    pose[:3, :3] = np.stack([right, down, forward], axis=1)
    pose[:3, 3] = position
    return pose
