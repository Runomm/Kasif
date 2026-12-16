"""Pencere zinciri, canlı katman (docs/bilesenler/ZINCIR.md; karar 0011).

Nested bir penceredeki karelerin yalnız birbirine göre yerini verir; uçuşun bütün yolu için pencereler birbirine
eklenmelidir. Benzetme: zincirin halkaları. Her yeni anahtar kare, yeri zaten bilinen en çok iki "çapa" kareyle
birlikte motora gider; motor üçünün birbirine göre yerini verir; çapaların yeri bilindiği için yeni karenin yeri de
bulunur.

- Sıçrama kuralı: çapalar son 3 anahtar kareden, yeni kareye ve birbirine 45°'den yakın bakanlardan seçilir. Bakış
  yönü gimbalden gelir; kural pencere kurulmadan uygulanır. İki çapa yoksa pencere 2 kare. Hiç yoksa pencere kurulmaz:
  yeni kare yeni bir parça başlatır (parçanın ilk karesi, pozu birim matris).
- Yeni karenin yeri her çapadan ayrı bulunur (çapanın zincirdeki pozu · penceredeki göreli poz) ve ikisi ortalanır.
- Zayıf kare (kare seçici) çapa olamaz: yeri bulunur, ama sonraki karelere dayanak olmaz. Son 3 kareye yine sayılır
  (şüpheli ve suçlanan kare gibi): çapası olamayan kareler art arda gelince eski çapalar havuzdan düşer, yeni parça
  başlar. Yoksa uzak geçmişten bir çapa havuzda takılı kalır ve her yeni pencereyi bozar (ETH3D large_loop'ta karanlık
  aralıktan sonra görüldü, 2026-12-06).

Sağlamlık denetimleri (karar 0011):
- Ortak kare: iki çapadan bulunan yerler birbirini tutmalı; tutmuyorsa pencere çapaların zincirdeki göreli yerini
  tutmuyor demektir.
- Yön: yeni karenin en yeni çapaya göre dönüşü gimbalin dönüşünü tutmalı.
- Dikey: yeni karenin en yeni çapaya göre yükselmesi barometreninkini ya da ToF'unkini tutmalı (üç tanıktan ikisi;
  tanıklar birbirini tutmuyorsa Nested'in biriyle tutması yeter: ToF eşyanın üstünde sıçrar). Dünyanın yukarısı
  verilmezse (yerçekimine hizalı olmayan veri seti) denetim yok.
Biri tutmazsa "birini çıkar": karelerden biri dışarıda bırakılarak iki karelik pencereler ölçülür.
- Çapaların ikisi kendi başına ölçülür. Zinciri tutmuyorsa suçlu en yeni çapadır (yeri en az doğrulanmış olan): çapalığı
  biter, yeni kare eski çapayla ölçülür.
- Çapalar zinciri tutuyorsa yeni kare her çapayla ayrı ölçülür. İki ölçüm birbirini, gimbali ve dikey tanıkları
  tutuyorsa yer onların ortalaması ("yeniden ölçüldü"); tutmuyorsa suçlu yeni karedir: "şüpheli" olur.
Şüpheli kare yerine konur (kaydı tutulur), ama sonraki karelere çapa olmaz; haritaya girmez (karar 0011:
birini çıkar'ı geçemeyen kare çizilmez).

Parça köprüsü (karar 0011, "Yeni parça ve telemetri köprüsü"): yeni parçanın ilk karesi, son yerleştirilen şüphesiz
kareye telemetriyle bağlanır. Dönüş gimbalden (önceki parçanın yönü gimbale oturtulur), yer değişimi telemetriden (hızın
tümlevi ve barometre). Böylece her kare ilk parçanın koordinatında da bilinir; köprünün doğruluğu telemetrininki kadar
(kaba). Ortak görüş çıkınca döngü kapama düzeltir (Faz 5).

Köprü karesi (karar 0011; sahibinin kararı, 2026-12-10): hızlı dönüşte çekilmiş kare (kayıttan kipte; canlı kip onu hiç
almaz) zinciri bağlar ve sağlamsa çapa olur. Çapası bulunamazsa ya da şüpheli çıkarsa hiç alınmamış sayılır ("atlandı"):
havuzda yer kaplamaz, yeni parça başlatmaz, birini çıkar'ın suçlaması da geri alınır. 31 Ekim uçuşu böyle hiç kopmadı;
şüpheli köprü kareleri havuzu doldurunca eski çapalar düşüyor ve zincir kopuyordu. Haritaya çizilmez (kasif.replay).

ToF'la ölçek (Faz 4a; kasif.scale): ölçek verilirse her pencerenin derinliği ve yer değişimleri o anki çarpanla
(Scale.factor) çarpılır; yerleştirilen her şüphesiz kareden (zemin görünüyor, ToF geçerli) yeni bir ölçüm alınır.
Çarpan kestirime yavaşça yaklaşır (anahtar kare başına en çok %2): birden sıçrasa çapalar pencereyi tutmazdı. Yükseklik
çapası verilirse kabul edilen ToF ölçümleri kameranın yüksekliğini de düzeltir. Ölçeğin taşınması açıksa (Scale.carry;
yalnız simülasyonda) ölçek çapalardan gelir: pencereninki çapaların dayanağından, yeni karenin derinliğininki
çapalarla örtüşmeden; ToF'un kabul edilen ölçümü taşınan ölçeğin hatasının yarısını düzeltir (kasif.scale)."""

