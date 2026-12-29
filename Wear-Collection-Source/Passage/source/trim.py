from pathlib import Path
from PIL import Image
import json
root=Path(__file__).resolve().parent.parent;d=root/'res/drawable-nodpi';bounds={}
for prefix,scale in [('pair',2),('night',1)]:
 for i in range(60):
  p=d/f'{prefix}_{i}.png';im=Image.open(p).convert('RGBA');bb=im.getbbox()
  if im.size==(228*scale,144*scale):
   bb=(bb[0]//scale*scale,bb[1]//scale*scale,(bb[2]+scale-1)//scale*scale,(bb[3]+scale-1)//scale*scale)
   im.crop(bb).save(p);bounds[p.stem]=[x//scale for x in bb]
  else:raise RuntimeError('Regenerate untrimmed assets before trim.py')
(root/'source/pair_bounds.json').write_text(json.dumps(bounds))
