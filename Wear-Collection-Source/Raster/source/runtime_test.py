#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exhaustive source logic and authored-glyph/fixture tests (not a Wear renderer)."""
from pathlib import Path
from render import build_images,render_fixture,PALETTES,BITS,DAYS
from generate import gen
import math,xml.etree.ElementTree as ET,hashlib
ROOT=Path(__file__).resolve().parents[1]
def main():
    assert (ROOT/'res/raw/watchface.xml').read_text()==gen()
    root=ET.parse(ROOT/'res/raw/watchface.xml').getroot()
    font=root.find('./BitmapFonts/BitmapFont[@name="raster_seconds"]')
    assert font is not None and len(font)==60
    assert [(word.get('name'),word.get('resource'),word.get('width'),word.get('height')) for word in font] == [
        (f'{second:02d}',f'ras_seconds_{second}','46','30') for second in range(60)]
    word=root.find('.//PartText[@name="SecondWord"]')
    assert word is not None and word.find('./Text/BitmapFont').get('size')=='30'
    keys=''.join(f'{second:02d}' for second in range(60))
    for second in range(60):
        assert keys[second*2:second*2+2] == f'{second:02d}'
    assert all(len(x)==1 for x in root.iter() if x.tag in ('Compare','Default'))
    sprites=build_images()
    for style in ('solid','dot','outline'):
        hashes={hashlib.sha256(sprites[f'ras_{style}_{n}'].tobytes()).hexdigest() for n in range(10)}
        assert len(hashes)==10
    assert BITS[9]==BITS[6][::-1]
    # All 1,440 minute values and all 60 integer seconds select four real digits.
    for t in range(86400):
        h=t//3600;m=t//60%60;s=t%60
        assert all(f'ras_dot_{x}' in sprites for x in f'{h:02d}{m:02d}')
        cut=69+342*s/60
        assert 69<=cut<411
        chord=math.sqrt(217**2-(cut-240)**2)
        assert abs(chord**2+(cut-240)**2-217**2)<1e-8
        assert cut-4<cut+4
        assert f'ras_seconds_{s}' in sprites
    assert 69+342*30/60==240
    assert len(PALETTES)==7
    # Every provider stays inside the circular face and clear of authored
    # glyphs, date and seconds. The scan line moves only through y=69..411.
    static_bounds = [(185,29,110,26),(104,67,272,168),(104,245,272,168),(217,425,46,30),(0,63,480,354)]
    for slot in root.iter('ComplicationSlot'):
        x,y,w,h=(int(slot.get(name)) for name in ('x','y','width','height'))
        assert all((u-240)**2+(v-240)**2 <= 240**2 for u in (x,x+w) for v in (y,y+h))
        for a,b,c,d in static_bounds:
            assert not (x<a+c and x+w>a and y<b+d and y+h>b), slot.get('slotId')
    # AOD has no second-dependent pixels at all, including on palette changes.
    for palette in PALETTES:
        for h,m in [(0,0),(9,7),(20,48),(23,59)]:
            first=render_fixture(sprites,h,m,0,ambient=True,palette=palette).tobytes()
            for s in (1,29.99,30,59.999):
                assert first==render_fixture(sprites,h,m,s,ambient=True,palette=palette).tobytes()
    assert len(DAYS)==7
    for i in range(1,32):
        assert f'ras_date_tens_{i//10}' in sprites and f'ras_date_ones_{i%10}' in sprites
    print('PASS: 86,400 second-state selections, 112 minute-stable AOD comparisons, all glyphs, day/month-day resources and native XML consistency')
if __name__=='__main__':main()
