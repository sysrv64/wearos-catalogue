from pathlib import Path
import json
from PIL import Image
r=Path(__file__).parent;p=r/'.phosphor-raster';out=r.parent/'res/drawable-nodpi'
for name,w,h in json.loads((p/'index.json').read_text()):
 Image.frombytes('RGBA',(w,h),(p/(name+'.rgba')).read_bytes()).save(out/(name+'.png'))
