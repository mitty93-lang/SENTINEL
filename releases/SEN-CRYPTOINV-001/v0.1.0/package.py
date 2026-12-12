# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import hashlib,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo
from tool import CREDIT

if __name__ == "__main__":
    print(CREDIT,file=sys.stderr)
    root=Path(__file__).resolve().parent
    out=root.parent/"SENTINEL-SEN-CRYPTOINV-001-v0.1.0.zip"
    names=["SHA256SUMS"]
    for line in (root/"SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest,name=line.split("  ",1)
        if Path(name).name!=name or hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("package input mismatch: "+name)
        names.append(name)
    with ZipFile(out,"w") as z:
        for name in sorted(names):
            info=ZipInfo(name,(2026,12,12,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,(root/name).read_bytes())
    print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)
