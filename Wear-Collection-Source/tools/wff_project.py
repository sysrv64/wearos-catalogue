"""Scaffold a resource-only WFF 4 project and check or package its resources."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
import re, subprocess, tempfile, zipfile
from xml.sax.saxutils import escape

def check(value, msg):
    if not value:
        raise SystemExit(msg)

def run(*args):
    subprocess.run(list(map(str, args)), check=True)

def scaffold(p, args):
    check(re.fullmatch(r'[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+', args.package), 'Choose a lowercase reverse-domain Android package')
    p.mkdir(parents=True, exist_ok=True)
    check(not any(p.iterdir()), 'Use an empty directory')
    for d in ['raw','xml','drawable-nodpi','values']:
        (p/'res'/d).mkdir(parents=True)
    (p/'AndroidManifest.xml').write_text(f'''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{args.package}" android:versionCode="1" android:versionName="1.0">
    <uses-sdk android:minSdkVersion="36" android:targetSdkVersion="36"/>
    <uses-feature android:name="android.hardware.type.watch" android:required="true"/>
    <application android:hasCode="false" android:label="@string/app_name" android:allowBackup="false">
        <property android:name="com.google.wear.watchface.format.version" android:value="4"/>
        <meta-data android:name="com.google.android.wearable.standalone" android:value="true"/>
    </application>
</manifest>
''')
    (p/'res/xml/watch_face_info.xml').write_text('''<WatchFaceInfo>
    <Preview value="@drawable/preview"/>
    <Category value="CATEGORY_EMPTY"/>
    <AvailableInRetail value="false"/>
    <MultipleInstancesAllowed value="true"/>
    <Editable value="true"/>
</WatchFaceInfo>
''')
    (p/'res/values/strings.xml').write_text(f'<resources>\n    <string name="app_name">{escape(args.title)}</string>\n</resources>\n')
    print('Add res/raw/watchface.xml and res/drawable-nodpi/preview.png under',p)

def audit(p):
    face=p/'res/raw/watchface.xml'
    root=ET.parse(face).getroot()
    check(root.tag=='WatchFace' and root.find('Scene') is not None, 'Missing WatchFace/Scene')
    check(root.get('width')==root.get('height') and int(root.get('width'))>0,'Expected square coordinates')
    info=ET.parse(p/'res/xml/watch_face_info.xml').getroot()
    draw={file.stem for file in (p/'res').glob('drawable*/*') if file.is_file()}
    needed={info.find('Preview').get('value').split('/')[-1]}
    for e in root.iter():
        v=e.get('resource','')
        if re.fullmatch('[a-z][a-z0-9_]*',v):
            needed.add(v)
        if e.tag=='Condition':
            refs={x.get('name') for x in e.findall('./Expressions/Expression')}
            check(all(c.get('expression') in refs for c in e.findall('Compare')),'Unknown condition branch')
    check(not needed-draw,'Missing drawables '+str(sorted(needed-draw)))
    check(any(e.get('mode')=='AMBIENT' for e in root.iter('Variant')), 'Define an ambient variant for this workflow')
    print(len(needed),'static drawable references resolved. This check does not replace WFF validation.')
    return face

def native_build_spec(project):
    """Return declared WFF version and canonical output basename.

    The native source can intentionally declare an earlier WFF version
    (Raster declares version 2). Do not validate a different version.
    """
    project = Path(project)
    if not re.fullmatch(r"[A-Za-z0-9-]+", project.name):
        raise ValueError("Invalid face directory name")
    manifest = ET.parse(project / "AndroidManifest.xml").getroot()
    android = "{http://schemas.android.com/apk/res/android}"
    app = manifest.find("application")
    sdk = manifest.find("uses-sdk")
    if app is None or sdk is None:
        raise ValueError("Missing native manifest declarations")
    props = [p for p in app.findall("property")
             if p.get(android + "name") == "com.google.wear.watchface.format.version"]
    if len(props) != 1:
        raise ValueError("Expected one WFF version declaration")
    version = int(props[0].get(android + "value", ""))
    minimum = int(sdk.get(android + "minSdkVersion", ""))
    target = int(sdk.get(android + "targetSdkVersion", ""))
    if version not in (2, 3, 4, 5) or minimum != version + 32 or target < minimum:
        raise ValueError("Invalid WFF version or SDK declarations")
    return version, project.name + ".apk"


def build(p,args):
    version, _ = native_build_spec(p)
    face=audit(p)
    bt=args.tools.resolve()
    out=args.out.resolve()
    check(not out.exists(),f'Output exists: {out}')
    check(args.key.name.endswith('.keystore') and args.key.is_file(),'Supply an existing Android debug keystore')
    if args.validator:
        run('java','-jar',args.validator,str(version),face)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        run(bt/'aapt2','compile','--dir',p/'res','-o',d/'compiled.zip','--no-crunch')
        assets = ['-A',p/'assets'] if (p/'assets').is_dir() else []
        run(bt/'aapt2','link','-o',d/'raw.apk','-I',args.android,*assets,'--manifest',p/'AndroidManifest.xml',d/'compiled.zip')
        run(bt/'zipalign','-f','4',d/'raw.apk',d/'aligned.apk')
        apk=d/'test.apk'
        run(bt/'apksigner','sign','--ks',args.key,'--ks-key-alias','androiddebugkey','--ks-pass','pass:android','--key-pass','pass:android','--out',apk,d/'aligned.apk')
        run(bt/'apksigner','verify','--verbose',apk)
        run(bt/'zipalign','-c','4',apk)
        with zipfile.ZipFile(apk) as z:
            check(not any(n.endswith('.dex') for n in z.namelist()), 'Unexpected code')
            check(z.read('res/raw/watchface.xml')==face.read_bytes(),'Packed WFF differs from source')
        if args.memory:
            run('java','-jar',args.memory,'--watch-face',apk,'--schema-version',str(version),'--ambient-limit-mb','10','--active-limit-mb','100','--apply-v1-offload-limitations','--estimate-optimization')
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:
            f.write(apk.read_bytes())
        print('Test APK',out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    for cmd in ('init','audit','build'):
        sp=sub.add_parser(cmd)
        sp.add_argument('project',type=Path)
        if cmd=='init':
            sp.add_argument('--package',required=True)
            sp.add_argument('--title',required=True)
        if cmd=='build':
            for name in ['tools','android','key','out','validator','memory']:
                sp.add_argument('--'+name,type=Path,required=name not in ('validator','memory'))
    args=parser.parse_args()
    if args.action=='init': scaffold(args.project,args)
    elif args.action=='audit': audit(args.project)
    else: build(args.project,args)
