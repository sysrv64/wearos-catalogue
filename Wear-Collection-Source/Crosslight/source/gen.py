#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Crosslight port. Source-sampled glass alone; time/date/provider are native."""
import argparse,calendar,hashlib,json,math,re,subprocess,tempfile,os
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'source/concept'
FONT=json.loads((SOURCE/'letters.json').read_text())['regular']
GLYPHS=re.findall(r"  '([^']+)',", (SOURCE/'Crosslight.cjs').read_text().split('const glyphs = [')[1].split(']')[0])
SIZES=[53,25,54,53,58,53,53,54,53,53]
PALETTES=[('prism','#09314C','#FFD49A','#EB4F78','#54D7C4','#3F123B'),('ember','#151439','#FFB55B','#F8515A','#B6608F','#3A2257'),('glacier','#0B1422','#C5FDE9','#358AA0','#336470','#0D233C')]
WEEK=['SUN,','MON,','TUE,','WED,','THU,','FRI,','SAT,']
MONTH=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']
DAYS=[str(i) for i in range(1,32)]
TRACK=180; CAP=FONT['H'][1][3]; K=16.3/CAP; BASE=85+16.3/2
FRAMES=31; ART_SIZE=480; SPLIT=208; BOTTOM=480-SPLIT
SWEPT='(([MINUTE]%2 == 0) ? [SECOND_MILLISECOND] : (60-[SECOND_MILLISECOND]))'
# Glass samples are fully opaque RGB frames every two seconds. On the
# descending half, choose the lower cell at an exact even-second boundary and
# blend its upper sample at alpha 255. That is visually identical to choosing
# the upper cell at alpha 0, but keeps the frame dispatch integer-second-only.
INDEX='round(floor((([MINUTE]%2 == 0) ? [SECOND] : (59-[SECOND]))/2))'
FRACTION=f'clamp(({SWEPT})/2-({INDEX}),0,1)'
DYN=('[HOUR_0_23]','[MINUTE]')
def fmt(v):
 if isinstance(v,float):return ('%.9f'%v).rstrip('0').rstrip('.')
 return str(v)
def N(p,tag,**attrs):return ET.SubElement(p,tag,{k:fmt(v) for k,v in attrs.items()})
def T(p,target,v):N(p,'Transform',target=target,value=fmt(v))
def group(p,name,x=0,y=0,w=480,h=480,alpha=None):
 attrs=dict(name=name,x=x if isinstance(x,int) else 0,y=y if isinstance(y,int) else 0,width=w,height=h)
 if alpha is not None:attrs['alpha']=alpha
 q=N(p,'Group',**attrs)
 if not isinstance(x,int):T(q,'x',x)
 if not isinstance(y,int):T(q,'y',y)
 return q
def mode(p,name,aod):
 q=group(p,name,alpha=0 if aod else 255);N(q,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0);return q
def cases(p,expr,values):
 values=list(values);q=N(p,'Condition');e=N(q,'Expressions')
 for i,v in enumerate(values):N(e,'Expression',name=f'v{i}').text=f'({expr}) == {json.dumps(v)}'
 return [N(q,'Compare',expression=f'v{i}') for i in range(len(values))]
def cond(p,expr):
 q=N(p,'Condition');e=N(q,'Expressions');N(e,'Expression',name='show').text=expr;return N(q,'Compare',expression='show')
def image(p,res,x,y,w,h,col=None,alpha=None):
 attrs=dict(x=x if isinstance(x,int) else 0,y=y if isinstance(y,int) else 0,width=w,height=h)
 if col:attrs['tintColor']=col
 if alpha is not None:attrs['alpha']=alpha if isinstance(alpha,int) else 255
 q=N(p,'PartImage',**attrs);N(q,'Image',resource=res)
 if not isinstance(x,int):T(q,'x',x)
 if not isinstance(y,int):T(q,'y',y)
 if alpha is not None and not isinstance(alpha,int):T(q,'alpha',alpha)
 return q
def lookup(expr,vals,start=0):
 return '('+' : '.join(f'({expr}) == {i+start} ? {fmt(v)}' for i,v in enumerate(vals[:-1]))+' : '+fmt(vals[-1])+')'
def sumex(xs):return '('+'+'.join(fmt(v) for v in xs)+')'
def digits_expr():
 return ['round(floor([HOUR_0_23]/10))','[HOUR_0_23]%10','round(floor([MINUTE]/10))','[MINUTE]%10']