from __future__ import annotations

import dataclasses
import math
from collections import defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from kasif.engine import Engine, Floats, Image, Result, Window
from kasif.evaluation import align_rotations, angle, camera_rotation
from kasif.scale import TOF_OFFSET_M, Anchor, Scale, floor_height, tof_error
from kasif.selector import Keyframe

JUMP_DEG = 45.0  # çapa, yeni kareye ve öbür çapaya bundan yakın bakmalı (sıçrama kuralı; karar 0011)
RECENT = 3  # çapalar son kaç anahtar kareden seçilir
SPREAD_M = 0.10  # iki ölçüm yerde bundan çok ayrılırsa birbirini tutmuyor (ortak kare; veriyle ayarlanacak)
SPREAD_DEG = 3.0  # ... yönde
TURN_DEG = 5.0  # penceredeki dönüş gimbalinkinden bundan çok ayrılırsa yön tutmuyor. Veri testi (2026-12-07): 3°'de
# yanlış alarm iki katıydı; ETH3D large_loop'ta karanlıktan sonraki iki iyi kare şüpheli sayıldı, yol 30 cm kaydı.
CLIMB_M = 0.15  # Nested'in yükselmesi tanıklarınkinden bundan çok ayrılırsa dikey tutmuyor (ToF 0,1 m adımlı)
UP_NED = (0.0, 0.0, -1.0)  # KDA'da yukarı
HOLD_M = 0.4  # DJI konum tutarken drone bu çemberin dışına çıkmaz (karar 0011; ±0,3 m'si OPTI denemesiyle ölçülecek)
CAMERA_ARM_M = 0.08  # kamera gövdenin dönme ekseninden bu kadar önde: yerinde dönüşte en çok iki katı kadar kayar
SPEED_FACTOR, SPEED_MARGIN_M = 1.5, 0.3  # Nested'in yatay yolu DJI'ınkinin 1,5 katı + 0,3 m'yi aşamaz (hız denetimi)
TILT_DPS = 5.0  # gimbal bundan hızlı eğilirken zemin ölçülmez: video ile telemetri arasındaki farkın bilinmeyen payı
# (ilk dönüşe dek 185 ms sayılır, gerçekte 95–190 ms) karenin eğimini kaydırır. 30°/s'de 65 ms'lik pay ~2°: 1,2 m'deki
# zemin ~5 cm kısa bulunur (simülasyon, 2026-12-17). 5°/s'de 100 ms'lik pay 0,5° (~1 cm).


