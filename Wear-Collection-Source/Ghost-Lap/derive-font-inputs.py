#!/usr/bin/env python3
"""Derive exact Ghost Lap/Sunshift Quartet font subsets from official Google Sans Flex."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont

SOURCE_SHA = "a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba"
SUBSETS = [
    ("clock", 800, 125, 3881281892, "4c6685993a9fb5af7e952955ef1765eaec8f3261ec234617d3292c41b9bc27f0"),
    ("lower", 650, 100, 3881281888, "2119d2771f01b8b753d2e51b34cd822b05f7f37a115c08a1392fa7945a7f136d"),
]

def check(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"Font SHA-256 mismatch for {path.name}: {actual} != {expected}")

def derive(source, destination):
    source, destination = Path(source), Path(destination)
    check(source, SOURCE_SHA)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="quartet-fonts-") as temp:
        temp = Path(temp)
        for style, weight, width, modified, digest in SUBSETS:
            with TTFont(source, recalcTimestamp=False) as f:
                instantiateVariableFont(f, {"wght": weight, "wdth": width, "opsz": 18, "ROND": 10, "slnt": 0}, inplace=True)
                opts = subset.Options()
                opts.name_IDs = ["*"]
                sub = subset.Subsetter(options=opts)
                sub.populate(unicodes=list(range(32, 127)) + list(range(160, 256)))
                sub.subset(f)
                name = "Quartet q_" + style
                for record in f["name"].names:
                    value = {1: name, 2: "Regular", 3: name, 4: name, 6: "Quartetq" + style}.get(record.nameID)
                    if value is not None:
                        record.string = value.encode(record.getEncoding())
                f["head"].modified = modified
                output = temp / ("q_" + style + ".ttf")
                f.save(output)
                check(output, digest)
        for output in temp.iterdir():
            path = destination / output.name
            temporary = destination / (output.name + ".tmp")
            temporary.write_bytes(output.read_bytes())
            os.replace(temporary, path)
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Official Google Sans Flex master; always SHA-256 checked.")
    p.add_argument("destination", type=Path, help="Output font resource directory.")
    args = p.parse_args()
    derive(args.source, args.destination)

if __name__ == "__main__":
    main()
