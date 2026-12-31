"""Shelf packing: place trimmed frames into one atlas without overlap."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image

from .slice import SlicedFrame, AtlasError


@dataclass(frozen=True)
class Placement:
    frame: SlicedFrame
    x: int
    y: int

    @property
    def name(self) -> str:
        return self.frame.name


def pack_shelf(frames: list[SlicedFrame], max_width: int = 2048, padding: int = 1) -> tuple[Image.Image, list[Placement]]:
    """Pack frames in vertical order, wrapping rows at max_width."""
    if not frames:
        raise AtlasError("nothing to pack: the sheet produced no frames")
    if max_width <= 0:
        raise AtlasError(f"max width must be positive, got {max_width}")
    if padding < 0:
        raise AtlasError(f"padding must be zero or greater, got {padding}")

    widest = max(frame.image.width for frame in frames)
    if widest + padding * 2 > max_width:
        raise AtlasError(
            f"frame {widest}px wide does not fit a {max_width}px atlas; raise --max-width"
        )

    placements: list[Placement] = []
    x = padding
    y = padding
    row_height = 0
    for frame in frames:
        width = frame.image.width
        height = frame.image.height
        if x + width + padding > max_width:
            x = padding
            y += row_height + padding
            row_height = 0
        placements.append(Placement(frame=frame, x=x, y=y))
        x += width + padding
        row_height = max(row_height, height)

    used_width = max(p.x + p.frame.image.width for p in placements) + padding
    used_height = max(p.y + p.frame.image.height for p in placements) + padding

    atlas = Image.new("RGBA", (max(1, used_width), max(1, used_height)), (0, 0, 0, 0))
    for placement in placements:
        atlas.paste(placement.frame.image, (placement.x, placement.y), placement.frame.image)
    return atlas, placements
