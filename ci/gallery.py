#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a transparent, lossless catalogue contact sheet from checked previews.

Every watch face is listed once using its first (primary) style tag. Style
order comes from catalog.json, ID order is alphabetical within each style.
No names, backgrounds, mockups or unrelated artwork are drawn on the sheet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import re
import tempfile
from typing import Iterable

from PIL import Image, ImageChops, ImageDraw, features

MAX_WEBP_SIDE = 16_383
MAX_PIXELS = 80_000_000
MAX_FACES = 256
ID = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")


@dataclass(frozen=True)
class Face:
    id: str
    style: str
    preview: Path
    width: int
    height: int
    digest: str


def checked_file(root: Path, relative: str) -> Path:
    """Accept only an existing regular file inside the generated source tree."""
    path = PurePosixPath(relative)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in relative:
        raise ValueError(f"Unsafe input path: {relative!r}")
    result = root
    for name in path.parts:
        result = result / name
        if result.is_symlink():
            raise ValueError(f"Symlink input is not allowed: {relative}")
    if not result.is_file() or not result.resolve().is_relative_to(root):
        raise ValueError(f"Missing input file: {relative}")
    return result


def read_json(root: Path, relative: str) -> dict:
    return json.loads(checked_file(root, relative).read_text(encoding="utf-8"))


def read_catalogue(source: Path) -> tuple[list[str], list[Face]]:
    source = source.resolve(strict=True)
    catalog = read_json(source, "catalog.json")
    if catalog.get("schema_version") != 1:
        raise ValueError("Unsupported catalogue schema")
    style_order = [x["id"] for x in catalog["style_groups"]]
    if not style_order or len(set(style_order)) != len(style_order) or not all(
        isinstance(x, str) and ID.fullmatch(x) for x in style_order
    ):
        raise ValueError("Invalid or duplicate style IDs")
    records = catalog["faces"]
    if not 1 <= len(records) <= MAX_FACES:
        raise ValueError(f"Expected between 1 and {MAX_FACES} catalogue faces")
    faces = []
    seen_ids: set[str] = set()
    seen_metadata: set[Path] = set()
    seen_previews: set[Path] = set()
    for row in records:
        face_id = row["id"]
        if (
            row.get("kind") != "watchface"
            or not isinstance(face_id, str)
            or not ID.fullmatch(face_id)
            or face_id in seen_ids
        ):
            raise ValueError(f"Invalid or duplicate watch face ID: {face_id}")
        styles = row.get("styles")
        if (
            not isinstance(styles, list)
            or not styles
            or len(set(styles)) != len(styles)
            or any(style not in style_order for style in styles)
        ):
            raise ValueError(f"Missing or unrecognized style for {face_id}")
        metadata_path = checked_file(source, row["metadata"])
        if metadata_path.name != "face.json" or metadata_path in seen_metadata:
            raise ValueError(f"Invalid or duplicate metadata for {face_id}")
        face_dir = metadata_path.parent.resolve()
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("id") != face_id or metadata.get("kind") != "watchface":
            raise ValueError(f"Metadata ID or kind mismatch: {face_id}")
        preview_relative = metadata["files"]["picker_preview"]
        preview = checked_file(face_dir, preview_relative)
        if preview in seen_previews or preview.suffix.lower() != ".png":
            raise ValueError(f"Invalid or duplicate picker preview for {face_id}")
        manifest = read_json(face_dir, "generated-assets.json")
        matching = [
            record for record in manifest["files"]
            if record["path"] == preview_relative
        ]
        if manifest.get("schema") != 1 or len(matching) != 1:
            raise ValueError(f"Missing or ambiguous generated preview record: {face_id}")
        record = matching[0]
        width, height = record["width"], record["height"]
        digest = record.get("rgba_sha256")
        if (
            type(width) is not int
            or type(height) is not int
            or not 16 <= width == height <= 2_048
            or not isinstance(digest, str)
            or not re.fullmatch(r"[a-f0-9]{64}", digest)
        ):
            raise ValueError(f"Unsupported preview size or pixel manifest: {face_id}")
        faces.append(Face(face_id, styles[0], preview, width, height, digest))
        seen_ids.add(face_id)
        seen_metadata.add(metadata_path)
        seen_previews.add(preview)
    return style_order, faces


def build_rows(
    style_order: Iterable[str], faces: Iterable[Face], columns: int
) -> list[list[Face]]:
    groups: dict[str, list[Face]] = {style: [] for style in style_order}
    for face in faces:
        groups[face.style].append(face)
    rows = []
    for group in groups.values():
        ordered = sorted(group, key=lambda face: face.id)
        rows.extend(
            ordered[start:start + columns]
            for start in range(0, len(ordered), columns)
        )
    return rows


def dial_mask(diameter: int) -> Image.Image:
    # Coverage antialiasing without ringing outside the silhouette. Min with
    # the original source alpha avoids double-antialiasing existing round art.
    scale = 8
    size = diameter * scale
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    return mask.resize((diameter, diameter), Image.Resampling.BOX)


