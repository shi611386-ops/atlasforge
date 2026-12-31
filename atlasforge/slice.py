"""Sheet slicing and alpha trimming."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image


class AtlasError(ValueError):
    """Raised when an input sheet or option cannot be used."""


@dataclass(frozen=True)
class SlicedFrame:
    column: int
    row: int
    name: str
    image: Image.Image
    left: int
    top: int
    right: int
    bottom: int
    source_width: int
    source_height: int

    @property
    def key(self) -> bytes:
        return self.image.tobytes()


def _require_positive(name: str, value: int) -> int:
    if not isinstance(value, int) or value <= 0:
        raise AtlasError(f"{name} must be a positive integer, got {value!r}")
    return value


def _require_non_negative(name: str, value: int) -> int:
    if not isinstance(value, int) or value < 0:
        raise AtlasError(f"{name} must be zero or greater, got {value!r}")
    return value


def trim_alpha(image: Image.Image) -> tuple[Image.Image, int, int, int, int]:
    """Crop fully transparent borders.

    Returns (cropped, left, top, right, bottom) where the offsets describe how
    much was removed from each side. An empty image is returned unchanged with
    zero offsets so callers can decide whether to drop the cell.
    """
    bbox = image.getbbox()
    if bbox is None:
        return image, 0, 0, 0, 0
    left, top, right, bottom = bbox
    cropped = image.crop(bbox)
    return (
        cropped,
        left,
        top,
        image.width - right,
        image.height - bottom,
    )


def slice_grid(
    sheet: Image.Image,
    cell_width: int,
    cell_height: int,
    offset_x: int = 0,
    offset_y: int = 0,
    prefix: str = "frame",
    trim: bool = False,
    skip_empty: bool = True,
) -> list[SlicedFrame]:
    """Slice a sheet into a uniform grid, left to right, top to bottom."""
    _require_positive("cell width", cell_width)
    _require_positive("cell height", cell_height)
    _require_non_negative("offset x", offset_x)
    _require_non_negative("offset y", offset_y)

    if offset_x + cell_width > sheet.width or offset_y + cell_height > sheet.height:
        raise AtlasError(
            f"cell {cell_width}x{cell_height} at offset ({offset_x}, {offset_y}) "
            f"does not fit a {sheet.width}x{sheet.height} sheet"
        )

    columns = (sheet.width - offset_x) // cell_width
    rows = (sheet.height - offset_y) // cell_height
    if columns < 1 or rows < 1:
        raise AtlasError(
            f"sheet {sheet.width}x{sheet.height} is smaller than one {cell_width}x{cell_height} cell"
        )

    frames: list[SlicedFrame] = []
    index = 0
    for row in range(rows):
        for column in range(columns):
            box = (
                offset_x + column * cell_width,
                offset_y + row * cell_height,
                offset_x + (column + 1) * cell_width,
                offset_y + (row + 1) * cell_height,
            )
            cell = sheet.crop(box)
            if skip_empty and cell.getbbox() is None:
                continue
            left = top = right = bottom = 0
            if trim:
                cell, left, top, right, bottom = trim_alpha(cell)
            frames.append(
                SlicedFrame(
                    column=column,
                    row=row,
                    name=f"{prefix}_{index:03d}",
                    image=cell,
                    left=left,
                    top=top,
                    right=right,
                    bottom=bottom,
                    source_width=cell_width,
                    source_height=cell_height,
                )
            )
            index += 1
    return frames
