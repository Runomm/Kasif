"""config.load: varsayılan ve yerel ayar dosyalarının birleşmesi, yol çözümü, hatalı ayarların yakalanması."""

import re
from pathlib import Path

import pytest

from kasif import config

VALID = '[paths]\nmodels = "models"\nrecordings = "kayitlar"\n'  # bütün anahtarları olan bir dosya


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_relative_path_resolves_next_to_file(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", VALID)
    paths = config.load(tmp_path)
    assert paths.models == (tmp_path / "models").resolve()
    assert paths.recordings == (tmp_path / "kayitlar").resolve()


def test_local_file_overrides_default(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", VALID)
    other = tmp_path / "baska"
    write(tmp_path / "kasif.local.toml", f'[paths]\nmodels = "{other.as_posix()}"\n')
    assert config.load(tmp_path).models == other.resolve()


def test_unknown_key_is_an_error(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", VALID + 'modles = "m"\n')
    with pytest.raises(ValueError, match=re.escape("bilinmeyen ayar paths.modles")):
        config.load(tmp_path)


def test_missing_key_is_an_error(tmp_path: Path) -> None:
    write(tmp_path / "kasif.toml", "[paths]\n")
    with pytest.raises(ValueError, match=re.escape("eksik ayar: paths.models, paths.recordings")):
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
    paths = config.load()
    assert isinstance(paths.models, Path)
    assert isinstance(paths.recordings, Path)


KEY = "0123456789abcdef" * 4


def test_bridge_key_from_the_local_file(tmp_path: Path) -> None:
    write(tmp_path / "kasif.local.toml", VALID + f'[bridge]\nkey = "{KEY}"\n')
    assert config.bridge_key(tmp_path) == bytes.fromhex(KEY)


@pytest.mark.parametrize(
    ("text", "error"),
    [
        (None, "köprü anahtarı yok"),
        (VALID, "köprü anahtarı yok"),
        ('[bridge]\nkey = "abc"\n', "64 onaltılık"),
        (f'[bridge]\nkey = "{KEY.upper()}"\n', "64 onaltılık"),
        ("[bridge]\nkey = 5\n", "64 onaltılık"),
        (f'[bridge]\nkey = "{KEY}"\nkye = "x"\n', "bilinmeyen ayar bridge.kye"),
        ('bridge = "x"\n', "[bridge] bir tablo olmalı"),
        ("[bridge\n", "kasif.local.toml:"),
    ],
)
def test_bad_bridge_key(tmp_path: Path, text: str | None, error: str) -> None:
    if text is not None:
        write(tmp_path / "kasif.local.toml", text)
    with pytest.raises(ValueError, match=re.escape(error)):
        config.bridge_key(tmp_path)


def test_key_in_the_shared_file_is_not_read(tmp_path: Path) -> None:
    """Depodaki kasif.toml'a yazılmış bir anahtar okunmaz: gizli anahtar yalnız git dışındaki dosyada durur."""
    write(tmp_path / "kasif.toml", VALID + f'[bridge]\nkey = "{KEY}"\n')
    with pytest.raises(ValueError, match="köprü anahtarı yok"):
        config.bridge_key(tmp_path)


def make_properties(root: Path, content: bytes) -> Path:
    (root / "android_bridge").mkdir()
    path = root / "android_bridge" / "local.properties"
    path.write_bytes(content)
    return path


def test_create_bridge_key(tmp_path: Path) -> None:
    """Anahtar iki dosyaya da aynı yazılır. local.properties'teki öteki satırlar bayt bayt korunur: Windows satır sonu,
    sonda satır sonu olmaması, UTF-8 olmayan bayt."""
    old = b"sdk.dir=C\\:\\\\Android\\\\Sdk\r\nDJI_API_KEY=deneme\xe7"
    properties = make_properties(tmp_path, old)
    write(tmp_path / "kasif.local.toml", VALID)
    config.create_bridge_key(tmp_path)
    key = config.bridge_key(tmp_path)
    assert properties.read_bytes() == old + f"\nBRIDGE_KEY={key.hex()}\n".encode()
    assert config.load(tmp_path).recordings == (tmp_path / "kayitlar").resolve()  # yollar bozulmadı


def test_create_bridge_key_without_a_local_file(tmp_path: Path) -> None:
    properties = make_properties(tmp_path, b"DJI_API_KEY=deneme\n")
    config.create_bridge_key(tmp_path)
    assert properties.read_bytes() == f"DJI_API_KEY=deneme\nBRIDGE_KEY={config.bridge_key(tmp_path).hex()}\n".encode()


def test_existing_key_is_never_replaced(tmp_path: Path) -> None:
    """Anahtar değişirse köprü yeniden derlenmeli; bu yüzden kendiliğinden değişmez. İki dosyaya da dokunulmaz."""
    properties = make_properties(tmp_path, b"DJI_API_KEY=deneme\n")
    config.create_bridge_key(tmp_path)
    before = properties.read_bytes()
    with pytest.raises(ValueError, match=re.escape("[bridge] zaten var")):
        config.create_bridge_key(tmp_path)
    (tmp_path / "kasif.local.toml").unlink()
    with pytest.raises(ValueError, match="BRIDGE_KEY zaten var"):
        config.create_bridge_key(tmp_path)
    assert properties.read_bytes() == before
    assert not (tmp_path / "kasif.local.toml").exists()


def test_create_bridge_key_needs_the_bridge_properties(tmp_path: Path) -> None:
    """local.properties yoksa anahtar üretilmez: DJI anahtarı ve sdk.dir de orada olmalı."""
    with pytest.raises(ValueError, match=re.escape("local.properties yok")):
        config.create_bridge_key(tmp_path)
    assert not (tmp_path / "kasif.local.toml").exists()
