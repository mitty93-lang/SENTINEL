"""Deterministic packaging of exact standalone source; validation also under python -O."""
import hashlib,re,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
files={'studio.py','test_studio.py','package.py','demo.py','example.json','revised.json','README.md','PROVENANCE.md','CITATION.cff','LICENSE-SYNTHICSOFT-ATTRIBUTION'}
def held(reason):raise SystemExit('Package held: '+reason)
manifest=root/'SHA256SUMS'
if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>4096:held('invalid manifest')
pins={};payload={}
for line in manifest.read_text(encoding='utf-8').splitlines():
 if line.count('  ')!=1:held('invalid manifest line')
 h,n=line.split('  ',1)
 if n not in files or n in pins or not re.fullmatch(r'[0-9a-f]{64}',h):held('invalid name, duplicate, or digest')
 f=root/n
 if f.is_symlink() or not f.is_file():held('regular expected source required')
 b=f.read_bytes()
 if hashlib.sha256(b).hexdigest()!=h:held('hash mismatch: '+n)
 pins[n]=h;payload[n]=b
if set(pins)!=files:held('incomplete source manifest')
payload['SHA256SUMS']=manifest.read_bytes()
# Validate the exact retained manifest bytes, preventing an inconsistent read.
expected='\n'.join(h+'  '+n for n,h in pins.items())+'\n'
if payload['SHA256SUMS']!=expected.encode('utf-8'):held('noncanonical or changed manifest')
if len(sys.argv)!=2:held('one fresh archive destination required')
with zipfile.ZipFile(sys.argv[1],'x') as z:
 for n,b in sorted(payload.items()):
  i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b,compresslevel=9)
