# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import sys
root=Path(__file__).resolve().parent
files={k:(root/k).read_bytes() for k in ("AUTHORS","CITATION.cff","LICENSE","NOTICE","README.md","SBOM.spdx.json","TEST-RESULTS.txt","build_zip.py","grantclose.py","release.json","test_workflow.py")}
files["SHA256SUMS"]="".join(f"{sha256(v).hexdigest()}  {k}\n" for k,v in sorted(files.items())).encode()
(root/"SHA256SUMS").write_bytes(files["SHA256SUMS"])
with ZipFile(sys.argv[1],"x") as z:
 for k,v in sorted(files.items()):
  i=ZipInfo(k,(1980,1,1,0,0,0)); i.create_system=3; i.external_attr=0o100644<<16; z.writestr(i,v,ZIP_STORED)
