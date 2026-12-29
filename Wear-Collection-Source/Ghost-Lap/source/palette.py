"""Ghost Lap variant recoloring. Original default values and geometry unchanged."""
from pathlib import Path
from PIL import Image
import numpy as np
# awake colors, dim track colors, ticks, AOD and badge fills.
ORIGINAL=['#D6FF36','#F2FE39','#B1FB38','#64ADFF','#6ECCFF','#4F91FF','#22291D','#19222E','#646C2A','#4A5920','#395A8E','#2C5686','#798D2E','#39639A','#7A9357','#90AD68','#293320','#1E2B3C']
PALETTES={
 'lime':dict(zip(ORIGINAL,ORIGINAL)),
 'ember':dict(zip(ORIGINAL,['#FF9655','#FFD16D','#F87849','#67DDF8','#A1F2FF','#42BCD9','#30241D','#192B32','#76512F','#78432A','#346A78','#28758B','#A45836','#358DA1','#AD785A','#D19069','#40291E','#1D323A'])),
 'mint':dict(zip(ORIGINAL,['#7FFFCB','#C9FFE4','#4FD6A5','#CEAEFF','#F0C8FF','#AF8BF4','#1D3029','#282037','#3D795F','#287558','#66518C','#7352A0','#489B78','#846AB0','#5B997E','#86C7AC','#1E392F','#302344']))}
def rgb(s):return np.array([int(s[i:i+2],16) for i in [1,3,5]],dtype=float)
def cr(s):return 'colorRgb('+','.join(str(int(c)) for c in rgb(s))+')'
def recolor_assets(D):
 D=Path(D)
 assets={'shoe_icon':('#D6FF36',0),'shoe_ambient':('#7A9357',0),'pace_icon':('#64ADFF',1),'runner_0_0':('#D6FF36',0),'runner_0_1':('#D6FF36',0),'runner_1_0':('#64ADFF',1),'runner_1_1':('#64ADFF',1)}
 for p,m in PALETTES.items():
  if p=='lime':continue
  for stem,(original,_) in assets.items():
   im=Image.open(D/(stem+'.png')).convert('RGBA');a=np.array(im).astype(np.float32)
   old=rgb(original);new=rgb(m[original]); v=a[:,:,:3]
   # only recolor pixels belonging to the source saturated accent; leave black silhouettes untouched.
   mask=(v.max(axis=2)-v.min(axis=2)>35)&(v.max(axis=2)>60)&(a[:,:,3]>0)
   # preserves antialias edges by projecting old accent mixture against dark ink.
   ink=np.array([5,7,10],np.float32); t=np.clip(np.sum((v-ink)*(old-ink),axis=2)/np.sum((old-ink)**2),0,1)
   v[mask]=(ink+(new-ink)*t[:,:,None])[mask]
   Image.fromarray(np.clip(a,0,255).astype('uint8'),'RGBA').save(D/(stem+'_'+p+'.png'))
 return set(assets)
def mapped(value,p):
 m=PALETTES[p]
 return m.get(value,value)
