"""Son haritanın Gaussian splatting ile çizimi (sahibinin isteği, 2026-12-16: veri setlerinde, canlıda değil;
docs/bilesenler/GORSEL.md, "Gaussian splatting").

Benzetme: tuvale binlerce yarı saydam, renkli, yumuşak kenarlı leke (3B Gauss) konur; her birinin uzayda bir yeri,
boyu, yönü, rengi ve saydamlığı var. Bir kameradan bakınca lekeler yakından uzağa üst üste boyanır. Öğrenme: çizilen
görüntü gerçek kareye benzesin diye lekeler adım adım düzeltilir; ayrıntı isteyen yerde bölünür, gereksizi silinir
(gsplat'in DefaultStrategy'si, 3DGS makalesinin kuralı). TSDF ağı (kasif.mapping) yüzeyleri verir ama ince ayrıntıyı
ve parlamayı veremez; lekelerin rengi bakış açısına göre değişebilir (küresel harmonikler).

Girdi: veri setinin görselleştirme kaydı (kasif.visual.DataRecorder): anahtar kareler, istasyonun son pozları (poz
grafiğinin; gerçek poz kullanılmaz: harita istasyonun bildiğiyle kurulur), kamera bilgisi, haritanın renkli ağı
(lekelerin başlangıç yeri ve rengi). Çıktı (scripts/splat.py): splat.ply (Gaussian splatting görüntüleyicileri
açar), sınama karelerinde gerçek–çizim karşılaştırması ve PSNR, sunum için bakışlar.

gsplat'in CUDA kodu bu bilgisayarda bir kez derlenip gsplat paketine konur (scripts/gsplat_derle.py; ready()).
"""

from __future__ import annotations

import functools
import importlib.util
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from kasif import visual

Floats = npt.NDArray[np.float64]
Image = npt.NDArray[np.uint8]

STEPS = 7000  # öğrenme adımı
SH_DEGREE, SH_EVERY = 3, 1000  # rengin bakışa bağlılığı (küresel harmoniklerin derecesi), her SH_EVERY adımda bir artar
HOLDOUT = 8  # her 8. anahtar kare sınamaya ayrılır (öğrenmeye girmez)
MAX_START = 300_000  # başlangıç lekesi en çok (haritanın ağının köşelerinden)
START_OPACITY = 0.1
SSIM_SHARE = 0.2  # yitimde yapı benzerliğinin payı (3DGS makalesi)
RATES = {"means": 1.6e-4, "scales": 5e-3, "quats": 1e-3, "opacities": 5e-2, "sh0": 2.5e-3, "shN": 2.5e-3 / 20}
MEANS_DECAY = 0.01  # yerlerin öğrenme hızı sona doğru bu kata iner (yerler önce kaba, sonra ince düzeltilir)
REFINE_SHARE = 0.7  # lekeler adımların bu payına kadar bölünür ve silinir
POSE_RATE, POSE_DECAY = 1e-3, 0.01  # karelerin poz düzeltmesinin öğrenme hızı ve sona doğru inişi
ALIGN_STEPS = 200  # sınama karesinin pozunun hizalanması
FLAT_COLOR = 0.05  # ağın renklerinin yayılımı bundan azsa ağ renksiz sayılır (boyanır; veri testinin grisi 0,012)
SH_C0 = 0.28209479177387814  # renk ile sıfırıncı küresel harmonik arasındaki çarpan


@dataclass(frozen=True)
class Views:
    """Öğrenmenin girdisi (istasyonun dünyasında)."""

    images: list[Image]  # (H, W, 3) RGB
    poses: Floats  # (K, 4, 4) kameradan dünyaya
    camera: Floats  # (3, 3)
    points: Floats  # (N, 3) lekelerin başlangıç yeri
    colors: Floats  # (N, 3) 0–1
    up: Floats  # dünyanın yukarısı
    mesh: Any = None  # haritanın renkli ağı (karşılaştırma için)


def ready() -> None:
    """gsplat'in derlenmiş CUDA kodu (gsplat.csrc) kurulu mu; değilse ne yapılacağını söyleyen hata. Kurulu değilken
    gsplat ilk çizimde kendini derlemeye kalkar ve Windows'ta kalır (scripts/gsplat_derle.py'nin açıklaması)."""
    if importlib.util.find_spec("gsplat.csrc") is None:
        raise RuntimeError(r"gsplat'in CUDA kodu derlenmemiş: .venv\Scripts\python scripts\gsplat_derle.py")


