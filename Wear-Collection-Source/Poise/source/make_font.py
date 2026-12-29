#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a renamed OFL derivative font from the original Poise digit master geometry."""
import json,sys
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
UPM=2100
def generate(src,dst):
    rows=json.loads(Path(src).read_text())
    glyphs={'.notdef':TTGlyphPen(None).glyph()}
    cmap={}
    for cp,svg in sorted(rows):
        name=f'uni{cp:04X}'
        p=TTGlyphPen(None)
        q=Cu2QuPen(p,max_err=.3,reverse_direction=False)
        parse_path(svg,TransformPen(q,(10,0,0,-10,0,UPM)))
        glyphs[name]=p.glyph();cmap[cp]=name
    fb=FontBuilder(UPM,isTTF=True)
    fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap)
    metrics={g:(1220,0) for g in glyphs}
    fb.setupGlyf(glyphs)
    # TrueType's left side bearing must match xMin so the pen origin and
    # original 5px inset match exactly in Android and Java host text layout.
    for name,g in glyphs.items():
        if name!='.notdef':
            g.recalcBounds(fb.font['glyf'])
            metrics[name]=(1220,g.xMin)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=UPM,descent=0,lineGap=0)
    fb.setupNameTable({
        'familyName':'Poise Drawn','styleName':'Regular',
        'uniqueFontIdentifier':'Wearhyst Poise Drawn 1.0',
        'fullName':'Poise Drawn','psName':'PoiseDrawn-Regular',
        'version':'Version 1.000',
        'copyright':'Copyright 2020 The Inter Project Authors; Wearhyst derivative 2026',
        'licenseDescription':'SIL Open Font License 1.1; renamed derivative of Inter',
        'licenseInfoURL':'https://openfontlicense.org/open-font-license-official-text/'
    })
    fb.setupOS2(sTypoAscender=UPM,sTypoDescender=0,sTypoLineGap=0,
                usWinAscent=UPM,usWinDescent=0,version=4,fsSelection=0xc0,sCapHeight=2000)
    fb.setupPost()
    fb.setupHead(unitsPerEm=UPM,created=3881520000,modified=3881520000)
    fb.font.recalcTimestamp=False
    dst=Path(dst);dst.parent.mkdir(parents=True,exist_ok=True);fb.save(dst)
    with TTFont(dst) as tt:
        assert len(tt.getBestCmap())==len(rows)
        assert tt['hhea'].ascent==UPM and tt['hhea'].descent==0
    print('Poise Drawn:',len(rows),'glyphs;',dst.stat().st_size,'bytes')
if __name__=='__main__':generate(*sys.argv[1:])
