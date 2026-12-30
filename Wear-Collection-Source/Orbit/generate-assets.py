#!/usr/bin/env python3
"""Rebuild this face's authored PNGs and subset fonts, verifying exact output.

Run from any working directory. The collection's pinned Node dependency must
already be installed with npm ci at the collection root. All rendering and
font derivation are isolated in a temporary directory: the final WFF XML,
strings, manifest, metadata, legal notices and source files are never edited.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image
from fontTools import subset, version as fonttools_version
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FACE = Path(__file__).resolve().parent
ROOT = FACE.parent
MANIFEST = FACE / "generated-assets.json"
# The same original axes, coverage, renamed family and historical fixed
# head.modified values as the original tools/fonts.py derivation. The latter
# eliminate machine/time-dependent font metadata; no binary font data is baked
# into this generator. The upstream variable OFL font remains an input.
STYLES = {
    "soft": (650, 109, 78, 68, 3881151346),
    "clock": (575, 98, 70, 38, 3881151347),
    "lower": (620, 100, 25, 35, 3881151347),
    "tiny": (630, 103, 18, 20, 3881151348),
    "night": (310, 98, 70, 28, 3881151349),
}
TEXT = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ%:-"
SHARED = ("face.js", "hands.js", "shapes.js", "data-panel.js",
          "proof.js", "xml.js", "outlines.json", "normalize_wff.py")
JS = """
const requested=process.argv[1];
if(require("@resvg/resvg-js/package.json").version!=="2.6.2")
  throw Error("Install pinned @resvg/resvg-js 2.6.2 using npm ci at collection root.");
const f=require("./"+requested+"/face").make();
if(f.name!==requested) throw Error("Face name mismatch");
const {xml}=require("./tools/xml"),{paint,png}=require("./tools/proof");
xml(f);
png(requested+"/res/drawable-nodpi/preview",paint(f,{"date": [2026, 9, 15], "data": {"HEART_RATE": 60, "STEP_COUNT": 3121, "BATTERY_PERCENT": 74, "WEATHER.TEMPERATURE": -1}}),480);
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files():
    metadata = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if metadata.get("schema") != 1 or not isinstance(metadata.get("files"), list):
        raise ValueError("Unsupported generated-assets.json schema")
    seen = set()
    for item in metadata["files"]:
        rel = Path(item["path"])
        if rel.is_absolute() or ".." in rel.parts or len(rel.parts) != 3:
            raise ValueError(f"Unsafe generated path: {rel}")
        if rel.parts[:2] not in (("res", "drawable-nodpi"), ("res", "font")):
            raise ValueError(f"Unexpected generated resource: {rel}")
        if rel in seen:
            raise ValueError(f"Duplicate generated path: {rel}")
        seen.add(rel)
        yield rel, item


def check(path, item):
    if not path.is_file():
        raise FileNotFoundError(f"Missing generated resource: {path}")
    if path.suffix.lower() == ".png":
        with Image.open(path) as image:
            image = image.convert("RGBA")
            size = (item["width"], item["height"])
            if image.size != size or sha(image.tobytes()) != item["rgba_sha256"]:
                raise ValueError(f"Generated RGBA pixels differ from the reviewed baseline: {path}")
    elif sha(path.read_bytes()) != item["sha256"]:
        raise ValueError(f"Generated binary differs from the reviewed baseline: {path}")


def derive_fonts(dst):
    if fonttools_version != "4.61.1":
        raise RuntimeError("Install fonttools==4.61.1 for byte-identical fonts")
    source = ROOT / "fonts" / "GoogleSansFlex.ttf"
    for style, (weight, width, optical, radius, timestamp) in STYLES.items():
        font = TTFont(source, recalcTimestamp=False)
        try:
            sub = subset.Subsetter()
            sub.populate(text=TEXT + " .–")
            sub.subset(font)
            instantiateVariableFont(font, {"wght": weight, "wdth": width,
                                            "opsz": optical, "ROND": radius,
                                            "slnt": 0}, inplace=True)
            name = "Quartet " + style.capitalize()
            for record in font["name"].names:
                replacement = {
                    1: name, 2: "Regular", 3: name + " Regular 1.0",
                    4: name + " Regular", 6: name.replace(" ", "") + "-Regular",
                    16: name, 17: "Regular", 25: name.replace(" ", "")
                }.get(record.nameID)
                if replacement:
                    record.string = replacement.encode(record.getEncoding())
            font["OS/2"].usWeightClass = 400
            font["head"].modified = timestamp
            font.save(dst / f"q_{style}.ttf")
        finally:
            font.close()


def generate(entries):
    with tempfile.TemporaryDirectory(prefix=f"wear-{FACE.name.lower()}-") as tmp:
        work = Path(tmp)
        (work / "tools").mkdir()
        for name in SHARED:
            shutil.copy2(ROOT / "tools" / name, work / "tools" / name)
        shutil.copytree(ROOT / "tools" / "material-symbols",
                        work / "tools" / "material-symbols")
        generated = work / FACE.name
        for subdir in ("drawable-nodpi", "raw", "values", "font"):
            (generated / "res" / subdir).mkdir(parents=True, exist_ok=True)
        shutil.copy2(FACE / "face.js", generated / "face.js")
        env = os.environ.copy()
        env["NODE_PATH"] = os.pathsep.join(
            p for p in (str(ROOT / "node_modules"), env.get("NODE_PATH", "")) if p
        )
        subprocess.run(["node", "-e", JS, FACE.name], cwd=work, env=env, check=True)
        derive_fonts(generated / "res" / "font")
        # Fail before touching any source path if even one generated resource
        # differs. Existing modified resources are not overwritten silently.
        for rel, item in entries:
            check(generated / rel, item)
            if (FACE / rel).exists():
                check(FACE / rel, item)
        for rel, item in entries:
            dest = FACE / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                with tempfile.NamedTemporaryFile(prefix=".asset-", dir=dest.parent,
                                                 delete=False) as stream:
                    pending = Path(stream.name)
                try:
                    shutil.copyfile(generated / rel, pending)
                    os.replace(pending, dest)
                finally:
                    pending.unlink(missing_ok=True)
            check(dest, item)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true",
                        help="Check already generated files without rendering")
    args = parser.parse_args()
    entries = list(files())
    if not entries:
        raise ValueError("Manifest contains no generated assets")
    if args.verify_only:
        for rel, item in entries:
            check(FACE / rel, item)
    else:
        generate(entries)
    print(f"{FACE.name}: verified {len(entries)} generated assets against manifest")


if __name__ == "__main__":
    main()
