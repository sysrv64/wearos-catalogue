#!/usr/bin/env python3
"""WFF4 implementation and geometry proofs for three Wear Quartet concepts.
Requires Python 3.10+, librsvg-2 and libcairo (Linux), and Pillow for QA only.
No watch-side code or network dependencies.
"""
from __future__ import annotations
import ctypes as C
import ctypes.util
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import math, json, sys, shutil
from xml.etree import ElementTree as E
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parent.parent
GLYPHS=json.loads(Path(__file__).with_name("outlines.json").read_text())
N=480
WHITE="#FFFFFF"
BLACK="#000000"

def f(x): return str(int(x)) if abs(x-round(x))<1e-9 else f"{x:.7f}".rstrip("0").rstrip(".")
def wrap(body,w=480,h=480,round_mask=False):
    base = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    if round_mask: body='<defs><clipPath id="round"><circle cx="240" cy="240" r="240"/></clipPath></defs><g clip-path="url(#round)"><rect width="480" height="480" fill="#000"/>'+body+'</g>'
    return base+body+'</svg>'
def path(d, col, extras=""): return f'<path d="{d}" fill="{col}" {extras}/>'
def circle(x,y,r,col): return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{col}"/>'
def line(x,y,x2,y2,col,w): return f'<path d="M{f(x)} {f(y)}L{f(x2)} {f(y2)}" fill="none" stroke="{col}" stroke-width="{f(w)}" stroke-linecap="round"/>'
def turn(body,a,x=240,y=240): return f'<g transform="rotate({f(a)} {f(x)} {f(y)})">{body}</g>'
def translate(body,x,y): return f'<g transform="translate({f(x)} {f(y)})">{body}</g>'
def pos(a,r): return 240+math.sin(math.radians(a))*r,240-math.cos(math.radians(a))*r
def mix(a,b,t): return "#"+''.join(f"{int(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t+0.5):02X}" for i in (1,3,5))
def word(text,style,h,cx,cy,color,maxw,spacing=.07,stroke=None,sw=20):
    glyph=[GLYPHS[style][c][:2] for c in str(text)]
    tot=sum(b[2]-b[0] for _,b in glyph)+(len(glyph)-1)*spacing*1432
    sx=min(h/1432,maxw/tot);sy=h/1432
    at=cx-tot*sx/2; out=[]
    for d,(l,b,r,t) in glyph:
        st=f'stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ""
        out.append(f'<g transform="translate({f(at-l*sx)} {f(cy+h/2)}) scale({f(sx)} {f(-sy)})">{path(d,color,st)}</g>')
        at+=sx*(r-l+spacing*1432)
    return ''.join(out)

class Rct(C.Structure): _fields_=[("x",C.c_double),("y",C.c_double),("width",C.c_double),("height",C.c_double)]
def lib(name): return C.CDLL(C.util.find_library(name) or name)
rsvg=lib("rsvg-2"); cairo=lib("cairo"); obj=lib("gobject-2.0")
def decl(lib,name,ret,args):
    fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args;return fn
new=decl(rsvg,"rsvg_handle_new_from_data",C.c_void_p,[C.c_char_p,C.c_size_t,C.c_void_p])
rend=decl(rsvg,"rsvg_handle_render_document",C.c_int,[C.c_void_p,C.c_void_p,C.POINTER(Rct),C.c_void_p])
surf=decl(cairo,"cairo_image_surface_create",C.c_void_p,[C.c_int,C.c_int,C.c_int])
ctx=decl(cairo,"cairo_create",C.c_void_p,[C.c_void_p])
png=decl(cairo,"cairo_surface_write_to_png",C.c_int,[C.c_void_p,C.c_char_p])
destroy=decl(cairo,"cairo_destroy",None,[C.c_void_p]);sdestroy=decl(cairo,"cairo_surface_destroy",None,[C.c_void_p])
unref=decl(obj,"g_object_unref",None,[C.c_void_p])
def render(xml,output,w,h):
    data=xml.encode(); hd=new(data,len(data),None)
    if not hd: raise ValueError("Invalid SVG")
    surfid=surf(0,w,h);c=ctx(surfid)
    try:
        if not rend(hd,c,C.byref(Rct(0,0,w,h)),None):raise RuntimeError("SVG render failed")
        if png(surfid,str(output).encode())!=0:raise RuntimeError("PNG write failed")
    finally: destroy(c);sdestroy(surfid);unref(hd)

assets={}
def asset(name,w,h,body):
    if name in assets:
        assert assets[name]==(w,h,body),name
        return name
    assets[name]=(w,h,body)
    return name
def passet(name,x,y,tint=None,a=0,pivot=None):
    w,h,b=assets[name]
    b=b.replace(WHITE,tint) if tint else b
    b=translate(b,x,y)
    if a:
        px,py=pivot or (x+w/2,y+h/2);b=turn(b,a,px,py)
    return b

def node(tag,**attrs):return E.Element(tag,{k:str(v) for k,v in attrs.items()})
def add(p,tag,**attrs):
    c=node(tag,**attrs);p.append(c);return c
def rectbox(x=0,y=0,w=480,h=480):return dict(x=int(round(x)),y=int(round(y)),width=int(w),height=int(h))
def group(p,name,**kw):return add(p,"Group",name=name,**(rectbox()|kw))
def transform(p,k,v):return add(p,"Transform",target=k,value=v)
def variant(p,visible):return add(p,"Variant",mode="AMBIENT",target="alpha",value=255 if visible else 0)
def modegroup(p,name,ambient):
    g=group(p,name,alpha=0 if ambient else 255);variant(g,ambient);return g
