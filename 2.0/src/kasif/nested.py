"""Nested motoru: DA3 Nested Giant-Large (docs/bilesenler/MOTOR.md; karar 0003, 0009).

Model bir kez yüklenir ve ekran kartında kalır. Bir pencere için:
1. Ön işleme (ekran kartında): kareler 504 piksel genişliğe ve 14'ün katı bir yüksekliğe küçültülür (1280 × 720 →
   504 × 280), ImageNet ortalaması ve sapmasıyla düzlenir.
2. Nested: göreli dal (anyview) derinliği ve kamerayı birlikte bulur; metrik dal kendi derinliğini çıkarır ve odak
   uzaklığıyla metreye çevirir; göreli derinlik ve pozların öteleme kısmı metrik olana ölçeklenir.
3. Son işleme: pozlar kameradan pencereye (c2w) çevrilir ve ilk kareye göre yazılır.

Kamera bilgisi (kalibrasyon) verilirse Nested'in bulduğu kamera kalır, yalnız odağı bilinen odağın ±%10'u içine
kırpılır (CLAMP; ölçüm ve gerekçe: MOTOR.md, "Kamera bilgisi verilirse"). Nested pozu ve derinliğin biçimini kendi
kamerasıyla bulur; başka bir kamera konunca yüzeyler üst üste oturmuyor. Kırpma yalnız Nested çok yanıldığında (yere
dik bakışta odağı %42 büyük) devreye girer. DA3 kamera bilgisini kendi girişinde ancak pozla birlikte alıyor; poz
bilinmediği için kırpılan kamera metrik ölçekleme adımına verilir.

Duyarlık: "bf16" ana gövdenin (DINOv2) doğrusal ve evrişim katmanlarını bf16'ya çevirir ve bf16 hesaplar; başlıklar
fp32 kalır, çünkü DA3 onları autocast'siz çalıştırıyor. "fp32" hiçbir şeyi çevirmez (ağırlık 6,8 GB; 8 GB'lık kart
taşar).

Göreli dalın başlığı (DualDPT) derinliğin yanında bir ışın kolu da hesaplıyor; ışınlar yalnız ışından poz bulunurken
(use_ray_pose) kullanılıyor, biz kullanmıyoruz (DA3 onları sonra siliyor). Başlık ana koluyla çalıştırılır
(`_depth_only`): derinlik ve güveni bit bit aynı, başlık 3 karede 139 ms'den 61 ms'ye iner (2026-12-12; MOTOR.md, "Işın
kolu")."""

from __future__ import annotations

import contextlib
import json
import logging
import math
import time
import types
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.nn import functional

from kasif.engine import Image, Result, Window, processed_size, relative, scale_intrinsics

log = logging.getLogger(__name__)

FOLDER = "DA3NESTED-GIANT-LARGE-1.1"  # paths.models altındaki klasör
MEAN = (0.485, 0.456, 0.406)  # ImageNet; DA3 böyle eğitilmiş
STD = (0.229, 0.224, 0.225)
REFERENCE = "saddle_balanced"  # pencerenin dayanak karesini seçme yolu (DA3'ün varsayılanı)
PRECISIONS = ("bf16", "fp32")
SKY = 0.3  # metrik kolun "gök" skoru bunu aşan piksel göktür (Nested'in kendi eşiği)
CLAMP = 0.10  # bilinen kamera verilince Nested'in odağı bilinenin 1/1,1 ile 1,1 katı arasında tutulur (oranda ±%10).
# Ölçüm (2026-12-05): normal bakışta Nested'in odağı kalibrasyondan en çok %4 sapıyor, yere dik bakışta %42; arada
# geniş, güvenli bir bant var. Kırpma ölçeği düzeltmez; asıl düzeltme ToF (karar 0011); ToF gelince yeniden bakılır.
FINGERPRINT_BLOCK = 23  # parmak izi: metrik kolun (ViT-L; kareleri tek tek işler) bu katmanının sınıf işareti. Deney
# (2026-12-10; DONGU): döngülü veri setlerinde aranan yer ilk 3 adayda %79 (ortalaması çıkarılmış izle, eşik 0,4).


