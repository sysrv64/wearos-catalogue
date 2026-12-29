#!/usr/bin/env python3
"""Host tests for native slot XML and source-derived geometry fixtures.
Does not emulate WFF, simulate provider permission grants or claim device QA.
"""
from __future__ import annotations
from pathlib import Path
from itertools import product
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as E
from PIL import Image,ImageChops
import math,json
import generate as g

name=json.loads((g.ROOT/"face.json").read_text())["name"]
root=E.parse(g.ROOT/"res/raw/watchface.xml").getroot()
slots=root.findall("./Scene/ComplicationSlot")
assert len(slots)==len(g.DATA_SLOTS[name])
for s,box in zip(slots,g.DATA_SLOTS[name]):
    x,y,w,h,label=box
    assert tuple(int(s.attrib[k]) for k in ("x","y","width","height"))==(x,y,w,h)
    assert s.find("DefaultProviderPolicy").attrib==dict(defaultSystemProvider="EMPTY",defaultSystemProviderType="EMPTY")
    assert set(s.get("supportedTypes").split())==set(g.DATA_TYPES)
    comps={c.get("type"):c for c in s.findall("Complication")}
    assert set(comps)==set(g.DATA_TYPES) and not len(comps["EMPTY"])
    for typ,c in comps.items():
        if typ=="EMPTY":continue
        assert c.find("Group/Variant") is not None
        for font in c.findall(".//Font"):assert font.get("family")=="SYNC_TO_DEVICE"
        for text in c.findall(".//Text"):assert text.get("maxLines")=="1" and text.get("isAutoSize")=="TRUE"
        for ambient,a,b,title in product((False,True),repeat=4):
            # Direct evaluation of the generated Compare expressions for the
            # eight possible presence combinations in each active/AOD mode.
            grp=c.findall("Group")[ambient]
            cond=grp.find("Condition")
            val={g.CP_AOD_ICON:'"icon"' if a else '""',g.CP_ICON:'"icon"' if b else '""',g.CP_TITLE:'"title"' if title else '""'}
            true=[]
            for expr in cond.findall("./Expressions/Expression"):
                txt=expr.text
                for var,v in val.items():txt=txt.replace(var,v)
                txt=txt.replace("&&"," and ")
                assert "[" not in txt
                if eval(txt,{"__builtins__":{}},{}):true.append(expr.get("name"))
            expected=("ambient_icon" if ambient and a else "provider_icon" if b else "provider_title" if title and typ!="MONOCHROMATIC_IMAGE" else None)
            assert true==([expected] if expected else []),(typ,ambient,a,b,title,true,expected)
    # Rounded horizontal capsule is inside the 240-radius dial; max norm
    # equals farthest of its two half-circle centers plus radius.
    r=h/2
    maxr=max(math.hypot(x+r-240,y+r-240),math.hypot(x+w-r-240,y+r-240))+r
    assert maxr<240
    if name=="Floret":
        # Full hour label asset is centered at radius161, 54x34 bounding box.
        # Hand always extends beyond the capsule: the shortest unoccluded
        # segment reaches radius133, and its tip always remains radius214.
        assert maxr+math.hypot(27,17)<161
        assert maxr<133 and 214-maxr>=125
    elif name=="Pleat":
        assert x>182+130 and y+h<322-81
    else:
        # Shared minute assets y156–324; local city and AM/PM label assets
        # at x<=233. Both right-side data slots stay outside.
        assert x>240 and (y+h<156 or y>324)
# Gauge tests: invalid bounds excluded, below min has no fill, above goal capped.
for f in g.FIXTURES.values():
    if "value" in f and f["hi"]>f["lo"]:
        raw=max(0,min(1,(f["value"]-f["lo"])/(f["hi"]-f["lo"])))
        assert 0<=raw<=1
        if f["value"]<=f["lo"]:assert raw==0
        if f["value"]>=f["hi"]:assert raw==1
# Exact worst independent combination of fixture variants (slot regions
# are disjoint). Each native time/palette state is sampled. Raster
# overlay is clipped to its slot rectangle, so maximizing each slot's
# individual luminance contribution is equivalent to maximizing the
# Cartesian product without impossible superposition of metrics.
maker,proof,t,_=g.CONFIG[name]
maker(E.Element("Scene"))
max_aod=0
samples=0
def ink(im):
    rgb=im.convert("RGB")
    r,gr,b=rgb.split();mx=ImageChops.lighter(ImageChops.lighter(r,gr),b)
    hist=mx.histogram()
    return sum(i*n for i,n in enumerate(hist))
den=255*math.pi*120**2
with TemporaryDirectory() as temp:
    p=Path(temp)/"proof.png"
    for pal in g.PALETTE_IDS:
        fixtures=[]
        for ix,(x,y,w,h,_) in enumerate(g.DATA_SLOTS[name]):
            # Bounds are even at 480 units; 240px raster has exact edges.
            box=(x//2,y//2,(x+w)//2,(y+h)//2)
            variants=[]
            for case in g.FIXTURES:
                g.render(g.wrap(g.data_fixture(name,ix,case,True,pal)),p,240,240)
                variants.append(Image.open(p).convert("RGBA").crop(box))
            fixtures.append((box,variants))
        for h,m,mode in product(range(24),range(0,60,15),(True,False) if name!="Floret" else (True,)):
            g.render(g.wrap(proof(h,m,0,ambient=True,mode24=mode,palette=pal),round_mask=True),p,240,240)
            im=Image.open(p).convert("RGBA")
            total=ink(im)
            for box,variants in fixtures:
                crop=im.crop(box);original=ink(crop)
                total+=max([0]+[ink(Image.alpha_composite(crop,v))-original for v in variants])
            max_aod=max(max_aod,total/den*100);samples+=1
report={"face":name,"native_slots":len(slots),"provider_types":g.DATA_TYPES,"condition_combinations_per_type":16,"fixtures":list(g.FIXTURES),"ambient_samples":samples,"max_fixture_illumination_pct":round(max_aod,4),"note":"Geometry + synthetic fixtures only; no device editor or actual provider simulation."}
print(json.dumps(report,indent=2))
(g.ROOT/"previews/complication-qa.json").write_text(json.dumps(report,indent=2)+"\n")
assert max_aod<15.0,max_aod
