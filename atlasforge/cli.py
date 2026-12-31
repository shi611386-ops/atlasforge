"""Command line entry point: python -m atlasforge slice SHEET --cell 32x32."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

from .export import write_outputs
from .pack import pack_shelf
from .slice import AtlasError, slice_grid

FORMATS = ("json", "phaser", "godot")


def _parse_pair(text: str, label: str) -> tuple[int, int]:
    parts = text.lower().replace(" ", "").split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"{label} must look like 32x32, got {text!r}")
    try:
        width, height = int(parts[0]), int(parts[1])
    except ValueError:
        raise argparse.ArgumentTypeError(f"{label} must be two integers, got {text!r}") from None
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError(f"{label} must be positive, got {text!r}")
    return width, height


def _parse_offset(text: str) -> tuple[int, int]:
    return _parse_pair(text, "offset")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atlasforge", description="Slice sprite sheets and export engine metadata.")
    parser.add_argument("--version", action="version", version="atlasforge 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)

    slice_cmd = sub.add_parser("slice", help="slice a sheet, trim it, pack an atlas and write metadata")
    slice_cmd.add_argument("sheet", type=Path, help="input sprite sheet (png)")
    slice_cmd.add_argument("--cell", required=True, type=lambda v: _parse_pair(v, "cell"), help="cell size, e.g. 32x32")
    slice_cmd.add_argument("--offset", type=_parse_offset, default=(0, 0), help="grid offset, e.g. 4x4")
    slice_cmd.add_argument("--out", type=Path, default=Path("build"), help="output directory")
    slice_cmd.add_argument("--stem", default="atlas", help="output file stem")
    slice_cmd.add_argument("--max-width", type=int, default=2048, help="atlas width limit")
    slice_cmd.add_argument("--padding", type=int, default=1, help="pixels between frames")
    slice_cmd.add_argument("--prefix", default="frame", help="frame name prefix")
    slice_cmd.add_argument("--animation", default="default", help="Godot animation name")
    slice_cmd.add_argument("--no-trim", action="store_true", help="keep transparent borders")
    slice_cmd.add_argument("--keep-empty", action="store_true", help="keep fully transparent cells")
    slice_cmd.add_argument(
        "--formats",
        default=",".join(FORMATS),
        help="comma separated subset of json,phaser,godot",
    )
    return parser


def run_slice(args: argparse.Namespace) -> int:
    formats = [item.strip().lower() for item in args.formats.split(",") if item.strip()]
    unknown = [item for item in formats if item not in FORMATS]
    if unknown:
        raise AtlasError(f"unknown format(s): {', '.join(unknown)}; choose from {', '.join(FORMATS)}")
    if not args.sheet.is_file():
        raise AtlasError(f"sheet not found: {args.sheet}")

    with Image.open(args.sheet) as opened:
        sheet = opened.convert("RGBA")

    frames = slice_grid(
        sheet,
        args.cell[0],
        args.cell[1],
        offset_x=args.offset[0],
        offset_y=args.offset[1],
        prefix=args.prefix,
        trim=not args.no_trim,
        skip_empty=not args.keep_empty,
    )
    atlas, placements = pack_shelf(frames, max_width=args.max_width, padding=args.padding)
    written = write_outputs(args.out, atlas, placements, formats, stem=args.stem, animation=args.animation)

    print(f"frames: {len(placements)}")
    print(f"atlas: {atlas.width}x{atlas.height}")
    for label, path in written.items():
        print(f"{label}: {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "slice":
            return run_slice(args)
    except AtlasError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
