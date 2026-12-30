"""Generate WFF assets from the original Chladni concept, with deterministic samples.
Requires Python 3.10+, NumPy, Pillow, Inkscape, GNU C++17. All time is supplied by WFF.
"""
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np
import xml.etree.ElementTree as ET
import json, tempfile, subprocess, math
P=Path(__file__).resolve().parent.parent; D=P/'res/drawable-nodpi'; raw=P/'res/raw/watchface.xml'
rng=np.random.default_rng(1917); N=480
def png(a,name): Image.fromarray(np.clip(a,0,255).astype('uint8')).save(D/(name+'.png'),optimize=True)
def rgba(rgb,a): return np.dstack((np.broadcast_to(rgb,a.shape+(3,)), a))
# Precisely re-use the supplied C++ particle field and glyph renderer, rendering
# independent layers at 2x design resolution. Masks come from the original outline files.
from concurrent.futures import ThreadPoolExecutor
def mask_digit(d):
 letter=json.loads((P/'source/letters.json').read_text())['ibm-plex-sans4'][str(d)]
 path,(l,b,r,t)=letter; sx=380/(r-l);sy=508/(t-b)
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="384" height="512"><path fill="white" d="{path}" transform="translate({2-l*sx} {2+t*sy}) scale({sx} {-sy})"/></svg>'
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'g.svg';f.write_text(svg);o=Path(td)/'g.png'
  subprocess.run(['inkscape',str(f),'--export-filename='+str(o)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  return np.array(Image.open(o).convert('RGBA'))[:,:,3]
with tempfile.TemporaryDirectory() as td:
 td=Path(td); binary=td/'particle'; masks=td/'masks.bin'
 subprocess.run(['g++','-std=c++17','-O3',str(P/'source/clock.cpp'),'-o',str(binary)],check=True)
 masks.write_bytes(b''.join(mask_digit(d).tobytes() for d in range(10)))
 def layer(typ,k,t,ambient,size=960):
  out=subprocess.check_output([str(binary),str(size),str(typ),str(k),str(t),str(int(ambient)),str(masks)])
  return Image.frombytes('RGBA',(size,size),out).resize((480,480),Image.Resampling.LANCZOS)
 def field(k):
  # The original active still is 1.5s before hour boundary; normalize
  # its warm peak to noon, then rotate by the live second at runtime.
  im=layer(0,k,-1.5,False).rotate(-9,resample=Image.Resampling.BICUBIC)
  im.save(D/f'field_{k}.png',optimize=True)
  # Ambient uses the original sparse-grain logic; lower texture dimensions
  # bound memory over all twelve hour patterns.
  im=layer(0,k,5.2,True).resize((320,320),Image.Resampling.LANCZOS)
  im.save(D/f'field_a_{k}.png',optimize=True)
 def digit(d):
  # Original slot center is (197.76,187.92), including dust outside the contour.
  for amb in (False,True):
   im=layer(1,d,5.2 if amb else -1.5,amb).crop((152,135,244,241))
   im.save(D/f'{"ambient" if amb else "digit"}_{d}.png',optimize=True)
 with ThreadPoolExecutor(max_workers=3) as ex:
  list(ex.map(field,range(1,13)));list(ex.map(digit,range(10)))
 # Full 480 canvas with exact original hot tracer/shadow around perimeter.
 layer(2,9,0,False).crop((194,0,284,45)).save(D/'tracer.png',optimize=True)
 layer(3,9,0,False).crop((148,148,332,332)).save(D/'rosette.png',optimize=True)
# Static fallback icon licensed under Apache-2.0; preserve original vector source.
import shutil
shutil.copyfile(P/'source/icons/data_generic.png',D/'data_generic.png')
# XML
root=ET.Element('WatchFace',width='480',height='480')
def el(p,tag,**kw): return ET.SubElement(p,tag,{k:str(v) for k,v in kw.items()})
el(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(root,'Metadata',key='PREVIEW_TIME',value='20:40:10')
uc=el(root,'UserConfigurations')
def choice(k,default,options):
 c=el(uc,'ListConfiguration',id=k,displayName=k,defaultValue=default)
 for opt in options:el(c,'ListOption',id=opt,displayName=k+'_'+opt)
choice('field_color','original',['original','ice','amber'])
choice('density','full',['full','quiet','none'])
choice('tracer','on',['on','off'])
choice('hour_effect','on',['on','off'])
choice('field_motion','live',['live','still'])
scene=el(root,'Scene',backgroundColor='#000000')
def group(p,name,a=255,amb=None):
 g=el(p,'Group',name=name,x=0,y=0,width=480,height=480,alpha=a)
 if amb is not None:el(g,'Variant',mode='AMBIENT',target='alpha',value=amb,duration=.4,interpolation='EASE_IN_OUT')
 return g
def image(p,name,x=0,y=0,w=480,h=480):
 q=el(p,'PartImage',x=x,y=y,width=w,height=h);el(q,'Image',resource=name);return q
def transform(p,target,value,duration=None,angle=False):
 q=el(p,'Transform',target=target,value=value)
 if duration: el(q,'Animation',duration=duration,interpolation='EASE_IN_OUT',fps=15,**({'angleDirection':'CLOCKWISE'} if angle else {}))
def select(p,expr,names,x,y,w,h):
 c=el(p,'Condition'); ex=el(c,'Expressions')
 for num,name in names: el(ex,'Expression',name='v'+str(num)).text=f'({expr}) == {num}'
 for num,name in names:image(el(c,'Compare',expression='v'+str(num)),name,x,y,w,h)
def field(p,ambient):
 # Tint is an alternate treatment only. Untinted original branch is unchanged.
 density='[CONFIGURATION.density] == "full" ? 255 : ([CONFIGURATION.density] == "quiet" ? 115 : 0)'
 transform(p,'alpha',density)
 if not ambient:transform(p,'angle','[CONFIGURATION.field_motion] == "live" ? [SECOND] * 6 : 0',.8,True)
 c=el(p,'Condition');ex=el(c,'Expressions')
 for key in ['original','ice','amber']:el(ex,'Expression',name='color_'+key).text=f'[CONFIGURATION.field_color] == "{key}"'
 for key,tint in [('original',None),('ice','#81D6FF'),('amber','#FFBE6F')]:
  layer=group(el(c,'Compare',expression='color_'+key),'Field '+key)
  if tint:layer.set('tintColor',tint)
  select(layer,'[HOUR_1_12]',[(i,('field_a_' if ambient else 'field_')+str(i)) for i in range(1,13)],0,0,480,480)
act=group(scene,'Interactive',amb=0)
ring=group(act,'Vibrating field');field(ring,False)
tr=group(act,'Seconds tracer');transform(tr,'alpha','[CONFIGURATION.tracer] == "on" ? 255 : 0');transform(tr,'angle','[SECOND] * 6',.75,True);image(tr,'tracer',194,0,90,45)
ros=group(act,'Hourly brief rosette',0);transform(ros,'alpha','[CONFIGURATION.hour_effect] == "on" && [MINUTE] == 0 && [SECOND] < 2 ? 255 : 0',.65);transform(ros,'angle','[SECOND] * 90',.8,True);image(ros,'rosette',148,148,184,184)
aod=group(scene,'Always on',0,255)
field(group(aod,'Ambient field'),True)
hour='([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])'
for p,prefix in [(act,'digit_'),(aod,'ambient_')]:
 digits=group(p,'Live digits')
 if p is act:transform(digits,'alpha','[CONFIGURATION.hour_effect] == "on" && [MINUTE] == 0 && [SECOND] == 0 ? 108 : 255',.65)
 # original 2x2 display centered over 480: each slot ~80 wide, center separation ~84
 for expr,(x,y) in zip([f'floor({hour} / 10)',f'{hour} % 10','[MINUTE_TENS_DIGIT]','[MINUTE_UNITS_DIGIT]'],[(152,135),(236,135),(152,239),(236,239)]):
  select(digits,expr,[(i,prefix+str(i)) for i in range(10)],x,y,92,106)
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

data_slot(scene,101,180,54,'data_top')
data_slot(scene,102,180,386,'data_bottom')
ET.indent(root);ET.ElementTree(root).write(raw,encoding='unicode')
info=P/'res/xml/watch_face_info.xml';info.write_text(info.read_text().replace('Editable value="false"','Editable value="true"'))
labels={
'app_name':'Nodal','field_color':'Field colour','field_color_original':'Original spectrum','field_color_ice':'Ice blue','field_color_amber':'Amber',
'density':'Particle field','density_full':'Full field','density_quiet':'Quiet field','density_none':'Digits only',
'tracer':'Seconds tracer','tracer_on':'On','tracer_off':'Off','hour_effect':'Hour change','hour_effect_on':'Particle rosette','hour_effect_off':'Instant change',
'data_top':'Upper data','data_bottom':'Lower data','field_motion':'Field motion','field_motion_live':'Rotating','field_motion_still':'Stationary'}
strings=ET.Element('resources')
for k,v in labels.items():el(strings,'string',name=k).text=v
ET.indent(strings);ET.ElementTree(strings).write(P/'res/values/strings.xml',encoding='unicode')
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

def preview(h,m,s,amb=False,mode24=True,color='original',density='full',tracer=True,effect=True,motion=True,simulate=False):
 im=Image.new('RGBA',(480,480),(0,0,0,255)); k=h%12 or 12
 f=Image.open(D/(('field_a_' if amb else 'field_')+str(k)+'.png')).convert('RGBA').resize((480,480),Image.Resampling.LANCZOS)
 if not amb and motion:f=f.rotate(-s*6,resample=Image.Resampling.BICUBIC)
 if color!='original':
  # Illustrative WFF tint proof: preserve the particle mask.
  col=(129,214,255) if color=='ice' else (255,190,111)
  colored=Image.new('RGBA',f.size,col+(255,));colored.putalpha(f.getchannel('A'));f=colored
 if density!='full':f.putalpha(f.getchannel('A').point(lambda a: a*115//255 if density=='quiet' else 0))
 im.alpha_composite(f)
 if not amb:
  if tracer:
   temp=Image.new('RGBA',(480,480));temp.alpha_composite(Image.open(D/'tracer.png'),(194,0));im.alpha_composite(temp.rotate(-s*6,resample=Image.Resampling.BICUBIC))
  if effect and m==0 and s<2: im.alpha_composite(Image.open(D/'rosette.png'),(148,148))
 digits=f'{h if mode24 else h%12 or 12:02d}{m:02d}'
 for d,xy in zip(digits,[(152,135),(236,135),(152,239),(236,239)]):
  asset=Image.open(D/(('ambient_' if amb else 'digit_')+d+'.png'))
  if not amb and effect and m==0 and s==0:asset.putalpha(asset.getchannel('A').point(lambda a: a*108//255))
  im.alpha_composite(asset,xy)
 if simulate:
  fixture_card(im,180,54,120,48,'18°','thermostat.png',amb)
  fixture_card(im,180,386,120,48,'72%','battery_full.png',amb)
 return im
for h,m,s in [(9,59,58),(10,0,1),(0,0,0),(8,58,37),(11,11,15),(12,0,0),(23,59,59),(10,9,37)]:
 for amb in (False,True):preview(h,m,s,amb).save(P/'previews'/f'{h:02d}{m:02d}_{s:02d}_{"aod" if amb else "active"}.png')
preview(9,59,58).save(P/'previews/active.png');preview(10,0,6,True).save(P/'previews/ambient.png');preview(20,40,10).save(D/'preview.png')
preview(23,59,59,False,False).save(P/'previews/1159_12h.png')

preview(9,59,58,color='ice',density='quiet',tracer=False,motion=False).save(P/'previews/custom_ice_quiet.png')
preview(9,59,58,color='amber',tracer=True).save(P/'previews/custom_amber.png')
preview(10,0,6,True,color='ice',density='quiet').save(P/'previews/custom_ice_aod.png')
preview(10,0,0,color='original',density='none',tracer=False,effect=False,motion=False).save(P/'previews/custom_digits_only.png')

label_fixture(preview(9,59,58,simulate=True),P/'previews/data_fixture_active.png')
label_fixture(preview(10,0,6,True,simulate=True),P/'previews/data_fixture_ambient.png')
