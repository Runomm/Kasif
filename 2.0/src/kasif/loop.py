"""Döngü kapama, Faz 5b (karar 0012; docs/bilesenler/DONGU.md).

Benzetme: odada dolaşırken "burayı daha önce görmüştüm" deyip o anki tahmini düzeltmek. Üç adım:

1. Tanıma: her anahtar karenin parmak izi (Nested'in metrik kolunun son katmanındaki sınıf işareti; kasif.nested)
   eski karelerinkiyle karşılaştırılır. İzlerden bu uçuşun izlerinin ortalaması çıkarılır (bütün izlerin ortak
   bileşeni atılınca benzerlik ayırt edici olur); benzerlik kosinüsle. Aday: gimbale göre bakışı yeni kareninkine
   VIEW_DEG'den yakın karelerden en benzer CANDIDATES tanesi (benzerlik SIMILARITY'yi geçmeli). Aynı parçadaki kare en
   az LOOP_AGE_S önce çekilmiş olmalı; kopan zincirin öbür parçasındaki kare beklemeden aday olur (sahibinin kararı,
   2026-12-14: yakın geçmiş yalnız aynı parçada zincirle bağlı).
2. Doğrulama (Nested'le): yeni kare ve aday 2 karelik bir pencereyle Nested'e gider; göreli poz buradan. Denetimler:
   - derinlik: iki yönlü tutarlılık. Birinin derinliği öbürüne izdüşürülür; derinliği DEPTH_AGREE içinde tutan
     piksellerin payı iki yönde de AGREE_SHARE'den çok olmalı (Map2SLAM'in denetimi);
   - yön: göreli dönüş gimbalinkini LOOP_TURN_DEG içinde tutmalı (pusula zincirin kaymasından bağımsız);
   - dikey: yükselme barometreninkini ya da ToF'unkini LOOP_CLIMB_M içinde tutmalı;
   - kayma sınırı: döngünün istediği düzeltme, aradaki yolun olası kaymasından (DRIFT_M + yolun DRIFT_SHARE'i) büyük
     olamaz.
3. Düzeltme: döngü poz grafiğine kırılabilir yay olarak eklenir ve grafik çözülür (kasif.graph; GNC-TLS yanlış
   döngüyü atar). Alt haritalar sonra kaydırılır (kasif.submaps; çağıran yapar). Ölçümü ICP'yle inceltmek denendi ve
   kaldırıldı: veri setlerinde döngünün ölçüm hatasını 3 kat büyüttü (FAZ5B; sahibinin kararı, 2026-12-13).

Poz grafiği de burada kurulur. Zincirin her şüphesiz karesi bir düğümdür. Çapalardan gelen ölçümler yaydır (birini
çıkar'ın suçladığı çapa sayılmaz); parça köprüsü gevşek bir yaydır, yalnız kayıt motorunda (Settings.bridge): canlı
motorda kopan zincir yamanmaz, yeni parça bir döngüyle bağlanana kadar haritaya girmez (sahibinin kararı,
2026-12-13). Çapalar (Settings): yükseklik (ToF zemini ölçtüyse; tek zemin), yön (pusula) ve eğim (yerçekimi).
Dünyanın koordinatı: ilk anahtar karenin kamerası, yönleri gimbalinki (uçuşta kuzey-doğu-aşağı)."""

from __future__ import annotations

import dataclasses
import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from kasif.chain import Clues, Placement
from kasif.engine import Engine, Floats, Floats32, Image, Result, Window, processed_size, scale_intrinsics
from kasif.evaluation import angle
from kasif.graph import LOOP, PoseGraph, Solution, information
from kasif.scale import TOF_OFFSET_M, Scale

