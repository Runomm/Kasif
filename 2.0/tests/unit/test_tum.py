"""TUM RGB-D okuyucusu (kasif.tum): dosya listeleri, renk sırası, derinliğin eşleşmesi ve gerçek pozun kestirimi.
Yapay dizi conftest.make_tum_sequence'tan: 10 Hz kare, kamera 100°/s döner ve 1 m/s gider."""

from pathlib import Path

import numpy as np
import pytest

from kasif import evaluation, tum


def test_reads_lists_images_and_depth(tmp_path: Path, tum_maker) -> None:
    sequence = tum.load(tum_maker(tmp_path / "s"))
    assert len(sequence.rgb) == 5
    assert len(sequence.depth) == 4
    assert sequence.time(2) == pytest.approx(100.2)
    image = sequence.image(0)
    assert image.shape == (6, 8, 3)
    assert image[0, 0].tolist() == [0, 0, 255]
    depth = sequence.depth_image(1)
    assert depth is not None
    assert np.allclose(depth, 2.0)
    assert sequence.depth_image(4) is None  # yakında derinlik yok


def test_pose_is_interpolated_between_measurements(tmp_path: Path, tum_maker) -> None:
    sequence = tum.load(tum_maker(tmp_path / "s"))
    pose = sequence.pose(2)
    assert pose is not None
    assert pose[:3, 3] == pytest.approx([0.2, 0.0, 0.0], abs=1e-6)
    assert evaluation.angle(pose[:3, :3]) == pytest.approx(20.0, abs=1e-3)
    assert tum.pose_at(sequence.truth, 99.0) is None  # ölçümlerden önce
    assert tum.pose_at(sequence.truth, 200.0) is None  # sonra


def test_gap_in_truth_is_not_bridged(tmp_path: Path, tum_maker) -> None:
    sequence = tum.load(tum_maker(tmp_path / "s", gap_after=100.25))
    assert sequence.pose(3) is None  # 100,3 boşluğun içinde
    assert sequence.pose(1) is not None


def test_quaternions(quaternion) -> None:
    assert np.allclose(tum.quaternion_matrix(np.array([0.0, 0.0, 0.0, 2.0])), np.eye(3))  # uzunluk önemsiz
    quarter = tum.quaternion_matrix(np.array(quaternion(90)))
    assert np.allclose(quarter, [[0, -1, 0], [1, 0, 0], [0, 0, 1]])
    a, b = np.array(quaternion(0)), np.array(quaternion(90))
    assert evaluation.angle(tum.quaternion_matrix(tum.slerp(a, b, 0.5))) == pytest.approx(45.0)
    assert evaluation.angle(tum.quaternion_matrix(tum.slerp(a, -b, 0.5))) == pytest.approx(45.0)  # kısa yol
    near = np.array(quaternion(0.01))
    assert evaluation.angle(tum.quaternion_matrix(tum.slerp(a, near, 0.5))) == pytest.approx(0.005, abs=1e-4)


def test_bad_files(tmp_path: Path, tum_maker) -> None:
    folder = tum_maker(tmp_path / "s")
    (folder / "groundtruth.txt").write_text("1 2 3 4 5 6 7\n", encoding="utf-8")
    with pytest.raises(ValueError, match="8 sütun"):
        tum.load(folder)
    other = tum_maker(tmp_path / "t")
    sequence = tum.load(other)
    (other / sequence.rgb[0][1]).unlink()
    with pytest.raises(ValueError, match="okunamadı"):
        sequence.image(0)
    (other / sequence.depth[0][1]).unlink()
    with pytest.raises(ValueError, match="okunamadı"):
        sequence.depth_image(0)
