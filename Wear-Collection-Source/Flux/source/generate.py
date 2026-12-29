"""Deterministic WFF asset generation from the supplied ferrofluid concept.
The oil surfaces use signed distance ridges and a reflected-light height field.
Requires Python, NumPy, Pillow, Inkscape and GNU C++17. No runtime Python on the watch.
"""
from pathlib import Path
from PIL import Image
import numpy as np
import xml.etree.ElementTree as ET
import json, tempfile, subprocess, math
P=Path(__file__).resolve().parent.parent; D=P/'res/drawable-nodpi'; N=480
def clip(x):return np.clip(x,0,1)
def smooth(a,b,x):
 f=clip((x-a)/(b-a));return f*f*(3-2*f)
def png(a,name): Image.fromarray(np.clip(a,0,255).astype('uint8')).save(D/(name+'.png'),optimize=True)
def rgba(rgb,a): return np.dstack((np.broadcast_to(rgb,a.shape+(3,)), a))
def grid(n=480):
 y,x=np.mgrid[:n,:n];return (x+.5-n/2)/(n/2),(y+.5-n/2)/(n/2)
x,y=grid();r=np.hypot(x,y)
def glyphs_mask():
 font=json.loads((P/'source/letters.json').read_text())['inter7']
 parts=[]
 for j in range(12):
  a=j*math.pi/6
  if j%3:
   parts.append(f'<line x1="240" y1="49" x2="240" y2="73" stroke="white" stroke-width="8" transform="rotate({j*30} 240 240)"/>')
  else:
   st=str(j or 12);scale=43/(font['0'][1][3]-font['0'][1][1]);at=0;items=[]
   for ch in st:
    path,(l,b,rr,t)=font[ch];items.append((path,l,b,rr,t,at));at+=(rr-l)*scale+43*.075
   at-=43*.075;cx=240+169*math.sin(a);cy=240-169*math.cos(a)
   parts.append(f'<g transform="translate({cx} {cy}) scale({min(60/at,1.08)} 1) translate({-at/2} 0)">')
   for path,l,b,rr,t,start in items:
    parts.append(f'<path fill="white" d="{path}" transform="translate({start-l*scale} {scale*(b+t)/2}) scale({scale} {-scale})"/>')
   parts.append('</g>')
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'s.svg';f.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="960" viewBox="0 0 480 480">'+''.join(parts)+'</svg>')
  o=Path(tmp)/'s.png';subprocess.run(['inkscape',str(f),'--export-filename='+str(o)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  return np.array(Image.open(o).convert('RGBA'))[:,:,3]/255
# Re-use exact original procedural height-field/reflection/shadow implementation.
# 2x supersampling; transparent individual oil ridges and bead layers, plus
# an angle-indexed centre computed with merged hour and minute geometry.
from concurrent.futures import ThreadPoolExecutor
with tempfile.TemporaryDirectory() as td:
 td=Path(td); binary=td/'ferro'; masks=td/'marks.bin'
 subprocess.run(['g++','-std=c++17','-O3',str(P/'source/ferro.cpp'),'-o',str(binary)],check=True)
 masks.write_bytes(np.clip(glyphs_mask()*255,0,255).astype('uint8').tobytes())
 def layer(layer,relative=0,ambient=False,palette=0):
  b=subprocess.check_output([str(binary),'960','3.95' if ambient else '-7.1',str(palette),str(layer),str(relative),str(int(ambient)),str(masks)])
  return Image.frombytes('RGBA',(960,960),b).resize((480,480),Image.Resampling.LANCZOS)
 # True dial palette and labels rendered from the supplied procedural design.
 for i in range(4):layer(0,palette=i).save(D/f'dial_{i}.png',optimize=True)
 layer(0,ambient=True).save(D/'ambient_dial.png',optimize=True)
 for amb in (False,True):
  prefix='ambient_' if amb else ''
  for idx,n in [(1,'hour'),(2,'minute')]:layer(idx,ambient=amb).save(D/f'{prefix}{n}.png',optimize=True)
  def central(i):
   # 5-degree increments; center layer is the original merged signed-distance
   # surface, clipped softly at the radius where the individual hands continue.
   im=layer(3,relative=i*5,ambient=amb).crop((164,164,316,316))
   a=np.array(im); yy,xx=np.mgrid[:152,:152]; rr=np.hypot(xx-75.5,yy-75.5)
   fade=1-smooth(57,74,rr);a[:,:,3]=(a[:,:,3]*fade).astype('uint8')
   Image.fromarray(a).save(D/f'{prefix}pool_{i}.png',optimize=True)
  with ThreadPoolExecutor(max_workers=3) as ex:list(ex.map(central,range(72)))
 for idx,n,side in [(4,'bead',24),(5,'bead_large',30),(6,'bead_head',42)]:
  layer(idx).crop((240-side//2,240-side//2,240+side//2,240+side//2)).save(D/f'{n}.png',optimize=True)
for obsolete in ['pool.png','ambient_pool.png']:
 (D/obsolete).unlink(missing_ok=True)
# Static fallback icon licensed under Apache-2.0; preserve original vector source.
import shutil
shutil.copyfile(P/'source/icons/data_generic.png',D/'data_generic.png')
# Dynamic WFF scene, using only static layers plus live time transforms.
root=ET.Element('WatchFace',width='480',height='480')
def el(p,tag,**kw):return ET.SubElement(p,tag,{k:str(v) for k,v in kw.items()})
el(root,'Metadata',key='CLOCK_TYPE',value='ANALOG');el(root,'Metadata',key='PREVIEW_TIME',value='10:08:53')
uc=el(root,'UserConfigurations');choice=el(uc,'ListConfiguration',id='palette',displayName='palette',defaultValue='c0')
for n,name in enumerate(['saffron','vermilion','ivory','lime']):el(choice,'ListOption',id='c'+str(n),displayName=name)
def choice_list(k,default,opts):
 c=el(uc,'ListConfiguration',id=k,displayName=k,defaultValue=default)
 for opt in opts:el(c,'ListOption',id=opt,displayName=k+'_'+opt,**({'icon':'editor_aod_'+opt} if k=='ambient_ink' else {}))
choice_list('seconds_trail','full',['full','head','none'])
choice_list('rollover','flow',['flow','reset'])
choice_list('ambient_ink','normal',['normal','muted'])
scene=el(root,'Scene',backgroundColor='#000000')
def group(p,name,a=255,amb=None):
 g=el(p,'Group',name=name,x=0,y=0,width=480,height=480,alpha=a)
 if amb is not None:el(g,'Variant',mode='AMBIENT',target='alpha',value=amb,duration=.4,interpolation='EASE_IN_OUT')
 return g
def tr(p,target,value,duration=None,angle=False):
 q=el(p,'Transform',target=target,value=value)
 if duration:el(q,'Animation',duration=duration,interpolation='EASE_IN_OUT',fps=15,**({'angleDirection':'CLOCKWISE'} if angle else {}))
def part(p,name,x=0,y=0,w=480,h=480):
 q=el(p,'PartImage',x=round(x),y=round(y),width=int(w),height=int(h));el(q,'Image',resource=name);return q
active=group(scene,'Oil dial',amb=0)
c=el(active,'Condition');ex=el(c,'Expressions')
for i in range(4):el(ex,'Expression',name=f'v{i}').text=f'[CONFIGURATION.palette] == "c{i}"'
for i in range(4):part(el(c,'Compare',expression=f'v{i}'),'dial_'+str(i))
def hands(parent,prefix,animated):
 # Hour and minute are independent live ridges. Centre pool merges visibly.
 for n,expr in [('hour','[HOUR_0_11] * 30 + [MINUTE] * 0.5'),('minute','[MINUTE] * 6')]:
  g=group(parent,n.title());tr(g,'angle',expr,.50 if animated else None,True);part(g,prefix+n)
 g=group(parent,'Merged ferrofluid pool')
 tr(g,'angle','[HOUR_0_11] * 30 + [MINUTE] * 0.5',.50 if animated else None,True)
 c=el(g,'Condition');ex=el(c,'Expressions')
 expr='floor(((([MINUTE] * 6 - ([HOUR_0_11] * 30 + [MINUTE] * 0.5) + 360) % 360) + 2.5) / 5) % 72'
 for i in range(72):el(ex,'Expression',name=f'p{i}').text=f'({expr}) == {i}'
 for i in range(72):part(el(c,'Compare',expression=f'p{i}'),prefix+'pool_'+str(i),164,164,152,152)
ambient_dial=group(scene,'Ambient dial',0,255)
ink=group(ambient_dial,'Ambient dial ink');tr(ink,'alpha','[CONFIGURATION.ambient_ink] == "muted" ? 142 : 255');part(ink,'ambient_dial')
# Native Wear OS provider slots; only populated providers draw anything.
def data_slot(scene,idx,x,y,label,w=120,h=48):
 slot=el(scene,'ComplicationSlot',x=x,y=y,width=w,height=h,slotId=idx,name=label,
         displayName=label,isCustomizable='TRUE',supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE GOAL_PROGRESS EMPTY')
 el(slot,'BoundingRoundBox',x=0,y=0,width=w,height=h,cornerRadius=h/2)
 el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 el(slot,'Complication',type='EMPTY')
 def card(parent,amb):
  g=el(parent,'Group',name=label+(' AOD' if amb else ' active'),x=0,y=0,width=w,height=h,alpha=0 if amb else 255)
  el(g,'Variant',mode='AMBIENT',target='alpha',value=255 if amb else 0)
  d=el(g,'PartDraw',x=0,y=0,width=w,height=h)
  rr=el(d,'RoundRectangle',x=1,y=1,width=w-2,height=h-2,cornerRadiusX=(h-2)/2,cornerRadiusY=(h-2)/2)
  el(rr,'Fill',color='#000000' if amb else '#E9111215')
  el(rr,'Stroke',color='#705D3A' if amb else '#82725A',thickness=1.2)
  return g
 def provider_icon(parent,amb,x,y,size):
  ico=el(parent,'Condition');exprs=el(ico,'Expressions')
  if amb:
   el(exprs,'Expression',name='ambient_icon').text='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] != null'
   el(exprs,'Expression',name='regular_icon').text='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] == null && [COMPLICATION.MONOCHROMATIC_IMAGE] != null'
   el(exprs,'Expression',name='generic_icon').text='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] == null && [COMPLICATION.MONOCHROMATIC_IMAGE] == null'
   choices=[('ambient_icon','[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]'),('regular_icon','[COMPLICATION.MONOCHROMATIC_IMAGE]'),('generic_icon','data_generic')]
  else:
   el(exprs,'Expression',name='regular_icon').text='[COMPLICATION.MONOCHROMATIC_IMAGE] != null'
   el(exprs,'Expression',name='generic_icon').text='[COMPLICATION.MONOCHROMATIC_IMAGE] == null'
   choices=[('regular_icon','[COMPLICATION.MONOCHROMATIC_IMAGE]'),('generic_icon','data_generic')]
  for expression,resource in choices:
   branch=el(ico,'Compare',expression=expression)
   part=el(branch,'PartImage',x=x,y=y,width=size,height=size,tintColor='#D19A54' if amb else '#FFE9C1')
   el(part,'Image',resource=resource)
 def text_value(parent,amb,expr):
  # Keep icon separate and autosize long provider text rather than guessing units.
  q=el(parent,'PartText',x=32,y=3,width=w-39,height=h-6)
  t=el(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE',ellipsis='TRUE')
  f=el(t,'Font',family='SYNC_TO_DEVICE',size=19,weight='BOLD',color='#D19A54' if amb else '#FFF4D9')
  tmpl=el(f,'Template');tmpl.text='%s';el(tmpl,'Parameter',expression=expr)
 for typ in ('SHORT_TEXT','RANGED_VALUE','GOAL_PROGRESS','MONOCHROMATIC_IMAGE'):
  c=el(slot,'Complication',type=typ)
  for amb in (False,True):
   g=card(c,amb)
   if typ=='MONOCHROMATIC_IMAGE':
    provider_icon(g,amb,(w-30)//2,(h-30)//2,30)
   else:
    provider_icon(g,amb,8,(h-22)//2,22)
    if typ=='SHORT_TEXT':expr='[COMPLICATION.TEXT]'
    elif typ=='RANGED_VALUE':expr='[COMPLICATION.TEXT] != null && [COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.#", [COMPLICATION.RANGED_VALUE_VALUE])'
    else:expr='[COMPLICATION.TEXT] != null && [COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.#", [COMPLICATION.GOAL_PROGRESS_VALUE])'
    text_value(g,amb,expr)
 return slot

data_slot(scene,101,268,114,'data_upper_right',112,48)
data_slot(scene,102,100,318,'data_lower_left',112,48)
active=group(scene,'Oil foreground',amb=0)
hands(active,'',True)
beads=group(active,'Seconds accumulation');tr(beads,'alpha','[CONFIGURATION.seconds_trail] == "full" ? 255 : 0')
for i in range(1,61):
 n='bead_large' if i%5==0 else 'bead'
 sz=Image.open(D/(n+'.png')).width;theta=i*math.tau/60
 dx=math.sin(theta);dy=-math.cos(theta)
 p=part(beads,n,240+218*dx-sz/2,240+218*dy-sz/2,sz,sz)
 tr(p,'x',f'240 + ({dx:.8f}) * ([SECOND] == 0 && [CONFIGURATION.rollover] == "flow" ? 23 : 218) - {sz/2}',.58)
 tr(p,'y',f'240 + ({dy:.8f}) * ([SECOND] == 0 && [CONFIGURATION.rollover] == "flow" ? 23 : 218) - {sz/2}',.58)
 tr(p,'alpha',f'[SECOND] >= {i} ? 255 : 0',.68)
n='bead_head';sz=Image.open(D/(n+'.png')).width
g=group(active,'Leading second');tr(g,'alpha','[CONFIGURATION.seconds_trail] == "none" ? 0 : 255');tr(g,'angle','[SECOND] * 6',.72,True)
p=part(g,n,240-sz/2,22-sz/2,sz,sz)
tr(p,'alpha','[SECOND] == 0 ? 0 : 255',.32)
ambient=group(scene,'Ambient hands',0,255);ink=group(ambient,'Ambient hand ink');tr(ink,'alpha','[CONFIGURATION.ambient_ink] == "muted" ? 142 : 255');hands(ink,'ambient_',False)
ET.indent(root);ET.ElementTree(root).write(P/'res/raw/watchface.xml',encoding='unicode')
s=ET.Element('resources')
for n,v in [('app_name','Flux'),('palette','Palette'),('saffron','Saffron'),('vermilion','Vermilion'),('ivory','Ivory'),('lime','Lime'),('seconds_trail','Seconds display'),('seconds_trail_full','Accumulating beads'),('seconds_trail_head','Leading bead only'),('seconds_trail_none','Hidden'),('rollover','Minute rollover'),('rollover_flow','Inward flow'),('rollover_reset','Fade in place'),('ambient_ink','Always-on brightness'),('ambient_ink_normal','AOD: Original amber'),('ambient_ink_muted','AOD: Muted amber'),('data_upper_right','Upper-right data'),('data_lower_left','Lower-left data')]:el(s,'string',name=n).text=v
ET.indent(s);ET.ElementTree(s).write(P/'res/values/strings.xml',encoding='unicode')
def load(n):return Image.open(D/(n+'.png')).convert('RGBA')
# Host-only fixture renderer; all sample strings are explicitly simulated.
from PIL import ImageDraw, ImageFont
def fixture_card(im,x,y,w,h,value,icon,amb=False):
 draw=ImageDraw.Draw(im);fill=(0,0,0,255) if amb else (17,18,21,233)
 outline=(112,93,58,255) if amb else (130,114,90,255)
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
 d.rounded_rectangle((x+1,y+1,x+w-1,y+h-1),radius=(h-2)//2,fill=fill,outline=outline,width=1)
 text_col=(209,154,84,255) if amb else (255,244,217,255)
 icon_im=Image.open(P/'source/icons'/icon).convert('RGBA').resize((22,22),Image.Resampling.LANCZOS)
 tinted=Image.new('RGBA',(22,22),text_col);tinted.putalpha(icon_im.getchannel('A'))
 layer.alpha_composite(tinted,(x+8,y+(h-22)//2))
 try:font=ImageFont.truetype('DejaVuSans-Bold.ttf',19)
 except OSError:font=ImageFont.load_default()
 d.text((x+32+(w-39)/2,y+h/2),value,font=font,anchor='mm',fill=text_col)
 im.alpha_composite(layer)
def label_fixture(im,out):
 sheet=Image.new('RGB',(480,512),(0,0,0));sheet.paste(im.convert('RGB'),(0,0))
 try:font=ImageFont.truetype('DejaVuSans.ttf',13)
 except OSError:font=ImageFont.load_default()
 ImageDraw.Draw(sheet).text((240,495),'SIMULATED DATA — LAYOUT FIXTURE',anchor='mm',font=font,fill='#bdbdbd')
 sheet.save(out)

def render(h,m,s,amb=False,palette=0,trail='full',muted=False,simulate=False):
 im=Image.new('RGBA',(480,480),(0,0,0,255));prefix='ambient_' if amb else ''
 im.alpha_composite(load('ambient_dial' if amb else 'dial_'+str(palette)))
 if simulate:
  fixture_card(im,268,114,112,48,'18°','thermostat.png',amb)
  fixture_card(im,100,318,112,48,'72%','battery_full.png',amb)
 hr=30*(h%12)+m*.5; mn=6*m
 for n,angle in [('hour',hr),('minute',mn)]:im.alpha_composite(load(prefix+n).rotate(-angle,Image.Resampling.BICUBIC))
 i=math.floor(((mn-hr+360)%360+2.5)/5)%72
 pool=Image.new('RGBA',(480,480));pool.alpha_composite(load(prefix+'pool_'+str(i)),(164,164))
 im.alpha_composite(pool.rotate(-hr,Image.Resampling.BICUBIC))
 if not amb:
  for i in (range(1,s+1) if trail=='full' else []):
   bead=load('bead_large' if i%5==0 else 'bead')
   a=i*math.tau/60;im.alpha_composite(bead,(round(240+218*math.sin(a)-bead.width/2),round(240-218*math.cos(a)-bead.height/2)))
  if s and trail!='none':
   bead=load('bead_head');a=s*math.tau/60
   im.alpha_composite(bead,(round(240+218*math.sin(a)-bead.width/2),round(240-218*math.cos(a)-bead.height/2)))
 if amb and muted:im=Image.blend(Image.new('RGBA',(480,480),(0,0,0,255)),im,142/255)
 return im
for h,m,s in [(10,8,58),(10,9,0),(0,0,0),(8,58,37),(11,11,15),(12,0,0),(23,59,59),(3,15,15),(6,30,30),(12,1,1)]:
 for amb in (False,True):render(h,m,s,amb).save(P/'previews'/f'{h:02d}{m:02d}_{s:02d}_{"aod" if amb else "active"}.png')
for i in range(4):render(10,8,53,False,i).save(P/'previews'/f'palette_{i}.png')
render(10,8,53).save(P/'previews/active.png');render(10,9,0,True).save(P/'previews/ambient.png');render(10,8,53).save(D/'preview.png')

render(10,8,53,palette=1,trail='head').save(P/'previews/custom_vermilion_head.png')
render(10,8,53,palette=2,trail='none').save(P/'previews/custom_ivory_minimal.png')
render(10,9,0,True,muted=True).save(P/'previews/custom_muted_aod.png')
# Small authentic editor thumbnails from the same authored ambient renderer.
for option,muted in [('normal',False),('muted',True)]:
 render(10,9,0,True,muted=muted).resize((192,192),Image.Resampling.LANCZOS).save(D/f'editor_aod_{option}.png',optimize=True)

label_fixture(render(6,30,15,simulate=True),P/'previews/data_fixture_active.png')
label_fixture(render(6,30,0,True,simulate=True),P/'previews/data_fixture_ambient.png')
