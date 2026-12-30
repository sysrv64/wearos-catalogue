#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build deterministic native fonts; all derivatives remain under OFL."""
import hashlib
import sys
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

EXPECTED = "a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba"
AXES = {
    "text": (562,22,98,35),
    "main": (551,66,99,52),
    "strong": (718,34,100,60),
}
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 %:°−+'-—?./!"
def generate(source, out):
    source = Path(source)
    if hashlib.sha256(source.read_bytes()).hexdigest() != EXPECTED:
        raise RuntimeError("Google Sans Flex source checksum differs")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for key, (wght, opsz, wdth, rond) in AXES.items():
        font = TTFont(source, recalcTimestamp=False)
        font = instantiateVariableFont(font,
            {"opsz":opsz,"wght":wght,"ROND":rond,"wdth":wdth,"slnt":0},
            inplace=True)
        opts = subset.Options()
        opts.recalc_timestamp = False
        opts.name_IDs = ["*"]
        opts.name_legacy = True
        opts.name_languages = ["*"]
        sub = subset.Subsetter(options=opts)
        sub.populate(text=CHARS)
        sub.subset(font)
        renamed = "Axial " + key.capitalize()
        for record in font["name"].names:
            if record.nameID in (1,4,6,16,21):
                val = renamed.replace(" ","") if record.nameID == 6 else renamed
                record.string = val.encode(record.getEncoding(),errors="replace")
        font["head"].created = font["head"].modified = 3881281808
        font.save(out/f"ax_{key}.ttf",reorderTables=True)
if __name__ == "__main__":
    generate(sys.argv[1],sys.argv[2])
