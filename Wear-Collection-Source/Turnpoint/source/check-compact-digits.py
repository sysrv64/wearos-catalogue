#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify all converted digit mappings, transformed geometry and exact predicates."""
import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from compact_digits import DIMENSIONS,bitmap_selector


def shape(node):
    return node.tag,node.attrib,(node.text or "").strip(),[shape(c) for c in node]


def verify(before,after):
    old,new=(ET.parse(p).getroot() for p in (before,after))
    fonts=new.find("BitmapFonts")
    assert fonts is not None
    for family in fonts:
        face=family.get("name").removeprefix("turnpoint_").removesuffix("_bitmap")
        w,h=DIMENSIONS[face]
        assert [x.attrib for x in family]==[dict(name=str(i),resource=f"tp_num_{face}_{i}",width=str(w),height=str(h)) for i in range(10)]
    new.remove(fonts)
    before_selectors=[]
    after_digits=[]
    for parent in list(old.iter()):
        for i,c in enumerate(list(parent)):
            if c.tag!="Condition":continue
            info=bitmap_selector(c)
            if info:
                before_selectors.append(info)
                parent.remove(c);parent.insert(i,ET.Element("COMPACT_DIGIT"))
    for parent in list(new.iter()):
        for i,g in enumerate(list(parent)):
            if g.tag=="Group" and g.get("name","").startswith("BitmapDigit_"):
                after_digits.append(g)
                parent.remove(g);parent.insert(i,ET.Element("COMPACT_DIGIT"))
    assert len(before_selectors)==len(after_digits)==228
    assert shape(old)==shape(new),"Non-digit scene elements changed"
    # Preserve every original branch including invalid expression fallback.
    for (face,image,predicates,cases),g in zip(before_selectors,after_digits):
        w,h=DIMENSIONS[face]
        assert (int(g.get("width")),int(g.get("height")))==(w,h)
        assert (g.get("x"),g.get("y"))==(image.get("x"),image.get("y"))
        assert g.get("pivotX")==g.get("pivotY")=="0"
        assert math.isclose(w*float(g.get("scaleX")),int(image.get("width")),abs_tol=1e-12)
        assert math.isclose(h*float(g.get("scaleY")),int(image.get("height")),abs_tol=1e-12)
        t=g.find("PartText")
        assert t.attrib==dict(x="0",y="0",width=str(w),height=str(h))
        f=t.find("./Text/BitmapFont")
        assert f.attrib==dict(family=f"turnpoint_{face}_bitmap",size=str(h),color=image.get("tintColor"))
        template=f.find("Template")
        assert template.text.strip()=="%s"
        expected="".join(f'({predicates[c.get("expression")]}) ? "{i}" : ' for i,c in enumerate(cases))+'""'
        assert template.find("Parameter").get("expression")==expected
    return len(before_selectors)*10


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("before",type=Path);p.add_argument("after",type=Path);a=p.parse_args()
    print(f"{verify(a.before,a.after)} exact glyph decisions; geometry, tint, selectors and all non-digit artwork retained")


if __name__=="__main__":main()
