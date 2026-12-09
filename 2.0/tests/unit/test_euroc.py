"""EuRoC okuyucusu (kasif.euroc): kameranın gerçek pozu gövdeninkinden, dördeyin çevirisi, dizinin okunması ve veri
testinin EuRoC dizilerini bulması. Dizi yapay: kameranın gövdeye göre yeri ve gövdenin yolu bilinen."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from kasif import datasets, euroc, tum

# Kameradan gövdeye: kamera gövdenin önünde 0,1 m, gövdeye göre z ekseninde 90° dönük (EuRoC'unkine benzer).
BODY_CAMERA = np.array([[0.0, -1.0, 0.0, 0.1], [1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]])


def turn_z(degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])


def make_euroc(folder: Path, frames: int = 6) -> Path:
    """Yapay EuRoC dizisi: gövde x boyunca 1 m/s gider ve z çevresinde 30°/s döner; kamera 20 Hz, 8 × 6 gri kare."""
    mav = folder / "mav0"
    (mav / "cam0" / "data").mkdir(parents=True)
    (mav / "state_groundtruth_estimate0").mkdir(parents=True)
    values = [f"{v:.6f}" for v in BODY_CAMERA.ravel()]
    data = ", ".join(values[:4]) + ",\n         " + ", ".join(values[4:])  # liste iki satıra yayılır (EuRoC'taki gibi)
    (mav / "cam0" / "sensor.yaml").write_text(
        "sensor_type: camera\nT_BS:\n  cols: 4\n  rows: 4\n"
        f"  data: [{data}]\n"
        "rate_hz: 20\nresolution: [8, 6]\ncamera_model: pinhole\n"
        "intrinsics: [5.0, 5.0, 4.0, 3.0] #fu, fv, cu, cv\n"
        "distortion_model: radial-tangential\ndistortion_coefficients: [0.0, 0.0, 0.0, 0.0]\n",
        encoding="utf-8",
    )
    rows = ["#timestamp [ns],filename"]
    for k in range(frames):
        stamp = 1_000_000_000_000 + k * 50_000_000
        cv2.imwrite(str(mav / "cam0" / "data" / f"{stamp}.png"), np.full((6, 8), 100, np.uint8))
        rows.append(f"{stamp},{stamp}.png")
    (mav / "cam0" / "data.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    truth = ["#timestamp, p_RS_R_x [m], p_RS_R_y [m], p_RS_R_z [m], q_RS_w [], q_RS_x [], q_RS_y [], q_RS_z []"]
    for k in range(-2, 5 * frames + 2):
        t = k * 0.01
        half = np.radians(30.0 * t) / 2
        values = [t, 0.0, 1.0, np.cos(half), 0.0, 0.0, np.sin(half)]
        truth.append(f"{1_000_000_000_000 + k * 10_000_000}," + ",".join(f"{v:.9f}" for v in values))
    (mav / "state_groundtruth_estimate0" / "data.csv").write_text("\n".join(truth) + "\n", encoding="utf-8")
    return folder


def test_quaternion_round_trip() -> None:
    """Her dönme için (iz artı ve eksi dallar) dördeyin geri aynı dönmeyi verir; w ≥ 0."""
    rotations = [np.eye(3), turn_z(90.0), turn_z(179.0), BODY_CAMERA[:3, :3], np.diag([1.0, -1.0, -1.0])]
    rotations.append(np.diag([-1.0, 1.0, -1.0]))
    rotations.append(np.diag([-1.0, -1.0, 1.0]))
    for rotation in rotations:
        w, x, y, z = euroc.quaternion(rotation)
        assert w >= 0
        np.testing.assert_allclose(tum.quaternion_matrix(np.array([x, y, z, w])), rotation, atol=1e-12)


def test_camera_truth_composes_body_and_camera() -> None:
    """Kameranın pozu gövdeninki çarpı kameranın gövdeye göre yeri (T_WC = T_WB · T_BS); zaman saniyeye çevrilir."""
    half = np.radians(40.0) / 2
    body = np.array([[2_000_000_000.0, 1.0, 2.0, 3.0, np.cos(half), 0.0, 0.0, np.sin(half)]])
    row = euroc.camera_truth(body, BODY_CAMERA)[0]
    assert row[0] == pytest.approx(2.0)
    world_body = np.eye(4)
    world_body[:3, :3], world_body[:3, 3] = turn_z(40.0), [1.0, 2.0, 3.0]
    expected = world_body @ BODY_CAMERA
    np.testing.assert_allclose(row[1:4], expected[:3, 3], atol=1e-12)
    np.testing.assert_allclose(tum.quaternion_matrix(row[4:8]), expected[:3, :3], atol=1e-12)


def test_load_reads_the_sequence(tmp_path: Path) -> None:
    folder = make_euroc(tmp_path / "V1_01_easy")
    sequence = euroc.load(folder)
    assert len(sequence.rgb) == 6
    assert sequence.time(1) == pytest.approx(1000.05)
    assert sequence.intrinsics is not None
    assert sequence.maps is not None  # bozulma (burada sıfır) haritayla giderilir
    image = sequence.image(0)
    assert image.shape == (6, 8, 3)
    pose = sequence.pose(2)  # 0,1 s: gövde x = 0,1 m, z çevresinde 3°
    assert pose is not None
    world_body = np.eye(4)
    world_body[:3, :3], world_body[:3, 3] = turn_z(3.0), [0.1, 0.0, 1.0]
    np.testing.assert_allclose(pose, world_body @ BODY_CAMERA, atol=1e-6)


def test_data_test_finds_euroc_inside_packages(tmp_path: Path) -> None:
    """Paketin içindeki dizi bulunur, macOS'un eki (__MACOSX) atlanır; veri testi onu EuRoC okuyucusuyla okur."""
    make_euroc(tmp_path / "euroc" / "vicon_room1" / "V1_01_easy" / "V1_01_easy")
    make_euroc(tmp_path / "euroc" / "vicon_room1" / "V1_01_easy" / "V1_01_easy" / "__MACOSX")
    found = datasets.find(tmp_path)
    assert found == [("euroc/V1_01_easy", tmp_path / "euroc" / "vicon_room1" / "V1_01_easy" / "V1_01_easy")]
    sequence, source, keys = datasets._load(found[0][1])
    assert len(source) == 6
    assert keys[0] == 0
    assert sequence.folder.name == "mav0"


