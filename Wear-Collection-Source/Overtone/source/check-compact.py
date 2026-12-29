#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare actual before/after pose-bank render commands at deterministic states."""
from pathlib import Path
import argparse
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def jsnode(node):
    return {"tag": node.tag, "a": node.attrib, "text": (node.text or "").strip(),
            "children": [jsnode(c) for c in node]}


def banks(path, compacted):
    root=ET.parse(path).getroot()
    selected=[]
    for parent in root.iter():
        for i,child in enumerate(list(parent)):
            if compacted:
                match=child.tag=="Group" and child.get("name","").startswith("CompactedPoseBank")
            else:
                match=child.tag=="Condition" and [e.get("name") for e in child.findall("Expressions/Expression")]==[f"b{i}" for i in range(10)]
            if not match:continue
            selected.append(jsnode(child))
            parent.remove(child);parent.insert(i,ET.Element("POSE_BANK"))
    return root,selected


def shape(node):
    return node.tag,node.attrib,(node.text or "").strip(),[shape(c) for c in node]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    args=p.parse_args()
    old,a=banks(args.before,False)
    new,b=banks(args.after,True)
    assert len(a)==len(b)==5
    assert shape(old)==shape(new), "Non-pose artwork, data or controls changed"
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/"banks.json";data.write_text(json.dumps([a,b]))
        subprocess.run(["node",str(Path(__file__).with_name("check-compact.cjs")),str(data)],check=True)

if __name__=="__main__":main()
