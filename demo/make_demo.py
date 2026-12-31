"""Generate the demo sprite sheet and run Atlas Forge on it.

    python demo/make_demo.py

Writes demo/sheet.png, demo/preview.png and demo/out/* so the README can show a
real before/after pair without shipping art assets that belong to someone else.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(__file__).resolve().parent
CELL = 32
COLUMNS = 4
ROWS = 2


def draw_robot(frame_index: int) -> Image.Image:
    """A four frame walk cycle plus a jump pose, drawn with plain rectangles."""
    cell = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    body = (90, 140, 255, 255)
    head = (200, 225, 255, 255)
    accent = (255, 190, 60, 255)

    # head, slightly bobbing on frames 2 and 3
    bob = 1 if frame_index in (1, 2) else 0
    cell.paste(head, (10, 4 - bob, 22, 12 - bob))
    cell.paste(accent, (13, 6 - bob, 15, 8 - bob))  # eye

    # torso
    cell.paste(body, (9, 13, 23, 24))

    # legs: alternate which one is forward
    if frame_index % 2 == 0:
        cell.paste(body, (10, 24, 15, 30))
        cell.paste(accent, (16, 24, 22, 28))
    else:
        cell.paste(accent, (10, 24, 16, 28))
        cell.paste(body, (17, 24, 22, 30))
    return cell


def main() -> int:
    sheet = Image.new("RGBA", (COLUMNS * CELL, ROWS * CELL), (0, 0, 0, 0))
    for row in range(ROWS):
        for column in range(COLUMNS):
            if column == 3 and row == 1:
                continue  # leave one empty cell so the demo shows empty-cell skipping
            index = row * COLUMNS + column
            sheet.paste(draw_robot(index), (column * CELL, row * CELL))

    sheet_path = DEMO / "sheet.png"
    sheet.save(sheet_path)

    out_dir = DEMO / "out"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "atlasforge",
            "slice",
            str(sheet_path),
            "--cell",
            f"{CELL}x{CELL}",
            "--out",
            str(out_dir),
            "--prefix",
            "robot",
            "--max-width",
            "128",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    sys.stdout.write(result.stdout)
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        return result.returncode

    atlas = Image.open(out_dir / "atlas.png").convert("RGBA")
    gap = 12
    preview = Image.new("RGBA", (sheet.width + gap + atlas.width + gap * 2, max(sheet.height, atlas.height) + gap * 2), (30, 32, 38, 255))
    preview.paste(sheet, (gap, gap), sheet)
    preview.paste(atlas, (sheet.width + gap * 2, gap), atlas)
    preview.save(DEMO / "preview.png")
    print(f"sheet: {sheet_path} ({sheet.width}x{sheet.height})")
    print(f"atlas: {out_dir / 'atlas.png'} ({atlas.width}x{atlas.height})")
    print(f"preview: {DEMO / 'preview.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
