#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exhaustive route/continuity and bounded-trail checks independent of preview screenshots."""
import json,math,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
route=json.loads((ROOT/'concept/route.json').read_text())
samples=json.loads((ROOT/'samples.json').read_text())
def xpos(u):return 74+167*u/30 if u<=30 else 241+165*(u-30)/30
def source_y(x):
 u=min(332,max(0,x-74));i=int(u);return route[i]+(route[min(i+1,332)]-route[i])*(u-i)
def runtime_y(u):
 i=min(119,int(u*2));q=u*2-i;return samples[i][1]*(1-q)+samples[i+1][1]*q
def partition(l=0,r=120,pl=None,pr=None):
 yield l,r,pl,pr
 if r-l>1:
  m=(l+r)//2
  yield from partition(l,m,l,r)
  yield from partition(m,r,l,r)
intervals=list(partition())
class Test(unittest.TestCase):
 def test_geometry(self):
  self.assertEqual(len(route),333)
  self.assertEqual(len(samples),121)
  max_error=0
  for i in range(60001):
   u=i/1000;x=xpos(u);y=source_y(x);q=runtime_y(u)
   self.assertTrue(74<=x<=406)
   self.assertTrue(120<q<290)
   max_error=max(max_error,abs(q-y))
  print('Max native interpolation error:',max_error)
  self.assertLess(max_error,.5)
 def test_boundary(self):
  for m in range(1440):
   forward=m%2==0
   left=xpos(0 if forward else 60)
   summit=xpos(30)
   right=xpos(60 if forward else 0)
   nxt=xpos(60 if (m+1)%2 else 0)
   self.assertEqual(summit,241)
   self.assertEqual(right,nxt)
   self.assertEqual({left,right},{74,406})
 def test_partition(self):
  # Every frontier at 0.125 seconds, in both directions.
  for j in range(481):
   u=j/8;cut=u*2
   for forward in (True,False):
    visible=[(l,r) for l,r,pl,pr in intervals if (forward and r<=cut and (pr is None or pr>cut)) or (not forward and l>=cut and (pl is None or pl<cut))]
    self.assertLessEqual(len(visible),7)
    flat=[i for l,r in visible for i in range(l,r)]
    self.assertEqual(sorted(flat),list(range(math.floor(cut))) if forward else list(range(math.ceil(cut),120)))
 def test_gap_hidden(self):
  # Omitted fractional tail must remain within the opaque marker.
  for j in range(60001):
   u=j/1000
   for limit in (math.floor(u*2)/2,math.ceil(u*2)/2):
    self.assertLessEqual(math.hypot(xpos(u)-xpos(limit),runtime_y(u)-source_y(xpos(limit))),8.1)
if __name__=='__main__':unittest.main()