def test_missing_key_is_an_error(tmp_path: Path) -> None:
    folder = make_euroc(tmp_path / "V1_01_easy")
    yaml = folder / "mav0" / "cam0" / "sensor.yaml"
    yaml.write_text(yaml.read_text(encoding="utf-8").replace("intrinsics", "baska"), encoding="utf-8")
    with pytest.raises(ValueError, match="intrinsics"):
        euroc.load(folder)


def test_ground_finds_the_first_surface_below(tmp_path: Path) -> None:
    """Taramadan ToF'un taklidi: zemin z = 0'da, ortada üstü 0,5 m'de bir kutu. Kutunun üstünde kutu, yanında zemin
    ölçülür; altında nokta yoksa None. Veri testinin ToF'u algılayıcıdan (kameranın biraz altı) ve 0,1 m adımlı."""
    grid = np.arange(-1.0, 1.0, 0.02)
    xs, ys = np.meshgrid(grid, grid)
    floor = np.column_stack([xs.ravel(), ys.ravel(), np.zeros(xs.size)])
    box = floor[(np.abs(floor[:, 0]) < 0.3) & (np.abs(floor[:, 1]) < 0.3)] + [0.0, 0.0, 0.5]
    ceiling = floor + np.array([0.0, 0.0, 3.0])
    lines = [f"{x:.3f} {y:.3f} {z:.3f} 0.1 0 0 0" for x, y, z in np.vstack([floor, box, ceiling])]
    scan = tmp_path / euroc.SCAN
    scan.parent.mkdir(parents=True)
    header = ["ply", "format ascii 1.0", f"element vertex {len(lines)}", "property float x", "end_header"]
    scan.write_text("\n".join(header + lines) + "\n", encoding="ascii")
    ground = euroc.Ground.load(tmp_path)
    assert ground.below(np.array([0.0, 0.0, 1.5])) == pytest.approx(0.5)
    assert ground.below(np.array([0.7, -0.6, 1.5])) == pytest.approx(0.0)
    assert ground.below(np.array([5.0, 5.0, 1.5])) is None
    pose = np.eye(4)
    pose[:3, 3] = [0.7, -0.6, 1.5]
    baro, tof = datasets.heights(pose, 0.0, ground)
    assert baro == pytest.approx(1.5)
    assert tof == pytest.approx(1.5)  # 1,477 m 0,1 m adımla
    pose[:3, 3] = [5.0, 5.0, 1.5]
    assert datasets.heights(pose, 0.0, ground)[1] is None