@dataclass(frozen=True)
class LoadTimes:
    """Modelin yüklenme süresi, adım adım (s)."""

    read: float  # ağırlık dosyasının okunması
    build: float  # modelin kurulması
    place: float  # ağırlıkların yerleşmesi, bf16'ya çevrilme ve ekran kartına taşınma

    @property
    def total(self) -> float:
        return self.read + self.build + self.place


class NestedEngine:
    """Nested'i ekran kartında tutan motor (kasif.engine.Engine)."""

    def __init__(self, models: Path, precision: str = "bf16", device: str = "cuda") -> None:
        if precision not in PRECISIONS:
            raise ValueError(f"duyarlık {PRECISIONS} içinden olmalı, gelen: {precision!r}")
        self.precision = precision
        self.device = torch.device(device)
        self.net, self.load_times = _load(models / FOLDER, precision, self.device)
        self.mean = torch.tensor(MEAN, device=self.device)[:, None, None]
        self.std = torch.tensor(STD, device=self.device)[:, None, None]
        self.shape: tuple[int, ...] | None = None  # son pencerenin biçimi: (kare sayısı, yükseklik, genişlik)
        self._print: torch.Tensor | None = None  # kancanın yakaladığı sınıf işaretleri (parmak izi)
        self.net.da3_metric.backbone.pretrained.blocks[FINGERPRINT_BLOCK].register_forward_hook(self._catch)
        log.info(
            "Nested yüklendi (%s): %.1f s (dosya %.1f, kurulum %.1f, yerleşme %.1f); %.2f GB",
            precision,
            self.load_times.total,
            self.load_times.read,
            self.load_times.build,
            self.load_times.place,
            torch.cuda.memory_allocated(self.device) / 2**30,
        )

    def run(self, window: Window) -> Result:
        start = time.perf_counter()
        height, width = window.images[0].shape[:2]
        shape = (len(window.images), height, width)
        if shape != self.shape:
            # Biçim değişince PyTorch'un elindeki eski boyda boş parçalar yeni pencereye uymaz ama kartta yer tutar;
            # yeni pencere taşabilir (2026-12-01: TUM'dan sonra uçuşun 6 karesi 1,25 s yerine 2,4 s). Biçim başına
            # bir kez.
            torch.cuda.empty_cache()
            self.shape = shape
        torch.cuda.reset_peak_memory_stats(self.device)
        with torch.inference_mode():
            x = self._prepare(window.images)
            size = (x.shape[-1], x.shape[-2])
            known = None
            if window.intrinsics is not None:
                scaled = scale_intrinsics(window.intrinsics, (width, height), size)
                known = torch.tensor(np.broadcast_to(scaled, (len(window.images), 3, 3)), device=self.device)[None]
            self._print = None
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=self.precision == "bf16"):
                out = self._forward(x, known)
            prints = None if self._print is None else functional.normalize(self._print.float(), dim=-1).cpu().numpy()
            depth = out.depth[0].float().cpu().numpy()
            confidence = out.depth_conf[0].float().cpu().numpy()
            intrinsics = out.intrinsics[0].double().cpu().numpy()
            extrinsics = out.extrinsics[0].double().cpu().numpy()  # (N, 3, 4): pencereden kameraya (w2c)
        torch.cuda.synchronize(self.device)
        full = np.tile(np.eye(4), (len(extrinsics), 1, 1))
        full[:, :3, :] = extrinsics
        return Result(
            ids=list(window.ids),
            depth=depth,
            confidence=confidence,
            intrinsics=intrinsics,
            poses=relative(np.linalg.inv(full)),
            size=size,
            scale=float(out.get("scale_factor", 1.0)),
            seconds=time.perf_counter() - start,
            peak_gb=torch.cuda.max_memory_allocated(self.device) / 2**30,
            fingerprints=prints,
        )

    def available_gb(self) -> float:
        """Bu sürecin pencereler için kullanabileceği bellek: PyTorch'un tuttuğu + kartta boş kalan, GB. Pencere boyunu
        seçmek için (kasif.sizer); öteki uygulamaların kullandığı düşülmüş olur."""
        free, _ = torch.cuda.mem_get_info(self.device)
        return (torch.cuda.memory_reserved(self.device) + free) / 2**30

    def _catch(self, module: torch.nn.Module, inputs: tuple[Any, ...], output: torch.Tensor) -> None:
        """Metrik kolun FINGERPRINT_BLOCK katmanının çıktısı ((kare, işaret, C)): karelerin sınıf işareti saklanır."""
        self._print = output[:, 0].detach()

    def close(self) -> None:
        del self.net
        torch.cuda.empty_cache()

    def _prepare(self, images: list[Image]) -> torch.Tensor:
        """Kareler ekran kartına taşınır, küçültülür ve düzlenir: (1, N, 3, h, w)."""
        stack = torch.from_numpy(np.stack(images)).to(self.device)
        x = stack.permute(0, 3, 1, 2).float().div_(255.0)
        width, height = processed_size(x.shape[-1], x.shape[-2])
        if (x.shape[-1], x.shape[-2]) != (width, height):
            # antialias: küçültürken komşu pikseller ortalansın (OpenCV'nin INTER_AREA'sı gibi); yoksa ince doku titrer
            x = functional.interpolate(x, size=(height, width), mode="bilinear", align_corners=False, antialias=True)
        return ((x - self.mean) / self.std)[None]

    def _forward(self, x: torch.Tensor, known: torch.Tensor | None) -> Any:
        net = self.net
        if known is None:
            return net(x, None, None, [], False, False, REFERENCE)
        # Nested'in kendi forward'ıyla aynı adımlar; yalnız metrik ölçeklemeden önce odak bilinene göre kırpılır
        out = net.da3(x, None, None, [], False, False, REFERENCE)
        out.intrinsics = clamped(out.intrinsics, known)
        metric = net.da3_metric(x)
        out = net._apply_metric_scaling(out, metric)
        out = net._apply_depth_alignment(out, metric)
        # Gök yüzey değildir: uzaklığı sonsuz. Nested'in kendisi göğe penceredeki yüzeylerin %99'luğunu yazıyor: yakın
        # duvarlı bir bahçede gök 4–5 m'de duvar olurdu (açık alanda 29–68 m çıkıyordu; 2026-12-20)
        out.depth = out.depth.masked_fill(metric.sky >= SKY, math.inf)
        return out


