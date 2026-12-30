"""GPL-3.0-or-later. Native Lustre resource generation and independent reference renderer.
The fold field follows the originating studio.cjs equations. Only optical field
textures are rasterized; WFF owns the clock, transparency and moving layers.
"""
from pathlib import Path
import json,re,math,hashlib
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
R=Path(__file__).resolve().parents[1]; D=R/'res/drawable-nodpi'; P=R/'previews'
N=480
y,x=np.mgrid[:N,:N]; x=(x+.5-N/2)/(N/2); y=(y+.5-N/2)/(N/2)
r=np.hypot(x,y); theta=np.arctan2(x,-y)
w=(theta*12/(2*np.pi)-.58*(1-np.minimum(1,r*r))+12)%12
k=np.floor(w).astype(int); q=w-k
# Same deterministic LCG grain; excluded samples do not advance the original RNG.
noise=np.zeros((N,N)); seed=3921
for j,i in zip(*np.where(r<=1.004)):
    seed=(1664525*seed+1013904223)&0xffffffff
    noise[j,i]=((seed>>28)-8)*.24
f=r*(1.85-.85*r)
clip=np.clip((1-r)*N/2+.5,0,1)
raw=(R/'source/concept/studio.cjs').read_text().split('const palettes = [',1)[1].split('].map',1)[0]
pal=np.array([[int(s[a:a+2],16) for a in (0,2,4)] for s in re.findall(r'[0-9a-f]{6}',raw)]).reshape(3,12,3,3)
def smooth(z): z=np.clip(z,0,1);return z*z*(3-2*z)
def opening(cut,k):
    d=(cut-k+6)%12-6
    return smooth((d+.09)/.18)*(1-smooth((d-.91)/.18))
def field(p,op,spec,ambient=False,ring=True,glint=True):
    left,right,inner=pal[p,k,0],pal[p,k,1],pal[p,k,2]
    edge=left*(1-q[...,None])+right*q[...,None]
    heart=(inner*(.58+.22*q[...,None])+edge*(.42-.22*q[...,None]))*.92+16
    fold=(q*5)%1
    op=np.broadcast_to(op,r.shape)
    spec=np.broadcast_to(spec,r.shape)
    shade=(.75+.25*spec)*(1-.11*np.sin(q*np.pi))*(1+op*(.5-fold)*.7)*1.04
    gleam=op*.34*(1-fold)**4
    edge=edge*shade[...,None]+gleam[...,None]*155+(spec[...,None]**7*11 if glint else 0)
    value=heart+(edge-heart)*f[...,None]+noise[...,None]
    if ambient:
        value*= (.017+.41*r**8)[...,None]
        if ring:
            # Preserve original interior curvature at <=7 RGB; brighten only the edge.
            dim=value*np.minimum(1,7/np.maximum(value.max(axis=-1),1))[...,None]
            blend=smooth((r-.950)/.015)[...,None]
            value=dim*(1-blend)+value*blend
    return np.clip(value,0,255)
def img(rgb,alpha=clip):
    return Image.fromarray(np.rint(np.dstack((rgb,np.broadcast_to(alpha,r.shape)*255))).astype('uint8'),'RGBA')
def save(image,name): image.save(D/(name+'.png'),optimize=True)
def alpha(image,opacity):
    out=image.copy(); out.putalpha(out.getchannel('A').point(lambda a:round(a*opacity)));return out
def roundline(d,coords,width,col):
    d.line(coords,fill=col,width=round(width))
    rad=width/2
    for u,v in (coords[0],coords[-1]):d.ellipse((u-rad,v-rad,u+rad,v+rad),fill=col)
def hand(kind,ambient,p=0):
    S=3;im=Image.new('RGBA',(N*S,N*S));d=ImageDraw.Draw(im)
    def ln(y0,y1,width,col):roundline(d,[(240*S,(240+y0)*S),(240*S,(240+y1)*S)],width*S,col)
    if kind=='seconds':
        ln(34,-232,2.5,'#c7fff3' if p==1 else '#fff1a2')
    else:
        length,width=(116,16) if kind=='hour' else (192,12.2)
        ln(0,-45,3.5 if ambient else 5,'white')
        ln(-40,-length,width*.6 if ambient else width,'white')
        if not ambient:
            sh=im.getchannel('A').filter(ImageFilter.GaussianBlur(4*S)).point(lambda a:round(a*.45))
            shadow=Image.new('RGBA',im.size,(34,4,38,0));shadow.putalpha(sh)
            out=Image.new('RGBA',im.size);out.alpha_composite(shadow,(0,3*S));out.alpha_composite(im);im=out
    return im.resize((N,N),Image.Resampling.LANCZOS)
def pin(p,ambient):
    S=3;im=Image.new('RGBA',(N*S,N*S));d=ImageDraw.Draw(im)
    for rad,col in ((10.6,'white'),(7.8,'#dcdce7' if ambient else '#c7fff3' if p==1 else '#fff1a2'),(4.5,'#28132c')):
        d.ellipse(tuple(v*S for v in (240-rad,240-rad,240+rad,240+rad)),fill=col)
    return im.resize((N,N),Image.Resampling.LANCZOS)
