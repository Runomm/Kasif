"""Ölçüm aracı: kayıtlardan bağlantı ve zamanlama ölçüleri (docs/bilesenler/OLCUM.md).

Her ölçü tek bir kayıt üzerinde çalışır; scripts/olc.py bütün kayıtları ölçüp Markdown bir rapor yazar.
- saat: gidiş-dönüş süresi; iki saatin farkının zamanla kayması;
- köprüden PC'ye gecikme;
- aralıklar: kare ve telemetri aralıklarının dağılımı (titreşim), I-kare sıklığı, uzun aralıklar;
- kayıp: kayıp kare korumasının bulduğu kayıplar; köprünün sıra numarasındaki boşluklar;
- çözme: her paket tek kare mi, ne kadar sürüyor;
- video ile telemetri arasındaki zaman farkı: gimbal taramalarından ve gövde dönüşlerinden."""

from __future__ import annotations

import argparse
import math
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import av
import numpy as np
import numpy.typing as npt

from kasif import config, h264, lag, protocol, recording
from kasif.decoder import DecodeError, Decoder
from kasif.guard import Guard, Loss

Floats = npt.NDArray[np.float64]

CLOCK_WINDOW_MS = 10_000.0  # saat farkı bu pencerelerde, gidiş-dönüşü en kısa örnekten (canlı kaynaktaki gibi)
MIN_DRIFT_SPAN_MS = 60_000.0  # saatlerin kayması en az bir dakikalık kayıtta hesaplanır
LONG_INTERVAL_MS = 100.0  # bundan uzun kare aralığı "uzun aralık" sayılır (normali 33 ms)


@dataclass(frozen=True)
class Spread:
    """Bir dağılımın özeti."""

    count: int
    median: float
    p5: float
    p95: float
    max: float


def spread(values: Floats) -> Spread | None:
    if len(values) == 0:
        return None
    p5, median, p95 = np.percentile(values, [5, 50, 95])
    return Spread(len(values), float(median), float(p5), float(p95), float(values.max()))


# ---- saat --------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClockReport:
    rtt_ms: Spread | None  # gidiş-dönüş süresi
    drift_ppm: float | None  # köprü saatinin PC saatine göre kayması, milyonda bir; artı: köprünün saati hızlı


def clock_offsets(clock: recording.Clock) -> tuple[Floats, Floats]:
    """Süzülmüş saat farkı: her 10 s'lik pencerede gidiş-dönüşü en kısa örnek; o örneğin anı ve farkı. Yolda en az
    beklemiş örnek en doğrusudur."""
    if len(clock.t_pc) == 0:
        return np.empty(0), np.empty(0)
    window = (clock.t_pc - clock.t_pc[0]) // CLOCK_WINDOW_MS
    groups = np.split(np.arange(len(window)), np.flatnonzero(np.diff(window)) + 1)
    picks = np.array([group[np.argmin(clock.rtt_ms[group])] for group in groups])
    return clock.t_pc[picks], clock.offset_ms[picks]


def measure_clock(clock: recording.Clock) -> ClockReport:
    times, offsets = clock_offsets(clock)
    drift = None
    if len(times) >= 3 and times[-1] - times[0] >= MIN_DRIFT_SPAN_MS:
        drift = float(np.polyfit(times - times[0], offsets, 1)[0]) * 1e6  # ms/ms → milyonda bir
    return ClockReport(spread(clock.rtt_ms), drift)


def measure_latency(rec: recording.Recording) -> Spread | None:
    """Köprüden PC'ye gecikme, ms: karenin PC'ye vardığı an − köprüye vardığı an. Köprünün damgası, o anın çevresindeki
    süzülmüş saat farkıyla PC saatine çevrilir."""
    times, offsets = clock_offsets(rec.clock)
    if rec.packets is None or len(times) == 0:
        return None
    offset = np.interp(rec.packets.t_pc, times, offsets)
    return spread(rec.packets.t_pc - (rec.packets.t_bridge - offset))


