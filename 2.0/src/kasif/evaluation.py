"""Konum ve derinlik hatasının ölçüleri (docs/bilesenler/KALITE_TESTI.md).

Pozlar 4 × 4, kameradan dünyaya (c2w); kamera ekseni OpenCV düzeninde: x sağa, y aşağı, z ileri (bakış yönü).
Motorun pozları pencerenin ilk karesine göre verilir; gerçek pozlar da aynı yere taşınarak karşılaştırılır."""

from __future__ import annotations

import cv2
import numpy as np

from kasif.engine import Floats, Floats32


def angle(rotation: Floats) -> float:
    """Bir dönme matrisinin açısı, derece."""
    cosine = np.clip((np.trace(rotation) - 1) / 2, -1.0, 1.0)
    return float(np.degrees(np.arccos(cosine)))


def look_angle(a: Floats, b: Floats) -> float:
    """İki kameranın bakış yönleri (z eksenleri) arasındaki açı, derece."""
    cosine = np.clip(float(np.dot(a[:3, 2], b[:3, 2])), -1.0, 1.0)
    return float(np.degrees(np.arccos(cosine)))


def to_first(poses: Floats) -> Floats:
    """Pozları ilk kareye göre yazar: P0⁻¹ · Pi."""
    first = np.linalg.inv(poses[0])
    out: Floats = np.einsum("ij,njk->nik", first, poses)
    return out


def relative_errors(estimate: Floats, truth: Floats) -> tuple[Floats, Floats]:
    """Her karenin ilk kareye göre yer hatası (m) ve yön hatası (derece). İkisi de ilk kareye göre yazılır; ilk karenin
    hatası tanım gereği 0'dır."""
    est, true = to_first(estimate), to_first(truth)
    position = np.linalg.norm(est[:, :3, 3] - true[:, :3, 3], axis=1)
    rotation = np.array([angle(e[:3, :3].T @ t[:3, :3]) for e, t in zip(est, true, strict=True)])
    return position, rotation


def step_errors(estimate: Floats, truth: Floats) -> tuple[Floats, Floats]:
    """Ardışık iki karenin arasındaki hareketin hatası, her ardışık çift için: yer (m) ve yön (derece). İlk kareye göre
    hata pencere uzadıkça kendiliğinden büyür (uzak kare daha çok yol almıştır); bu hata büyümez, pencere boyları onunla
    karşılaştırılır."""
    est = np.einsum("nij,njk->nik", np.linalg.inv(estimate[:-1]), estimate[1:])
    true = np.einsum("nij,njk->nik", np.linalg.inv(truth[:-1]), truth[1:])
    position = np.linalg.norm(est[:, :3, 3] - true[:, :3, 3], axis=1)
    rotation = np.array([angle(e[:3, :3].T @ t[:3, :3]) for e, t in zip(est, true, strict=True)])
    return position, rotation


def best_scale(estimate: Floats, truth: Floats) -> float:
    """Kestirilen yer değişimlerini gerçeğe en iyi oturtan ölçek (en küçük kareler): s = (e·g) / (e·e). Pozlar ilk
    kareye göre alınır; ölçek 1'den ne kadar uzaksa motorun metrik ölçeği o kadar yanlıştır."""
    est, true = to_first(estimate)[:, :3, 3].ravel(), to_first(truth)[:, :3, 3].ravel()
    denominator = float(np.dot(est, est))
    return float(np.dot(est, true) / denominator) if denominator > 1e-12 else float("nan")


def depth_errors(
    predicted: Floats32, truth: Floats32, near: float = 0.2, far: float = 8.0
) -> tuple[float, float, float]:
    """Kestirilen derinliğin ölçülen derinliğe göre hatası. Ölçülen derinlik, kestirilenin boyuna en yakın komşuyla
    küçültülür (ölçülmemiş noktalar karışmasın). Döndürür: göreli mutlak hata (ortalama |d − g| / g), ortanca oran
    (d / g; ölçek hatası) ve ortanca orana göre düzeltilmiş göreli mutlak hata (şekil hatası). Geçerli nokta: near ile
    far arasında ölçülmüş derinlik."""
    small = cv2.resize(truth, (predicted.shape[1], predicted.shape[0]), interpolation=cv2.INTER_NEAREST)
    valid = (small > near) & (small < far) & np.isfinite(predicted) & (predicted > 0)
    if int(valid.sum()) < 100:
        return float("nan"), float("nan"), float("nan")
    d, g = predicted[valid].astype(np.float64), small[valid].astype(np.float64)
    ratio = float(np.median(d / g))
    return float(np.mean(np.abs(d - g) / g)), ratio, float(np.mean(np.abs(d / ratio - g) / g))


