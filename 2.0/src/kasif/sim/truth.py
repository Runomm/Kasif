"""İdeal algı (Faz 7b; docs/bilesenler/SIMULASYON.md, "İki algı kipi"): Nested'in yerine sanal sahnenin gerçek derinliği
ve gerçek konumu.

Benzetme: cevap anahtarıyla çalışmak. Otopilotun ve planlayıcının mantığı, derinliğin hatası karışmadan ve ekran kartı
beklemeden sınanır; koşu sayısı yalnız süreyle sınırlı.

Motor (kasif.engine.Engine) gibi çalışır. Penceredeki karelerin kimliği kaynağın paket numarasıdır; her numaranın
gerçek kamera pozunu koşu verir (sanal köprü her karenin varış anında pozu saklar: SimBridge.truth; kasif.sim.run).
Derinlik sahneden ışın izlenerek çizilir; pozlar pencerenin ilk karesine göredir (Nested gibi); parmak izi sahte
motorunki (yerden ve bakıştan; kasif.fake_engine)."""

from __future__ import annotations

import time
from collections.abc import Callable

import numpy as np

from kasif.engine import Floats, Result, Window, processed_size, relative, scale_intrinsics
from kasif.fake_engine import fingerprint
from kasif.sim.scene import View


class TruthEngine:
    """camera: yayın boyundaki (stream) gerçek kamera bilgisi; truth: paket numarası → kameradan dünyaya gerçek poz;
    outdoor: yüzey görülmeyen yer göktür, derinliği Nested'deki gibi sonsuz (odada pencerenin dışı: ölçüm yok, 0)."""

    def __init__(
        self,
        scene: View,
        truth: Callable[[int], Floats],
        camera: Floats,
        stream: tuple[int, int] = (1280, 720),
        outdoor: bool = False,
    ) -> None:
        self._scene, self._sky = scene, np.float32(np.inf if outdoor else 0.0)
        self._truth = truth
        self._camera, self._stream = camera, stream
        self.windows = 0

    def run(self, window: Window) -> Result:
        start = time.perf_counter()
        height, width = window.images[0].shape[:2]
        size = processed_size(width, height)
        intrinsics = scale_intrinsics(self._camera, self._stream, size)
        world = np.stack([self._truth(i) for i in window.ids])
        depth = np.stack([self._scene.view(pose, intrinsics, size)[1] for pose in world])
        depth[depth == 0.0] = self._sky
        count = len(window.ids)
        self.windows += 1
        return Result(
            ids=list(window.ids),
            depth=depth,
            confidence=np.ones_like(depth),
            intrinsics=np.broadcast_to(intrinsics, (count, 3, 3)).copy(),
            poses=relative(world),
            size=size,
            scale=1.0,
            seconds=time.perf_counter() - start,
            peak_gb=0.0,
            fingerprints=np.stack([fingerprint(pose) for pose in world]),
        )

    def close(self) -> None:
        """Bırakılacak kaynak yok."""