# ---- aralıklar ve kayıp ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TimingReport:
    frame_ms: Spread | None  # ardışık karelerin köprü zamanı farkı
    telemetry_ms: Spread | None  # ardışık telemetrilerin farkı
    keyframe_every: float | None  # kaç pakette bir I-kare (medyan)
    long_intervals: int  # 100 ms'den uzun kare aralığı sayısı
    longest_ms: float | None


def measure_timing(rec: recording.Recording) -> TimingReport:
    stamps = np.array([sample.t for sample in rec.telemetry], dtype=float)
    telemetry = spread(np.diff(stamps)) if len(stamps) > 1 else None
    packets = rec.packets
    if packets is None or len(packets) < 2:
        return TimingReport(None, telemetry, None, 0, None)
    intervals = np.diff(packets.t_bridge)
    keys = np.flatnonzero(packets.keyframe)
    every = float(np.median(np.diff(keys))) if len(keys) > 1 else None
    longest = float(intervals.max())
    return TimingReport(spread(intervals), telemetry, every, int((intervals > LONG_INTERVAL_MS).sum()), longest)


@dataclass(frozen=True)
class LossReport:
    losses: list[Loss]  # kayıp kare korumasının bulduğu kayıplar
    unusable: int  # kullanılamayan kare
    bridge_dropped: int | None  # köprünün sıra numarasındaki boşluklar; 1.0 kayıtlarında numara yok


def measure_losses(rec: recording.Recording) -> LossReport | None:
    """Kayıp kare korumasını paketlerin fişleri üzerinde çalıştırır (çözmeden) ve köprünün sıra numarasına bakar."""
    if rec.packets is None or rec.codec != "h264":
        return None
    parser, guard = h264.Parser(), Guard()
    for index, payload in rec.payloads():
        t = float(rec.packets.t_bridge[index])
        try:
            picture = parser.picture(payload)
        except h264.ParseError as error:
            guard.fail(t, f"paket {index}: {error}")
        else:
            guard.check(t, picture)
    return LossReport(guard.losses, guard.dropped, bridge_gaps(rec))


def bridge_gaps(rec: recording.Recording) -> int | None:
    """Köprünün attığı kare sayısı: sıra numarasındaki boşluklar. Her bağlantının ilk karesi yeni bir başlangıçtır:
    araya hello giren boşluk sayılmaz."""
    packets = rec.packets
    if packets is None or packets.seq is None or len(packets) < 2:
        return None
    hellos = np.sort([float(e["t_pc"]) for e in rec.events if e["type"] == "hello" and _is_number(e.get("t_pc"))])
    gaps = (np.diff(packets.seq) - 1) % protocol.SEQ_MODULO
    new_connection = np.searchsorted(hellos, packets.t_pc[1:]) > np.searchsorted(hellos, packets.t_pc[:-1])
    return int(gaps[~new_connection].sum())


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


# ---- çözme -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class DecodeReport:
    packets: int
    single: int  # hemen tam bir kare veren paket
    errors: int  # çözülemeyen paket
    ms: Spread | None  # paket başına çözme süresi


def measure_decoding(rec: recording.Recording) -> DecodeReport | None:
    if rec.packets is None or rec.codec is None:
        return None
    decoder = Decoder(rec.codec)
    single = errors = 0
    took = []
    for index, payload in rec.payloads():
        started = time.perf_counter()
        try:
            frames = decoder.decode(index, payload)
        except DecodeError:
            errors += 1
            continue
        took.append((time.perf_counter() - started) * 1000.0)
        single += [frame.pts for frame in frames] == [index]
    return DecodeReport(len(rec.packets), single, errors, spread(np.array(took)))


# ---- video ile telemetri arasındaki fark -------------------------------------------------------------------------


