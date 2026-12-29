#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Share exact complication geometry across Mitosis colorways.

Native WFF4 color transforms retain the five original literals. FastWWF lowers
the finite color decisions to static branches for older WFF profiles. Full-color
dial and pulse assets deliberately retain their original HSB filters and masks.
"""
from __future__ import annotations
import argparse
import copy
from pathlib import Path
import re
import xml.etree.ElementTree as ET

PALETTE = re.compile(r'\[CONFIGURATION\.palette\] == "([a-z_]+)"')
COLOR_PROPERTIES = {"PartImage": {"tintColor"}, "Font": {"color"}, "Stroke":{"color"}, "Fill":{"color"}}


def strip_colors(node):
    """Allow only name and supported literal color variation."""
    props=COLOR_PROPERTIES.get(node.tag,set())
    return (node.tag,
        {k:v for k,v in node.attrib.items() if k!="name" and k not in props},
        (node.text or "").strip(), tuple(strip_colors(c) for c in node))


def merge(comp, palettes):
    variants={}
    for cond in comp:
        if cond.tag!="Condition":
            return False
        expr={e.get("name"):(e.text or "").strip() for e in cond.findall("Expressions/Expression")}
        for branch in cond.findall("Compare"):
            m=PALETTE.fullmatch(expr[branch.get("expression")])
            if not m or len(branch)!=1 or m.group(1) in variants:
                return False
            variants[m.group(1)]=branch[0]
        if len(cond)!=1+len(cond.findall("Compare")):
            return False
    if set(variants)!=set(palettes):
        return False
    root=copy.deepcopy(variants[palettes[0]])
    sig=strip_colors(root)
    if any(strip_colors(v)!=sig for v in variants.values()):
        raise ValueError("Complication palette variants differ in geometry, content or visibility")
    counterparts=[list(variants[p].iter()) for p in palettes]
    for i,node in enumerate(list(root.iter())):
        for key in sorted(COLOR_PROPERTIES.get(node.tag,set())):
            values=[n[i].get(key) for n in counterparts]
            if len(set(values))==1:
                continue
            if any(v is None or not re.fullmatch(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?',v) for v in values):
                raise ValueError(f"Unsupported nonliteral palette role {values}")
            expression=" : ".join(f'[CONFIGURATION.palette] == "{p}" ? {v}' for p,v in zip(palettes,values) if p!=palettes[-1])+" : "+values[-1]
            ET.SubElement(node,"Transform",target=key,value=expression)
    # Preserve original behavior when configuration is absent/invalid.
    for c in list(comp):comp.remove(c)
    condition=ET.SubElement(comp,"Condition")
    expr=ET.SubElement(ET.SubElement(condition,"Expressions"),"Expression",name="known_palette")
    expr.text=" || ".join(f'[CONFIGURATION.palette] == "{p}"' for p in palettes)
    ET.SubElement(condition,"Compare",expression="known_palette").append(root)
    return True


def compact(root):
    cfg=root.find('./UserConfigurations/ListConfiguration[@id="palette"]')
    palettes=[v.get("id") for v in cfg.findall("ListOption")]
    count=0
    for comp in root.findall("./Scene/ComplicationSlot/Complication"):
        if comp.get("type")=="EMPTY":continue
        if merge(comp,palettes):count+=1
    if count not in (0,8):raise ValueError(f"Expected eight independent slot/provider branches, found {count}")
    return count


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("xml",type=Path)
    args=p.parse_args()
    tree=ET.parse(args.xml)
    count=compact(tree.getroot())
    if count:
        ET.indent(tree,"  ")
        tree.write(args.xml,encoding="utf-8",xml_declaration=True)
    print(f"Compacted {count} complication provider branches")


if __name__=="__main__":
    main()