def read_dial(face: Face, diameter: int, mask: Image.Image) -> Image.Image:
    with Image.open(face.preview) as source:
        if (
            source.format != "PNG"
            or source.size != (face.width, face.height)
            or getattr(source, "n_frames", 1) != 1
        ):
            raise ValueError(f"Invalid picker PNG: {face.id}")
        image = source.convert("RGBA")
    if hashlib.sha256(image.tobytes()).hexdigest() != face.digest:
        raise ValueError(f"Picker RGBA digest mismatch: {face.id}")
    if image.size != (diameter, diameter):
        image = image.resize((diameter, diameter), Image.Resampling.LANCZOS)
    alpha = ImageChops.darker(image.getchannel("A"), mask)
    if alpha.getextrema() != (0, 255) or alpha.getpixel((diameter // 2, diameter // 2)) != 255:
        raise ValueError(f"Picker must retain an opaque dial center: {face.id}")
    image.putalpha(alpha)
    # Normalize only completely invisible RGB bytes for lossless WebP
    # round-trip across codecs. Visible dial RGB values are not changed.
    clear = alpha.point(lambda a: 255 if a == 0 else 0)
    image.paste((0, 0, 0, 0), mask=clear)
    return image


def render_sheet(
    source: Path,
    diameter: int = 480,
    columns: int = 10,
    gap: int = 32,
    row_gap: int = 48,
    margin: int = 48,
) -> tuple[Image.Image, list[list[Face]]]:
    if not 32 <= diameter <= 1024 or not 1 <= columns <= 32:
        raise ValueError("Invalid diameter or column count")
    if any(not 0 <= value <= 1024 for value in (gap, row_gap, margin)):
        raise ValueError("Invalid gallery spacing")
    style_order, faces = read_catalogue(source)
    rows = build_rows(style_order, faces, columns)
    def row_width(count: int) -> int:
        return count * diameter + (count - 1) * gap
    width = row_width(max(len(row) for row in rows)) + margin * 2
    height = len(rows) * diameter + (len(rows) - 1) * row_gap + margin * 2
    if max(width, height) > MAX_WEBP_SIDE or width * height > MAX_PIXELS:
        raise ValueError("WebP dimension or pixel limit exceeded; lower --diameter")
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    mask = dial_mask(diameter)
    for index, row in enumerate(rows):
        x = (width - row_width(len(row))) // 2
        y = margin + index * (diameter + row_gap)
        for face in row:
            # Paste directly, rather than blending alpha against itself.
            sheet.paste(read_dial(face, diameter, mask), (x, y))
            x += diameter + gap
    return sheet, rows


def save_webp(sheet: Image.Image, output: Path) -> bool:
    """Verify exact decoded RGBA and replace atomically only if bytes changed."""
    if output.suffix.lower() != ".webp":
        raise ValueError("Gallery file must use the .webp extension")
    if not features.check("webp"):
        raise RuntimeError("This Pillow build has no WebP encoder")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise ValueError("Gallery output must be a regular file")
    temporary = tempfile.NamedTemporaryFile(
        dir=output.parent, prefix=".gallery-", suffix=".webp", delete=False
    )
    temp = Path(temporary.name)
    temporary.close()
    try:
        sheet.save(temp, format="WEBP", lossless=True, quality=100, method=6, exact=True)
        with Image.open(temp) as decoded:
            if (
                decoded.format != "WEBP"
                or decoded.size != sheet.size
                or getattr(decoded, "n_frames", 1) != 1
                or ImageChops.difference(decoded.convert("RGBA"), sheet).getbbox(alpha_only=False)
            ):
                raise RuntimeError("Lossless WebP RGBA round-trip check failed")
        if output.is_file():
            with output.open("rb") as current, temp.open("rb") as candidate:
                if hashlib.file_digest(current, "sha256").digest() == hashlib.file_digest(candidate, "sha256").digest():
                    return False
        temp.chmod(0o644)
        os.replace(temp, output)
        return True
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="regenerated Wear-Collection-Source tree")
    parser.add_argument("output", type=Path, help="destination gallery.webp")
    parser.add_argument("--diameter", type=int, default=480)
    parser.add_argument("--columns", type=int, default=10)
    args = parser.parse_args()
    sheet, rows = render_sheet(args.source, args.diameter, args.columns)
    changed = save_webp(sheet, args.output)
    for row in rows:
        print(f"{row[0].style}: {', '.join(face.id for face in row)}")
    print(
        f"{'Updated' if changed else 'Unchanged'} {args.output}: "
        f"{sum(map(len, rows))} faces, {sheet.width}x{sheet.height}, "
        f"{args.output.stat().st_size} bytes; exact RGBA WebP"
    )


if __name__ == "__main__":
    main()
