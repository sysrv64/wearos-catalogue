#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack generated, verified source data and AAPT2 tables, never executable code."""
import argparse, base64, hashlib, json, subprocess, tempfile, zipfile, shutil, re
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
from styles import style_metadata, description_metadata
from color_bindings import color_result_leaves
from publish_catalogue import canonical, all_files, read_regular, sha, safe_rel, SHA, ID, PROFILE_SOURCE, PROFILE_ASSET

# Metadata describes actual editable WFF configuration values, never colors
# guessed from a raster image or from unrelated literal Stroke/Fill/Font colors.
_NAME=re.compile(r'[A-Za-z0-9_.-]{1,80}\Z')
_TYPE=re.compile(r'[A-Z_]{1,40}\Z')
_COLOR_ATTRS={'color','tintColor','backgroundColor','colors'}
_LIST_PALETTE_IDS={'palette','phosphor','field_color','paper','pigment','theme','color'}
_CONFIG_TOKEN=re.compile(r'\[CONFIGURATION\.[A-Za-z0-9_.-]+\]\Z')

def _label(value):
    assert len(value)<=256 and not any(ord(c)<32 or 127<=ord(c)<=159 for c in value)
    return base64.urlsafe_b64encode(value.encode('utf-8')).decode('ascii').rstrip('=')

def _rgb(text):
    colors=text.split()
    if not 1<=len(colors)<=5: return None
    result=[]
    for color in colors:
        if re.fullmatch(r'#[0-9A-Fa-f]{6}',color):result.append(color.upper())
        elif re.fullmatch(r'#[fF]{2}[0-9A-Fa-f]{6}',color):result.append(('#'+color[3:]).upper())
        else:return None
    return result

