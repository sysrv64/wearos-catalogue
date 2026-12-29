"""Native WFF4 complication slot renderer. Provider owns value, units, icon and tap intent."""
from xml.etree import ElementTree as E
def el(p,tag,**attrs):return E.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
def condition(p,expressions):
 c=el(p,'Condition');x=el(c,'Expressions')
 for i,e in enumerate(expressions):el(x,'Expression',name='c'+str(i)).text=e
 return [el(c,'Compare',expression='c'+str(i)) for i in range(len(expressions))]
def image(p,x,y,w,h,res,color):
 a=el(p,'PartImage',x=x,y=y,width=w,height=h,tintColor=color);el(a,'Image',resource=res);return a
def text(p,x,y,w,h,font,size,color,expr):
 q=el(p,'PartText',x=x,y=y,width=w,height=h);t=el(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE');f=el(t,'Font',family='SYNC_TO_DEVICE',size=size,color=color);r=el(f,'Template');r.text='%s';el(r,'Parameter',expression=expr);return q
def variant(p,value,target='alpha'):el(p,'Variant',mode='AMBIENT',target=target,value=value)
_group_id=0
def group(p,w,h,ambient):
 global _group_id
 _group_id+=1
 g=el(p,'Group',name='MetricGroup'+str(_group_id),x=0,y=0,width=w,height=h,alpha=0 if ambient else 255);variant(g,255 if ambient else 0);return g
def icon(p,w,h,color,ambient,mono_only=False,short=False,hide_missing=False):
 if mono_only:
  size=min(w,h)-4;res='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]' if ambient else '[COMPLICATION.MONOCHROMATIC_IMAGE]'
  if hide_missing:
   target=condition(p,[f'textLength({res})>0'])[0]
   image(target,(w-size)//2,(h-size)//2,size,size,res,color)
   if ambient:
    target=condition(p,[f'textLength({res})==0 && textLength([COMPLICATION.MONOCHROMATIC_IMAGE])>0'])[0]
    image(target,(w-size)//2,(h-size)//2,size,size,'[COMPLICATION.MONOCHROMATIC_IMAGE]',color)
  else:image(p,(w-size)//2,(h-size)//2,size,size,res,color)
  return
 size=min(26,h-4);x=5;y=max(2,(h-size)//2)
 provider,generic=condition(p,['[CONFIGURATION.metric_icon] == "provider"','[CONFIGURATION.metric_icon] == "generic"'])
 res='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]' if ambient and not short else '[COMPLICATION.MONOCHROMATIC_IMAGE]'
 if hide_missing:
  target=condition(provider,[f'textLength({res})>0'])[0]
  image(target,x,y,size,size,res,color)
  if ambient and not short:
   target=condition(provider,[f'textLength({res})==0 && textLength([COMPLICATION.MONOCHROMATIC_IMAGE])>0'])[0]
   image(target,x,y,size,size,'[COMPLICATION.MONOCHROMATIC_IMAGE]',color)
 else:image(provider,x,y,size,size,res,color)
 image(generic,x,y,size,size,'metric_monitoring',color)
def range_bar(p,x,y,w,h,color,bg):
 d=el(p,'PartDraw',x=0,y=0,width=x+w,height=y+h)
 a=el(d,'Rectangle',x=x,y=y,width=w,height=h);el(a,'Fill',color=bg)
 b=el(d,'Rectangle',x=x,y=y,width=w,height=h);el(b,'Fill',color=color)
 ratio='clamp(([COMPLICATION.RANGED_VALUE_VALUE] - [COMPLICATION.RANGED_VALUE_MIN]) / (([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN]) > 0.0001 ? ([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN]) : 0.0001), 0, 1)'
 el(b,'Transform',target='width',value=f'{w} * {ratio}')
def build_metric_slot(scene,slot_id,x,y,w,h,label,font,active,ambient,bg_active,bg_ambient,hide_aod=False,hide_missing_icon=False):
 slot=el(scene,'ComplicationSlot',slotId=slot_id,x=x,y=y,width=w,height=h,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',displayName=label,isCustomizable='TRUE')
 el(slot,'BoundingBox',x=0,y=0,width=w,height=h);el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 if hide_aod:variant(slot,0)
 for typ in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE']:
  c=el(slot,'Complication',type=typ)
  for night in ([False] if hide_aod else [False,True]):
   g=c if hide_aod else group(c,w,h,night);color=ambient if night else active;bg=bg_ambient if night else bg_active
   if typ=='MONOCHROMATIC_IMAGE':icon(g,w,h,color,night,True,hide_missing=hide_missing_icon);continue
   icon(g,w,h,color,night,short=typ=='SHORT_TEXT',hide_missing=hide_missing_icon);tx=35 if h>=36 else 27;tw=w-tx-4
   if typ=='SHORT_TEXT':
    if h>=44:
     text(g,tx,0,tw,int(h*0.63),font,min(28,h//2),color,'[COMPLICATION.TEXT]')
     text(g,tx,int(h*.58),tw,h-int(h*.58),font,min(15,h//3),color,'[COMPLICATION.TITLE]')
    else:text(g,tx,0,tw,h,font,min(20,h-6),color,'[COMPLICATION.TEXT]')
   else:
    # Preserve the data source's own formatted text if supplied, and always show its actual raw value.
    # A dimensionless normalized bar uses provider MIN/MAX; never invent units or percent labels.
    shown='[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.##", [COMPLICATION.RANGED_VALUE_VALUE])'
    if h>=44:
     text(g,tx,0,tw,int(h*.48),font,min(24,h//2),color,shown)
     text(g,tx,int(h*.47),tw,18,font,14,color,'[COMPLICATION.TITLE]')
     range_bar(g,tx,h-6,tw,4,color,bg)
    else:
     text(g,tx,0,tw,h-6,font,min(19,h-8),color,shown)
     range_bar(g,tx,h-4,tw,3,color,bg)
 return el(slot,'Complication',type='EMPTY')
