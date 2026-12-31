"""Unit tests: python -m unittest discover -s atlasforge/tests -t ."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from atlasforge.export import godot_sprite_frames, texture_packer_json
from atlasforge.pack import pack_shelf
from atlasforge.slice import AtlasError, slice_grid, trim_alpha


def make_sheet(columns: int, rows: int, cell: int, empty_cells: set[tuple[int, int]] | None = None) -> Image.Image:
    sheet = Image.new("RGBA", (columns * cell, rows * cell), (0, 0, 0, 0))
    empty_cells = empty_cells or set()
    for row in range(rows):
        for column in range(columns):
            if (column, row) in empty_cells:
                continue
            box = (column * cell, row * cell, (column + 1) * cell, (row + 1) * cell)
            sheet.paste((10 * column, 20 * row, 200, 255), box)
    return sheet


class SliceTests(unittest.TestCase):
    def test_slices_left_to_right_top_to_bottom(self) -> None:
        sheet = make_sheet(2, 2, 4)
        frames = slice_grid(sheet, 4, 4, prefix="hero")
        self.assertEqual(len(frames), 4)
        self.assertEqual([f.name for f in frames], ["hero_000", "hero_001", "hero_002", "hero_003"])
        self.assertEqual((frames[0].column, frames[0].row), (0, 0))
        self.assertEqual((frames[3].column, frames[3].row), (1, 1))

    def test_skips_empty_cells_by_default(self) -> None:
        sheet = make_sheet(2, 2, 4, empty_cells={(1, 1)})
        self.assertEqual(len(slice_grid(sheet, 4, 4)), 3)
        self.assertEqual(len(slice_grid(sheet, 4, 4, skip_empty=False)), 4)

    def test_rejects_cell_larger_than_sheet(self) -> None:
        sheet = make_sheet(1, 1, 4)
        with self.assertRaises(AtlasError):
            slice_grid(sheet, 8, 8)

    def test_rejects_non_positive_cell(self) -> None:
        sheet = make_sheet(1, 1, 4)
        with self.assertRaises(AtlasError):
            slice_grid(sheet, 0, 4)

    def test_trim_records_removed_borders(self) -> None:
        cell = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        cell.paste((255, 0, 0, 255), (2, 3, 6, 7))
        cropped, left, top, right, bottom = trim_alpha(cell)
        self.assertEqual(cropped.size, (4, 4))
        self.assertEqual((left, top, right, bottom), (2, 3, 2, 1))

    def test_trim_keeps_fully_transparent_cell(self) -> None:
        cell = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        cropped, left, top, right, bottom = trim_alpha(cell)
        self.assertEqual(cropped.size, (4, 4))
        self.assertEqual((left, top, right, bottom), (0, 0, 0, 0))


class PackTests(unittest.TestCase):
    def test_packs_within_max_width_without_overlap(self) -> None:
        sheet = make_sheet(4, 1, 8)
        frames = slice_grid(sheet, 8, 8)
        atlas, placements = pack_shelf(frames, max_width=20, padding=1)
        self.assertLessEqual(atlas.width, 20)
        occupied: set[tuple[int, int]] = set()
        for placement in placements:
            for x in range(placement.x, placement.x + placement.frame.image.width):
                for y in range(placement.y, placement.y + placement.frame.image.height):
                    self.assertNotIn((x, y), occupied, "frames overlap")
                    occupied.add((x, y))

    def test_rejects_frame_wider_than_atlas(self) -> None:
        sheet = make_sheet(1, 1, 16)
        frames = slice_grid(sheet, 16, 16)
        with self.assertRaises(AtlasError):
            pack_shelf(frames, max_width=12)

    def test_rejects_empty_frame_list(self) -> None:
        with self.assertRaises(AtlasError):
            pack_shelf([], max_width=128)


class ExportTests(unittest.TestCase):
    def test_texture_packer_json_reports_trim_and_source_size(self) -> None:
        cell = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        cell.paste((0, 255, 0, 255), (1, 1, 5, 5))
        sheet = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        sheet.paste(cell, (0, 0))
        frames = slice_grid(sheet, 8, 8, trim=True)
        atlas, placements = pack_shelf(frames, max_width=64)
        payload = texture_packer_json(atlas, placements, "atlas.png")
        entry = payload["frames"]["frame_000"]
        self.assertTrue(entry["trimmed"])
        self.assertEqual(entry["frame"]["w"], 4)
        self.assertEqual(entry["spriteSourceSize"]["x"], 1)
        self.assertEqual(entry["sourceSize"], {"w": 8, "h": 8})
        self.assertEqual(payload["meta"]["size"], {"w": atlas.width, "h": atlas.height})

    def test_godot_resource_lists_one_atlas_texture_per_frame(self) -> None:
        sheet = make_sheet(3, 1, 4)
        frames = slice_grid(sheet, 4, 4)
        atlas, placements = pack_shelf(frames, max_width=64)
        text = godot_sprite_frames(atlas, placements, "res://atlas.png", animation="idle")
        self.assertEqual(text.count('[sub_resource type="AtlasTexture"'), 3)
        self.assertIn('"name": &"idle"', text)
        self.assertIn('path="res://atlas.png"', text)


class CliTests(unittest.TestCase):
    def test_end_to_end_writes_every_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sheet_path = root / "sheet.png"
            make_sheet(2, 2, 8).save(sheet_path)
            out = root / "out"
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "atlasforge",
                    "slice",
                    str(sheet_path),
                    "--cell",
                    "8x8",
                    "--out",
                    str(out),
                    "--max-width",
                    "64",
                ],
                capture_output=True,
                text=True,
                cwd=str(Path(__file__).resolve().parents[1]),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("atlas.png", "atlas.json", "atlas.phaser.json", "atlas_frames.tres"):
                self.assertTrue((out / name).is_file(), name)
            payload = json.loads((out / "atlas.json").read_text(encoding="utf-8"))
            self.assertEqual(len(payload["frames"]), 4)

    def test_bad_cell_reports_usage_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sheet_path = root / "sheet.png"
            make_sheet(1, 1, 4).save(sheet_path)
            result = subprocess.run(
                [sys.executable, "-m", "atlasforge", "slice", str(sheet_path), "--cell", "64x64"],
                capture_output=True,
                text=True,
                cwd=str(Path(__file__).resolve().parents[1]),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("error:", result.stderr)


if __name__ == "__main__":
    unittest.main()
