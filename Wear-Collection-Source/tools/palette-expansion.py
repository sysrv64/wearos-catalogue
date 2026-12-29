#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Expand authored WFF colorways without duplicating decoded artwork.

Palette branches retain their existing IDs, source images, animation,
position and visibility. New coherent colorways rotate chromatic channels
in a bounded native HSB filter or literal color. Independent native
ColorConfiguration roles are available only for actual monochrome/text
renderables and never claim to recolor a full-color texture arbitrarily.
"""
import colorsys
import copy
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

HEX = re.compile(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?')
COLORS = {'color', 'tintColor', 'backgroundColor', 'colors'}
OWNERS = {'PartDraw', 'PartImage', 'PartText', 'Group', 'PartAnimatedImage'}
COLOR_CALL = r'colorRgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)'

def rotate(hexvalue, amount):
    """Rotate hue only, preserving exact opacity, black and neutral values."""
    if not HEX.fullmatch(hexvalue):
        return hexvalue
    prefix = hexvalue[:3] if len(hexvalue) == 9 else '#'
    rgb = hexvalue[-6:]
    h, s, v = colorsys.rgb_to_hsv(*(int(rgb[i:i+2], 16)/255 for i in range(0, 6, 2)))
    if s < 0.04:
        return hexvalue
    result = colorsys.hsv_to_rgb((h+amount/360) % 1, s, v)
    return prefix + ''.join(f'{round(c*255):02X}' for c in result)

def rgb_expression(color):
    return 'colorRgb(' + ','.join(str(int(color[i:i+2], 16)) for i in (1,3,5)) + ')'

def own_choice(text, key, option):
    return re.search(r'\[CONFIGURATION\.'+re.escape(key)+r'\]\)?\s*==\s*"'+re.escape(option)+r'"', text or '') is not None

def replace_choice(text, key, old, new):
    pattern = r'(\[CONFIGURATION\.'+re.escape(key)+r'\]\)?\s*==\s*)"'+re.escape(old)+r'"'
    return re.sub(pattern, lambda m: m.group(1)+'"'+new+'"', text or '')

def native_values(node, roles):
    """Bind only exact opaque color attributes, not RGB guessed from images."""
    n=0
    for el in node.iter():
        for attr in ('color','tintColor'):
            if el.get(attr,'').upper() in roles:
                el.set(attr, role_value(roles[el.get(attr).upper()]))
                n+=1
    return n

def role_value(index):
    return '[CONFIGURATION.accent_palette.'+str(index)+']'

def recolor(node, hue, image_filter):
    # All geometry, providers and reference logic stay byte-equivalent except
    # explicit color attributes and optional HsbFilter on source artwork.
    for el in node.iter():
        for attr in COLORS:
            if attr in el.attrib:
                value=el.get(attr)
                el.set(attr,' '.join(rotate(c,hue) for c in value.split()) if attr=='colors'
                       else rotate(value,hue))
        if el.tag=='Transform' and el.get('target') in COLORS:
            value=el.get('value','')
            def shift(m):
                old='#' + ''.join(f'{int(x):02X}' for x in m.groups())
                return rgb_expression(rotate(old,hue))
            el.set('value', re.sub(COLOR_CALL,shift,value))
        if image_filter and el.tag=='PartImage':
            # Images with an explicit tint already get coherent literal colors;
            # providers and monochrome data images must retain their semantics.
            if el.get('tintColor') is not None:
                continue
            image=el.find('Image')
            if image is None or image.get('resource','').startswith('['):
                continue
            if any(ch.tag=='Transform' and ch.get('target')=='tintColor' for ch in el):
                continue
            filters=el.find('ImageFilters')
            if filters is None:
                filters=ET.SubElement(el,'ImageFilters')
            prior=filters.find('HsbFilter')
            if prior is None:
                ET.SubElement(filters,'HsbFilter',hueRotate=str(hue%360),saturate='1',brightness='1')
            else:
                prior.set('hueRotate',str((float(prior.get('hueRotate','0'))+hue)%360).removesuffix('.0'))

def append_config(cfg, setting, options, strings):
    for option,label,_hue in options:
        name=f'palette_extra_{setting["id"]}_{option}'
        if any(child.get('name')==name for child in strings):
            raise ValueError('Repeated label '+name)
        ET.SubElement(strings,'string',name=name).text=label
        ET.SubElement(cfg,'ListOption',id=option,displayName=name)
        setting['options'].append({'id':option,'label':label})

def add_native(cfgs, meta, strings, role_colors, presets):
    # An explicit independently editable control. Never piggyback on a
    # selected image as if it were an arbitrary RGB palette.
    cfg=ET.SubElement(cfgs,'ColorConfiguration',id='accent_palette',displayName='accent_palette_label',defaultValue='original')
    ET.SubElement(strings,'string',name='accent_palette_label').text='Custom accents'
    setting={'id':'accent_palette','label':'Custom accents','type':'ColorConfiguration','default':'original','options':[]}
    entries=[('original','As designed',role_colors)]
    entries += [(name,label,colors) for name,label,colors in presets]
    for name,label,colors in entries:
        key='accent_palette_'+name
        ET.SubElement(strings,'string',name=key).text=label
        colors=' '.join(colors)
        ET.SubElement(cfg,'ColorOption',id=name,displayName=key,colors=colors)
        setting['options'].append({'id':name,'label':label,'colors':colors})
    meta['editor']['settings'].append(setting)

def color_variants(roles, presets):
    # Use deliberately chosen role colors rather than arbitrary flat tints.
    return [(k,label,[rotate(c,hue) for c in roles]) for k,label,hue in presets]

def expand_conditions(root,key,default,options,roles,filter_art):
    """Clone only selected default palette branches, leaving every original branch untouched."""
    count=0; role_hits=0
    # Snapshot; cloned descendants already contain all necessary original
    # predicates and are rewritten once, rather than recursively exploding.
    parents={ch:p for p in root.iter() for ch in p}
    top=[]
    for condition in root.iter('Condition'):
        expr=condition.find('Expressions')
        if expr is None: continue
        originals={n.get('name'):n for n in expr if own_choice(n.text,key,default)}
        if not originals:continue
        # An inner palette branch can be part of an outer palette branch.
        # The outer clone rebinds its local predicates to the new option.
        ancestor=parents.get(condition)
        nested=False
        while ancestor is not None:
            if ancestor.tag=='Compare':
                parent=parents.get(ancestor)
                e=parent.find('Expressions') if parent is not None else None
                if e is not None and any(x.get('name')==ancestor.get('expression') and own_choice(x.text,key,default) for x in e):
                    nested=True;break
            ancestor=parents.get(ancestor)
        if nested:continue
        top.append((condition,expr,originals))
    for condition,expr,originals in top:
        branches=[b for b in condition.findall('Compare') if b.get('expression') in originals]
        for branch in branches:
            nm=branch.get('expression')
            for option,label,hue in options:
                name=nm+'_x_'+option
                ET.SubElement(expr,'Expression',name=name).text=replace_choice(originals[nm].text,key,default,option)
                new=copy.deepcopy(branch);new.set('expression',name)
                for e in new.iter():
                    if e.tag=='Expression' and e.text:
                        e.text=replace_choice(e.text,key,default,option)
                    for attr,value in list(e.attrib.items()):
                        if '[CONFIGURATION.'+key+']' in value:
                            e.set(attr,replace_choice(value,key,default,option))
                    # Original group names are useful for historical proofs.
                    # New branches are unambiguously distinct in selector traces.
                    if e.tag=='Group' and e.get('name'):
                        e.set('name', e.get('name')+'_'+option)
                if option=='custom_accents':
                    role_hits+=native_values(new,roles)
                else:
                    recolor(new,hue,filter_art)
                i=list(condition).index(condition.find('Default')) if condition.find('Default') is not None else len(condition)
                condition.insert(i,new);count+=1
    # Nonbranch boolean expressions (e.g. dark/light shadow choices) use
    # the same predicate class for new options as their default base.
    new_ids=[x[0] for x in options]
    for n in root.iter('Expression'):
        t=n.text or ''
        if not own_choice(t,key,default):continue
        # In a cloned default branch its parent Compare now selects the
        # new option; old default equality can appear in multi-mode logic.
        if any(own_choice(t,key,x) for x in new_ids):continue
        p=parents.get(n)
        outer=parents.get(p)
        if outer is not None and outer.tag=='Condition' and any(
           c.get('expression')==(n.get('name','')+'_x_'+new_ids[0]) for c in outer.findall('Compare')
        ):
            continue
        if n.get('name') and '_x_' not in n.get('name') and re.search(r'&&|\|\||!',t):
            # Only non-palette-only compound conditions lacking clones need
            # broadening. A cloned default branch already has an explicit
            # new alternative and must remain exclusive.
            clones=[e for e in p if e.get('name','').startswith(n.get('name')+'_x_')] if p is not None else []
            if clones:continue
            # Group only the equality itself so negation retains meaning.
            pattern=r'(\[CONFIGURATION\.'+re.escape(key)+r'\]\)?\s*==\s*"'+re.escape(default)+r'")'
            n.text=re.sub(pattern,lambda m:'('+m.group(1)+' || '+' || '.join(f'[CONFIGURATION.{key}] == "{v}"' for v in new_ids)+')',t)
    return count,role_hits

def expand_transforms(root,key,default,options,roles):
    """Expand finite original tint expressions, then provide native role leaves."""
    pattern=re.compile(r'\[CONFIGURATION\.'+re.escape(key)+r'\]\)?\s*==\s*"[^"]+"\s*\?\s*'+COLOR_CALL+r'\s*:\s*\[CONFIGURATION\.'+re.escape(key)+r'\]\)?\s*==\s*"[^"]+"\s*\?\s*'+COLOR_CALL+r'\s*:\s*'+COLOR_CALL)
    parents={child:p for p in root.iter() for child in p}
    native_owners={}
    total=0
    for n in root.iter('Transform'):
        if n.get('target') not in COLORS:continue
        v=n.get('value','')
        def sub(m):
            nonlocal total
            nums=m.groups()[-3:]
            base='#'+''.join(f'{int(c):02X}' for c in nums)
            result=m.group(0)
            for option,label,hue in options:
                if option=='custom_accents':
                    continue
                result=f'[CONFIGURATION.{key}] == "{option}" ? {rgb_expression(rotate(base,hue))} : '+result
            total+=1
            return result
        new=pattern.sub(sub,v)
        if new==v:continue
        n.set('value',new)
        # Only a complete original palette transform is overridden. Never
        # replace heart/seconds-dependent progress expression logic.
        match=pattern.fullmatch(v.strip().strip('()')) or pattern.fullmatch(v.strip()[1:-1] if v.strip().startswith('(') else v.strip())
        # first strategy: remove a single wrapping pair but no function ')'
        if not match:
            match=pattern.fullmatch(v.strip())
        if not match or not roles:
            continue
        base='#'+''.join(f'{int(c):02X}' for c in match.groups()[-3:])
        if base not in roles:continue
        owner=parents[n]
        while owner.tag not in OWNERS:
            owner=parents.get(owner)
            if owner is None:break
        if owner is None or owner.tag=='Group':
            continue
        native_owners.setdefault(owner,[]).append((n,base))
    role_hits=0
    for owner,transforms in native_owners.items():
        p=parents[owner]
        # A PartImage/Draw/Text is self-contained. Preserve masks and named
        # references by never cloning a node with addressable references.
        if owner.get('renderMode','SOURCE')!='SOURCE' or any(x.tag=='Reference' or x.get('id') for x in owner.iter()):
            continue
        node=copy.deepcopy(owner); originals=list(owner.iter()); copied=list(node.iter())
        cp={x:y for x,y in zip(originals,copied)}
        for src,base in transforms:
            target=src.get('target');dest=cp[parents[src]]
            dest.set(target,role_value(roles[base]));dest.remove(cp[src]);role_hits+=1
        # Other finite list colors in the custom clone naturally resolve to
        # the original palette. No separate fabricated gradient.
        c=ET.Element('Condition');expr=ET.SubElement(c,'Expressions');ET.SubElement(expr,'Expression',name='native').text=f'[CONFIGURATION.{key}] == "custom_accents"'
        b=ET.SubElement(c,'Compare',expression='native');b.append(node)
        fallback=ET.SubElement(c,'Default');fallback.append(owner)
        index=list(p).index(owner);p.remove(owner);p.insert(index,c)
    return total,role_hits

def run(face, policy):
    xmlpath=face/'res/raw/watchface.xml';stringspath=face/'res/values/strings.xml';metapath=face/'face.json'
    xml=ET.parse(xmlpath);root=xml.getroot();cfgs=root.find('UserConfigurations');labels=ET.parse(stringspath);strings=labels.getroot()
    if any(x.get('id')=='accent_palette' for x in cfgs) or any(any(o.get('id')=='palette_extra_1' for o in x) for x in cfgs):
        raise RuntimeError(f'{face.name}: palette upgrade already applied')
    meta=json.loads(metapath.read_text())
    roles={v:i for i,v in enumerate(policy.get('roles',[]))}
    total=hits=0
    for settings in policy['settings']:
        key=settings['id']
        cfg=next(x for x in cfgs if x.get('id')==key)
        m=next(x for x in meta['editor']['settings'] if x['id']==key)
        options=[tuple(x) for x in settings['options']]
        use_roles=roles if settings.get('custom_mode') else {}
        if use_roles: options += [('custom_accents','Custom accents',0)]
        append_config(cfg,m,options,strings)
        if settings['mode']=='inline_native':
            count=hit=0
            default=cfg.get('defaultValue')
            for condition in root.iter('Condition'):
                expr=condition.find('Expressions')
                if expr is None:continue
                matches={e.get('name'):e for e in expr if own_choice(e.text,key,default)}
                for branch in condition.findall('Compare'):
                    e=matches.get(branch.get('expression'))
                    if e is None:continue
                    e.text=f'({e.text}) || ([CONFIGURATION.{key}] == "custom_accents")'
                    hit+=native_values(branch,use_roles)
                    count+=1
        elif settings['mode']=='transforms':
            count,hit=expand_transforms(root,key,cfg.get('defaultValue'),options,use_roles)
        else:
            count,hit=expand_conditions(root,key,cfg.get('defaultValue'),options,use_roles,settings.get('filter_art',False))
        total+=count;hits+=hit
    if policy.get('independent') and roles:
        hits+=native_values(root,roles)
    if roles:
        expected=set(range(len(roles)))
        used={int(m.group(1)) for n in root.iter() for value in n.attrib.values() for m in re.finditer(r'\[CONFIGURATION\.accent_palette\.(\d+)\]',value)}
        if used!=expected:
            raise RuntimeError(f'{face.name}: missing native roles {expected-used}')
        presets=policy['native_presets']
        add_native(cfgs,meta,strings,list(roles),presets)
    # Keep old metadata plus explicit distinction between authored artwork
    # palettes and native tint roles, rather than relabeling artwork as RGB.
    meta['palette_upgrade']={'authored_palette_options':total,'native_role_bindings':hits,
        'native_control':'accent_palette' if roles else None,
        'native_roles':policy.get('role_labels',[]),
        'custom_mode':any(s.get('custom_mode') for s in policy['settings']),
        'artwork_mode':'Authored native HSB/color variants; no added raster copies or inferred RGB editing.'}
    for p,t in ((xmlpath,xml),(stringspath,labels)):
        ET.indent(t,space='  ');t.write(p,encoding='utf-8',xml_declaration=True)
    metapath.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
    print(face.name,'palette work:',total,'expanded branch/transform bindings,',hits,'native role bindings')

if __name__=='__main__':
    import sys
    face=Path(sys.argv[1]).resolve()
    run(face,json.loads((face/'source/palette-expansion.json').read_text()))
