#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Source-derived, deterministic white-alpha sprite renderer (Pillow only).
The original paths/bitmap/letter outlines retain original MIT/OFL notices.
"""
from pathlib import Path
import json,re,math
from PIL import Image, ImageDraw, ImageChops
ROOT=Path(__file__).parent
G=json.loads((ROOT/'glyphs.json').read_text())
LETTERS=json.loads((ROOT/'letters.json').read_text())
TYPE=G['type']; BITS=G['bitmap']+[G['bitmap'][6][::-1]]
assert len(TYPE)==9 and len(BITS)==10 and all(len(s)==99 for s in BITS)
SS=6
OUTPUT=2
W,H=134,168
DAYS=['SUN','MON','TUE','WED','THU','FRI','SAT']
PALETTES={'original':('#F4F4EE','#FF4919','#BCBCB9','#88898B'),
          'snow':('#EBF6FF','#73C4FD','#B7C8D5','#8396A5'),
          'acid':('#F1F6DF','#C8F94B','#BBC4A8','#8A9975')}
PALETTES.update({
    'paper': ('#FFF5DD', '#F3BC66', '#CDC2AE', '#A19580'),
    'rose': ('#FFF0F7', '#F688B4', '#D6B9CB', '#A18C9D'),
    'orchid': ('#F2EAFF', '#C7A0FA', '#C9BCD9', '#9A89AE'),
    'mono': ('#F5F5F5', '#C6C6C6', '#B8B8B8', '#8E8E8E'),
})

def parse_path(path, matrix):
    """Only the original absolute M L H V Q Z SVG commands are accepted."""
    tokens=re.findall(r'[A-Za-z]|-?(?:\d+(?:\.\d*)?|\.\d+)',path)
    i=0; curr=(0.,0.); contours=[]; points=[]
    def take():
        nonlocal i
        x=float(tokens[i]);i+=1;return x
    def emit(p): points.append(matrix(*p))
    while i<len(tokens):
        cmd=tokens[i];i+=1
        if cmd=='M':
            if points: contours.append(points)
            points=[];curr=(take(),take());emit(curr)
        elif cmd=='L':curr=(take(),take());emit(curr)
        elif cmd=='H':curr=(take(),curr[1]);emit(curr)
        elif cmd=='V':curr=(curr[0],take());emit(curr)
        elif cmd=='Q':
            q=(take(),take());end=(take(),take());start=curr
            # Subdivide adaptively in supersampled screen coordinates.
            a,b,c=map(lambda p:matrix(*p),(start,q,end))
            d=math.hypot(a[0]-b[0],a[1]-b[1])+math.hypot(b[0]-c[0],b[1]-c[1])
            steps=max(8,min(256,math.ceil(d/2)))
            for j in range(1,steps+1):
                t=j/steps;u=1-t
                emit((u*u*start[0]+2*u*t*q[0]+t*t*end[0],u*u*start[1]+2*u*t*q[1]+t*t*end[1]))
            curr=end
        elif cmd=='Z':
            if points:
                points.append(points[0]);contours.append(points);points=[]
        else:raise ValueError('unsupported original path token '+cmd)
    if points:contours.append(points)
    return contours

def fill_contours(mask, contours):
    # Digit paths use even-odd winding. The retained font contours are disjoint
    # or nested and preserve the same holes. XOR avoids painting counters solid.
    a=Image.new('1',mask.size)
    for p in contours:
        b=Image.new('1',mask.size);ImageDraw.Draw(b).polygon(p,fill=1);a=ImageChops.logical_xor(a,b)
    return ImageChops.lighter(mask,a.convert('L'))

def sprite(mask):
    m=mask.resize((mask.width*OUTPUT//SS,mask.height*OUTPUT//SS),Image.Resampling.LANCZOS)
    out=Image.new('RGBA',m.size,(255,255,255,0));out.putalpha(m);return out

def digit(n, style):
    m=Image.new('L',(W*SS,H*SS))
    if style=='dot':
        d=ImageDraw.Draw(m)
        for i,v in enumerate(BITS[n]):
            if v=='1':
                x=67+((i%9)-4)*14.1;y=84+((i//9)-5)*14.95;r=6.35
                d.ellipse(tuple(round(z*SS) for z in (x-r,y-r,x+r,y+r)),fill=255)
    else:
        def matrix(x,y):
            if n==9:x,y=90-x,110-y
            return ((2+x*266/185)*SS,(2+y*164/110)*SS)
        contours=parse_path(TYPE[6 if n==9 else n],matrix)
        if style=='outline':
            # Original Canvas stroke is 2.1 units vertically and 2.03 horizontally.
            d=ImageDraw.Draw(m)
            for c in contours:d.line(c,fill=255,width=round(2.065*SS),joint='curve')
        else:m=fill_contours(m,contours)
    return sprite(m)

def lettering(text,face,size,track,box,indices=None):
    f=LETTERS[face];items=[f[ch] for ch in text]
    start=items[0][1][0];end=items[-1];w=sum(v[2]+track for v in items)-track-start-end[2]+end[1][2]
    k=size/f['H'][1][3];ox=box[0]/2-k*w/2;oy=box[1]/2+size/2
    m=Image.new('L',(box[0]*SS,box[1]*SS));adv=0
    for i,(path,bbox,a) in enumerate(items):
        if path and (indices is None or i in indices):
            def matrix(x,y):return ((ox+k*(x+adv-start))*SS,(oy-k*y)*SS)
            m=fill_contours(m,parse_path(path,matrix))
        adv+=a+track
    return sprite(m)

def build_images():
    images={}
    for s in ('solid','dot','outline'):
        for i in range(10): images[f'ras_{s}_{i}']=digit(i,s)
    for v,day in enumerate(DAYS,1): images[f'ras_weekday_{v}']=lettering(day+' 00','dot',20,40,(110,26),{0,1,2})
    for i in range(10):
        images[f'ras_date_tens_{i}']=lettering('MON '+str(i)+'0','dot',20,40,(110,26),{4})
        images[f'ras_date_ones_{i}']=lettering('MON 0'+str(i),'dot',20,40,(110,26),{5})
    for i in range(60): images[f'ras_seconds_{i}']=lettering(f'{i:02d}','regular',23,0,(46,30))
    return images

def tint(im,color):
    result=Image.new('RGBA',im.size,color);result.putalpha(im.getchannel('A'));return result

def render_fixture(images,h,m,s,weekday=2,date=28,ambient=False,palette='original'):
    fg,accent,outline,ash=PALETTES[palette]
    canvas=Image.new('RGBA',(480*OUTPUT,480*OUTPUT),(0,0,0,255))
    def layer(style,col):
        im=Image.new('RGBA',canvas.size)
        for y,value in ((151,h),(329,m)):
            for i,n in enumerate(f'{value:02d}'):
                x=(104,242)[i] if style=='dot' else (105,105+95*266/185)[i]
                im.alpha_composite(tint(images[f'ras_{style}_{n}'],col),(round(x*OUTPUT),(y-84)*OUTPUT))
        return im
    cut=69+342*s/60
    if ambient:canvas.alpha_composite(layer('outline',outline))
    else:
        for style,box in [('dot',(0,round((cut+4)*OUTPUT),480*OUTPUT,480*OUTPUT)),('solid',(0,0,480*OUTPUT,round((cut-4)*OUTPUT)))]:
            im=layer(style,fg);canvas.alpha_composite(im.crop(box),box[:2])
        chord=math.sqrt(max(0,217**2-(cut-240)**2))
        d=ImageDraw.Draw(canvas)
        d.line(((240-chord)*OUTPUT,cut*OUTPUT,(240+chord)*OUTPUT,cut*OUTPUT),fill=accent,width=4*OUTPUT)
        for x in (240-chord,240+chord):d.ellipse(tuple(round(z*OUTPUT) for z in (x-6,cut-6,x+6,cut+6)),fill=accent)
    for resource in (f'ras_weekday_{weekday}',f'ras_date_tens_{date//10}',f'ras_date_ones_{date%10}'):
        canvas.alpha_composite(tint(images[resource],ash if ambient else fg),(185*OUTPUT,29*OUTPUT))
    if not ambient:canvas.alpha_composite(tint(images[f'ras_seconds_{int(s)}'],accent),(217*OUTPUT,425*OUTPUT))
    mask=Image.new('L',canvas.size);ImageDraw.Draw(mask).ellipse((0,0,canvas.width-1,canvas.height-1),fill=255)
    canvas.putalpha(mask);return canvas

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);a=parser.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    images=build_images()
    images['preview']=render_fixture(images,19,27,12,weekday=4,date=25).resize((480,480),Image.Resampling.LANCZOS)
    for key,image in images.items():image.save(a.output/(key+'.png'),optimize=True)