LOOP_AGE_S = 30.0  # aynı parçadaki aday en az bu kadar önce çekilmiş olmalı (karar 0012: yakın geçmiş zincirle bağlı)
VIEW_DEG = 45.0  # aday, yeni kareye gimbale göre bundan yakın bakmalı (sıçrama kuralı: Nested daha genişte çöker)
CANDIDATES = 3  # en benzer kaç aday doğrulanır (PLAN: en iyi 3)
SIMILARITY = 0.4  # ortalaması çıkarılmış izlerin benzerliği bundan küçükse aday değil. Deney (2026-12-10, veri
# setleri): aranan yer ilk 3'te %79, sorgu başına 1,7 doğrulama
DEPTH_AGREE = 0.10  # derinlik tutarlılığı: izdüşen derinlik öbürününkini bu oranda tutmalı (Map2SLAM)
AGREE_SHARE = 0.40  # ... tutan piksellerin payı iki yönde de bundan çok (Map2SLAM)
AGREE_PIXELS = 50  # ... ve en az bu kadar piksel (Map2SLAM)
AGREE_STRIDE = 4  # tutarlılık her bu kadar pikselden birinde ölçülür
LOOP_TURN_DEG = 10.0  # döngünün göreli dönüşü gimbalinkini bu kadar tutmalı (sahibinin kararı, 2026-12-13: 5°'te D
# uçuşunun doğru döngüleri 8,5–9,3°'de eleniyordu; veri setlerinde doğru döngülerin farkı en çok 2,4°)
LOOP_CLIMB_M = 0.3  # ... yükselmesi en yakın tanığınkini (barometre, ToF) bu kadar
DRIFT_M = 0.5  # kayma sınırı: döngünün düzelttiği yer en çok DRIFT_M + aradaki yolun DRIFT_SHARE'i
DRIFT_SHARE = 0.25  # (zincirin kayması veri setlerinde yolun %5–24'ü; VERI_TESTI)
LOOP_GAP = 3  # kabul edilen döngüden sonra bu kadar anahtar kare yeni döngü aranmaz (sınırlı sıklık)
CHAIN_M, CHAIN_SHARE, CHAIN_DEG = 0.02, 0.10, 0.5  # zincir ölçümünün belirsizliği: yer 2 cm + adımın %10'u; yön
LOOP_M, LOOP_SHARE, LOOP_DEG = 0.03, 0.10, 1.0  # döngü ölçümünün belirsizliği
BRIDGE_M, BRIDGE_DEG = 0.3, 3.0  # parça köprüsü (telemetri): gevşek yay
HEIGHT_M = 0.05  # yükseklik çapası (ToF 0,1 m adımlı)
YAW_DEG = 3.0  # yön çapası (pusula; iç mekânda bozulabilir: Huber)
TILT_DEG = 0.5  # eğim çapası (gimbal yerçekimine göre dengeli)


@dataclass(frozen=True)
class Settings:
    """Döngü kapamanın ve çapaların açık ya da kapalı olduğu (ölçümlerde karşılaştırmak için)."""

    search: bool = True  # döngü aranır
    verify: bool = True  # Nested'in doğrulaması denetlenir (kapalı: en benzer aday doğrudan döngü olur)
    robust: bool = True  # GNC-TLS (kapalı: bütün döngüler tam ağırlıkla)
    height: bool = True  # yükseklik çapası (sahibinin kararı, 2026-12-09)
    yaw: bool = False  # yön çapası (sahibinin isteği: döngü kapamayla birlikte denenecek)
    tilt: bool = False  # eğim çapası (öneri)
    bridge: bool = True  # parça köprüsü: kopan zincirin yeni parçası telemetriyle bağlanır (kayıt motoru). Canlı
    # motorda kapalı: yeni parça bir döngüyle bağlanana kadar haritaya girmez (sahibinin kararı, 2026-12-13)
    age_s: float = LOOP_AGE_S
    turn_deg: float = LOOP_TURN_DEG  # yön denetiminin sınırı


@dataclass(frozen=True)
class Event:
    """Bir döngü adayının doğrulaması."""

    new: int  # yeni kare
    old: int  # aday
    similarity: float
    verdict: str  # "kabul", "derinlik", "yön", "dikey", "kayma" ya da "grafik" (GNC attı)
    agreement: float  # derinlik tutarlılığı: iki yönün küçüğü
    turn_deg: float  # göreli dönüşün gimbalinkinden farkı
    climb_m: float  # yükselmenin en yakın tanıktan farkı (tanık yoksa nan)
    correction_m: float  # döngünün istediği yer düzeltmesi (grafiğin o anki tahminine göre; bağsızsa nan)
    seconds: float  # doğrulama penceresinin süresi


@dataclass
class _Node:
    id: int
    time: float
    pose: Floats  # zincirdeki pozu (zincir parçasının koordinatında)
    joined: Floats | None  # ilk parçanın koordinatında (köprüyle)
    clues: Clues
    path: float  # m: ilk kareden beri yol (dünyadaki ilk tahminlerle)
    segment: int  # zincirin parçası: yaş kuralı yalnız aynı parçada
    image: Image | None = None  # Nested'in boyunda; aday olamayan karede None
    fingerprint: Floats32 | None = None


