#!/usr/bin/env python3
"""Regenerate this face's authored assets; never rewrite deployed XML, settings or manifests."""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent
FACE = "Downlink"
def verify(p, entry):
    if not p.is_file():
        raise RuntimeError(f"missing generated asset: {entry['path']}")
    if "rgba_sha256" in entry:
        with Image.open(p) as im:
            im = im.convert("RGBA")
            if im.size != (entry["width"], entry["height"]) or hashlib.sha256(im.tobytes()).hexdigest() != entry["rgba_sha256"]:
                raise RuntimeError(f"pixel drift: {entry['path']}")
    elif hashlib.sha256(p.read_bytes()).hexdigest() != entry["sha256"]:
        raise RuntimeError(f"binary drift: {entry['path']}")
def generate():
    plan=json.loads((ROOT/"generated-assets.json").read_text())
    entries=plan["files"]
    paths={e["path"] for e in entries}
    with tempfile.TemporaryDirectory(prefix=f"{FACE}-assets-") as scratch:
        dest=Path(scratch)/FACE
        def skip(folder, names):
            prefix=Path(folder).relative_to(ROOT)
            return [n for n in names if n in ("node_modules","__pycache__",".git","previews") or (prefix/n).as_posix() in paths]
        shutil.copytree(ROOT,dest,ignore=skip)
        # Node dependencies remain external to the generated output.
        local_module = ROOT/"source/node_modules" if FACE=="Passage" else ROOT/"node_modules"
        dest_module = dest/"source/node_modules" if FACE=="Passage" else dest/"node_modules"
        candidates=[local_module, ROOT/"node_modules",ROOT.parent/"node_modules"]
        for modules in candidates:
            if modules.is_dir():
                dest_module.symlink_to(modules,target_is_directory=True)
                break
        (dest/"res/drawable-nodpi").mkdir(parents=True,exist_ok=True)
        (dest/"res/font").mkdir(parents=True,exist_ok=True)
        (dest/"previews").mkdir()
        def run(*args):
            subprocess.run(args,cwd=dest,check=True)
        # Rasterize the licensed SVG icon sources using the original 96-pixel alpha mask recipe.
        symbols=dest/"source/material-symbols"
        icon_temp=Path(scratch)/"icon.png"
        for svg in sorted(symbols.glob("*.svg")):
            run("inkscape",str(svg),"--export-type=png",f"--export-filename={icon_temp}","--export-width=96","--export-height=96")
            with Image.open(icon_temp) as raw:
                im=Image.new("RGBA",raw.size,(255,255,255,0))
                im.putalpha(raw.convert("RGBA").getchannel("A"))
            path="source/material-symbols/"+svg.stem+".png"
            if path in paths:
                im.save(dest/path)
            if svg.stem=="monitoring":
                im.save(dest/"res/drawable-nodpi/metric_monitoring.png")
        if FACE=="Downlink":
            run("node","source/wff_layers.js")
            run(sys.executable,"source/make_font.py")
            # Original font creation timestamp is fixed so its binary is reproducible.
            from fontTools.ttLib import TTFont
            f=dest/"res/font/terminal.ttf"
            font=TTFont(f,recalcTimestamp=False)
            font["head"].created=font["head"].modified=3881281808
            font.save(f)
            run(sys.executable,"source/custom_assets.py")
        elif FACE=="Pli":
            run("node","source/wff_layers.js")
            run(sys.executable,"source/folds.py")
            run(sys.executable,"source/custom_assets.py")
        else:
            run("node","source/wff_assets.cjs")
            run(sys.executable,"source/trim.py")
        # The source preview renderer produces the actual installed picker image.
        # Other previews and temporary geometry bounds stay in scratch.
        run(sys.executable,"source/previews.py")
        # Verify everything before publishing any output.
        for entry in entries:
            verify(dest/entry["path"],entry)
        for entry in entries:
            target=ROOT/entry["path"]
            target.parent.mkdir(parents=True,exist_ok=True)
            tmp=target.with_name(target.name+".asset-tmp")
            shutil.copyfile(dest/entry["path"],tmp)
            os.replace(tmp,target)
        print(f"{FACE}: verified {len(entries)} regenerated assets")
if __name__=="__main__":
    generate()