def image(p,name,x,y,tint=None,angle=None,pivot=None,tx=None,ty=None):
    w,h,_=assets[name];kw=rectbox(x,y,w,h)
    if tint:kw["tintColor"]=pick(tint)
    if isinstance(angle,(float,int)):kw["angle"]=f(angle)
    if pivot:kw|={"pivotX":pivot[0],"pivotY":pivot[1]}
    im=add(p,"PartImage",**kw)
    if tint:color_attr(im,"tintColor",tint)
    if isinstance(angle,str):transform(im,"angle",angle)
    if tx is not None:transform(im,"x",tx)
    if ty is not None:transform(im,"y",ty)
    add(im,"Image",resource=name);return im
def condition(p,expressions):
    c=add(p,"Condition");e=add(c,"Expressions")
    for n,v in expressions:
        a=add(e,"Expression",name=n);a.text=v
    return c
def cmp(p,name):return add(p,"Compare",expression=name)
def choose(p,expr,items,builder,name="v"):
    vals=list(items); c=condition(p,[(f"{name}{i}",f"({expr}) == {v}") for i,v in enumerate(vals)])
    for i,v in enumerate(vals):builder(cmp(c,f"{name}{i}"),v)
    return c
def local(p,zone):add(p,"Localization",timeZone=zone)
def draw(p):return add(p,"PartDraw",**rectbox())
def dcircle(p,x,y,r,col):
    sh=add(p,"Ellipse",x=f(x-r),y=f(y-r),width=f(2*r),height=f(2*r));fill=add(sh,"Fill",color=pick(col));color_attr(fill,"color",col)
def dline(p,x,y,x2,y2,col,w):
    sh=add(p,"Line",startX=f(x),startY=f(y),endX=f(x2),endY=f(y2));stroke=add(sh,"Stroke",color=pick(col),thickness=f(w),cap="ROUND");color_attr(stroke,"color",col)
def speak(p,string,*exprs):
    sr=add(p,"ScreenReader",stringId=string)
    for ex in exprs:add(sr,"Parameter",expression=ex)
def wordmask(name,text,style,h,maxw,w,ht,spacing=.07,outline=False,sw=20):
    return asset(name,w,ht,word(text,style,h,w/2,ht/2,"none" if outline else WHITE,maxw,spacing,WHITE if outline else None,sw))

HOUR="([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])"
HOUR12="[HOUR_0_11]"
MIN="[MINUTE]"
SEC="[SECOND]"

# A named editor palette chooses genuine WFF4 color transforms. The original
# colors are initial values, and masks are reused across options and modes.
PALETTE_IDS=("original","p1","p2")
def spec(*colors):return colors
def pick(value,palette="original"):
    return value[PALETTE_IDS.index(palette)] if isinstance(value,tuple) else value
def rgbexpr(c):return "colorRgb("+",".join(str(int(c[i:i+2],16)) for i in (1,3,5))+")"
def color_attr(e,k,value):
    if isinstance(value,tuple):
        e.set(k,value[0])
        if len(set(value))>1:
            exp=f'[CONFIGURATION.palette] == "p1" ? {rgbexpr(value[1])} : [CONFIGURATION.palette] == "p2" ? {rgbexpr(value[2])} : {rgbexpr(value[0])}'
            transform(e,k,exp)
    else:e.set(k,value)
def color_mix(lo,hi,t):return tuple(mix(a,b,t) for a,b in zip(lo,hi))
def user_configs(wf,name):
    uc=add(wf,"UserConfigurations")
    pal=add(uc,"ListConfiguration",id="palette",displayName="setting_palette",defaultValue="original")
    for i,v in enumerate(PALETTE_IDS):add(pal,"ListOption",id=v,displayName=f"palette_{v}")
    if name in ("Floret","Pleat"):
        opt=add(uc,"ListConfiguration",id="motion",displayName="setting_motion",defaultValue="animated")
        for v in ("animated","still"):add(opt,"ListOption",id=v,displayName=f"motion_{v}")
    else:
        opt=add(uc,"ListConfiguration",id="hour_format",displayName="setting_hour_format",defaultValue="device")
        for v in ("device","h24","h12"):add(opt,"ListOption",id=v,displayName=f"format_{v}")
MOTION='([CONFIGURATION.motion] == "animated" ? [SECOND] : 0)'
FLORET_MOTION='([CONFIGURATION.motion] == "animated" ? [SECOND] : 8)'
# Boolean literal support is unnecessary; use direct disjunction over the three
# named options (native config equality and the platform preference).
DUET_24='([CONFIGURATION.hour_format] == "h24" || ([CONFIGURATION.hour_format] == "device" && [IS_24_HOUR_MODE]))'
DUET_HOUR=f'({DUET_24} ? [HOUR_0_23] : [HOUR_1_12])'

FLORET_COLORS={
 False: dict(
    low=spec("#541035","#172853","#233B18"),high=spec("#FF4F95","#5BBEFF","#89CE4E"),
    hour=spec("#FFAC5E","#A0F2C7","#FFD084"),label=spec("#29110A","#10251E","#2C1A07"),
    major=spec("#FFF2F4","#E5F5FF","#F6FFE9"),minor=spec("#CDAFBE","#AAC5D8","#B4C69E"),
    hand=spec("#FFF5F4","#E5F8FF","#FFF7DE"),hub=spec("#FFF281","#C5F4A1","#B6EF9B")),
 True: dict(
    low=spec("#2B1124","#111B2B","#192516"),high=spec("#74304F","#254F68","#405B2C"),
    hour=spec("#B57B49","#729D89","#A37A3A"),label=spec("#28150E","#142820","#2A1A08"),
    major=spec("#B4A0AA","#99AFBE","#ADB798"),minor=spec("#574452","#455866","#4B543F"),
    hand=spec("#D8C8CC","#C4D9E4","#D9D2B5"),hub=spec("#D9C76B","#A5C986","#A5C986"))
}
def floret_petal_color(ambient,d):
    pal=FLORET_COLORS[ambient];phase=(1+math.cos(math.radians(d*6)))/2
    return color_mix(pal["low"],pal["high"],phase**1.48)
