"""Ayarlar: 2.0 klasöründeki kasif.toml (depoda, varsayılanlar) ve kasif.local.toml (git dışı, makineye özgü).

Neden iki dosya: model ağırlığı gibi büyük dosyalar her bilgisayarda başka yerde durur ve bu yollar depoya girmemeli.
Yerel dosyadaki bir anahtar, varsayılandakini ezer. Göreli yollar, yazıldıkları dosyanın klasörüne göre çözülür.
Bilinmeyen ya da eksik anahtar hata verir: bir yazım yanlışı sessizce yanlış klasöre gitmesin.

Köprüyle ortak gizli anahtar yalnız kasif.local.toml'da durur ([bridge] key); depodaki dosyaya hiç yazılmaz."""

from __future__ import annotations

import re
import secrets
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

from kasif import protocol

ROOT = Path(__file__).resolve().parents[2]  # src/kasif/config.py → 2.0 klasörü
FILES = ("kasif.toml", "kasif.local.toml")  # sıra önemli: sonraki dosya öncekini ezer
LOCAL = FILES[1]
BRIDGE_PROPERTIES = Path("android_bridge/local.properties")  # köprü derlenirken anahtarı buradan okur (git dışı)
KEY_PATTERN = re.compile(rf"[0-9a-f]{{{2 * protocol.KEY_BYTES}}}")


@dataclass(frozen=True)
class Paths:
    models: Path  # model ağırlıklarının klasörü
    recordings: Path  # kayıt oturumlarının klasörü; oda görüntüsü içerir, depoya girmez


def load(root: Path = ROOT) -> Paths:
    """root altındaki ayar dosyalarını sırayla okur, [paths] bölümünden Paths kurar."""
    known = {f.name for f in fields(Paths)}
    values: dict[str, Path] = {}
    for name in FILES:
        path = root / name
        if not path.exists():
            continue
        section = _section(path, "paths")
        for key, value in section.items():
            if key not in known:
                raise ValueError(f"{name}: bilinmeyen ayar paths.{key}")
            if not isinstance(value, str):
                raise ValueError(f"{name}: paths.{key} metin olmalı")
            values[key] = (path.parent / value).resolve()
    missing = sorted(known - values.keys())
    if missing:
        raise ValueError("eksik ayar: " + ", ".join(f"paths.{key}" for key in missing))
    return Paths(**values)


def bridge_key(root: Path = ROOT) -> bytes:
    """Köprüyle ortak gizli anahtar: kasif.local.toml'daki [bridge] key, 64 onaltılık karakter (küçük harf)."""
    path = root / LOCAL
    section = _section(path, "bridge") if path.exists() else {}
    unknown = sorted(section.keys() - {"key"})
    if unknown:
        raise ValueError(f"{LOCAL}: bilinmeyen ayar bridge.{unknown[0]}")
    value = section.get("key")
    if value is None:
        raise ValueError(f"köprü anahtarı yok: {LOCAL}'da [bridge] key olmalı; scripts/anahtar.py üretir")
    if not isinstance(value, str) or not KEY_PATTERN.fullmatch(value):
        raise ValueError(f"{LOCAL}: bridge.key 64 onaltılık karakter (küçük harf) olmalı")
    return bytes.fromhex(value)


def create_bridge_key(root: Path = ROOT) -> None:
    """Yeni bir anahtar üretir ve iki git dışı dosyaya yazar: kasif.local.toml ([bridge] key) ve
    android_bridge/local.properties (BRIDGE_KEY). Anahtar ekrana yazılmaz.

    Dosyalardan birinde anahtar zaten varsa hiçbirine yazılmaz: anahtar değişirse köprü yeniden derlenmeli, bu yüzden
    kendiliğinden değişmez. local.properties'teki öteki satırlar (DJI anahtarı, sdk.dir) bayt bayt korunur."""
    toml_path, properties = root / LOCAL, root / BRIDGE_PROPERTIES
    if toml_path.exists() and "bridge" in _read(toml_path):
        raise ValueError(f"{LOCAL}'da [bridge] zaten var; anahtar değiştirilmedi")
    if not properties.exists():
        raise ValueError(f"{BRIDGE_PROPERTIES.as_posix()} yok: önce DJI anahtarı ve sdk.dir ile oluşturulmalı")
    old = properties.read_bytes()
    if re.search(rb"^\s*BRIDGE_KEY\s*[=:]", old, re.MULTILINE):
        raise ValueError(f"{BRIDGE_PROPERTIES.as_posix()}'te BRIDGE_KEY zaten var; anahtar değiştirilmedi")
    key = secrets.token_hex(protocol.KEY_BYTES)
    separator = b"" if not old or old.endswith(b"\n") else b"\n"
    properties.write_bytes(old + separator + f"BRIDGE_KEY={key}\n".encode("ascii"))
    text = toml_path.read_text(encoding="utf-8") if toml_path.exists() else ""
    separator_text = "" if not text or text.endswith("\n") else "\n"
    block = f'\n[bridge]\nkey = "{key}"  # köprüyle ortak gizli anahtar; kimseyle paylaşılmaz\n'
    toml_path.write_text(text + separator_text + block, encoding="utf-8")


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as error:  # bozuk dosya: hatada dosyanın adı da geçsin
        raise ValueError(f"{path.name}: {error}") from error


def _section(path: Path, name: str) -> dict[str, Any]:
    section = _read(path).get(name, {})
    if not isinstance(section, dict):
        raise ValueError(f"{path.name}: [{name}] bir tablo olmalı")
    return section
