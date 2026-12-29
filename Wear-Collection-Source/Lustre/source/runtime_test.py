"""Strict host resource, optical and time-boundary tests; no device claim."""
import unittest,json,math
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image
from generate import opening,render_native,reference
R=Path(__file__).resolve().parents[1]
B=json.loads((R/'source/bounds.json').read_text())
class Lustre(unittest.TestCase):
    def test_every_second(self):
        for sec in range(3600):
            o=np.array([opening(sec/300,k) for k in range(12)])
            self.assertAlmostEqual(o.sum(),1,places=8)
            self.assertLessEqual(np.count_nonzero(o>0),2)
            self.assertTrue(0<=np.min(o)<=np.max(o)<=1)
            self.assertGreater(o[int(sec/300)],0)
    def test_exact_bearings(self):
        for t in range(0,86400,7):
            self.assertAlmostEqual((t/10)%360,((t//60)%60)*6+(t%60)/10)
            self.assertAlmostEqual((t/120)%360,((t//3600)%12)*30+((t//60)%60)*.5+(t%60)/120)
    def test_resources(self):
        tree=ET.parse(R/'res/raw/watchface.xml')
        for leaf in tree.iter('Image'):
            n=leaf.attrib['resource']
            if n.startswith('['):continue
            self.assertTrue((R/'res/drawable-nodpi'/f'{n}.png').is_file(),n)
        self.assertEqual(len(tree.findall('.//Group[@name="activeSeconds"]')),1)
    def test_ambient_lit_area_all_palette_sectors(self):
        Y,X=np.mgrid[:480,:480]; circle=(X+.5-240)**2+(Y+.5-240)**2<=240**2
        maxlit=0
        for p in range(3):
            for i in range(12):
                t=36000+300*i+150
                a=np.array(render_native(p,t,True,B))[:,:,:3]
                lit=np.count_nonzero(np.max(a,axis=2)[circle]>8)/np.count_nonzero(circle)
                maxlit=max(maxlit,lit)
                self.assertLessEqual(lit,.15,(p,i,lit))
        print('max ambient lit RGB>8',maxlit)
    def test_distinct_palettes(self):
        ims=[np.asarray(render_native(p,36677.2,False,B)).astype(float) for p in range(3)]
        for i in range(3):
            for j in range(i):
                self.assertGreater(np.mean(np.abs(ims[i]-ims[j])),12)
    def test_active_native_reference(self):
        for p in range(3):
            for t in (36000,36300,36677.2,39599.9):
                a=np.asarray(render_native(p,t,False,B)).astype(float)
                b=np.asarray(reference(p,t,False)).astype(float)
                mask=b[:,:,3]>250
                self.assertLess(np.mean(np.abs(a[:,:,:3]-b[:,:,:3])[mask]),15)
if __name__=='__main__':unittest.main()
