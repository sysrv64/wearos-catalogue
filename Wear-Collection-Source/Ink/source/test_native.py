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
frames=active.find(".//Group[@name='ActiveFrames']")
assert frames is not None
def compile_leaf(node):
 assert node.tag=='Group' and node.get('name','').startswith('Frame')
 name=node.get('name')
 nib=node.find('PartImage/Image').get('resource')
 assert nib in assets
 parity={}
 branch=node.find('Condition')
 if branch is not None:
  for compare in branch.findall('Compare'):
   expr=branch.find(f"Expressions/Expression[@name='{compare.get('expression')}']").text
   odd=int(expr[-1]);r=compare.find('PartImage/Image').get('resource')
   assert expr==f'([MINUTE]%2)=={odd}' and r in assets
   parity[odd]=r
 return name,nib,parity
def compile_sec(node):
 if node.tag=='Group':
  return compile_leaf(node)
 assert node.tag=='Condition' and len(node.findall('Expressions/Expression'))==1
 expr=node.find('Expressions/Expression').text
 m=re.fullmatch(r'\[SECOND\]<(\d+)',expr)
 assert m,expr
 return ('sec',int(m.group(1)),compile_sec(node.find('Compare')[0]),compile_sec(node.find('Default')[0]))
def compile_ms(node):
 if node.tag=='Condition':
  expr=node.find('Expressions/Expression').text
  m=re.fullmatch(r'\[MILLISECOND\]<(\d+)',expr)
  if m:
   return ('ms',int(m.group(1)),compile_ms(node.find('Compare')[0]),compile_ms(node.find('Default')[0]))
 return compile_sec(node)
tree=compile_ms(frames.find('Condition'))
def select(node,s,ms):
 depth=0;ms_checks=0
 while node[0] in ('ms','sec'):
  depth+=1
  if node[0]=='ms':
   ms_checks+=1
   node=node[2 if ms<node[1] else 3]
  else:
   node=node[2 if s<node[1] else 3]
 return node,depth,ms_checks
visited=set();max_depth=0;max_ms=0
for total_ms in range(60000):
 s=total_ms//1000;ms=total_ms%1000
 i=total_ms//15000;k=(total_ms%15000)//125
 (name,nib,parity),depth,ms_checks=select(tree,s,ms)
 assert name==f'Frame{i}_{k}' and nib==f'ink_nib_{i}_{k}',(total_ms,name,f'Frame{i}_{k}')
 for odd,prefix in ((0,'write'),(1,'erase')):
  desired=f'ink_full_{i}' if odd and k==0 else f'ink_{prefix}_{i}_{k}'
  assert parity.get(odd)==(desired if desired in assets else None)
  visited.add((i,k,odd))
 max_depth=max(max_depth,depth);max_ms=max(max_ms,ms_checks)
assert len(visited)==960 and max_ms==3 and max_depth<=9
print(f'120,000 millisecond/phase cases; 960 frame/phase states; max {max_ms} ms checks, max {max_depth} total dispatch comparisons; exact XML resource selection.')