def render_assets():
    D.mkdir(parents=True,exist_ok=True);P.mkdir(exist_ok=True)
    bounds={}
    for p in range(3):
        for aod in (False,True):
            mode='ambient' if aod else 'active'
            base=img(field(p,0,.5+.5*np.cos(w*2*np.pi/12) if aod else 1,aod,glint=aod))
            if aod:base=base.resize((240,240),Image.Resampling.LANCZOS)
            save(base,f'{mode}_{p}')
            for i in range(12):
                mask=(k==i)*clip
                # Cropped disjoint sectors avoid allocating a square per fan.
                image=img(field(p,1,.5+.5*np.cos(w*2*np.pi/12) if aod else 1,aod,glint=aod),mask)
                if aod:
                    box=image.getbbox(); box=(box[0]//2*2,box[1]//2*2,((box[2]+1)//2)*2,((box[3]+1)//2)*2)
                else:box=image.getbbox()
                bounds[f'{mode}_{p}_fan_{i}']=box
                tile=image.crop(box)
                if aod:tile=tile.resize((tile.width//2,tile.height//2),Image.Resampling.LANCZOS)
                save(tile,f'{mode}_{p}_fan_{i}')
            pin_img=pin(p,aod);box=pin_img.getbbox();bounds[f'{mode}_pin_{p}']=box;save(pin_img.crop(box),f'{mode}_pin_{p}')
        save(hand('seconds',False,p),f'seconds_{p}')
    for mode in ('active','ambient'):
        for h in ('hour','minute'):save(hand(h,mode=='ambient'),f'{mode}_{h}')
    # Reflection mask rotates live; twist follows the pleats, not straight spokes.
    # The original varying shade is multiplicative along the edge. Alpha mask
    # preserves geometry and performs that modulation with no per-second images.
    spec=.5+.5*np.cos(w*2*np.pi/12)
    rgba=np.zeros((N,N,3))
    save(img(rgba,clip*f*.25*(1-spec)), 'reflection_shadow')
    # White highlight term ~8 levels; soft, high-exponent moving reflection.
    save(img(np.full((N,N,3),255),clip*f*.048*(spec**7)),'reflection_glint')
    (R/'source/bounds.json').write_text(json.dumps(bounds,indent=2)+'\n')
    for p in range(3):
        for mode in ('active','ambient'):
            im=render_native(p,10*3600+8*60+37.2,mode=='ambient',bounds)
            im.save(P/f'{mode}_{p}.png')
    (P/'active_0.png').replace(P/'active.png');(P/'ambient_0.png').replace(P/'ambient.png')
    render_native(0,70570,False,bounds).save(D/'preview.png')
    return bounds
def rotate(im,deg):return im.rotate(-deg,resample=Image.Resampling.BICUBIC)
def asset(name):return Image.open(D/(name+'.png')).convert('RGBA')
def render_native(p,t,ambient,bounds):
    mode='ambient' if ambient else 'active'
    if ambient:t=math.floor(t/60)*60
    im=Image.new('RGBA',(N,N),'black'); im.alpha_composite(asset(f'{mode}_{p}').resize((N,N),Image.Resampling.BICUBIC))
    for i in range(12):
        name=f'{mode}_{p}_fan_{i}'
        box=bounds[name];tile=asset(name).resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.BICUBIC)
        im.alpha_composite(alpha(tile,float(opening(t/300%12,i))),tuple(box[:2]))
    if not ambient:
        for n in ('reflection_shadow','reflection_glint'):im.alpha_composite(rotate(asset(n),t*6%360))
    for h,a in [('hour',t/120%360),('minute',t/10%360)]:
        im.alpha_composite(rotate(asset(f'{mode}_{h}'),a))
    if not ambient:im.alpha_composite(rotate(asset(f'seconds_{p}'),t*6%360))
    name=f'{mode}_pin_{p}';im.alpha_composite(asset(name),tuple(bounds[name][:2]))
    im.putalpha(Image.fromarray(np.rint(clip*255).astype('uint8')))
    return im
def original_field(p,t,ambient,ring=False):
    if ambient:t=math.floor(t/60)*60
    return img(field(p,opening(t/300%12,k),.5+.5*np.cos((w-t/5%12)*2*np.pi/12),ambient,ring))
def reference(p,t,ambient,ring=False):
    if ambient:t=math.floor(t/60)*60
    im=original_field(p,t,ambient,ring)
    for h,a in [('hour',t/120%360),('minute',t/10%360)]:im.alpha_composite(rotate(hand(h,ambient),a))
    if not ambient:im.alpha_composite(rotate(hand('seconds',False,p),t*6%360))
    im.alpha_composite(pin(p,ambient));return im
if __name__=='__main__':render_assets()
