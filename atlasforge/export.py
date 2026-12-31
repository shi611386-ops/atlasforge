"""Metadata exporters for the packed atlas."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from .pack import Placement


def _frame_entry(placement: Placement) -> dict[str, object]:
    frame = placement.frame
    return {
        "frame": {
            "x": placement.x,
            "y": placement.y,
            "w": frame.image.width,
            "h": frame.image.height,
        },
        "rotated": False,
        "trimmed": frame.left > 0 or frame.top > 0 or frame.right > 0 or frame.bottom > 0,
        "spriteSourceSize": {
            "x": frame.left,
            "y": frame.top,
            "w": frame.image.width,
            "h": frame.image.height,
        },
        "sourceSize": {"w": frame.source_width, "h": frame.source_height},
    }


def texture_packer_json(atlas: Image.Image, placements: list[Placement], image_name: str) -> dict[str, object]:
    """TexturePacker style JSON, understood by most 2D engines and tools."""
    return {
        "frames": {placement.name: _frame_entry(placement) for placement in placements},
        "meta": {
            "app": "Atlas Forge 0.1.0",
            "version": "1.0",
            "image": image_name,
            "format": "RGBA8888",
            "size": {"w": atlas.width, "h": atlas.height},
            "scale": "1",
        },
    }


def phaser_json(atlas: Image.Image, placements: list[Placement], image_name: str) -> dict[str, object]:
    """Phaser 3 atlas format (frames as a list keyed by filename)."""
    frames = []
    for placement in placements:
        entry = _frame_entry(placement)
        entry["filename"] = placement.name
        frames.append(entry)
    return {
        "frames": frames,
        "textures": [
            {
                "image": image_name,
                "format": "RGBA8888",
                "size": {"w": atlas.width, "h": atlas.height},
                "scale": 1,
            }
        ],
    }


def godot_sprite_frames(atlas: Image.Image, placements: list[Placement], res_path: str, animation: str = "default") -> str:
    """Godot 4 SpriteFrames resource pointing at AtlasTexture regions."""
    if atlas.width <= 0 or atlas.height <= 0:
        raise ValueError("atlas has no size")
    lines = [
        '[gd_resource type="SpriteFrames" load_steps=%d format=3]' % (len(placements) + 2),
        "",
        f'[ext_resource type="Texture2D" path="{res_path}" id="1_atlas"]',
        "",
    ]
    for index, placement in enumerate(placements, start=1):
        frame = placement.frame
        lines.extend(
            [
                f'[sub_resource type="AtlasTexture" id="AtlasTexture_{index}"]',
                'atlas = ExtResource("1_atlas")',
                f"region = Rect2({placement.x}, {placement.y}, {frame.image.width}, {frame.image.height})",
                "",
            ]
        )
    lines.append("[resource]")
    lines.append(f'animations = {{ "{animation}": {{')
    lines.append('"frames": [')
    for index in range(1, len(placements) + 1):
        lines.append(
            '{\n"duration": 1.0,\n"texture": SubResource("AtlasTexture_%d")\n},' % index
        )
    lines.append('],')
    lines.append('"loop": true,')
    lines.append('"name": &"%s",' % animation)
    lines.append('"speed": 5.0')
    lines.append("} }")
    return "\n".join(lines) + "\n"


def write_outputs(
    out_dir: Path,
    atlas: Image.Image,
    placements: list[Placement],
    formats: list[str],
    stem: str = "atlas",
    animation: str = "default",
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    image_name = f"{stem}.png"
    image_path = out_dir / image_name
    atlas.save(image_path)
    written: dict[str, Path] = {"image": image_path}

    if "json" in formats:
        path = out_dir / f"{stem}.json"
        path.write_text(json.dumps(texture_packer_json(atlas, placements, image_name), indent=2), encoding="utf-8")
        written["json"] = path
    if "phaser" in formats:
        path = out_dir / f"{stem}.phaser.json"
        path.write_text(json.dumps(phaser_json(atlas, placements, image_name), indent=2), encoding="utf-8")
        written["phaser"] = path
    if "godot" in formats:
        path = out_dir / f"{stem}_frames.tres"
        path.write_text(godot_sprite_frames(atlas, placements, f"res://{image_name}", animation), encoding="utf-8")
        written["godot"] = path
    return written
