from pathlib import Path
import subprocess,struct,math,numpy as np,json
from PIL import Image
r=Path(__file__).parent;out=r.parent/'res/drawable-nodpi';n=960;exe=r/'paper-render-temp';subprocess.run(['g++','-O2',str(r/'paper.cpp'),'-o',str(exe)],check=True)
# Same C++ physical grain, light and fold shadows, now twice the original WFF resolution.
raw=subprocess.check_output([str(exe),str(n),'0','181','0'],input=b''.join(struct.pack('ff',a,b)+bytes(n*n*4) for a,b in [(0,0),(0,60)]));exe.unlink();base,selected=[Image.frombytes('RGBA',(n,n),raw[i*n*n*4:(i+1)*n*n*4]) for i in range(2)]
base.save(out/'paper.png');y,x=np.ogrid[:n,:n];a=np.mod(np.arctan2(x+.5-n/2,-(y+.5-n/2)),2*np.pi)*60/(2*np.pi);bounds=[];s=np.asarray(selected).copy();b=np.asarray(base);diff=np.any(s[:,:,:3]!=b[:,:,:3],axis=2)
for i in range(60):
 mask=(a>=i)&(a<i+1)&diff&(s[:,:,3]>0);z=s.copy();z[:,:,3]=np.where(mask,z[:,:,3],0);im=Image.fromarray(z);bb=im.getbbox();bb=(bb[0]//2*2,bb[1]//2*2,(bb[2]+1)//2*2,(bb[3]+1)//2*2);im.crop(bb).save(out/f'fold_{i:02}.png');bounds.append(tuple(v//2 for v in bb))
for i in range(60):
 f=out/f'tick_full_{i}.png';im=Image.open(f);bb=im.getbbox();im.crop(bb).save(out/f'tick_{i:02}.png');bounds.append(bb);f.unlink()
(r/'fold_bounds.json').write_text(json.dumps(bounds))
