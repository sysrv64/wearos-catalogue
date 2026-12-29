# Alternate phosphor colors preserve the original shader's luminance and alpha.
from pathlib import Path
from PIL import Image
import numpy as np
d=Path(__file__).resolve().parent.parent/'res/drawable-nodpi'
for name in ['digit_'+str(i) for i in range(10)]+['night_'+str(i) for i in range(10)]+['colon_night']:
 a=np.asarray(Image.open(d/(name+'.png')).convert('RGBA')).copy()
 lum=(a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722)/255
 # Preserve luminance in translucent PNG representation. Ambient remains low brightness via original alpha.
 for tone,rgb in [('amber',(255,208,123)),('ice',(170,229,255))]:
  z=a.copy()
  for c in range(3):z[:,:,c]=np.clip(lum*rgb[c]/.85,0,255).astype(np.uint8)
  im=Image.fromarray(z)
  if name.startswith('night_') or name=='colon_night':im=im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS)
  im.save(d/(name+'_'+tone+'.png'))
a=np.asarray(Image.open(d/'aod_art.png').convert('RGBA')).copy()
# Black OLED lower region: no globe; preserve upper satellite, stars, and time clearance.
Image.fromarray(a[:640,:,:]).resize((480,320),Image.Resampling.LANCZOS).save(d/'aod_art_noglobe.png')
