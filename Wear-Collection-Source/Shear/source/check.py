#!/usr/bin/env python3
"""Evidence: original JS SVG vs independent host geometry + actual PNG assets.
No WFF device runtime or installed provider simulation is claimed.
"""
from __future__ import annotations
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess,os,json,math
from itertools import product
from PIL import Image,ImageChops
from xml.etree import ElementTree as E
import generate as g

root=g.ROOT
xml=E.parse(root/"res/raw/watchface.xml").getroot()
cfg=xml.find("./UserConfigurations/ListConfiguration")
assert cfg.get("defaultValue")=="signal"
policy=json.loads((root/"source/palette-expansion.json").read_text())["settings"][0]
expected=list(g.PALETTE_IDS)+[option[0] for option in policy["options"]]
if policy.get("custom_mode"):expected.append("custom_accents")
assert [o.get("id") for o in cfg.findall("ListOption")]==expected
assert len(xml.findall("./Scene/ComplicationSlot"))==2
tex="\n".join(n.get("value","") for n in xml.iter("Transform"))
assert '[CONFIGURATION.palette] == "paper"' in tex and '[CONFIGURATION.palette] == "mono"' in tex
assert '"p1"' not in tex and '"p2"' not in tex
active=xml.find("./Scene/Group[@name='active_shear']");aod=xml.find("./Scene/Group[@name='ambient_shear']")
assert active is not None and aod is not None
for mode in (active,aod):
    for side in ("left_cut","right_cut"):
        m=mode.find(f"Group[@name='{side}']")
        mask=m.find("PartDraw[@renderMode='MASK']")
        assert mask is not None and mask.get("pivotX")==mask.get("pivotY")=="0.5"
        a=mask.find("Transform[@target='angle']").get("value")
        src=m.find("Group[@name='upright_glyph']")
        assert src.find("Transform[@target='angle']") is None
        assert "sin(rad(" in src.find("Transform[@target='x']").get("value")
        assert "cos(rad(" in src.find("Transform[@target='y']").get("value")
    assert mode.find("Group[@name='minute_rail']").get("pivotX")=="0.5"
assert "[SECOND" not in E.tostring(aod,encoding="unicode")
assert "[SECOND_MILLISECOND]" in E.tostring(active,encoding="unicode")
slot=xml.find("./Scene/ComplicationSlot")
assert slot.find("DefaultProviderPolicy").attrib==dict(defaultSystemProvider="EMPTY",defaultSystemProviderType="EMPTY")
assert set(slot.get("supportedTypes").split())==set(g.DATA_TYPES)
comps={c.get("type"):c for c in slot.findall("Complication")}
assert set(comps)==set(g.DATA_TYPES) and len(comps["EMPTY"])==0
for typ,c in comps.items():
    if typ=="EMPTY":continue
    for font in c.findall(".//Font"):assert font.get("family")=="SYNC_TO_DEVICE"
    for ambient,have_a,have_i,have_t in product((False,True),repeat=4):
        gr=c.findall("Group")[ambient]
        exprs=next(e for e in gr.findall("Condition/Expressions") if any(c.get("name")=="icon" for c in e))
        vals={g.CP_AOD_ICON:'"icon"' if have_a else '""',g.CP_ICON:'"icon"' if have_i else '""',g.CP_TITLE:'"title"' if have_t else '""'}
        hits=[]
        for e in exprs:
            text=e.text
            for k,v in vals.items():text=text.replace(k,v)
            if eval(text.replace("&&"," and "),{"__builtins__":{}},{}):hits.append(e.get("name"))
        expect="ambient_icon" if ambient and have_a else "icon" if have_i else "title" if have_t and typ!="MONOCHROMATIC_IMAGE" else None
        assert hits==([expect] if expect else []),(typ,hits,expect)