@dataclass(frozen=True)
class Clues:
    """Telemetrinin karenin anındaki değerleri."""

    attitude: Floats  # 3 × 3, kameradan dünyaya (gimbal); bakış yönü üçüncü sütun
    moved: Floats | None = None  # m, dünyada: başlangıçtan beri yer değiştirme (hızın tümlevi, barometre); kaba
    altitude: float | None = None  # m, barometrik yükseklik (yukarı artı); dikey denetimin tanığı
    tof: float | None = None  # m, alttaki ilk yüzeye (ToF); dikey denetimin tanığı
    t: float = math.nan  # karenin anı (köprü saati, ms)
    steady_since: float = math.inf  # DJI'ın konum kaynağı ne zamandan beri güvenilir (hız denetimi; kasif.selector)
    held_since: float = math.inf  # ... ne zamandan beri konum tutuyor: çubuk ortada (yatay denetim)
    tilt_dps: float = 0.0  # karenin ±0,15 s çevresinde gimbalin en hızlı eğilmesi, °/s (kasif.selector; zemin ölçümü)


@dataclass(frozen=True)
class Placement:
    """Yeni karenin zincirdeki yeri."""

    id: int
    pose: Floats  # 4 × 4, kameradan parçanın koordinatına (parçanın ilk karesinin kamerası), metre
    segment: int  # parçanın numarası, 0'dan
    anchors: list[int]  # penceredeki çapaların kimlikleri, eskiden yeniye; yeni parçanın ilk karesinde boş
    spread_m: float  # iki çapadan bulunan yerlerin farkı (ortak kare); tek çapada nan
    spread_deg: float  # ... yönlerin farkı
    turn_deg: float  # en yeni çapaya göre dönüşün gimbalinkinden farkı (yön); çapasızsa nan
    climb_m: float  # en yeni çapaya göre yükselmenin en yakın tanıktan farkı (dikey); tanık yoksa nan
    problems: list[str]  # tutmayan denetimler: "ortak kare", "yön", "dikey", "hız", "yatay"
    verdict: (
        str  # "güvenilir", "yeniden ölçüldü", "şüpheli", "yeni parça" ya da "atlandı" (köprü karesi, zincire girmedi)
    )
    blamed: int | None  # birini çıkar'ın suçladığı çapa (çapalığı bitti); yoksa None
    joined: Floats | None  # 4 × 4, ilk parçanın koordinatında (parça köprüleriyle); köprü kurulamadıysa None
    result: Result | None  # pencerenin sonucu (derinlik haritaya gider); yeni parçanın ilk karesinde None
    floor: bool = False  # ToF zemini ölçtü: ölçek bu ölçümü kabul etti (yükseklik çapası; kasif.loop)
    factor: float = 1.0  # pencereye uygulanan ölçek çarpanı (kasif.scale: ToF'tan ya da çapalardan)


@dataclass(frozen=True)
class _Link:
    id: int
    image: Image
    pose: Floats
    segment: int
    clues: Clues
    anchor: bool  # çapa olabilir mi: zayıf, şüpheli ve suçlanan kare olamaz


