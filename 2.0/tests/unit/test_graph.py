"""Poz grafiği (kasif.graph): dönme yardımcıları, Jakobyenlerin sayısal denetimi, döngünün kaymayı yola dağıtması,
bilerek yanlış döngü (GNC-TLS'le atılır, GNC'siz haritayı bozar) ve çapalar (tek zeminli yükseklik, yön, eğim).
Yol yapay: 4 × 3 m'lik bir dikdörtgende dönen kamera; zincirin her adımı biraz dönük ölçülmüş (biriken kayma)."""

import math

import numpy as np
import pytest

from kasif import graph

STEPS = 40  # dikdörtgen yolun anahtar karesi
UP = np.array([0.0, 0.0, 1.0])
CHAIN = graph.information(0.02, 1.0)
LOOP = graph.information(0.02, 0.5)


def rotation_z(degrees: float) -> np.ndarray:
    return graph.exp_so3(np.array([0.0, 0.0, math.radians(degrees)]))


def pose(rotation: np.ndarray, position: np.ndarray) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = rotation, position
    return out


def rectangle(steps: int = STEPS) -> list[np.ndarray]:
    """Gerçek yol: 4 × 3 m'lik dikdörtgenin çevresi, 1,5 m yükseklikte; kamera yolun yönüne bakıyor (x ileri)."""
    corners = np.array([[0.0, 0.0], [4.0, 0.0], [4.0, 3.0], [0.0, 3.0], [0.0, 0.0]])
    length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(corners, axis=0), axis=1))])
    out = []
    for s in np.linspace(0.0, length[-1], steps, endpoint=False):
        k = int(np.searchsorted(length, s, side="right") - 1)
        direction = (corners[k + 1] - corners[k]) / np.linalg.norm(corners[k + 1] - corners[k])
        xy = corners[k] + direction * (s - length[k])
        out.append(pose(rotation_z(math.degrees(math.atan2(direction[1], direction[0]))), np.array([*xy, 1.5])))
    return out


def drifted(
    truth: list[np.ndarray], yaw_deg: float = 1.0, climb_m: float = 0.0, tilt_deg: float = 0.0
) -> graph.PoseGraph:
    """Zincir: her adım gerçeğinden yaw_deg dönük, climb_m yüksek, tilt_deg (x çevresinde) eğik ölçülmüş; düğümlerin
    ilk tahmini bu adımların birikimi (kayma)."""
    bias = pose(rotation_z(yaw_deg) @ graph.exp_so3(np.array([math.radians(tilt_deg), 0.0, 0.0])), np.zeros(3))
    poses = graph.PoseGraph(UP)
    estimate = truth[0]
    poses.add(0, estimate)
    for i in range(1, len(truth)):
        step = np.linalg.inv(truth[i - 1]) @ truth[i] @ bias
        step[2, 3] += climb_m
        estimate = estimate @ step
        poses.add(i, estimate)
        poses.link(i - 1, i, step, CHAIN)
    return poses


def error(poses: graph.PoseGraph, truth: list[np.ndarray]) -> float:
    """Yerlerin gerçekten ortalama uzaklığı (ilk düğüm sabit, hizalama yok)."""
    return float(np.mean([np.linalg.norm(poses.poses[i][:3, 3] - t[:3, 3]) for i, t in enumerate(truth)]))


def test_rotation_helpers() -> None:
    """exp ve log birbirinin tersi (180°'ye yakında da); sağ Jakobyenin tersi sayısal türevi tutuyor."""
    rng = np.random.default_rng(1)
    for phi in [*rng.normal(size=(5, 3)), np.array([0.0, 0.0, math.pi - 1e-5]), np.zeros(3), np.array([1e-8, 0, 0])]:
        assert graph.log_so3(graph.exp_so3(phi)) == pytest.approx(phi, abs=1e-6)
    phi, delta = np.array([0.3, -0.5, 0.2]), 1e-6 * np.array([1.0, 2.0, -1.0])
    numeric = graph.log_so3(graph.exp_so3(phi) @ graph.exp_so3(delta)) - phi
    assert numeric == pytest.approx(graph.right_jacobian_inv(phi) @ delta, abs=1e-11)


def test_edge_jacobians_match_numeric_derivatives() -> None:
    """Yayın Jakobyenleri, pozlar kendi çerçevelerinde küçük adımla oynatılınca hatanın değişimini veriyor."""
    rng = np.random.default_rng(2)
    a = pose(graph.exp_so3(rng.normal(size=3)), rng.normal(size=3))
    b = pose(graph.exp_so3(rng.normal(size=3)), rng.normal(size=3))
    measured = np.linalg.inv(a) @ b @ pose(graph.exp_so3(0.1 * rng.normal(size=3)), 0.1 * rng.normal(size=3))
    r, ja, jb = graph.edge_terms(a, b, measured)
    for k in range(6):
        delta = np.zeros(6)
        delta[k] = 1e-6

        def moved(p: np.ndarray, d: np.ndarray = delta) -> np.ndarray:
            return pose(p[:3, :3] @ graph.exp_so3(d[3:]), p[:3, 3] + p[:3, :3] @ d[:3])

        assert (graph.edge_terms(moved(a), b, measured)[0] - r) / 1e-6 == pytest.approx(ja[:, k], abs=1e-4)
        assert (graph.edge_terms(a, moved(b), measured)[0] - r) / 1e-6 == pytest.approx(jb[:, k], abs=1e-4)


def test_consistent_chain_stays_put() -> None:
    """Döngüsüz ve çelişkisiz zincir olduğu gibi kalır."""
    poses = drifted(rectangle(), yaw_deg=0.0)
    solution = poses.optimize()
    assert solution.moved_m < 1e-6
    assert solution.rejected == []


