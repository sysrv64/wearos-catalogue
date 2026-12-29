#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publish deterministic, resource-only catalogue artifacts to a NEW local directory.

No network access, APK generation, source copying or signing is performed.
"""
from __future__ import annotations
import argparse, base64, binascii, hashlib, json, os, re, stat, struct, tempfile, zipfile, zlib
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET

SCHEMA=1
FORMAT="wearos-catalogue-raw-v1"
MAX_FACES=256
MAX_PATH=240
MAX_ENTRIES=4096
MAX_ENTRY=16*1024*1024
MAX_TOTAL=64*1024*1024
MAX_BUNDLE=32*1024*1024
MAX_PREVIEW=4*1024*1024
MAX_PROFILE=4*1024*1024
PROFILE_SOURCE="compatibility/fastwwf-profile.tsv"
PROFILE_ASSET="assets/fastwwf-profile.tsv"
MAX_INDEX=2*1024*1024
MAX_PIXELS=4*1024*1024
ID=re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
PACKAGE=re.compile(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+\Z')
SHA=re.compile(r'[a-f0-9]{64}\Z')
SAFE_PATH=re.compile(r'[A-Za-z0-9._/-]+\Z')
RES_DIR=re.compile(r'(?:raw|xml|font|drawable(?:-nodpi)?|values(?:-[A-Za-z0-9-]+)?)\Z')
RESOURCE=re.compile(r'[a-z0-9_]+\.(?:xml|txt|png|webp|jpg|jpeg|ttf|otf)\Z')
STATUS={'verified_exact','verified_degraded','unsupported','unverified'}
API={2:34,3:35,4:36,5:37}
ANDROID='{http://schemas.android.com/apk/res/android}'
REQUIRED={'AndroidManifest.xml','res/raw/watchface.xml','res/xml/watch_face_info.xml',
          'res/drawable-nodpi/preview.png','assets/licenses/GPL-3.0.txt','assets/licenses/WATCH-FACES-NOTICE.txt'}

def fail(msg):raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')
def strict_object(pairs):
 d={}
 for k,v in pairs:
  if k in d:fail('Duplicate JSON property: '+k)
  d[k]=v
 return d
def parse_json(data):
 try:return json.loads(data.decode('utf-8','strict'),object_pairs_hook=strict_object,parse_constant=lambda x:fail('Nonfinite JSON value'))
 except (UnicodeError,json.JSONDecodeError) as e:raise ValueError('Invalid JSON') from e
def text(v,label,maxlen=1024):
 if not isinstance(v,str) or not v or len(v)>maxlen or any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in v):fail('Invalid '+label)
 return v
def integer(v,label,lo,hi):
 if type(v) is not int or not lo<=v<=hi:fail('Invalid '+label)
 return v
def fields(o,required,optional=()):
 if type(o) is not dict or set(required)-o.keys() or o.keys()-set(required)-set(optional):fail('Unexpected/missing JSON properties')
 return o
def list_of(o,label,count):
 if type(o) is not list or len(o)>count:fail('Invalid '+label)
 return o
def safe_rel(rel):
 if not isinstance(rel,str) or len(rel)>MAX_PATH or not SAFE_PATH.fullmatch(rel):fail('Unsafe path '+str(rel))
 p=PurePosixPath(rel)
 if rel.startswith('/') or any(s in ('','.','..') for s in rel.split('/')) or p.as_posix()!=rel:fail('Unsafe path '+rel)
 return p
def raw_path(rel):
 p=safe_rel(rel)
 if rel=='AndroidManifest.xml':return
 if p.parts[0]=='res':
  if len(p.parts)!=3 or not RES_DIR.fullmatch(p.parts[1]) or not RESOURCE.fullmatch(p.parts[2]):fail('Unexpected resource path '+rel)
  d=p.parts[1];ext=p.suffix
  allowed={'.xml','.txt'} if d=='raw' else {'.xml'} if d=='xml' or d.startswith('values') else {'.ttf','.otf'} if d=='font' else {'.png','.webp','.jpg','.jpeg','.xml'}
  if ext not in allowed:fail('Unexpected resource type '+rel)
  return
 if rel=='assets/NOTICE.txt':return
 if len(p.parts)>=3 and p.parts[:2]==('assets','licenses') and p.suffix.lower() in ('.txt','.md','.license','.lic'):return
 fail('Unexpected raw bundle path '+rel)

def read_regular(root,rel,limit=MAX_ENTRY):
 p=safe_rel(rel);path=root
 # Explicitly reject links at every path component before opening, including
 # symlinked parents, then also use no-follow at open on platforms with it.
 for i,c in enumerate(p.parts):
  path=path/c
  mode=path.lstat().st_mode
  if stat.S_ISLNK(mode):fail('Symlink not allowed: '+str(path))
  if i<len(p.parts)-1 and not stat.S_ISDIR(mode):fail('Not a directory: '+str(path))
 if not path.resolve().is_relative_to(root):fail('Path escaped collection')
 fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_size>limit:fail('Not a bounded regular file: '+str(path))
  data=f.read(limit+1)
  if len(data)>limit or len(data)!=st.st_size:fail('File changed or exceeds limit: '+str(path))
 return data

def all_files(face):
 paths=['AndroidManifest.xml']
 for name in ('res','assets'):
  base=face/name
  if not base.exists():fail('Missing generated '+name+' directory in '+face.name)
  if base.is_symlink() or not base.is_dir():fail('Unsafe input directory '+str(base))
  for root,dirs,files in os.walk(base,followlinks=False):
   for d in dirs:
    p=Path(root)/d
    if p.is_symlink():fail('Symlink directory '+str(p))
   for f in files:
    p=Path(root)/f
    if p.is_symlink():fail('Symlink file '+str(p))
    rel=p.relative_to(face).as_posix();raw_path(rel);paths.append(rel)
 paths=sorted(paths)
 if len(paths)>MAX_ENTRIES or not REQUIRED.issubset(paths):fail('Missing required resources or too many entries in '+face.name)
 folded=set()
 for p in paths:
  k=p.lower()
  if k in folded:fail('Case-folded path collision '+p)
  folded.add(k)
 for p in paths:
  parts=p.split('/')
  for i in range(1,len(parts)):
   if '/'.join(parts[:i]).lower() in folded:fail('File/directory collision '+p)
 return paths

def xml(data,label):
 try:s=data.decode('utf-8','strict')
 except UnicodeError as e:raise ValueError('Non-UTF8 '+label) from e
 if '<!DOCTYPE' in s.upper() or '<!ENTITY' in s.upper():fail('DTD/entity forbidden in '+label)
 try:return ET.fromstring(s)
 except ET.ParseError as e:raise ValueError('Invalid XML '+label) from e
def manifest(data):
 m=xml(data,'manifest')
 if m.tag!='manifest' or set(c.tag for c in m)-{'uses-sdk','uses-feature','application'}:fail('Not a resource-only watch manifest')
 package=text(m.get('package'),'package',200)
 if not PACKAGE.fullmatch(package):fail('Invalid package')
 try:
  vc=int(m.get(ANDROID+'versionCode',''));version_name=text(m.get(ANDROID+'versionName'),'version name',80)
  sdk=m.findall('uses-sdk');apps=m.findall('application');features=m.findall('uses-feature')
  if len(sdk)!=1 or len(apps)!=1 or len(features)!=1:fail('Unexpected manifest structure')
  minimum=int(sdk[0].get(ANDROID+'minSdkVersion',''));target=int(sdk[0].get(ANDROID+'targetSdkVersion',''))
  app=apps[0]
  if app.get(ANDROID+'hasCode')!='false' or app.get(ANDROID+'allowBackup')!='false' or app.get(ANDROID+'name') is not None or set(c.tag for c in app)-{'property','meta-data'}:fail('Executable application manifest')
  if features[0].get(ANDROID+'name')!='android.hardware.type.watch' or features[0].get(ANDROID+'required')!='true':fail('Missing required watch feature')
  props=app.findall('property');md=app.findall('meta-data')
  if len(props)!=1 or props[0].get(ANDROID+'name')!='com.google.wear.watchface.format.version':fail('Missing WFF property')
  if len(md)!=1 or md[0].get(ANDROID+'name')!='com.google.android.wearable.standalone' or md[0].get(ANDROID+'value')!='true':fail('Missing standalone property')
  def attrs_only(element,android,plain=()):
   if set(element.attrib)-{ANDROID+x for x in android}-set(plain):fail('Unexpected manifest attribute')
  attrs_only(m,('versionCode','versionName'),('package',));attrs_only(sdk[0],('minSdkVersion','targetSdkVersion'));attrs_only(features[0],('name','required'))
  attrs_only(app,('hasCode','label','icon','allowBackup'));attrs_only(props[0],('name','value'));attrs_only(md[0],('name','value'))
  wff=int(props[0].get(ANDROID+'value',''))
 except (ValueError,TypeError) as e:raise ValueError('Invalid manifest metadata') from e
 integer(vc,'version code',1,2147483647);integer(minimum,'min SDK',1,100);integer(target,'target SDK',minimum,100);integer(wff,'declared WFF',1,99)
 return dict(package_id=package,version_code=vc,version_name=version_name,declared_wff=wff,min_sdk=minimum,target_sdk=target)

def png_dimensions(data):
 if len(data)>MAX_PREVIEW or len(data)<33 or data[:8]!=b'\x89PNG\r\n\x1a\n' or data[8:16]!=b'\x00\x00\x00\rIHDR':fail('Not a bounded PNG picker')
 at=8;chunks=0;saw_idat=False;ended=False
 w,h=struct.unpack('>II',data[16:24])
 if not 1<=w<=2048 or not 1<=h<=2048 or w*h>MAX_PIXELS:fail('Preview dimensions exceed limits')
 while at<len(data):
  chunks+=1
  if len(data)-at<12 or chunks>4096:fail('PNG chunk limit/truncation')
  n=struct.unpack_from('>I',data,at)[0];typ=data[at+4:at+8]
  if n>len(data)-at-12 or not re.fullmatch(rb'[A-Za-z]{4}',typ):fail('PNG chunk bounds/type')
  if zlib.crc32(data[at+4:at+8+n])&0xffffffff!=struct.unpack_from('>I',data,at+8+n)[0]:fail('PNG chunk CRC mismatch')
  if typ==b'IHDR':
   if chunks!=1 or n!=13:fail('PNG IHDR mismatch')
   bit,color,compression,filtering,interlace=data[at+16:at+21]
   if bit not in {0:{1,2,4,8,16},2:{8,16},3:{1,2,4,8},4:{8,16},6:{8,16}}.get(color,set()) or compression!=0 or filtering!=0 or interlace not in (0,1):fail('PNG encoding')
  elif typ==b'IDAT':saw_idat=True
  elif typ==b'IEND':
   if n or not saw_idat or at+12!=len(data):fail('PNG end')
   ended=True
  elif typ in (b'acTL',b'fcTL',b'fdAT',b'zTXt',b'iTXt',b'iCCP') or (typ[0]<91 and typ!=b'PLTE'):fail('Unsupported PNG chunk')
  at+=12+n
 if not ended:fail('Missing PNG end')
 return w,h

def validate_profile(data,source_digest):
 if not 1<=len(data)<=MAX_PROFILE:fail('Compatibility profile size limit')
 try:
  content=data.decode('utf-8','strict')
  lines=[x for x in content.split('\n') if x]
  if '\x00' in content or '\r' in content or not 2<=len(lines)<=10001:fail('Invalid FastWWF profile framing')
  head=lines[0].split('\t')
  if len(head)!=4 or head[:2]!=['FASTWWF_PROFILE','1'] or head[2]!=source_digest:fail('Invalid or stale FastWWF profile header')
  name=base64.b64decode(head[3],validate=True).decode('utf-8','strict')
  text(name,'FastWWF profile name',256)
  seen_r=set();seen_e=set();structural=False
  for line in lines[1:]:
   f=line.split('\t')
   if f[0]=='R':
    if len(f)!=4 or not re.fullmatch(r'[A-Za-z0-9_.-]{1,120}',f[1]) or not SHA.fullmatch(f[2]) or f[1] in seen_r:fail('Malformed or duplicate profile R rule')
    seen_r.add(f[1]);payload=base64.b64decode(f[3],validate=True).decode('utf-8','strict')
    if not 1<=len(payload)<=262144 or '\x00' in payload:fail('Profile expression limit')
   elif f[0]=='E':
    if len(f)!=3 or not SHA.fullmatch(f[1]) or f[1] in seen_e:fail('Malformed or duplicate profile E rule')
    seen_e.add(f[1]);payload=base64.b64decode(f[2],validate=True).decode('utf-8','strict')
    if not 1<=len(payload)<=262144 or '\x00' in payload:fail('Profile expression limit')
   elif f[0]=='X':
    if len(f)!=3 or not SHA.fullmatch(f[1]) or structural:fail('Malformed structural profile')
    payload=base64.b64decode(f[2],validate=True)
    if sha(payload)!=f[1] or xml(payload,'profile intermediate XML').tag!='WatchFace':fail('Structural profile XML hash/root mismatch')
    structural=True
   else:fail('Unknown profile operation')
  if structural and (seen_r or seen_e):fail('Mixed structural and expression profile')
 except (UnicodeError,binascii.Error) as e:raise ValueError('Invalid FastWWF profile encoding') from e
def compatibility(path):
 if path is None:return {}
 d=fields(parse_json(read_regular(path.absolute().parent.resolve(),path.name,MAX_INDEX)),{'schema','faces'})
 if d['schema']!=1:fail('Unsupported compatibility schema')
 out={}
 for rec in list_of(d['faces'],'compatibility faces',MAX_FACES):
  fields(rec,{'id','source_sha256','versions'})
  id=text(rec['id'],'compatibility face ID',80)
  if not ID.fullmatch(id) or id in out or not SHA.fullmatch(rec['source_sha256']):fail('Invalid compatibility identity')
  versions=[];seen=set()
  for v in list_of(rec['versions'],'compatibility versions',16):
   fields(v,{'wff_version','api_level','status','reason'},{'diagnostics','output_sha256'})
   n=integer(v['wff_version'],'WFF version',2,5)
   if v['api_level']!=API[n] or n in seen or v['status'] not in STATUS:fail('Invalid compatibility record')
   seen.add(n);text(v['reason'],'reason',2048)
   # Only evidence-bearing status records can claim verification.
   digest=v.get('output_sha256')
   if digest is not None and (not isinstance(digest,str) or not SHA.fullmatch(digest)):fail('Invalid output digest')
   if v['status'].startswith('verified_') and digest is None:fail('Verified compatibility lacks output SHA')
   # Diagnostics are optional tool output; catalogue records intentionally
   # retain only bounded human reason and the cryptographic result reference.
   record={k:v[k] for k in ('wff_version','api_level','status','reason')}
   if digest is not None:record['output_sha256']=digest
   versions.append(record)
  out[id]=(rec['source_sha256'],sorted(versions,key=lambda x:x['wff_version']))
 return out

def zip_bundle(dst,files):
 total=sum(map(len,files.values()))
 if total>MAX_TOTAL:fail('Raw bundle inflated size limit')
 with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
  for name in sorted(files):
   info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
   info.create_system=3;info.create_version=20;info.extract_version=20
   info.external_attr=(stat.S_IFREG|0o644)<<16;info.internal_attr=0
   info.compress_type=zipfile.ZIP_DEFLATED
   z.writestr(info,files[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 if dst.stat().st_size>MAX_BUNDLE:fail('Compressed bundle size limit')
 return total

def publish(source:Path,out:Path,report:Path|None=None):
 source=source.resolve()
 if not source.is_dir():fail('Missing generated collection')
 if out.exists() or out.is_symlink():fail('Output must not already exist')
 parent=out.absolute().parent
 if not parent.is_dir() or parent.is_symlink():fail('Output parent must exist and be a directory')
 comp=compatibility(report)
 catalog=parse_json(read_regular(source,'catalog.json',MAX_INDEX))
 records=list_of(catalog.get('faces'),'catalog faces',MAX_FACES)
 if not records:fail('Empty catalogue')
 seen=set();packages=set();entries=[]
 with tempfile.TemporaryDirectory(prefix='.catalogue-',dir=parent) as tmp_name:
  stage=Path(tmp_name)/'publish';(stage/'bundles').mkdir(parents=True);(stage/'previews').mkdir()
  for f in sorted(records,key=lambda x:x['id']):
   id=text(f.get('id'),'face id',80);name=text(f.get('name'),'face name',128)
   if not ID.fullmatch(id) or id in seen:fail('Duplicate or invalid face ID '+id)
   seen.add(id)
   metadata=safe_rel(f.get('metadata'))
   if len(metadata.parts)!=2 or metadata.name!='face.json':fail('Unexpected metadata path')
   face=source/metadata.parts[0]
   if face.is_symlink() or not face.is_dir():fail('Unsafe face directory '+str(face))
   meta=parse_json(read_regular(source,metadata.as_posix(),MAX_INDEX))
   if meta.get('id')!=id or meta.get('name')!=name or meta.get('kind')!='watchface':fail('Catalogue metadata mismatch '+id)
   paths=all_files(face);files={};total=0
   for p in paths:
    data=read_regular(face,p)
    total+=len(data)
    if total>MAX_TOTAL:fail('Raw bundle inflated size limit')
    files[p]=data
    if p.endswith('.xml'):xml(data,p)
   manifest_meta=manifest(files['AndroidManifest.xml'])
   if meta.get('package_id')!=manifest_meta['package_id'] or manifest_meta['package_id'] in packages:fail('Package identity mismatch/duplicate '+id)
   packages.add(manifest_meta['package_id'])
   picker=xml(files['res/xml/watch_face_info.xml'],'watchface_info').find('Preview')
   if picker is None or picker.get('value')!='@drawable/preview':fail('Unexpected picker preview resource '+id)
   artwork=files['res/drawable-nodpi/preview.png'];w,h=png_dimensions(artwork)
   source_digest=sha(files['res/raw/watchface.xml'])
   profile=face/PROFILE_SOURCE
   if profile.exists() or profile.is_symlink() or (face/'compatibility').is_symlink():
    pdata=read_regular(face,PROFILE_SOURCE,MAX_PROFILE);validate_profile(pdata,source_digest)
    if len(files)>=MAX_ENTRIES:fail('Profile exceeds ZIP entry limit')
    # The reserved path is never accepted in ordinary source assets.
    files[PROFILE_ASSET]=pdata
   if id in comp:
    expected,versions=comp.pop(id)
    if expected!=source_digest:fail('Stale compatibility report for '+id)
   else:versions=[]
   bundle_rel='bundles/'+id+'.zip';preview_rel='previews/'+id+'.png'
   bundle=stage/bundle_rel;uncompressed=zip_bundle(bundle,files)
   (stage/preview_rel).write_bytes(artwork)
   entries.append(dict(id=id,name=name,**manifest_meta,manifest_sha256=sha(files['AndroidManifest.xml']),watchface_sha256=source_digest,
    compatibility=versions,bundle=dict(path=bundle_rel,sha256=sha(bundle.read_bytes()),bytes=bundle.stat().st_size,entries=len(files),uncompressed_bytes=uncompressed),
    preview=dict(path=preview_rel,sha256=sha(artwork),bytes=len(artwork),width=w,height=h,mime='image/png')))
  if comp:fail('Compatibility report contains unknown faces: '+', '.join(sorted(comp)))
  index=canonical(dict(schema=SCHEMA,format=FORMAT,faces=entries))
  if len(index)>MAX_INDEX:fail('Index too large')
  (stage/'index.json').write_bytes(index)
  # This digest is a convenience for trusted distribution, not a signature.
  (stage/'index.sha256').write_text(sha(index)+'  index.json\n',encoding='ascii')
  # Publish all-or-nothing to the requested new local directory.
  if out.exists() or out.is_symlink():fail('Output appeared during generation')
  stage.rename(out.absolute())
 print(f'Published {len(entries)} raw faces; index SHA256 {sha(index)}')
 return sha(index)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('collection',type=Path);p.add_argument('output',type=Path)
 p.add_argument('--compatibility',type=Path,help='Source-bound FastWWF validation JSON; omitted means unverified')
 a=p.parse_args()
 try:publish(a.collection,a.output,a.compatibility)
 except (OSError,ValueError,KeyError,TypeError) as e:p.exit(2,f'Catalogue: {e}\n')
if __name__=='__main__':main()