class Chain:
    """Anahtar kareleri sırayla zincire ekler. intrinsics: kameranın 3 × 3 bilgisi (görüntünün kendi boyunda); motor
    Nested'in odağını ona göre kırpar (MOTOR, "Kamera bilgisi verilirse"). up: gimbalin dünyasında yukarı (birim vektör;
    KDA'da UP_NED); verilmezse dikey denetim yapılmaz. scale: ToF'la ölçek (yukarının bilinmesini ister); verilmezse
    Nested'in ölçeği olduğu gibi kullanılır. anchor: yükseklik çapası (scale'in kabul ettiği ToF ölçümleriyle)."""

    def __init__(
        self,
        engine: Engine,
        intrinsics: Floats | None = None,
        up: Floats | None = None,
        scale: Scale | None = None,
        anchor: Anchor | None = None,
    ) -> None:
        self.engine = engine
        self.intrinsics = intrinsics
        self.up = up
        self.scale = scale
        self.anchor = anchor
        self._resets = 0  # ölçeğin zemini en son kaç kez yeni düzeye dönmüştü (yükseklik çapası onu izler)
        self.segments = 0
        self._recent: deque[_Link] = deque(maxlen=RECENT)  # son anahtar kareler; çapa yalnız anchor olanlardan
        self._last: _Link | None = None  # son yerleştirilen şüphesiz kare (köprü buradan kurulur)
        self._rotations: dict[int, list[tuple[Floats, Floats]]] = defaultdict(list)  # parça → (zincirdeki, gimbal)
        self._joins: dict[int, Floats | None] = {}  # parça → ilk parçanın koordinatına dönüşüm

    def add(self, frame_id: int, image: Image, clues: Clues, weak: bool = False, bridge: bool = False) -> Placement:
        """frame_id: karenin kimliği; clues: o anın telemetrisi; weak: zayıf kare; bridge: köprü karesi (hızlı dönüşte
        çekilmiş): bağlanamaz ya da şüpheli çıkarsa hiç alınmamış sayılır (yukarıda, "Köprü karesi")."""
        recent = [link for link in self._recent if link.anchor]  # son 3 kare içinde çapa olabilenler (karar 0011)
        view = clues.attitude[:, 2]
        anchors = [recent[k] for k in choose([(link.clues.attitude[:, 2], link.segment) for link in recent], view)]
        if not anchors and bridge:
            nan = math.nan
            return Placement(
                frame_id, np.eye(4), max(self.segments - 1, 0), [], nan, nan, nan, nan, [], "atlandı", None, None, None
            )
        if not anchors:
            segment, self.segments = self.segments, self.segments + 1
            self._joins[segment] = self._bridge(clues)
            pose: Floats = np.eye(4)
            placement = Placement(
                frame_id,
                pose,
                segment,
                [],
                math.nan,
                math.nan,
                math.nan,
                math.nan,
                [],
                "yeni parça",
                None,
                self._joins[segment],
                None,
            )
        else:
            pool = self._recent.copy()  # birini çıkar bir çapayı suçlayabilir: atlanan köprü karesinde geri alınır
            placement = self._place(frame_id, image, clues, anchors)
            if bridge and placement.verdict == "şüpheli":
                self._recent = pool
                return dataclasses.replace(placement, verdict="atlandı", joined=None, result=None)
        suspect = (
            placement.verdict == "şüpheli"
        )  # yanlış olabilir: köprüye, gimbal oturtmasına ve çapalığa dayanak olmaz
        if not suspect:
            placement = self._measure(placement, clues)
        link = _Link(frame_id, image, placement.pose, placement.segment, clues, not (weak or suspect))
        self._recent.append(link)  # şüpheli ve zayıf kare de son 3'e sayılır: eski çapalar böylece havuzdan düşer
        if not suspect:
            self._last = link
            self._rotations[placement.segment].append((placement.pose[:3, :3], clues.attitude))
        return placement

    def _measure(self, placement: Placement, clues: Clues) -> Placement:
        """ToF'la ölçeğin ölçümü (zemin görünüyorsa ve gimbal eğilmiyorsa: TILT_DPS) ve yükseklik çapası (ölçüm kabul
        edildiyse). Sonuç: kare, çapa uygulandıysa yüksekliği düzeltilmiş."""
        result = placement.result  # yeni kare pencerenin sonuncusu; derinliği pencerenin çarpanıyla çarpılmış
        if self.scale is None or result is None:
            return placement
        if self.up is None:  # zemin aranamaz: ölçek yalnız taşınır
            self.scale.keep(result)
            return placement
        tilting = clues.tilt_dps > TILT_DPS  # karenin eğimi güvenilmez: zemin kayık bulunur
        floor = None if tilting else floor_height(result.depth[-1], result.intrinsics[-1], clues.attitude, self.up)
        raw = None if floor is None else floor / placement.factor
        accepted = self.scale.add(clues.tof, clues.altitude, raw, self._pitch(clues))
        tof = clues.tof
        self.scale.keep(result, tof_error(tof, floor) if accepted and tof and floor else None)
        placement = dataclasses.replace(placement, floor=accepted)
        pairs = self._rotations[placement.segment][-RECENT * 3 :]
        if self.anchor is not None and self.scale.resets != self._resets:  # önceki "zemin" eşyaymış (kasif.scale)
            self._resets = self.scale.resets
            self.anchor.forget()
        if self.anchor is None or not accepted or clues.tof is None or len(pairs) < 2:
            return placement
        to_world, _ = align_rotations([own for own, _ in pairs], [gimbal for _, gimbal in pairs])
        up = to_world.T @ self.up  # dünyanın yukarısı parçanın koordinatında
        height = float(up @ placement.pose[:3, 3])
        pose = placement.pose.copy()
        pose[:3, 3] += self.anchor.correct(placement.segment, height, clues.tof + TOF_OFFSET_M) * up
        join = self._joins.get(placement.segment)
        return dataclasses.replace(placement, pose=pose, joined=None if join is None else join @ pose)

    def _place(self, frame_id: int, image: Image, clues: Clues, anchors: list[_Link]) -> Placement:
        result, factor = self._run([(a.id, a.image) for a in anchors] + [(frame_id, image)])
        pose, spread_m, spread_deg = locate([a.pose for a in anchors], result.poses)
        turn = turn_error(anchors[-1], pose, clues.attitude)
        climb = self._climb(anchors[-1], pose, clues)
        road = travel(anchors[-1], pose)
        checks = (
            ("ortak kare", _apart(spread_m, spread_deg)),
            ("yön", turn > TURN_DEG),
            ("dikey", climb > CLIMB_M),
            ("hız", too_fast(anchors[-1].clues, clues, road)),
            ("yatay", drifted(anchors[-1].clues, clues, road)),
        )
        problems = [name for name, failed in checks if failed]
        verdict, blamed, used = "güvenilir", None, [a.id for a in anchors]
        if problems:
            pose, verdict, blamed = self._recheck(frame_id, image, clues, anchors, pose)
        join = self._joins.get(anchors[0].segment)
        return Placement(
            frame_id,
            pose,
            anchors[0].segment,
            used,
            spread_m,
            spread_deg,
            turn,
            climb,
            problems,
            verdict,
            blamed,
            None if join is None else join @ pose,
            result,
            factor=factor,
        )

    def _recheck(
        self, frame_id: int, image: Image, clues: Clues, anchors: list[_Link], pose: Floats
    ) -> tuple[Floats, str, int | None]:
        """Birini çıkar. Sonuç: yeni karenin yeri, hüküm ve suçlanan çapa. Tek çapalı pencerede çıkarılacak kare yok
        (aynı pencere yeniden ölçülürse aynı sonuç çıkar): yeni kare şüpheli."""
        if len(anchors) == 1:
            return pose, "şüpheli", None
        older, newer = anchors
        pair, _ = self._run([(older.id, older.image), (newer.id, newer.image)])
        if not agree(np.linalg.inv(pair.poses[0]) @ pair.poses[1], np.linalg.inv(older.pose) @ newer.pose):
            self._recent = deque(
                (dataclasses.replace(link, anchor=False) if link is newer else link for link in self._recent),
                maxlen=RECENT,
            )
            alone = self._estimate(older, frame_id, image)
            return alone, "yeniden ölçüldü" if self._fits(older, alone, clues) else "şüpheli", newer.id
        estimates = [self._estimate(anchor, frame_id, image) for anchor in anchors]
        fits = all(self._fits(a, e, clues) for a, e in zip(anchors, estimates, strict=True))
        if fits and agree(estimates[0], estimates[1]):
            return average(estimates), "yeniden ölçüldü", None
        return pose, "şüpheli", None

    def _fits(self, anchor: _Link, pose: Floats, clues: Clues) -> bool:
        """Yön ve dikey denetim bu çapaya göre tutuyor mu."""
        return turn_error(anchor, pose, clues.attitude) <= TURN_DEG and not self._climb(anchor, pose, clues) > CLIMB_M

    def _climb(self, anchor: _Link, pose: Floats, clues: Clues) -> float:
        """Yeni karenin çapaya göre yükselmesinin (zincirde, parça gimbale oturtularak) en yakın tanıktan (barometre,
        ToF) farkı, m. Dünyanın yukarısı ya da tanık yoksa nan (nan karşılaştırmada hep tutar)."""
        if self.up is None:
            return math.nan
        pairs = self._rotations[anchor.segment][-RECENT * 3 :]
        to_world, _ = align_rotations([own for own, _ in pairs], [gimbal for _, gimbal in pairs])
        rise = float(self.up @ to_world @ (pose[:3, 3] - anchor.pose[:3, 3]))
        then, now = anchor.clues, clues
        witnesses = [
            b - a for a, b in ((then.altitude, now.altitude), (then.tof, now.tof)) if a is not None and b is not None
        ]
        return min((abs(rise - w) for w in witnesses), default=math.nan)

    def _estimate(self, anchor: _Link, frame_id: int, image: Image) -> Floats:
        """Yeni karenin yeri, yalnız bu çapayla iki karelik pencereden."""
        result, _ = self._run([(anchor.id, anchor.image), (frame_id, image)])
        estimate: Floats = anchor.pose @ np.linalg.inv(result.poses[0]) @ result.poses[1]
        return estimate

    def _run(self, frames: list[tuple[int, Image]]) -> tuple[Result, float]:
        """Pencerenin ölçeklenmiş sonucu ve son kareye uygulanan çarpan (kasif.scale)."""
        result = self.engine.run(Window([image for _, image in frames], [i for i, _ in frames], self.intrinsics))
        return (result, 1.0) if self.scale is None else self.scale.apply(result)

    def _pitch(self, clues: Clues) -> float | None:
        """Karenin bakışının ufka göre açısı (°, aşağı eksi); dünyanın yukarısı bilinmiyorsa None."""
        if self.up is None:
            return None
        return math.degrees(math.asin(max(-1.0, min(1.0, float(clues.attitude[:, 2] @ self.up)))))

    def _bridge(self, clues: Clues) -> Floats | None:
        """Yeni parçanın ilk karesinin ilk parçanın koordinatındaki pozu. Son yerleştirilen karenin parçası gimbale
        oturtulur (parçadan dünyaya dönme); yer değişimi telemetriden. İlk karede birim matris; telemetri yoksa ya da
        önceki parça bağlı değilse None."""
        last = self._last
        if last is None:
            first: Floats = np.eye(4)
            return first
        join = self._joins.get(last.segment)
        if join is None or clues.moved is None or last.clues.moved is None:
            return None
        pairs = self._rotations[last.segment]
        to_world, _ = align_rotations([own for own, _ in pairs], [gimbal for _, gimbal in pairs])
        pose = np.eye(4)
        pose[:3, :3] = to_world.T @ clues.attitude
        pose[:3, 3] = last.pose[:3, 3] + to_world.T @ (clues.moved - last.clues.moved)
        joined: Floats = join @ pose
        return joined