class Loops:
    """Poz grafiğini kurar ve döngüleri kapatır. engine: doğrulama pencereleri için (zincirinki); intrinsics: kameranın
    3 × 3 bilgisi (karelerin kendi boyunda); up: dünyanın yukarısı (gimbalin dünyasında; çapalar ve dikey denetim için);
    scale: zincirin ToF'la ölçeği (doğrulama penceresi de onunla çarpılır; taşımada çarpan iki kareden)."""

    def __init__(
        self,
        engine: Engine,
        intrinsics: Floats | None = None,
        up: Floats | None = None,
        scale: Scale | None = None,
        settings: Settings = Settings(),
    ) -> None:
        self.engine, self.intrinsics, self.scale, self.settings = engine, intrinsics, scale, settings
        self.up = None if up is None else np.asarray(up, np.float64)
        self.graph = PoseGraph(self.up)
        self.events: list[Event] = []
        self.solutions: list[Solution] = []
        self._nodes: dict[int, _Node] = {}
        self._last: int | None = None  # son düğüm
        self._bridged: int | None = None  # köprüsü (joined) olan son düğüm
        self._since = LOOP_GAP  # son kabul edilen döngüden beri anahtar kare
        self._size: tuple[int, int] | None = None  # karelerin kendi boyu (genişlik, yükseklik)

    @property
    def poses(self) -> dict[int, Floats]:
        """İlk kareye bağlı düğümlerin dünyadaki pozu (kameradan dünyaya)."""
        connected = self.graph.connected()
        return {node: pose for node, pose in self.graph.poses.items() if node in connected}

    def add(
        self, placement: Placement, image: Image, clues: Clues, seconds: float, weak: bool = False, bridge: bool = False
    ) -> bool:
        """Zincirin yerleştirdiği kareyi grafiğe ekler ve döngü arar. seconds: karenin zamanı (s); weak ve bridge
        (zayıf ve köprü karesi) aday olmaz. Grafik çözüldüyse (pozlar değişti) True: alt haritalar kaydırılmalı."""
        if placement.verdict in ("şüpheli", "atlandı"):
            return False
        self._size = self._size or (image.shape[1], image.shape[0])
        world = self._attach(placement, clues)
        previous = None if self._last is None else self._nodes[self._last]
        path = 0.0 if previous is None else previous.path + _distance(self.graph.poses[previous.id], world)
        node = _Node(placement.id, seconds, placement.pose, placement.joined, clues, path, placement.segment)
        if not (weak or bridge):
            node.image = _shrink(image)
        self._nodes[placement.id] = node
        self._last = placement.id
        if placement.joined is not None:
            self._bridged = placement.id
        self._anchor(placement, clues)
        self._collect(placement.result)
        self._since += 1
        if not self.settings.search or node.image is None or node.fingerprint is None or self._since < LOOP_GAP:
            return False
        return self._close(node)

    def _attach(self, placement: Placement, clues: Clues) -> Floats:
        """Düğümü grafiğe ekler, zincir ve köprü yaylarını kurar. Sonuç: dünyadaki ilk tahmini."""
        used = [a for a in placement.anchors if a != placement.blamed and a in self._nodes]
        bridge = None  # parça köprüsünün ölçümü: köprülü son düğüme göre (telemetri)
        if self.settings.bridge and not used and placement.joined is not None and self._bridged is not None:
            last = self._nodes[self._bridged].joined
            assert last is not None
            bridge = np.linalg.inv(last) @ placement.joined
        if self.graph.first is None:
            world = np.eye(4)
            world[:3, :3] = clues.attitude  # dünya: ilk kamera, yönleri gimbalin
        elif used:
            newest = self._nodes[used[-1]]
            world = self.graph.poses[newest.id] @ np.linalg.inv(newest.pose) @ placement.pose
        elif bridge is not None and self._bridged is not None:
            world = self.graph.poses[self._bridged] @ bridge
        else:
            world = placement.pose.copy()  # köprüsüz yeni parça: ilk kareye bağlı değil (döngü bağlayabilir)
        self.graph.add(placement.id, world)
        for a in used:  # iki çapanın ölçümü aynı pencereden: bağımsız değil, bilgi ikisine bölünür
            measured = np.linalg.inv(self._nodes[a].pose) @ placement.pose
            share = _information(measured, CHAIN_M, CHAIN_SHARE, CHAIN_DEG) / len(used)
            self.graph.link(a, placement.id, measured, share)
        if bridge is not None and self._bridged is not None:
            self.graph.link(self._bridged, placement.id, bridge, information(BRIDGE_M, BRIDGE_DEG), "köprü")
        return world

    def _anchor(self, placement: Placement, clues: Clues) -> None:
        settings = self.settings
        if self.up is None:
            return
        if settings.height and placement.floor and clues.tof is not None:
            self.graph.anchor_height(placement.id, clues.tof + TOF_OFFSET_M, HEIGHT_M)
        if settings.yaw or settings.tilt:
            yaw = math.radians(YAW_DEG) if settings.yaw else None
            tilt = math.radians(TILT_DEG) if settings.tilt else None
            self.graph.anchor_attitude(placement.id, clues.attitude, yaw, tilt)

    def _collect(self, result: Result | None) -> None:
        """Pencerenin karelerinden bilinmeyen parmak izlerini alır (parçanın ilk karesininki sonra gelir)."""
        if result is None:
            return
        for k, frame in enumerate(result.ids):
            node = self._nodes.get(frame)
            if node is not None and node.fingerprint is None and result.fingerprints is not None:
                node.fingerprint = result.fingerprints[k]

    def _close(self, node: _Node) -> bool:
        """Aday arar ve doğrular; döngü bulunursa grafiği çözer."""
        for old, similarity in self._candidates(node):
            event, measured = self._verify(old, node, similarity)
            if event.verdict != "kabul":
                self.events.append(event)
                continue
            uncertainty = _information(measured, LOOP_M, LOOP_SHARE, LOOP_DEG)
            edge = self.graph.link(old.id, node.id, measured, uncertainty, LOOP)
            solution = self.graph.optimize(robust=self.settings.robust)
            self.solutions.append(solution)
            if edge in solution.rejected:
                event = _with(event, "grafik")
            self.events.append(event)
            self._since = 0
            return True
        return False

    def _candidates(self, node: _Node) -> list[tuple[_Node, float]]:
        """Aday kareler, benzerlikten büyüğe: bakışı yakın, benzerliği eşiği geçen en çok CANDIDATES; aynı parçadakiler
        yeterince eski."""
        assert node.fingerprint is not None
        prints = [n for n in self._nodes.values() if n.fingerprint is not None]
        mean = np.mean([n.fingerprint for n in prints], axis=0)
        view = node.clues.attitude[:, 2]
        old = [
            n
            for n in prints
            if n.image is not None
            and (n.segment != node.segment or n.time <= node.time - self.settings.age_s)
            and math.degrees(math.acos(float(np.clip(n.clues.attitude[:, 2] @ view, -1.0, 1.0)))) < VIEW_DEG
        ]
        if not old:
            return []
        query = _unit(node.fingerprint - mean)
        similarity = np.array([_unit(n.fingerprint - mean) @ query for n in old if n.fingerprint is not None])
        order = np.argsort(-similarity)[:CANDIDATES]
        return [(old[k], float(similarity[k])) for k in order if similarity[k] >= SIMILARITY]

    def _verify(self, old: _Node, new: _Node, similarity: float) -> tuple[Event, Floats]:
        """Adayı Nested'le doğrular. Sonuç: olay ve ölçülen göreli poz (yeninin eskiye göre pozu)."""
        assert old.image is not None
        assert new.image is not None
        start = time.perf_counter()
        intrinsics = None
        if self.intrinsics is not None and self._size is not None:
            shrunk = (old.image.shape[1], old.image.shape[0])
            intrinsics = scale_intrinsics(self.intrinsics, self._size, shrunk)
        result = self.engine.run(Window([old.image, new.image], [old.id, new.id], intrinsics))
        if self.scale is not None:
            result, _ = self.scale.apply(result)
        measured = np.linalg.inv(result.poses[0]) @ result.poses[1]
        agreement = agreement_share(result)
        turn = angle(measured[:3, :3].T @ (old.clues.attitude.T @ new.clues.attitude))
        climb = self._climb(old, new, measured)
        correction = math.nan
        connected = self.graph.connected()
        if old.id in connected and new.id in connected:
            predicted = np.linalg.inv(self.graph.poses[old.id]) @ self.graph.poses[new.id]
            correction = float(np.linalg.norm(predicted[:3, 3] - measured[:3, 3]))
        verdict = "kabul"
        if self.settings.verify:
            checks = (
                ("derinlik", agreement < AGREE_SHARE),
                ("yön", turn > self.settings.turn_deg),
                ("dikey", climb > LOOP_CLIMB_M),
                ("kayma", correction > DRIFT_M + DRIFT_SHARE * abs(new.path - old.path)),
            )
            verdict = next((name for name, failed in checks if failed), "kabul")
        seconds = time.perf_counter() - start
        return Event(new.id, old.id, similarity, verdict, agreement, turn, climb, correction, seconds), measured

    def _climb(self, old: _Node, new: _Node, measured: Floats) -> float:
        """Döngünün yükselmesinin (dünyada, adayın grafikteki yönüyle) en yakın tanıktan farkı, m; tanık yoksa nan."""
        if self.up is None:
            return math.nan
        rise = float(self.up @ self.graph.poses[old.id][:3, :3] @ measured[:3, 3])
        then, now = old.clues, new.clues
        witnesses = [
            b - a for a, b in ((then.altitude, now.altitude), (then.tof, now.tof)) if a is not None and b is not None
        ]
        return min((abs(rise - w) for w in witnesses), default=math.nan)


