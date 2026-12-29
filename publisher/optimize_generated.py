#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the sibling Apache-2.0 Tuck tool before linking. Independent byte/pixel proof.
No source mutation or network; build-only output, never replace the authoring tree."""
import argparse, hashlib, io, json, struct, subprocess, tempfile, zlib
from pathlib import Path
from publish_catalogue import safe_rel, read_regular, all_files, parse_json
from PIL import Image

def sha(data): return hashlib.sha256(data).hexdigest()
def require(condition, message):
    if not condition: raise ValueError(message)
def deflate_size(data):
    c=zlib.compressobj(9,zlib.DEFLATED,-15)
    return len(c.compress(data)+c.flush())
def png_metadata(data):
    require(data.startswith(b'\x89PNG\r\n\x1a\n'),'Invalid PNG')
    at=8;result=[]
    while at<len(data):
        require(at+12<=len(data),'Truncated PNG')
        size,kind=struct.unpack_from('>I4s',data,at)
        end=at+12+size
        require(end<=len(data),'PNG chunk exceeds input')
        payload=data[at+8:end-4]
        require(zlib.crc32(kind+payload)&0xffffffff==int.from_bytes(data[end-4:end],'big'),'PNG CRC mismatch')
        if kind not in (b'IHDR',b'IDAT',b'IEND',b'PLTE',b'tRNS'):result.append((kind,payload))
        at=end
        if kind==b'IEND':
            require(end==len(data),'Trailing PNG bytes')
            return result
    raise ValueError('Missing IEND')
def lossless_webp(data):
    # Accept only static, lossless VP8L; do not allow VP8, extended metadata or animation.
    if len(data)<26 or data[:4]!=b'RIFF' or int.from_bytes(data[4:8],'little')!=len(data)-8 or data[8:16]!=b'WEBPVP8L':return False
    n=int.from_bytes(data[16:20],'little')
    return n>=5 and 20+n+(n&1)==len(data) and data[20]==0x2f and (not n&1 or data[-1]==0)

def verify(source, optimized):
    report=parse_json(read_regular(optimized,'optimizer-report.json',16<<20))
    require(report['schema']==1,'Unknown Tuck report schema')
    records={}
    for row in report['items']:
        p=safe_rel(row['path']).as_posix();q=safe_rel(row['output']).as_posix()
        require(p not in records,'Duplicate optimizer path')
        records[p]=row
    for row in records.values():require(type(row['before']) is int and type(row['after']) is int and 0<row['after']<=row['before'],'Invalid receipt byte count')
    before=sum(row['before'] for row in records.values());after=sum(row['after'] for row in records.values())
    require(report.get('resources')==len(records) and report.get('changed')==sum(r['method']!='original' for r in records.values()) and report.get('webp')==sum(r['method']=='webp-lossless-exact' for r in records.values()) and report.get('input_bytes')==before and report.get('output_bytes')==after and report.get('saved_bytes')==before-after,'Optimizer report counters differ')
    catalog=parse_json(read_regular(source,'catalog.json'))
    require(read_regular(source,'catalog.json')==read_regular(optimized,'catalog.json'),'Catalogue metadata changed')
    used=set();proof=[]
    for face in catalog['faces']:
        directory=safe_rel(face['metadata']).parent
        src=source/directory;dst=optimized/directory
        before=all_files(src);after=set(all_files(dst))
        expected=set()
        for rel in before:
            key=(directory/rel).as_posix()
            a=read_regular(src,rel)
            row=records.get(key)
            if not row:
                require(read_regular(dst,rel)==a,'Unexpected changed resource '+key)
                expected.add(rel);continue
            used.add(key)
            require(rel.startswith('res/drawable') and rel.endswith('.png') and not Path(rel).name.startswith(('preview','editor_')),'Ineligible optimizer resource '+key)
            target=safe_rel(row['output'])
            require(target.parent==(directory/rel).parent and target.stem==(directory/rel).stem and target.suffix in ('.png','.webp'),'Changed Android resource identity '+key)
            target_rel=target.relative_to(directory).as_posix()
            require(target_rel not in expected,'Output collision '+key)
            expected.add(target_rel)
            b=read_regular(dst,target_rel)
            require(row['input_sha256']==sha(a) and row['output_sha256']==sha(b) and row['before']==len(a) and row['after']==len(b),'Stale optimizer receipt '+key)
            if row['method']=='original':
                require(a==b and target_rel==rel,'Invalid original decision '+key)
                continue
            require(len(b)<len(a) and deflate_size(b)+(2 if target.suffix=='.webp' else 0)<deflate_size(a),'No raw and ZIP byte improvement '+key)
            require(row['method'] in ('webp-lossless-exact',) if target.suffix=='.webp' else row['method']!='webp-lossless-exact','Mismatched encoding '+key)
            if target.suffix=='.webp':
                require(not png_metadata(a) and lossless_webp(b),'Metadata or non-lossless WebP '+key)
            else:require(png_metadata(a)==png_metadata(b),'PNG ancillary metadata changed '+key)
            with Image.open(io.BytesIO(a)) as ai, Image.open(io.BytesIO(b)) as bi:
                require(ai.size==bi.size and ai.width*ai.height<=4194304 and getattr(ai,'n_frames',1)==getattr(bi,'n_frames',1)==1,'Image bounds '+key)
                require(ai.format=='PNG' and bi.format==('WEBP' if target.suffix=='.webp' else 'PNG'),'Unexpected image codec '+key)
                raw=ai.convert('RGBA').tobytes()
                require(raw==bi.convert('RGBA').tobytes() and sha(raw)==row['rgba_sha256'],'RGBA mismatch '+key)
            proof.append((face['id'],rel,target_rel,row['input_sha256'],row['output_sha256'],str(len(a)),str(len(b)),row['rgba_sha256']))
        require(expected==after and len(expected)==len(before),'Optimized resource tree differs from receipt '+str(directory))
        # Profiles and picker bytes remain exactly tied to authored source. Update
        # generated manifest *only* in the staged build copy; original proof remains.
        manifest=src/'generated-assets.json'
        if manifest.is_file():
            data=parse_json(read_regular(src,'generated-assets.json',4<<20))
            for asset in data['files']:
                row=records.get((directory/asset['path']).as_posix())
                if row and row['method']!='original':
                    require('rgba_sha256' in asset and asset['rgba_sha256']==row['rgba_sha256'],'Generated source proof cannot justify optimized pixels')
                    asset['path']=safe_rel(row['output']).relative_to(directory).as_posix()
                    if 'sha256' in asset:asset['sha256']=row['output_sha256']
            (dst/'generated-assets.json').write_text(json.dumps(data,indent=2)+'\n')
        for name in ('face.json','compatibility/fastwwf-profile.tsv'):
            if (src/name).exists():require(read_regular(src,name,4<<20)==read_regular(dst,name,4<<20),'Nonimage metadata changed '+name)
    require(used==set(records),'Optimizer receipt contains out-of-catalogue resources')
    # A signed handoff for the package verifier contains only independently
    # confirmed changed resources, with stable face identity and original/output hashes.
    with (optimized/'tuck-proof.tsv').open('x',encoding='utf-8',newline='\n') as f:
        f.write('TUCK1\n')
        for row in sorted(proof):f.write('\t'.join(row)+'\n')
    # Metadata edits are confined to build manifests, refresh the staged inventory.
    sums=optimized/'SHA256SUMS'
    sums.write_text(''.join(f'{sha(p.read_bytes())}  ./{p.relative_to(optimized).as_posix()}\n' for p in sorted(optimized.rglob('*')) if p.is_file() and p!=sums))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--classpath',required=True,help='Explicit trusted Tuck JVM classpath')
    p.add_argument('--codec',choices=('png','webp'),default='png')
    p.add_argument('--webp-dir',type=Path);p.add_argument('--jobs',type=int,default=3)
    a=p.parse_args()
    source=a.source.resolve();output=a.output.absolute()
    require(source.is_dir() and not output.exists() and not output.is_symlink() and not output.is_relative_to(source),'Use new isolated build directory')
    require((a.codec=='webp')==(a.webp_dir is not None),'WebP requires explicit trusted codec directory; PNG otherwise')
    with tempfile.TemporaryDirectory(prefix='.optimized-',dir=output.parent) as tmp:
        stage=Path(tmp)/'copy'
        command=['java','-Xmx2g','-Djava.awt.headless=true','-cp',a.classpath,'studio.sysrv.wearopt.MainKt','--source',str(source),'--out',str(stage),'--jobs',str(a.jobs),'--codec',a.codec]
        if a.webp_dir:command+=['--webp-dir',str(a.webp_dir.resolve())]
        subprocess.run(command,check=True,timeout=1800)
        report=verify(source,stage)
        subprocess.run(['python3',str(stage/'tools/check-catalog.py'),'--require-generated'],check=True,timeout=120)
        require(not output.exists(),'Output appeared')
        stage.rename(output)
    print('Verified optimized resource tree:',report['saved_bytes'],'bytes saved')
if __name__=='__main__':main()
