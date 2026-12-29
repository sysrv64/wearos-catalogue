#!/usr/bin/env python3
"""Mirror Shear's proven adaptive upper complication into its lower rail.

Both capsules use opposite choices on a diameter. The lower capsule is
rotated spatially, not its text or icon. Its independent provider is empty
by default and does not alter any existing artwork.
"""
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
def add_slot(root=ROOT):
    xml=ET.parse(root/'res/raw/watchface.xml')
    scene=xml.getroot().find('Scene')
    upper=scene.find("ComplicationSlot[@slotId='1']")
    if scene.find("ComplicationSlot[@slotId='2']") is not None:
        raise RuntimeError('Lower adaptive provider already exists')
    lower=copy.deepcopy(upper)
    lower.set('slotId','2')
    lower.set('name','adaptive_lower_data')
    lower.set('displayName','slot_data_lower')
    lower.set('y',str(480-int(upper.get('y'))-int(upper.get('height'))))
    # Capsule spans 104 of the 288px-wide slot. Opposite top selection
    # gives the opposite point with the same perpendicular clearance.
    for group in lower.iter('Group'):
        if group.get('name') not in ('active_metric','ambient_metric'):
            continue
        group.set('name',group.get('name')+'_lower')
        move=group.find("Transform[@target='x']")
        assert move is not None
        assert move.get('value').endswith('? 0 : 184)')
        move.set('value','(184 - ('+move.get('value')+'))')
    scene.append(lower)
    ET.indent(xml,space='  ');xml.write(root/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
    strings=ET.parse(root/'res/values/strings.xml')
    ET.SubElement(strings.getroot(),'string',name='slot_data_lower').text='Adaptive lower data'
    ET.indent(strings,space='  ');strings.write(root/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)
    path=root/'face.json';meta=json.loads(path.read_text())
    slot=copy.deepcopy(next(s for s in meta['editor']['complication_slots'] if s['slot_id']=='1'))
    slot['slot_id']='2';slot['label']='Adaptive lower data';slot['geometry']['y']=lower.get('y')
    meta['editor']['complication_slots'].append(slot)
    path.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':add_slot()
