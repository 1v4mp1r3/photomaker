from __future__ import annotations

import argparse
from pathlib import Path

from photomaker.config import load_config
from photomaker.pipeline import PhotoPipeline, ProcessOptions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate an edited photo.")
    parser.add_argument("--input", required=True, type=Path, help="Path to the source photo.")
    parser.add_argument("--output", required=True, type=Path, help="Path for the generated photo.")
    parser.add_argument(
        "--config",
        default=Path("config/default.yaml"),
        type=Path,
        help="Path to YAML config.",
    )
    parser.add_argument("--no-split", action="store_true", help="Disable 52/48 split screen.")
    parser.add_argument("--smooth-transition", action="store_true", help="Blend the source/pic boundary.")
    parser.add_argument("--transition-effect", default="pixelate", choices=["pixelate", "blur", "pixelsort"])
    parser.add_argument("--transition-shape", default="dynamic", choices=["dynamic", "static"])
    parser.add_argument("--transition-intensity", type=float, default=1.0, help="Transition strength from 0.0 to 1.0.")
    parser.add_argument("--edge-processing", action="store_true", help="Apply edge glitch treatment.")
    parser.add_argument("--edge-effect", default="pixelate", choices=["pixelate", "blur", "pixelsort"])
    parser.add_argument("--edge-shape", default="dynamic", choices=["dynamic", "static"])
    parser.add_argument("--edge-intensity", type=float, default=1.0, help="Edge effect strength from 0.0 to 1.0.")
    parser.add_argument("--color-loss", action="store_true", help="Degrade source colors and quality.")
    parser.add_argument("--no-stickers", action="store_true", help="Disable stickers.")
    parser.add_argument("--no-sticker-outline", action="store_true", help="Disable sticker transform outline.")
    parser.add_argument("--effects", action="store_true", help="Enable random blur/pixelation effects.")
    parser.add_argument("--particles", action="store_true", help="Enable particles overlay.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducible output.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config)
    pipeline = PhotoPipeline(config)
    options = ProcessOptions(
        split_screen=not args.no_split,
        smooth_transition=args.smooth_transition,
        transition_effect=args.transition_effect,
        transition_shape=args.transition_shape,
        transition_intensity=args.transition_intensity,
        edge_processing=args.edge_processing,
        edge_effect=args.edge_effect,
        edge_shape=args.edge_shape,
        edge_intensity=args.edge_intensity,
        color_loss=args.color_loss,
        stickers=not args.no_stickers,
        sticker_outline=not args.no_sticker_outline,
        effects=args.effects,
        particles=args.particles,
        seed=args.seed,
    )
    result = pipeline.process(args.input, args.output, options)
    print(f"Saved: {result}")


if __name__ == "__main__":
    main()
