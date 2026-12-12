#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Project creator: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Create a deterministic ZIP for the SENTINEL corpus-audit release."""
from pathlib import Path
import hashlib
import sys
import zipfile

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"

def build(output: Path) -> str:
    root = Path(__file__).resolve().parent
    files = sorted(p for p in root.iterdir() if p.is_file())
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source in files:
            info = zipfile.ZipInfo(source.name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return hashlib.sha256(output.read_bytes()).hexdigest()

if __name__ == "__main__":
    print(CREDIT, file=sys.stderr)
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "SENTINEL-SEN-INTAKE-001-v0.1.0.zip"
    print(build(destination))
