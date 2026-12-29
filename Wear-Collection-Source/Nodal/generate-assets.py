#!/usr/bin/env python3
"""Regenerate and verify authored runtime assets while leaving canonical WFF XML untouched."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "generated-assets.json"

def image_record(path):
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        return {"width": rgba.width, "height": rgba.height,
                "rgba_sha256": hashlib.sha256(rgba.tobytes()).hexdigest()}

def make_icons(tmp):
    icons = tmp / "source" / "icons"
    for output_name, svg_name in (("data_generic","monitoring"), ("battery_full","battery_full"), ("thermostat","thermostat")):
        raw = tmp / ("raster-" + output_name + ".png")
        subprocess.run(["inkscape",str(icons / (svg_name+".svg")),"--export-width=96","--export-height=96","--export-filename="+str(raw)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        with Image.open(raw) as img:
            image = Image.new("RGBA", (96,96), (255,255,255,0))
            image.putalpha(img.convert("RGBA").getchannel("A"))
            image.save(icons / (output_name+".png"),optimize=True)

def render(work):
    # Existing code does emit its own XML and host-only previews; keep that
    # output isolated so the canonical editor/data XML can never be overwritten.
    shutil.copytree(ROOT/"source",work/"source")
    for d in ("res/drawable-nodpi","res/raw","res/xml","res/values","previews"):
        (work/d).mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/"res/xml/watch_face_info.xml",work/"res/xml/watch_face_info.xml")
    make_icons(work)
    subprocess.run([sys.executable,str(work/"source/generate.py")],cwd=work,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify-only",action="store_true",help="Render into a temporary folder and verify without writing outputs")
    args=p.parse_args()
    manifest=json.loads(MANIFEST.read_text())
    entries=manifest["files"]
    with tempfile.TemporaryDirectory(prefix="wear-assets-") as td:
        work=Path(td)
        render(work)
        for e in entries:
            rel=Path(e["path"])
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError(f"Unsafe asset path: {rel}")
            actual=image_record(work/rel)
            expected={k:e[k] for k in ("width","height","rgba_sha256")}
            if actual!=expected:
                raise RuntimeError(f"Render drift: {rel}; expected {expected}, got {actual}")
        if not args.verify_only:
            for e in entries:
                rel=Path(e["path"])
                target=ROOT/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists() and image_record(target)==image_record(work/rel):
                    continue
                with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
                    temp=Path(f.name)
                shutil.copyfile(work/rel,temp)
                temp.replace(target)
        print(f"{ROOT.name}: {len(entries)} generated PNG assets verified (RGBA SHA-256).")

if __name__=="__main__":
    main()