def customization_metadata(id,src):
    xml=(src/'res/raw/watchface.xml').read_text(encoding='utf-8')
    tree=ET.fromstring(xml)
    assert tree.tag=='WatchFace'
    kind=tree.find(".//Metadata[@key='CLOCK_TYPE']").get('value')
    user=tree.find('UserConfigurations')
    bindings=Counter()
    references=set()
    for node in tree.iter():
        if node.tag=='Configuration' and node.get('id') and node.get('optionId'):
            references.add((node.get('id'),node.get('optionId')))
        for attr,value in node.attrib.items():
            if attr in _COLOR_ATTRS or (node.tag in ('Transform','Variant') and attr=='value' and node.get('target') in _COLOR_ATTRS):
                tokens=value.split()
                if tokens and all(_CONFIG_TOKEN.fullmatch(v) for v in tokens):bindings.update(tokens)
                elif attr=='value' and node.tag in ('Transform','Variant'):bindings.update(color_result_leaves(value))
    palettes=[]; groups=[]; names=set()

    def option_meta(parent,tag):
        values=parent.findall(tag)
        ids=[v.get('id','') for v in values]
        if not 1<=len(values)<=100 or len(ids)!=len(set(ids)) or not all(_NAME.fullmatch(v) for v in ids):
            return None
        if parent.get('defaultValue') not in ids: return None
        return values

    def preset_fields(config,option,allow_removal=True):
        name=option.get('displayName',option.get('id'))
        names.add(name.removeprefix('@string/'))
        removable=allow_removal and (config.tag!='ListConfiguration' or option.get('id')!='custom_accents') and option.get('id')!=config.get('defaultValue') and not len(option) and (config.get('id'),option.get('id')) not in references
        return '~'.join([option.get('id'),_label(name),'1' if removable else '0'])

    if user is not None:
        for cfg in user.findall('ColorConfiguration'):
            cid=cfg.get('id','')
            opts=option_meta(cfg,'ColorOption')
            if not _NAME.fullmatch(cid) or opts is None or any(re.fullmatch(r'awa_[1-4]',o.get('id')) for o in opts):continue
            colors=[_rgb(o.get('colors','')) for o in opts]
            if any(v is None for v in colors) or len(set(len(v) for v in colors))!=1:continue
            n=len(colors[0]); counts=Counter(); roles=set();invalid=False
            for match in re.finditer(r'\[CONFIGURATION\.'+re.escape(cid)+r'(?:\.([0-9]+))?\]',xml):
                counts[match.group(0)]+=1
                role=match.group(1)
                if role is None and n!=1:invalid=True;break
                roles.add(int(role) if role is not None else 0)
            if invalid or roles!=set(range(n)) or any(bindings[v]!=cnt for v,cnt in counts.items()):continue
            descriptors=[preset_fields(cfg,opt)+'~'+','.join(c) for opt,c in zip(opts,colors)]
            palettes.append((n,':'.join([cid,cfg.get('defaultValue'),';'.join(descriptors)])))
        for cfg in user.findall('ListConfiguration'):
            cid=cfg.get('id','')
            opts=option_meta(cfg,'ListOption')
            if not _NAME.fullmatch(cid) or opts is None or '[CONFIGURATION.'+cid+']' not in xml:continue
            group=cfg.get('displayName',cid); names.add(group.removeprefix('@string/'))
            groups.append(':'.join([cid,_label(group),cfg.get('defaultValue'),';'.join(preset_fields(cfg,opt,cid in _LIST_PALETTE_IDS) for opt in opts)]))
    count,palette=palettes[0] if len(palettes)==1 else (0,'')

    slotrows=[]; slotids=[]
    for slot in tree.findall('.//Scene//ComplicationSlot'):
        if 'supportedTypes' not in slot.attrib:continue
        slotid=int(slot.get('slotId'));assert slotid>=0 and slotid not in slotids
        declared=set(slot.get('supportedTypes').split())
        rendered={x.get('type') for x in slot.findall('Complication')}
        types=(declared & rendered) | ({'EMPTY'} if 'EMPTY' in declared else set())
        assert types and all(_TYPE.fullmatch(v) for v in types)
        policy=slot.find('DefaultProviderPolicy')
        provider=policy.get('defaultSystemProvider','') if policy is not None else ''
        assert not provider or _TYPE.fullmatch(provider)
        slotids.append(slotid)
        name=slot.get('displayName','')
        # A dedicated live-data slot is a fixed semantic contract, not a way
        # for arbitrary catalogue metadata to nominate executable providers.
        live_component = {
            'live_journey': 'studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.JourneyDataSource',
            'live_deadline': 'studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.DeadlineDataSource',
            'live_calendar_window': 'studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.CalendarWindowDataSource',
            'live_waymark_route': 'studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.WaymarkRouteDataSource',
        }.get(name.removeprefix('@string/'))
        if live_component is not None:
            assert types == {'RANGED_VALUE','EMPTY'} and policy is not None
            assert policy.get('primaryProvider') == live_component
            assert policy.get('primaryProviderType') == 'RANGED_VALUE'
            assert policy.get('defaultSystemProvider') == policy.get('defaultSystemProviderType') == 'EMPTY'
        if name:names.add(name.removeprefix('@string/'))
        slotrows.append(':'.join([str(slotid),'+'.join(sorted(types)),provider,_label(name)]))
    labels=[]
    strings=ET.parse(src/'res/values/strings.xml').getroot()
    for node in strings.findall('string'):
        key=node.get('name','')
        if key in names and _NAME.fullmatch(key):
            value=''.join(node.itertext()).strip()[:120]
            labels.append(key+'~'+_label(value))
    # Authored role labels are covered by the signed face metadata. Never infer
    # editable color roles from arbitrary pixels. Include labels only when the
    # actual configuration was accepted and the count matches its roles.
    metadata=json.loads((src/'face.json').read_text()) if (src/'face.json').is_file() else {}
    role_labels=metadata.get('palette_upgrade',{}).get('native_roles',[])
    if not role_labels:role_labels=metadata.get('color_role_names',[])
    if count and isinstance(role_labels,list) and len(role_labels)==count:
        for index,value in enumerate(role_labels):
            if isinstance(value,str) and 0<len(value.strip())<=80:
                labels.append(f'awa_role_{index}~'+_label(value.strip()))
    # Preserve the first five WHC1 fields for 1.1 readers. They see no
    # synthetic base palette; native colors remain fully backwards-compatible.
    return '|'.join([id,kind,str(count),','.join(map(str,slotids)),'',palette,';'.join(slotrows),'/'.join(groups),';'.join(labels)])