def thickness(depth: Floats32, intrinsics: Floats, poses: Floats, stride: int = 4, overlap: float = 0.1) -> float:
    """Duvar kalınlığı (m): penceredeki kareler aynı yüzeyi ne kadar ayrı yere koyuyor; haritada bu ayrılık duvarı
    kalınlaştırır. Gerçek değer gerekmez. Her kare çiftinde (a, b) a'nın noktaları (her stride pikselde bir) b'nin
    kamerasına taşınır; b'nin görüntüsüne düşenlerin uzaklığı b'nin o pikseldeki derinliğiyle karşılaştırılır. Çiftin
    değeri farkın ortancası: b'de bir eşyanın arkasında kalan noktalar azınlıktaysa sonucu bozmaz. Sonuç çiftlerin
    ortalaması. a'nın noktalarının overlap'ten azı b'nin görüntüsüne düşüyorsa çift sayılmaz; hiç çift yoksa nan.
    Piksel (u, v)'nin ışını K⁻¹ · (u + 0,5, v + 0,5, 1)."""
    count, height, width = depth.shape
    v, u = np.mgrid[stride // 2 : height : stride, stride // 2 : width : stride]
    pixels = np.stack([u + 0.5, v + 0.5, np.ones(u.shape)], axis=-1).reshape(-1, 3)
    values: list[float] = []
    for a in range(count):
        z = depth[a][v, u].ravel().astype(np.float64)
        valid = np.isfinite(z) & (z > 0)
        camera = (pixels[valid] @ np.linalg.inv(intrinsics[a]).T) * z[valid, None]
        world = camera @ poses[a][:3, :3].T + poses[a][:3, 3]
        for b in range(count):
            if b == a:
                continue
            local = (world - poses[b][:3, 3]) @ poses[b][:3, :3]  # b'nin kamerasında
            local = local[local[:, 2] > 1e-6]
            image = local @ intrinsics[b].T
            column = np.floor(image[:, 0] / image[:, 2]).astype(np.int64)
            row = np.floor(image[:, 1] / image[:, 2]).astype(np.int64)
            inside = (column >= 0) & (column < width) & (row >= 0) & (row < height)
            if inside.sum() < overlap * len(z):
                continue
            seen = depth[b][row[inside], column[inside]].astype(np.float64)
            difference = np.abs(local[inside, 2] - seen)
            difference = difference[np.isfinite(difference)]
            if difference.size:
                values.append(float(np.median(difference)))
    return float(np.mean(values)) if values else float("nan")


def shared_consistency(
    first: Floats, first_ids: list[int], second: Floats, second_ids: list[int]
) -> tuple[float, float]:
    """İki pencerenin ortak karelerinden ilk ikisi arasındaki göreli pozun iki penceredeki farkı: yer (m) ve yön
    (derece). Aynı iki kare iki ölçümde aynı yerde olmalı; büyük fark pencerelerden birinin yanıldığını gösterir.
    Ortak kare ikiden azsa (nan, nan)."""
    shared = [k for k in first_ids if k in second_ids]
    if len(shared) < 2:
        return float("nan"), float("nan")
    a, b = shared[0], shared[1]
    in_first = np.linalg.inv(first[first_ids.index(a)]) @ first[first_ids.index(b)]
    in_second = np.linalg.inv(second[second_ids.index(a)]) @ second[second_ids.index(b)]
    position = float(np.linalg.norm(in_first[:3, 3] - in_second[:3, 3]))
    return position, angle(in_first[:3, :3].T @ in_second[:3, :3])


def select_keyframes(poses: list[Floats | None], step_deg: float, move_m: float) -> list[int]:
    """Gerçek pozlardan anahtar kare seçimi: bakış son anahtar kareden step_deg döndüğünde ya da kamera move_m yer
    değiştirdiğinde yeni anahtar kare. Pozu bilinmeyen kare atlanır."""
    chosen: list[int] = []
    for index, pose in enumerate(poses):
        if pose is None:
            continue
        if not chosen:
            chosen.append(index)
            continue
        last = poses[chosen[-1]]
        assert last is not None
        moved = float(np.linalg.norm(pose[:3, 3] - last[:3, 3]))
        if look_angle(pose, last) >= step_deg or moved >= move_m:
            chosen.append(index)
    return chosen


def camera_rotation(pitch_deg: float, yaw_deg: float) -> Floats:
    """Gimbalin açılarından kameranın yönü: kameradan dünyaya dönme, dünya kuzey-doğu-aşağı (KDA). Sütunlar kameranın
    sağ, aşağı ve ileri eksenleri. Pitch artı yukarı (−90: dümdüz aşağı), yaw kuzeyden doğuya; gimbalin roll'ü ~0."""
    pitch, yaw = np.radians(pitch_deg), np.radians(yaw_deg)
    forward = np.array([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), -np.sin(pitch)])
    right = np.array([-np.sin(yaw), np.cos(yaw), 0.0])
    out: Floats = np.stack([right, np.cross(forward, right), forward], axis=1)
    return out


