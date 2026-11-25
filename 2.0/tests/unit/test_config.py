"""config.load: varsayılan ve yerel ayar dosyalarının birleşmesi, yol çözümü, hatalı ayarların yakalanması."""

import re
from pathlib import Path

import pytest

from kasif import config


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_relative_path_resolves_next_to_file(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", '[paths]\nmodels = "models"\n')
    assert config.load(tmp_path).models == (tmp_path / "models").resolve()


def test_local_file_overrides_default(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", '[paths]\nmodels = "models"\n')
    other = tmp_path / "baska"
    write(tmp_path / "kasif.local.toml", f'[paths]\nmodels = "{other.as_posix()}"\n')
    assert config.load(tmp_path).models == other.resolve()


def test_unknown_key_is_an_error(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", '[paths]\nmodels = "m"\nmodles = "m"\n')
    with pytest.raises(ValueError, match=re.escape("bilinmeyen ayar paths.modles")):
        config.load(tmp_path)


def test_missing_key_is_an_error(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", "[paths]\n")
    with pytest.raises(ValueError, match=re.escape("eksik ayar: paths.models")):
        config.load(tmp_path)


def test_non_text_value_is_an_error(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", "[paths]\nmodels = 5\n")
    with pytest.raises(ValueError, match=re.escape("paths.models metin olmalı")):
        config.load(tmp_path)


def test_broken_file_names_the_file(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", '[paths\nmodels = "m"\n')
    with pytest.raises(ValueError, match=re.escape("kasif.toml:")):
        config.load(tmp_path)


def test_paths_must_be_a_table(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", 'paths = "models"\n')
    with pytest.raises(ValueError, match=re.escape("kasif.toml: [paths] bir tablo olmalı")):
        config.load(tmp_path)


def test_repository_config_loads() -> None:
    assert isinstance(config.load().models, Path)
