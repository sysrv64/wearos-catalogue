#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One deterministic native label font, exactly the approved R2 axis instance.
The derivative font remains SIL OFL-1.1, not GPL."""
import hashlib
import sys
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

EXPECTED="a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba"
def generate(source,out):
    source=Path(source)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED:
        raise RuntimeError("Google Sans Flex source checksum differs")
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    font=TTFont(source,recalcTimestamp=False)
    instantiateVariableFont(font,{"opsz":22,"wght":620,"ROND":45,"wdth":100,"slnt":0},inplace=True)
    opts=subset.Options()
    opts.recalc_timestamp=False
    opts.name_IDs=["*"]
    opts.name_legacy=True
    opts.name_languages=["*"]
    sub=subset.Subsetter(options=opts)
    # Retain Latin/Greek/Cyrillic and punctuation where the upstream font has
    # coverage. Provider-owned names in other scripts use normal font fallback.
    sub.populate(unicodes=set(range(0x20,0x500))|set(range(0x2000,0x2070))|{0x2212})
    sub.subset(font)
    for record in font["name"].names:
        if record.nameID in (1,4,6,16,21):
            name="HeadroomText" if record.nameID==6 else "Headroom Text"
            record.string=name.encode(record.getEncoding(),errors="replace")
    font["head"].created=font["head"].modified=3881281808
    font.save(out/"headroom_text.ttf",reorderTables=True)
if __name__=="__main__":
    generate(sys.argv[1],sys.argv[2])
