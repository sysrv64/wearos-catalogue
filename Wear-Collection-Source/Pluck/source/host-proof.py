#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare actual Verity host rendering against direct original Canvas renderer.
This is host evidence only; does not claim a physical Wear OS runtime pass.
"""
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
from datetime import datetime,timezone,timedelta
import argparse,subprocess,math,json
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--classpath',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=False)
 records=[]
 fixtures=[('active',10*3600+9*60+19.990,False),('ambient',10*3600+9*60+19.990,True),('unison',round(43200*10/11,3),False),('preload',10*3600+9*60+19.72,False),('release',10*3600+9*60+20.10,False),('settling',10*3600+9*60+21.24,False),('minute-wrap',10*3600+9*60+59.990,False),('side-calendar',3*3600+32*60+8.45,False)]
 for label,t,ambient in fixtures:
  original=a.out/f'{label}-concept.png'; actual=a.out/f'{label}.png'
  subprocess.run(['node',str(ROOT/'source/concept/host-reference.cjs'),str(original),str(t),str(int(ambient))],check=True)
  case=a.out/f'{label}.properties'
  instant=(datetime(2026,12,29,tzinfo=timezone.utc)+timedelta(seconds=t)).isoformat(timespec='milliseconds').replace('+00:00','Z')
  case.write_text(f'face=pluck\ninstant={instant}\nzone=UTC\nmode={"AOD" if ambient else "ACTIVE"}\nsurface=LIVE\ntarget_wff=4\nviewport=480x480\n')
  subprocess.run(['java','-Xmx2g','-Djava.awt.headless=true','-cp',a.classpath,'studio.sysrv.verity.MainKt','render',str(ROOT),'--case',str(case),'--out',str(actual),'--meta',str(a.out/f'{label}.meta'),'--report',str(a.out/f'{label}.json')],check=True)
  with Image.open(original) as x,Image.open(actual) as y:
   x=x.convert('RGB');y=y.convert('RGB');diff=ImageChops.difference(x,y)
   mae=sum(ImageStat.Stat(diff).mean)/3
   max40=sum(max(z)>40 for z in diff.getdata())/(480*480)*100
   lit=sum(max(z)>8 for z in y.getdata())/(math.pi*240**2)*100
  result={'case':label,'mean_absolute_rgb_error':mae,'pixels_channel_delta_gt_40_percent':max40,'lit_circular_area_percent':lit}
  if mae>1 or max40>1 or (ambient and lit>15):raise RuntimeError('Visual parity threshold exceeded: '+str(result))
  records.append(result)
 (a.out/'proof.json').write_text(json.dumps({'scope':'HOST_ONLY','cases':records},indent=2)+'\n')
 print(json.dumps(records,indent=2))
if __name__=='__main__':main()
