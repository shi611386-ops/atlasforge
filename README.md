# Atlas Forge

Slice a sprite sheet, trim transparent borders, pack one atlas, and export metadata your engine can read.

Built for indie devs who keep re-slicing sheets by hand: one command turns a grid sheet into an atlas plus
Godot 4 `SpriteFrames`, Phaser 3 atlas JSON, and TexturePacker-compatible JSON.

**[Download](https://shi611386-ops.itch.io/atlas-forge)** on itch.io (pay what you want, source is MIT and free here).

## Demo

![sheet on the left, packed atlas on the right](demo/preview.png)

The left side is `demo/sheet.png`: a 4x2 grid of 32x32 cells with one deliberately empty cell.
The right side is the packed atlas: 7 frames, transparent borders trimmed, empty cell skipped,
packed down from 128x64 to 106x29.

```bash
python demo/make_demo.py     # regenerates demo/sheet.png, demo/out/* and demo/preview.png
```

## Requirements

- Python 3.9+
- Pillow (`pip install pillow`)

## Usage

```bash
python -m atlasforge slice hero.png --cell 32x32 --out build
```

Outputs:

| File | Purpose |
|---|---|
| `build/atlas.png` | packed atlas, transparent padding between frames |
| `build/atlas.json` | TexturePacker-compatible JSON (Godot, Unity importers, tools) |
| `build/atlas.phaser.json` | Phaser 3 atlas |
| `build/atlas_frames.tres` | Godot 4 `SpriteFrames` with one `AtlasTexture` per frame |

Options:

```text
--cell WxH        cell size, required (e.g. 32x32)
--offset WxH      grid offset when the sheet has a margin (default 0x0)
--out DIR         output directory (default ./build)
--stem NAME       output file stem (default atlas)
--max-width N     atlas width limit (default 2048)
--padding N       pixels between frames (default 1)
--prefix NAME     frame name prefix (default frame)
--animation NAME  Godot animation name (default default)
--no-trim         keep transparent borders instead of trimming
--keep-empty      keep fully transparent cells
--formats LIST    subset of json,phaser,godot (default all three)
```

Trimmed frames keep their original cell size in `sourceSize` and their offset in `spriteSourceSize`,
so a sprite that was inset inside its cell still lines up when you play the animation.

## Tests

```bash
python -m unittest discover -s tests -t .
```

13 tests cover slicing order, empty-cell skipping, trim offsets, packing overlap, every exporter, and the CLI
(zero exit on success, exit code 2 with `error:` on a bad cell size).

## Store listing draft (itch.io)

- Title: **Atlas Forge — sprite sheet slicer & atlas exporter**
- Price: pay what you want, suggested **$5** (0 allowed), direct to PayPal
- Tags: `tool`, `pixel-art`, `godot`, `phaser`, `asset-pipeline`
- Short blurb: "One command: sheet → packed atlas + Godot/Phaser/TexturePacker metadata. Trimmed frames keep their
  cell offsets, so animations stay aligned."
- Screenshot plan: sheet before / atlas after / the three exported files side by side

Payments: use itch.io's **direct to PayPal** option, so money never sits with itch.io and no US tax interview is
needed. Keep the default revenue share unless changed on purpose.