def test_loop_spreads_the_drift_over_the_path() -> None:
    """Başa dönüş döngüsü, adım başına 1°'lik dönme kaymasını yola dağıtır: yerlerin hatası 69 cm'den ~1 cm'ye."""
    truth = rectangle()
    poses = drifted(truth)
    before = error(poses, truth)
    poses.link(STEPS - 1, 0, np.linalg.inv(truth[-1]) @ truth[0], LOOP, "döngü")
    solution = poses.optimize()
    assert before > 0.5
    assert error(poses, truth) < 0.05 * before
    assert solution.rejected == []


def test_wrong_loop_is_broken_and_without_gnc_it_bends_the_path() -> None:
    """Bilerek yanlış döngü: dikdörtgenin karşı kenarlarındaki iki kare aynı yerde denmiş. Doğru döngüler varken GNC
    onu atar; GNC'siz (bütün döngüler tam ağırlıkla) yol bükülür."""
    truth = rectangle()
    results = {}
    for robust in (True, False):
        poses = drifted(truth)
        for a, b in ((STEPS - 1, 0), (STEPS - 5, 3), (STEPS - 3, 1)):
            poses.link(a, b, np.linalg.inv(truth[a]) @ truth[b], LOOP, "döngü")
        wrong = poses.link(10, 30, np.eye(4), LOOP, "döngü")
        solution = poses.optimize(robust=robust)
        results[robust] = error(poses, truth)
        if robust:
            assert solution.rejected == [wrong]
            assert solution.stages > 0
    assert results[True] < 0.15
    assert results[False] > 3 * results[True]


def test_settled_classification_skips_gnc() -> None:
    """Atılan yanlış döngü, sonraki çözümlerde de tutmuyorsa GNC yeniden koşmaz (hızlı); yeni bir doğru döngü
    eklenince de. Döngü yeniden tutarlı olursa (ör. ölçümü düzeltilince) geri gelir."""
    truth = rectangle()
    poses = drifted(truth)
    for a, b in ((STEPS - 1, 0), (STEPS - 5, 3)):
        poses.link(a, b, np.linalg.inv(truth[a]) @ truth[b], LOOP, "döngü")
    wrong = poses.link(10, 30, np.eye(4), LOOP, "döngü")
    assert poses.optimize().rejected == [wrong]
    poses.link(STEPS - 3, 1, np.linalg.inv(truth[STEPS - 3]) @ truth[1], LOOP, "döngü")
    again = poses.optimize()
    assert again.stages == 0
    assert again.rejected == [wrong]
    wrong.measured = np.linalg.inv(truth[10]) @ truth[30]
    assert poses.optimize().rejected == []


def test_height_anchor_puts_every_frame_on_one_floor() -> None:
    """Zincir adım başına 2 cm yükseliyor (kayma). ToF'tan yükseklik çapası (gerçek: 1,5 m; biri eşyanın üstünde,
    1,0 m) bütün yolu tek zemine oturtur; eşyalı ölçüm (Huber) yolu bozmaz. Zeminin düzeyi de çözülür."""
    truth = rectangle()
    poses = drifted(truth, yaw_deg=0.0, climb_m=0.02)
    for i in range(STEPS):
        poses.anchor_height(i, 1.0 if i == 20 else 1.5, 0.05)
    poses.optimize()
    heights = np.array([poses.poses[i][2, 3] - (poses.floor or 0.0) for i in range(STEPS)])
    assert poses.floor == pytest.approx(0.0, abs=0.03)
    assert np.max(np.abs(heights - 1.5)) < 0.08
    assert abs(heights[20] - 1.5) < 0.08


def test_attitude_anchors_remove_yaw_and_tilt_drift() -> None:
    """Pusula (yön çapası) dönme kaymasını, yerçekimi (eğim çapası) eğimi giderir; döngü olmadan da. Zincir yanlış ama
    emin (adım başına 1° kayma, σ 1°): yönün en büyük hatası 39°'den 2°'nin altına iner."""
    truth = rectangle()
    poses = drifted(truth, yaw_deg=1.0, tilt_deg=0.3)

    def turned() -> float:
        return max(
            math.degrees(np.linalg.norm(graph.log_so3(t[:3, :3].T @ poses.poses[i][:3, :3])))
            for i, t in enumerate(truth)
        )

    before, worst = error(poses, truth), turned()
    for i in range(STEPS):
        poses.anchor_attitude(i, truth[i][:3, :3], yaw_sigma=math.radians(2.0), tilt_sigma=math.radians(0.5))
    poses.optimize()
    assert worst > 30
    assert turned() < 2.0
    assert error(poses, truth) < 0.1 * before


def test_unlinked_nodes_are_left_alone_and_anchors_need_up() -> None:
    """İlk düğüme bağlı olmayan düğüm çözülmez; çapa dünyanın yukarısı olmadan kurulamaz."""
    truth = rectangle(4)
    poses = drifted(truth)
    lonely = truth[2].copy()
    poses.add(99, lonely)
    poses.link(STEPS, 99, np.eye(4), CHAIN)  # olmayan düğüme yay: yok sayılır
    poses.optimize()
    assert 99 not in poses.connected()
    assert poses.poses[99] == pytest.approx(lonely)
    with pytest.raises(ValueError, match="yukarısı"):
        graph.PoseGraph().anchor_height(0, 1.0, 0.1)


def test_tls_weight_stages() -> None:
    """GNC-TLS ağırlığı: küçük hata 1, büyük hata 0, arası kademeli."""
    assert graph.tls_weight(1.0, 1.0) == 1.0
    assert graph.tls_weight(1000.0, 1.0) == 0.0
    assert 0.0 < graph.tls_weight(graph.TLS_CHI2, 1.0) < 1.0
