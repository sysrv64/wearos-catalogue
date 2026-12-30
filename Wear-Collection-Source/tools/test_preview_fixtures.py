#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep picker fixture time and generated artwork tied to the catalogue."""
from datetime import date,time
import hashlib
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
PICKER='res/drawable-nodpi/preview.png'

class PreviewFixturesTest(unittest.TestCase):
    def test_catalogue_fixture_inventory_and_metadata(self):
        data=json.loads((ROOT/'preview-fixtures.json').read_text())
        self.assertEqual(data['schema'],1)
        catalog=json.loads((ROOT/'catalog.json').read_text())['faces']
        folders={Path(face['metadata']).parent.name for face in catalog}
        self.assertEqual(folders,set(data['faces']))
        seen_minutes=set()
        seen_hashes=set()
        for folder,row in data['faces'].items():
            with self.subTest(face=folder):
                self.assertEqual(time.fromisoformat(row['time']).isoformat(),row['time'])
                minute=row['time'][:5]
                self.assertNotIn(minute,seen_minutes)
                seen_minutes.add(minute)
                demo=row['demonstration_values']
                self.assertIsInstance(demo,dict)
                if 'date' in demo:
                    self.assertEqual(date.fromisoformat(demo['date']).isoformat(),demo['date'])
                xml=ET.parse(ROOT/folder/'res/raw/watchface.xml')
                meta=xml.getroot().find("Metadata[@key='PREVIEW_TIME']")
                self.assertIsNotNone(meta)
                self.assertEqual(meta.get('value'),row['time'])
                manifest=json.loads((ROOT/folder/'generated-assets.json').read_text())
                matches=[r for r in manifest['files'] if r['path']==PICKER]
                self.assertEqual(len(matches),1)
                expected=matches[0]
                self.assertNotIn(expected['rgba_sha256'],seen_hashes)
                seen_hashes.add(expected['rgba_sha256'])
                path=ROOT/folder/PICKER
                if path.is_file():
                    # Also assert that actually generated picker image is the
                    # pinned source-derived output, rather than a stale PNG.
                    from PIL import Image
                    with Image.open(path) as image:
                        self.assertEqual(image.size,(expected['width'],expected['height']))
                        self.assertEqual(hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest(),expected['rgba_sha256'])

if __name__=='__main__':
    unittest.main()
