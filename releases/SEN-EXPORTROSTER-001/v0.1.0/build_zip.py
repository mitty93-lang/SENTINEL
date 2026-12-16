from pathlib import Path
import hashlib, zipfile, sys
p=Path(__file__).resolve().parent
names='AUTHORS CITATION.cff LICENSE NOTICE README.md SBOM.spdx.json TEST-RESULTS.txt build_zip.py roster.py receipt_import.py verify.py verify_import.py pins.txt'.split()
data={n:(p/n).read_bytes() for n in names}
data['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(data.items())).encode()
(p/'SHA256SUMS').write_bytes(data['SHA256SUMS'])
with zipfile.ZipFile(sys.argv[1],'w') as z:
 for n,v in sorted(data.items()):
  x=zipfile.ZipInfo(n,(1980,1,1,0,0,0));x.external_attr=0o100644<<16;z.writestr(x,v)
