"""ICL-NUIM oturma odasının sahneye hazırlanması (docs/bilesenler/SIMULASYON.md).

Veri setinin modeli (living-room.obj) ışığı pişmiş dokularla (lightmaps/*.exr) gelir. EXR'ler yarım duyarlıklı ve
ZIP sıkıştırmalı; bu bilgisayardaki OpenCV EXR okumuyor, biçim basit olduğu için okuyucu burada. Dokular 8 bitlik
PNG'ye çevrilir (pozlama: bütün dokuların %99'luk parlaklığı 1 olur; sRGB'ye yaklaşık 2,2 gama) ve MTL yeniden yazılır.
Veri setinin MTL'sindeki adlar dosyalarınkiyle birkaç yerde tutmuyor (ALIASES)."""

from __future__ import annotations

import shutil
import struct
import zlib
from pathlib import Path

import cv2
import numpy as np
import numpy.typing as npt

Floats32 = npt.NDArray[np.float32]

EXR_MAGIC = b"\x76\x2f\x31\x01"
HALF, ZIP = 1, 3  # EXR'nin kanal türü ve sıkıştırma kodu
ZIP_LINES = 16  # ZIP sıkıştırmada bir bloktaki satır
ALIASES = {"balconyceliing": "balconyceiling", "windowframes": "windowsframes"}  # MTL'deki ad → dosyanın adı
BRIGHT_PERCENTILE = 99.0  # pozlama: dokuların bu yüzdelik parlaklığı beyaz olur
GAMMA = 2.2


def read_exr(path: Path) -> Floats32:
    """Tarama satırlı, ZIP sıkıştırmalı, yarım duyarlıklı EXR → (h, w, kanal), kanallar dosyadaki (alfabetik) sırayla.
    ZIP'te her blok zlib'le sıkıştırılmıştır; açılınca baytlar önce bir öngörüyle (her bayt bir öncekine göre farkıyla)
    sonra iç içe (çiftler ve tekler ayrı yarılarda) yazılmıştır: ikisi de geri alınır."""
    data = path.read_bytes()
    if data[:4] != EXR_MAGIC:
        raise ValueError(f"{path.name}: EXR değil")
    pos, header = 8, {}
    while data[pos] != 0:
        name_end = data.index(b"\0", pos)
        kind_end = data.index(b"\0", name_end + 1)
        size = struct.unpack_from("<i", data, kind_end + 1)[0]
        header[data[pos:name_end].decode()] = data[kind_end + 5 : kind_end + 5 + size]
        pos = kind_end + 5 + size
    pos += 1
    channels, raw, p = [], header["channels"], 0
    while raw[p] != 0:
        end = raw.index(b"\0", p)
        channels.append(struct.unpack_from("<i", raw, end + 1)[0])
        p = end + 1 + 16
    if any(kind != HALF for kind in channels) or header["compression"][0] != ZIP:
        raise ValueError(f"{path.name}: yalnız yarım duyarlıklı ve ZIP sıkıştırmalı EXR okunur")
    x0, y0, x1, y1 = struct.unpack("<4i", header["dataWindow"])
    width, height = x1 - x0 + 1, y1 - y0 + 1
    blocks = (height + ZIP_LINES - 1) // ZIP_LINES
    image = np.zeros((height, width, len(channels)), np.float32)
    for offset in struct.unpack_from(f"<{blocks}Q", data, pos):
        y, size = struct.unpack_from("<ii", data, offset)
        packed = np.frombuffer(zlib.decompress(data[offset + 8 : offset + 8 + size]), np.uint8).astype(np.int64)
        undone = (np.cumsum(np.concatenate([[packed[0]], packed[1:] - 128])) & 0xFF).astype(np.uint8)
        half = (len(undone) + 1) // 2
        joined = np.empty_like(undone)
        joined[0::2], joined[1::2] = undone[:half], undone[half:]
        rows = min(ZIP_LINES, height - (y - y0))
        image[y - y0 : y - y0 + rows] = joined.view("<f2").reshape(rows, len(channels), width).transpose(0, 2, 1)
    return image


def prepare(source: Path, out: Path) -> Path:
    """Veri setinin model klasöründen (living-room.obj, .mtl, lightmaps/) sahneyi hazırlar; OBJ'nin yolunu döndürür."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "dokular").mkdir(exist_ok=True)
    maps = {}
    for exr in sorted((source / "lightmaps").glob("*.exr")):
        abgr = read_exr(exr)  # kanallar alfabetik: A, B, G, R
        maps[_plain(exr.stem)] = (exr.stem.rstrip("_"), abgr[..., [3, 2, 1]])
    bright = float(np.percentile(np.concatenate([rgb.reshape(-1, 3) for _, rgb in maps.values()]), BRIGHT_PERCENTILE))
    exposure = 1.0 / max(bright, 1e-6)
    for name, rgb in maps.values():
        srgb = np.clip(rgb * exposure, 0.0, 1.0) ** (1.0 / GAMMA)
        cv2.imwrite(str(out / "dokular" / f"{name}.png"), (srgb[..., ::-1] * 255).round().astype(np.uint8))
    lines = []
    for line in (source / "living-room.mtl").read_text().splitlines():
        if line.startswith("map_Kd"):
            wanted = _plain(Path(line.split()[1]).stem)
            line = f"map_Kd dokular/{maps[ALIASES.get(wanted, wanted)][0]}.png"
        lines.append(line)
    (out / "living-room.mtl").write_text("\n".join(lines) + "\n")
    shutil.copy(source / "living-room.obj", out / "living-room.obj")
    return out / "living-room.obj"


def _plain(stem: str) -> str:
    """Adların karşılaştırılan hâli: alt çizgisiz, küçük harf."""
    return stem.replace("_", "").lower()
