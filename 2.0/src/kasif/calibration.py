"""Kamera kalibrasyonu (docs/bilesenler/KALIBRASYON.md).

Kameranın iç parametreleri (odak uzaklığı, merkez noktası) ve mercek bozulması, basılı bir ChArUco tahtasının farklı
açılardan çekilmiş görüntülerinden bulunur. ChArUco: beyaz karelerinde numaralı işaretler olan bir satranç tahtası;
işaretler her köşenin hangisi olduğunu söyler, tahtanın yalnız bir kısmı görünse de köşeler eşlenir.

Akış: kayıttaki kareler → tahtanın durduğu görünümler (views) → görüntünün her bölgesinden ve her eğimden en iyisi
(select) → kalibrasyon ve ayrılan görünümlerde doğrulama (calibrate). Komut satırı: scripts/kalibre.py."""

from __future__ import annotations

import argparse
import json
import math
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import numpy.typing as npt

from kasif import config, recording
from kasif.measure import decoded

Gray = npt.NDArray[np.uint8]
Floats = npt.NDArray[np.float64]

SQUARES = (6, 9)  # (sütun, satır); satır sayısı tek: OpenCV'nin çift satırlı tahtalardaki desen farkına düşmez
SQUARE_MM = 30.0  # tasarlanan kare kenarı. Kalibrasyon buna bağlı değil: büyük basılmış tahtanın görüntüsünü, aynı
# tahtanın tasarlanan boyda ve daha yakındaki hâli de verir. Ölçülen boy, tahta ölçü aleti olunca gerekir (karar 0008).
MARKER_RATIO = 0.75  # işaret kenarı / kare kenarı
DICTIONARY = cv2.aruco.DICT_5X5_100  # 100 işaretli sözlük; tahtada 27 işaret var
EVERY = 3  # her 3. kareye bakılır (saniyede 10): ardışık kareler neredeyse aynı
MIN_CORNERS = 15  # görünümde en az bu kadar köşe: azı tahtanın duruşunu belirsiz bırakır
STILL_PX = 1.5  # köşeler 100 ms önceki karedekinden en çok bu kadar kaymış olmalı: tahta duruyor (elde tutulsa da)
MAX_VIEWS = 120  # kalibrasyona giren en çok görünüm: fazlası süreyi uzatır, doğruluğu pek artırmaz
PER_GROUP = 5  # bir gruptan (bölge × eğiklik) en çok bu kadar görünüm
SPACING = 30  # aynı kayıtta bir gruptan alınan görünümler en az bu kadar kare (1 s) ayrı: aynı duruşun kopyası olmasın
CELLS = (3, 3)  # seçimde görüntü 3 × 3 bölgeye ayrılır: tahtanın ortası hangi bölgede
TILT = 0.08  # tahtanın bir ucu ötekinden bu oranda daha uzaksa tahta o yöne "eğik" sayılır
COVERAGE_GRID = (8, 5)  # kapsama: görüntü 8 × 5 hücreye bölünür, köşe düşen hücrelerin payı
HOLDOUT_EVERY = 5  # her 5. görünüm doğrulamaya ayrılır: kalibrasyon onları görmez
PLACE_CORNERS = 8  # kameranın tahtaya göre yeri en az bu kadar köşeyle bulunur
FOLDER = config.ROOT / "kalibrasyon"  # kalibrasyon dosyaları; yalnız sayı içerir, depoya girer


@dataclass(frozen=True)
class View:
    """Tahtanın göründüğü ve durduğu bir kare."""

    index: int  # paket numarası
    corners: npt.NDArray[np.float32]  # N × 1 × 2, piksel
    ids: npt.NDArray[np.int32]  # N × 1, köşe numaraları
    recording: str = ""  # kaydın adı: birden çok kayıt birlikte kullanılınca paket numaraları karışmasın


