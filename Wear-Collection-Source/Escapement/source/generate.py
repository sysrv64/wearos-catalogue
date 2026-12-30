#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Source-exact native WFF4 port of the approved Escapement V3.

All data is native. Typography is rasterized from the original authored
outlines, not replaced by a platform font; live measured glyph layout
reconstructs the original C++ word() ink geometry.
"""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from batch_static_draws import batch_static_draws
import argparse, hashlib, json, math, os, re, shutil, subprocess, tempfile
import xml.etree.ElementTree as ET
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PALETTES={
 'sage':('#EFF1E8','#B4CEAD','#172118','#9BA9AF','#39454A','#66747A','#121A15'),
 'steel':('#F0F2F5','#B9CEE0','#182631','#9AA9B9','#394650','#687687','#111820'),
 'mono':('#F1F1F1','#C6C6C6','#202020','#A4A4A4','#444444','#717171','#161616')}
def font(name):
 s=(ROOT/'source/concept/type.h').read_text().split('static const Glyph '+name+'[] = {')[1].split('};',1)[0]
 glyphs={}
 for line in s.splitlines():
  m=re.match(r"\{'(.)', R\"T\((.*)\)T\", ([^,]+), ([^,]+), ([^,]+), ([^,]+), ([^}]+)\},",line)
  if m:glyphs[m[1]]=(m[2],*map(float,m.groups()[2:]))
 assert len(glyphs)==39
 return glyphs
DIAL=font('dial');SMALL=font('small')
def fmt(x):return ('%.9f'%x).rstrip('0').rstrip('.') if isinstance(x,float) else str(x)
def measure(f,text,cap,tracking,limit):
 l,r,b,t,at=1e9,-1e9,1e9,-1e9,0.
 glyphs=[]
 for ch in text:
  if ch==' ':at+=470+tracking;continue
  path,gl,gb,gr,gt,adv=f[ch];glyphs.append((path,at))
  l=min(l,at+gl);r=max(r,at+gr);b=min(b,gb);t=max(t,gt);at+=adv+tracking
 k=min(cap/f['H'][4],limit/max(1,r-l),(cap+3)/max(1,t-b))
 return l,b,r,t,k,glyphs
def svg(w,h,body):
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*w}" height="{2*h}" viewBox="0 0 {w} {h}">{body}</svg>'
def centered(f,text,cap,tracking,limit,w,h):
 l,b,r,t,k,items=measure(f,text,cap,tracking,limit)
 x=w/2-k*(l+r)/2;y=h/2+k*(t+b)/2
 return svg(w,h,f'<g fill="#fff" transform="translate({fmt(x)} {fmt(y)}) scale({fmt(k)} {fmt(-k)})">'+''.join(f'<path transform="translate({fmt(at)} 0)" d="{p}"/>' for p,at in items)+'</g>')
BASE=73/DIAL['H'][4]
CROPS={}
for i,ch in enumerate('0123456789:'):
 p,l,b,r,t,adv=DIAL[ch]
 x0=math.floor(l*BASE)-2;y0=math.floor(-t*BASE)-2
 w=math.ceil(r*BASE)+2-x0;h=math.ceil(-b*BASE)+2-y0
 CROPS[ch]=(x0,y0,w,h)
def resource(ch):return 'glyph_colon' if ch==':' else 'glyph_'+ch
def glyph_svg(ch):
 x,y,w,h=CROPS[ch]
 return svg(w,h,f'<path fill="#fff" transform="translate({-x} {-y}) scale({fmt(BASE)} {fmt(-BASE)})" d="{DIAL[ch][0]}"/>')
def raster(text,dst,tmp):
 path=tmp/(dst.stem+'.svg');path.write_text(text)
 subprocess.run(['inkscape',str(path),f'--export-filename={dst}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 # Canonical zero-alpha RGB; tint is supplied by native WFF.
 with Image.open(dst) as im:
  alpha=im.convert('RGBA').getchannel('A');rgba=Image.new('RGBA',im.size,(255,255,255,0));rgba.putalpha(alpha);rgba.save(dst,optimize=True)
def gen_assets(out):
 out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='escapement-assets-') as ts:
  tmp=Path(ts)
  for ch in CROPS:raster(glyph_svg(ch),out/(resource(ch)+'.png'),tmp)
  for h in range(24):raster(centered(DIAL,f'{h:02}',43.5,-56,63,84,84),out/f'hour_{h:02}.png',tmp)
  for d in range(1,32):raster(centered(SMALL,f'DATE {d:02}',13,65,155,160,24),out/f'date_{d:02}.png',tmp)
  for m in range(0,61,10):raster(centered(SMALL,f'{m:02}',17,-28,30,34,24),out/f'label_{m:02}.png',tmp)
  for label in ('AM','PM'):raster(centered(SMALL,label,13,65,40,48,24),out/f'{label.lower()}.png',tmp)
  # Picker is rendered directly from the approved original C++ source.
  executable=tmp/'concept'
  subprocess.run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Werror',str(ROOT/'source/concept/Escapement.cpp'),'-o',str(executable)],check=True)
  preview=tmp/'preview.svg'
  with preview.open('wb') as f:subprocess.run([str(executable),'--size','480','--time','08:08:51','--date','10'],check=True,stdout=f)
  subprocess.run(['inkscape',str(preview),f'--export-filename={out/"preview.png"}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

# WFF authoring, only native Draw/Image/UserConfiguration/ComplicationSlot.
def N(p,tag,**attrs):return ET.SubElement(p,tag,{k:fmt(v) for k,v in attrs.items()})
def tr(p,target,value):N(p,'Transform',target=target,value=value)
def R(name):return '[REFERENCE.'+name+']'
def group(p,name,x=0,y=0,w=480,h=480,**attrs):return N(p,'Group',name=name,x=x,y=y,width=w,height=h,**attrs)
def draw(p,w=480,h=480,alpha=None):
 q=N(p,'PartDraw',x=0,y=0,width=w,height=h)
 if alpha is not None:q.set('alpha',str(round(alpha*255)))
 return q
def shape_val(node,key,v):
 if isinstance(v,str):tr(node,key,v)
 else:node.set(key,fmt(v))
def line(p,x1,y1,x2,y2,col,w,alpha=None):
 q=N(draw(p,alpha=alpha),'Line',startX=0,startY=0,endX=1,endY=1)
 N(q,'Stroke',color=col,thickness=w,cap='ROUND')
 for k,v in [('startX',x1),('startY',y1),('endX',x2),('endY',y2)]:shape_val(q,k,v)
 return q
def circle(p,cx,cy,r,fill=None,stroke=None,width=1,alpha=None):
 q=N(draw(p,alpha=alpha),'Ellipse',x=0,y=0,width=2*r,height=2*r)
 shape_val(q,'x',f'({cx})-{fmt(r)}' if isinstance(cx,str) else cx-r)
 shape_val(q,'y',f'({cy})-{fmt(r)}' if isinstance(cy,str) else cy-r)
 if fill:N(q,'Fill',color=fill)
 if stroke:N(q,'Stroke',color=stroke,thickness=width)
 return q
def arc(p,r,start,end,col,width,alpha=None):
 q=N(draw(p,alpha=alpha),'Arc',centerX=240,centerY=253,width=2*r,height=2*r,startAngle=start,endAngle=start if isinstance(end,str) else end,direction='CLOCKWISE')
 N(q,'Stroke',color=col,thickness=width,cap='ROUND')
 if isinstance(end,str):tr(q,'endAngle',end)
 return q
def image(p,res,x,y,w,h,tint=None,scl=None):
 # WFF static geometric x/y are integers; fractional geometry is preserved
 # with constant native transforms. Scale is around the image's top-left.
 q=N(p,'PartImage',x=int(x) if not isinstance(x,str) else 0,y=int(y) if not isinstance(y,str) else 0,width=w,height=h,pivotX=0,pivotY=0,**({'tintColor':tint} if tint else {}))
 N(q,'Image',resource=res)
 for k,v in [('x',x),('y',y)]:
  if isinstance(v,str) or v!=int(v):tr(q,k,v)
 if scl:tr(q,'scaleX',scl);tr(q,'scaleY',scl)
 return q
def condition(p,name,expr):
 c=N(p,'Condition');ex=N(c,'Expressions');N(ex,'Expression',name=name).text=expr
 return N(c,'Compare',expression=name)
def select(p,prefix,expression,values):
 c=N(p,'Condition');ex=N(c,'Expressions')
 vals=list(values)
 for v in vals:N(ex,'Expression',name=f'{prefix}{v}').text=f'({expression}) == {v}'
 return {v:N(c,'Compare',expression=f'{prefix}{v}') for v in vals}
def ref(p,name,expression):
 # Black pre-layer reference lines are evaluated before all visible layers.
 q=line(p,0,0,0,1,'#000000',1)
 tr(q,'startX',expression);N(q,'Reference',name=name,source='startX',defaultValue=0)
def fold(fn,items):
 items=list(items);result=items[0]
 for v in items[1:]:
  # WFF documents clamp(), not standalone min()/max(). Authored glyph metrics
  # are bounded by ±100000 design units, and scale factors are positive.
  result=f'clamp({result},-100000,{v})' if fn=='min' else f'clamp({result},{v},100000)'
 return result
def lookup(expr,vals):
 return '('+' : '.join(f'({expr}) == {i} ? {fmt(vals[i])}' for i in range(len(vals)-1))+' : '+fmt(vals[-1])+')'
def pos(a,r):
 sa=math.radians(a);return 240+r*math.sin(sa),253-r*math.cos(sa)
def dynpos(a,r):return f'240+{r}*sin(rad({a}))',f'253-{r}*cos(rad({a}))'
def lag(p,name,expr):ref(p,name,expr);return R(name)
def references(scene):
 calc=group(scene,'DataAndInkMetrics')
 N(calc,'Localization',locales='en_US',calendar='GREGORIAN')
 h=lag(calc,'hour','([CONFIGURATION.clock_format] == "h24" || ([CONFIGURATION.clock_format] == "device" && [IS_24_HOUR_MODE])) ? [HOUR_0_23] : [HOUR_1_12]')
 digits={0:f'floor({h}/10)',1:f'{h}%10',3:'floor([MINUTE]/10)',4:'[MINUTE]%10'}
 for i,expr in digits.items():
  d=lag(calc,f'd{i}',expr)
  for j,key in [(1,'l'),(2,'b'),(3,'r'),(4,'t'),(5,'a')]:
   ref(calc,f'd{i}{key}',lookup(d,[DIAL[str(v)][j] for v in range(3 if i==0 else 6 if i==3 else 10)]))
 for j,key in [(1,'l'),(2,'b'),(3,'r'),(4,'t'),(5,'a')]:ref(calc,'d2'+key,fmt(DIAL[':'][j]))
 ref(calc,'at0','0')
 for i in range(1,5):ref(calc,f'at{i}',f'{R(f"at{i-1}")}+{R(f"d{i-1}a")}-64')
 ref(calc,'left',R('d0l'))
 ref(calc,'right',R('at4')+'+'+R('d4r'))
 ref(calc,'bottom',fold('min',[R(f'd{i}b') for i in range(5)]))
 ref(calc,'top',fold('max',[R(f'd{i}t') for i in range(5)]))
 ref(calc,'k',fold('min',[fmt(BASE),f'330/clamp({R("right")}-{R("left")},1,100000)',f'76/clamp({R("top")}-{R("bottom")},1,100000)']))
 ref(calc,'ratio',f'{R("k")}/{fmt(BASE)}')
 ref(calc,'ambientAngle','-90+3*[MINUTE]')
 return calc
def main_time(p,col):
 k=R('k');ratio=R('ratio')
 for i in range(5):
  branches={':':p} if i==2 else {str(v):b for v,b in select(p,f'g{i}_',R(f'd{i}'),range(10)).items()}
  for ch,b in branches.items():
   x0,y0,w,h=CROPS[ch]
   x=f'240+{k}*({R(f"at{i}")}-({R("left")}+{R("right")})/2)+({x0})*{ratio}'
   y=f'344+{k}*({R("top")}+{R("bottom")})/2+({y0})*{ratio}'
   image(b,resource(ch),x,y,w,h,col,ratio)
def ambient_variant(p,aod):
 if aod:p.set('alpha','0')
 N(p,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
def dial(p,cs,aod):
 ink,sage,on,scale,track,subtle,surface=cs;angle=R('ambientAngle') if aod else '-90+3*([MINUTE]+[SECOND]/60.0)'
 arc(p,149,-90,90,track,1.5 if aod else 2.5)
 arc(condition(p,'elapsed',f'{angle}>-90'),149,-90,angle,sage,1.6 if aod else 3.2,.58 if aod else .9)
 for i in range(61):
  a=-90+3*i;major=i%10==0;mid=i%5==0
  if aod and not mid:continue
  inner=179-(14 if major else 9.5 if mid else 5.5)
  line(p,*pos(a,inner),*pos(a,179),ink if major else scale if mid else subtle,3.3 if major else 2.2 if mid else 1.5,(.84 if major else .70) if aod else 1)
  if major:
   x,y=pos(a,198.5);image(p,f'label_{i:02}',x-17,y-12,34,24,scale if aod else ink)
 main_time(p,ink)
 for d,b in select(p,'date_', '[DAY]', range(1,32)).items():image(b,f'date_{d:02}',160,393,160,24,scale)
 # 12h-only indicator. Default approved 24h face remains unchanged.
 fmt12='[CONFIGURATION.clock_format] == "h12" || ([CONFIGURATION.clock_format] == "device" && ![IS_24_HOUR_MODE])'
 ib=condition(p,'ampm',fmt12)
 for val,b in select(ib,'period_', '[AMPM_STATE]', range(2)).items():image(b,'am' if val==0 else 'pm',325,393,48,24,scale)
 if not aod:
  for i in range(13):
   x=161+158*i/12;major=i%3==0
   line(p,x,429-(4 if major else 2),x,429+(4 if major else 2),scale,2.1 if major else 1.3,.78 if major else .52)
  circle(p,'161+158*[SECOND]/60.0',429,4.4,'#000000',sage,1.6)
 # Exactly the approved round carriage and separate short radial pointer.
 cx,cy=dynpos(angle,124)
 line(p,*dynpos(angle,11),*dynpos(angle,80),track,1.8 if aod else 2.6)
 circle(p,240,253,10,'#000000',scale,1.4 if aod else 2.2)
 circle(p,240,253,3.3,sage)
 line(p,*dynpos(angle,169.5),*dynpos(angle,179),sage,2.1 if aod else 3.1)
 if aod:circle(p,cx,cy,42,'#000000',sage,1.8)
 else:
  circle(p,cx,cy,44,'#000000');circle(p,cx,cy,42,sage)
 for h,b in select(p,'hour_',R('hour'),range(24)).items():
  image(b,f'hour_{h:02}',f'({cx})-42',f'({cy})-42',84,84,sage if aod else on)
def provider(scene):
 # Bounds proven outside carrier sweep and the fixed primary time.
 slot=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=192,y=265,width=96,height=36,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 N(slot,'BoundingRoundBox',x=0,y=0,width=96,height=36,cornerRadius=18)
 N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
 for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY'):
  c=N(slot,'Complication',type=typ)
  if typ=='EMPTY':continue
  # Native supplied imagery/text; no fabricated measurement or icon fallback.
  if typ=='MONOCHROMATIC_IMAGE':image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',36,6,24,24,'#EFF1E8');continue
  expr='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
  def ct(p,x,w):
   text=N(N(p,'PartText',x=x,y=0,width=w,height=36),'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
   font=N(text,'Font',family='SYNC_TO_DEVICE',size=18,color='#EFF1E8');template=N(font,'Template');template.text='%s';N(template,'Parameter',expression=expr)
  ic=condition(c,'icon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE])>0')
  image(ic,'[COMPLICATION.MONOCHROMATIC_IMAGE]',4,6,24,24,'#EFF1E8');ct(ic,31,62)
  ct(condition(c,'noicon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE])==0'),0,96)
def build_xml(path):
 w=ET.Element('WatchFace',width='480',height='480')
 N(w,'Metadata',key='CLOCK_TYPE',value='ANALOG');N(w,'Metadata',key='PREVIEW_TIME',value='08:08:51')
 u=N(w,'UserConfigurations')
 for id,default,options in [('palette','sage',list(PALETTES)),('clock_format','h24',['h24','device','h12'])]:
  conf=N(u,'ListConfiguration',id=id,displayName=id,defaultValue=default)
  for opt in options:N(conf,'ListOption',id=opt,displayName=opt)
 scene=N(w,'Scene',backgroundColor='#000000')
 references(scene)
 for key,cs in PALETTES.items():
  c=condition(scene,'palette_'+key,f'[CONFIGURATION.palette] == "{key}"')
  for aod in (False,True):
   g=group(c,('Ambient_' if aod else 'Active_')+key)
   ambient_variant(g,aod);N(g,'Localization',locales='en_US',calendar='GREGORIAN')
   dial(g,cs,aod)
 provider(scene)
 normalize_tree(w);batch_static_draws(w);ET.indent(w);path.parent.mkdir(parents=True,exist_ok=True);ET.ElementTree(w).write(path,encoding='utf-8',xml_declaration=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path);p.add_argument('--xml',type=Path);a=p.parse_args()
 if a.assets:gen_assets(a.assets)
 if a.xml:build_xml(a.xml)
 if not (a.assets or a.xml):p.error('select --assets or --xml')
if __name__=='__main__':main()
