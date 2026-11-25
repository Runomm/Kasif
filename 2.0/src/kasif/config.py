"""Ayarlar: 2.0 klasöründeki kasif.toml (depoda, varsayılanlar) ve kasif.local.toml (git dışı, makineye özgü).

Neden iki dosya: model ağırlığı gibi büyük dosyalar her bilgisayarda başka yerde durur ve bu yollar depoya girmemeli.
Yerel dosyadaki bir anahtar, varsayılandakini ezer. Göreli yollar, yazıldıkları dosyanın klasörüne göre çözülür.
Bilinmeyen ya da eksik anahtar hata verir: bir yazım yanlışı sessizce yanlış klasöre gitmesin."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # src/kasif/config.py → 2.0 klasörü
FILES = ("kasif.toml", "kasif.local.toml")  # sıra önemli: sonraki dosya öncekini ezer


@dataclass(frozen=True)
class Paths:
    models: Path  # model ağırlıklarının klasörü


def load(root: Path = ROOT) -> Paths:
    """root altındaki ayar dosyalarını sırayla okur, [paths] bölümünden Paths kurar."""
    known = {f.name for f in fields(Paths)}
    values: dict[str, Path] = {}
    for name in FILES:
        path = root / name
        if not path.exists():
            continue
        try:
            with path.open("rb") as f:
                section = tomllib.load(f).get("paths", {})
        except tomllib.TOMLDecodeError as error:  # bozuk dosya: hatada dosyanın adı da geçsin
            raise ValueError(f"{name}: {error}") from error
        if not isinstance(section, dict):
            raise ValueError(f"{name}: [paths] bir tablo olmalı")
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