def clues(keyframe: Keyframe) -> Clues:
    """Kare seçicinin anahtar karesinden zincirin telemetrisi: gimbalin yönü, kaba yer değişimi (KDA), barometre,
    ToF, karenin anı, DJI'ın konum tutması ve gimbalin eğilme hızı."""
    gimbal = keyframe.frame.gimbal
    assert gimbal is not None  # seçici açıları bilinmeyen kareyi almaz
    frame = keyframe.frame
    rotation = camera_rotation(gimbal[1], gimbal[2])
    return Clues(
        rotation,
        keyframe.moved,
        frame.altitude,
        frame.tof,
        frame.t,
        keyframe.steady_since,
        keyframe.held_since,
        keyframe.tilt_dps,
    )


def travel(anchor: _Link, pose: Floats) -> Floats:
    """Yeni karenin çapaya göre yer değişimi, dünyada (KDA): parçanın yönü çapanın gimbaline oturtulur."""
    to_world = anchor.clues.attitude @ anchor.pose[:3, :3].T
    out: Floats = to_world @ (pose[:3, 3] - anchor.pose[:3, 3])
    return out


def too_fast(before: Clues, now: Clues, road: Floats) -> bool:
    """Hız denetimi (karar 0011): Nested'in iki kare arasında bulduğu yatay yol, DJI'ın hızının tümlevinden çok
    uzunsa yanılıyordur. Yalnız DJI'ın konum kaynağı iki kare boyunca güvenilirken (GPS, görüş ya da RTK); yoksa hızın
    tümlevi cetvel olamaz."""
    if before.moved is None or now.moved is None or not now.steady_since <= before.t:
        return False
    dji = float(np.linalg.norm((now.moved - before.moved)[:2]))
    return float(np.linalg.norm(road[:2])) > SPEED_FACTOR * dji + SPEED_MARGIN_M