# FLORET: one shared white mask per original phase; editor tint and mode select
# colors without duplicating the geometry or time-bearing frames.
def petal_body(length,w,col,stroke=False):
    y=240-length
    d="M240 227 C"+','.join(map(f,[240-w*.29,179,240-w,y+length*.43,240-w,y+1.35*w]))+" C"+','.join(map(f,[240-w,y-.45*w,240+w,y-.45*w,240+w,y+1.35*w]))+" C"+','.join(map(f,[240+w,y+length*.43,240+w*.29,179,240,227]))+"Z"
    return path(d,"none" if stroke else col,f'stroke="{col}" stroke-width="2.6" stroke-linejoin="round"' if stroke else "")
def floret_assets():
    for d in range(31):
        phase=(1+math.cos(math.radians(d*6)))/2
        asset(f"petal_{d}",76,224,translate(petal_body(154+43*phase,21+7*phase,WHITE),-202,-16))
    asset("petal_hour",76,224,translate(petal_body(208,31,WHITE),-202,-16))
    for i in range(1,13):wordmask(f"hour_{i}",i,"solid",24,44,54,34)
def floret_hand(hour,minute,ambient,palette):
    col=pick(FLORET_COLORS[ambient]["hand"],palette);w=6 if ambient else 7
    split=abs(((minute*6-hour*30+540)%360)-180)<13
    parts=[(0,133),(188,214)] if split else [(0,214)]
    return turn(''.join(line(240,240-r0,240,240-r1,col,w) for r0,r1 in parts),minute*6)
def floret_xml(sc):
    floret_assets()
    for ambient in (False,True):
        pal=FLORET_COLORS[ambient]
        g=modegroup(sc,"ambient_flower" if ambient else "active_flower",ambient)
        d=draw(g)
        for i in range(60):
            dcircle(d,*pos(i*6,220),(2.7 if i%5==0 else 1.5) if ambient else (3 if i%5==0 else 1.95),pal["major" if i%5==0 else "minor"])
        for i in range(12):
            c=condition(g,[("hour",f"{HOUR12} == {i}")])
            image(cmp(c,"hour"),"petal_hour",202,16,pal["hour"],angle=i*30,pivot=(.5,1))
            default=add(c,"Default")
            if ambient:
                phase=abs((i*5-8+90)%60-30)
                image(default,f"petal_{phase}",202,16,floret_petal_color(True,phase),angle=i*30,pivot=(.5,1))
            else:
                # The motion preference is a string choice; the ternary result
                # is still integer, preserving typed phase equality.
                wrapped=f"(({i*5} - {FLORET_MOTION} + 60) % 60)"
                delta=f"({wrapped} <= 30 ? {wrapped} : 60 - {wrapped})"
                choose(default,delta,range(31),lambda p,v,i=i:image(p,f"petal_{v}",202,16,floret_petal_color(False,v),angle=i*30,pivot=(.5,1)))
        def label(p,i):
            x,y=pos(i*30,161);image(p,f"hour_{i or 12}",x-27,y-17,pal["label"])
        choose(g,HOUR12,range(12),label)
        hand=group(g,"minute_hand");transform(hand,"angle",f"{MIN} * 6")
        wrapped=f"(({MIN} * 6 - {HOUR12} * 30 + 360) % 360)"
        c=condition(hand,[("avoid_label",f"{wrapped} <= 12 || {wrapped} >= 348")])
        d=draw(cmp(c,"avoid_label"));col=pal["hand"];w=6 if ambient else 7
        dline(d,240,240,240,107,col,w);dline(d,240,52,240,26,col,w)
        dline(draw(add(c,"Default")),240,240,240,26,col,w)
        d=draw(g);dcircle(d,240,240,16,BLACK);dcircle(d,240,240,8.5 if ambient else 10.5,pal["hub"])
    spoken=group(sc,"read_time");speak(spoken,"spoken_time",HOUR12+" == 0 ? 12 : "+HOUR12,"[MINUTE_Z]")
def floret_proof(h,m,s,ambient=False,mode24=True,when=None,palette="original",motion="animated",hour_format="device"):
    h=h%12;out=[];pal=FLORET_COLORS[ambient]
    for i in range(60):
        out.append(circle(*pos(i*6,220),(2.7 if i%5==0 else 1.5) if ambient else (3 if i%5==0 else 1.95),pick(pal["major" if i%5==0 else "minor"],palette)))
    for i in range(12):
        if i==h: name="petal_hour";col=pal["hour"]
        else:
            phase=abs((i*5-(8 if ambient or motion=="still" else s)+90)%60-30)
            name=f"petal_{phase}";col=floret_petal_color(ambient,phase)
        out.append(passet(name,202,16,pick(col,palette),a=i*30,pivot=(240,240)))
    x,y=pos(h*30,161);out.append(passet(f"hour_{h or 12}",round(x-27),round(y-17),pick(pal["label"],palette)))
    out.append(floret_hand(h,m,ambient,palette))
    out.append(circle(240,240,16,BLACK)+circle(240,240,8.5 if ambient else 10.5,pick(pal["hub"],palette)))
    return ''.join(out)

