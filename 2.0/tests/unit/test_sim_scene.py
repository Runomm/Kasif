"""Sahne (kasif.sim.scene) ve ICL-NUIM hazırlığı (kasif.sim.icl): ışın izlemeyle görüntü ve derinlik, ToF ve çarpışma
sorguları, EXR okuyucu."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

import cv2
import numpy as np
import pytest

from kasif.sim import icl
from kasif.sim.drone import Drone
from kasif.sim.scene import BRICK, MORTAR, SKY, MeshScene, _outside

SIZE = (160, 90)
CAMERA = np.array([[120.0, 0.0, 80.0], [0.0, 120.0, 45.0], [0.0, 0.0, 1.0]])


@pytest.fixture(scope="module")
def room() -> MeshScene:
    """4 × 5 × 2,6 m oda; kuzeydoğusunda 0,6 × 0,6 × 0,8 m bir kutu (sahnede x = 1, z = −1: KDA'da kuzey 1, doğu 1)."""
    return MeshScene.box(4.0, 5.0, 2.6, boxes=((1.0, -1.0, 0.6, 0.6, 0.8),))


def test_depth_is_exact_and_the_view_is_textured(room: MeshScene) -> None:
    d = Drone(np.array([0.0, 0.0, -1.2]))
    for yaw, pitch, expected in ((0.0, 0.0, 2.5), (90.0, 0.0, 2.0), (180.0, -45.0, 1.2 / math.sin(math.radians(45)))):
        d.yaw_deg, d.gimbal_deg = yaw, pitch
        rgb, depth = room.view(d.camera(), CAMERA, SIZE)
        assert rgb.shape == (90, 160, 3)
        assert rgb.dtype == np.uint8
        assert depth.shape == (90, 160)
        assert depth[45, 80] == pytest.approx(expected, abs=0.03)
        assert rgb.std() > 5.0  # desenli: düz renk değil
        assert (depth > 0).all()  # kapalı odada her piksel bir yüzey görür


def test_z_up_file_stands_upright(tmp_path: Path) -> None:
    """Yukarısı z olan dosya (Habitat'ın taramaları): 1 × 2, 3 yüksek kutu z_up ile dik durur; scale birimi çevirir."""
    (tmp_path / "kutu.obj").write_text(
        "v 0 0 0\nv 1 0 0\nv 1 2 0\nv 0 2 0\nv 0 0 3\nv 1 0 3\nv 1 2 3\nv 0 2 3\n"
        "f 1 3 2\nf 1 4 3\nf 5 6 7\nf 5 7 8\nf 1 2 6\nf 1 6 5\nf 2 3 7\nf 2 7 6\nf 3 4 8\nf 3 8 7\nf 4 1 5\nf 4 5 8\n"
    )
    low, high = MeshScene.load(tmp_path / "kutu.obj", z_up=True).bounds
    np.testing.assert_allclose(low, [0.0, 0.0, -3.0], atol=1e-6)  # KDA: dosyada y = kuzey, x = doğu, z = yukarı
    np.testing.assert_allclose(high, [2.0, 1.0, 0.0], atol=1e-6)
    assert MeshScene.load(tmp_path / "kutu.obj", z_up=True, scale=0.5).bounds[0][2] == pytest.approx(-1.5)


def test_outdoors_the_ground_goes_on_beyond_the_scan(tmp_path: Path) -> None:
    """Dış mekân taraması bitince uçurum değil düz zemin sürer; plan (sınırlar) yalnız taranan yeri kapsar."""
    (tmp_path / "bahce.obj").write_text("v -5 0 -5\nv 5 0 -5\nv 5 0 5\nv -5 1 5\nf 1 2 3\nf 1 3 4\n")
    scene = MeshScene.load(tmp_path / "bahce.obj", ground=(90, 110, 70), below=0.1)
    low, high = scene.bounds
    assert (high - low)[:2] == pytest.approx([10.0, 10.0])
    far = np.array([500.0, 300.0, -1.2])  # KDA: taramanın çok dışında, 1,2 m yukarıda
    assert scene.below(far) == pytest.approx(1.1, abs=0.01)
    image, depth = scene.view(Drone(far).camera(), CAMERA, SIZE)
    assert depth[-1].min() > 0  # alt satır zemini görüyor
    assert image[0].std(axis=0).max() == 0.0  # üst satır gök: düz, mavisi ağır
    assert image[0, 0, 2] > image[0, 0, 0]


def test_outside_is_sky_above_the_horizon_and_bricks_below() -> None:
    """Pencereden görünen dış (ışın yüzeye çarpmadı): ICL-NUIM'in görüntülerindeki gibi gök ve tuğla duvar."""
    colors = _outside(np.array([[0.0, 1.0, -1.0], [0.3, -0.5, -1.0], [-0.2, -0.1, 1.0]]))  # sahnede y yukarı
    assert (colors[0] == SKY).all()
    for color in colors[1:]:
        assert (color == BRICK).all() or (color == MORTAR).all()


def test_ground_below_and_clearance(room: MeshScene) -> None:
    assert room.below(np.array([0.0, 0.0, -1.2])) == pytest.approx(1.2)
    assert room.below(np.array([1.0, 1.0, -1.2])) == pytest.approx(1.2 - 0.8)  # kutunun üstü
    assert room.clearance(np.array([0.0, 0.0, -1.2])) == pytest.approx(math.hypot(0.7, 0.4, 0.7), abs=1e-4)  # kutu
    assert room.clearance(np.array([0.0, 1.9, -1.2])) == pytest.approx(0.1)  # doğu duvarı
    walls = room.distance(np.array([[0.0, 1.9, -1.2], [0.0, -1.8, -1.2], [-2.3, 0.0, -2.5]]))  # doğu, batı, güney
    np.testing.assert_allclose(walls, [0.1, 0.2, 0.1], atol=1e-4)
    assert room.below(np.array([0.0, 0.0, 5.0])) is None  # odanın altında: aşağıda yüzey yok


def _write_exr(path: Path, rgba: np.ndarray) -> None:
    """Okuyucunun tersi (deneme için): yarım duyarlıklı, ZIP sıkıştırmalı, kanallar A, B, G, R."""
    height, width, _ = rgba.shape

    def attribute(name: str, kind: str, value: bytes) -> bytes:
        return name.encode() + b"\0" + kind.encode() + b"\0" + struct.pack("<i", len(value)) + value

    channels = (
        b"".join(name.encode() + b"\0" + struct.pack("<i", 1) + bytes(4) + struct.pack("<ii", 1, 1) for name in "ABGR")
        + b"\0"
    )
    window = struct.pack("<4i", 0, 0, width - 1, height - 1)
    header = (
        attribute("channels", "chlist", channels)
        + attribute("compression", "compression", bytes([3]))
        + attribute("dataWindow", "box2i", window)
        + attribute("displayWindow", "box2i", window)
        + attribute("lineOrder", "lineOrder", bytes([0]))
        + b"\0"
    )
    blocks = []
    for y in range(0, height, 16):
        rows = rgba[y : y + 16][..., [3, 2, 1, 0]].astype("<f2")  # A, B, G, R
        raw = np.frombuffer(rows.transpose(0, 2, 1).tobytes(), np.uint8)
        interleaved = np.concatenate([raw[0::2], raw[1::2]])
        diff = np.concatenate([[interleaved[0]], (np.diff(interleaved.astype(np.int64)) + 128) & 0xFF]).astype(np.uint8)
        packed = zlib.compress(diff.tobytes())
        blocks.append(struct.pack("<ii", y, len(packed)) + packed)
    start = 8 + len(header) + 8 * len(blocks)
    offsets, at = [], start
    for block in blocks:
        offsets.append(at)
        at += len(block)
    body = icl.EXR_MAGIC + struct.pack("<i", 2) + header + struct.pack(f"<{len(offsets)}Q", *offsets) + b"".join(blocks)
    path.write_bytes(body)


def test_exr_reader_undoes_zip_prediction_and_interleaving(tmp_path: Path) -> None:
    rng = np.random.default_rng(3)
    rgba = rng.uniform(0.0, 4.0, (40, 24, 4)).astype(np.float16).astype(np.float32)
    _write_exr(tmp_path / "deneme.exr", rgba)
    abgr = icl.read_exr(tmp_path / "deneme.exr")
    assert abgr.shape == (40, 24, 4)
    assert abgr[..., [3, 2, 1, 0]] == pytest.approx(rgba)


def test_prepare_converts_lightmaps_and_rewrites_the_materials(tmp_path: Path) -> None:
    """ICL'nin MTL'sindeki ad (window_frames) dosyanınkinden (windows_frames_.exr) farklı: eşlenir."""
    source = tmp_path / "model"
    (source / "lightmaps").mkdir(parents=True)
    _write_exr(source / "lightmaps" / "windows_frames_.exr", np.full((16, 16, 4), 0.5, np.float32))
    (source / "living-room.mtl").write_text(
        "newmtl window_frames\nKd 1.0 1.0 1.0\nmap_Kd lightmaps/window_frames.exr\n"
    )
    (source / "living-room.obj").write_text("mtllib living-room.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    obj = icl.prepare(source, tmp_path / "sahne")
    assert obj.exists()
    assert "map_Kd dokular/windows_frames.png" in (tmp_path / "sahne" / "living-room.mtl").read_text()
    image = cv2.imread(str(tmp_path / "sahne" / "dokular" / "windows_frames.png"))
    assert image.shape == (16, 16, 3)
    assert image.mean() == pytest.approx(255, abs=1)  # tek renk: pozlamayla beyaz
