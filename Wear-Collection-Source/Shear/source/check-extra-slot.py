#!/usr/bin/env python3
"""Analytic clearance check for both optional Shear data capsules."""
import math
from itertools import product
from pathlib import Path
import xml.etree.ElementTree as ET
import generate as g
root=ET.parse(g.ROOT/'res/raw/watchface.xml').getroot()
upper,lower=[root.find(f'./Scene/ComplicationSlot[@slotId="{i}"]') for i in (1,2)]
for slot in (upper,lower):
    assert slot.find('DefaultProviderPolicy').attrib==dict(defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    assert set(slot.get('supportedTypes').split())==set(g.DATA_TYPES)
    assert not list(slot.find("Complication[@type='EMPTY']"))
assert lower.get('x')==upper.get('x')=='96'
assert int(upper.get('y'))+int(lower.get('y'))+int(upper.get('height'))==480
assert int(upper.get('y'))+int(upper.get('height'))<int(lower.get('y'))
for kind in ('SHORT_TEXT','RANGED_VALUE','GOAL_PROGRESS','MONOCHROMATIC_IMAGE'):
    a=upper.find(f'Complication[@type="{kind}"]')
    b=lower.find(f'Complication[@type="{kind}"]')
    for ga,gb in zip(a.findall('Group'),b.findall('Group')):
        x=ga.find("Transform[@target='x']").get('value')
        assert gb.find("Transform[@target='x']").get('value')=='(184 - ('+x+'))'
        assert ga.get('width')==gb.get('width')=='104'
        assert ga.get('height')==gb.get('height')=='62'
# The central hour glyph remains away from each capsule for every hour and
# active/ambient outline, including maximal ±7px shear displacement.
min_hour=480;max_hour=0
for hour,ambient in product(range(1,13),(False,True)):
    items,_,_,_,k,_=g.label_layout(str(hour),False,ambient)
    min_hour=min(min_hour,min(240+(716-item[1][3])*k-7 for item in items))
    max_hour=max(max_hour,max(240+(716-item[1][1])*k+7 for item in items))
assert min_hour>116 and max_hour<364
# Minute-tip outlines are entirely inside a known radius about their
# centers, which lie on the rotating rail. A capsule is the Minkowski sum
# of a horizontal segment ±21 and a radius-31 circle. Its nearest point to
# the rail is at distance ≥ 92|cos|+155|sin|-21|cos|-31 ≥ 40 px.
tip=0
for minute in range(60):
    items,start,track,width,k,_=g.label_layout(f'{minute:02d}',True,False)
    pen=-start
    for _,(x0,y0,x1,y1),advance in items:
        for x,y in product((x0,x1),(y0,y1)):
            tip=max(tip,math.hypot((x+pen-width/2)*k,(716-y)*k))
        pen+=advance+track
assert tip+1<40
# Entire capsule lies within circular display, upper and lower are opposite.
assert math.hypot(96+31-240,85-240)+31<240
worst=1000
for step in range(3600):
    angle=math.radians(step/10);x=g.cap_position(step/10)
    xx=(96+x+52)-240;yy=85-240
    depth=abs(xx*math.cos(angle)+yy*math.sin(angle))-21*abs(math.cos(angle))-31
    assert depth>=40-1e-8
    worst=min(worst,depth)
print(f'Shear dual-provider clearance PASS; hour bounds {min_hour:.3f}..{max_hour:.3f}, minute-tip radius {tip:.3f}, minimum rail clearance {worst:.3f}px.')
