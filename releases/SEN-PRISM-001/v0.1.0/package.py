# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Project creator: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Rebuild the fixed-timestamp SENTINEL release ZIP."""
from pathlib import Path
import sys, hashlib, zipfile

def build(out):
    here = Path(__file__).resolve().parent
    files = sorted(p for p in here.iterdir() if p.is_file() and p.suffix != ".zip")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            i = zipfile.ZipInfo(p.name, (2026,12,12,0,0,0))
            i.create_system = 3
            i.external_attr = 0o100644 << 16
            i.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(i, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return hashlib.sha256(Path(out).read_bytes()).hexdigest()

if __name__ == "__main__":
    print("SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    print(build(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent / "SENTINEL-SEN-PRISM-001-v0.1.0.zip"))
