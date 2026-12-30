#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Production source tests; independent of design browser and APK signing."""
from pathlib import Path
import hashlib
import itertools
import json
import re
import runpy
import tempfile
import unittest
import xml.etree.ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'res/raw/watchface.xml'
class Port(unittest.TestCase):
    def setUp(self):
        self.xml=E.parse(RAW).getroot()

    def test_authored_xml_deterministic(self):
        c=runpy.run_path(str(ROOT/'source/compile_wff.py'))
        with tempfile.TemporaryDirectory() as d:
            c['emit'](Path(d))
            for f in ('res/raw/watchface.xml','res/values/strings.xml'):
                self.assertEqual((ROOT/f).read_bytes(),(Path(d)/f).read_bytes())

    def test_no_fast_clock_source_and_native_primitives(self):
        xml=RAW.read_text()
        for token in ('[MILLISECOND]','[SECOND_MILLISECOND]','[UTC_TIMESTAMP]','[SECONDS_IN_DAY]','[SECOND]'):
            self.assertNotIn(token,xml)
        self.assertFalse(self.xml.findall('.//SequenceImages'))
        self.assertEqual(4,len(self.xml.findall('./BitmapFonts/BitmapFont')))
        self.assertTrue(self.xml.findall('.//Arc'))
        self.assertTrue(self.xml.findall('.//Animation'))
        self.assertTrue(all(a.get('fps')=='15' and a.get('duration')=='0.18' for a in self.xml.findall('.//Animation')))
        for g in self.xml.iter('Group'):
            if g.get('name','').endswith('Ambient'):
                self.assertFalse(g.findall('.//Animation'))

    def test_palette_and_style_native(self):
        u=self.xml.find('UserConfigurations')
        palette=u.findall('ColorConfiguration')
        self.assertEqual([5,5],[len(x.find('ColorOption').get('colors').split()) for x in palette])
        names=['ember','iris','mint','peach','dusk','pistachio','graphite','glacier','lemon']
        for p in palette:self.assertEqual(names,[o.get('id')for o in p])
        self.assertEqual(names,[x.get('id')for x in u.find('Flavors')])
        for f in u.find('Flavors'):
            binds={x.get('id'):x.get('optionId')for x in f}
            self.assertEqual(f.get('id'),binds['palette'])
            self.assertEqual(f.get('id'),binds['palette_ink'])
            self.assertEqual('outline',binds['aod_style'])
        self.assertEqual('outline',u.find("./ListConfiguration[@id='aod_style']").get('defaultValue'))

    def test_runtime_provider_contract(self):
        slots=self.xml.findall('./Scene/ComplicationSlot')
        self.assertEqual(['0','1','2','3','4'],[s.get('slotId')for s in slots])
        provider=slots[3].find('DefaultProviderPolicy')
        self.assertEqual('studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.CalendarWindowDataSource',provider.get('primaryProvider'))
        self.assertEqual('RANGED_VALUE',provider.get('primaryProviderType'))
        self.assertEqual('EMPTY',provider.get('defaultSystemProvider'))
        self.assertEqual('NEXT_EVENT',slots[4].find('DefaultProviderPolicy').get('defaultSystemProvider'))
        sent=E.tostring(slots[3],encoding='unicode')
        for condition in ('[COMPLICATION.RANGED_VALUE_MIN] == 0','[COMPLICATION.RANGED_VALUE_MAX] == 86400',
                          '[COMPLICATION.TITLE] == "START"','[COMPLICATION.TITLE] == "END"','textLength([COMPLICATION.TEXT]) == 5'):
            self.assertIn(condition,sent)
        self.assertNotIn('DeadlineDataSource',sent)
        self.assertNotIn('JourneyDataSource',sent)
        for i,j in itertools.combinations(slots,2):
            def bounds(slot):
                b=slot.find('BoundingBox')
                return tuple(int(b.get(k))for k in ('x','y','width','height'))
            x,y,w,h=bounds(i);a,b,c,d=bounds(j)
            self.assertFalse(x<a+c and a<x+w and y<b+d and b<y+h,(i.get('slotId'),j.get('slotId')))

    def test_preview_fixture_is_not_live(self):
        fixture=json.loads((ROOT/'source/preview-fixture.json').read_text())
        self.assertTrue(fixture['illustrative'])
        self.assertEqual('08:17:00',self.xml.find("./Metadata[@key='PREVIEW_TIME']").get('value'))
        self.assertNotIn(fixture['event_title'],RAW.read_text())
        self.assertNotIn(fixture['event_location'],RAW.read_text())

    def test_source_asset_inventory(self):
        manifest=json.loads((ROOT/'generated-assets.json').read_text())
        resources={Path(x['path']).stem for x in manifest['files']}
        needed={e.get('resource')for e in self.xml.iter() if re.fullmatch('[a-z][a-z0-9_]*',e.get('resource',''))}
        needed.add('preview')
        needed.add('headroom_text')
        self.assertEqual(needed,resources)
        for row in manifest['source_outputs']:
            self.assertEqual(row['sha256'],hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()