def verify_link_inputs(src, published, face, res_copy=None):
    """Refuse a stale/mixed raw bundle before AAPT2 can link a different resource table."""
    src=src.resolve();published=published.resolve()
    bundle=read_regular(published,face['bundle']['path'],32<<20)
    if sha(bundle)!=face['bundle']['sha256']:raise ValueError("Stale published bundle digest "+face['id'])
    import io
    with zipfile.ZipFile(io.BytesIO(bundle)) as raw:
        paths=all_files(src);expected=set(paths)
        if (src/PROFILE_SOURCE).is_file():expected.add(PROFILE_ASSET)
        if len(raw.namelist())!=len(expected) or set(raw.namelist())!=expected:raise ValueError("Raw/link inventory differs "+face['id'])
        for name in expected:
            original=PROFILE_SOURCE if name==PROFILE_ASSET else name
            data=read_regular(src,original)
            if raw.getinfo(name).file_size!=len(data):raise ValueError("Raw/link size differs: "+face['id']+"/"+name)
            if raw.read(name)!=data:raise ValueError("Raw/link bytes differ: "+face['id']+"/"+name)
            if res_copy is not None and name.startswith("res/") and (res_copy/name[4:]).read_bytes()!=data:raise ValueError("Staged AAPT2 resource differs: "+face['id']+"/"+name)
    preview=read_regular(src,'res/drawable-nodpi/preview.png')
    if preview!=read_regular(published,face['preview']['path']) or sha(preview)!=face['preview']['sha256']:raise ValueError("Stale preview "+face['id'])

def verified_tuck_proof(generated, faces, index):
    generated=generated.resolve()
    proof=generated/'tuck-proof.tsv'
    report=generated/'optimizer-report.json'
    if not proof.exists():
        if report.exists():raise ValueError("Optimizer output has no independently checked proof")
        return None
    data=read_regular(generated,'tuck-proof.tsv',4<<20)
    lines=data.decode('utf-8','strict').splitlines()
    if not data.endswith(b'\n') or not lines or lines[0]!='TUCK1':raise ValueError("Malformed Tuck proof")
    seen=set();outputs=set();last=None;known={f['id'] for f in index['faces']}
    for line in lines[1:]:
        parts=line.split('\t')
        if len(parts)!=8:raise ValueError("Invalid Tuck proof fields")
        id,src,dst,insha,outsha,ib,ob,rgba=parts
        if id not in known or not ID.fullmatch(id) or not all(SHA.fullmatch(h) for h in (insha,outsha,rgba)):raise ValueError("Invalid Tuck proof identity/digest")
        a,b=safe_rel(src),safe_rel(dst)
        if not src.startswith('res/drawable') or a.suffix!='.png' or a.name.startswith(('preview','editor_')) or a.parent!=b.parent or a.stem!=b.stem or b.suffix not in ('.png','.webp') or a.name.endswith('.9.png') or (b.suffix=='.webp' and len(b.parts)==3 and b.parts[1]!='drawable-nodpi'):raise ValueError("Invalid Tuck resource mapping")
        if not ib.isascii() or not ob.isascii() or not ib.isdecimal() or not ob.isdecimal() or not 0<int(ob)<int(ib)<=32<<20:raise ValueError("Invalid Tuck resource size")
        key=(id,src);other=(id,dst)
        if key in seen or other in outputs or (last is not None and key<=last):raise ValueError("Unsorted or duplicate Tuck proof")
        seen.add(key);outputs.add(other);last=key
        output=read_regular(faces[id].resolve(),dst)
        if len(output)!=int(ob) or sha(output)!=outsha:raise ValueError("Stale Tuck proof output "+id+"/"+dst)
        if a!=b and (faces[id]/src).exists():raise ValueError("Both original and replacement path present")
    return data