def time_layer(p,aod):
 col='#D1DEE0' if aod else '#FFFFFF';prefix='aod_digit' if aod else 'digit'
 ds=digits_expr();ws=[lookup(e,SIZES) for e in ds]
 total=sumex(ws+[92]);x=f'(240-1.085*({total})/2)'
 # Every digit is a single reusable outlined mask, local padding left=8, top=5.
 for i,expr in enumerate(ds):
  delta=sumex(ws[:i]+([22] if i==1 else [70] if i==2 else [92] if i==3 else [0]))
  dx=f'{x}+1.085*({delta})-10'
  d=group(p,f'{prefix}_place{i}',x=dx,y=124,w=90,h=125)
  for j,q in enumerate(cases(d,expr,range(10))):image(q,f'{prefix}_{j}',0,0,90,125,col)
 # Colon aligned to the original center of its fixed 48-unit cell.
 cx=f'{x}+1.085*({sumex(ws[:2]+[46])})'
 for cy in (163,213.6):
  pd=N(p,'PartDraw',x=0,y=0,width=480,height=480)
  r=6*.78 if not aod else 4.5*.78
  el=N(pd,'Ellipse',x=0,y=cy-r*1.1,width=2*r*1.085,height=2*r*1.1)
  N(el,'Fill',color=col);T(el,'x',f'{cx}-{fmt(r*1.085)}')
def metrics(label):
 adv=0;lo=0;hi=0;ymn=0;ymx=0
 for i,ch in enumerate(label):
  d,b,a=FONT[ch]
  if d:
   if i==0:lo=b[0]
   hi=max(hi,adv+b[2]);ymn=min(ymn,b[1]);ymx=max(ymx,b[3])
  adv+=a+TRACK
 return (adv,lo,hi,ymn,ymx)
def date_parts(p,aod):
 col='#9FAFB5' if aod else '#FFFFFF'
 w='[DAY_OF_WEEK]';m='[MONTH]';d='[DAY]'
 wr=[metrics(x) for x in WEEK];mr=[metrics(x) for x in MONTH];dr=[metrics(x) for x in DAYS]
 advw=lookup(w,[x[0] for x in wr],1);advm=lookup(m,[x[0] for x in mr],1)
 left=lookup(w,[x[1] for x in wr],1);right=lookup(d,[x[2] for x in dr],1);space=FONT[' '][2]+TRACK
 # First segment starts at pen zero, actual first ink centered exactly with final day ink.
 pen=f'(240-{fmt(K)}*(({advw})+({advm})+{2*space}+({right})+({left}))/2)'
 for typ,ex,entries,offset in [('weekday',w,WEEK,pen),('month',m,MONTH,f'{pen}+{fmt(K)}*(({advw})+{space})'),('day',d,DAYS,f'{pen}+{fmt(K)}*(({advw})+({advm})+{2*space})')]:
  g=group(p,typ+('_aod' if aod else ''),x=offset,y=72,w=100,h=32)
  for i,q in enumerate(cases(g,ex,range(1,len(entries)+1)),1):image(q,f'{typ}_{i}',0,0,100,32,col)
def glass(p,aod):
 palettes=cases(p,'[CONFIGURATION.palette]',[x[0] for x in PALETTES])
 for palette,q in zip(PALETTES,palettes):
  name=palette[0]
  if aod:
   # Art is transparent and tightly cropped, unchanged in ambient.
   image(q,f'ambient_{name}',80,256,320,184);continue
  # The SVG polygons never cross y=208. The upper background has only one
  # time-varying layer: the weak translucent fold gradient. Render this
  # gradient natively and share a static, full-resolution top strip.
  image(q,f'top_{name}',0,0,480,SPLIT)
  pd=N(q,'PartDraw',x=0,y=0,width=480,height=SPLIT,alpha=41)
  rect=N(pd,'Rectangle',x=0,y=0,width=480,height=SPLIT)
  fill=N(rect,'Fill',color='#FFFFFFFF')
  night=palette[1][1:]
  g=N(fill,'LinearGradient',startX=198,startY=401,endX=264,endY=296,
      colors=f'#40{night} #06{night} #3BFFFFFF #03FFFFFF',positions='0 0.48 0.52 1')
  xpos=f'(168+2.4*{SWEPT})'
  T(g,'startX',f'{xpos}-42');T(g,'endX',f'{xpos}+24')
  for i,r in enumerate(cases(q,INDEX,range(FRAMES))):
   image(r,f'glass_{name}_{i:02}',0,SPLIT,480,BOTTOM)
   if i+1<FRAMES:image(r,f'glass_{name}_{i+1:02}',0,SPLIT,480,BOTTOM,alpha=f'round(255*{FRACTION})')
