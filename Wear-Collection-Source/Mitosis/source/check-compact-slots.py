#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prove original and compact provider leaf sequence/colors for all fixtures."""
import argparse,itertools,re,xml.etree.ElementTree as ET
from pathlib import Path

def select(node,palette,data,ambient):
    if node.tag=="Condition":
        predicates={x.get("name"):x.text for x in node.findall("Expressions/Expression")}
        for c in node.findall("Compare"):
            if evaluate(predicates[c.get("expression")],palette,data):
                yield from select(c,palette,data,ambient)
                return
    elif node.tag=="Group":
        alpha=node.get("alpha","255")
        if ambient:
            v=node.find('./Variant[@mode="AMBIENT"][@target="alpha"]')
            if v is not None:alpha=v.get("value")
        if alpha=="255":
            for c in node:yield from select(c,palette,data,ambient)
    elif node.tag in ("PartImage","PartText"):
        yield resolved(node,palette)
    else:
        for c in node:yield from select(c,palette,data,ambient)

def evaluate(expr,palette,data):
    expr=expr.replace('[CONFIGURATION.palette]',repr(palette))
    expr=re.sub(r'\[COMPLICATION\.([A-Z_]+)\]',lambda m:repr(data[m[1]]),expr)
    expr=re.sub(r'\bnull\b','None',expr).replace('&&',' and ').replace('||',' or ')
    expr=re.sub(r'!(?!=)',' not ',expr).strip()
    # Only the fixed null-equality and known enum predicates emitted by the
    # local slot generator. No external arbitrary expression is accepted.
    if not re.fullmatch(r"[A-Za-z0-9_\s!=()'\"\-]+",expr):raise ValueError(expr)
    return bool(eval(expr,{"__builtins__":{}},{}))

def resolve_color(expr,palette):
    for choice in expr.split(' : '):
        if '?' not in choice:
            assert re.fullmatch(r'#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?',choice)
            return choice
        predicate,value=choice.split(' ? ')
        if evaluate(predicate,palette,{}):return value
    raise ValueError(expr)

def resolved(node,palette):
    attrs=dict(node.attrib)
    children=[]
    for c in node:
        if c.tag=="Transform" and c.get("target") in ("color","tintColor"):
            attrs[c.get("target")]=resolve_color(c.get("value"),palette)
        else:children.append(resolved(c,palette))
    return (node.tag,attrs,(node.text or "").strip(),children)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("before",type=Path);p.add_argument("after",type=Path);a=p.parse_args()
    old,new=(ET.parse(q).getroot() for q in (a.before,a.after))
    def remove_slots(root):
        scene=root.find("Scene")
        slots=scene.findall("ComplicationSlot")
        for s in slots:scene.remove(s)
        return slots
    sa,sb=remove_slots(old),remove_slots(new)
    assert resolved(old,"original")==resolved(new,"original"),"Dial art or editor altered"
    assert len(sa)==len(sb)==2
    opts=[x.get("id") for x in old.findall('./UserConfigurations/ListConfiguration[@id="palette"]/ListOption')]
    count=0
    for a,b in zip(sa,sb):
        assert a.attrib==b.attrib
        for typ,palette,ambient,icon,ambient_icon,title,text in itertools.product(
            ["SHORT_TEXT","RANGED_VALUE","GOAL_PROGRESS","MONOCHROMATIC_IMAGE","EMPTY"],opts+["invalid"],
            [False,True],[None,"icon"],[None,"ambient"],[None,"title"],[None,"42"]):
            data={"MONOCHROMATIC_IMAGE":icon,"MONOCHROMATIC_IMAGE_AMBIENT":ambient_icon,"TITLE":title,"TEXT":text}
            select_old=list(select(a.find(f'Complication[@type="{typ}"]'),palette,data,ambient))
            select_new=list(select(b.find(f'Complication[@type="{typ}"]'),palette,data,ambient))
            assert select_old==select_new,(typ,palette,ambient,data)
            count+=1
    print(f"{count} provider fixtures: geometry, content, RGBA colors, visibility and ordering exact; unchanged main dial")
if __name__=="__main__":main()
