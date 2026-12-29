#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Replace exact 10-way numeral image selectors with native bitmap characters.

Use intrinsic source dimensions and a zero-pivot outer transform so the old
nonuniform pixel rectangle is unchanged. The existing glyph masks, role tints,
draw order and all ten exact original branch expressions are retained.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

DIMENSIONS={"code":(113,146), "index":(119,146)}


def bitmap_selector(condition):
    cases = condition.findall("Compare")
    if len(cases) != 10 or len(condition) != 11:
        return
    if any(len(c) != 1 or c[0].tag != "PartImage" or len(c[0]) != 1 or
           c[0][0].tag != "Image" for c in cases):
        return
    resources=[c[0][0].get("resource","") for c in cases]
    match=re.fullmatch(r"tp_num_(code|index)_0",resources[0])
    if not match:
        return
    face=match.group(1)
    if resources != [f"tp_num_{face}_{i}" for i in range(10)]:
        return
    image=cases[0][0]
    if set(image.attrib) != {"x","y","width","height","tintColor"} or any(c[0].attrib!=image.attrib for c in cases):
        return
    predicates={e.get("name"): (e.text or "").strip() for e in condition.find("Expressions")}
    if len(predicates)!=10 or any(c.get("expression") not in predicates for c in cases):
        return
    return face,image,predicates,cases


def compact(root):
    count=0
    used=set()
    for parent in list(root.iter()):
        for idx,condition in enumerate(list(parent)):
            if condition.tag!="Condition":
                continue
            result=bitmap_selector(condition)
            if not result:
                continue
            face,image,predicates,cases=result
            w,h=DIMENSIONS[face]
            out=ET.Element("Group",name=f"BitmapDigit_{count}",x=image.get("x"),y=image.get("y"),
                width=str(w),height=str(h),pivotX="0",pivotY="0",
                scaleX=f"{int(image.get('width'))/w:.15g}",scaleY=f"{int(image.get('height'))/h:.15g}")
            part=ET.SubElement(out,"PartText",x="0",y="0",width=str(w),height=str(h))
            run=ET.SubElement(part,"Text",align="CENTER",maxLines="1")
            font=ET.SubElement(run,"BitmapFont",family=f"turnpoint_{face}_bitmap",size=str(h),color=image.get("tintColor"))
            template=ET.SubElement(font,"Template")
            template.text="%s"
            expression="".join(f'({predicates[c.get("expression")]}) ? "{i}" : ' for i,c in enumerate(cases))+'""'
            ET.SubElement(template,"Parameter",expression=expression)
            parent.remove(condition)
            parent.insert(idx,out)
            count+=1
            used.add(face)
    if count:
        assert used==set(DIMENSIONS),used
        assert root.find("BitmapFonts") is None
        fonts=ET.Element("BitmapFonts")
        root.insert(list(root).index(root.find("Scene")),fonts)
        for face,(w,h) in sorted(DIMENSIONS.items()):
            family=ET.SubElement(fonts,"BitmapFont",name=f"turnpoint_{face}_bitmap")
            for n in range(10):
                ET.SubElement(family,"Character",name=str(n),resource=f"tp_num_{face}_{n}",width=str(w),height=str(h))
    return count


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml",type=Path)
    args=parser.parse_args()
    tree=ET.parse(args.xml)
    count=compact(tree.getroot())
    if count:
        ET.indent(tree,"  ");tree.write(args.xml,encoding="utf-8",xml_declaration=True)
    print(f"Compacted {count} exact numeral selectors")


if __name__=="__main__":
    main()
