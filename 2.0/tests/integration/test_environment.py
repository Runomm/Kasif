"""Ortam testi (Faz 0 kapısı): ekran kartı, DA3 model kodu ve Nested ağırlığı kullanıma hazır mı."""

import hashlib
import subprocess
import sys

import pytest
import torch

from kasif import config

pytestmark = pytest.mark.integration

NESTED_DIR = "DA3NESTED-GIANT-LARGE-1.1"
NESTED_SIZE = 6_759_558_100
# huggingface.co/depth-anything/DA3NESTED-GIANT-LARGE-1.1, model.safetensors (LFS oid), 2026-11-25'te okundu
NESTED_SHA256 = "8ebe871a022ed58d2fc8fdfb2ebdb31d57b60fe39611c849095851a7b7c6020c"


@pytest.mark.gpu
def test_cuda_ready() -> None:
    assert torch.cuda.is_available(), "CUDA görünmüyor: PyTorch'un CPU sürümü mü kurulmuş?"
    assert torch.version.cuda == "12.8"
    assert torch.cuda.get_device_properties(0).total_memory >= 7.5 * 2**30


def test_da3_model_code_needs_no_optional_packages() -> None:
    # GS parçası kullanılmıyor (docs/karar/0009): model kodu evo, gsplat gibi ağır paketleri çekmemeli. Ayrı süreçte:
    # haritanın Open3D'si (karar 0013) testlerin sürecinde zaten yüklü olabilir.
    code = (
        "import importlib, sys; importlib.import_module('depth_anything_3.model'); "
        "print(sorted({'evo', 'gsplat', 'trimesh', 'moviepy', 'open3d'} & sys.modules.keys()))"
    )
    loaded = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=300)
    assert loaded.stdout.strip() == "[]"


@pytest.mark.slow
def test_nested_weights_match_official_hash() -> None:
    weights = config.load().models / NESTED_DIR / "model.safetensors"
    assert weights.stat().st_size == NESTED_SIZE
    digest = hashlib.sha256()
    with weights.open("rb") as f:
        while chunk := f.read(64 * 2**20):
            digest.update(chunk)
    assert digest.hexdigest() == NESTED_SHA256