# PLEAT: 16 genuine contour layers retain exact fractional offsets in both
# animated and still states, all color choices reuse the same numeral masks.
PLEAT_XY=[(182,156,1),(282,322,-1)]
PLEAT_COLORS={
 False: (spec("#DFCCFF","#FFE1BE","#CDEBFF"),spec("#7980FF","#F57E70","#4BC9BD"),spec("#D4F87B","#A9F4D9","#F7CF72")),
 True: (spec("#5E5275","#67533F","#4D5B70"),spec("#3E4980","#703E37","#315F58"),spec("#657939","#4B685B","#6B5B37"))
}
PLEAT_LO=spec("#050618","#080708","#04090C")
def pleat_assets():
    for n in range(60):
        wordmask(f"pair_{n:02d}",f"{n:02d}","solid",145,246,260,162,.06)
        wordmask(f"edge_{n:02d}",f"{n:02d}","solid",145,246,260,162,.06,True)
    asset("sparkle",48,48,translate(path("M0 -24 Q4 -4 24 0 Q4 4 0 24 Q-4 4 -24 0 Q-4 -4 0 -24Z",WHITE),24,24))
def pleat_xml(sc):
    pleat_assets()
    for ambient in (False,True):
        g=modegroup(sc,"ambient_pleat" if ambient else "active_pleat",ambient)
        for idx,(cx,cy,direction) in enumerate(PLEAT_XY):
            fg=PLEAT_COLORS[ambient][idx]
            def row(p,n,cx=cx,cy=cy,direction=direction,fg=fg):
                x,y=cx-130,cy-81
                rowg=group(p,f"numeral_{n:02d}")
                for j in range(16,0,-1):
                    t=j/16;dx=direction*t*126;dy=90*t*t
                    edge=color_mix(PLEAT_LO,fg,(.64 if ambient else .7)*(1-t)**2.1)
                    tx=f(x+dx) if ambient else f"{f(x + dx)} + {f(direction*t*12)} * sin(rad(6 * {MOTION}))"
                    yy=y+dy;ty=f(yy)
                    image(rowg,f"pair_{n:02d}",x+dx,yy,BLACK,tx=tx,ty=ty)
                    image(rowg,f"edge_{n:02d}",x+dx,yy,edge,tx=tx,ty=ty)
                image(rowg,f"pair_{n:02d}",x,y,fg)
            choose(g,HOUR if idx==0 else MIN,range(24 if idx==0 else 60),row)
        # Decorative sparkle, independent from the time-bearing relief.
        # The platform interpolates the one-second angular target; no
        # millisecond expression or extra image sequence is needed.
        star=image(g,"sparkle",344,79,PLEAT_COLORS[ambient][2],angle=0 if ambient else f"{MOTION} * 6")
        if not ambient:
            add(star.find("Transform[@target='angle']"),"Animation",duration="1",fps="15",angleDirection="CLOCKWISE",interpolation="LINEAR")
    spoken=group(sc,"read_time");speak(spoken,"spoken_time",HOUR,"[MINUTE_Z]")
def pleat_proof(h,m,s,ambient=False,mode24=True,when=None,palette="original",motion="animated",hour_format="device"):
    h=h if mode24 else h%12 or 12
    out=[]
    for idx,(n,(cx,cy,direction)) in enumerate(zip((h,m),PLEAT_XY)):
        x,y=cx-130,cy-81;fg=PLEAT_COLORS[ambient][idx]
        for j in range(16,0,-1):
            t=j/16;xx=x+direction*t*(126+(0 if ambient or motion=="still" else 12*math.sin(math.radians(s*6))));yy=y+90*t*t
            out.append(passet(f"pair_{n:02d}",xx,yy,BLACK))
            out.append(passet(f"edge_{n:02d}",xx,yy,pick(color_mix(PLEAT_LO,fg,(.64 if ambient else .7)*(1-t)**2.1),palette)))
        out.append(passet(f"pair_{n:02d}",x,y,pick(fg,palette)))
    out.append(passet("sparkle",344,79,pick(PLEAT_COLORS[ambient][2],palette),a=0 if ambient or motion=="still" else s*6))
    return ''.join(out)

# DUET: real IANA local time; the format preference overrides only hour display,
# never local clocks or DST. Separate cropped quadrant masks eliminate full-face
# duplicate background bitmaps.
ICE="#AED8FF";SUN="#FFD659";MILK="#FFF4E2"
DUET_CITY=[("LON","Europe/London",110,86,166,134,168,91,173,184,104),
           ("ALA","Asia/Almaty",96,279,156,152,353,89,143,154,100)]
DUET_COLORS={
 False: (spec(ICE,"#F3C2FF","#C9D5DF"),spec(SUN,"#8CE5D6","#FF9E89"),spec(MILK,"#FFF4E8","#F7F3ED"),spec("#0E172C","#22132A","#151D25"),spec("#291B0B","#0D2A25","#2C1613")),
 True: (spec("#6B8CAB","#796087","#78838D"),spec("#9E8846","#518F84","#956553"),spec("#A19886","#A19886","#A19886"),spec("#060A13","#100819","#090D11"),spec("#110A04","#07120D","#130907"))
}
def duet_assets():
    asset("quadrant_lon",240,240,path("M240 0V240H0 A240 240 0 0 1 240 0Z",WHITE))
    asset("quadrant_ala",240,240,translate(path("M0 240H240V480 A240 240 0 0 1 0 240Z",WHITE),0,-240))
    asset("moon",40,40,'<defs><mask id="mooncut"><circle cx="20" cy="20" r="16" fill="white"/><circle cx="28" cy="13" r="14" fill="black"/></mask></defs><circle cx="20" cy="20" r="16" fill="#FFFFFF" mask="url(#mooncut)"/>')
    asset("sun",40,40,circle(20,20,9,WHITE)+''.join(turn(line(20,6,20,2,WHITE,3.2),i*45,20,20) for i in range(8)))
    for label,zone,ix,iy,lx,cx,cy,h,mw,w,ht in DUET_CITY:
        p=label.lower()
        wordmask(f"label_{p}",label,"tiny",22,61 if label=="LON" else 62,68,28)
        for n in range(24):wordmask(f"{p}_{n:02d}",f"{n:02d}","soft",h,mw,w,ht)
    for n in range(60):wordmask(f"minute_{n:02d}",f"{n:02d}","slim",153,151,164,168,.085)
    for tag in ("AM","PM"):wordmask(f"period_{tag.lower()}",tag,"tiny",12,27,30,18)
