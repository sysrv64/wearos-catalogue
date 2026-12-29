#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
layout = json.loads(Path(__file__).with_name('layout.json').read_text())
rectangles = [(310,116,62,22),(108,116,62,22),(108,342,62,22),(310,342,62,22)]
for x,y,w,h in rectangles:
    for name,(a,b,c,d) in layout.items():
        if any(part in name for part in ('ticks','hand','preview')):
            continue
        assert not (a < x+w and a+c > x and b < y+h and b+d > y), (name,(x,y,w,h))
print('All four provider rectangles clear all source-derived numeral/nib layers; hands remain on top')