@dataclass(frozen=True)
class LagReport:
    windows: list[lag.LagWindow]
    lag_ms: float | None  # kabul edilen pencerelerin medyanı
    q1_ms: float | None
    q3_ms: float | None
    focal_px: float | None  # gimbal taramalarının ölçeğinden odak uzaklığı, tam genişlikte; yalnız denetim için

    @property
    def accepted(self) -> list[lag.LagWindow]:
        return [window for window in self.windows if window.accepted]


def gimbal_series(rec: recording.Recording) -> tuple[Floats, dict[str, Floats], npt.NDArray[np.bool_]]:
    """Telemetrideki gimbal açıları: zaman (ms), eksene göre açı (derece; spin: lag.spin_angle) ve drone havada mı.
    Yaw sarılmadan açılır (179 → 181, −179 değil). Aynı ya da geri giden damgalı örnekler atlanır; türev onlarla
    bozulurdu."""
    samples = [sample for sample in rec.telemetry if sample.gimbal is not None]
    moments, arrived = [], None  # açının yeri: kaynaktakiyle aynı kural (protocol.placed, K1)
    for sample in samples:
        moments.append(protocol.placed(sample.gimbal_t, sample.t, arrived))
        arrived = sample.gimbal_t
    t = np.array(moments, dtype=float)
    keep = t > np.concatenate([[-math.inf], np.maximum.accumulate(t)[:-1]]) if len(t) else np.zeros(0, dtype=bool)
    gimbal = np.array([sample.gimbal for sample in samples], dtype=float).reshape(-1, 3)[keep]
    pitch, yaw = gimbal[:, 1], np.degrees(np.unwrap(np.radians(gimbal[:, 2])))
    flying = np.array([sample.flying is True for sample in samples], dtype=bool)[keep]
    return t[keep], {"pitch": pitch, "yaw": yaw, "spin": lag.spin_angle(pitch, yaw)}, flying


def decoded(rec: recording.Recording, inside: npt.NDArray[np.int64]) -> Iterator[tuple[int, av.VideoFrame | None]]:
    """inside'daki paketlerin kareleri, sırayla. Çözme, ilk paketten önceki I-kareden başlar. Çözülemeyen paket için
    görüntü None: ondan sonraki kare bir öncekiyle karşılaştırılmamalı."""
    packets = rec.packets
    if packets is None or rec.codec is None or len(inside) == 0:
        return
    keys = np.flatnonzero(packets.keyframe[: inside[0] + 1])
    if len(keys) == 0:
        return
    decoder = Decoder(rec.codec)
    for index, payload in rec.payloads(int(keys[-1]), int(inside[-1]) + 1):
        try:
            frames = decoder.decode(index, payload)
        except DecodeError:
            yield index, None
            continue
        if index >= inside[0] and len(frames) == 1:
            yield index, frames[0]


def frame_motions(rec: recording.Recording, start_ms: float, stop_ms: float) -> Floats:
    """Penceredeki ardışık kare çiftlerinde görüntünün hareketi: satırlar (önceki karenin anı, karenin anı, dx, dy,
    dönme); dx ve dy küçültülmüş görüntüde piksel, dönme derece (lag.frame_motion)."""
    packets = rec.packets
    if packets is None:
        return np.empty((0, 5))
    inside = np.flatnonzero((packets.t_bridge >= start_ms) & (packets.t_bridge <= stop_ms))
    rows: list[lag.Motion] = []
    previous: tuple[float, lag.Gray] | None = None
    for index, frame in decoded(rec, inside):
        if frame is None:
            previous = None
            continue
        small, t = lag.small_gray(frame), float(packets.t_bridge[index])
        if previous is not None and (motion := lag.frame_motion(previous[1], small)) is not None:
            rows.append((previous[0], t, *motion))
        previous = (t, small)
    return np.array(rows, dtype=float).reshape(-1, 5)