# Prove the moving capsule can never intersect the actual minute glyph.
# For every minute pair, evaluate source outline ink bounding box, including
# optical advances and descenders; tip anchor always lies on the cut line.
max_tip=0.0
for m in range(60):
    items,start,track,width,k,_=g.label_layout(f"{m:02d}",True,False)
    pen=-start
    for tokens,(x0,y0,x1,y1),adv in items:
        for x,y in product((x0,x1),(y0,y1)):
            max_tip=max(max_tip,math.hypot((x+pen-width/2)*k,(716-y)*k))
        pen+=adv+track
min_hour_y=480
for h,ambient in product(range(1,13),(False,True)):
    items,_,_,_,k,_=g.label_layout(str(h),False,ambient)
    min_hour_y=min(min_hour_y,min(240+(716-it[1][3])*k-7 for it in items))
assert min_hour_y>g.SLOT_Y+g.SLOT_H
# Farthest absolute normal distance = 92|cos a|+155|sin a|. Rounded capsule
# support = 21|cos a|+31. Difference >= min(71,155)-31=40.
assert max_tip+1<40
max_slot_r=max(math.hypot(96+31-240,85-240),math.hypot(384-31-240,85-240))+31
assert max_slot_r<240

# Actual Native expression values vs original state equations at all 1,440
# minute positions and seven local fractional-second points. No equality
# between Float data and Integer constants controls native frame selection.
def calc(expr,h,m,s):
    expr=expr.replace("[SECOND_MILLISECOND]",str(s)).replace("[MINUTE]",str(m)).replace("[HOUR_1_12]",str(h))
    return eval(expr,{"__builtins__":{}},{"clamp":lambda x,lo,hi:max(lo,min(x,hi)),"sin":math.sin,"cos":math.cos,"rad":math.radians,"abs":abs,"round":round})
