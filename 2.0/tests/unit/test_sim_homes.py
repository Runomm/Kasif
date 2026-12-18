"""Doğal dokulu sahneler (kasif.sim.homes) ve dokuları (kasif.sim.textures): dokular tohumla aynı, kenarları uyuşuyor;
doku koordinatı dünyaya göre ya da yüze bir kez; ev ve büyük odanın boyu, kapıları, önerilen kalkış noktaları."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from kasif.sim import homes, rooms, textures

MAKERS = (
    textures.plaster,
    textures.parquet,
    textures.carpet,
    textures.fabric,
    textures.wood,
    textures.tiles,
    textures.books,
    textures.painting,
)


@pytest.mark.parametrize("make", MAKERS)
def test_textures_are_rgb_and_repeatable(make: object) -> None:
    first = make(np.random.default_rng(1))  # type: ignore[operator]
    again = make(np.random.default_rng(1))  # type: ignore[operator]
    assert first.dtype == np.uint8
    assert first.ndim == 3
    assert first.shape[2] == 3
    assert np.array_equal(first, again)  # tohumlu: her çalıştırmada aynı sahne
    assert float(first.std()) > 3.0  # düz renk değil: Nested'e ve seçiciye tutunacak bir şey


def test_noise_wraps_around_the_edges() -> None:
    """Kenarları uyuşan gürültü: karo tekrar edince dikiş görünmez (son sütundan ilkine geçiş komşular kadar
    yumuşak)."""
    field = textures.noise(np.random.default_rng(2), 128, 32)
    inside = np.abs(np.diff(field, axis=1)).mean()
    seam = np.abs(field[:, 0] - field[:, -1]).mean()
    assert seam < 2.0 * inside
    assert abs(float(field.mean())) < 0.5
    assert float(field.std()) == pytest.approx(1.0, rel=0.01)


def test_texture_coordinates_follow_the_world_or_fit_the_face() -> None:
    build = homes.Builder(0)
    floor = build.material("parke", textures.parquet, 1.2)
    picture = build.material("tablo", textures.painting, 1.0)
    build.box((0.0, 0.0, 0.0, 2.4, 0.1, 3.6), floor)
    build.box((0.0, 1.0, 0.0, 1.5, 1.8, 0.02), picture, fit=True)
    scene_uvs = np.concatenate(build._uvs)
    floor_uvs, picture_uvs = scene_uvs[:12], scene_uvs[12:]
    top = floor_uvs[6:8]  # üst yüz (y+): u = x / 1,2, v = z / 1,2
    assert top[..., 0].max() == pytest.approx(2.0)  # 2,4 m'lik kenarda iki karo
    assert top[..., 1].max() == pytest.approx(3.0)
    assert picture_uvs.min() == pytest.approx(0.0)
    assert picture_uvs.max() == pytest.approx(1.0)  # tablo yüze bir kez oturur
    assert len(build.scene().triangles) == 24


def test_house_has_rooms_doors_and_good_takeoff_points() -> None:
    site = rooms.Site.open(rooms.find("ev"), Path("yok"))
    low, high = site.scene.bounds
    assert high[0] - low[0] == pytest.approx(8.0 + 2 * homes.SHELL_M)  # kuzey-güney 8 m
    assert high[1] - low[1] == pytest.approx(10.0 + 2 * homes.SHELL_M)  # doğu-batı 10 m
    assert site.ceiling_z == pytest.approx(-2.7, abs=1e-3)
    north, east, _ = rooms.find("ev").start
    assert site.check(north, east) is None
    corridor = np.array([[0.0, -2.5, -1.2], [0.0, -2.5, -1.2]])
    reach = site.scene.cast(corridor, np.array([[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]]))
    assert reach[0] > 2.5  # kapıdan yatak odasının kuzey duvarına (koridorun duvarı 1 m'de)
    side = site.scene.cast(np.array([[0.0, 0.0, -1.0], [0.0, 0.0, -1.5]]), np.array([[1.0, 0.0, 0.0]] * 2))
    assert side[0] == pytest.approx(1.0 - homes.WALL_M / 2, abs=0.01)  # kapıların arası duvar
    assert side[1] == pytest.approx(1.0 - homes.WALL_M / 2 - homes.PICTURE_M, abs=0.01)  # duvardaki tablo


def test_big_room_has_the_owners_room_size_and_an_open_middle() -> None:
    site = rooms.Site.open(rooms.find("buyuk_oda"), Path("yok"))
    low, high = site.scene.bounds
    assert high[0] - low[0] == pytest.approx(9.0 + 2 * homes.SHELL_M)
    assert high[1] - low[1] == pytest.approx(7.0 + 2 * homes.SHELL_M)
    assert site.floor_z - site.ceiling_z == pytest.approx(3.3, abs=1e-3)
    north, east, _ = rooms.find("buyuk_oda").start
    assert site.check(north, east) is None
    assert site.side_gap(north, east) > 1.5  # ortası uçuşa açık
