"""Karartma (kasif.darkness): ışık doğrusal uzayda kısılır; kazanç kipinde parlaklık geri gelir, gürültü artar."""

from pathlib import Path

import numpy as np
import pytest

from kasif import darkness, quality, tum
from kasif.darkness import Darkened, darken, to_linear, to_srgb

IMAGE = np.random.default_rng(0).integers(0, 256, (60, 80, 3), dtype=np.uint8)
GRAY = np.full((60, 80, 3), 128, np.uint8)


def test_srgb_round_trip_is_exact() -> None:
    values = np.arange(256, dtype=np.uint8)
    assert np.array_equal(to_srgb(to_linear(values)), values)


def test_factor_one_leaves_the_frame_unchanged() -> None:
    for mode in darkness.MODES:
        assert np.array_equal(darken(IMAGE, 1.0, mode, np.random.default_rng(1)), IMAGE)


def test_dark_mode_scales_linear_light() -> None:
    dark = darken(GRAY, 0.25, "karanlik", np.random.default_rng(1))
    assert to_linear(dark).mean() == pytest.approx(0.25 * to_linear(GRAY).mean(), rel=0.02)
    assert dark.mean() < GRAY.mean()


def test_gain_mode_keeps_brightness_and_adds_more_noise_in_less_light() -> None:
    noise = []
    for factor in (0.25, 0.03):
        lit = darken(GRAY, factor, "kazanc", np.random.default_rng(3))
        assert lit.mean() == pytest.approx(128.0, abs=3.0)  # kazanç parlaklığı geri getirir
        noise.append(float(lit.astype(np.float64).std()))
    assert 0 < noise[0] < noise[1]  # ışık azaldıkça karıncalanma artar


def test_bad_factor_or_mode() -> None:
    rng = np.random.default_rng(4)
    with pytest.raises(ValueError, match="kat"):
        darken(IMAGE, 0.0, "karanlik", rng)
    with pytest.raises(ValueError, match="kat"):
        darken(IMAGE, 1.5, "karanlik", rng)
    with pytest.raises(ValueError, match="kip"):
        darken(IMAGE, 0.5, "gece", rng)


def test_darkened_source_is_repeatable_and_keeps_the_truth(tmp_path: Path, tum_maker) -> None:
    source = quality.TumSource(tum.load(tum_maker(tmp_path / "s")))
    darker = Darkened(source, 0.06, "kazanc")
    assert np.array_equal(darker.image(1), darker.image(1))  # her okunuşta aynı gürültü
    assert len(darker) == len(source)
    assert np.array_equal(darker.pose(2), source.pose(2))
    assert np.array_equal(darker.depth_image(1), source.depth_image(1))
    assert darker.attitude(0) is None
    assert darker.height(0) is None
    assert darker.speed(2) == source.speed(2)