def clamped(own: torch.Tensor, known: torch.Tensor, limit: float = CLAMP) -> torch.Tensor:
    """Nested'in kamerası (..., 3, 3); odağı (fx, fy) kare kare bilinen odağın 1/(1 + limit) ile 1 + limit katı arasına
    çekilmiş, merkezi kendi. İkisi aynı çarpanla ölçeklenir: en-boy oranı Nested'inki kalır."""
    with torch.autocast(own.device.type, enabled=False):
        result = own.float().clone()
        ratio = result[..., 0, 0] / known[..., 0, 0].float()
        factor = ratio.clamp(1 / (1 + limit), 1 + limit) / ratio
        result[..., 0, 0] *= factor
        result[..., 1, 1] *= factor
    return result.to(own.dtype)


def _load(folder: Path, precision: str, device: torch.device) -> tuple[Any, LoadTimes]:
    """Modeli kurar ve ağırlıkları yükler. Model boş parametrelerle kurulur, değerler dosyadan atanır. Değeri
    dosyada olmayan parametre ya da dosyada modelde karşılığı olmayan anahtar, yanlış ya da bozuk bir ağırlık dosyası
    demektir. "Eksik" görünen anahtarlar olabilir: DA3'ün başlığında bir LayerNorm dört seviyede ortak kullanılıyor;
    dosyada yalnız ilk seviyenin adıyla duruyor, öbür üç ad aynı katmanı gösteriyor."""
    from depth_anything_3.cfg import create_object  # ağır içe aktarma: yalnız gerçek motor kurulurken
    from omegaconf import OmegaConf
    from safetensors.torch import load_file

    start = time.perf_counter()
    state = load_file(folder / "model.safetensors")
    read = time.perf_counter()
    cfg = OmegaConf.create(json.loads((folder / "config.json").read_text(encoding="utf-8"))["config"])
    del cfg.anyview.gs_head, cfg.anyview.gs_adapter  # Gaussian Splatting parçası kullanılmıyor (karar 0009)
    with _empty_parameters():
        net = create_object(cfg)
    built = time.perf_counter()
    state = {key.removeprefix("model."): value for key, value in state.items() if ".gs_head." not in key}
    _, unexpected = net.load_state_dict(state, strict=False, assign=True)
    empty = [name for name, parameter in net.named_parameters() if parameter.is_meta]
    if unexpected or empty:
        raise RuntimeError(f"ağırlık modele uymuyor: değersiz {empty[:3]}, fazla {list(unexpected)[:3]}")
    del state
    head = net.da3.head
    if hasattr(head.scratch, "refinenet1_aux"):  # DualDPT: ışın kolu atlanır
        head._forward_impl = types.MethodType(_depth_only, head)
    if precision == "bf16":
        for name, module in net.named_modules():
            if name.endswith("backbone") and "cam_" not in name:
                for sub in module.modules():
                    if isinstance(sub, torch.nn.Linear | torch.nn.Conv2d):
                        sub.to(torch.bfloat16)
    net = net.to(device).eval()
    torch.cuda.synchronize(device)
    return net, LoadTimes(read - start, built - read, time.perf_counter() - built)