def main():
    parser=argparse.ArgumentParser()
    for key in ('generated','published','aapt2','android','key','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('revision',type=int)
    args=parser.parse_args()
    assert args.revision>0
    index=json.loads((args.published/'index.json').read_bytes())
    catalogue=json.loads((args.generated/'catalog.json').read_text())
    faces={f['id']:args.generated/Path(f['metadata']).parent for f in catalogue['faces']}
    style_data=style_metadata(catalogue,{f['id'] for f in index['faces']})
    descriptions=description_metadata({
        ident: json.loads((path/'face.json').read_text(encoding='utf-8'))['summary']
        for ident,path in faces.items()
    })
    for face in index['faces']:verify_link_inputs(faces[face['id']],args.published,face)
    tuck_proof=verified_tuck_proof(args.generated,faces,index)
    files={}
    def add(path,data):
        assert path not in files
        files[path]=hashlib.sha256(data).hexdigest()
        z.writestr(path,data,compress_type=zipfile.ZIP_STORED if path.endswith(('.png','.zip')) else zipfile.ZIP_DEFLATED)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.out,'w') as z:
        t=Path(tmp)
        for path in sorted(args.published.rglob('*')):
            if path.is_file(): add(path.relative_to(args.published).as_posix(),path.read_bytes())
        meta=[]
        for face in index['faces']:
            id=face['id']
            src=faces[id]
            package='studio.sysrv.wearhyst.watchfacepush.'+id.replace('-','_')
            res=t/id/'res'
            shutil.copytree(src/'res',res)
            verify_link_inputs(src,args.published,face,res)
            # Reserve a raw text resource for the original notices. Push disallows assets/.
            (res/'raw/awa_licenses.txt').write_text('Wearhyst',encoding='utf-8')
            meta.append(customization_metadata(id,src))
            strings=ET.parse(res/'values/strings.xml')
            ET.SubElement(strings.getroot(),'string',name='awa_base').text='Original'
            ET.SubElement(strings.getroot(),'string',name='awa_tone').text='Wearhyst'
            for n in range(1,5):
                ET.SubElement(strings.getroot(),'string',name=f'awa_{n}').text=f'Custom {n}'
            strings.write(res/'values/strings.xml',encoding='utf-8')
            for locale,prefix in [('ru','Своя палитра'),('zh','自定义')]:
                file=res/('values-'+locale)/'strings.xml'
                file.parent.mkdir(parents=True,exist_ok=True)
                local=ET.parse(file) if file.exists() else ET.ElementTree(ET.Element('resources'))
                for n in range(1,5):
                    ET.SubElement(local.getroot(),'string',name=f'awa_{n}').text=f'{prefix} {n}'
                local.write(file,encoding='utf-8')
            subprocess.run([args.aapt2,'compile','--no-crunch','--dir',res,'-o',t/'flat.zip'],check=True)
            for v,route in [(4,'link'),(5,'link')]+[(n,'adb') for n in (2,3,4,5)]:
                xml=(src/'AndroidManifest.xml').read_text()
                for field,value in [('package',package if route=='link' else package.replace('.watchfacepush.', '.local.')),('android:minSdkVersion',v+32),('android:targetSdkVersion',v+32)]:
                    xml=re.sub(field+r'="[^"]+"',f'{field}="{value}"',xml)
                # Apply the version only to the exact WFF property, including native WFF2/3 sources.
                xml, count = re.subn(r'(<property\s+android:name="com\.google\.wear\.watchface\.format\.version"\s+android:value=")[1-5](")', lambda m: m.group(1)+str(v)+m.group(2), xml)
                if count != 1:
                    raise ValueError(f'{id}: missing or ambiguous WFF manifest property')
                (t/'AndroidManifest.xml').write_text(xml)
                subprocess.run([args.aapt2,'link','-I',args.android,'--manifest',t/'AndroidManifest.xml','-o',t/'linked.zip',t/'flat.zip'],check=True)
                with zipfile.ZipFile(t/'linked.zip') as linked:
                    for path in linked.namelist():
                        if path in ('AndroidManifest.xml','resources.arsc') or path.startswith('res/xml/'):
                            add(f'{route}/{id}/{v}/{path}',linked.read(path))
        if tuck_proof is not None:add('tuck-proof.tsv',tuck_proof)
        add('faces.tsv',('\n'.join(meta)+'\n').encode())
        add('styles.tsv',style_data)
        add('descriptions.tsv',descriptions)
        manifest=('WHC1 '+str(args.revision)+'\n'+''.join(h+' '+p+'\n' for p,h in sorted(files.items()))).encode()
        passin=['-passin','env:WEARHYST_CATALOGUE_PASSWORD'] if os.environ.get('WEARHYST_CATALOGUE_PASSWORD') else ['-passin','pass:']
        signature=subprocess.run(['openssl','dgst','-sha256','-sign',args.key,*passin],input=manifest,stdout=subprocess.PIPE,check=True).stdout
        z.writestr('WHC1',manifest)
        z.writestr('signature.der',signature)
if __name__=='__main__':main()
