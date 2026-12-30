#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Derive the approved Google Sans Flex variants from the pinned catalogue input."""
import hashlib
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset

PIN = "a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba"
font_path = Path(sys.argv[1])
target = Path(sys.argv[2])
target.mkdir(parents=True, exist_ok=True)
if hashlib.sha256(font_path.read_bytes()).hexdigest() != PIN:
    raise ValueError("Unexpected Google Sans Flex input")

for name, axes, chars, tracking in [
    ("waymark_text", {"opsz":22,"wght":562,"ROND":35,"wdth":98,"slnt":0}, None, 0),
    ("waymark_strong", {"opsz":45,"wght":659,"ROND":45,"wdth":100,"slnt":0}, "0123456789:−+.-m%—", -75),
]:
    face = instantiateVariableFont(TTFont(font_path, recalcTimestamp=False), axes, inplace=True)
    if chars is not None:
        opts = subset.Options()
        opts.recalc_timestamp = False
        opts.name_IDs = ['*']
        sub = subset.Subsetter(options=opts)
        sub.populate(text=chars)
        sub.subset(face)
    # Custom family identifiers avoid implying Google sponsorship.
    family = "Waymark " + ("Text" if name.endswith("text") else "Strong")
    for name_id, label in [(1,family),(2,"Regular"),(3,family+" 1.0"),(4,family),
                            (6,family.replace(" ","")+"-Regular"),(16,family),(17,"Regular")]:
        for rec in list(face["name"].names):
            if rec.nameID == name_id:
                face["name"].removeNames(nameID=name_id,platformID=rec.platformID,platEncID=rec.platEncID,langID=rec.langID)
        face["name"].setName(label,name_id,3,1,0x409)
    if tracking:
        for glyph, (width, lsb) in face["hmtx"].metrics.items():
            if glyph not in (".notdef",".null"):
                face["hmtx"].metrics[glyph] = (max(0,width+tracking),lsb)
    face["head"].created = face["head"].modified = 3976214400
    face.save(target/(name+".ttf"),reorderTables=True)