states=0
for minute in range(1440):
    for sec in (0,.001,.095,.19,.285,.379,.38,30,59.999):
        t=minute*60+sec
        h,m,s,ph,pm,q,a,sh=g.state(t)
        assert h==(minute//60)%12 or h==12
        assert abs(calc(g.Q,h,m,s)-q)<1e-10
        assert abs(calc(g.ANGLE_ACTIVE,h,m,s)-a)<1e-9
        assert abs(calc(g.SHIFT,h,m,s)-sh)<1e-9
        assert abs(calc(g.CURSOR,h,m,s)-(-213+359*s/60))<1e-8
        for side,node in ((-1,active.find("Group[@name='left_cut']")), (1,active.find("Group[@name='right_cut']"))):
            ug=node.find("Group[@name='upright_glyph']")
            dx=calc(ug.find("Transform[@target='x']").get("value"),h,m,s)
            dy=calc(ug.find("Transform[@target='y']").get("value"),h,m,s)
            assert abs(dx+side*sh*math.sin(math.radians(a)))<1e-8
            assert abs(dy-side*sh*math.cos(math.radians(a)))<1e-8
        # Capsule's minimum normal clearance from the actual line.
        ang=math.radians(a);cx=(-92 if g.cap_position(a)==0 else 92)
        distance=abs(cx*math.cos(ang)-155*math.sin(ang))
        support=21*abs(math.cos(ang))+31
        assert distance-support>=max_tip+.8-1e-9
        states+=1

# Independent original JS geometry, no need to install sharp just to call
# its exported svg() method. A temporary stub throws if raster API is used.
# Original source JS remains unmodified. librsvg rasterizes both SVGs.
# Render all 720 unique positions in active and AOD, plus actual rollover
# frames and all original documented fixtures.
positions=[(m*60+28,False,"signal",False) for m in range(720)]+[(m*60,True,"signal",False) for m in range(720)]
fixtures=[(36589,False,"signal",False),(36589,True,"signal",False),(36589,False,"paper",False),(36589,False,"mono",False),(36589,True,"mono",False),(8*3600+38*60+39,False,"signal",False),(12*3600,False,"signal",False)]
transition=[(h*3600+m*60+s,False,"signal",True) for h in (1,8,12) for m in (0,1,15,30,45,59) for s in (0,.095,.19,.285,.38)]
cases=positions+fixtures+transition
opts=[dict(time=t,ambient=int(a),theme=g.PALETTE_IDS.index(c),animate=an) for t,a,c,an in cases]
g.watchface_xml()
def mae(im,jm):
    d=ImageChops.difference(im.convert("RGBA"),jm.convert("RGBA"))
    return sum(sum(i*n for i,n in enumerate(b.histogram())) for b in d.split())/(im.width*im.height*4)
def ink(im):
    rr,gg,bb=im.convert("RGB").split()
    mm=ImageChops.lighter(ImageChops.lighter(rr,gg),bb)
    return sum(i*n for i,n in enumerate(mm.histogram()))/(255*math.pi*(im.width/2)**2)*100
with TemporaryDirectory() as d:
    p=Path(d);stub=p/"node_modules/sharp";stub.mkdir(parents=True)
    (stub/"index.js").write_text('module.exports=()=>{throw Error("sharp not used by SVG export")};')
    run='const fs=require("node:fs"); const s=require(process.argv[1]);const options=JSON.parse(fs.readFileSync(0,"utf8"));process.stdout.write(JSON.stringify(options.map(o=>s.svg(o,480))));'
    ans=subprocess.run(["node","-e",run,str(root/"source/Shear.cjs")],input=json.dumps(opts),text=True,check=True,capture_output=True,env=os.environ|{"NODE_PATH":str(p/"node_modules")})
    original=json.loads(ans.stdout)
    max_vector=0;max_raster=0;max_aod=0
    fixture_diffs=[]
    for i,((t,ambient,palette,an),orig) in enumerate(zip(cases,original)):
        # Source vector and native geometry at identical raster size.
        g.render(orig,p/"orig.png",240,240)
        g.render(g.wrap(g.reference(t,ambient,palette,an)),p/"port.png",240,240)
        with Image.open(p/"orig.png") as o,Image.open(p/"port.png") as n:
            delta=mae(o,n);max_vector=max(max_vector,delta)
            assert delta<.25,(i,delta)
            if ambient:max_aod=max(max_aod,ink(n))
            if i>=len(positions):
                g.render(g.wrap(g.reference(t,ambient,palette,an,True)),p/"mask.png",240,240)
                with Image.open(p/"mask.png") as r:
                    err=mae(o,r);max_raster=max(max_raster,err)
                    assert err<1.2,(i,err)
                if i<len(positions)+len(fixtures):
                    fixture_diffs.append({"time":t,"ambient":ambient,"palette":palette,"vector_mae_rgba":round(delta,5),"asset_mae_rgba":round(err,5)})
    # AOD provider layouts on both sides and all palettes, #slots independent.
    # Check the maximum over all 9 real-shaped fixture variants in a subset
    # of 12-hour minute positions; use direct native asset-derived proofs.
    max_with_data=0
    for color,m in product(g.PALETTE_IDS,range(0,720,10)):
        t=m*60
        g.render(g.wrap(g.reference(t,True,color,False)),p/"base.png",240,240)
        base=Image.open(p/"base.png").convert("RGBA")
        for case in g.FIXTURES:
            g.render(g.wrap(g.data_fixture(t,True,color,case)),p/"comp.png",240,240)
            ov=Image.open(p/"comp.png").convert("RGBA")
            max_with_data=max(max_with_data,ink(Image.alpha_composite(base,ov)))
    assert max_aod<15 and max_with_data<15
report={"native_states":states,"original_svg_comparisons":len(cases),"maximum_vector_mean_RGBA_channel_error":round(max_vector,6),"maximum_asset_fixture_mean_RGBA_channel_error":round(max_raster,6),"fixture_comparisons":fixture_diffs,"max_aod_mean_maxchannel_pct":round(max_aod,4),"max_aod_with_fixture_pct":round(max_with_data,4),"native_slot":"one adaptive upper provider slot, default EMPTY","max_minute_ink_radius":round(max_tip,4),"minimum_slot_clearance_from_hour":round(min_hour_y-g.SLOT_Y-g.SLOT_H,4),"minimum_slot_clearance_from_rail":40,"note":"Host source/asset comparison and geometry; no device renderer tested."}
(root/"previews/qa.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