def duet_xml(sc):
    duet_assets()
    for ambient in (False,True):
        g=modegroup(sc,"ambient_duet" if ambient else "active_duet",ambient)
        cols=DUET_COLORS[ambient]
        image(g,"quadrant_lon",0,0,cols[3]);image(g,"quadrant_ala",0,240,cols[4])
        for idx,(label,zone,ix,iy,lx,cx,cy,h,mw,w,ht) in enumerate(DUET_CITY):
            col=cols[idx];p=label.lower();cg=group(g,f"{p}_time");local(cg,zone)
            icon=condition(cg,[("day","[HOUR_0_23] >= 6 && [HOUR_0_23] < 18")])
            image(cmp(icon,"day"),"sun",ix-20,iy-20,col)
            image(add(icon,"Default"),"moon",ix-20,iy-20,col)
            image(cg,f"label_{p}",lx-34,iy-14,cols[2])
            clock12=condition(cg,[("am",f"!{DUET_24} && [AMPM_STATE] == 0"),("pm",f"!{DUET_24} && [AMPM_STATE] == 1")])
            image(cmp(clock12,"am"),"period_am",lx+37,iy-9,cols[2])
            image(cmp(clock12,"pm"),"period_pm",lx+37,iy-9,cols[2])
            choose(cg,DUET_HOUR,range(24),lambda q,n,p=p,cx=cx,cy=cy,w=w,ht=ht,col=col:image(q,f"{p}_{n:02d}",cx-w/2,cy-ht/2,col))
            speak(cg,f"spoken_{p}",DUET_HOUR,"[MINUTE_Z]")
        for i,y in enumerate((221,259)):
            d=draw(g);dcircle(d,253,y,10.5,cols[i])
        mg=group(g,"shared_minutes");local(mg,"Asia/Almaty")
        choose(mg,MIN,range(60),lambda p,n:image(p,f"minute_{n:02d}",268,156,cols[2]))
def duet_proof(h,m,s,ambient=False,mode24=True,when=None,palette="original",motion="animated",hour_format="device"):
    if when is None:when=datetime(2026,12,27,h,m,s,tzinfo=ZoneInfo("Asia/Almaty"))
    assert when.tzinfo
    mode24=mode24 if hour_format=="device" else hour_format=="h24"
    cols=[pick(v,palette) for v in DUET_COLORS[ambient]]
    out=[passet("quadrant_lon",0,0,cols[3]),passet("quadrant_ala",0,240,cols[4])]
    times=[]
    for idx,(label,zone,ix,iy,lx,cx,cy,hh,mw,w,ht) in enumerate(DUET_CITY):
        localtime=when.astimezone(ZoneInfo(zone));times.append(localtime)
        hour=localtime.hour if mode24 else localtime.hour%12 or 12
        col=cols[idx];p=label.lower()
        out.append(passet("sun" if 6<=localtime.hour<18 else "moon",ix-20,iy-20,col))
        out.append(passet(f"label_{p}",lx-34,iy-14,cols[2]))
        if not mode24:out.append(passet("period_am" if localtime.hour<12 else "period_pm",lx+37,iy-9,cols[2]))
        out.append(passet(f"{p}_{hour:02d}",cx-w/2,cy-ht/2,col))
    assert times[0].minute==times[1].minute
    for i,y in enumerate((221,259)):out.append(circle(253,y,10.5,cols[i]))
    out.append(passet(f"minute_{times[1].minute:02d}",268,156,cols[2]))
    return ''.join(out)

# Optional native complication slots. The EMPTY branch draws nothing.
# Slot coordinates, corner radii and all layer bounds are shared by XML and
# fixture renderer. Floret reserves its hub only while a provider is present.
DATA_SLOTS={
    "Floret": [(164,204,152,72,"slot_center")],
    "Pleat": [(316,64,104,78,"slot_top")],
    "Duet": [(280,70,132,78,"slot_top"),(280,332,132,78,"slot_bottom")],
}
DATA_TYPES=("SHORT_TEXT","RANGED_VALUE","GOAL_PROGRESS","MONOCHROMATIC_IMAGE","EMPTY")
CP_TEXT="[COMPLICATION.TEXT]"
CP_TITLE="[COMPLICATION.TITLE]"
CP_ICON="[COMPLICATION.MONOCHROMATIC_IMAGE]"
CP_AOD_ICON="[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]"
RANGE_VALUE="[COMPLICATION.RANGED_VALUE_VALUE]"
RANGE_MIN="[COMPLICATION.RANGED_VALUE_MIN]"
RANGE_MAX="[COMPLICATION.RANGED_VALUE_MAX]"
GOAL_VALUE="[COMPLICATION.GOAL_PROGRESS_VALUE]"
GOAL_MAX="[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE]"
FALLBACK_ICON="monitoring"
def data_colors(name,ambient,i):
    if name=="Floret":
        pal=FLORET_COLORS[ambient]
        return pal["hand"],pal["hour"],color_mix(spec(BLACK,BLACK,BLACK),pal["hour"],.32)
    if name=="Pleat":
        colors=PLEAT_COLORS[ambient]
        return colors[0],colors[2],color_mix(spec(BLACK,BLACK,BLACK),colors[2],.42)
    colors=DUET_COLORS[ambient]
    # Two independently enabled Duet metrics require slightly lower ambient
    # output; only selected complications are dimmed, never base artwork.
    if ambient:colors=tuple(color_mix(spec(BLACK,BLACK,BLACK),v,.64) for v in colors)
    return colors[2],colors[i],color_mix(spec(BLACK,BLACK,BLACK),colors[i],.42)

