from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from photomaker.assets import SUPPORTED_IMAGES


@dataclass(frozen=True)
class ImagePair:
    before: Path
    after: Path


def find_pairs(dataset_dir: Path) -> list[ImagePair]:
    before_dir = dataset_dir / "before"
    after_dir = dataset_dir / "after"
    if not before_dir.exists() or not after_dir.exists():
        return []

    pairs: list[ImagePair] = []
    for before in sorted(before_dir.iterdir()):
        if before.suffix.lower() not in SUPPORTED_IMAGES:
            continue
        after = after_dir / before.name
        if after.exists():
            pairs.append(ImagePair(before=before, after=after))
    return pairs
