"""Kod çözücü: köprünün H.264/H.265 paketlerini görüntü karelerine çevirir (PyAV, içinde FFmpeg).

Canlı köprü ve kayıt aynı çözücüyü kullanır. Her pakete sıra numarası pts olarak verilir ve çözülen kare onu geri
taşır. Böylece çözücü bir kareyi bekletse ya da sırasını değiştirse bile karenin hangi paketten çıktığı kesin bilinir;
karenin zamanı o paketin satırından okunur."""

from __future__ import annotations

import av
from av.codec.context import ThreadType


class DecodeError(ValueError):
    """Paket çözülemedi: bozuk veri."""


class Decoder:
    def __init__(self, codec: str) -> None:
        """codec: FFmpeg'in kodek adı, "h264" ya da "hevc" (kayıtta recording.Recording.codec)."""
        context = av.CodecContext.create(codec, "r")
        if not isinstance(context, av.VideoCodecContext):
            raise ValueError(f"video kodeki değil: {codec}")
        # Kare iş parçacıkları (FRAME) çözmeyi hızlandırır ama her biri bir kare bekletir; dilim iş parçacıkları
        # (SLICE) bekletmez. Bizde gecikme hızdan önemli.
        context.thread_type = ThreadType.SLICE
        self._context = context

    def decode(self, index: int, payload: bytes) -> list[av.VideoFrame]:
        """Bir paketi çözer ve çıkan kareleri döndürür. Her karenin pts'i, çıktığı paketin numarasıdır (DJI'ın pts'i
        değil). İlk I-kareden önceki P-kareler DecodeError verir; sonraki I-karede çözme kendiliğinden düzelir."""
        packet = av.Packet(payload)
        packet.pts = index
        try:
            return self._context.decode(packet)
        except av.FFmpegError as error:
            raise DecodeError(f"paket {index} çözülemedi: {error}") from error

    def flush(self) -> list[av.VideoFrame]:
        """Akış bitince çözücünün beklettiği kareleri verir. Bekletme, B-kareli akışlarda olur."""
        return self._context.decode(None)
