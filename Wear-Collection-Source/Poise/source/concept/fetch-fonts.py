"""Recreate the bundled Google Fonts and OFL notices. Trust only known bytes."""
from pathlib import Path
import json,hashlib,subprocess,sys,tempfile
base=Path(__file__).resolve().parent
out=base/'fonts'
out.mkdir(exist_ok=True)
for name,(url,digest) in json.loads((base/'fonts.json').read_text()).items():
    target=out/name
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==digest and '--force' not in sys.argv:
        continue
    with tempfile.TemporaryDirectory(dir=out) as stage:
        temp=Path(stage)/name
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','45',url,'-o',str(temp)],check=True)
        if hashlib.sha256(temp.read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Unexpected upstream change for {name}. Review before updating fonts.json.')
        temp.replace(target)
    print('Verified', name)