@dataclass(frozen=True)
class Calibration:
    size: tuple[int, int]  # görüntü: genişlik, yükseklik (px)
    matrix: Floats  # 3 × 3: fx, fy (odak uzaklığı, px), cx, cy (merkez noktası, px)
    distortion: Floats  # k1, k2, p1, p2, k3
    deviations: Floats  # standart sapmalar: fx, fy, cx, cy, k1, k2, p1, p2, k3
    rms_px: float  # kalibrasyon görünümlerinde yeniden izdüşüm hatası
    holdout_px: float | None  # ayrılan görünümlerde: kalibrasyonun görmediği köşelerde hata
    views: int  # kalibrasyona giren görünüm
    held: int  # doğrulamaya ayrılan görünüm
    coverage: float  # görüntü hücrelerinin köşe düşen payı, 0–1
    worst_view: tuple[View, float]  # hatası en büyük görünüm ve RMS'i (px)

    @property
    def horizontal_fov_deg(self) -> float:
        """Merkez satırında görüntünün sol ve sağ kenarı arasındaki açı; bozulma hesaba katılır. Bozulmasız formül
        (2·atan(w / 2fx)) bozulma büyükse yanıltır."""
        edges = np.array([[[0.0, self.matrix[1, 2]]], [[float(self.size[0]), self.matrix[1, 2]]]])
        rays = cv2.undistortPoints(edges, self.matrix, self.distortion).reshape(-1, 2)  # z = 1'deki ışınlar
        return math.degrees(math.atan(rays[1, 0]) - math.atan(rays[0, 0]))


def board() -> cv2.aruco.CharucoBoard:
    """Tahtanın tanımı: kareler, işaretler ve tasarlanan ölçü (mm)."""
    dictionary = cv2.aruco.getPredefinedDictionary(DICTIONARY)
    return cv2.aruco.CharucoBoard(SQUARES, SQUARE_MM, SQUARE_MM * MARKER_RATIO, dictionary)