def align_rotations(estimates: list[Floats], references: list[Floats]) -> tuple[Floats, Floats]:
    """Motorun pencere koordinatındaki kamera yönlerini (kameradan pencereye) telemetrinin yönlerine (kameradan dünyaya)
    oturtan ortak dönme A (pencereden dünyaya; en küçük kareler, SVD) ve her karenin kalan açısı (derece)."""
    u, _, vt = np.linalg.svd(sum((r @ e.T for e, r in zip(estimates, references, strict=True)), np.zeros((3, 3))))
    rotation: Floats = u @ np.diag([1.0, 1.0, float(np.linalg.det(u @ vt))]) @ vt
    residuals = np.array([angle(r.T @ rotation @ e) for e, r in zip(estimates, references, strict=True)])
    return rotation, residuals


def windows(count: int, size: int, shared: int) -> list[list[int]]:
    """count anahtar kare üzerinde size boyunda, komşusuyla shared kare paylaşan pencereler (anahtar kare sıraları).
    Son pencere sona dayanır; kısa kalan uç atılmaz."""
    if size < 2 or not 0 <= shared < size:
        raise ValueError("pencere en az 2 kare, ortak kare pencereden az olmalı")
    if count < size:
        return []
    step = size - shared
    starts = list(range(0, count - size + 1, step))
    if starts[-1] != count - size:
        starts.append(count - size)
    return [list(range(start, start + size)) for start in starts]


def umeyama(estimate: Floats, truth: Floats, with_scale: bool) -> tuple[Floats, Floats, float]:
    """estimate'i (N, 3) truth'a (N, 3) oturtan dönme R, öteleme t ve ölçek s: truth ≈ s · R · estimate + t (en küçük
    kareler; Umeyama 1991). with_scale değilse s = 1: katı hizalama."""
    mean_estimate, mean_truth = estimate.mean(axis=0), truth.mean(axis=0)
    centered_estimate, centered_truth = estimate - mean_estimate, truth - mean_truth
    u, singular, vt = np.linalg.svd(centered_truth.T @ centered_estimate / len(estimate))
    sign = np.diag([1.0, 1.0, -1.0 if np.linalg.det(u @ vt) < 0 else 1.0])
    rotation: Floats = u @ sign @ vt
    variance = float((centered_estimate**2).sum() / len(estimate))
    scale = float(np.trace(np.diag(singular) @ sign) / variance) if with_scale and variance > 1e-12 else 1.0
    shift: Floats = mean_truth - scale * rotation @ mean_estimate
    return rotation, shift, scale


def trajectory_errors(estimate: Floats, truth: Floats, with_scale: bool) -> tuple[Floats, float]:
    """Yolun her noktasındaki konum hatası (m), kestirilen yer (N, 3) gerçeğe oturtulduktan sonra; ve oturtan ölçek
    (with_scale değilse 1). Hataların karelerinin ortalamasının kökü yolun konum hatasıdır (ATE)."""
    rotation, shift, scale = umeyama(estimate, truth, with_scale)
    errors: Floats = np.linalg.norm(scale * estimate @ rotation.T + shift - truth, axis=1)
    return errors, scale


def drift_errors(estimate: Floats, truth: Floats, distance: float) -> tuple[Floats, Floats]:
    """Kayma: her kareden, gerçek yolun distance metreyi ilk aştığı kareye göreli pozun hatası. Yer hatası yolun
    yüzdesi, yön hatası derece. Pozlar (N, 4, 4); göreli olduğu için hizalama gerekmez. Yol distance'tan kısaysa ikisi
    de boş."""
    path = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(truth[:, :3, 3], axis=0), axis=1))])
    position, rotation = [], []
    for i in range(len(truth)):
        j = int(np.searchsorted(path, path[i] + distance))
        if j >= len(truth):
            break
        est = np.linalg.inv(estimate[i]) @ estimate[j]
        true = np.linalg.inv(truth[i]) @ truth[j]
        position.append(100 * float(np.linalg.norm(est[:3, 3] - true[:3, 3])) / (path[j] - path[i]))
        rotation.append(angle(est[:3, :3].T @ true[:3, :3]))
    return np.array(position), np.array(rotation)
