#!/usr/bin/env python3
"""Recreate exactly this watch face's verified generated Android raster assets."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from PIL import Image

FACE = "Mitosis"
ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "generated-assets.json"


def digest(path):
    with Image.open(path) as image:
        pixels = image.convert("RGBA")
        return pixels.width, pixels.height, hashlib.sha256(pixels.tobytes()).hexdigest()


def read_manifest():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not data.get("files"):
        raise ValueError("Unsupported/empty generated asset manifest")
    paths = set()
    entries = []
    for entry in data["files"]:
        rel = PurePosixPath(entry["path"])
        if (rel.is_absolute() or ".." in rel.parts or not (
                    (len(rel.parts) == 3 and rel.parts[:2] == ("res", "drawable-nodpi")
                     and re.fullmatch(r"[a-z0-9_]+\.png", rel.name))
                    or (len(rel.parts) == 4 and rel.parts[:3] == ("source", "reference", "symbols")
                        and rel.name in ("monitoring.png", "cloud.png", "directions_walk.png")))
                or rel.as_posix() in paths):
            raise ValueError(f"Unsafe or duplicate asset path: {rel}")
        if not re.fullmatch(r"[0-9a-f]{64}", entry["rgba_sha256"]):
            raise ValueError(f"Invalid SHA-256: {rel}")
        paths.add(rel.as_posix())
        entries.append((rel, entry))
    return entries


def check(path, entry):
    if not path.is_file():
        raise RuntimeError(f"Generated asset missing: {entry['path']}")
    expected = (entry["width"], entry["height"], entry["rgba_sha256"])
    got = digest(path)
    if got != expected:
        raise RuntimeError(
            f"Raster mismatch {entry['path']}: expected {expected}, got {got}. "
            "Check the pinned renderer environment; no mismatching outputs are installed."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true",
                        help="Check the generated resources already present without rendering")
    args = parser.parse_args()
    entries = read_manifest()
    if args.verify_only:
        for rel, entry in entries:
            check(ROOT / rel, entry)
        print(f"{FACE}: verified {len(entries)} generated PNGs")
        return
    # The legacy full-face generator emits its own XML, previews and metadata.
    # Only verified manifest-listed raster outputs are copied into the real project.
    with tempfile.TemporaryDirectory(prefix=f"wear-{FACE.lower()}-") as tmp:
        tmp_path = Path(tmp)
        # Recreate licensed upstream symbol masks from their original SVGs before the
        # outline generator runs. The temporary reference tree keeps tracked inputs intact.
        ref = tmp_path / "reference"
        shutil.copytree(ROOT / "source/reference", ref)
        for rel, entry in entries:
            if rel.parts[:3] != ("source", "reference", "symbols"):
                continue
            dest = ref / "symbols" / rel.name
            svg = dest.with_suffix(".svg")
            if not svg.is_file():
                raise RuntimeError(f"Missing original symbol SVG: {svg}")
            raw = tmp_path / ("inkscape-" + rel.name)
            subprocess.run(["inkscape", str(svg), "--export-type=png",
                            f"--export-width={entry['width']}", f"--export-height={entry['height']}",
                            f"--export-filename={raw}"], cwd=tmp_path, check=True,
                           stdout=subprocess.DEVNULL)
            with Image.open(raw) as rendered:
                rgba = rendered.convert("RGBA")
                white = Image.new("RGBA", rgba.size, (255, 255, 255, 0))
                white.putalpha(rgba.getchannel("A"))
                white.save(dest, optimize=True)
            check(dest, entry)
        subprocess.run(
            [sys.executable, str(ROOT / "source/generate.py"),
             "--reference", str(ref),
             "--face", FACE, "--output", str(tmp_path)],
            cwd=tmp_path, check=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        )
        generated = tmp_path / FACE
        for rel, entry in entries:
            check(generated / rel, entry)
        # Validate all output hashes before touching the repository. Each install is atomic.
        for rel, entry in entries:
            dest = ROOT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.resolve().is_relative_to(ROOT):
                raise RuntimeError(f"Unsafe generated resource destination: {dest}")
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".asset-", delete=False) as stream:
                staged = Path(stream.name)
            try:
                shutil.copyfile(generated / rel, staged)
                staged.chmod(0o644)
                os.replace(staged, dest)
            finally:
                if staged.exists():
                    staged.unlink()
        for rel, entry in entries:
            check(ROOT / rel, entry)
    print(f"{FACE}: generated and verified {len(entries)} PNGs; WFF XML and project metadata untouched")


if __name__ == "__main__":
    main()