def board_rectangles() -> list[tuple[float, float, float, float]]:
    """Tahtanın siyah yerleri, dikdörtgenler hâlinde: (sol, üst, sağ, alt) mm, tahtanın sol üstünden. Baskı bunlarla
    çizilir (vektör): yazıcı kenarları kendi çözünürlüğünde keskin basar, resim gibi yeniden örneklemez."""
    plan = board()
    dictionary = plan.getDictionary()
    cells = dictionary.markerSize + 2  # işaret: 5 × 5 bit ve çevresinde 1 hücrelik siyah çerçeve
    cell = SQUARE_MM * MARKER_RATIO / cells
    corners = np.asarray(plan.getObjPoints(), np.float64)[:, :, :2].min(axis=1)  # işaretlerin sol üst köşeleri
    marked = {(int(x // SQUARE_MM), int(y // SQUARE_MM)) for x, y in corners}  # işaretli kareler beyazdır
    shapes = [
        (x * SQUARE_MM, y * SQUARE_MM, (x + 1) * SQUARE_MM, (y + 1) * SQUARE_MM)
        for y in range(SQUARES[1])
        for x in range(SQUARES[0])
        if (x, y) not in marked
    ]
    for (left, top), marker in zip(corners, np.asarray(plan.getIds()).ravel(), strict=True):
        black = np.asarray(dictionary.generateImageMarker(int(marker), cells, borderBits=1)) == 0  # hücre başına 1 px
        for row in range(cells):
            # satırdaki art arda siyah hücreler tek dikdörtgen olur. Kenarlar toplanarak değil, hücre numarasından
            # hesaplanır: komşu satırların ortak kenarı birebir aynı sayı çıkar, aralarında kıl payı boşluk kalmaz.
            edges = np.flatnonzero(np.diff(np.concatenate([[0], black[row], [0]])))
            for start, end in edges.reshape(-1, 2):
                upper, lower = float(top + row * cell), float(top + (row + 1) * cell)
                shapes.append((float(left + start * cell), upper, float(left + end * cell), lower))
    return shapes


def board_points(ids: npt.NDArray[np.int32]) -> npt.NDArray[np.float32]:
    """Numaraları verilen köşelerin tahtadaki yeri, N × 3: (x, y, 0) mm; sol üstten, x sağa, y aşağı."""
    return np.asarray(board().getChessboardCorners(), np.float32)[ids[:, 0]]


def detect(gray: Gray, detector: cv2.aruco.CharucoDetector) -> tuple[npt.NDArray[np.float32], npt.NDArray[np.int32]]:
    """Bir karedeki tahta köşeleri (N × 1 × 2) ve numaraları (N × 1); tahta yoksa boş. Biçim sabitlenir: OpenCV
    sürümleri numaraları kimi N × 1, kimi düz dizi olarak verir."""
    corners, ids, _, _ = detector.detectBoard(gray)
    if ids is None:
        return np.empty((0, 1, 2), np.float32), np.empty((0, 1), np.int32)
    return np.asarray(corners, np.float32).reshape(-1, 1, 2), np.asarray(ids, np.int32).reshape(-1, 1)


def views(rec: recording.Recording) -> list[View]:
    """Tahtanın en az 15 köşesiyle göründüğü ve durduğu kareler: ortak köşeler 100 ms önceki karedekinden en çok
    1,5 px kaymış. Kayan tahta bulanık ve eğri çıkar (kamera satırları sırayla okur); kalibrasyonu bozar."""
    packets = rec.packets
    if packets is None:
        return []
    detector = cv2.aruco.CharucoDetector(board())
    found: list[View] = []
    previous: dict[int, npt.NDArray[np.float32]] = {}
    for index, frame in decoded(rec, np.arange(len(packets), dtype=np.int64)):
        if frame is None:
            previous = {}  # çözülemeyen paketten sonraki kare bozuk olabilir; öncekiyle karşılaştırılmaz
            continue
        if index % EVERY:
            continue
        corners, ids = detect(np.asarray(frame.to_ndarray(format="gray"), np.uint8), detector)
        current = {int(i): c for i, c in zip(ids[:, 0], corners[:, 0], strict=True)}
        common = current.keys() & previous.keys()
        if len(common) >= MIN_CORNERS:
            moved = max(float(np.linalg.norm(current[i] - previous[i])) for i in common)
            if moved <= STILL_PX:
                found.append(View(index, corners, ids, rec.path.name))
        previous = current
    return found


def select(candidates: Sequence[View], size: tuple[int, int]) -> list[View]:
    """Çeşitli görünümler. Tahtanın ortası 3 × 3 bölgenin hangisinde ve tahta hangi yöne eğik, ona göre gruplanır;
    her gruptan en çok 5 görünüm alınır: en çok köşeliler, aynı kayıtta birbirinden en az 1 s ayrı. En çok 120 görünüm;
    bölgeler sırayla dolaşılır ki hepsinden gelsin. Mercek bozulması en çok kenarlarda görünür, odak uzaklığını da eğik
    görünümler belirler. Grup başına tek görünüm (ilk sürüm) gerçek çekimlerde 10–16 görünüm bırakıyordu; odak uzaklığı
    ±14–18 px belirsiz kalıyordu (2026-12-02)."""
    groups: dict[tuple[int, int, int, int], list[View]] = {}
    for view in sorted(candidates, key=lambda view: -len(view.ids)):
        x, y = view.corners[:, 0].mean(axis=0)
        cell = (min(int(x / size[0] * CELLS[0]), CELLS[0] - 1), min(int(y / size[1] * CELLS[1]), CELLS[1] - 1))
        members = groups.setdefault((*cell, *tilt(view)), [])
        if len(members) < PER_GROUP and all(_apart(view, other) for other in members):
            members.append(view)
    by_cell: dict[tuple[int, int], list[View]] = {}
    for key, members in groups.items():
        by_cell.setdefault(key[:2], []).extend(members)
    for members in by_cell.values():
        members.sort(key=lambda view: -len(view.ids))
    chosen: list[View] = []
    while len(chosen) < MAX_VIEWS and any(by_cell.values()):
        for cell in sorted(by_cell):
            if by_cell[cell] and len(chosen) < MAX_VIEWS:
                chosen.append(by_cell[cell].pop(0))
    return sorted(chosen, key=lambda view: (view.recording, view.index))


def _apart(view: View, other: View) -> bool:
    return view.recording != other.recording or abs(view.index - other.index) >= SPACING


def tilt(view: View) -> tuple[int, int]:
    """Tahtanın eğiklik yönü (−1, 0, 1) iki ekseninde. Tahta düzleminden görüntüye homografinin son satırı, her tahta
    noktasının kameraya uzaklığıyla orantılıdır; tahtanın bir ucu ötekinden %8'den çok uzaksa o yöne eğik sayılır.
    (1, 0): sağ kenar daha uzakta, (−1, 0): sol; (0, 1): alt kenar, (0, −1): üst (tahtaya karşıdan bakana göre)."""
    homography, _ = cv2.findHomography(board_points(view.ids)[:, :2], view.corners[:, 0])
    if homography is None:
        return 0, 0
    lean = homography[2, :2] / homography[2, 2] * np.array(SQUARES) * SQUARE_MM
    return int(np.sign(lean[0]) * (abs(lean[0]) > TILT)), int(np.sign(lean[1]) * (abs(lean[1]) > TILT))


def calibrate(chosen: Sequence[View], size: tuple[int, int]) -> Calibration:
    """Seçilen görünümlerden kalibrasyon. Her 5. görünüm ayrılır: kalan görünümlerle bulunan parametreler, ayrılanlarda
    tahtanın duruşu bulunup köşeleri yeniden izdüşürülerek denenir. Görmediği görünümlerde de tutuyorsa kalibrasyon
    ezber değildir."""
    pairs = [(board_points(view.ids), view.corners.reshape(-1, 2)) for view in chosen]  # tahtada (mm) ↔ görüntüde (px)
    held = [number for number in range(len(chosen)) if number % HOLDOUT_EVERY == HOLDOUT_EVERY - 1]
    used = [number for number in range(len(chosen)) if number % HOLDOUT_EVERY != HOLDOUT_EVERY - 1]
    # Başlangıç değeri verilmez (sıfırlar yok sayılır): OpenCV odak ve merkezi kendisi kestirip oradan başlar.
    rms, matrix, distortion, _, _, deviations, _, per_view = cv2.calibrateCameraExtended(
        [pairs[number][0] for number in used],
        [pairs[number][1] for number in used],
        size,
        np.zeros((3, 3)),
        np.zeros(5),
    )
    errors = []
    for number in held:
        objects, images = pairs[number]
        ok, rotation, translation = cv2.solvePnP(objects, images, matrix, distortion)
        if ok:
            projected, _ = cv2.projectPoints(objects, rotation, translation, matrix, distortion)
            errors.append(np.square(projected.reshape(-1, 2) - images.reshape(-1, 2)).sum(axis=1))
    worst = int(np.argmax(per_view))
    return Calibration(
        size=size,
        matrix=np.asarray(matrix, np.float64),
        distortion=np.asarray(distortion, np.float64).ravel()[:5],
        deviations=np.asarray(deviations, np.float64).ravel()[:9],
        rms_px=float(rms),
        holdout_px=float(np.sqrt(np.concatenate(errors).mean())) if errors else None,
        views=len(used),
        held=len(held),
        coverage=coverage(chosen, size),
        worst_view=(chosen[used[worst]], float(np.ravel(per_view)[worst])),
    )


def coverage(chosen: Sequence[View], size: tuple[int, int]) -> float:
    """Görüntünün 8 × 5 hücresinden köşe düşenlerin payı."""
    columns, rows = COVERAGE_GRID
    cells = {
        (min(int(x / size[0] * columns), columns - 1), min(int(y / size[1] * rows), rows - 1))
        for view in chosen
        for x, y in view.corners[:, 0]
    }
    return len(cells) / (columns * rows)


@dataclass(frozen=True)
class Place:
    """Kameranın tahtaya göre yeri. Tahtaya karşıdan bakana göre: tahtanın ortasından sağa x, aşağı y; tahtaya dik
    uzaklık (mm). Bakışın tahtanın dikine göre açısı (°) ve köşelerin yeniden izdüşüm hatası (px)."""

    x_mm: float
    y_mm: float
    distance_mm: float
    angle_deg: float
    error_px: float


def place(
    corners: npt.NDArray[np.float32], ids: npt.NDArray[np.int32], matrix: Floats, distortion: Floats
) -> Place | None:
    """Tahtanın duruşundan (solvePnP) kameranın tahtaya göre yeri; köşe PLACE_CORNERS'tan azsa None. Tahtanın ekseninde
    x sağa, y aşağı, z tahtanın içine; kamera tahtanın önünde olduğu için z'si eksi. Yöntem OpenCV'nin olağanı
    (ITERATIVE): düz hedefe özel IPPE tam karşıdan bakışta ~2°'lik eğikliği ~1 cm'lik kaymayla karıştırdı (sentetik
    test, 2026-12-03)."""
    if len(ids) < PLACE_CORNERS:
        return None
    objects = board_points(ids)
    images = corners.reshape(-1, 2)
    ok, rotation, translation = cv2.solvePnP(objects, images, matrix, distortion)
    if not ok:
        return None
    turn, _ = cv2.Rodrigues(rotation)
    camera = (-turn.T @ translation).ravel()
    projected, _ = cv2.projectPoints(objects, rotation, translation, matrix, distortion)
    error = float(np.sqrt(np.square(projected.reshape(-1, 2) - images).sum(axis=1).mean()))
    middle = np.array(SQUARES, np.float64) * SQUARE_MM / 2
    angle = math.degrees(math.acos(min(1.0, abs(float(turn[2, 2])))))  # tahtanın dikiyle bakış yönü arasındaki açı
    return Place(float(camera[0] - middle[0]), float(camera[1] - middle[1]), float(-camera[2]), angle, error)


def drone_name(drone_id: object) -> str:
    """Hello'daki drone adı, dosya adına güvenli; yoksa "drone"."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(drone_id or "drone"))


def file_for(drone: str, size: tuple[int, int]) -> Path:
    """Drone'un bu görüntü boyundaki kalibrasyon dosyası: kalibrasyon/<drone>_<genişlik>x<yükseklik>.json."""
    return FOLDER / f"{drone}_{size[0]}x{size[1]}.json"


def find(drone_id: object, size: tuple[int, int]) -> Path | None:
    """Drone'un (hello'daki adı) bu görüntü boyundaki kalibrasyon dosyası; yoksa None: motor o zaman Nested'in kendi
    kamerasıyla çalışır."""
    path = file_for(drone_name(drone_id), size)
    return path if path.exists() else None


def for_hello(
    hello: dict[str, object] | None, size: tuple[int, int] = (1280, 720)
) -> tuple[Floats | None, Path | None]:
    """Köprünün hello'sundaki drone'un bu boydaki kalibrasyonu: 3 × 3 kamera bilgisi ve dosyası; yoksa (None, None)."""
    found = find((hello or {}).get("drone_id"), size)
    return (None, None) if found is None else (load(found)[0], found)


def load(path: Path) -> tuple[Floats, Floats]:
    """Kalibrasyon dosyası (to_json'un yazdığı): 3 × 3 kamera matrisi ve bozulma (k1, k2, p1, p2, k3)."""
    content = json.loads(path.read_text(encoding="utf-8"))
    matrix = np.array([[content["fx"], 0.0, content["cx"]], [0.0, content["fy"], content["cy"]], [0.0, 0.0, 1.0]])
    return matrix, np.asarray(content["distortion"], np.float64)


def report(result: Calibration, name: str, candidates: int) -> str:
    """Kalibrasyonun Markdown özeti; sayılar Türkçe ondalık virgülüyle."""
    k, s, worst = result.matrix, result.deviations, result.worst_view[0]
    holdout = "—" if result.holdout_px is None else _tr(result.holdout_px, ".2f")
    lines = [
        f"| Kayıt | {name} |",
        "|---|---|",
        f"| Görüntü | {result.size[0]} × {result.size[1]} px |",
        f"| Görünüm | {result.views} kalibrasyon + {result.held} doğrulama ({candidates} uygun kareden seçildi) |",
        f"| Kapsama | %{100 * result.coverage:.0f} |",
        f"| fx / fy | {_tr(k[0, 0], '.1f')} ± {_tr(s[0], '.1f')} / {_tr(k[1, 1], '.1f')} ± {_tr(s[1], '.1f')} px |",
        f"| cx / cy | {_tr(k[0, 2], '.1f')} ± {_tr(s[2], '.1f')} / {_tr(k[1, 2], '.1f')} ± {_tr(s[3], '.1f')} px |",
        f"| Bozulma k1; k2; p1; p2; k3 | {'; '.join(_tr(value, '.4f') for value in result.distortion)} |",
        f"| Yatay görüş açısı | {_tr(result.horizontal_fov_deg, '.1f')}° |",
        f"| Yeniden izdüşüm hatası (RMS) | {_tr(result.rms_px, '.2f')} px |",
        f"| Doğrulama görünümlerinde hata (RMS) | {holdout} px |",
        f"| En kötü görünüm | {worst.recording} paket {worst.index}: {_tr(result.worst_view[1], '.2f')} px |",
    ]
    return "\n".join(lines) + "\n"


def _tr(value: float, spec: str) -> str:
    return format(value, spec).replace(".", ",")


def to_json(result: Calibration, name: str, drone: str) -> str:
    """Kalibrasyon dosyasının içeriği (kalibrasyon/<drone>_<genişlik>x<yükseklik>.json)."""
    k = result.matrix
    content = {
        "drone": drone,
        "recording": name,
        "created": time.strftime("%Y-%m-%d"),
        "size": list(result.size),
        "fx": round(float(k[0, 0]), 3),
        "fy": round(float(k[1, 1]), 3),
        "cx": round(float(k[0, 2]), 3),
        "cy": round(float(k[1, 2]), 3),
        "distortion": [round(float(value), 6) for value in result.distortion],  # k1, k2, p1, p2, k3 (OpenCV sırası)
        "rms_px": round(result.rms_px, 3),
        "holdout_px": None if result.holdout_px is None else round(result.holdout_px, 3),
        "views": result.views,
        "coverage": round(result.coverage, 3),
    }
    return json.dumps(content, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Bir ya da birkaç kalibrasyon kaydından iç parametreleri ve bozulmayı bulur; özeti yazar, --yaz ile dosyaya
    kaydeder. Birden çok kayıt birlikte kullanılabilir: ör. biri yakından (kenarlar ve köşeler), biri uzaktan (eğik)."""
    parser = argparse.ArgumentParser(prog="scripts/kalibre.py", description="Kayıttan kamera kalibrasyonu.")
    parser.add_argument("names", nargs="+", help="kalibrasyon kayıtlarının adları (paths.recordings altında)")
    parser.add_argument("--yaz", action="store_true", help="sonucu kalibrasyon/ klasörüne yazar")
    args = parser.parse_args(argv)
    folder = config.load().recordings
    recs = [recording.load(folder / name) for name in args.names]
    sizes = set()
    for name, rec in zip(args.names, recs, strict=True):
        if rec.packets is None:
            print(f"{name}: kayıtta video yok")
            return 1
        sizes.add((rec.packets.width, rec.packets.height))
    if len(sizes) > 1:
        print(f"kayıtların görüntü boyları farklı: {sorted(sizes)}; bir kalibrasyon bir boy içindir")
        return 1
    size = sizes.pop()
    candidates = [view for rec in recs for view in views(rec)]
    chosen = select(candidates, size)
    if len(chosen) < 2 * HOLDOUT_EVERY:
        seen = f"{len(candidates)} uygun kare, {len(chosen)} görünüm"
        print(f"tahta yeterince görünmedi: {seen} (en az {2 * HOLDOUT_EVERY})")
        return 1
    result = calibrate(chosen, size)
    name = ", ".join(args.names)
    print(report(result, name, len(candidates)))
    if args.yaz:
        hello = next((event for event in recs[0].events if event.get("type") == "hello"), {})
        drone = drone_name(hello.get("drone_id"))
        target = file_for(drone, size)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(to_json(result, name, drone), encoding="utf-8")
        print(f"yazıldı: {target}")
    return 0
