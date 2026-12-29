#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reconstruct original procedural relief in a disposable directory; isolate native layers."""
import json,os,subprocess,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
CONCEPT=ROOT/'source/concept'
def generate(stage):
    with tempfile.TemporaryDirectory(prefix='hp-terrain-') as tmp:
        d=Path(tmp);exe=d/'relief'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3',str(CONCEPT/'terrain.cpp'),'-o',str(exe)],check=True)
        raw=subprocess.check_output([str(exe)],cwd=d)
        assert len(raw)==2400*2400*3, 'Unexpected terrain dimensions'
        generated=json.loads((d/'route.json').read_text())
        original=json.loads((CONCEPT/'route.json').read_text())
        if generated!=original:raise ValueError('The generated skyline differs from original authored route')
        terrain=d/'terrain.png';Image.frombytes('RGB',(2400,2400),raw).save(terrain)
        subprocess.run([os.environ.get('NODE','node'),str(CONCEPT/'native-assets.cjs'),str(stage),str(terrain)],check=True)
if __name__=='__main__':
    import sys
    generate(Path(sys.argv[1]).resolve())