def load(record: Path, limit: int = MAX_START, width: int | None = None) -> Views:
    """Veri setinin görselleştirme kaydından (kasif.visual.DataRecorder'ın dizi klasörü) öğrenmenin girdisi: istasyonun
    son pozu bilinen anahtar kareler, haritanın renkli ağının köşeleri (en çok limit; eşit seyreltilir). width: kareler
    bu enden genişse küçültülür (kamera bilgisi de; öğrenme pikselle orantılı sürer)."""
    import cv2
    import open3d as o3d  # ağır içe aktarma: yalnız harita okunurken

    final = np.load(record / "son.npz")
    known = {int(i): p for i, p in zip(final["indices"], final["estimate"], strict=True) if np.isfinite(p).all()}
    images, poses = [], []
    for path in sorted(record.glob("[0-9]*.npz")):
        shot = np.load(path)
        pose = known.get(int(shot["index"]))
        if pose is not None:
            images.append(visual.decoded(shot["jpeg"]))
            poses.append(pose)
    camera = np.asarray(final["camera"], np.float64)
    if width is not None and images and images[0].shape[1] > width:
        share = width / images[0].shape[1]
        size = (width, round(images[0].shape[0] * share))
        images = [np.asarray(cv2.resize(i, size, interpolation=cv2.INTER_AREA), np.uint8) for i in images]
        camera = np.diag([share, share, 1.0]) @ camera
    mesh = o3d.io.read_triangle_mesh(str(record / "harita.ply"))
    flat = not mesh.has_vertex_colors() or float(np.asarray(mesh.vertex_colors).std()) < FLAT_COLOR
    if flat:  # veri testinin haritası renk taşımaz (tek tip gri): öğrenme kareleri boyar (sınama girmez)
        learn = [k for k in range(len(images)) if not held_out(k)]
        visual.paint(mesh, [images[k] for k in learn], [poses[k] for k in learn], camera)
    points = np.asarray(mesh.vertices, np.float64)
    colors = np.asarray(mesh.vertex_colors, np.float64)
    if len(points) > limit:
        chosen = np.random.default_rng(0).choice(len(points), limit, replace=False)
        points, colors = points[chosen], colors[chosen]
    up = final["transform"][:3, :3].T @ final["up"]  # gerçeğin yukarısı istasyonun dünyasında
    return Views(images, np.array(poses).reshape(-1, 4, 4), camera, points, colors, up, mesh)


def read(path: Path, device: Any = "cpu") -> dict[str, Any]:
    """Öğrenilmiş lekeler splat.ply'den (gsplat'in export_splats biçimi: x y z, f_dc_*, f_rest_*, opacity, scale_*,
    rot_*; hepsi float32, değişkenler öğrenmedeki gibi: logit saydamlık, log boy): yeniden öğrenmeden çizmek için."""
    import torch

    data = path.read_bytes()
    end = data.index(b"end_header\n") + len(b"end_header\n")
    header = data[:end].decode("ascii").splitlines()
    count = int(next(line.split()[2] for line in header if line.startswith("element vertex")))
    names = [line.split()[2] for line in header if line.startswith("property float")]
    values = np.frombuffer(data, np.float32, count * len(names), end).reshape(count, len(names))

    def pick(prefix: str) -> npt.NDArray[np.float32]:
        return values[:, [k for k, name in enumerate(names) if name.startswith(prefix)]]

    rest = pick("f_rest_")  # her leke için önce kırmızının, sonra yeşilin, sonra mavinin katsayıları
    found = {
        "means": values[:, [names.index("x"), names.index("y"), names.index("z")]],
        "scales": pick("scale_"),
        "quats": pick("rot_"),
        "opacities": values[:, names.index("opacity")],
        "sh0": pick("f_dc_")[:, None, :],
        "shN": rest.reshape(count, 3, -1).transpose(0, 2, 1),
    }
    return {k: torch.from_numpy(np.ascontiguousarray(v)).to(device) for k, v in found.items()}


