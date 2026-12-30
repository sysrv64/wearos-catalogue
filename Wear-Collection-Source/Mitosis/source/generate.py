#!/usr/bin/env python3
"""Portable source-side WFF generator, rendering original outline geometry to tightly cropped layers."""
import os, sys, math, json, ctypes as C, ctypes.util, io, shutil, copy
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from PIL import Image, ImageDraw, ImageFont
import colorsys
import xml.etree.ElementTree as E
import argparse
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--reference',type=Path,default=Path(__file__).parent/'reference')
cli.add_argument('--output',type=Path,required=True,help='New output directory, not the source project')
cli.add_argument('--face',choices=['Vernier','Peek','Mitosis'],required=True)
args=cli.parse_args()
ROOT=args.output.resolve()
REF=args.reference.resolve()
ROOT.mkdir(parents=True,exist_ok=True)
if (ROOT/args.face).exists():
 raise SystemExit("Output project already exists; choose a new directory.")
# SVG renderer via distribution libraries; no Android runtime dependency.
r=C.CDLL(ctypes.util.find_library('rsvg-2')); c=C.CDLL(ctypes.util.find_library('cairo')); g=C.CDLL(ctypes.util.find_library('gobject-2.0'))
def sig(lib,name,ret,args):
 f=getattr(lib,name); f.restype=ret; f.argtypes=args; return f
P=C.c_void_p; I=C.c_int
new=sig(r,'rsvg_handle_new_from_data',P,[C.c_char_p,C.c_size_t,P])
draw=sig(r,'rsvg_handle_render_cairo',I,[P,P])
surf=sig(c,'cairo_image_surface_create',P,[I,I,I]); create=sig(c,'cairo_create',P,[P])
flush=sig(c,'cairo_surface_flush',None,[P]); data=sig(c,'cairo_image_surface_get_data',P,[P])
destroy=sig(c,'cairo_destroy',None,[P]); sd=sig(c,'cairo_surface_destroy',None,[P]); unref=sig(g,'g_object_unref',None,[P])
def render(body,scale=3):
 s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{480*scale}" height="{480*scale}" viewBox="0 0 480 480">{body}</svg>'.encode()
 h=new(s,len(s),None); assert h
 sf=surf(0,480*scale,480*scale); ctx=create(sf); assert draw(h,ctx); flush(sf)
 # Cairo ARGB32 is little-endian premultiplied BGRA. Pillow RGBa performs unpremultiply.
 b=C.string_at(data(sf),480*scale*480*scale*4)
 im=Image.frombytes('RGBa',(480*scale,480*scale),b,'raw','BGRa').convert('RGBA')
 destroy(ctx);sd(sf);unref(h);return im
def path(d,col,attrs=''):return f'<path d="{d}" fill="{col}" {attrs}/>'
def group(t,s):return f'<g transform="{t}">{s}</g>'
def move(x,y,s):return group(f'translate({x} {y})',s)
def rot(a,x,y,s):return group(f'rotate({a} {x} {y})',s)
def dot(x,y,r,col):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'
def rect(x,y,w,h,r,col):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>'
def stroke(d,col,w):return path(d,'none',f'stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"')
def mix(a,b,f):return '#'+''.join(f'{math.floor(int(a[k:k+2],16)*(1-f)+int(b[k:k+2],16)*f+.5):02x}' for k in [1,3,5])
def word(t,style,cap,x,y,col,maxw,space=.07):
 chars=str(t); gly=OUT[style]; tot=sum(gly[k][1][2]-gly[k][1][0] for k in chars)+(len(chars)-1)*space*1432
 sy=cap/1432;sx=min(sy,maxw/tot); at=x-tot*sx/2;s=''
 for ch in chars:
  p,(l,b,r,t),_=gly[ch]
  s+=move(at-l*sx,y+cap/2,group(f'scale({sx} {-sy})',path(p,col)));at+=sx*(r-l+space*1432)
 return s
def mitotype(t,style,cap,x,y,col,space=.08,maxw=None):
 # Original source shapes.type plus format's outer width constraint (including its exact "1" spacing).
 chars=str(t);gly=OUT[style];k=cap/1432;width=0;pieces=''
 for i,ch in enumerate(chars):
  d,(l,b,r,tt),_=gly[ch]
  if i:width+=cap*(space+(.023 if ch=='1' or chars[i-1]=='1' else 0))
  pieces+=group(f'translate({width-l*k} 0) scale({k} {-k})',path(d,col))
  width+=(r-l)*k
 typed=move(-width/2,cap/2,pieces)
 if maxw is not None:
  # Preserve original format() width formula, distinct from shapes.type().
  total=sum(gly[ch][1][2]-gly[ch][1][0] for ch in chars)*k+cap*(space*(len(chars)-1)+(.023 if chars[0]=='1' or chars[-1]=='1' else 0))
  typed=group(f'scale({min(1,maxw/total)} 1)',typed)
 return move(x,y,typed)
def fmt(n):return f'{n:02d}'
def el(p,tag,**kw):return E.SubElement(p,tag,{k:str(v) for k,v in kw.items()})
def choice(p,expr,imgs):
 co=el(p,'Condition'); ex=el(co,'Expressions')
 for i,(val,resource) in enumerate(imgs):
  key='v'+str(i);el(ex,'Expression',name=key).text=expr.format(v=val)
 for i,(_,resource) in enumerate(imgs):
  cp=el(co,'Compare',expression='v'+str(i));part(cp,resource)
def part(p,res):
 name,box=res;x,y,w,h=box
 el(el(p,'PartImage',x=x,y=y,width=w,height=h),'Image',resource=name)
