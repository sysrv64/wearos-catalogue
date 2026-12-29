#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Migrate original design XML to live native, opt-in complication data.
The legacy asset/source generators remain useful for reproducing original art;
runtime XML is transformed by this deterministic, idempotent migration.
"""
import argparse
import json
import re
from pathlib import Path
import xml.etree.ElementTree as E
from normalize_wff import normalize_tree

ROOT = Path(__file__).resolve().parents[1]
PROVIDER = "studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime."
VALUE = "[COMPLICATION.RANGED_VALUE_VALUE]"
TITLE = "[COMPLICATION.TITLE]"
TEXT = "[COMPLICATION.TEXT]"
REMOVED = {
    "Passage": {"departure_hour", "departure_minute_tens", "departure_minute_ones", "walk", "lead", "buffer", "gait"},
    "Pli": {"deadline"},
    "Turnpoint": {"start_hour", "start_minute_tens", "start_minute_ones", "duration_base", "duration_add", "turn_base", "turn_add"},
}

def sub(parent, tag, **attributes):
    return E.SubElement(parent, tag, {k: str(v) for k, v in attributes.items()})

def box(parent, tag, x, y, width, height, **attributes):
    return sub(parent, tag, x=x, y=y, width=width, height=height, **attributes)

def condition(parent, expr):
    c = sub(parent, "Condition")
    sub(sub(c, "Expressions"), "Expression", name="live").text = expr
    return sub(c, "Compare", expression="live")

def label(parent, x, y, w, h, size, color, expr):
    p = box(parent, "PartText", x,y,w,h)
    t = sub(p, "Text", align="CENTER", maxLines=1, isAutoSize="TRUE", ellipsis="TRUE")
    f = sub(t, "Font", family="SYNC_TO_DEVICE", size=size, weight="MEDIUM", color=color)
    tpl = sub(f, "Template")
    tpl.text = "%s"
    sub(tpl, "Parameter", expression=expr)

def line(parent, x1,y1,x2,y2,color, thickness, end=None):
    p = box(parent,"PartDraw",0,0,480,480)
    l = sub(p,"Line",startX=x1,startY=y1,endX=x2,endY=y2)
    sub(l,"Stroke",color=color,thickness=thickness,cap="ROUND")
    if end:
        sub(l,"Transform",target="endX",value=end)

def image(parent, x,y,w,h,resource,color):
    p=box(parent,"PartImage",x,y,w,h,tintColor=color)
    sub(p,"Image",resource=resource)
    return p

def slot(scene, face, x,y,w,h):
    deadline = face == "Pli"
    s = box(scene,"ComplicationSlot",0,0,480,480,slotId=2,displayName="live_deadline" if deadline else "live_journey",supportedTypes="RANGED_VALUE EMPTY",isCustomizable="TRUE")
    box(s,"BoundingBox",x,y,w,h)
    sub(s,"DefaultProviderPolicy",primaryProvider=PROVIDER+("DeadlineDataSource" if deadline else "JourneyDataSource"),primaryProviderType="RANGED_VALUE",defaultSystemProvider="EMPTY",defaultSystemProviderType="EMPTY")
    ranged = sub(s,"Complication",type="RANGED_VALUE")
    sub(s,"Complication",type="EMPTY")
    return ranged

def mode(parent, ambient, name):
    g=box(parent,"Group",0,0,480,480,name=name,alpha=0 if ambient else 255)
    sub(g,"Variant",mode="AMBIENT",target="alpha",value=255 if ambient else 0)
    return g

def passage(scene):
    scene.remove(scene.find("PartDraw"))
    for g in scene.findall("Group"):
        g.remove(list(g)[-1])
        for p in g.iter("PartImage"):
            for t in list(p.findall("Transform")):
                m=re.search(r'\?\s*(-?\d+)\s*:\s*(-?\d+)\s*$', t.get("value",""))
                if m:
                    p.set(t.get("target"),m.group(2))
                    p.remove(t)
    passage_live(scene)

def passage_live(scene):
    live=slot(scene,"Passage",85,223,310,32)
    for ambient in (False, True):
        g=mode(live,ambient,"JourneyAmbient" if ambient else "JourneyActive")
        c=condition(g,'[CONFIGURATION.route] == "on" && [COMPLICATION.RANGED_VALUE_MAX] == 100 && [COMPLICATION.RANGED_VALUE_MIN] == 0')
        ink="[CONFIGURATION.palette.1]"
        # Route is an abstract progression, never a map or direction arrow.
        line(c,96,247,384,247,ink,1)
        line(c,96,247,96,247,ink,2 if ambient else 4,"96 + 288 * clamp("+VALUE+"/100,0,1)")
        label(c,102,222,110,23,15,"[CONFIGURATION.palette.0]",TITLE)
        label(c,260,222,118,23,15,"[CONFIGURATION.palette.0]",TEXT+' != "" ? '+TEXT+' : numberFormat("0", '+VALUE+') + "%"')

def pli(scene):
    deadline_expr = re.compile(r'\(\[CONFIGURATION\.deadline\].*? : 55\)')
    remain = f'ceil(clamp({VALUE},0,3600)/60)'
    target = f'(([MINUTE] + {remain}) % 60)'
    live=slot(scene,"Pli",168,333,144,59)
    for ambient,g in [(False,scene.find("Group[@name='Active']")),(True,scene.find("Group[@name='Ambient']"))]:
        dest=mode(live,ambient,"DeadlineAmbient" if ambient else "DeadlineActive")
        valid=condition(dest,'[COMPLICATION.RANGED_VALUE_MAX] == 3600 && [COMPLICATION.RANGED_VALUE_MIN] == 0')
        for b in list(g):
            if "[CONFIGURATION.deadline]" not in E.tostring(b,encoding="unicode"):
                continue
            g.remove(b)
            # Replace the actual old fixed minute by time-of-current-data; the
            # existing 60-fold rim is retained. At exactly one hour all 60 folds show.
            for n in b.iter():
                for k,v in n.attrib.copy().items():
                    if "[CONFIGURATION.deadline]" not in v:
                        continue
                    v=deadline_expr.sub(target,v)
                    v=v.replace(f'({target} - [MINUTE] + 60) % 60',remain)
                    n.set(k,v)
            # Bell and old minute text were a misleading alarm/scheduled label.
            # Leave the numerical target marker and original bevels but use genuine data text.
            if b.find("./Expressions/Expression").text == '[CONFIGURATION.timer] == "full"':
                continue
            valid.append(b)
        c=condition(valid,'[CONFIGURATION.timer] == "full"')
        # Pigment is an art preset; use its original paired ink in every option.
        color='#B6AAA0' if ambient else '#202020'
        label(c,175,332,130,33,24,color,TEXT+' != "" ? '+TEXT+' : numberFormat("0", '+remain+') + "m"')
        label(c,180,367,120,21,14,color,TITLE)

def turnpoint(scene):
    scene.remove(scene.find("Group[@name='PlanMath']"))
    for palette in scene.findall("Condition/Compare/Group"):
        for g in palette.findall("Group"):
            ambient=g.get("name","").startswith("Ambient")
            prefix="a" if ambient else "l"
            refs={
                prefix+"offset": "(-(([HOUR_0_23]*3600+[MINUTE]*60"+("" if ambient else "+[SECOND]+[MILLISECOND]/1000")+")%3600)/10)",
                prefix+"end":"0",prefix+"gaugeY":"274",prefix+"gaugeScale":".925",
            }
            for b in list(g):
                src=E.tostring(b,encoding="unicode")
                # Planned walk flags, return arrows, targets and numerical
                # scheduled time are intentionally not represented by live data.
                if any(f"[REFERENCE.{prefix}{k}]" in src for k in ("inplan","goal","remaining","back","signal","arrived","eta","countdown","compact")):
                    g.remove(b)
                    continue
                for n in b.iter():
                    for k,v in n.attrib.copy().items():
                        for key,val in refs.items():
                            v=v.replace(f"[REFERENCE.{key}]",val)
                        n.set(k,v)
                    if n.text:
                        for key,val in refs.items():
                            n.text=n.text.replace(f"[REFERENCE.{key}]",val)
    turnpoint_live(scene)

def turnpoint_live(scene):
    live=slot(scene,"Turnpoint",120,131,240,77)
    # Native color attributes accept configuration/reference values; palette
    #-specific branches avoid hardcoded glacier tint on the other presets.
    colors = {'glacier':'#B6E7FF','ivory':'#FFE4AC','forest':'#D5FFB6','copper':'#FFB6FF','mono':'#F1F5FF','custom_accents':'[CONFIGURATION.accent_palette.1]'}
    for ambient in (False,True):
        g=mode(live,ambient,"JourneyAmbient" if ambient else "JourneyActive")
        valid=condition(g,'[COMPLICATION.RANGED_VALUE_MAX] == 100 && [COMPLICATION.RANGED_VALUE_MIN] == 0')
        for palette,ink in colors.items():
            c=condition(valid,f'[CONFIGURATION.palette] == "{palette}"')
            # Place readouts on opposite sides of the fixed minute index.
            # The separate right-hand progress arc measures a percentage,
            # never an actual route bearing or second clock hand.
            label(c,116,139,100,30,16,ink,TITLE)
            label(c,264,139,96,33,22,ink,TEXT+' != "" ? '+TEXT+' : numberFormat("0", '+VALUE+') + "%"')
            draw=box(c,"PartDraw",0,0,480,480)
            arc=sub(draw,"Arc",centerX=240,centerY=240,width=270,height=270,startAngle=-90,endAngle=-90)
            sub(arc,"Stroke",color=ink,thickness=2 if ambient else 4,cap="ROUND")
            sub(arc,"Transform",target="endAngle",value="-90 + 359.99 * clamp("+VALUE+"/100,0,1)")

def migrate(face, root):
    f=root/face
    xml=f/"res/raw/watchface.xml"
    tree=E.parse(xml)
    r=tree.getroot()
    cfg=r.find("UserConfigurations")
    scene=r.find("Scene")
    if any(c.get("displayName") in ("live_journey","live_deadline") for c in scene.findall("ComplicationSlot")):
        return
    removed_labels=set()
    for c in list(cfg):
        if c.get("id") in REMOVED[face]:
            removed_labels.update(n.get("displayName") for n in c.iter() if n.get("displayName"))
            cfg.remove(c)
    {"Passage":passage,"Pli":pli,"Turnpoint":turnpoint}[face](scene)
    strings=f/"res/values/strings.xml"
    st=E.parse(strings)
    for s in list(st.getroot()):
        if s.get("name") in removed_labels:
            st.getroot().remove(s)
        elif face=="Passage" and s.get("name") in ("setting_route","route_on"):
            s.text={"setting_route":"Journey display","route_on":"Show live journey"}[s.get("name")]
    sub(st.getroot(),"string",name="live_deadline" if face=="Pli" else "live_journey").text="Phone deadline" if face=="Pli" else "Phone journey progress"
    normalize_tree(r)
    for path, obj in ((xml,tree),(strings,st)):
        E.indent(obj,space="  ")
        obj.write(path,encoding="utf-8",xml_declaration=True)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("face",nargs="*",choices=tuple(REMOVED))
    a.add_argument("--root",type=Path,default=ROOT)
    args=a.parse_args()
    for f in args.face or REMOVED:
        migrate(f,args.root)
