#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-only rendering harness for the authored XML (not Android renderer)."""
import json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'previews'
dest.mkdir(parents=True,exist_ok=True)
def convert(e):return {'tag':e.tag,'a':e.attrib,'text':(e.text or '').strip(),'children':[convert(x) for x in e]}
subprocess.run(['node',str(root/'source/concept/host-proof.cjs'),str(root),str(dest)],input=json.dumps(convert(ET.parse(root/'res/raw/watchface.xml').getroot())),text=True,check=True)
