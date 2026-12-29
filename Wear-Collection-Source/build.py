#!/usr/bin/env python3
"""Rebuild resource-only APKs using each face’s declared WFF version."""
import argparse, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from normalize_wff import safe_parse, verify_tree
from wff_project import native_build_spec
HELPER = ROOT / "tools/wff_project.py"
LEGACY = {"Daylight", "Sling", "Folio", "Orbit"}
def main():
    sdk = Path(os.environ.get("ANDROID_HOME", os.environ.get("ANDROID_SDK_ROOT", "~/Android/Sdk"))).expanduser()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("faces", nargs="*", help="Folder names or catalog IDs; default all")
    p.add_argument("--tools", type=Path, default=sdk/"build-tools/36.0.0")
    p.add_argument("--android", type=Path, default=sdk/"platforms/android-36/android.jar")
    p.add_argument("--key", type=Path, default=Path.home()/".android/debug.keystore")
    p.add_argument("--out", type=Path, default=ROOT/"build")
    p.add_argument("--validator", type=Path, help="Official WFF XML validator JAR")
    p.add_argument("--memory", type=Path, help="Official WFF memory evaluator JAR")
    args = p.parse_args()
    catalog=json.loads((ROOT/"catalog.json").read_text())["faces"]
    lookup = {e["id"]:Path(e["metadata"]).parent.name for e in catalog}
    lookup.update({v:v for v in lookup.values()})
    selected = [lookup.get(x) for x in args.faces] if args.faces else list(dict.fromkeys(lookup.values()))
    if None in selected: p.error("Unknown face. See catalog.json for IDs.")
    args.out = args.out.resolve()
    common = ["--tools", str(args.tools.resolve()), "--android", str(args.android.resolve()), "--key", str(args.key.resolve())]
    if args.validator: common += ["--validator", str(args.validator.resolve())]
    if args.memory: common += ["--memory", str(args.memory.resolve())]
    if any((args.out/native_build_spec(ROOT/name)[1]).exists() for name in selected):
        p.error("Output already exists; choose an empty output directory.")
    args.out.mkdir(parents=True,exist_ok=True)
    for name in selected:
        folder=ROOT/name
        verify_tree(safe_parse((folder/"res/raw/watchface.xml").read_bytes()))
        generated=folder/"generated-assets.json"
        # Optimized build copies already contain exact-size resource variants.
        # Never regenerate PNGs into them; that would create duplicate Android resource IDs.
        if generated.is_file() and not (ROOT/"OPTIMIZATION.md").is_file():
            entries=json.loads(generated.read_text())["files"]
            if any(not (folder/e["path"]).is_file() for e in entries):
                print(f"Generating assets for {name}...",flush=True)
                subprocess.run([sys.executable,str(folder/"generate-assets.py")],cwd=ROOT,check=True)
        apk=args.out/native_build_spec(folder)[1]
        if name in LEGACY:
            cmd=[sys.executable,str(ROOT/"build-quartet.py"),name,*common,"--out",str(args.out)]
        else:
            cmd=[sys.executable,str(HELPER),"build",str(ROOT/name),*common,"--out",str(apk)]
        result=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        (args.out/(name+".build.log")).write_text(result.stdout)
        print(result.stdout,end="")
        if result.returncode: raise SystemExit(result.returncode)
    print(f"Built {len(selected)} APK(s) to {args.out}")
if __name__=="__main__": main()
