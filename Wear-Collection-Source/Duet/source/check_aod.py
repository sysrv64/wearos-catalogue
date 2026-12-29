#!/usr/bin/env python3
"""Prove editor selections against generated geometry; not a device renderer."""
from pathlib import Path
import importlib.util,json,math,tempfile,re
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as E
from PIL import Image,ImageChops
p=Path(__file__).resolve().parent.parent
mod=importlib.util.spec_from_file_location("generator",p/"source/generate.py")
g=importlib.util.module_from_spec(mod);mod.loader.exec_module(g)
name=json.loads((p/"face.json").read_text())["name"]
maker,proof,preview_time,_=g.CONFIG[name];root=g.node("Scene");maker(root)
xml=E.parse(p/"res/raw/watchface.xml").getroot();cfg=xml.find("UserConfigurations")
assert cfg is not None
settings={e.get("id"):(e.get("defaultValue"),[o.get("id") for o in e]) for e in cfg}
palette_policy=json.loads((p/"source/palette-expansion.json").read_text())["settings"][0]
expected_palette=["original","p1","p2"]+[option[0] for option in palette_policy["options"]]
if palette_policy.get("custom_mode"):expected_palette.append("custom_accents")
assert settings["palette"]==("original",expected_palette)
assert settings.get("motion")==("animated",["animated","still"]) if name in ("Floret","Pleat") else settings.get("hour_format")==("device",["device","h24","h12"])
info=E.parse(p/"res/xml/watch_face_info.xml").getroot();assert info.find("Editable").get("value")=="true"
for lang in ("values","values-ru"):
 strings={e.get("name") for e in E.parse(p/"res"/lang/"strings.xml").getroot()}
 assert all(e.get("displayName") in strings for e in cfg.iter() if e.get("displayName"))
assert any("[CONFIGURATION.palette]" in e.get("value","") and "colorRgb(" in e.get("value","") for e in xml.iter("Transform"))
raw=E.tostring(xml,encoding="unicode")
aodgroups=[e for e in xml.iter("Group") if e.get("alpha")=="0" and any(v.get("value")=="255" for v in e.findall("Variant"))]
assert aodgroups
for a in aodgroups:assert "[SECOND]" not in E.tostring(a,encoding="unicode")
if name=="Floret":
 for i in range(12):
  wrapped=f"(({i*5} - {g.FLORET_MOTION} + 60) % 60)"
  delta=f"({wrapped} <= 30 ? {wrapped} : 60 - {wrapped})"
  for k in range(31):assert any(e.text==f"({delta}) == {k}" for e in xml.iter("Expression"))
  for sec in range(60):
   w=(i*5-sec+60)%60;phase=w if w<=30 else 60-w
   assert phase==abs((i*5-sec+90)%60-30)
   assert abs((1+math.cos(math.radians(phase*6)))/2-(1+math.cos(math.radians(i*30-sec*6)))/2)<1e-12
  for minute in range(60):
   w=(minute*6-i*30+360)%360
   assert (w<=12 or w>=348)==(abs(((minute*6-i*30+540)%360)-180)<13)
if name in ("Floret","Pleat"):
 assert "[CONFIGURATION.motion]" in raw
 for pal in g.PALETTE_IDS:
  assert proof(10,9,0,palette=pal,motion="still")==proof(10,9,59,palette=pal,motion="still")
  assert proof(10,9,19,palette=pal,motion="animated")!=proof(10,9,36,palette=pal,motion="animated")
  assert proof(10,9,36,palette=pal,motion="animated")!=proof(10,9,36,palette=pal,motion="still")
if name=="Duet":
 assert "[CONFIGURATION.hour_format]" in raw
 assert "peer_zone" in settings and settings["peer_zone"][0]=="london"
 assert all(g.find("Localization").get("timeZone") is None for g in xml.iter("Group") if g.get("name") in ("ala_time","lon_time","shared_minutes"))
 assert {"Europe/London","Asia/Kolkata","UTC"} <= {e.get("timeZone") for e in xml.iter("Localization")}
 for pal in g.PALETTE_IDS:
  assert proof(23,59,0,mode24=False,palette=pal,hour_format="h24")==proof(23,59,0,mode24=True,palette=pal,hour_format="device")
  assert proof(23,59,0,mode24=True,palette=pal,hour_format="h12")==proof(23,59,0,mode24=False,palette=pal,hour_format="device")
  assert proof(23,59,0,palette=pal,hour_format="h12")!=proof(23,59,0,palette=pal,hour_format="h24")
assert len({proof(*preview_time,palette=pal) for pal in g.PALETTE_IDS})==3
assert len({proof(*preview_time,palette=pal,ambient=True) for pal in g.PALETTE_IDS})==3
def energy(im):
 r,gc,b,a=im.convert("RGBA").split();mask=a.point(lambda x:255 if x>127 else 0)
 hist=ImageChops.lighter(ImageChops.lighter(r,gc),b).histogram(mask)
 return 100*sum(n*v for n,v in enumerate(hist))/sum(hist)/255
results=[];dates=[(2026,12,27),(2026,6,28)] if name=="Duet" else [(2026,12,27)]
with tempfile.TemporaryDirectory() as temp:
 f=Path(temp)/"aod.png"
 for pal in g.PALETTE_IDS:
  values=[]
  for date in dates:
   for mode24 in ((True,) if name=="Floret" else (True,False)):
    for h in range(24):
     for m in range(0,60,10):
      when=datetime(*date,h,m,0,tzinfo=ZoneInfo("Asia/Almaty")) if name=="Duet" else None
      when59=when.replace(second=59) if when else None
      body=proof(h,m,0,True,mode24,when,palette=pal)
      assert body==proof(h,m,59,True,mode24,when59,palette=pal,motion="still"),"AOD stays motionless"
      g.render(g.wrap(body,round_mask=True),f,240,240)
      with Image.open(f) as im:v=energy(im)
      values.append({"date":"%04d-%02d-%02d"%date,"time":f"{h:02d}:{m:02d}","24_hour":mode24,"mean_rgb_max_percent":round(v,4)})
  worst=max(values,key=lambda z:z["mean_rgb_max_percent"])
  assert worst["mean_rgb_max_percent"]<15,(pal,worst)
  results.append({"palette":pal,"samples":len(values),"minimum_percent":min(z["mean_rgb_max_percent"] for z in values),"maximum":worst})
result={"settings":settings,"method":"Conservative mean-max-RGB over circular pixels at 240px; every 10 minutes. Both hour modes, winter/summer where applicable. Tests all palettes; motion is invariant in AOD.","all_under_15_percent":True,"palettes":results,"samples":sum(x["samples"] for x in results),"option_proofs_verified":True}
(p/"previews").mkdir(exist_ok=True)
(p/"previews/aod-illumination.json").write_text(json.dumps(result,indent=2)+"\n")
print(name,json.dumps(result))