def train(views: Views, steps: int = STEPS, report: Callable[[int, float, int], None] | None = None) -> dict[str, Any]:
    """Lekeleri ve öğrenme karelerinin pozlarının düzeltmesini birlikte öğrenir (ekran kartında); sınama kareleri (her
    HOLDOUT'uncu) girmez. report(adım, yitim, leke sayısı) her 500 adımda. Sonuç: lekelerin değişkenleri (gsplat'in
    adlarıyla) ve "adjust": karelerin düzeltmesi (K, 6; refined).

    Poz düzeltmesi: istasyonun pozları ~10 cm ve ~1° hatalı (veri testi); lekeler buna uyamaz, uyduramadığını boşlukta
    kırık parçalarla (floater) kapatır. Her kareye küçük bir katı düzeltme (dönme eksen-açı, öteleme) öğrenilir: bir
    tür fotometrik demet ayarı; Gaussian splatting'in pozsuz ya da kaba pozlu yöntemlerindeki gibi."""
    ready()
    import torch
    from gsplat.strategy import DefaultStrategy

    device = torch.device("cuda")
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    learn = [k for k in range(len(views.images)) if not held_out(k)]
    height, width = views.images[0].shape[:2]
    targets = torch.from_numpy(np.stack(views.images)).to(device)  # uint8: bellekte dörtte bir yer
    viewmats = torch.from_numpy(np.linalg.inv(views.poses)).float().to(device)
    camera = torch.from_numpy(views.camera).float().to(device)[None]
    centers = views.poses[:, :3, 3]
    extent = float(np.linalg.norm(centers - centers.mean(axis=0), axis=1).max()) * 1.1  # sahnenin boyu (3DGS)
    params = start(views, device)
    adjust = torch.nn.Parameter(torch.zeros(len(views.images), 6, device=device))
    fitting = torch.optim.Adam([adjust], lr=POSE_RATE)
    settle = torch.optim.lr_scheduler.ExponentialLR(fitting, gamma=POSE_DECAY ** (1.0 / steps))
    optimizers = {
        name: torch.optim.Adam(
            [{"params": params[name], "lr": rate * (extent if name == "means" else 1.0), "name": name}], eps=1e-15
        )
        for name, rate in RATES.items()
    }
    decay = torch.optim.lr_scheduler.ExponentialLR(optimizers["means"], gamma=MEANS_DECAY ** (1.0 / steps))
    strategy = DefaultStrategy(refine_stop_iter=int(steps * REFINE_SHARE), verbose=False)
    strategy.check_sanity(params, optimizers)
    state = strategy.initialize_state(scene_scale=extent)
    for step in range(steps):
        k = learn[int(rng.integers(len(learn)))]
        viewmat = correction(adjust[k : k + 1]) @ viewmats[k : k + 1]
        image, info = draw(params, viewmat, camera, (width, height), min(step // SH_EVERY, SH_DEGREE))
        target = targets[k].float() / 255.0
        strategy.step_pre_backward(params, optimizers, state, step, info)
        loss = (1 - SSIM_SHARE) * (image - target).abs().mean() + SSIM_SHARE * (1 - ssim(image, target))
        loss.backward()
        for optimizer in (*optimizers.values(), fitting):
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
        decay.step()
        settle.step()
        strategy.step_post_backward(params, optimizers, state, step, info, packed=False)
        if report is not None and step % 500 == 0:
            report(step, float(loss), len(params["means"]))
    return dict(params) | {"adjust": adjust.detach()}


def align(params: dict[str, Any], image: Image, pose: Floats, camera: Floats, steps: int = ALIGN_STEPS) -> Floats:
    """Sınama karesinin pozunu lekeler sabitken hizalar (öğrenmeye girmeyen karenin pozu da istasyonunki: hatalı).
    Pozsuz yöntemlerin ölçümündeki gibi; ölçü yalnız pozun değil haritanın da doğruluğunu göstersin diye."""
    import torch

    device = params["means"].device
    height, width = image.shape[:2]
    target = torch.from_numpy(image).to(device).float() / 255.0
    viewmat = torch.from_numpy(np.linalg.inv(pose)).float().to(device)[None]
    cameras = torch.from_numpy(camera).float().to(device)[None]
    adjust = torch.nn.Parameter(torch.zeros(1, 6, device=device))
    fitting = torch.optim.Adam([adjust], lr=POSE_RATE)
    frozen = {k: v.detach() for k, v in params.items()}
    for _ in range(steps):
        drawn, _ = draw(frozen, correction(adjust) @ viewmat, cameras, (width, height))
        loss = (1 - SSIM_SHARE) * (drawn - target).abs().mean() + SSIM_SHARE * (1 - ssim(drawn, target))
        loss.backward()
        fitting.step()
        fitting.zero_grad(set_to_none=True)
    return refined(pose, adjust.detach()[0])


def correction(adjust: Any) -> Any:
    """Düzeltmeler (K, 6: dönme eksen-açı rad, öteleme m) → kameranın koordinatında katı dönüşümler (K, 4, 4);
    kameranın pozu: düzeltme @ dünyadan kameraya. Rodrigues: R = I + a·[ω]× + b·[ω]×², a = sin θ/θ, b = (1 − cos θ)/θ²
    (sıfırda türevli kalsın diye θ'ya küçük bir pay eklenir)."""
    import torch

    omega, shift = adjust[:, :3], adjust[:, 3:]
    theta = torch.sqrt((omega**2).sum(dim=1) + 1e-12)[:, None, None]
    zero = torch.zeros_like(omega[:, 0])
    cross = torch.stack(
        [zero, -omega[:, 2], omega[:, 1], omega[:, 2], zero, -omega[:, 0], -omega[:, 1], omega[:, 0], zero], dim=1
    ).reshape(-1, 3, 3)
    eye = torch.eye(3, device=adjust.device).expand_as(cross)
    rotation = eye + torch.sin(theta) / theta * cross + (1 - torch.cos(theta)) / theta**2 * cross @ cross
    top = torch.cat([rotation, shift[:, :, None]], dim=2)
    bottom = torch.tensor([0.0, 0.0, 0.0, 1.0], device=adjust.device).expand(len(adjust), 1, 4)
    return torch.cat([top, bottom], dim=1)


def refined(pose: Floats, adjust: Any) -> Floats:
    """Düzeltilmiş poz (kameradan dünyaya): dünyadan kameraya olan düzeltmeyle çarpılmışın tersi."""
    delta = correction(adjust[None])[0].cpu().numpy().astype(np.float64)
    out: Floats = np.asarray(pose, np.float64) @ np.linalg.inv(delta)
    return out


def held_out(k: int) -> bool:
    """k'ıncı anahtar kare sınamaya mı ayrıldı."""
    return k % HOLDOUT == HOLDOUT - 1


def start(views: Views, device: Any) -> Any:
    """Başlangıç lekeleri: haritanın noktalarında, renkleriyle; boyu en yakın üç komşunun uzaklığı (3DGS), yuvarlak,
    saydamlığı START_OPACITY."""
    import torch
    from scipy.spatial import cKDTree

    points = views.points
    distances, _ = cKDTree(points).query(points, k=4)  # kendisi ve üç komşu
    size = np.sqrt((distances[:, 1:] ** 2).mean(axis=1)).clip(1e-4, None)
    count = len(points)
    quats = torch.zeros(count, 4)
    quats[:, 0] = 1.0
    sh = torch.zeros(count, (SH_DEGREE + 1) ** 2, 3)
    sh[:, 0] = (torch.from_numpy(views.colors).float() - 0.5) / SH_C0
    values = {
        "means": torch.from_numpy(points).float(),
        "scales": torch.log(torch.from_numpy(size).float())[:, None].repeat(1, 3),
        "quats": quats,
        "opacities": torch.logit(torch.full((count,), START_OPACITY)),
        "sh0": sh[:, :1],
        "shN": sh[:, 1:],
    }
    return torch.nn.ParameterDict({k: torch.nn.Parameter(v) for k, v in values.items()}).to(device)


def draw(
    params: Any, viewmats: Any, cameras: Any, size: tuple[int, int], degree: int = SH_DEGREE
) -> tuple[Any, dict[str, Any]]:
    """Lekelerin bir kameradan görüntüsü (H, W, 3; 0–1 dolayında) ve gsplat'in bilgisi (bölme kuralı için)."""
    import torch
    from gsplat import rasterization

    colors = torch.cat([params["sh0"], params["shN"]], dim=1)
    renders, _, info = rasterization(
        params["means"],
        params["quats"],
        torch.exp(params["scales"]),
        torch.sigmoid(params["opacities"]),
        colors,
        viewmats,
        cameras,
        size[0],
        size[1],
        sh_degree=degree,
        packed=False,
    )
    return renders[0], info


def render(params: dict[str, Any], pose: Floats, camera: Floats, size: tuple[int, int]) -> Image:
    """Lekelerin pose'dan (kameradan dünyaya) görüntüsü, RGB."""
    import torch

    device = params["means"].device
    with torch.no_grad():
        viewmat = torch.from_numpy(np.linalg.inv(pose)).float().to(device)[None]
        image, _ = draw(params, viewmat, torch.from_numpy(camera).float().to(device)[None], size)
        out: Image = (image.clamp(0, 1) * 255).round().byte().cpu().numpy()
    return out


def ssim(image: Any, target: Any) -> Any:
    """Yapı benzerliği (SSIM; 11 × 11 Gauss penceresi, σ 1,5): iki görüntü (H, W, 3; 0–1); aynıysa 1."""
    import torch.nn.functional as functional

    x, y = image.permute(2, 0, 1)[None], target.permute(2, 0, 1)[None]
    window = _window(str(image.device)).to(image.dtype)
    mean_x = functional.conv2d(x, window, padding=5, groups=3)
    mean_y = functional.conv2d(y, window, padding=5, groups=3)
    var_x = functional.conv2d(x * x, window, padding=5, groups=3) - mean_x**2
    var_y = functional.conv2d(y * y, window, padding=5, groups=3) - mean_y**2
    cov = functional.conv2d(x * y, window, padding=5, groups=3) - mean_x * mean_y
    c1, c2 = 0.01**2, 0.03**2
    score = ((2 * mean_x * mean_y + c1) * (2 * cov + c2)) / ((mean_x**2 + mean_y**2 + c1) * (var_x + var_y + c2))
    return score.mean()


@functools.cache
def _window(device: str) -> Any:
    import torch

    axis = torch.arange(11, dtype=torch.float32) - 5
    line = torch.exp(-(axis**2) / (2 * 1.5**2))
    line /= line.sum()
    return (line[:, None] * line[None, :]).expand(3, 1, 11, 11).contiguous().to(device)


def psnr(image: Image, target: Image) -> float:
    """Tepe sinyal-gürültü oranı, dB (yüksek iyi; aynı görüntüde sonsuz)."""
    error = float(np.mean((image.astype(np.float64) - target.astype(np.float64)) ** 2))
    return float("inf") if error == 0 else 10 * np.log10(255.0**2 / error)


def look_at(position: Floats, target: Floats, up: Floats) -> Floats:
    """position'daki, target'a bakan dik kameranın pozu (kameradan dünyaya; z ileri, y aşağı)."""
    forward = np.asarray(target, np.float64) - position
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    pose = np.eye(4)
    pose[:3, :3] = np.stack([right, np.cross(forward, right), forward], axis=1)
    pose[:3, 3] = position
    return pose


def focus(poses: Floats) -> Floats:
    """Kameraların baktığı yer: bütün bakış ışınlarına en yakın nokta (en küçük kareler)."""
    system, value = np.zeros((3, 3)), np.zeros(3)
    for pose in poses:
        direction = pose[:3, 2] / np.linalg.norm(pose[:3, 2])
        across = np.eye(3) - np.outer(direction, direction)  # ışına dik bileşen
        system += across
        value += across @ pose[:3, 3]
    point: Floats = np.linalg.lstsq(system, value, rcond=None)[0]
    return point


def orbit(views: Views, count: int, rise_m: float = 0.4, share: float = 0.85) -> list[Floats]:
    """Sunum bakışları: kameraların baktığı yerin çevresinde bir tur; yarıçap kameraların yatay uzaklığının share'i,
    yükseklik kameralarınkinden rise_m fazla (bir drone'un sahneyi dönüp izlemesi gibi)."""
    target = focus(views.poses)
    up = views.up / np.linalg.norm(views.up)
    centers = views.poses[:, :3, 3] - target
    level = float(np.median(centers @ up))
    flat = centers - np.outer(centers @ up, up)
    radius = share * float(np.median(np.linalg.norm(flat, axis=1)))
    axis_x, axis_y = visual.plane(up)
    first = float(np.arctan2(flat[0] @ axis_y, flat[0] @ axis_x))  # turu ilk karenin yanından başlat
    poses = []
    for k in range(count):
        angle = first + 2 * np.pi * k / count
        position = target + radius * (np.cos(angle) * axis_x + np.sin(angle) * axis_y) + (level + rise_m) * up
        poses.append(look_at(position, target, up))
    return poses


def main(argv: list[str] | None = None) -> int:
    """Kayıttaki son haritayı lekelerle öğrenir; leke dosyasını, sınama ölçüsünü, karşılaştırma ve tur görüntülerini
    KAYIT/splat/'a yazar."""
    import argparse
    import json
    import time

    import cv2
    import open3d as o3d

    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="Son haritayı Gaussian splatting'le çiz (kasif.splat)")
    parser.add_argument("kayit", type=Path, help="veri testinin görselleştirme kaydındaki dizi klasörü")
    parser.add_argument("--adim", type=int, default=STEPS, help="öğrenme adımı")
    parser.add_argument("--tur", type=int, default=24, help="sahnenin çevresindeki bakış sayısı")
    parser.add_argument("--genislik", type=int, help="kareler bu enden genişse küçültülür (öğrenme daha kısa sürer)")
    parser.add_argument("--yalniz-tur", action="store_true", help="öğrenme yok: splat.ply'den yalnız tur bakışları")
    args = parser.parse_args(argv)
    out = args.kayit / "splat"
    out.mkdir(parents=True, exist_ok=True)
    views = load(args.kayit, width=args.genislik)
    if args.yalniz_tur:  # akıcı tur videosu için çok bakış (öğrenilmiş lekelerle)
        ready()
        params = read(out / "splat.ply", "cuda")
        height, width = views.images[0].shape[:2]
        turn = out / "tur_lekeler"
        turn.mkdir(exist_ok=True)
        for n, pose in enumerate(orbit(views, args.tur)):
            drawn = cv2.cvtColor(render(params, pose, views.camera, (width, height)), cv2.COLOR_RGB2BGR)
            cv2.imwrite(str(turn / f"{n:05d}.png"), drawn)
        print(f"{args.tur} bakış: {turn}")
        return 0
    tests = [k for k in range(len(views.images)) if held_out(k)]
    print(f"{len(views.images)} kare ({len(tests)} sınama), {len(views.points)} başlangıç lekesi", flush=True)
    began = time.monotonic()

    def report(step: int, loss: float, count: int) -> None:
        print(f"adım {step}: yitim {loss:.4f}, {count} leke", flush=True)

    params = train(views, args.adim, report)
    seconds = time.monotonic() - began
    from gsplat import export_splats

    parts = (params[k].detach() for k in ("means", "scales", "quats", "opacities", "sh0", "shN"))  # adjust girmez
    export_splats(*parts, format="ply", save_to=str(out / "splat.ply"))
    height, width = views.images[0].shape[:2]
    o3d.io.write_triangle_mesh(str(out / "harita_renkli.ply"), views.mesh)
    mesh = visual.MeshView(views.mesh)
    scores: dict[str, list[float]] = {"splat": [], "mesh": [], "splat_unaligned": []}
    for n, k in enumerate(tests):
        scores["splat_unaligned"].append(
            psnr(render(params, views.poses[k], views.camera, (width, height)), views.images[k])
        )
        pose = align(params, views.images[k], views.poses[k], views.camera)
        drawn = render(params, pose, views.camera, (width, height))
        meshed = mesh.render(pose, views.camera, (width, height))
        scores["splat"].append(psnr(drawn, views.images[k]))
        scores["mesh"].append(psnr(meshed, views.images[k]))
        if n < 6:
            panels = [(views.images[k], "gerçek kare"), (drawn, "Gaussian splatting"), (meshed, "haritanın ağı (TSDF)")]
            cv2.imwrite(str(out / f"karsilastirma_{n}.png"), _row(panels))
    summary = {
        "frames": len(views.images),
        "held_out": len(tests),
        "psnr_splat_db": float(np.mean(scores["splat"])),
        "psnr_mesh_db": float(np.mean(scores["mesh"])),
        "psnr_splat_unaligned_db": float(np.mean(scores["splat_unaligned"])),
        "pose_fix_cm": float(np.median(np.linalg.norm(params["adjust"][:, 3:].cpu().numpy(), axis=1)) * 100),
        "pose_fix_deg": float(np.degrees(np.median(np.linalg.norm(params["adjust"][:, :3].cpu().numpy(), axis=1)))),
        "splats": len(params["means"]),
        "steps": args.adim,
        "seconds": round(seconds, 1),
    }
    (out / "olcu.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    for n, pose in enumerate(orbit(views, args.tur)):
        drawn = render(params, pose, views.camera, (width, height))
        meshed = mesh.render(pose, views.camera, (width, height))
        cv2.imwrite(str(out / f"tur_{n:03d}.png"), _row([(drawn, "Gaussian splatting"), (meshed, "haritanın ağı")]))
    print(json.dumps(summary, ensure_ascii=False))
    print(f"sonuç: {out}")
    return 0


def _row(panels: list[tuple[Image, str]]) -> Image:
    """Görüntüleri (RGB) başlıklarıyla yan yana dizer (BGR)."""
    import cv2

    drawn = []
    for image, title in panels:
        bgr = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_RGB2BGR), np.uint8)
        visual.caption(bgr, title)
        drawn.append(bgr)
    out: Image = np.hstack(drawn)
    return out