def crossing(p):
 x=f'(168+2.4*{SWEPT})'
 a=f'clamp(94/({x}-60),0,0.71)';b=f'clamp(88/(420-{x}),0,0.66)'
 for start,end in [(f'350-{a}*({x}+2)',f'350+{a}*(482-{x})'),(f'350+{b}*({x}+2)',f'350-{b}*(482-{x})')]:
  pd=N(p,'PartDraw',x=0,y=0,width=480,height=480)
  line=N(pd,'Line',startX=-2,startY=240,endX=482,endY=440)
  stroke=N(line,'Stroke',color='#FFFFFF',thickness=1.15,cap='ROUND')
  grad=N(stroke,'RadialGradient',centerX=240,centerY=350,radius=228,colors='#FFFFFF #9EFFFACD #00FFFFFF',positions='0 0.34 1')
  T(grad,'centerX',x);T(line,'startY',start);T(line,'endY',end)
def provider(p):
 # Optional empty native slot in the whitespace between digits and glass crossing.
 s=N(p,'ComplicationSlot',slotId='1',name='OptionalData',displayName='provider',x=177,y=261,width=126,height=52,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(s,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY');N(s,'BoundingRoundBox',x=0,y=0,width=126,height=52,cornerRadius=22)
 def text(p,expr,x,y,w,h,size,color):
  q=N(p,'PartText',x=x,y=y,width=w,height=h);q=N(q,'Text',align='CENTER',maxLines=1,ellipsis='TRUE');q=N(q,'Font',family='SYNC_TO_DEVICE',size=size,color=color);q=N(q,'Template');q.text='%s';N(q,'Parameter',expression=expr)
 for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
  q=N(s,'Complication',type=typ)
  for aod in (False,True):
   g=group(q,typ+('_ambient' if aod else '_active'),w=126,h=52,alpha=0 if aod else 255);N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
   c='#9FAFB5' if aod else '#FFFFFF'
   if not aod:
    pd=N(g,'PartDraw',x=0,y=0,width=126,height=52);rect=N(pd,'RoundRectangle',x=0,y=0,width=126,height=52,cornerRadiusX=22,cornerRadiusY=22);N(rect,'Fill',color='#B814142A')
   if typ=='MONOCHROMATIC_IMAGE':
    res='[COMPLICATION.MONOCHROMATIC_IMAGE]';amb='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]'
    if aod:image(cond(g,f'{amb} != ""'),amb,45,8,36,36,c)
    image(cond(g,(f'{amb} == "" && ' if aod else '')+f'{res} != ""'),res,45,8,36,36,c);continue
   val='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else '[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
   title='[COMPLICATION.TITLE]'
   text(cond(g,f'{title} == ""'),val,6,0,114,52,20,c)
   gg=cond(g,f'{title} != ""');text(gg,title,6,3,114,18,12,c);text(gg,val,6,20,114,28,20,c)
 N(s,'Complication',type='EMPTY')
def top_provider(scene):
 # The upper 30..62 band is clear of the date (72..104), time (124..249)
 # and glass crossing (below 208). The bounds stay inside the round dial.
 s=N(scene,'ComplicationSlot',slotId='2',name='TopOptionalData',displayName='provider_top',x=184,y=30,width=112,height=32,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(s,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 N(s,'BoundingRoundBox',x=0,y=0,width=112,height=32,cornerRadius=16)
 for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
  q=N(s,'Complication',type=typ)
  for aod in (False,True):
   g=group(q,'TopData'+typ+('_Ambient' if aod else '_Active'),w=112,h=32,alpha=0 if aod else 255)
   N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
   c='#9FAFB5' if aod else '#FFFFFF'
   if not aod:
    p=N(g,'PartDraw',x=0,y=0,width=112,height=32)
    N(N(p,'RoundRectangle',x=0,y=0,width=112,height=32,cornerRadiusX=16,cornerRadiusY=16),'Fill',color='#B814142A')
   if typ=='MONOCHROMATIC_IMAGE':
    regular='[COMPLICATION.MONOCHROMATIC_IMAGE]';night='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]'
    if aod:image(cond(g,f'{night} != ""'),night,44,4,24,24,c)
    image(cond(g,(f'{night} == "" && ' if aod else '')+f'{regular} != ""'),regular,44,4,24,24,c)
   else:
    p=N(g,'PartText',x=6,y=0,width=100,height=32)
    font=N(N(p,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE'),'Font',family='SYNC_TO_DEVICE',size=18,color=c)
    t=N(font,'Template');t.text='%s'
    expr='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else '[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
    N(t,'Parameter',expression=expr)
 N(s,'Complication',type='EMPTY')
def emit_xml(out):
 w=ET.Element('WatchFace',width='480',height='480')
 N(w,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(w,'Metadata',key='PREVIEW_TIME',value='17:43:52')
 u=N(w,'UserConfigurations');c=N(u,'ListConfiguration',id='palette',displayName='palette',defaultValue='prism')
 for p in PALETTES:N(c,'ListOption',id=p[0],displayName=p[0])
 scene=N(w,'Scene',backgroundColor='#000000')
 for aod in (False,True):
  g=mode(scene,'Ambient' if aod else 'Active',aod);glass(g,aod)
  if not aod:crossing(g)
  time_layer(g,aod);date_parts(g,aod)
 provider(scene)
 top_provider(scene)
 p=out/'res/raw/watchface.xml';p.parent.mkdir(parents=True,exist_ok=True);normalize_tree(w);ET.indent(w,space='  ');ET.ElementTree(w).write(p,encoding='utf-8',xml_declaration=True)
 r=ET.Element('resources')
 for name,txt in [('app_name','Crosslight'),('palette','Color palette'),('prism','Prism'),('ember','Ember'),('glacier','Glacier'),('provider','Optional data'),('provider_top','Top optional data')]:N(r,'string',name=name).text=txt
 p=out/'res/values/strings.xml';p.parent.mkdir(parents=True,exist_ok=True);ET.indent(r,space='  ');ET.ElementTree(r).write(p,encoding='utf-8',xml_declaration=True)
def original(state,kind='full',size=480):
 return subprocess.check_output(['node',str(ROOT/'source/original-svg.cjs'),json.dumps(state),kind,str(size)],text=True)
def svg(body,w,h,sizew=None,sizeh=None):
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="{sizew or w}" height="{sizeh or h}" viewBox="0 0 {w} {h}">{body}</svg>'
def convert(png,dest,mask,webp):
 with Image.open(png) as im:
  if webp:im.convert('RGB').save(dest,format='WEBP',lossless=True,method=4,exact=True)
  elif mask:
   alpha=im.convert('RGBA').getchannel('A');o=Image.new('RGBA',im.size,(255,255,255,0));o.putalpha(alpha);o.save(dest,optimize=True)
  else:im.convert('RGBA').save(dest,optimize=True)

def label_mask(label):
 dx=0;out=[]
 for ch in label:
  d,b,a=FONT[ch]
  if d:out.append(f'<path d="{d}" transform="translate({dx} 0)"/>')
  dx+=a+TRACK
 return '<g fill="#fff" transform="translate(0 '+fmt(BASE-72)+') scale('+fmt(K)+' '+fmt(-K)+')">'+''.join(out)+'</g>'
def gen_assets(out):
 d=out/'res/drawable-nodpi';d.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='crosslight-art-') as a:
  tmp=Path(a)
  jobs=[]
  for t,p in enumerate(PALETTES):
   for f in range(FRAMES):
    data=original(dict(time=f*2,ambient=0,theme=t),'facets')
    jobs.append((svg('<g transform="translate(0 -'+str(SPLIT)+')">'+data+'</g>',480,BOTTOM,ART_SIZE,BOTTOM),d/f'glass_{p[0]}_{f:02}.webp',False,True))
   top=original(dict(time=0,ambient=0,theme=t),'top')
   jobs.append((svg(top,480,SPLIT),d/f'top_{p[0]}.webp',False,True))
   ambient=original(dict(time=0,ambient=1,theme=t),'glass')
   # Exact authored ghost crossing and glow, no time/date baked.
   jobs.append((svg('<g transform="translate(-80 -256)">'+ambient+'</g>',320,184,640,368),d/f'ambient_{p[0]}.png',False,False))
  for aod in (False,True):
   for j,path in enumerate(GLYPHS):
    body=f'<path d="{path}" fill="none" stroke="#fff" stroke-width="{4.5 if aod else 6}" stroke-linecap="butt" stroke-linejoin="round" transform="translate(10 6) scale(1.085 1.1)"/>'
    jobs.append((svg(body,90,125,180,250),d/f'{"aod_digit" if aod else "digit"}_{j}.png',True,False))
  for typ,seq in [('weekday',WEEK),('month',MONTH),('day',DAYS)]:
   for i,label in enumerate(seq,1):jobs.append((svg(label_mask(label),100,32,200,64),d/f'{typ}_{i}.png',True,False))
  jobs.append((original(dict(time=63832,date='MON, MAR 9'),'full'),d/'preview.png',False,False))
  batch=[]
  for data,dest,mask,webp in jobs:
   src=tmp/(dest.stem+'.svg');src.write_text(data);png=tmp/(dest.stem+'.png');batch.append([str(src),str(png)])
  render_list=tmp/'render-list.json';render_list.write_text(json.dumps(batch))
  subprocess.run(['node',str(ROOT/'source/sharp-raster.cjs'),str(render_list)],check=True)
  with ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 4)) as pool:
   list(pool.map(lambda j:convert(tmp/(j[1].stem+'.png'),j[1],j[2],j[3]),jobs))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT);p.add_argument('--xml',action='store_true');p.add_argument('--assets',action='store_true');a=p.parse_args()
 if a.xml:emit_xml(a.out)
 if a.assets:gen_assets(a.out)
if __name__=='__main__':main()
