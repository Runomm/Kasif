"""ICL-NUIM okuyucusu (kasif.icl): yapay bir dizi (iki kare, derinlik, gerçek yol). Gerçek yolun k. satırı k. karenin;
pozların y ekseni çevrilir (veri setinin kendi kuralında y ters)."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from kasif import icl


def make_icl(folder: Path) -> Path:
    """Üç kare (0, 1, 2); 0. karenin gerçek yeri yok. 1. kare (0, 0.5, 0)'da, 2. kare (1, 0.5, 0)'da, dönmesiz."""
    (folder / "rgb").mkdir(parents=True)
    (folder / "depth").mkdir()
    lines = []
    for k in range(3):
        cv2.imwrite(str(folder / "rgb" / f"{k}.png"), np.zeros((4, 4, 3), np.uint8))
        cv2.imwrite(str(folder / "depth" / f"{k}.png"), np.full((4, 4), 5000 * (k + 1), np.uint16))
        lines.append(f"{k} depth/{k}.png {k} rgb/{k}.png")
    (folder / "associations.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    truth = ["1 0 0.5 0 0 0 0 1", "2 1 0.5 0 0 0 0 1"]
    (folder / "livingRoom9.gt.freiburg").write_text("\n".join(truth) + "\n", encoding="utf-8")
    return folder


def test_icl_sequence(tmp_path: Path) -> None:
    sequence = icl.load(make_icl(tmp_path / "living_room_traj9_frei_png"))
    assert len(sequence.rgb) == 3
    assert sequence.time(2) == pytest.approx(2 / icl.RATE)
    assert sequence.intrinsics is not None
    assert sequence.intrinsics[1, 1] == 480.0  # odak artı: görüntüler olağan sırada
    assert sequence.pose(0) is None  # 0. karenin gerçek yeri yok
    pose = sequence.pose(2)
    assert pose is not None
    assert pose[:3, 3] == pytest.approx([1.0, -0.5, 0.0])  # y çevrildi
    assert pose[:3, :3] == pytest.approx(np.eye(3))
    depth = sequence.depth_image(1)
    assert depth is not None
    assert float(depth[0, 0]) == pytest.approx(2.0)


def test_flip_turns_rotations_consistently() -> None:
    """z çevresinde 90°'lik dönme, y çevrilince −90° olur (S · R · S)."""
    half = np.sqrt(0.5)
    row = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, half, half])  # k, x, y, z, qx, qy, qz, qw
    flipped = icl._flipped(row)
    assert flipped[0] == pytest.approx(1 / icl.RATE)
    assert flipped[4:8] == pytest.approx([0.0, 0.0, -half, half])