def symbol_body(name,col=WHITE):
    original=E.parse(ROOT/"source/symbols"/(name+".svg")).getroot()
    # Original Material Symbols SVG coordinates are 0 -960 960 960.
    paths="".join(path(p.attrib["d"],col) for p in original.iter("{http://www.w3.org/2000/svg}path"))
    return '<g transform="scale(.1) translate(0 960)">'+paths+'</g>'
def data_assets():
    asset("metric_fallback",96,96,symbol_body(FALLBACK_ICON))
def data_rect(parent,w,h,c):
    d=add(parent,"PartDraw",**rectbox(0,0,w,h))
    sh=add(d,"RoundRectangle",x=1,y=1,width=w-2,height=h-2,cornerRadiusX=h/2-1,cornerRadiusY=h/2-1)
    add(sh,"Fill",color=BLACK)
    stroke_shape=add(d,"RoundRectangle",**sh.attrib)
    st=add(stroke_shape,"Stroke",color=pick(c),thickness="1.5")
    color_attr(st,"color",c)
def data_text(p,text,x,y,w,h,size,color,weight="MEDIUM"):
    a=add(p,"PartText",**rectbox(x,y,w,h))
    t=add(a,"Text",align="CENTER",maxLines=1,isAutoSize="TRUE",ellipsis="TRUE")
    ft=add(t,"Font",family="SYNC_TO_DEVICE",size=size,weight=weight,color=pick(color))
    color_attr(ft,"color",color)
    tm=add(ft,"Template");tm.text="%s";add(tm,"Parameter",expression=text)