def measure_lag(rec: recording.Recording, ground: bool = False) -> LagReport | None:
    """Video ile telemetri arasındaki fark, kaydın bütün taramalarından ve dönüşlerinden (kasif.lag). Kaynağın uçarken
    yaptığı hesabın aynısı; yalnız pencerelerin kareleri dosyadan çözülür. ground: yerdeki pencereler de sayılır (masa
    testi: drone masada kımıldamadan durur, yalnız gimbal oynar)."""
    if rec.packets is None or rec.codec is None:
        return None
    t, angles, flying = gimbal_series(rec)
    windows: list[lag.LagWindow] = []
    scale_top = scale_bottom = 0.0  # gimbal taramalarında piksel / derece ölçeği için toplamlar
    for axis, start, stop in lag.motion_windows(t, angles):
        if not ground and not lag.in_flight(t, flying, start, stop):  # kaynaktaki gibi: yerdeyken ölçülmez
            continue
        rows = frame_motions(rec, start, stop)
        window = lag.measure_window(rows, axis, start, t, angles)
        if window is None:
            continue
        windows.append(window)
        if axis == "pitch" and window.accepted:
            change = lag.angle_change(rows, window.lag_ms, t, angles[axis])
            use = (np.abs(change) < lag.MAX_STEP_DEG) & np.isfinite(rows[:, 3])
            scale_top += float(np.sum(rows[use, 3] * change[use]))
            scale_bottom += float(np.sum(change[use] ** 2))
    lags = [window.lag_ms for window in windows if window.accepted]
    if not lags:
        return LagReport(windows, None, None, None, None)
    q1, median, q3 = (float(value) for value in np.percentile(lags, [25, 50, 75]))
    focal = None
    if scale_bottom > 0:  # ölçek küçük görüntüde piksel/derece; tam genişliğe ve radyana çevrilir
        focal = abs(scale_top / scale_bottom) * (rec.packets.width / lag.SMALL[0]) * (180.0 / math.pi)
    return LagReport(windows, median, q1, q3, focal)


# ---- masa testi --------------------------------------------------------------------------------------------------

SCREEN_MAX_MS = 750.0  # değişim karede bu kadar içinde görülmeli: iki değişim arası en az 800 ms (kasif.screen)
SCREEN_CONTRAST = 20.0  # karanlık ile aydınlık karenin parlaklığı en az bu kadar ayrı olmalı (0–255): ekran karede mi


@dataclass(frozen=True)
class ScreenReport:
    changes: int  # ekrandaki değişim
    seen: int  # karede görülen değişim
    to_bridge_ms: Spread | None  # kameradan köprüye: değişimi gösteren ilk karenin köprüye vardığı an − değişim anı
    to_pc_ms: Spread | None  # kameradan PC'ye: o karenin PC'ye vardığı an − değişim anı


def measure_screen(rec: recording.Recording) -> ScreenReport | None:
    """Masa testi: kamera ekrana bakarken ekran siyah ile beyaz arasında değişir (kasif.screen). Her değişimden sonra
    yeni rengi gösteren ilk kare bulunur; değişimden o karenin varışına kadar geçen süre gecikmedir. Değişim bir
    karenin çekimi sırasında olursa ancak sonraki kare onu gösterir: ölçü gerçek gecikmeden 0–33 ms uzun; ekranın kendi
    gecikmesi de eklidir. Saat örneği yoksa köprüye varış PC saatine çevrilemez; yalnız PC'ye varış ölçülür."""
    screen, packets = rec.screen, rec.packets
    if screen is None or packets is None or len(screen.t_pc) == 0:
        return None
    nearby = (packets.t_pc >= screen.t_pc[0] - 1000.0) & (packets.t_pc <= screen.t_pc[-1] + SCREEN_MAX_MS)
    indices: list[int] = []
    levels: list[float] = []  # karenin ortalama parlaklığı
    for index, frame in decoded(rec, np.flatnonzero(nearby)):
        if frame is not None:
            indices.append(index)
            levels.append(float(lag.small_gray(frame).mean()))
    level = np.array(levels, dtype=float)
    dark, light = np.percentile(level, [10, 90]) if len(level) else (0.0, 0.0)
    if light - dark < SCREEN_CONTRAST:  # ekran karede değil ya da kamera başka yere bakıyor
        return ScreenReport(len(screen.t_pc), 0, None, None)
    lit = level > (dark + light) / 2
    arrived = packets.t_pc[indices]
    times, offsets = clock_offsets(rec.clock)
    at_bridge = packets.t_bridge[indices] - np.interp(arrived, times, offsets) if len(times) else None  # PC saatiyle
    to_bridge: list[float] = []
    to_pc: list[float] = []
    for t, bright in zip(screen.t_pc, screen.bright, strict=True):
        after = np.flatnonzero((arrived > t) & (arrived <= t + SCREEN_MAX_MS) & (lit == bright))
        if len(after) == 0:
            continue
        to_pc.append(float(arrived[after[0]] - t))
        if at_bridge is not None:
            to_bridge.append(float(at_bridge[after[0]] - t))
    return ScreenReport(len(screen.t_pc), len(to_pc), spread(np.array(to_bridge)), spread(np.array(to_pc)))