def drifted(before: Clues, now: Clues, road: Floats) -> bool:
    """Yatay denetim (karar 0011): iki kare boyunca DJI konum tutuyorsa (konum kaynağı güvenilir, sağ çubuk ortada)
    drone 0,4 m'lik çemberin dışına çıkmaz; Nested çıkarırsa yanılıyordur. Kameranın yerinde dönüşte çizdiği küçük
    çember payı eklenir."""
    if not now.held_since <= before.t:
        return False
    return float(np.linalg.norm(road[:2])) > HOLD_M + 2 * CAMERA_ARM_M


def choose(recent: Sequence[tuple[Floats, int]], view: Floats, limit: float = JUMP_DEG) -> list[int]:
    """Sıçrama kuralı. recent: son anahtar karelerin (bakış, parça) çiftleri, eskiden yeniye. Sonuç: çapaların
    recent'teki sıraları, eskiden yeniye. Adaylar yeni kareye limit'ten yakın bakanlar, hepsi en yeni adayın
    parçasından. Birbirine de yakın iki aday varsa en yeni ikili (en yeni adayı içeren önce); yoksa en yeni aday; aday
    yoksa boş (yeni parça)."""
    near = [k for k, (look, _) in enumerate(recent) if _between(look, view) < limit]
    if not near:
        return []
    near = [k for k in near if recent[k][1] == recent[near[-1]][1]]
    for a, b in sorted(combinations(near, 2), key=lambda pair: (pair[1], pair[0]), reverse=True):
        if _between(recent[a][0], recent[b][0]) < limit:
            return [a, b]
    return [near[-1]]


