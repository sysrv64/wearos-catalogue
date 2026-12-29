"""Build, audit and sign resource-only Wear OS test APKs on Linux or macOS."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from normalize_wff import safe_parse, verify_tree
FACES = ('Daylight', 'Sling', 'Folio', 'Orbit')


def require(test, message):
    if not test:
        raise SystemExit(message)


def audit(folder):
    path = folder / 'res/raw/watchface.xml'
    face = safe_parse(path.read_bytes())
    verify_tree(face)
    info = ET.parse(folder / 'res/xml/watch_face_info.xml').getroot()
    require(info.find('Editable').get('value') == 'true', 'Editing disabled')
    require(face.tag == 'WatchFace' and face.find('Scene') is not None, 'Invalid root')
    require(len(face.findall('.//Variant[@mode="AMBIENT"]')) >= 2, 'Missing AOD')
    strings = {e.get('name') for e in ET.parse(folder / 'res/values/strings.xml').getroot()}
    configs = face.find('UserConfigurations')
    for obj in configs.iter():
        if obj.get('displayName'):
            require(obj.get('displayName') in strings, 'Missing label for ' + str(obj.attrib))
    for item in configs:
        require(item.get('defaultValue') in {v.get('id') for v in item}, 'Missing default')
    for font in face.iter('Font'):
        require(font.get('family') == 'SYNC_TO_DEVICE' or (folder / 'res/font' / (font.get('family') + '.ttf')).is_file(), 'Missing font')
    xml = path.read_text()
    refs = [e.get('name') for e in face.iter('Reference')]
    require(len(refs) == len(set(refs)), 'Repeated reference')
    require(set(re.findall(r'\[REFERENCE\.(\w+)\]', xml)) <= set(refs), 'Missing reference')
    require(set(re.findall(r'\[CONFIGURATION\.(\w+)', xml)) <=
            {x.get('id') for x in configs}, 'Missing configuration')
    return path


def build(name, args):
    folder = ROOT / name
    src = audit(folder)
    target = args.out / (name + '.apk')
    require(not target.exists(), f'Output already exists at {target}. Use --out with a new directory.')
    log = []

    def run(*cmd):
        p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        if p.returncode:
            raise SystemExit(p.stdout or f'{cmd[0]} failed with status {p.returncode}')
        if p.stdout:
            log.append(p.stdout.strip())
        return p.stdout

    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        flat, raw, aligned, apk = [work / n for n in ('res.zip', 'raw.apk', 'aligned.apk', name+'.apk')]
        tools = args.tools
        if args.validator:
            run('java', '-jar', args.validator, '4', src)
        run(tools/'aapt2', 'compile', '--no-crunch', '--dir', folder/'res', '-o', flat)
        run(tools/'aapt2', 'link', '-I', args.android, '-A', folder/'assets',
            '--manifest', folder/'AndroidManifest.xml', '-o', raw, flat)
        run(tools/'zipalign', '-f', '4', raw, aligned)
        run(tools/'apksigner', 'sign', '--ks', args.key, '--ks-key-alias', 'androiddebugkey',
            '--ks-pass', 'pass:android', '--key-pass', 'pass:android', '--out', apk, aligned)
        run(tools/'apksigner', 'verify', '--verbose', '--print-certs', apk)
        run(tools/'zipalign', '-c', '4', apk)
        log.append('ZIP alignment verified at 4 bytes.')
        badging = run(tools/'aapt2', 'dump', 'badging', apk)
        require('studio.sysrv.quartet.'+name.lower() in badging, 'Package ID mismatch')
        require('android.hardware.type.watch' in badging, 'Watch feature missing')
        require('uses-permission:' not in badging, 'Unexpected permission')
        with ZipFile(apk) as package:
            require(package.testzip() is None, 'Bad APK CRC')
            require(not any(p.endswith('.dex') for p in package.namelist()), 'Unexpected DEX')
            for rel in ['res/raw/watchface.xml', 'assets/NOTICE.txt']:
                require(package.read(rel) == (folder/rel).read_bytes(), rel + ' changed')
            for res in [*folder.glob('res/font/*.ttf'), *folder.glob('res/drawable-nodpi/*.png'), *folder.glob('res/drawable-nodpi/*.webp')]:
                require(any(n.endswith('/'+res.name) for n in package.namelist()), 'Missing '+res.name)
        log.append('XML and notice match. Font and image resources present. No DEX.')
        if args.memory:
            mem = ('java', '-jar', args.memory, '--watch-face', apk, '--schema-version', '4',
                   '--ambient-limit-mb', '10', '--active-limit-mb', '100',
                   '--apply-v1-offload-limitations', '--estimate-optimization')
            require('PASS' in run(*mem), 'Memory check did not pass')
            run(*mem, '--report')
        data = apk.read_bytes()
        args.out.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
        log.append(hashlib.sha256(data).hexdigest() + '  ' + target.name)
        result = '\n'.join(log).replace(str(work)+'/', '').replace(str(ROOT)+'/', '')+'\n'
        target.with_suffix('.txt').write_text(result)
        print('Built', target, len(data), 'bytes')


if __name__ == '__main__':
    sdk = Path(os.environ.get('ANDROID_HOME', os.environ.get('ANDROID_SDK_ROOT', '~/Android/Sdk'))).expanduser()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='*', help='Default is all four faces')
    parser.add_argument('--tools', type=Path, default=sdk/'build-tools/36.0.0')
    parser.add_argument('--android', type=Path, default=sdk/'platforms/android-36/android.jar')
    parser.add_argument('--key', type=Path, default=Path.home()/'.android/debug.keystore')
    parser.add_argument('--out', type=Path, default=ROOT/'build')
    parser.add_argument('--validator', type=Path, help='Official WFF validator JAR')
    parser.add_argument('--memory', type=Path, help='Memory footprint JAR')
    args = parser.parse_args()
    require(args.key.is_file(), 'Debug keystore missing. See README.md.')
    require((args.tools/'aapt2').is_file() and args.android.is_file(), 'Check Android SDK paths.')
    require(set(args.names) <= set(FACES), 'Select Daylight, Sling, Folio or Orbit')
    for name in args.names or FACES:
        build(name, args)
