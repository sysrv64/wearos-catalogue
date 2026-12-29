"""Native-image digits from the original outline subsets, no external artwork.
Glyph cell advances are consistent, with original outline size and baseline.
The 4x upload-resolution mask is deterministic with the pinned asset pipeline.
"""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
P=Path(sys.argv[1])
D=P/'res/drawable-nodpi'
D.mkdir(parents=True,exist_ok=True)
# Same cap height / 2048 em as the original concept renderer.
EM=192
CAP=134
CELL={'code':113,'index':119}
for family,advance in CELL.items():
    font=ImageFont.truetype(str(P/'res/font'/f'turnpoint_{family}.ttf'),EM)
    for c in '0123456789:':
        label='colon' if c==':' else c
        width=50 if c==':' and family=='index' else advance
        im=Image.new('RGBA',(width,CAP+12),(255,255,255,0))
        draw=ImageDraw.Draw(im)
        # Center the proportional glyph within a stable digit cell.
        bounds=font.getbbox(c,anchor='ls')
        draw.text(((width-(bounds[2]-bounds[0]))/2-bounds[0],CAP+6),c,font=font,fill=(255,255,255,255),anchor='ls')
        im.save(D/f'tp_num_{family}_{label}.png',compress_level=9)
# AOD suffix uses the same custom code outlines and cap height.
font=ImageFont.truetype(str(P/'res/font/turnpoint_code.ttf'),EM)
# draw each letter explicitly to preserve the original monospaced advance.
im=Image.new('RGBA',(CELL['code']*4,CAP+12),(255,255,255,0))
d=ImageDraw.Draw(im)
for i,c in enumerate(' MIN'):
    d.text(((i+.5)*CELL['code'],CAP+6),c,font=font,fill=(255,255,255,255),anchor='ms')
im.save(D/'tp_num_code_min.png',compress_level=9)
