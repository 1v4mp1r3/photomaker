from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BACKUP = ROOT / ".asset_backups"


@dataclass
class Result:
    path: Path
    old_size: int
    new_size: int
    action: str

    @property
    def saved(self) -> int:
        return self.old_size - self.new_size


def format_size(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}TB"


def backup_file(path: Path) -> Path:
    target = BACKUP / path.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(path, target)
    return target


def resize_to_limit(image: Image.Image, max_side: int) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    if max(image.size) <= max_side:
        return image
    image = image.copy()
    image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return image


def optimize_particle_png(path: Path, apply: bool, max_side: int, quality: int) -> Result | None:
    old_size = path.stat().st_size
    with Image.open(path) as source:
        image = resize_to_limit(source.convert("RGB"), max_side)
        output = path.with_suffix(".jpg")
        temp = output.with_suffix(".tmp.jpg")
        image.save(temp, "JPEG", quality=quality, optimize=True, progressive=True)

    new_size = temp.stat().st_size
    if new_size >= old_size:
        temp.unlink(missing_ok=True)
        return None

    if apply:
        backup_file(path)
        temp.replace(output)
        path.unlink()
    else:
        temp.unlink(missing_ok=True)
    return Result(path=path, old_size=old_size, new_size=new_size, action=f"png->jpg {output.name}")


def optimize_sticker_png(path: Path, apply: bool, max_side: int) -> Result | None:
    old_size = path.stat().st_size
    temp = path.with_suffix(".tmp.png")
    with Image.open(path) as source:
        image = resize_to_limit(source.convert("RGBA"), max_side)
        if image.getbbox() is not None:
            quantized = image.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
            quantized.save(temp, "PNG", optimize=True)
        else:
            image.save(temp, "PNG", optimize=True, compress_level=9)

    new_size = temp.stat().st_size
    if new_size >= old_size:
        temp.unlink(missing_ok=True)
        return None

    if apply:
        backup_file(path)
        temp.replace(path)
    else:
        temp.unlink(missing_ok=True)
    return Result(path=path, old_size=old_size, new_size=new_size, action="png optimize")


def optimize_jpeg(path: Path, apply: bool, max_side: int, quality: int) -> Result | None:
    old_size = path.stat().st_size
    temp = path.with_suffix(".tmp.jpg")
    with Image.open(path) as source:
        image = resize_to_limit(source.convert("RGB"), max_side)
        image.save(temp, "JPEG", quality=quality, optimize=True, progressive=True)

    new_size = temp.stat().st_size
    if new_size >= old_size:
        temp.unlink(missing_ok=True)
        return None

    if apply:
        backup_file(path)
        temp.replace(path)
    else:
        temp.unlink(missing_ok=True)
    return Result(path=path, old_size=old_size, new_size=new_size, action="jpeg optimize")


def collect_results(args: argparse.Namespace) -> list[Result]:
    results: list[Result] = []

    for path in (ASSETS / "particles").rglob("*.png"):
        result = optimize_particle_png(path, args.apply, args.particles_max_side, args.jpeg_quality)
        if result:
            results.append(result)

    for folder in (ASSETS / "stickers").glob("*"):
        if not folder.is_dir():
            continue
        for path in folder.rglob("*.png"):
            result = optimize_sticker_png(path, args.apply, args.stickers_max_side)
            if result:
                results.append(result)

    for path in (ASSETS / "pics").rglob("*"):
        if path.suffix.lower() in {".jpg", ".jpeg"}:
            result = optimize_jpeg(path, args.apply, args.pics_max_side, args.jpeg_quality)
            if result:
                results.append(result)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Optimize Photomaker asset files.")
    parser.add_argument("--apply", action="store_true", help="Write optimized files and back up originals.")
    parser.add_argument("--particles-max-side", type=int, default=1800)
    parser.add_argument("--stickers-max-side", type=int, default=1200)
    parser.add_argument("--pics-max-side", type=int, default=1600)
    parser.add_argument("--jpeg-quality", type=int, default=84)
    args = parser.parse_args()

    results = collect_results(args)
    old_total = sum(result.old_size for result in results)
    new_total = sum(result.new_size for result in results)

    mode = "APPLY" if args.apply else "DRY RUN"
    print(f"Photomaker asset optimizer ({mode})")
    for result in sorted(results, key=lambda item: item.saved, reverse=True):
        relative = result.path.relative_to(ROOT)
        print(
            f"{relative} | {result.action} | "
            f"{format_size(result.old_size)} -> {format_size(result.new_size)} "
            f"saved {format_size(result.saved)}"
        )
    print()
    print(f"Optimizable files: {len(results)}")
    print(f"Total: {format_size(old_total)} -> {format_size(new_total)}")
    print(f"Saved: {format_size(old_total - new_total)}")
    if not args.apply:
        print("Run with --apply to write changes.")


if __name__ == "__main__":
    main()
