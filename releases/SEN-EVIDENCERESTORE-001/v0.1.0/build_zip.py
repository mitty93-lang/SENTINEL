from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZipInfo
import sys
root=Path(__file__).resolve().parent
names="AUTHORS CITATION.cff LICENSE NOTICE PROVENANCE.txt README.md SBOM.spdx.json TEST-RESULTS.txt after.json before.json build_zip.py coverage.mjs missing.json pilot-after.json pilot-before.json pilot-hold.json pilot-policy.json policy.json real-source.json release.json verify.py".split()
m={p:(root/p).read_bytes() for p in names}
m["SHA256SUMS"]="".join(f"{sha256(v).hexdigest()}  {k}\n" for k,v in sorted(m.items())).encode()
with ZipFile(sys.argv[1],"x") as z:
 for k,v in sorted(m.items()):z.writestr(ZipInfo(k),v)