def agreement_share(result: Result, tolerance: float = DEPTH_AGREE, stride: int = AGREE_STRIDE) -> float:
    """İki karelik pencerede iki yönlü derinlik tutarlılığı: her karenin derinliği öbürüne izdüşürülür; izdüşen
    derinliği öbürünün o pikseldeki derinliğini tolerance oranında tutan piksellerin, karenin geçerli bütün
    piksellerine payı. Sonuç iki yönün küçüğü; tutan piksel AGREE_PIXELS'ten azsa 0."""
    shares = []
    for a, b in ((0, 1), (1, 0)):
        depth = result.depth[a][::stride, ::stride].astype(np.float64)
        v, u = np.mgrid[0 : result.depth[a].shape[0] : stride, 0 : result.depth[a].shape[1] : stride]
        valid = np.isfinite(depth) & (depth > 0)
        k = result.intrinsics[a]
        rays = np.stack([(u[valid] - k[0, 2]) / k[0, 0], (v[valid] - k[1, 2]) / k[1, 1], np.ones(int(valid.sum()))])
        points = rays * depth[valid]
        to_b = np.linalg.inv(result.poses[b]) @ result.poses[a]
        moved = to_b[:3, :3] @ points + to_b[:3, 3:4]
        kb = result.intrinsics[b]
        z = moved[2]
        ahead = z > 1e-6
        x = np.round(moved[0, ahead] / z[ahead] * kb[0, 0] + kb[0, 2]).astype(np.int64)
        y = np.round(moved[1, ahead] / z[ahead] * kb[1, 1] + kb[1, 2]).astype(np.int64)
        height, width = result.depth[b].shape
        inside = (x >= 0) & (x < width) & (y >= 0) & (y < height)
        seen = result.depth[b][y[inside], x[inside]].astype(np.float64)
        good = np.isfinite(seen) & (seen > 0) & (np.abs(z[ahead][inside] - seen) <= tolerance * seen)
        count = int(good.sum())
        shares.append(count / max(int(valid.sum()), 1) if count >= AGREE_PIXELS else 0.0)
    return min(shares)


def _information(measured: Floats, meters: float, share: float, degrees: float) -> Floats:
    """Göreli ölçümün bilgi matrisi: yerdeki belirsizlik adımın boyuyla büyür (Nested'in ölçeği pencere pencere
    oynuyor)."""
    return information(meters + share * float(np.linalg.norm(measured[:3, 3])), degrees)


def _shrink(image: Image) -> Image:
    """Kare Nested'in işlediği boya küçültülür (doğrulama penceresi için saklanır; bellek az)."""
    size = processed_size(image.shape[1], image.shape[0])
    out: Image = cv2.resize(image, size, interpolation=cv2.INTER_AREA).astype(np.uint8)
    return out


def _unit(vector: Floats32 | Floats) -> Floats:
    out: Floats = np.asarray(vector, np.float64) / max(float(np.linalg.norm(vector)), 1e-12)
    return out


def _distance(a: Floats, b: Floats) -> float:
    return float(np.linalg.norm(a[:3, 3] - b[:3, 3]))


def _with(event: Event, verdict: str) -> Event:
    return dataclasses.replace(event, verdict=verdict)
