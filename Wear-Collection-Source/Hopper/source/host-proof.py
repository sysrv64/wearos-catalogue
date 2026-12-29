#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Controlled comparison of independent concept and actual Verity frames."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
parser=argparse.ArgumentParser();parser.add_argument('active',type=Path);parser.add_argument('ambient',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
y,x=np.ogrid[:480,:480];inside=(x-239.5)**2+(y-239.5)**2<=240**2
for mode,target in [('active',args.active),('ambient',args.ambient)]:
 with Image.open(root/'previews'/f'{mode}.png') as a,Image.open(target) as b:
  assert a.size==b.size==(480,480), 'Expected exact 480x480 independent render'
  original=np.asarray(a.convert('RGB'),dtype=float);actual=np.asarray(b.convert('RGB'),dtype=float)
  mae=np.abs(original-actual)[inside].mean()/255
  lit=np.any(actual>0,axis=2)[inside].mean()
  print(f'{mode}: normalized RGB MAE {mae:.6f}; lit area {lit:.6f}')
  assert mae<.008, f'{mode}: concept fidelity regression'
  if mode=='ambient':assert lit<.15,'AOD lit-area regression'
