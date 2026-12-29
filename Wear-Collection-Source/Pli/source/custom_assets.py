from pathlib import Path
from PIL import Image
import numpy as np
d=Path(__file__).resolve().parent.parent/'res/drawable-nodpi'
# Color alternate paper surfaces without flattening the source shader's physical facets.
base=np.asarray(Image.open(d/'paper.png').convert('RGBA')).copy()
for name,target in [('warm',(248,228,194)),('cool',(219,233,248))]:
 a=base.copy()
 for c,v in enumerate(target):a[:,:,c]=np.clip(a[:,:,c]*(v/(247,244,235)[c]),0,255).astype(np.uint8)
 Image.fromarray(a).save(d/('paper_'+name+'.png'))
# Map red shader intensity to new crease pigments; retain paper's grain, bevel shadows and alpha.
names=['fold_%02d'%i for i in range(60)]+['tick_%02d'%i for i in range(60)]+['bell_active','bell_night','deadline_marker']
for name in names:
 a=np.asarray(Image.open(d/(name+'.png')).convert('RGBA')).copy()
 brightness=a[:,:,0]/255.0
 for tone,basecolor in [('blue',(52,151,250)),('green',(36,177,136))]:
  z=a.copy()
  for c,v in enumerate(basecolor):z[:,:,c]=np.clip(brightness*v,0,255).astype(np.uint8)
  Image.fromarray(z).save(d/(name+'_'+tone+'.png'))
