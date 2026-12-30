#!/usr/bin/env python3
"""Shear: original geometry port to WFF4 and source-derived proofs.
Python 3.10+, librsvg-2, libcairo, Pillow + DejaVu Sans (fixture proofs).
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
LETTERS=json.loads(Path(__file__).with_name("letters.json").read_text())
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
def node(tag,**attrs):return E.Element(tag,{k:str(v) for k,v in attrs.items()})
def add(p,tag,**attrs):
    c=node(tag,**attrs);p.append(c);return c
def rectbox(x=0,y=0,w=480,h=480):return dict(x=int(round(x)),y=int(round(y)),width=int(w),height=int(h))
def group(p,name,**kw):return add(p,"Group",name=name,**(rectbox()|kw))
def transform(p,k,v):return add(p,"Transform",target=k,value=v)
def variant(p,visible):return add(p,"Variant",mode="AMBIENT",target="alpha",value=255 if visible else 0,interpolation="EASE_IN_OUT")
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
def rgbexpr(c):return "colorRgb("+",".join(str(int(c[i:i+2],16)) for i in (1,3,5))+")"
def color_attr(e,k,value):
    if isinstance(value,tuple):
        e.set(k,value[0])
        if len(set(value))>1:
            exp=f'[CONFIGURATION.palette] == "paper" ? {rgbexpr(value[1])} : [CONFIGURATION.palette] == "mono" ? {rgbexpr(value[2])} : {rgbexpr(value[0])}'
            transform(e,k,exp)
    else:e.set(k,value)
def color_mix(lo,hi,t):return tuple(mix(a,b,t) for a,b in zip(lo,hi))

# Original three complete color schemes, including Paper's dark ambient.
PALETTE_IDS=("signal","paper","mono")
PALETTES=(
    ("#000000","#F7F4EC","#FF5028","#605D5B"),
    ("#EDE9DF","#191918","#DE3411","#ACA89F"),
    ("#000000","#F1F1EF","#F1F1EF","#555556"),
)
def spec(*colors):return colors
def pick(v,palette="signal"):return v[PALETTE_IDS.index(palette)] if isinstance(v,tuple) else v
def palette_col(i):return spec(*(p[i] for p in PALETTES))
def cols(ambient):
    if ambient:return BLACK,spec("#D2D0CC","#D2D0CC","#D2D0CC"),spec("#E35736","#E35736","#BFBFBD"),spec("#E35736","#E35736","#BFBFBD")
    return tuple(palette_col(i) for i in range(4))
def smooth(t):
    t=min(1,max(0,t));return t*t*(3-2*t)
def sat(x):return min(1,max(0,x))
def label_layout(s,minute,ambient):
    key="minute" if minute else "fine" if ambient else "hour"
    items=[LETTERS[key][c] for c in str(s)]
    start=items[0][1][0];last=items[-1];track=-30 if minute else -55
    width=sum(item[2]+track for item in items)-start-track-last[2]+last[1][2]
    k=36/1432 if minute else min(195/1432,246/width)
    offset=0
    if not minute:
        if len(items)==2:
            gap=(items[0][1][2]+items[0][2]+track+last[1][0])/2-start
            offset=(width/2-gap)*k
        elif s=="1":offset=4
    return items,start,track,width,k,offset
def label_art(s,x,y,col,a,minute=False,ambient=False,with_offset=True):
    items,start,track,width,k,off=label_layout(str(s),minute,ambient)
    offset=off*(1-smooth(abs(math.sin(math.radians(a)))/.38)) if with_offset else 0
    pen=-start
    paths=[]
    for tokens,_,adv in items:
        d=" ".join(str(v) for v in tokens)
        paths.append(translate(path(d,col),pen,0));pen+=adv+track
    return translate(f'<g transform="scale({f(k)} {f(-k)})">'+''.join(paths)+'</g>',x+offset-width*k/2,y+716*k)
def alpha(opacity,b):
    if opacity<=0:return ""
    if opacity>=1:return b
    return f'<g opacity="{f(opacity)}">{b}</g>'
def split(art,a,slit,shift):
    pieces=[]
    for side in (-1,1):
        x=240+slit*.5 if side>0 else -260-slit*.5
        body=f'<clipPath id="cut_{side}"><rect x="{f(x)}" y="-500" width="500" height="1000" fill="white"/></clipPath><g clip-path="url(#cut_{side})">{translate(turn(art,-a),0,shift*side)}</g>'
        pieces.append(body)
    return turn(''.join(pieces),a)
def state(time=36589,ambient=False,animate=True):
    m=int(math.floor(time/60))%60;h=int(math.floor(time/3600))%12 or 12;sec=time%60
    prev_m=(m-1)%60;prev_h=(int(math.floor((time-60)/3600))%12 or 12)
    q=smooth(sec/.38) if animate and not ambient else 1
    a=6*(m-1+q)
    shift=7-6.9*(math.sin(math.pi*q) if q!=1 else 0)
    return h,m,sec,prev_h,prev_m,q,a,shift
HOUR_W=280;HOUR_H=230;HOUR_X=100;HOUR_Y=125
MINUTE_W=72;MINUTE_H=52
def hour_asset(h,ambient):
    return f'{"fine" if ambient else "hour"}_{h}'
def source_assets():
    for ambient in (False,True):
        for h in range(1,13):
            asset(hour_asset(h,ambient),HOUR_W,HOUR_H,label_art(str(h),HOUR_W/2,HOUR_H/2,WHITE,0,ambient=ambient,with_offset=False))
    for m in range(60):
        asset(f'minute_{m:02d}',MINUTE_W,MINUTE_H,label_art(f'{m:02d}',MINUTE_W/2,MINUTE_H/2,WHITE,0,minute=True))

# Native WFF4 time expressions: exact original 380ms smoothstep and shifts.
S="[SECOND_MILLISECOND]"
U=f"clamp({S} / 0.38, 0.0, 1.0)"
Q=f"({U} * {U} * (3.0 - 2.0 * {U}))"
M="[MINUTE]";H="[HOUR_1_12]"
ANGLE_ACTIVE=f"(6.0 * ({M} - 1.0 + {Q}))"
ANGLE_AOD=f"({M} * 6.0)"
CURSOR=f"(-213.0 + 359.0 * {S} / 60.0)"
SHIFT=f"(7.0 - 6.9 * sin(rad(180.0 * {Q})))"
H_PREV=f"({H} == 1 ? 12 : {H} - 1)"
M_PREV=f"(({M} + 59) % 60)"
def hour_near(a):
    p=f"clamp(abs(sin(rad({a}))) / 0.38, 0.0, 1.0)"
    return f"(1.0 - {p} * {p} * (3.0 - 2.0 * {p}))"
def partdraw(p,x=0,y=0,w=480,h=480,**kwargs):return add(p,"PartDraw",**rectbox(x,y,w,h),**kwargs)
def fillrect(p,x,y,w,h,c):
    sh=add(p,"Rectangle",x=x,y=y,width=w,height=h);ft=add(sh,"Fill",color=pick(c));color_attr(ft,"color",c)
    return sh
def circle_shape(p,x,y,r,c):
    sh=add(p,"Ellipse",x=x-r,y=y-r,width=2*r,height=2*r);ft=add(sh,"Fill",color=pick(c));color_attr(ft,"color",c)
    return sh
def line_shape(p,x,y,x2,y2,c,w,cap="BUTT"):
    sh=add(p,"Line",startX=x,startY=y,endX=x2,endY=y2)
    st=add(sh,"Stroke",color=pick(c),thickness=w,cap=cap);color_attr(st,"color",c)
    return sh
def mask_side(parent,side,a,ambient,ink):
    # renderMode=MASK applies only within this outer Group. Rotate the mask
    # itself, not the numeral bitmap (no inverse raster rotation). The
    # original turn(a, translate(0, shift*side, turn(-a, art))) simplifies
    # exactly to this upright source translation in global coordinates.
    outer=group(parent,"left_cut" if side<0 else "right_cut")
    slit=13 if ambient else 15
    x=0 if side<0 else 240+slit/2
    mask=partdraw(outer,renderMode="MASK",pivotX="0.5",pivotY="0.5")
    transform(mask,"angle",a)
    fillrect(mask,x,0,240-slit/2,480,WHITE)
    src=group(outer,"upright_glyph")
    shift='7.0' if ambient else SHIFT
    transform(src,"x",f"({-side}.0 * ({shift}) * sin(rad({a})))")
    transform(src,"y",f"({side}.0 * ({shift}) * cos(rad({a})))")
    def show_hour(p,h):
        off=label_layout(str(h),False,ambient)[5]
        tx=f"{HOUR_X} + {f(off)} * {hour_near(a)}" if off else None
        image(p,hour_asset(h,ambient),HOUR_X,HOUR_Y,ink,tx=tx)
    def layer(p,expr,n):
        g=group(p,n);choose(g,expr,range(1,13),show_hour,name=n);return g
    current=layer(src,H,"current_hour")
    if not ambient:
        transform(current,"alpha",f"({M} == 0 ? round(255.0 * {Q}) : 255)")
        c=condition(src,[("changed_hour",f"{M} == 0 && {S} < 0.38")])
        previous=layer(cmp(c,"changed_hour"),H_PREV,"previous_hour")
        transform(previous,"alpha",f"round(255.0 * (1.0 - {Q}))")
def minute_tip(g,a,ambient,ink):
    def tip_layer(p,expr,dist,tag,alpha_value=None):
        gg=group(p,tag)
        if alpha_value:transform(gg,"alpha",alpha_value)
        # Both coordinates only depend on the current motion phase, not the
        # selected numeral or palette. Translate this common native group once.
        transform(gg,"x",f"(240.0 + ({dist}) * sin(rad({a})) - {MINUTE_W/2})")
        transform(gg,"y",f"(240.0 - ({dist}) * cos(rad({a})) - {MINUTE_H/2})")
        def build(q,m):
            image(q,f"minute_{m:02d}",0,0,ink)
        choose(gg,expr,range(60),build,name=tag)
    if ambient:tip_layer(g,M,"191.0","minute_live")
    else:
        tip_layer(g,M,f"(191.0 - 8.0 * (1.0 - {Q}))","minute_live",f"round(255.0 * {Q})")
        c=condition(g,[("minute_transition",f"{S} < 0.38")])
        tip_layer(cmp(c,"minute_transition"),M_PREV,f"(191.0 + 8.0 * {Q})","minute_previous",f"round(255.0 * (1.0 - {Q}))")
def rail(g,a,ambient,accent,rail_col):
    r=group(g,"minute_rail",pivotX="0.5",pivotY="0.5");transform(r,"angle",a)
    d=partdraw(r)
    line_shape(d,240,453,240,94,rail_col,2.6)
    if not ambient:
        # Line edge reverts from previous full track to new seconds cursor
        # while minute rotates, matching original state(frame) equation.
        sh=line_shape(d,240,453,240,94,accent,3.7)
        transform(sh,"endY",f"(240.0 - (146.0 + ({CURSOR} - 146.0) * {Q}))")
        dot=group(r,"travelling_second");transform(dot,"alpha",f"round(255.0 * {Q})")
        sh=circle_shape(partdraw(dot),240,453,5,accent)
        transform(sh,"y",f"(235.0 - {CURSOR})")
def watchface_xml():
    source_assets()
    wf=node("WatchFace",width=480,height=480,clipShape="CIRCLE")
    add(wf,"Metadata",key="CLOCK_TYPE",value="DIGITAL")
    add(wf,"Metadata",key="PREVIEW_TIME",value="08:19:46")
    cfg=add(wf,"UserConfigurations")
    pal=add(cfg,"ListConfiguration",id="palette",displayName="setting_palette",defaultValue="signal")
    for p in PALETTE_IDS:add(pal,"ListOption",id=p,displayName=f"palette_{p}")
    sc=add(wf,"Scene",backgroundColor=BLACK)
    for ambient in (False,True):
        bg,ink,accent,railcol=cols(ambient)
        a=ANGLE_AOD if ambient else ANGLE_ACTIVE
        g=modegroup(sc,"ambient_shear" if ambient else "active_shear",ambient)
        fillrect(partdraw(g),0,0,480,480,bg)
        for side in (-1,1):mask_side(g,side,a,ambient,ink)
        minute_tip(g,a,ambient,ink)
        rail(g,a,ambient,accent,railcol)
    spoken=group(sc,"read_time");speak(spoken,"spoken_time",H,"[MINUTE_Z]")
    complication_xml(sc)
    return wf

# Share the exact native geometry in host proofs. Native bitmap masks are
# additionally composited/raster-compared with the independent original JS.
def reference(time=36589,ambient=False,palette="signal",animate=True,asset_proof=False):
    h,m,s,prev_h,prev_m,q,a,shift=state(time,ambient,animate)
    bg,ink,accent,rail_col=[pick(c,palette) for c in cols(ambient)]
    def glyph(hour):
        if asset_proof:
            off=label_layout(str(hour),False,ambient)[5]*(1-smooth(abs(math.sin(math.radians(a)))/.38))
            return raster_image(hour_asset(hour,ambient),HOUR_X+off,HOUR_Y,ink)
        return label_art(str(hour),240,240,ink,a,ambient=ambient)
    body=alpha(1-q,glyph(prev_h))+alpha(q,glyph(h)) if h!=prev_h and q!=1 else glyph(h)
    out=split(body,a,13 if ambient else 15,shift)
    def tip(mi,dist):
        x,y=pos(a,dist)
        if asset_proof:return raster_image(f"minute_{mi:02d}",x-MINUTE_W/2,y-MINUTE_H/2,ink)
        return label_art(f"{mi:02d}",x,y,ink,a,minute=True)
    out+=alpha(1-q,tip(prev_m,191+8*q))+alpha(q,tip(m,191-8*(1-q)))
    def ln(a0,a1,c,w):
        x,y=pos(a,a0);xx,yy=pos(a,a1)
        return f'<path d="M{f(x)} {f(y)}L{f(xx)} {f(yy)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="butt"/>'
    out+=ln(-213,146,rail_col,2.6)
    if not ambient:
        cursor=-213+359*s/60
        length=146+(cursor-146)*q
        out+=ln(-213,length,accent,3.7)+alpha(q,circle(*pos(a,cursor),5,accent))
    return circle(240,240,240,bg)+out

# Optional provider slot chooses one edge capsule farther from the rotating
# line. The half-plane distance guarantee covers both 191±8 tip labels.
SLOT_X=96;SLOT_Y=54;SLOT_W=288;SLOT_H=62;CAP_W=104;CAP_H=62;CAP_ALT=SLOT_W-CAP_W
CP_TEXT="[COMPLICATION.TEXT]";CP_TITLE="[COMPLICATION.TITLE]"
CP_ICON="[COMPLICATION.MONOCHROMATIC_IMAGE]";CP_AOD_ICON="[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]"
DATA_TYPES=("SHORT_TEXT","RANGED_VALUE","GOAL_PROGRESS","MONOCHROMATIC_IMAGE","EMPTY")
RANGE_VALUE="[COMPLICATION.RANGED_VALUE_VALUE]";RANGE_MIN="[COMPLICATION.RANGED_VALUE_MIN]";RANGE_MAX="[COMPLICATION.RANGED_VALUE_MAX]"
GOAL_VALUE="[COMPLICATION.GOAL_PROGRESS_VALUE]";GOAL_MAX="[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE]"
def symbol_body(name,col=WHITE):
    svg=E.parse(ROOT/"source/symbols"/(name+".svg")).getroot()
    return '<g transform="scale(.1) translate(0 960)">'+''.join(path(p.attrib["d"],col) for p in svg.iter("{http://www.w3.org/2000/svg}path"))+'</g>'
def cap_position(a):
    # In hand frame: perpendicular component at x=±92, y=-155.
    L=abs(-92*math.cos(math.radians(a))-155*math.sin(math.radians(a)))
    R=abs(92*math.cos(math.radians(a))-155*math.sin(math.radians(a)))
    return 0 if L>=R else CAP_ALT
def cap_position_expr(a):
    co=f"cos(rad({a}))";si=f"sin(rad({a}))"
    return f"(abs(-92.0 * {co} - 155.0 * {si}) >= abs(92.0 * {co} - 155.0 * {si}) ? 0 : {CAP_ALT})"
def data_colors(ambient):
    bg,ink,accent,_=cols(ambient)
    if ambient:
        ink=color_mix(spec(BLACK,BLACK,BLACK),ink,.65)
        accent=color_mix(spec(BLACK,BLACK,BLACK),accent,.75)
        border=color_mix(spec(BLACK,BLACK,BLACK),ink,.30)
    else:border=spec("#323131","#C6C1B5","#353535")
    return bg,ink,accent,border
def data_text(parent,expression,y,h,size,c):
    pt=add(parent,"PartText",**rectbox(7,y,CAP_W-14,h))
    t=add(pt,"Text",align="CENTER",maxLines=1,isAutoSize="TRUE",ellipsis="TRUE")
    ft=add(t,"Font",family="SYNC_TO_DEVICE",size=size,weight="MEDIUM",color=pick(c))
    color_attr(ft,"color",c)
    tp=add(ft,"Template");tp.text="%s";add(tp,"Parameter",expression=expression)
def provider_image(p,res,c,y,size):
    a=add(p,"PartImage",**rectbox((CAP_W-size)//2,y,size,size),tintColor=pick(c))
    color_attr(a,"tintColor",c);add(a,"Image",resource=res)
def icon_or_title(p,y,size,c,ambient,allow_title=True):
    expressions=[];missing=[]
    if ambient:
        expressions.append(("ambient_icon",CP_AOD_ICON+' != ""'));missing.append(CP_AOD_ICON+' == ""')
    expressions.append(("icon"," && ".join(missing+[CP_ICON+' != ""'])));missing.append(CP_ICON+' == ""')
    if allow_title:expressions.append(("title"," && ".join(missing+[CP_TITLE+' != ""'])))
    cond=condition(p,expressions)
    if ambient:provider_image(cmp(cond,"ambient_icon"),CP_AOD_ICON,c,y,size)
    provider_image(cmp(cond,"icon"),CP_ICON,c,y,size)
    if allow_title:data_text(cmp(cond,"title"),CP_TITLE,y,size,16,c)
    provider_image(add(cond,"Default"),"metric_fallback",c,y,size)
def data_panel(p,bg,border):
    d=partdraw(p,0,0,CAP_W,CAP_H)
    rr=add(d,"RoundRectangle",x=1,y=1,width=CAP_W-2,height=CAP_H-2,cornerRadiusX=CAP_H/2-1,cornerRadiusY=CAP_H/2-1)
    ft=add(rr,"Fill",color=pick(bg));color_attr(ft,"color",bg)
    st=add(rr,"Stroke",color=pick(border),thickness=1.2);color_attr(st,"color",border)
def gauge(p,c,border,typ):
    v,lo,hi=(RANGE_VALUE,RANGE_MIN,RANGE_MAX) if typ=="RANGED_VALUE" else (GOAL_VALUE,"0.0",GOAL_MAX)
    valid=condition(p,[("valid",f"{hi} > {lo}")]);d=partdraw(cmp(valid,"valid"),0,0,CAP_W,CAP_H)
    line_shape(d,25,54,79,54,border,2.5,"ROUND")
    pos=condition(p,[("positive",f"{hi} > {lo} && {v} > {lo}")]);dr=partdraw(cmp(pos,"positive"),0,0,CAP_W,CAP_H)
    sh=line_shape(dr,25,54,25,54,c,2.5,"ROUND")
    transform(sh,"endX",f"25.0 + 54.0 * clamp(({v} - {lo}) / ({hi} - {lo}), 0.0, 1.0)")
def complication_xml(sc):
    asset("metric_fallback",96,96,symbol_body("monitoring"))
    slot=add(sc,"ComplicationSlot",slotId=1,name="adaptive_upper_data",displayName="slot_data",isCustomizable="TRUE",supportedTypes=" ".join(DATA_TYPES),**rectbox(SLOT_X,SLOT_Y,SLOT_W,SLOT_H))
    add(slot,"DefaultProviderPolicy",defaultSystemProvider="EMPTY",defaultSystemProviderType="EMPTY")
    add(slot,"BoundingBox",**rectbox(0,0,SLOT_W,SLOT_H))
    for typ in DATA_TYPES:
        c=add(slot,"Complication",type=typ)
        if typ=="EMPTY":continue
        for ambient in (False,True):
            g=modegroup(c,"ambient_metric" if ambient else "active_metric",ambient)
            g.set("width",str(CAP_W));g.set("height",str(CAP_H))
            transform(g,"x",cap_position_expr(ANGLE_AOD if ambient else ANGLE_ACTIVE))
            bg,ink,accent,border=data_colors(ambient);data_panel(g,bg,border)
            if typ=="MONOCHROMATIC_IMAGE":icon_or_title(g,13,36,accent,ambient,False);continue
            icon_or_title(g,4,19,accent,ambient)
            expr=CP_TEXT
            if typ!="SHORT_TEXT":
                val=RANGE_VALUE if typ=="RANGED_VALUE" else GOAL_VALUE
                expr=f'({CP_TEXT} != "" ? {CP_TEXT} : numberFormat("0.##", {val}))'
            data_text(g,expr,22,29 if typ=="SHORT_TEXT" else 24,25,ink)
            if typ!="SHORT_TEXT":gauge(g,accent,border,typ)
def fixture_text(t,cx,cy,size,w,col):
    from PIL import ImageFont
    font=ImageFont.truetype("DejaVuSans.ttf",size)
    while font.getlength(t)>w and size>12:
        size-=1;font=ImageFont.truetype("DejaVuSans.ttf",size)
    while font.getlength(t)>w and len(t)>1:t=t[:-2]+"…"
    return f'<text x="{f(cx)}" y="{f(cy)}" font-family="DejaVu Sans,sans-serif" font-weight="500" font-size="{size}" text-anchor="middle" dominant-baseline="central" fill="{col}">{escape(t)}</text>'
def fixture_icon(name,y,size,c):
    return translate(f'<g transform="scale({size/96})">{symbol_body(name,c)}</g>',(CAP_W-size)//2,y)
FIXTURES={
    "weather":dict(typ="SHORT_TEXT",text="-12°",icon="thermostat"),
    "battery":dict(typ="RANGED_VALUE",text="64%",icon="battery_full",value=64,lo=0,hi=100),
    "heart":dict(typ="SHORT_TEXT",text="108",icon="favorite"),
    "steps":dict(typ="GOAL_PROGRESS",text="12,345",icon="directions_walk",value=12345,lo=0,hi=10000),
    "title":dict(typ="SHORT_TEXT",text="ДАННЫЕ",title="ПУЛЬС"),
    "long":dict(typ="SHORT_TEXT",text="WWWWWWW",title="CUSTOM"),
    "range-only":dict(typ="RANGED_VALUE",text="",value=42.75,lo=10,hi=80),
    "invalid":dict(typ="RANGED_VALUE",text="5",value=5,lo=0,hi=0),
    "icon":dict(typ="MONOCHROMATIC_IMAGE",icon="calendar_today"),
}
def data_fixture(time,ambient,palette,case):
    a=state(time,ambient)[6];x=SLOT_X+cap_position(a)
    bg,ink,accent,border=[pick(c,palette) for c in data_colors(ambient)]
    b=f'<rect x="1" y="1" width="{CAP_W-2}" height="{CAP_H-2}" rx="{CAP_H/2-1}" fill="{bg}" stroke="{border}" stroke-width="1.2"/>'
    v=FIXTURES[case]
    if v["typ"]=="MONOCHROMATIC_IMAGE":return translate(b+fixture_icon(v["icon"],13,36,accent),x,SLOT_Y)
    if v.get("icon"):b+=fixture_icon(v["icon"],4,19,accent)
    elif v.get("title"):b+=fixture_text(v["title"],CAP_W/2,13.5,16,CAP_W-14,accent)
    else:b+=fixture_icon("monitoring",4,19,accent)
    ranged=v["typ"]!="SHORT_TEXT";val=v.get("text") or f'{v["value"]:.2f}'.rstrip("0").rstrip(".")
    b+=fixture_text(val,CAP_W/2,22+(24 if ranged else 29)/2,25,CAP_W-14,ink)
    if ranged and v["hi"]>v["lo"]:
        b+=line(25,54,79,54,border,2.5)
        frac=sat((v["value"]-v["lo"])/(v["hi"]-v["lo"]))
        if frac:b+=line(25,54,25+54*frac,54,accent,2.5)
    return translate(b,x,SLOT_Y)

# The source glyph assets are white masks, native tint colors are applied at
# render time. The proof uses actual PNG alpha masks for device-level QA.
import base64, io
from functools import lru_cache
@lru_cache(maxsize=None)
def tinted_png(name,c):
    from PIL import Image
    im=Image.open(ROOT/"res/drawable-nodpi"/(name+".png")).convert("RGBA")
    tint=Image.new("RGBA",im.size,c);tint.putalpha(im.getchannel("A"));out=io.BytesIO()
    tint.save(out,format="PNG");return base64.b64encode(out.getvalue()).decode()
def raster_image(name,x,y,c):
    w,h,_=assets[name]
    return f'<image x="{f(x)}" y="{f(y)}" width="{w}" height="{h}" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,{tinted_png(name,c)}"/>'
def make():
    sc=watchface_xml();E.indent(sc,space="  ");E.ElementTree(sc).write(ROOT/"res/raw/watchface.xml",encoding="utf-8",xml_declaration=True)
    rd=ROOT/"res/drawable-nodpi";prev=ROOT/"previews"
    rd.mkdir(exist_ok=True,parents=True);prev.mkdir(exist_ok=True)
    for existing in rd.glob("*.png"):
        if existing.stem not in assets and existing.stem!="preview":existing.unlink()
    for name,(w,h,b) in assets.items():
        # Compact fine AOD masks; double-resolution active masks maintain
        # edge quality on high-DPI watch displays.
        ratio=1 if name.startswith("fine_") else 2
        render(wrap(b,w,h),rd/(name+".png"),w*ratio,h*ratio)
    active=wrap(reference(asset_proof=True));aod=wrap(reference(ambient=True,asset_proof=True))
    render(active,rd/"preview.png",480,480);shutil.copyfile(rd/"preview.png",ROOT/"preview.png")
    for mode,svg in (("active",active),("ambient",aod)):
        render(svg,prev/(mode+".png"),1440,1440)
        # Small editable vector proof; runtime uses the exact same outlines.
        (prev/(mode+".svg")).write_text(wrap(reference(ambient=(mode=="ambient"))))
    for p in PALETTE_IDS:
        for ambient in (False,True):
            render(wrap(reference(ambient=ambient,palette=p,asset_proof=True)),prev/f"{p}-{'aod' if ambient else 'active'}.png",480,480)
    render(wrap(reference(12*3600,animate=False,asset_proof=True)),prev/"noon-static.png",480,480)
    render(wrap(reference(8*3600+38*60+39,asset_proof=True)),prev/"eight.png",480,480)
    # Native geometry stress times and source transition frame examples.
    stress=[(12,0,0),(1,30,0),(8,38,39),(11,59,59.90),(12,0,.00),(12,0,.095),(12,0,.19),(12,0,.285),(12,0,.38),(10,10,.19),(9,45,35),(3,15,40)]
    for i,(h,m,s) in enumerate(stress):
        t=h*3600+m*60+s
        for ambient in (False,True):
            render(wrap(reference(t,ambient,asset_proof=True)),prev/f"stress-{i:02d}-{'aod' if ambient else 'active'}.png",480,480)
    for i,case in enumerate(FIXTURES):
        t=(10*3600+((5+15*i)%60)*60+30)
        for ambient in (False,True):
            b=reference(t,ambient,asset_proof=True)+data_fixture(t,ambient,"signal",case)
            render(wrap(b),prev/f"data-{case}-{'aod' if ambient else 'active'}.png",480,480)
    print("Generated",len(assets),"shared masks; real WFF4 time expressions + optional provider")

if __name__=="__main__":make()