def locate(known: Sequence[Floats], window: Floats) -> tuple[Floats, float, float]:
    """Yeni karenin parçadaki pozu. known: çapaların parçadaki pozları; window: pencerenin pozları (çapalar aynı
    sırayla, sonra yeni kare). Her çapadan bir kestirim: K · W⁻¹ · W_yeni. Sonuç kestirimlerin ortalaması ve iki
    kestirimin yer ve yön farkı (tek çapada nan)."""
    estimates = [k @ np.linalg.inv(w) @ window[-1] for k, w in zip(known, window[:-1], strict=True)]
    if len(estimates) == 1:
        return estimates[0], math.nan, math.nan
    spread_m, spread_deg = difference(estimates[0], estimates[1])
    return average(estimates), spread_m, spread_deg


def average(poses: Sequence[Floats]) -> Floats:
    """Pozların ortalaması: yer aritmetik; yön, dönmelerin toplamına en yakın dönme."""
    pose = np.eye(4)
    pose[:3, :3] = nearest_rotation(np.sum([p[:3, :3] for p in poses], axis=0))
    pose[:3, 3] = np.mean([p[:3, 3] for p in poses], axis=0)
    return pose


def difference(a: Floats, b: Floats) -> tuple[float, float]:
    """İki pozun yer (m) ve yön (°) farkı."""
    return float(np.linalg.norm(a[:3, 3] - b[:3, 3])), angle(a[:3, :3].T @ b[:3, :3])


def agree(a: Floats, b: Floats) -> bool:
    """İki poz (ya da göreli poz) birbirini tutuyor mu (SPREAD_M, SPREAD_DEG)."""
    return not _apart(*difference(a, b))


def turn_error(anchor: _Link, pose: Floats, attitude: Floats) -> float:
    """Yeni karenin çapaya göre dönüşü (zincirde) ile gimbalin aynı dönüşü arasındaki açı, derece."""
    own = anchor.pose[:3, :3].T @ pose[:3, :3]
    gimbal = anchor.clues.attitude.T @ attitude
    return angle(own.T @ gimbal)


def nearest_rotation(matrix: Floats) -> Floats:
    """3 × 3 bir matrise en yakın dönme (SVD)."""
    u, _, vt = np.linalg.svd(matrix)
    rotation: Floats = u @ np.diag([1.0, 1.0, float(np.linalg.det(u @ vt))]) @ vt
    return rotation


def _apart(meters: float, degrees: float) -> bool:
    return meters > SPREAD_M or degrees > SPREAD_DEG  # nan (tek çapa) karşılaştırmada hep yanlış: ayrık sayılmaz


def _between(a: Floats, b: Floats) -> float:
    """İki bakış yönü (birim vektör) arasındaki açı, derece."""
    return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b)))))