# ---- bütün ölçüler -----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Report:
    name: str
    seconds: float  # telemetriye göre süre
    packets: int
    clock: ClockReport
    latency_ms: Spread | None
    timing: TimingReport
    losses: LossReport | None
    decoding: DecodeReport | None
    lag: LagReport | None
    screen: ScreenReport | None = None  # yalnız masa testi kayıtlarında


def measure(rec: recording.Recording, decode: bool = True) -> Report:
    """Bir kaydın bütün ölçüleri. decode=False: çözme ölçüsü atlanır (bütün kareleri çözmek en uzun süren iş)."""
    stamps = [sample.t for sample in rec.telemetry]
    seconds = (max(stamps) - min(stamps)) / 1000.0 if stamps else 0.0
    return Report(
        name=rec.path.name,
        seconds=seconds,
        packets=0 if rec.packets is None else len(rec.packets),
        clock=measure_clock(rec.clock),
        latency_ms=measure_latency(rec),
        timing=measure_timing(rec),
        losses=measure_losses(rec),
        decoding=measure_decoding(rec) if decode else None,
        lag=measure_lag(rec, ground=rec.screen is not None),  # masa testinde drone yerde, gimbal oynar
        screen=measure_screen(rec),
    )


def markdown(reports: Sequence[Report]) -> str:
    """Raporu Markdown tablolarına çevirir. Ölçülemeyen değer "—"."""
    lines = ["## Bağlantı ve saat", ""]
    lines += [
        "| Kayıt | Süre (s) | Kare | Köprü → PC gecikme, ms: medyan / p95 / en kötü | Gidiş-dönüş medyanı, ms | "
        "Saat kayması, milyonda |",
        "|---|---|---|---|---|---|",
    ]
    for r in reports:
        latency = _triple(r.latency_ms)
        rtt = _number(r.clock.rtt_ms.median if r.clock.rtt_ms else None)
        lines.append(
            f"| {r.name} | {r.seconds:.0f} | {r.packets} | {latency} | {rtt} | {_number(r.clock.drift_ppm, '+.0f')} |"
        )
    lines += ["", "## Aralıklar ve kayıp", ""]
    lines += [
        "| Kayıt | Kare aralığı, ms: medyan (p5–p95) | Telemetri aralığı, ms: medyan (p5–p95) | I-kare, paket | "
        "100 ms'den uzun aralık (en uzunu, ms) | Kullanılamayan kare (kayıp) | Köprünün attığı |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in reports:
        t = r.timing
        long = f"{t.long_intervals} ({_number(t.longest_ms)})" if t.longest_ms is not None else "—"
        losses = f"{r.losses.unusable} ({len(r.losses.losses)})" if r.losses else "—"
        dropped = _number(r.losses.bridge_dropped if r.losses else None)
        lines.append(
            f"| {r.name} | {_range(t.frame_ms)} | {_range(t.telemetry_ms)} | {_number(t.keyframe_every)} | {long} | "
            f"{losses} | {dropped} |"
        )
    lines += ["", "## Çözme ve video–telemetri farkı", ""]
    lines += [
        "| Kayıt | Tek kare veren paket | Çözme, ms: medyan / p95 | Fark, ms: medyan (çeyrekler) | "
        "Kabul edilen pencere (gimbal + önüne bakarken dönüş + aşağı bakarken dönüş) | Odak, piksel |",
        "|---|---|---|---|---|---|",
    ]
    for r in reports:
        d = r.decoding
        single = f"{d.single}/{d.packets} ({d.errors} hata)" if d else "—"
        took = f"{d.ms.median:.1f} / {d.ms.p95:.1f}".replace(".", ",") if d and d.ms else "—"  # Türkçe ondalık
        difference, windows, focal = "—", "—", "—"
        if r.lag is not None:
            accepted = r.lag.accepted
            kinds = " + ".join(str(sum(window.axis == axis for window in accepted)) for axis in lag.COLUMNS)
            windows = f"{len(accepted)}/{len(r.lag.windows)} ({kinds})"
            if r.lag.lag_ms is not None:
                difference = f"{r.lag.lag_ms:.0f} ({r.lag.q1_ms:.0f}–{r.lag.q3_ms:.0f})"
            focal = _number(r.lag.focal_px)
        lines.append(f"| {r.name} | {single} | {took} | {difference} | {windows} | {focal} |")
    desks = [(r, r.screen) for r in reports if r.screen is not None]
    if desks:
        lines += ["", "## Masa testi", ""]
        lines += [
            "| Kayıt | Değişim (karede görülen) | Kameradan köprüye, ms: p5 / medyan / p95 | Kameradan PC'ye, ms: "
            "p5 / medyan / p95 | Fark, ms | Telemetrinin gecikmesi, ms (üst sınır: p5 − fark) |",
            "|---|---|---|---|---|---|",
        ]
    for r, s in desks:
        lag_ms = r.lag.lag_ms if r.lag else None
        telemetry = s.to_bridge_ms.p5 - lag_ms if s.to_bridge_ms and lag_ms is not None else None
        lines.append(
            f"| {r.name} | {s.changes} ({s.seen}) | {_spread(s.to_bridge_ms)} | {_spread(s.to_pc_ms)} | "
            f"{_number(lag_ms)} | {_number(telemetry)} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """paths.recordings altındaki kayıtları (ya da adı verilenleri) ölçer; Markdown raporu ekrana yazar."""
    parser = argparse.ArgumentParser(prog="scripts/olc.py", description="Kayıtlardan bağlantı ve zamanlama ölçüleri.")
    parser.add_argument("names", nargs="*", help="ölçülecek kayıtların adları; verilmezse hepsi")
    parser.add_argument("--hizli", action="store_true", help="bütün kareleri çözme ölçüsünü atlar")
    args = parser.parse_args(argv)
    root = config.load().recordings
    folders = [root / name for name in args.names] or sorted(path for path in root.iterdir() if path.is_dir())
    reports = []
    for folder in folders:
        print(f"ölçülüyor: {folder.name}", file=sys.stderr, flush=True)
        reports.append(measure(recording.load(folder), decode=not args.hizli))
    print(markdown(reports))
    return 0


def _number(value: float | None, spec: str = ".0f") -> str:
    return "—" if value is None else format(value, spec)


def _triple(value: Spread | None) -> str:
    return "—" if value is None else f"{value.median:.0f} / {value.p95:.0f} / {value.max:.0f}"


def _range(value: Spread | None) -> str:
    return "—" if value is None else f"{value.median:.0f} ({value.p5:.0f}–{value.p95:.0f})"


def _spread(value: Spread | None) -> str:
    return "—" if value is None else f"{value.p5:.0f} / {value.median:.0f} / {value.p95:.0f}"
