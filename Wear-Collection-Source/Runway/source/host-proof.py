#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the actual Verity-rendered WFF output against original concept renderer."""
import argparse,subprocess,math,json
from pathlib import Path
from datetime import datetime,timedelta,timezone
from PIL import Image,ImageChops,ImageStat
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--classpath',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    # Source-layer proofs are independently regenerated in temporary staging by asset generator.
    subprocess.run(['python3',str(ROOT/'generate-assets.py'),'--proof-dir',str(a.out/'concept')],check=True)
    fixtures=[('active',53,False),('ambient',53,True),('gate',60,False),('walk',61,False),('return',89,False)]
    out=[]
    for name,sec,ambient in fixtures:
        instant=(datetime(2026,12,29,9,27,tzinfo=timezone.utc)+timedelta(seconds=sec)).isoformat(timespec='milliseconds').replace('+00:00','Z')
        case=a.out/f'{name}.properties'
        case.write_text(f'face=runway\ninstant={instant}\nzone=UTC\nmode={"AOD" if ambient else "ACTIVE"}\nsurface=LIVE\ntarget_wff=4\nviewport=480x480\n')
        image=a.out/f'{name}.png'
        subprocess.run(['java','-Djava.awt.headless=true','-Xmx1g','-cp',a.classpath,'studio.sysrv.verity.MainKt','render',str(ROOT),'--case',str(case),'--out',str(image),'--meta',str(a.out/f'{name}.meta'),'--report',str(a.out/f'{name}.json')],check=True)
        with Image.open(a.out/'concept'/f'{name}-original.png') as orig,Image.open(image) as actual:
            orig=orig.convert('RGB'); actual=actual.convert('RGB'); delta=ImageChops.difference(orig,actual)
            mae=sum(ImageStat.Stat(delta).mean)/3
            large=sum(max(p)>40 for p in delta.getdata())/480**2*100
            lit=sum(max(p)>8 for p in actual.getdata())/(math.pi*240**2)*100
            item={'case':name,'mean_absolute_rgb_error':mae,'pixels_channel_delta_gt_40_percent':large,'lit_circular_area_percent':lit}
            if mae>2.5 or large>2 or (ambient and lit>15):raise RuntimeError(str(item))
            out.append(item)
    (a.out/'proof.json').write_text(json.dumps({'scope':'HOST_ONLY','cases':out},indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
