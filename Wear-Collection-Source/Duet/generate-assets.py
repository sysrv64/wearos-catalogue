#!/usr/bin/env python3
"""Regenerate only this watch face's declared runtime PNG assets.

The original WFF XML, Android manifest, editor defaults, source art and QA
proofs are never rewritten. Every output is rendered from the local source
geometry in a temporary directory and checked against the exact release
RGBA pixel manifest before replacing any build resource.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile

FACE = Path(__file__).resolve().parent
MANIFEST = FACE / "generated-assets.json"


def record(path: Path, relative: str) -> dict:
    from PIL import Image
    with Image.open(path) as image:
        if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
            raise ValueError(f"Expected one PNG frame: {relative}")
        rgba = image.convert("RGBA")
        return {"path": relative, "width": rgba.width, "height": rgba.height,
                "rgba_sha256": hashlib.sha256(rgba.tobytes()).hexdigest()}


def inventory(manifest: dict) -> dict[str, dict]:
    found = {}
    if manifest.get("schema") != 1:
        raise ValueError("Unsupported generated asset manifest")
    for row in manifest["files"]:
        name = row["path"]
        rel = PurePosixPath(name)
        if (rel.is_absolute() or ".." in rel.parts or len(rel.parts) != 3 or
                rel.parts[:2] != ("res", "drawable-nodpi") or rel.suffix != ".png"):
            raise ValueError(f"Invalid generated asset path {name}")
        if name in found:
            raise ValueError(f"Duplicate generated asset path {name}")
        found[name] = {k: row[k] for k in ("path", "width", "height", "rgba_sha256")}
    return found


def verify(root: Path, expected: dict[str, dict]) -> None:
    for name, target in expected.items():
        actual = record(root / name, name)
        if actual != target:
            raise RuntimeError(
                f"Generated RGBA mismatch for {name}\nExpected: {target}\nActual: {actual}\n"
                "Use the documented renderer dependencies. No output files were installed."
            )


def generate(stage: Path, name: str) -> set[str]:
    # Load the local authored geometry, not the bulk/visual-proof make()
    # entrypoint. Prevent __pycache__ artifacts in the distributed source.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("face_renderer", FACE / "source/generate.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Missing local renderer")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    drawdir = stage / "res/drawable-nodpi"
    drawdir.mkdir(parents=True)
    g.assets.clear()
    if name == "Shear":
        # Registers only this face's authored numeral/SVG masks. XML tree
        # stays in memory; no project files are rewritten.
        g.watchface_xml()
        for key, (w, h, body) in g.assets.items():
            ratio = 1 if key.startswith("fine_") else 2
            g.render(g.wrap(body, w, h), drawdir / (key + ".png"), w * ratio, h * ratio)
        # The original picker composites the freshly generated alpha masks.
        # Redirect only its image read path to the temporary directory.
        original_root = g.ROOT
        try:
            g.ROOT = stage
            picker = g.wrap(g.reference(asset_proof=True))
            g.render(picker, drawdir / "preview.png", 480, 480)
        finally:
            g.ROOT = original_root
    else:
        # The original source has a shared generator for three related faces.
        # Invoke only the selected face's own asset declarations and picker.
        if name not in g.CONFIG:
            raise ValueError(f"Unknown local face {name!r}")
        getattr(g, name.lower() + "_assets")()
        g.data_assets()
        for key, (w, h, body) in g.assets.items():
            g.render(g.wrap(body, w, h), drawdir / (key + ".png"), w, h)
        _, proof, demo_time, _ = g.CONFIG[name]
        picker = g.wrap(proof(*demo_time, **({"home_label": "LOC", "when": g.datetime(2026,6,14,10,34,0,tzinfo=g.ZoneInfo("Asia/Almaty"))} if name == "Duet" else {})), round_mask=True)
        g.render(picker, drawdir / "preview.png", 480, 480)
    return {p.relative_to(stage).as_posix() for p in drawdir.glob("*.png")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify installed generated resources without rendering")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected = inventory(manifest)
    name = json.loads((FACE / "face.json").read_text(encoding="utf-8"))["name"]
    if name != manifest["face"]:
        raise RuntimeError("Asset manifest belongs to a different face")
    if args.check:
        verify(FACE, expected)
        print(f"{name}: verified {len(expected)} exact RGBA runtime assets")
        return
    # Stage on the same filesystem, verify all files first, then install
    # only the manifest allowlist. Failure cannot overwrite WFF artwork.
    with tempfile.TemporaryDirectory(prefix=".asset-build-", dir=FACE) as tmp:
        stage = Path(tmp)
        actual = generate(stage, name)
        if actual != set(expected):
            raise RuntimeError(f"Unexpected generator inventory; missing: {set(expected)-actual}; "
                               f"undeclared: {actual-set(expected)}")
        verify(stage, expected)
        for name_path in sorted(expected):
            destination = FACE / name_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / name_path, destination)
    print(f"{name}: regenerated and verified {len(expected)} exact RGBA runtime assets")


if __name__ == "__main__":
    main()
