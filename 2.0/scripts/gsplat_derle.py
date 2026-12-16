"""gsplat'in CUDA kodunu bu bilgisayarda bir kez derler ve gsplat paketine koyar (gsplat.csrc;
docs/bilesenler/GORSEL.md, "Kurulum"). Gaussian splatting yalnız veri setlerinin son haritası için (kasif.splat;
canlıda değil).

Neden elle: gsplat 1.5.3 kendini ilk kullanımda derlemeye çalışır, ama Windows'ta üç engel var:
1. derleyiciye GCC bayrağı verir (-Wno-attributes): Visual Studio'nun cl'si bunu hata sayar (D8021);
2. Windows'un rpcndr.h'si "small"ı "char" yapar, torch'un bir başlığı bu adı değişken olarak kullanır: Windows
   başlıklarının o kısmı yüklenmez (WIN32_LEAN_AND_MEAN; cl CL'yi, nvcc NVCC_APPEND_FLAGS'i okur);
3. bu bilgisayardaki Visual Studio 2022'de C++ başlıkları ve kütüphaneleri yok; 2019 Build Tools tam (MSVC 14.29;
   CUDA 12.4 destekler).
Derleme gsplat'in kendi kaynaklarıyla, bu ayarlarla yapılır; sonuç gsplat paketinin içine csrc olarak konur: gsplat
önce onu arar, bulunca derlemeye kalkmaz. torch cu128 olduğu için derleyici CUDA 12.x (13 olmaz). gsplat yeniden
kurulursa bu betik yeniden çalıştırılır (~10 dk, işlemciyi doldurur: ölçümle aynı anda çalıştırma).

Kullanım (2.0 klasöründe): .venv\\Scripts\\python scripts\\gsplat_derle.py
"""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

VCVARS = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Auxiliary\Build\vcvars64.bat")
CUDA = Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.4")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    spec = importlib.util.find_spec("gsplat")  # içe aktarmadan: içe aktarılınca kendini derlemeye kalkar
    if spec is None or spec.origin is None:
        print('gsplat kurulu değil (README, "Gaussian splatting")')
        return 1
    package = Path(spec.origin).parent
    command = ["cmd", "/d", "/c", "call", str(VCVARS), ">nul", "&&", "set"]
    found = subprocess.run(command, capture_output=True, text=True)
    for line in found.stdout.splitlines():  # Visual Studio'nun derleme ortamı (PATH, INCLUDE, LIB …)
        key, _, value = line.partition("=")
        if key and value:
            os.environ[key] = value
    if shutil.which("cl") is None:
        print(f"derleyici bulunamadı: {VCVARS}")
        return 1
    import torch
    from torch.utils.cpp_extension import load

    major, minor = torch.cuda.get_device_capability()
    os.environ |= {
        "CUDA_HOME": str(CUDA),
        "CUDA_PATH": str(CUDA),
        "PATH": os.pathsep.join([str(CUDA / "bin"), str(Path(sys.prefix) / "Scripts"), os.environ["PATH"]]),
        "CL": "/DWIN32_LEAN_AND_MEAN",
        "NVCC_APPEND_FLAGS": "-DWIN32_LEAN_AND_MEAN",
        "DISTUTILS_USE_SDK": "1",
        "TORCH_CUDA_ARCH_LIST": f"{major}.{minor}",
        "MAX_JOBS": os.environ.get("MAX_JOBS", "8"),
    }
    cuda = package / "cuda"
    sources = sorted((cuda / "csrc").glob("*.cu")) + sorted((cuda / "csrc").glob("*.cpp")) + [cuda / "ext.cpp"]
    build = Path(sys.prefix) / "torch_extensions" / "gsplat_csrc"
    build.mkdir(parents=True, exist_ok=True)
    load(
        name="csrc",
        sources=[str(s) for s in sources],
        extra_cflags=["/O2"],
        extra_cuda_cflags=["-O3", "-use_fast_math"],
        extra_include_paths=[str(cuda / "include"), str(cuda / "csrc" / "third_party" / "glm")],
        build_directory=str(build),
        verbose=True,
    )
    shutil.copy2(build / "csrc.pyd", package / "csrc.pyd")
    check = "import torch; from gsplat import csrc; print('gsplat.csrc hazır')"
    return subprocess.run([sys.executable, "-c", check]).returncode


if __name__ == "__main__":
    sys.exit(main())
