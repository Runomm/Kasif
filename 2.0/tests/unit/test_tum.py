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


def test_camera_from_calibration_file_or_freiburg_number(tmp_path: Path, tum_maker) -> None:
    """ETH3D: calibration.txt'ten, derinlik yok. TUM RGB-D: klasörün adındaki Freiburg numarasından. Bilinmiyorsa None
    (Nested kamerayı kendisi bulur)."""
    eth3d = tum.load(tum_maker(tmp_path / "sofa_1", depth=False, calibration=(726.3, 726.4, 354.6, 186.5)))
    assert eth3d.intrinsics is not None
    assert eth3d.intrinsics.tolist() == [[726.3, 0.0, 354.6], [0.0, 726.4, 186.5], [0.0, 0.0, 1.0]]
    assert eth3d.depth == []
    assert eth3d.depth_image(0) is None
    assert eth3d.pose(2) is not None
    freiburg2 = tum.load(tum_maker(tmp_path / "rgbd_dataset_freiburg2_desk"))
    assert freiburg2.intrinsics is not None
    assert freiburg2.intrinsics[0].tolist() == [520.9, 0.0, 325.1]
    assert tum.load(tum_maker(tmp_path / "s")).intrinsics is None


def test_freiburg_1_and_2_are_read_undistorted_on_request(tmp_path: Path, tum_maker) -> None:
    """Freiburg 1 ve 2'nin merceğinde bozulma var: undistort ile kare ve derinlik aynı haritayla düzeltilir, kamera
    yenisidir (kırpılmış: kenarda boşluk yok, boy aynı). fr3 ve ETH3D zaten düzeltilmiş: etkisiz."""
    folder = tum_maker(tmp_path / "rgbd_dataset_freiburg1_desk")
    raw, plain = tum.load(folder), tum.load(folder, undistort=True)
    assert raw.maps is None
    assert plain.maps is not None
    assert raw.intrinsics is not None
    assert plain.intrinsics is not None
    scaled = raw.intrinsics[0, 0] * 8 / tum.SIZE[0]  # INTRINSICS 640 × 480 içindir; yapay kare 8 × 6
    assert plain.intrinsics[0, 0] == pytest.approx(scaled, rel=0.2)
    image = plain.image(0)
    assert image.shape == (6, 8, 3)
    assert image[3, 4].tolist() == [0, 0, 255]  # ortada mavi kalır
    depth = plain.depth_image(1)
    assert depth is not None
    assert depth.shape == (6, 8)
    assert np.allclose(depth[1:-1, 1:-1], 2.0)  # en yakın komşu: ölçülmüş değerler karışmaz
    assert tum.load(tum_maker(tmp_path / "rgbd_dataset_freiburg3_office"), undistort=True).maps is None
    eth3d = tum_maker(tmp_path / "sofa_1", depth=False, calibration=(726.3, 726.4, 354.6, 186.5))
    assert tum.load(eth3d, undistort=True).maps is None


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
    (other / "calibration.txt").write_text("726 726 354\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dört sayı"):
        tum.load(other)
