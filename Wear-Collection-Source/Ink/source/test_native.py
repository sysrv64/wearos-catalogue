#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent XML dispatch check of every millisecond in both minute phases."""
from pathlib import Path
import re,json,xml.etree.ElementTree as E
root=Path(__file__).resolve().parents[1]
xml=E.parse(root/'res/raw/watchface.xml').getroot()
assets=json.loads((root/'source/layout.json').read_text())
active=xml.find(".//Group[@name='Active']")
assert active.find("Variant").attrib==dict(mode='AMBIENT',target='alpha',value='0')
ambient=xml.find(".//Group[@name='Ambient']")
assert len(ambient.findall('PartImage'))==4
part=[active.find(f".//Group[@name='Partial{i}']") for i in range(4)]
def compile_tree(node):
 if node.tag=='Group':
  assert node.get('name').startswith('Frame')
  name=node.get('name')
  nib=node.find('PartImage/Image').get('resource')
  assert nib in assets
  parity = {}
  branch=node.find('Condition')
  if branch is not None:
   for compare in branch.findall('Compare'):
    expr=branch.find(f"Expressions/Expression[@name='{compare.get('expression')}']").text
    odd=int(expr[-1]);r=compare.find('PartImage/Image').get('resource')
    assert expr==f'([MINUTE]%2)=={odd}' and r in assets
    parity[odd]=r
  return name,nib,parity
 assert node.tag=='Condition'
 assert len(node.findall('Expressions/Expression'))==1
 expr=node.find('Expressions/Expression').text
 m=re.fullmatch(r'\(\[SECOND\]\+\[MILLISECOND\]/1000\)<([\d.]+)',expr)
 assert m,expr
 return round(float(m.group(1))*1000),compile_tree(node.find('Compare')[0]),compile_tree(node.find('Default')[0])
trees=[compile_tree(g.find('Condition')) for g in part]
def select(tree,ms):
 depth=0
 while isinstance(tree[0],int):
  depth+=1
  tree=tree[1 if ms<tree[0] else 2]
 return tree,depth
visited=set();max_depth=0
for ms in range(60000):
 i=ms//15000;k=(ms%15000)//125
 (name,nib,parity),depth=select(trees[i],ms)
 assert name==f'Frame{i}_{k}' and nib==f'ink_nib_{i}_{k}'
 for odd,prefix in ((0,'write'),(1,'erase')):
  desired=f'ink_full_{i}' if odd and k==0 else f'ink_{prefix}_{i}_{k}'
  actual=parity.get(odd)
  assert actual==(desired if desired in assets else None)
  visited.add((i,k,odd));max_depth=max(max_depth,depth)
assert len(visited)==960 and max_depth==7
print('120,000 millisecond/phase cases; 960 frame/phase states; max 7 dispatch comparisons; exact XML resource selection.')
