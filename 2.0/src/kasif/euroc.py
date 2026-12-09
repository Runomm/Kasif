"""EuRoC MAV veri seti (ASL biçimi): gerçek bir drone'un kamerası ve Vicon'la ölçülmüş gerçek konum
(docs/bilesenler/VERI_TESTI.md).

Biçim (dizi klasöründe mav0/; "The EuRoC micro aerial vehicle datasets", 2016):
- cam0/data.csv: "zaman [ns],dosya"; kareler cam0/data/ altında, 752 × 480, gri, 20 Hz.
- cam0/sensor.yaml: kamera (fu, fv, cu, cv), mercek bozulması (radtan: k1, k2, p1, p2) ve kameranın gövdeye göre yeri
  (T_BS: kameradan gövdeye).
- state_groundtruth_estimate0/data.csv: gövdenin (IMU) dünyadaki yeri ve yönü (dördeyin w, x, y, z sırasıyla), 200 Hz.
  Dünya Vicon'unki; z yukarı, yerçekimine hizalı.
- pointcloud0/data.ply: odanın lazer taraması (Leica MS50, ~3,2 milyon nokta), aynı dünyada; zemin z ≈ 0'da. ToF'un
  taklidi (Ground) ve haritanın doğruluğu için.

Okuyucu diziyi tum.Sequence olarak verir; veri testi ve zincir onu TUM dizisi gibi kullanır. Kameranın gerçek pozu
gövdeninkinden bulunur (T_WC = T_WB · T_BS). Kareler bozulması giderilerek okunur (tum.undistorted); gri kare
cv2.imread'le zaten üç kanal okunur."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import numpy.typing as npt

from kasif import tum
from kasif.engine import Floats

TRUTH = "mav0/state_groundtruth_estimate0/data.csv"  # dizi klasörüne göre; veri testi dizileri bununla bulur
SCAN = "mav0/pointcloud0/data.ply"  # odanın lazer taraması
CELL_M = 0.05  # taramanın yatay ızgarasının hücresi
TOF_RADIUS_M = 0.1  # ToF'un altında baktığı yerin yarıçapı (yaklaşık; DJI ışının genişliğini yayımlamıyor)


def load(folder: Path) -> tum.Sequence:
    """Dizinin klasörünü (içinde mav0/) okur."""
    mav = folder / "mav0"
    sensor = (mav / "cam0" / "sensor.yaml").read_text(encoding="utf-8")
    fu, fv, cu, cv = _numbers(sensor, "intrinsics")
    width, height = (int(v) for v in _numbers(sensor, "resolution"))
    body_camera = np.array(_numbers(sensor, "data")).reshape(4, 4)
    rgb = [(int(stamp) / 1e9, f"cam0/data/{name}") for stamp, name in _rows(mav / "cam0" / "data.csv")]
    body = np.array([[float(v) for v in row[:8]] for row in _rows(folder / TRUTH)])
    intrinsics = np.array([[fu, 0.0, cu], [0.0, fv, cv], [0.0, 0.0, 1.0]])
    sequence = tum.Sequence(mav, rgb, [], camera_truth(body, body_camera), intrinsics)
    return tum.undistorted(sequence, tuple(_numbers(sensor, "distortion_coefficients")), (width, height))


def camera_truth(body: Floats, body_camera: Floats) -> Floats:
    """Gövdenin gerçek konum tablosundan (zaman ns, x, y, z, qw, qx, qy, qz) kameranınki, TUM biçiminde (zaman s, x, y,
    z, qx, qy, qz, qw). body_camera: kameradan gövdeye (T_BS)."""
    w, v = body[:, 4], body[:, 5:8]
    shift = body_camera[:3, 3]
    turned = shift + 2 * w[:, None] * np.cross(v, shift) + 2 * np.cross(v, np.cross(v, shift))  # R_WB · t_BS
    qw, qx, qy, qz = quaternion(body_camera[:3, :3])  # q_WC = q_WB ⊗ q_BS
    qv = np.array([qx, qy, qz])
    product_w = w * qw - v @ qv
    product_v = w[:, None] * qv + qw * v + np.cross(v, qv)
    out: Floats = np.column_stack([body[:, 0] / 1e9, body[:, 1:4] + turned, product_v, product_w])
    return out


def quaternion(rotation: Floats) -> tuple[float, float, float, float]:
    """Dönme matrisinin birim dördeyini: (w, x, y, z), w ≥ 0."""
    trace = float(np.trace(rotation))
    if trace > 0:
        s = 2 * np.sqrt(trace + 1)
        q = (
            s / 4,
            (rotation[2, 1] - rotation[1, 2]) / s,
            (rotation[0, 2] - rotation[2, 0]) / s,
            (rotation[1, 0] - rotation[0, 1]) / s,
        )
    else:
        i = int(np.argmax(np.diag(rotation)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = 2 * np.sqrt(1 + rotation[i, i] - rotation[j, j] - rotation[k, k])
        parts = [0.0, 0.0, 0.0]
        parts[i] = s / 4
        parts[j] = (rotation[j, i] + rotation[i, j]) / s
        parts[k] = (rotation[k, i] + rotation[i, k]) / s
        q = ((rotation[k, j] - rotation[j, k]) / s, *parts)
    sign = -1.0 if q[0] < 0 else 1.0
    w, x, y, z = (sign * float(value) for value in q)
    return w, x, y, z


class Ground:
    """Odanın lazer taramasından bir noktanın tam altındaki ilk yüzey: veri setinde ToF'un taklidi. Gerçek ToF gibi
    eşyanın üstünde eşyayı ölçer. Tarama yatay bir ızgaraya dizilir; sorgu, çevredeki hücrelerin noktalarına bakar."""

    def __init__(self, points: Floats) -> None:
        keys = self._key(np.floor(points[:, :2] / CELL_M).astype(np.int64))
        order = np.argsort(keys, kind="stable")
        self._keys = keys[order]
        self.points: Floats = points[order]  # taramanın noktaları (dünyada), ızgaranın sırasında

    @classmethod
    def load(cls, folder: Path) -> Ground:
        """Dizinin klasöründeki taramayı (ASCII PLY: x, y, z, ...) okur."""
        path = folder / SCAN
        with path.open(encoding="ascii") as f:
            header = 0
            for line in f:
                header += 1
                if line.strip() == "end_header":
                    break
        points = np.loadtxt(path, skiprows=header, usecols=(0, 1, 2), dtype=np.float64)
        return cls(points)

    def below(self, position: Floats) -> float | None:
        """position'ın (dünyada, m) TOF_RADIUS_M çevresinde, ondan aşağıdaki en yüksek noktanın z'si; yoksa None."""
        x, y, z = (float(v) for v in position[:3])
        reach = int(np.ceil(TOF_RADIUS_M / CELL_M))
        cx, cy = int(np.floor(x / CELL_M)), int(np.floor(y / CELL_M))
        best: float | None = None
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                key = int(self._key(np.array([[cx + dx, cy + dy]]))[0])
                lo = int(np.searchsorted(self._keys, key, side="left"))
                hi = int(np.searchsorted(self._keys, key, side="right"))
                p = self.points[lo:hi]
                p = p[(np.hypot(p[:, 0] - x, p[:, 1] - y) <= TOF_RADIUS_M) & (p[:, 2] < z)]
                if p.size:
                    top = float(p[:, 2].max())
                    best = top if best is None else max(best, top)
        return best

    @staticmethod
    def _key(cells: npt.NDArray[np.int64]) -> npt.NDArray[np.int64]:
        key: npt.NDArray[np.int64] = cells[:, 0] * 1_000_000 + cells[:, 1]  # hücreler ±500 000'den küçük: tek anlamlı
        return key


def _numbers(text: str, key: str) -> list[float]:
    """YAML'daki "key: [a, b, ...]" listesi (birden çok satıra yayılabilir)."""
    found = re.search(rf"^\s*{key}:\s*\[([^\]]*)\]", text, re.MULTILINE)
    if found is None:
        raise ValueError(f"sensor.yaml'da {key} yok")
    return [float(v) for v in found.group(1).replace("\n", " ").split(",") if v.strip()]


def _rows(path: Path) -> list[list[str]]:
    return [line.split(",") for line in path.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
