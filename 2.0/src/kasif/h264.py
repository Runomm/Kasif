"""Drone'un fişi: H.264 karelerinin başlığındaki sıra sayacını (frame_num) okur. Kayıp kare koruması bununla çalışır
(docs/bilesenler/KORUMA.md).

Drone'un kodlayıcısı her kareye sırayla bir numara yazar. Numara karenin kendi baytlarında, dilim başlığındadır; köprü
baytları olduğu gibi ilettiği için PC onu doğrudan okur. Sayacın kaçta başa saracağı akışın başındaki SPS biriminde
yazar (drone'da 16). Okuyucu her paketin tek ve tam bir kare olduğunu da denetler."""

from __future__ import annotations

import re
from dataclasses import dataclass

NAL_SLICE = 1  # I-kare olmayan dilim
NAL_IDR = 5  # I-kare dilimi: zincir burada yeniden başlar
NAL_SPS = 7  # akışın ayarları: çözünürlük, sayacın uzunluğu
NAL_PPS = 8

START_CODE = re.compile(rb"\x00\x00\x01")
# High ve üstü profillerde SPS'te sayaçtan önce renk biçimi alanları var (H.264, 7.3.2.1.1)
HIGH_PROFILES = frozenset({100, 110, 122, 244, 44, 83, 86, 118, 128, 138, 139, 134, 135})
SLICE_HEADER_BYTES = 32  # sayaç dilim başlığının ilk birkaç baytında; dilimin tamamını okumaya gerek yok


class ParseError(ValueError):
    """Paket beklenen biçimde değil: dilim yok, kare yarım ya da iki kare, bayt erken bitti."""


@dataclass(frozen=True)
class Picture:
    """Bir karenin fişi."""

    frame_num: int
    max_frame_num: int  # sayaç bu değere varınca 0'a döner
    idr: bool  # I-kare: kendinden önceki hiçbir kareye dayanmaz
    reference: bool  # sonraki kareler buna dayanabilir


class _Bits:
    """Bit bit okuyucu. H.264'ün alanları çoğunlukla değişken uzunlukta (Exp-Golomb) kodlanır."""

    def __init__(self, data: bytes) -> None:
        self._value = int.from_bytes(data, "big")
        self._left = len(data) * 8

    def u(self, count: int) -> int:
        """count bitlik işaretsiz sayı."""
        if count > self._left:
            raise ParseError("bayt erken bitti")
        self._left -= count
        return (self._value >> self._left) & ((1 << count) - 1)

    def ue(self) -> int:
        """Exp-Golomb: n sıfır, bir 1, sonra n bit."""
        zeros = 0
        while self.u(1) == 0:
            zeros += 1
            if zeros > 31:
                raise ParseError("geçersiz Exp-Golomb kodu")
        return (1 << zeros) - 1 + self.u(zeros)


def _rbsp(data: bytes) -> bytes:
    """Kodlayıcının, başlangıç koduna benzemesin diye araya koyduğu 03 baytlarını çıkarır (00 00 03 → 00 00)."""
    return data.replace(b"\x00\x00\x03", b"\x00\x00")


def _units(payload: bytes) -> list[bytes]:
    """Paketteki birimler (NAL), başlangıç kodları atılmış olarak."""
    starts = [match.end() for match in START_CODE.finditer(payload)]
    ends = [start - 3 for start in starts[1:]] + [len(payload)] if starts else []
    return [payload[start:end] for start, end in zip(starts, ends, strict=True) if start < end]


class Parser:
    """Paketleri sırayla okur. Akışın SPS ve PPS birimlerini aklında tutar: dilim başlığı onlarsız okunamaz."""

    def __init__(self) -> None:
        self._sps: dict[int, int] = {}  # SPS no → sayacın bit sayısı
        self._pps: dict[int, int] = {}  # PPS no → dayandığı SPS no

    def picture(self, payload: bytes) -> Picture:
        """Paketteki karenin fişi. Paket tek ve tam bir kare değilse ParseError: dilim yok, ilk dilim karenin
        başından başlamıyor ya da pakette ikinci bir kare var."""
        picture: Picture | None = None
        for unit in _units(payload):
            kind = unit[0] & 0x1F
            if kind == NAL_SPS:
                self._read_sps(unit)
            elif kind == NAL_PPS:
                self._read_pps(unit)
            elif kind in (NAL_SLICE, NAL_IDR):
                first_block, slice_picture = self._read_slice(unit)
                if picture is None and first_block != 0:
                    raise ParseError("paket karenin ortasından başlıyor")
                if picture is not None and first_block == 0:
                    raise ParseError("pakette ikinci bir kare var")
                picture = picture or slice_picture
        if picture is None:
            raise ParseError("pakette kare dilimi yok")
        return picture

    def _read_sps(self, unit: bytes) -> None:
        bits = _Bits(_rbsp(unit[1:]))
        profile = bits.u(8)
        bits.u(16)  # kısıt bayrakları ve düzey
        sps_id = bits.ue()
        # Drone'un akışında bu iki seçenek kapalı. Açık gelirse sayaç yanlış okunmasın: hata verilir, koruma da
        # bütün kareleri kullanılmaz sayar.
        if profile in HIGH_PROFILES:
            if bits.ue() == 3 and bits.u(1):  # renk biçimi 4:4:4 ve her renk ayrı dilimde
                raise ParseError("ayrı renk düzlemli akış desteklenmiyor")
            bits.ue()  # parlaklık bit derinliği
            bits.ue()  # renk bit derinliği
            bits.u(1)  # kayıpsız kodlama bayrağı
            if bits.u(1):
                raise ParseError("SPS'te nicemleme tablosu var; desteklenmiyor")
        self._sps[sps_id] = bits.ue() + 4

    def _read_pps(self, unit: bytes) -> None:
        bits = _Bits(_rbsp(unit[1:]))
        pps_id = bits.ue()
        self._pps[pps_id] = bits.ue()

    def _read_slice(self, unit: bytes) -> tuple[int, Picture]:
        """(dilimin başladığı blok, kare fişi)"""
        bits = _Bits(_rbsp(unit[1:SLICE_HEADER_BYTES]))
        first_block = bits.ue()
        bits.ue()  # dilim türü
        sps_id = self._pps.get(bits.ue())
        if sps_id is None or sps_id not in self._sps:
            raise ParseError("dilimin dayandığı SPS ya da PPS henüz gelmedi")
        length = self._sps[sps_id]
        idr = unit[0] & 0x1F == NAL_IDR
        reference = (unit[0] >> 5) & 0x03 != 0
        return first_block, Picture(bits.u(length), 1 << length, idr, reference)
