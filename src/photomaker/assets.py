from __future__ import annotations

import random
from pathlib import Path


SUPPORTED_IMAGES = {".jpg", ".jpeg", ".png", ".webp"}


def list_images(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGES
    )


def choose_image(directory: Path) -> Path | None:
    images = list_images(directory)
    if not images:
        return None
    return random.choice(images)
