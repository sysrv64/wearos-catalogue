#!/usr/bin/env python3
"""Derive the exact historical Quartet Lower static font from public GSF 5.000.

Usage: python3 derive-q-lower.py MASTER_GOOGLE_SANS_FLEX.ttf DESTINATION.ttf
Requires fonttools==4.61.1. A modified or wrong downloaded font fails closed.
"""
from pathlib import Path
import argparse
import hashlib
import os
import tempfile
from fontTools import subset, version as fonttools_version
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

MASTER_SHA256 = "a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba"
LOWER_SHA256 = "0c125712917057765b33e451a3585e4c3847561c4a01731a5605edba6d5184e1"
TEXT = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ%:- .–"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def derive(source, destination):
    if fonttools_version != "4.61.1":
        raise RuntimeError("Install fonttools==4.61.1 for exact binary reproduction")
    if digest(source) != MASTER_SHA256:
        raise ValueError("Google Sans Flex source SHA256 differs from pinned upstream")
    if destination.exists():
        if digest(destination) != LOWER_SHA256:
            raise ValueError("Existing destination differs from the expected generated binary")
        print("Verified existing", destination)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix=".q-lower-", dir=destination.parent, delete=False) as f:
        pending = Path(f.name)
    try:
        font = TTFont(source, recalcTimestamp=False)
        try:
            sub = subset.Subsetter()
            sub.populate(text=TEXT)
            sub.subset(font)
            instantiateVariableFont(font, {"wght": 620, "wdth": 100, "opsz": 25,
                                            "ROND": 35, "slnt": 0}, inplace=True)
            name = "Quartet Lower"
            names = {1:name,2:"Regular",3:name+" Regular 1.0",4:name+" Regular",
                     6:name.replace(" ","")+"-Regular",16:name,17:"Regular",25:name.replace(" ","")}
            for record in font["name"].names:
                target = names.get(record.nameID)
                if target:
                    record.string = target.encode(record.getEncoding())
            font["OS/2"].usWeightClass = 400
            # Historical pinned timestamp, OpenType epoch (1904-01-01).
            font["head"].modified = 3881151347
            font.save(pending)
        finally:
            font.close()
        if digest(pending) != LOWER_SHA256:
            raise ValueError("Derived font binary differs from reviewed Mitosis reference")
        os.replace(pending, destination)
    finally:
        pending.unlink(missing_ok=True)
    print("Verified generated", destination, LOWER_SHA256)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    derive(args.source, args.destination)