def provider_image(p,resource,c,w,y,size):
    a=add(p,"PartImage",**rectbox((w-size)//2,y,size,size),tintColor=pick(c))
    color_attr(a,"tintColor",c)
    add(a,"Image",resource=resource)
def icon_or_title(p,w,y,size,c,ambient,allow_title):
    # Prefer provider's dedicated ambient mono icon, then ordinary mono icon;
    # if neither exists prefer provider title, then a neutral data glyph.
    expressions=[];missing=[]
    if ambient:
        expressions.append(("ambient_icon",CP_AOD_ICON+' != ""'))
        missing.append(CP_AOD_ICON+' == ""')
    expressions.append(("provider_icon"," && ".join(missing+[CP_ICON+' != ""'])))
    missing.append(CP_ICON+' == ""')
    if allow_title:expressions.append(("provider_title"," && ".join(missing+[CP_TITLE+' != ""'])))
    cond=condition(p,expressions)
    if ambient:provider_image(cmp(cond,"ambient_icon"),CP_AOD_ICON,c,w,y,size)
    provider_image(cmp(cond,"provider_icon"),CP_ICON,c,w,y,size)
    if allow_title:data_text(cmp(cond,"provider_title"),CP_TITLE,8,y,w-16,size,19,c)
    provider_image(add(cond,"Default"),"metric_fallback",c,w,y,size)
def gauge(p,w,h,color,track,typ):
    val,lo,hi=(RANGE_VALUE,RANGE_MIN,RANGE_MAX) if typ=="RANGED_VALUE" else (GOAL_VALUE,"0.0",GOAL_MAX)
    c=condition(p,[("valid_range",f"{hi} > {lo}")])
    d=add(cmp(c,"valid_range"),"PartDraw",**rectbox(0,0,w,h))
    yy=h-10;left=w/4;right=w-left
    dline(d,left,yy,right,yy,track,3)
    # No invented percentages or units: only a normalized visual gauge.
    # Guard the denominator, then clamp to valid bounds.
    raw=f"clamp(({val} - {lo}) / ({hi} - {lo}), 0.0, 1.0)"
    c2=condition(p,[("positive",f"{hi} > {lo} && {val} > {lo}")])
    dr=add(cmp(c2,"positive"),"PartDraw",**rectbox(0,0,w,h))
    sh=add(dr,"Line",startX=f(left),startY=yy,endX=f(left),endY=yy)
    transform(sh,"endX",f"{f(left)} + {f(right-left)} * {raw}")
    st=add(sh,"Stroke",color=pick(color),thickness=3,cap="ROUND")
    color_attr(st,"color",color)
def complication_xml(sc,name):
    data_assets()
    for i,(x,y,w,h,label) in enumerate(DATA_SLOTS[name]):
        slot=add(sc,"ComplicationSlot",slotId=i+1,name=label,displayName=label,isCustomizable="TRUE",supportedTypes=" ".join(DATA_TYPES),**rectbox(x,y,w,h))
        add(slot,"DefaultProviderPolicy",defaultSystemProvider="EMPTY",defaultSystemProviderType="EMPTY")
        add(slot,"BoundingRoundBox",**rectbox(0,0,w,h),cornerRadius=h/2)
        for typ in DATA_TYPES:
            comp=add(slot,"Complication",type=typ)
            if typ=="EMPTY":continue
            for ambient in (False,True):
                g=modegroup(comp,"ambient_data" if ambient else "active_data",ambient)
                g.set("width",str(w));g.set("height",str(h))
                fg,accent,track=data_colors(name,ambient,i)
                data_rect(g,w,h,track)
                if typ=="MONOCHROMATIC_IMAGE":
                    size=42;icon_or_title(g,w,(h-size)//2,size,accent,ambient,False)
                    continue
                ranged=typ!="SHORT_TEXT"
                icon_or_title(g,w,5,23,accent,ambient,True)
                if ranged:
                    val=RANGE_VALUE if typ=="RANGED_VALUE" else GOAL_VALUE
                    expr=f'({CP_TEXT} != "" ? {CP_TEXT} : numberFormat("0.##", {val}))'
                else:expr=CP_TEXT
                y2=25;h2=h-y2-(15 if ranged else 6)
                data_text(g,expr,10,y2,w-20,h2,30 if w>=130 else 27,fg)
                if ranged:gauge(g,w,h,accent,track,typ)

# Source-derived host previews use sample provider data, never a runtime
# source. Provider glyphs are official Material Symbols, not a claim about
# any particular installed provider's art. System font rasterization differs.
def fixture_text(t,cx,cy,size,width,col):
    from PIL import ImageFont
    font=ImageFont.truetype("DejaVuSans.ttf",size)
    while font.getlength(t)>width and size>12:
        size-=1;font=ImageFont.truetype("DejaVuSans.ttf",size)
    while font.getlength(t)>width and len(t)>1:t=t[:-2]+"…"
    return f'<text x="{f(cx)}" y="{f(cy)}" font-family="DejaVu Sans, sans-serif" font-weight="500" font-size="{size}" text-anchor="middle" dominant-baseline="central" fill="{col}">{escape(t)}</text>'
def fixture_icon(name,w,y,size,c):
    return translate(f'<g transform="scale({size/96})">{symbol_body(name,c)}</g>',(w-size)//2,y)
FIXTURES={
    "temperature":dict(typ="SHORT_TEXT",text="-12°",icon="thermostat"),
    "heart":dict(typ="SHORT_TEXT",text="108",icon="favorite"),
    "battery":dict(typ="RANGED_VALUE",text="64%",icon="battery_full",value=64,lo=0,hi=100),
    "steps":dict(typ="GOAL_PROGRESS",text="12,345",icon="directions_walk",value=12345,lo=0,hi=10000),
    "title_only":dict(typ="SHORT_TEXT",text="−123.45",title="Custom"),
    "range_only":dict(typ="RANGED_VALUE",text="",value=42.75,lo=10,hi=80),
    "icon_only":dict(typ="MONOCHROMATIC_IMAGE",icon="calendar_today"),
    "invalid_range":dict(typ="RANGED_VALUE",text="5",value=5,lo=0,hi=0),
    "multilingual":dict(typ="SHORT_TEXT",text="ДАННЫЕ",title="ПУЛЬС"),
    "long_text":dict(typ="SHORT_TEXT",text="WWWWWWW",title="CUSTOM"),
    "empty_range":dict(typ="RANGED_VALUE",text="0",value=0,lo=0,hi=100),
    "below_range":dict(typ="RANGED_VALUE",text="-10",value=-10,lo=0,hi=100),
}
def data_fixture(name,i,case,ambient=False,palette="original"):
    x,y,w,h,label=DATA_SLOTS[name][i];v=FIXTURES[case]
    fg,accent,track=[pick(c,palette) for c in data_colors(name,ambient,i)]
    border=f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{h/2-1}" fill="{BLACK}" stroke="{track}" stroke-width="1.5"/>'
    if v["typ"]=="MONOCHROMATIC_IMAGE":return translate(border+fixture_icon(v["icon"],w,(h-42)//2,42,accent),x,y)
    ranged=v["typ"]!="SHORT_TEXT";ins=border
    if v.get("icon"):ins+=fixture_icon(v["icon"],w,5,23,accent)
    elif v.get("title"):ins+=fixture_text(v["title"],w/2,5+11.5,19,w-16,accent)
    else:ins+=fixture_icon(FALLBACK_ICON,w,5,23,accent)
    val=v.get("text") or f'{v["value"]:.2f}'.rstrip("0").rstrip(".")
    y2=25;h2=h-y2-(15 if ranged else 6)
    ins+=fixture_text(val,w/2,y2+h2/2,30 if w>=130 else 27,w-20,fg)
    if ranged and v["hi"]>v["lo"]:
        a,b=w/4,3*w/4;yy=h-10
        ins+=line(a,yy,b,yy,track,3)
        frac=max(0,min(1,(v["value"]-v["lo"])/(v["hi"]-v["lo"])))
        if frac:ins+=line(a,yy,a+(b-a)*frac,yy,accent,3)
    return translate(ins,x,y)
def data_previews(name,proof,t):
    p=ROOT/"previews"
    for case in FIXTURES:
        for ambient in (False,True):
            # Exercise the most difficult Floret hand directions, Pleat
            # wide digits, and both native Duet 12/24-hour formats.
            times={"Floret":(3,15,8),"Pleat":(8,58,23),"Duet":(23,59,50)}
            body=proof(*times[name],ambient=ambient,palette="original")
            body+=data_fixture(name,0,case,ambient)
            if len(DATA_SLOTS[name])==2:body+=data_fixture(name,1,"heart" if case!="heart" else "steps",ambient)
            render(wrap(body,round_mask=True),p/f"complication-{case}-{'aod' if ambient else 'active'}.png",480,480)
    for palette in PALETTE_IDS:
        for ambient in (False,True):
            body=proof(*t,ambient=ambient,palette=palette)
            body+=data_fixture(name,0,"temperature",ambient,palette)
            if len(DATA_SLOTS[name])==2:body+=data_fixture(name,1,"battery",ambient,palette)
            render(wrap(body,round_mask=True),p/f"complication-palette-{palette}-{'aod' if ambient else 'active'}.png",480,480)
    (p/"complication-fixtures.json").write_text(json.dumps(dict(note="Synthetic provider fixtures. The runtime uses actual Wear OS provider data; host font and glyphs are approximate.",fixtures=FIXTURES,slots=DATA_SLOTS[name]),indent=2)+"\n")


CONFIG={
    "Floret":(floret_xml,floret_proof,(10,11,8),"ANALOG"),
    "Pleat":(pleat_xml,pleat_proof,(17,36,29),"DIGITAL"),
    "Duet":(duet_xml,duet_proof,(10,24,0),"DIGITAL")
}
def make(name):
    maker,proof,t,clock=CONFIG[name]
    manifest=ROOT/"AndroidManifest.xml"
    if manifest.exists():
        import re
        old=manifest.read_text()
        new=re.sub(r'android:versionCode="[0-9]+"', 'android:versionCode="4"', old)
        new=re.sub(r'android:versionName="[^"]+"', 'android:versionName="1.3"', new)
        if new!=old:manifest.write_text(new)
    rd=ROOT/"res";drawdir=rd/"drawable-nodpi"
    for d in (drawdir,rd/"raw",rd/"values",rd/"xml",ROOT/"previews"):d.mkdir(parents=True,exist_ok=True)
    wf=node("WatchFace",width=480,height=480,clipShape="CIRCLE")
    add(wf,"Metadata",key="CLOCK_TYPE",value=clock)
    add(wf,"Metadata",key="PREVIEW_TIME",value='%02d:%02d:%02d'%t)
    user_configs(wf,name)
    info=rd/"xml/watch_face_info.xml"
    if info.exists():
        text=info.read_text().replace('Editable value="false"','Editable value="true"')
        if text!=info.read_text():info.write_text(text)
    sc=add(wf,"Scene",backgroundColor=BLACK)
    maker(sc)
    complication_xml(sc,name)
    if name == "Pleat":
        from optimize_relief import optimize
        optimize(wf)
        from native_palette import apply, metadata_and_strings
        apply(wf)
        from share_depth import share
        share(wf)
        metadata_and_strings(ROOT)
    E.indent(wf,space="  ");E.ElementTree(wf).write(rd/"raw/watchface.xml",encoding="utf-8",xml_declaration=True)
    for old in drawdir.glob("*.png"):
        if old.stem not in assets and old.stem!="preview":old.unlink()
    for n,(w,h,b) in assets.items():render(wrap(b,w,h),drawdir/(n+".png"),w,h)
    preview=wrap(proof(*t),round_mask=True)
    render(preview,drawdir/"preview.png",480,480)
    shutil.copyfile(drawdir/"preview.png",ROOT/"preview.png")
    (ROOT/"previews/active.svg").write_text(preview)
    render(preview,ROOT/"previews/active.png",1440,1440)
    aod=wrap(proof(*t,ambient=True),round_mask=True)
    (ROOT/"previews/ambient.svg").write_text(aod);render(aod,ROOT/"previews/ambient.png",1440,1440)
    for palette in PALETTE_IDS:
        for ambient in (False,True):
            render(wrap(proof(*t,ambient=ambient,palette=palette),round_mask=True),ROOT/"previews"/f"palette-{palette}-{'aod' if ambient else 'active'}.png",480,480)
    if name in ("Floret","Pleat"):
        for motion in ("animated","still"):
            render(wrap(proof(10,9,36,motion=motion),round_mask=True),ROOT/"previews"/f"motion-{motion}.png",480,480)
    else:
        for fmt in ("device","h24","h12"):
            render(wrap(proof(23,59,0,mode24=True,hour_format=fmt),round_mask=True),ROOT/"previews"/f"format-{fmt}.png",480,480)
    for h,m,s in [(0,0,0),(8,58,23),(11,11,41),(12,0,0),(23,59,50),(20,58,15),(3,15,0),(6,30,30)]:
        for ambient in (False,True):
            for mode in (True,False) if name!="Floret" else (True,):
                render(wrap(proof(h,m,s,ambient,mode),round_mask=True),ROOT/"previews"/f"stress-{h:02d}{m:02d}{s:02d}-{'aod' if ambient else 'active'}-{'24' if mode else '12'}.png",480,480)
    if name=="Duet":
        dates=[("spring-before",datetime(2026,3,29,0,59,59,tzinfo=timezone.utc)),("spring-after",datetime(2026,3,29,1,0,0,tzinfo=timezone.utc)),
               ("autumn-before",datetime(2026,10,25,0,59,59,tzinfo=timezone.utc)),("autumn-after",datetime(2026,10,25,1,0,0,tzinfo=timezone.utc)),
               ("rollover-almaty",datetime(2026,12,27,19,0,0,tzinfo=timezone.utc)),("rollover-london",datetime(2026,12,28,0,0,0,tzinfo=timezone.utc))]
        rows=[]
        for title,dt in dates:
            render(wrap(proof(0,0,dt.second,when=dt),round_mask=True),ROOT/"previews"/f"{title}.png",480,480)
            rows.append(dict(case=title,utc=dt.isoformat(),london=dt.astimezone(ZoneInfo("Europe/London")).isoformat(),almaty=dt.astimezone(ZoneInfo("Asia/Almaty")).isoformat()))
        (ROOT/"previews/timezone-proofs.json").write_text(json.dumps(rows,indent=2)+"\n")
    data_previews(name,proof,t)
    print(name,len(assets),"live assets; active/AOD and stress states rendered")

if __name__=="__main__":
    name=sys.argv[1] if len(sys.argv)>1 else json.loads((ROOT/"face.json").read_text())["name"]
    make(name)