def _depth_only(
    head: Any, feats: list[torch.Tensor], height: int, width: int, patch_start_idx: int
) -> dict[str, torch.Tensor]:
    """DualDPT'nin iç işlevinin (`_forward_impl`) ana kolu: dört katmanın işaretlerinden derinlik ve güven. Işın (aux)
    kolu hesaplanmaz. Adımlar ve sıraları DA3'ünkiyle aynı (depth_anything_3.model.dualdpt); sonuç bit bit aynı
    (tests/integration/test_nested.py)."""
    from depth_anything_3.model.dualdpt import custom_interpolate

    batch, _, channels = feats[0].shape
    ph, pw = height // head.patch_size, width // head.patch_size
    levels = []
    for stage, take in enumerate(head.intermediate_layer_idx):
        x = head.norm(feats[take][:, patch_start_idx:]).permute(0, 2, 1).reshape(batch, channels, ph, pw)
        x = head.projects[stage](x)
        if head.pos_embed:
            x = head._add_pos_embed(x, width, height)
        levels.append(head.resize_layers[stage](x))
    s = head.scratch
    l1, l2, l3, l4 = s.layer1_rn(levels[0]), s.layer2_rn(levels[1]), s.layer3_rn(levels[2]), s.layer4_rn(levels[3])
    out = s.refinenet4(l4, size=l3.shape[2:])
    out = s.refinenet3(out, l3, size=l2.shape[2:])
    out = s.refinenet2(out, l2, size=l1.shape[2:])
    out = s.output_conv1(s.refinenet1(out, l1))
    size = (int(ph * head.patch_size / head.down_ratio), int(pw * head.patch_size / head.down_ratio))
    fused = custom_interpolate(out, size, mode="bilinear", align_corners=True)
    if head.pos_embed:
        fused = head._add_pos_embed(fused, width, height)
    fmap = s.output_conv2(fused).permute(0, 2, 3, 1)
    depth = head._apply_activation_single(fmap[..., :-1], head.activation)
    confidence = head._apply_activation_single(fmap[..., -1], head.conf_activation)
    return {head.head_main: depth.squeeze(-1), f"{head.head_main}_conf": confidence}


@contextlib.contextmanager
def _empty_parameters() -> Iterator[None]:
    """Model kurulurken parametreleri meta aygıtında (değersiz, belleksiz) açar: rastgele başlatma boşa yapılmaz, çünkü
    değerler sonra dosyadan atanır (load_state_dict(assign=True)). Kurulum 6–7 s'den ~0,2 s'ye iner (2026-12-01).
    Bütün torch.nn.Module'lerin parametre kaydını kısa süre değiştirir; yalnız model kurulurken kullanılır."""
    original = torch.nn.Module.register_parameter

    def register(module: torch.nn.Module, name: str, parameter: torch.nn.Parameter | None) -> None:
        original(module, name, parameter)
        current = module._parameters[name]
        if current is not None:
            module._parameters[name] = torch.nn.Parameter(current.to("meta"), requires_grad=current.requires_grad)

    torch.nn.Module.register_parameter = register  # type: ignore[method-assign,assignment]
    try:
        yield
    finally:
        torch.nn.Module.register_parameter = original  # type: ignore[method-assign]