def asset(name,body):
 im=render(body,3);box=im.getbbox()
 assert box, name
 # Round crop to logical coordinates and retain appropriate source sample density.
 logical=(box[0]//3,box[1]//3,(box[2]+2)//3,(box[3]+2)//3)
 w,h=logical[2]-logical[0],logical[3]-logical[1]
 islarge=name.startswith(('membrane_','tail_','strip_'))
 density=1 if islarge or name.startswith(('ahour_','aminute_','alabel_')) else 2
 a=im.crop(tuple(k*3 for k in logical)).resize((w*density,h*density),Image.Resampling.LANCZOS)
 a.save(DEST/'res/drawable-nodpi'/f'{name}.png',optimize=True)
 return name,(logical[0],logical[1],w,h)
def series(parent,prefix,values,expr,fun):
 assets=[(i,asset(prefix+str(i),fun(i))) for i in values];choice(parent,expr,assets);return dict(assets)
def branch(parent,expression):
 co=el(parent,'Condition');ex=el(co,'Expressions')
 el(ex,'Expression',name='enabled').text=expression
 return el(co,'Compare',expression='enabled')
def eq(key,value):return f'[CONFIGURATION.{key}] == "{value}"'
def either(key,*values):return ' || '.join(eq(key,val) for val in values)
def configure(entries):
 """Native on-watch editor labels and defaults. Configs placed before Scene."""
 uc=E.Element('UserConfigurations');root.insert(2,uc)
 resources=E.parse(DEST/'res/values/strings.xml')
 for key,label,default,opts in entries:
  el(resources.getroot(),'string',name='cfg_'+key).text=label
  cfg=el(uc,'ListConfiguration',id=key,displayName='cfg_'+key,defaultValue=default)
  for value,display in opts:
   name='cfg_'+key+'_'+value
   el(resources.getroot(),'string',name=name).text=display
   el(cfg,'ListOption',id=value,displayName=name,**({'icon':'editor_aod_'+value} if key=='ambient' else {}))
 E.indent(resources);resources.write(DEST/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)
 meta_path=DEST/'face.json';meta=json.loads(meta_path.read_text())
 meta['implementation']['native_editor']={'version_code':6,'version_name':'1.3.2','settings':[{'id':k,'label':label,'default':default,'options':[{'id':v,'label':t,**({'icon':'editor_aod_'+v} if k=='ambient' else {})} for v,t in opts]} for k,label,default,opts in entries]}
 meta_path.write_text(json.dumps(meta,indent=2)+'\n')

# Each colorway is an independent native ListConfiguration choice. HSB hue rotations preserve the
# original multicolored gradients and alpha; the original branch has no filter at all.
PALETTES={
 'Vernier': [('original','Mint instrument',0,'#A8FFCD'),('cobalt','Glacier',80,'#A8CBFF'),('amber','Amber',-95,'#FFD6A8')],
 'Peek': [('original','Lilac cat',0,'#D4B4FF'),('marine','Marine cat',-65,'#B4E8FF'),('orchid','Orchid cat',48,'#FFB4E6')],
 'Mitosis': [('original','Chlorophyll',0,'#CDFB85'),('aurora','Aurora',80,'#85E3FB'),('coral','Coral',-100,'#FB9A85')]
}
SLOTS={
 'Vernier':[(0,'Top data',195,10,90,32),(1,'Bottom data',192,436,96,32)],
 'Peek':[(0,'Above ears',184,28,112,44),(1,'Between paws',184,204,112,40)],
 'Mitosis':[(0,'Upper right',246,28,90,32),(1,'Lower left',142,418,90,32)]
}
def hue_color(hexcolor,shift):
 rgb=tuple(int(hexcolor[i:i+2],16)/255 for i in (1,3,5));h,s,v=colorsys.rgb_to_hsv(*rgb)
 return '#'+''.join(f'{round(x*255):02X}' for x in colorsys.hsv_to_rgb((h+shift/360)%1,s,v))
def hue_image(im,shift):
 if not shift:return im
 hsv=im.convert('RGB').convert('HSV');h,ss,v=hsv.split()
 h=h.point([(i+round(shift*255/360))%256 for i in range(256)])
 out=Image.merge('HSV',(h,ss,v)).convert('RGBA');out.putalpha(im.getchannel('A'));return out
def palette_wrap():
 uc=root.find('UserConfigurations');cfg=el(uc,'ListConfiguration',id='palette',displayName='cfg_palette',defaultValue='original')
 labels=E.parse(DEST/'res/values/strings.xml');el(labels.getroot(),'string',name='cfg_palette').text='Color palette'
 for pid,label,shift,_ in PALETTES[TITLE]:
  name='cfg_palette_'+pid;el(labels.getroot(),'string',name=name).text=label
  # Three authored role colors shown as a compact swatch, not flattened onto the dial.
  colors={'Vernier':['#A8FFCD','#FFE765','#32684C'],'Peek':['#D4B4FF','#C5F875','#FFA0C3'],'Mitosis':['#CDFB85','#65E9D1','#FFAB98']}[TITLE]
  sw=Image.new('RGBA',(96,96));d=ImageDraw.Draw(sw)
  for j,col in enumerate(colors):d.rounded_rectangle((j*29+4,14,j*29+32,82),radius=13,fill=hue_color(col,shift))
  sw.save(DEST/'res/drawable-nodpi'/f'palette_{pid}.png')
  el(cfg,'ListOption',id=pid,displayName=name,icon=f'palette_{pid}')
 E.indent(labels);labels.write(DEST/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)
 meta=DEST/'face.json';o=json.loads(meta.read_text());o['implementation']['native_editor']['palette']=[{'id':k,'label':t} for k,t,_,_ in PALETTES[TITLE]];meta.write_text(json.dumps(o,indent=2)+'\n')
 # Reuse the same source bitmaps for every palette: no duplicate large texture sets.
 for group in (active,ambient):
  for parent in list(group.iter()):
   for i,node in enumerate(list(parent)):
    if node.tag!='PartImage':continue
    co=E.Element('Condition');ex=el(co,'Expressions')
    for pid,label,shift,_ in PALETTES[TITLE]:el(ex,'Expression',name=pid).text=eq('palette',pid)
    for pid,label,shift,_ in PALETTES[TITLE]:
     cp=el(co,'Compare',expression=pid);copy_node=copy.deepcopy(node)
     if shift:
      filt=el(copy_node,'ImageFilters');el(filt,'HsbFilter',hueRotate=shift%360,saturate=1,brightness=1)
     cp.append(copy_node)
    parent.remove(node);parent.insert(i,co)
def slot_reading(parent,x,y,w,h,color,expr,size):
 pt=el(parent,'PartText',x=x,y=y,width=w,height=h)
 tx=el(pt,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 ft=el(tx,'Font',family='SYNC_TO_DEVICE',size=size,color=color,weight='MEDIUM')
 templ=el(ft,'Template');templ.text='%s';el(templ,'Parameter',expression=expr)
def slot_icon(parent,x,y,w,h,color,res):
 pt=el(parent,'PartImage',x=x,y=y,width=w,height=h,tintColor=color);el(pt,'Image',resource=res)
def add_slots():
 labels=E.parse(DEST/'res/values/strings.xml')
 symbols=REF/'symbols'
 if not (symbols/'monitoring.png').is_file():raise SystemExit('Missing licensed symbol reference')
 shutil.copy2(symbols/'monitoring.png',DEST/'res/drawable-nodpi'/'slot_monitoring.png')
 with (DEST/'res/raw/notice.txt').open('ab') as f:
  f.write(b'\n');f.write((symbols/'NOTICE.txt').read_bytes());f.write(b'\n');f.write((symbols/'LICENSE.txt').read_bytes())
 for no,label,x,y,w,h in SLOTS[TITLE]:
  key=f'slot_{no}';el(labels.getroot(),'string',name=key).text=label
  slot=el(scene,'ComplicationSlot',x=x,y=y,width=w,height=h,slotId=no,supportedTypes='SHORT_TEXT RANGED_VALUE GOAL_PROGRESS MONOCHROMATIC_IMAGE EMPTY',displayName=key,isCustomizable='TRUE')
  el(slot,'BoundingBox',x=0,y=0,width=w,height=h)
  el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
  for kind in ['SHORT_TEXT','RANGED_VALUE','GOAL_PROGRESS','MONOCHROMATIC_IMAGE']:
   cmp=el(slot,'Complication',type=kind)
   for pid,label,shift,_ in PALETTES[TITLE]:
    style=branch(cmp,eq('palette',pid));c0={'Vernier':'#D2FCDC','Peek':'#D4B4FF','Mitosis':'#D8F5DD'}[TITLE]
    color=hue_color(c0,shift);dim=hue_color({'Vernier':'#739F85','Peek':'#8B749E','Mitosis':'#90AFA0'}[TITLE],shift)
    for night in (False,True):
     grp=el(style,'Group',name=f'slot_{no}_{kind}_{pid}_{"aod" if night else "active"}',x=0,y=0,width=w,height=h,alpha=0 if night else 255)
     el(grp,'Variant',mode='AMBIENT',target='alpha',value=255 if night else 0)
     ink=dim if night else color
     imsize=18 if h<38 else 22
     # Prefer the provider's ambient monochrome icon; fall back to its regular monochrome icon.
     avail='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] != null' if night else '[COMPLICATION.MONOCHROMATIC_IMAGE] != null'
     if night:avail='('+avail+' || [COMPLICATION.MONOCHROMATIC_IMAGE] != null)'
     if kind=='MONOCHROMATIC_IMAGE':
      xico=(w-imsize)//2
      if night:slot_icon(branch(grp,'[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] != null'),xico,(h-imsize)//2,imsize,imsize,ink,'[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]')
      cond=('[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] == null && ' if night else '')+'[COMPLICATION.MONOCHROMATIC_IMAGE] != null'
      slot_icon(branch(grp,cond),xico,(h-imsize)//2,imsize,imsize,ink,'[COMPLICATION.MONOCHROMATIC_IMAGE]')
      slot_icon(branch(grp,'!'+avail if night else '[COMPLICATION.MONOCHROMATIC_IMAGE] == null'),xico,(h-imsize)//2,imsize,imsize,ink,'slot_monitoring')
      continue
     t='[COMPLICATION.TEXT]'
     if kind!='SHORT_TEXT':
      val='[COMPLICATION.RANGED_VALUE_VALUE]' if kind=='RANGED_VALUE' else '[COMPLICATION.GOAL_PROGRESS_VALUE]'
      t='([COMPLICATION.TEXT] != null && [COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.##", '+val+'))'
     # Icons or title, never both. Without either, a generic data icon carries no fake semantics.
     ico=branch(grp,avail)
     if night:slot_icon(branch(ico,'[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] != null'),1,(h-imsize)//2,imsize,imsize,ink,'[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]')
     cond=('[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] == null && ' if night else '')+'[COMPLICATION.MONOCHROMATIC_IMAGE] != null'
     slot_icon(branch(ico,cond),1,(h-imsize)//2,imsize,imsize,ink,'[COMPLICATION.MONOCHROMATIC_IMAGE]')
     slot_reading(ico,imsize+3,0,w-imsize-4,h,ink,t,20 if h>=38 else 18)
     noico='[COMPLICATION.MONOCHROMATIC_IMAGE] == null'+(' && [COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT] == null' if night else '')
     no_icon_branch=branch(grp,noico)
     title=branch(no_icon_branch,'[COMPLICATION.TITLE] != null && [COMPLICATION.TITLE] != ""')
     slot_reading(title,0,0,w,h//2,ink,'[COMPLICATION.TITLE]',13)
     slot_reading(title,0,h//2,w,h-h//2,ink,t,18)
     generic=branch(no_icon_branch,'[COMPLICATION.TITLE] == null || [COMPLICATION.TITLE] == ""')
     slot_icon(generic,1,(h-imsize)//2,imsize,imsize,ink,'slot_monitoring')
     slot_reading(generic,imsize+3,0,w-imsize-4,h,ink,t,20 if h>=38 else 18)
  el(slot,'Complication',type='EMPTY')
 E.indent(labels);labels.write(DEST/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)
 meta=DEST/'face.json';o=json.loads(meta.read_text());o['implementation']['native_editor']['complications']=[{'slotId':k,'label':t,'logical_bounds':[x,y,w,h],'default_provider':'EMPTY','supported_types':['SHORT_TEXT','RANGED_VALUE','GOAL_PROGRESS','MONOCHROMATIC_IMAGE','EMPTY']} for k,t,x,y,w,h in SLOTS[TITLE]];meta.write_text(json.dumps(o,indent=2)+'\n')
def fixture_slots(im,shift,night):
 # Explicit software fixture only: actual APK gets all text and icons from provider.
 d=ImageDraw.Draw(im);scale=im.width//480
 c0={'Vernier':'#D2FCDC','Peek':'#D4B4FF','Mitosis':'#D8F5DD'}[TITLE]
 color=hue_color(c0 if not night else {'Vernier':'#739F85','Peek':'#8B749E','Mitosis':'#90AFA0'}[TITLE],shift)
 for i,(no,label,x,y,w,h) in enumerate(SLOTS[TITLE]):
  ico=Image.open(REF/'symbols'/('cloud.png' if i==0 else 'directions_walk.png')).convert('RGBA')
  size=(18 if h<38 else 22)*scale
  a=ico.getchannel('A').resize((size,size),Image.Resampling.LANCZOS);icon=Image.new('RGBA',(size,size),color);icon.putalpha(a)
  im.alpha_composite(icon,((x+1)*scale,(y*scale+(h*scale-size)//2)))
  font=ImageFont.truetype('DejaVuSans.ttf',(17 if h<38 else 19)*scale)
  d.text(((x+w/2+9)*scale,(y+h/2)*scale),('18°C' if i==0 else '6,240'),font=font,fill=color,anchor='mm')
def gmode(parent,name,active):
 p=el(parent,'Group',name=name,x=0,y=0,width=480,height=480,alpha=255 if active else 0)
 el(p,'Variant',mode='AMBIENT',target='alpha',value=0 if active else 255,duration='.4',interpolation='EASE_IN_OUT')
 return p
hour='([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) == {v}'
minute='[MINUTE] == {v}'
second='[SECOND] == {v}'
date='[DAY] == {v}'
weekday='[DAY_OF_WEEK] == {v}'
DAYS=['SUN','MON','TUE','WED','THU','FRI','SAT']
def pile(img,res,shift=0):
 n,(x,y,w,h)=res;a=Image.open(DEST/'res/drawable-nodpi'/f'{n}.png').convert('RGBA');scale=img.width//480;img.alpha_composite(hue_image(a,shift).resize((w*scale,h*scale),Image.Resampling.LANCZOS),(x*scale,y*scale))
def preview(name,h,m,s,day=27,dow=1,night=False,twelve=False,pulse=72,options=None,slot_fixture=False):
 im=Image.new('RGBA',(960,960),'black')
 cfg=options or {}
 shift=next(q[2] for q in PALETTES[TITLE] if q[0]==cfg.get('palette','original'))
 for res in layers(h if not twelve else (h%12 or 12),m,s,day,dow,night,cfg):pile(im,res,shift)
 if TITLE=='Mitosis' and not night and cfg.get('readings','both') in ('both','pulse'):pile(im,mhr.get(pulse,mhrmissing),shift)
 if slot_fixture:fixture_slots(im,shift,night)
 # Round black background; no invented device screenshot.
 path=DEST/'previews'/f'{name}.png';(im.resize((480,480),Image.Resampling.LANCZOS) if options is not None else im).save(path)
 return im
def begin(title,num,preview_time):
 global DEST,TITLE,OUT,scene,active,ambient,root
 TITLE=title;DEST=ROOT/title
 if DEST.exists():raise SystemExit('Refusing to overwrite project')
 for d in ('res/raw','res/xml','res/values','res/drawable-nodpi','previews','source','licenses'):(DEST/d).mkdir(parents=True,exist_ok=True)
 for f in (REF/'licenses').glob('*'):shutil.copy2(f,DEST/'licenses')
 src=(REF/'Ideas'/f'{num:02d}-{title}.json') if num<6 else REF/'Ideas/06-Mitosis/face.json'
 obj=json.loads(src.read_text());obj['kind']='implementation';obj['implementation']={'format':'WFF4','min_sdk':36,'motion':'Dynamic conditions and mode variants, drawn from original outline geometry.','status':'Resource-only prototype; see build report for verification.'};obj['files']={'source':'source/generate.py','wff':'res/raw/watchface.xml','active':'previews/active.png','aod':'previews/ambient.png','apk':f'{title}.apk'}
 (DEST/'face.json').write_text(json.dumps(obj,indent=2)+'\n')
 (DEST/'AndroidManifest.xml').write_text(f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="studio.sysrv.quartet.{title.lower()}" android:versionCode="6" android:versionName="1.3.2"><uses-sdk android:minSdkVersion="36" android:targetSdkVersion="36"/><uses-feature android:name="android.hardware.type.watch" android:required="true"/><application android:hasCode="false" android:label="@string/app_name" android:icon="@drawable/preview" android:allowBackup="false"><property android:name="com.google.wear.watchface.format.version" android:value="4"/><meta-data android:name="com.google.android.wearable.standalone" android:value="true"/></application></manifest>')
 (DEST/'res/values/strings.xml').write_text(f'<resources><string name="app_name">{title}</string></resources>')
 (DEST/'res/xml/watch_face_info.xml').write_text('<WatchFaceInfo><Preview value="@drawable/preview"/><Category value="CATEGORY_EMPTY"/><AvailableInRetail value="false"/><MultipleInstancesAllowed value="true"/><Editable value="true"/></WatchFaceInfo>')
 srcdir=REF/'Ideas/source' if num<6 else REF/'Ideas/06-Mitosis/source'
 OUT=json.loads((srcdir/'outlines.json').read_text());shutil.copy2(srcdir/'outlines.json',DEST/'source')
 for f in srcdir.glob('*.js'):
  if title in f.name or num==6 or f.name in ('draw.js','core.js','shapes.js'):shutil.copy2(f,DEST/'source')
 shutil.copy2(__file__,DEST/'source/generate.py')
 for script in ('check_editor.py','check_slots.py'):
  if Path(__file__).with_name(script).is_file():shutil.copy2(Path(__file__).with_name(script),DEST/'source'/script)
 shutil.copytree(REF,DEST/'source/reference')
 shutil.copy2(REF/'NOTICE.txt',DEST/'res/raw/notice.txt')
 with (DEST/'res/raw/notice.txt').open('ab') as f:f.write((REF/'licenses/OFL.txt').read_bytes())
 root=E.Element('WatchFace',width='480',height='480');el(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(root,'Metadata',key='PREVIEW_TIME',value=preview_time)
 scene=el(root,'Scene',backgroundColor='#000000');active=gmode(scene,'Active',True);ambient=gmode(scene,'Ambient',False)
def finish(h,m,s):
 palette_wrap();add_slots()
 normalize_tree(root);E.indent(root);E.ElementTree(root).write(DEST/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
 im=preview('active',h,m,s,26 if TITLE=='Vernier' else 27,7 if TITLE=='Vernier' else 1)
 if TITLE=='Mitosis':im=preview('picker',12,21,29,4,3,pulse=70)
 im.resize((480,480),Image.Resampling.LANCZOS).save(DEST/'res/drawable-nodpi/preview.png')
 preview('ambient',h,m,s,night=True)
 # WFF ListOption.icon: show the real ambient artwork as a small selectable
 # thumbnail, since the normal interactive preview cannot render a dimmed scene.
 for option in root.find('UserConfigurations').find("./ListConfiguration[@id='ambient']"):
  value=option.get('id');icon=option.get('icon')
  preview('editor_aod_'+value,h,m,s,night=True,options={'ambient':value}).resize((192,192),Image.Resampling.LANCZOS).save(DEST/'res/drawable-nodpi'/f'{icon}.png',optimize=True)
 for h,m,s in [(0,0,0),(8,58,15),(11,11,30),(12,0,45),(23,59,59),(0,1,1)]:
  for night in (False,True):
   preview(f'{h:02d}_{m:02d}_{s:02d}'+('_ambient' if night else ''),h,m,s,31,7,night)
 preview('12h_23_59',23,59,59,1,2,twelve=True)
 for pid,label,shift,_ in PALETTES[TITLE]:
  if pid!='original':preview(f'palette_{pid}',h,m,s,options={'palette':pid})
 preview('fixture_complications_active',h,m,s,options={'palette':PALETTES[TITLE][1][0]},slot_fixture=True)
 preview('fixture_complications_ambient',h,m,s,night=True,options={'palette':PALETTES[TITLE][1][0]},slot_fixture=True)
 print(TITLE,'ready',flush=True)
if args.face == 'Vernier':
 # Vernier - original relative major tick phases and original minute labels.
 begin('Vernier',4,'10:20:00')
 configure([
  ('scale','Minute scale','full',[('full','Numbered'),('ticks','Ticks only')]),
  ('calendar','Calendar','show',[('show','Show weekday and date'),('hide','Hide calendar')]),
  ('ambient','Always-on display','full',[('full','AOD: Full scale'),('quiet','AOD: Minimal scale')])
 ])
 mint='#A8FFCD'
 def strip(m,labels=True):
  out=''
  for i in range(-15,16):
   a=-i*3.18;v=(m+i)%60;major=i%5==0
   col=mix('#A9FFD4','#32684C',(abs(i)/16)**2)
   out+=rot(a,240,103,rect(240-(2.8 if major else 1.85),348-(23 if major else 13),5.6 if major else 3.7,23 if major else 13,2,col))
   if labels and major and abs(i)<15 and i!=0:out+=rot(a,240,103,word(fmt(v),'lower',23,240,387,col,44))
  return out
 vstrip=series(branch(active,eq('scale','full')),'strip_',range(60),minute,strip)
 vticks=asset('scale_ticks',strip(0,False));part(branch(active,eq('scale','ticks')),vticks)
 vstatic=asset('index',path('M229 301 Q228 298 232 298H248 Q252 298 251 301L242 317 Q240 320 238 317Z','#FFE765')+rect(197,366,86,58,29,mint));part(active,vstatic)
 vh=series(active,'hour_',range(24),hour,lambda n:word(fmt(n),'dial',186,240,193,mint,299,.054))
 vm=series(active,'minute_',range(60),minute,lambda n:word(fmt(n),'solid',32,240,395,'#053820',66))
 calendar=branch(active,eq('calendar','show'))
 vd=series(calendar,'date_',range(1,32),date,lambda n:word(n,'lower',21,278,59,'#D2FCDC',39))
 vw=series(calendar,'weekday_',range(1,8),weekday,lambda n:word(DAYS[n-1],'lower',21,217,59,'#D2FCDC',62))
 # Darker, thinner hour outlines; stable physical positions.
 vha=series(ambient,'ahour_',range(24),hour,lambda n:word(fmt(n),'lower',150,240,193,'#739F85',275,.054))
 vma=series(ambient,'aminute_',range(60),minute,lambda n:word(fmt(n),'lower',32,240,395,'#739F85',66))
 # Ambient retains the curved scale, fixed index and minute capsule as outlines, no filled area.
 def ambient_scale():
  out=''
  for i in range(-15,16):
   major=i%5==0;a=-i*3.18
   col=mix('#659478','#273D30',(abs(i)/16)**2)
   out+=rot(a,240,103,rect(240-(1.4 if major else .85),348-(20 if major else 12),2.8 if major else 1.7,20 if major else 12,1,col))
  return out
 vaidx=asset('ambient_index',ambient_scale()+stroke('M229 301 L240 317 L251 301 Z','#B8AB5C',1.8)+'<rect x="198" y="367" width="84" height="56" rx="28" fill="none" stroke="#42634B" stroke-width="1.8"/>');part(branch(ambient,eq('ambient','full')),vaidx)
 vaquiet=asset('ambient_quiet',stroke('M229 301 L240 317 L251 301 Z','#B8AB5C',1.8)+'<rect x="198" y="367" width="84" height="56" rx="28" fill="none" stroke="#42634B" stroke-width="1.8"/>')
 part(branch(ambient,eq('ambient','quiet')),vaquiet)
 # Four live minute neighbors, reusing a tiny transparent text set rather than all full strips.
 valabels=[]
 for offset in (-10,-5,5,10):
  key='alabel_'+str(offset).replace('-','n')
  vals=series(branch(ambient,eq('ambient','full')+' && '+eq('scale','full')),key+'_',range(60),minute,lambda n:rot(-offset*3.18,240,103,word(fmt((n+offset)%60),'lower',23,240,387,mix('#659478','#273D30',(abs(offset)/16)**2),44)))
  valabels.append(vals)
 def layers(h,m,s,d,w,n,c):
  full=c.get('scale','full')=='full'
  if n:
   details=c.get('ambient','full')=='full'
   return [vha[h],vma[m],vaidx if details else vaquiet]+([x[m] for x in valabels] if details and full else [])
  return [vstrip[m] if full else vticks,vstatic,vh[h],vm[m]]+([vd[d],vw[w]] if c.get('calendar','show')=='show' else [])
 finish(10,20,0)
 preview('editor_ticks_calendar_hidden',10,20,0,26,7,options={'scale':'ticks','calendar':'hide'})
 preview('editor_ambient_ticks',10,20,0,26,7,night=True,options={'scale':'ticks'})
 preview('editor_ambient_quiet',23,59,59,night=True,options={'ambient':'quiet','scale':'ticks','calendar':'hide'})
if args.face == 'Peek':
  
# Peek - fixed eyes/paws and changing pupils and elastic tail. The one-second animation frame excludes time.
 begin('Peek',5,'10:09:21')
 configure([
  ('eyes','Eye movement','tracking',[('tracking','Follow tail'),('still','Look ahead')]),
  ('tail','Tail','swing',[('swing','Animated'),('still','At rest'),('hidden','Hidden')]),
  ('ambient','Always-on display','sleep',[('sleep','AOD: Sleeping cat'),('quiet','AOD: No character')])
 ])
 lilac='#D4B4FF';eye='#C5F875';rose='#FFA0C3'
 def cat():
  out=''
  for side in [-1,1]:
   p=path('M63 79 Q95 36 108 52 Q119 64 124 102 Q97 83 63 79Z','#B493EE')+path('M33 168 C44 118 105 101 129 152 C119 185 69 198 33 168Z',eye)+stroke('M145 176 Q171 162 194 162 M148 188 Q173 184 199 189 M147 200 Q170 202 191 212','#B795DD',3.4)
   paw=move(108,227,path('M-33 7C-35 -25 -9 -31 9 -27 Q34 -23 34 4 Q34 20 16 17 Q5 25 -9 18 Q-31 21 -33 7Z',lilac)+stroke('M-11 18 Q-13 11 -10 3 M12 19 Q16 10 13 3','#000000',3.6))
   out+=move(240,0,group(f'scale({side} 1)',p+paw))
  return out+path('M228 185 Q224 179 231 178 Q240 176 249 178 Q256 179 252 185 L243 195 Q240 198 237 195Z',rose)+dot(240,285,12,lilac)+dot(240,321,12,lilac)
 def pupils(s):
  sw=math.sin(math.radians(6*s));out=''
  for side in [-1,1]:out+=move(240,0,group(f'scale({side} 1)',move(80+side*(5+sw*7),154,path('M0 -34 C-21 -20 -22 15 0 34 C20 14 20 -17 0 -34Z','#000000'))))
  return out
 def tail(s):
  sw=math.sin(math.radians(6*s));x=296+64*sw;y=388+14*math.cos(math.radians(s*6))
  return path(f'M142 432 C97 429 96 371 165 371 C221 371 {x-43} 425 {x} {y} L{x-2} {y+11} C{x-40} 439 203 396 164 396 Q120 394 142 432Z','#AB8AEB')+dot(x,y,20,'black')+dot(x,y,15,rose)
 pc=asset('cat',cat());part(active,pc)
 # Render fractional pupil motion from the original shape source, using one exact state per second.
 pp=series(branch(active,eq('eyes','tracking')),'pupils_',range(60),second,pupils)
 part(branch(active,eq('eyes','still')),pp[0])
 pt=series(branch(active,eq('tail','swing')),'tail_',range(60),second,tail)
 part(branch(active,eq('tail','still')),pt[0])
 ph=series(active,'hour_',range(24),hour,lambda n:word(fmt(n),'solid',100,133,302,lilac,173,.06))
 pm=series(active,'minute_',range(60),minute,lambda n:word(fmt(n),'solid',100,347,302,lilac,173,.06))
 # Original character silhouette held asleep: ears, whiskers, paw contours, nose and static tail.
 sleep=''
 for side in [-1,1]:
  details=stroke('M63 79 Q95 36 108 52 Q119 64 124 102 Q97 83 63 79Z','#79678D',2.6)+stroke('M33 168 C44 118 105 101 129 152 C119 185 69 198 33 168Z','#56743D',1.6)+stroke('M48 159 Q80 177 113 155','#88AA55',2.8)+stroke('M145 176 Q171 162 194 162 M148 188 Q173 184 199 189 M147 200 Q170 202 191 212','#79678D',2)+move(108,227,stroke('M-33 7C-35 -25 -9 -31 9 -27 Q34 -23 34 4 Q34 20 16 17 Q5 25 -9 18 Q-31 21 -33 7Z','#79678D',2.3)+stroke('M-11 18 Q-13 11 -10 3 M12 19 Q16 10 13 3','#79678D',1.5))
  sleep+=move(240,0,group(f'scale({side} 1)',details))
 sleep+=stroke('M228 185 Q224 179 231 178 Q240 176 249 178 Q256 179 252 185 L243 195 Q240 198 237 195Z','#9B7585',1.8)+dot(240,285,7,'#8B749E')+dot(240,321,7,'#8B749E')
 sleep+=stroke('M142 432 C97 429 96 371 165 371 C221 371 253 425 296 402 L294 413 C256 439 203 396 164 396 Q120 394 142 432Z','#6B5689',2.1)+'<circle cx="296" cy="402" r="12" fill="none" stroke="#9B7585" stroke-width="2"/>'
 pa=asset('sleep',sleep);part(branch(ambient,eq('ambient','sleep')),pa)
 pq=asset('ambient_colon',dot(240,285,7,'#8B749E')+dot(240,321,7,'#8B749E'));part(branch(ambient,eq('ambient','quiet')),pq)
 pha=series(ambient,'ahour_',range(24),hour,lambda n:word(fmt(n),'lower',83,133,302,'#8B749E',170,.06))
 pma=series(ambient,'aminute_',range(60),minute,lambda n:word(fmt(n),'lower',83,347,302,'#8B749E',170,.06))
 # For exact visual proof render shifted native pupil layers using same asset geometry and x expression.
 def layers(h,m,s,d,w,n,c):
  if n:return [pa if c.get('ambient','sleep')=='sleep' else pq,pha[h],pma[m]]
  tailmode=c.get('tail','swing')
  return [pc,pp[s if c.get('eyes','tracking')=='tracking' else 0]]+([] if tailmode=='hidden' else [pt[s if tailmode=='swing' else 0]])+[ph[h],pm[m]]
 finish(10,9,21)
 preview('editor_eyes_still_tail_still',10,9,21,options={'eyes':'still','tail':'still'})
 preview('editor_tail_hidden',23,59,59,options={'eyes':'still','tail':'hidden'})
 preview('editor_ambient_time_only',23,59,59,night=True,options={'ambient':'quiet','tail':'hidden','eyes':'still'})
if args.face == 'Mitosis':
  
# Mitosis - continuous sequence of membrane contours at one-second resolution; ambient separates cells.
 begin('Mitosis',6,'12:21:29')
 configure([
  ('membrane','Membrane motion','living',[('living','Living membrane'),('steady','Steady membrane')]),
  ('readings','Readings','both',[('both','Date and heart rate'),('date','Date only'),('pulse','Heart rate only'),('none','No readings')]),
  ('ambient','Always-on display','cells',[('cells','AOD: Cell outlines'),('quiet','AOD: No cell outlines')])
 ])
 a,b,ice,bt,hot,d1,d2=['#CDFB85','#65E9D1','#FDFEE1','#B0FBED','#FFAB98','#243819','#072B2A']
 def pos(x,y):
  t=math.radians(44);return 240+x*math.cos(t)-y*math.sin(t),240+x*math.sin(t)+y*math.cos(t)
 def at(z):return move(240,240,rot(44,0,0,z))
 def edge(n,w=-3):
  aa=220+w; bb=116+w;dd=104;tt=70+w;rr=n+w;u=34+(1-(n-21)/66)*12
  start=(-aa,0)
  curves=[(-aa,-tt,-dd-55,-bb,-dd,-bb),(-dd+74,-bb,-u,-rr,0,-rr),(u,-rr,dd-74,-bb,dd,-bb),(dd+55,-bb,aa,-tt,aa,0),(aa,tt,dd+55,bb,dd,bb),(dd-74,bb,u,rr,0,rr),(-u,rr,-dd+74,bb,-dd,bb),(-dd-55,bb,-aa,tt,-aa,0)]
  p='M'+' '.join(map(str,start))+' '+' '.join('C'+' '.join(map(str,leg)) for leg in curves)+'Z'
  pts=[(*start,0)];length=0;last=start
  for x1,y1,x2,y2,x3,y3 in curves:
   for i in range(1,121):
    t=i/120;v=1-t
    x=last[0]*v**3+3*x1*v*v*t+3*x2*v*t*t+x3*t**3;y=last[1]*v**3+3*y1*v*v*t+3*y2*v*t*t+y3*t**3
    q=pts[-1];length+=math.hypot(x-q[0],y-q[1]);pts.append((x,y,length))
   last=(x3,y3)
  def get(t,o=0):
   val=(t%1)*length
   k=next(i for i,z in enumerate(pts[1:],1) if z[2]>=val)
   x,y,e=pts[k-1];xx,yy,ss=pts[k];r=(val-e)/(ss-e)
   return x+(xx-x)*r+o*(yy-y)/(ss-e),y+(yy-y)*r-o*(xx-x)/(ss-e)
  return p,get
 def membrane(s,steady=False):
  d,get=edge(16+75*(1-s/60))
  out='<defs><linearGradient id="mem" x1="0" x2="1" y1=".15" y2=".85"><stop stop-color="'+a+'"/><stop offset="1" stop-color="'+b+'"/></linearGradient><linearGradient id="inside" x1="0" x2="1" y1=".15" y2=".85"><stop stop-color="'+mix('#000000',d1,.77)+'"/><stop offset="1" stop-color="'+mix('#000000',d2,.83)+'"/></linearGradient></defs>'
  geom=path(d,'url(#inside)')+stroke(d,'url(#mem)',3.55)
  for i in range(1,60):
   if i==30:continue
   t=.25+i/60;main=a if i>30 else b;col=main if i<s and not steady else mix(d1 if i>30 else d2,main,.42)
   if i==s and not steady:geom+=dot(*get(t,11.6),6.2,hot)
   else:
    x,y=get(t,8.5);xx,yy=get(t,16 if i%5==0 else 12.1);geom+=stroke(f'M{x} {y} L{xx} {yy}',col,4.28)
  for t in [.25,.75]:geom+=dot(*get(t),11,'#000000')+dot(*get(t),7.15,hot)
  return out+at(geom)
 def cells():
  z='M-217 0 C-217 -66 -165 -113 -104 -113 C-32 -113 -10 -58 -10 0 C-10 58 -32 113 -104 113 C-165 113 -217 66 -217 0Z'
  return at(stroke(z,'#69805B',2.65)+rot(180,0,0,stroke(z,'#53807A',2.65))+dot(0,-25,4.6,'#BA8D79')+dot(0,25,4.6,'#BA8D79'))
 def bits(night):
  out=''
  for j in range(2):
   cc=[a,b][j];dd=[d1,d2][j];fill=('#548E82' if j else '#7F995A') if night else mix(dd,cc,.58);mute=mix(dd,cc,.29)
   x=105 if j else -105
   X=move(-8,72,rot(-27,0,0,group('scale(.76)',stroke('M-9 -12 C-11 -1 11 -1 9 12 M9 -12 C11 0 -11 -1 -9 12',fill,4 if night else 7.5))))
   q=move(-7,-80,rot(9,0,0,stroke('M-12 -2 Q0 5 12 -2',fill,10)))+dot(18,-80,4.1,mute)+dot(30,-76,2.7,fill)+dot(-28,74,3.6,fill)+dot(-39,69,5,mute)+dot(-97,-4,4.7,mute)+dot(-96,8,2.8,fill)
   out+=move(*pos(x,0),rot(180*j,0,0,X+('' if night else q)))
  return out
 # 60 dynamic, independently cropped membrane frames (no time/date baked into art).
 mf=series(branch(active,eq('membrane','living')),'membrane_',range(60),second,membrane)
 msteady=asset('membrane_steady',membrane(42,True));part(branch(active,eq('membrane','steady')),msteady)
 mb=asset('details',bits(False)+move(107,361,group('scale(1.1)',move(0,17,group('scale(.79)',path('M0 13C-31 -8 -9 -23 0 -11 C9 -23 31 -8 0 13Z',hot))))));part(branch(active,either('readings','both','pulse')),mb)
 mbquiet=asset('details_no_pulse',bits(False));part(branch(active,either('readings','date','none')),mbquiet)
 ma=asset('separated',cells()+bits(True));part(branch(ambient,eq('ambient','cells')),ma)
 mh=series(active,'hour_',range(24),hour,lambda n:mitotype(fmt(n),'soft',95,*pos(-105,0),ice,.046,171))
 mm=series(active,'minute_',range(60),minute,lambda n:mitotype(fmt(n),'soft',95,*pos(105,0),bt,.046,171))
 mha=series(ambient,'ahour_',range(24),hour,lambda n:mitotype(fmt(n),'night',92,*pos(-105,0),'#BAC9A8',.046,171))
 mma=series(ambient,'aminute_',range(60),minute,lambda n:mitotype(fmt(n),'night',92,*pos(105,0),'#9ABFBB',.046,171))
 cal=branch(active,either('readings','both','date'))
 md=series(cal,'date_',range(1,32),date,lambda n:move(373,120,group('scale(1.11)',mitotype(n,'lower',28,0,13,ice,.065))))
 mw=series(cal,'weekday_',range(1,8),weekday,lambda n:move(373,120,group('scale(1.11)',mitotype(DAYS[n-1],'tiny',16,0,-17,b,.09))))
 # Exact original outline style for HR; data-driven and missing states are separate.
 hr=branch(active,either('readings','both','pulse'))
 mhr=series(hr,'pulse_',range(1,301),'round([HEART_RATE]) == {v}',lambda n:move(107,361,group('scale(1.1)',mitotype(n,'lower',24,0,-13,ice,.056))))
 mhrmissing=asset('pulse_missing',stroke('M97 346 H104 M110 346 H117',ice,3))
 co=el(hr,'Condition');ex=el(co,'Expressions');el(ex,'Expression',name='missing').text='round([HEART_RATE]) <= 0 || round([HEART_RATE]) > 300';part(el(co,'Compare',expression='missing'),mhrmissing)
 def layers(h,m,s,d,w,n,c):
  if n:return ([ma] if c.get('ambient','cells')=='cells' else [])+[mha[h],mma[m]]
  read=c.get('readings','both')
  return [mf[s] if c.get('membrane','living')=='living' else msteady,mb if read in ('both','pulse') else mbquiet,mh[h],mm[m]]+([md[d],mw[w]] if read in ('both','date') else [])
 finish(10,9,42)
 preview('editor_steady_date_only',10,9,12,options={'membrane':'steady','readings':'date'})
 preview('editor_pulse_only_unavailable',12,0,29,pulse=0,options={'readings':'pulse'})
 preview('editor_readings_hidden',23,59,59,options={'readings':'none','membrane':'steady'})
 preview('editor_ambient_numbers_only',23,59,59,night=True,options={'ambient':'quiet','readings':'none','membrane':'steady'})
