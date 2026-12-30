#!/usr/bin/env python3
"""Rebuild this face's generated assets in an isolated staging folder.

Only manifest-listed, checksum-verified outputs are installed. Existing WFF
XML, editor customization, source files and licensed font inputs are never
rewritten. No generated asset is used as a generation input.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "generated-assets.json").read_text())

def verify(path, record):
    if not path.is_file():
        raise RuntimeError(f"Missing generated asset: {record['path']}")
    if path.suffix == ".png":
        with Image.open(path) as image:
            rgba = image.convert("RGBA")
            actual = hashlib.sha256(rgba.tobytes()).hexdigest()
            if rgba.size != (record["width"], record["height"]) or actual != record["rgba_sha256"]:
                raise RuntimeError(f"RGBA checksum or size changed: {record['path']} ({rgba.size}, {actual})")
    elif hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise RuntimeError(f"Binary checksum changed: {record['path']}")

def execute(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, **kwargs)

def build(stage):
    d = stage / "res/drawable-nodpi"
    d.mkdir(parents=True)
    (stage / "res/raw").mkdir()
    (stage / "res/values").mkdir()
    (stage / "res/font").mkdir()
    (stage / "previews").mkdir()
    shutil.copytree(ROOT / "source", stage / "source", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (stage.parent / "tools").mkdir()
    shutil.copy2(ROOT.parent / "tools/normalize_wff.py", stage.parent / "tools/normalize_wff.py")
    shutil.copy2(ROOT.parent / "tools/batch_static_draws.py", stage.parent / "tools/batch_static_draws.py")
    if ROOT.name == "Loupe":
        env = dict(os.environ, SOURCE_DATE_EPOCH="1798440940")
        execute(sys.executable, stage / "source/fonts.py", stage, env=env)
        execute(sys.executable, stage / "source/generate.py", stage)
        execute("node", stage / "source/preview.cjs", stage)
        shutil.copyfile(stage / "previews/active.png", d / "preview.png")
        icons = list((stage / "source").glob("*.svg"))
    else:
        for font in (ROOT / "res/font").glob("*.ttf"):
            shutil.copyfile(font, stage / "res/font" / font.name)
        execute(sys.executable, stage / "source/generate.py", stage)
        icons = list((stage / "source/icons").glob("*.svg"))
    for icon in icons:
        # Material Symbols source is black; the baseline drawable is rendered
        # in white for runtime tinting, preserving exact alpha antialiasing.
        svg = stage / icon.name
        svg.write_text(icon.read_text().replace("<path ", '<path fill="white" '))
        execute("inkscape", svg, "--export-type=png", "--export-width=96",
                "--export-height=96", f"--export-filename={d / (icon.stem + '.png')}",
                "--export-background-opacity=0", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify-only", action="store_true", help="Verify generated assets without regenerating.")
    args = p.parse_args()
    if args.verify_only:
        for record in MANIFEST["files"]:
            verify(ROOT / record["path"], record)
        print(f"{ROOT.name}: verified {len(MANIFEST['files'])} generated assets")
        return
    with tempfile.TemporaryDirectory(prefix="wff-assets-") as temp:
        stage = Path(temp) / ROOT.name
        build(stage)
        for record in MANIFEST["files"]:
            verify(stage / record["path"], record)
        for record in MANIFEST["files"]:
            source, target = stage / record["path"], ROOT / record["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".generated.tmp")
            shutil.copyfile(source, temporary)
            os.replace(temporary, target)
    print(f"{ROOT.name}: regenerated and verified {len(MANIFEST['files'])} assets")

if __name__ == "__main__":
    main()
