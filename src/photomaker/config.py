from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class AppConfig:
    root_dir: Path
    raw: dict[str, Any]

    @property
    def assets(self) -> dict[str, str]:
        return self.raw.get("assets", {})

    @property
    def style(self) -> dict[str, float]:
        return self.raw.get("style", {})

    @property
    def split_screen(self) -> dict[str, Any]:
        return self.raw.get("split_screen", {})

    @property
    def stickers(self) -> dict[str, Any]:
        return self.raw.get("stickers", {})

    @property
    def particles(self) -> dict[str, Any]:
        return self.raw.get("particles", {})

    @property
    def output(self) -> dict[str, Any]:
        return self.raw.get("output", {})

    def asset_dir(self, key: str) -> Path:
        value = self.assets.get(key)
        if not value:
            raise KeyError(f"Missing assets.{key} in config")
        return self.root_dir / value


def load_config(path: Path) -> AppConfig:
    path = path.resolve()
    with path.open("r", encoding="utf-8") as file:
        raw = yaml.safe_load(file) or {}
    return AppConfig(root_dir=path.parent.parent, raw=raw)
