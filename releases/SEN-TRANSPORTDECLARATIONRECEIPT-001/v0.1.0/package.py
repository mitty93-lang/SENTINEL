# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Build a deterministic TransportDeclarationReceipt ZIP from the release manifest."""
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

def build(root, output):
    sums = root / "SHA256SUMS"
    names = {}
    for line in sums.read_text().splitlines():
        want, name = line.split("  ", 1)
        if Path(name).name != name or name in names or name in ("", ".", "..", "SHA256SUMS"):
            raise ValueError("Invalid member path.")
        p = root / name
        if p.is_symlink() or not p.is_file():
            raise ValueError("Invalid file.")
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != want:
            raise ValueError("Checksum mismatch: " + name)
        names[name] = raw
    names["SHA256SUMS"] = sums.read_bytes()
    with ZipFile(output, "x") as z:
        for name, raw in sorted(names.items()):
            i = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            i.create_system = 3
            i.external_attr = 0o100644 << 16
            z.writestr(i, raw)
    return hashlib.sha256(output.read_bytes()).hexdigest()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python package.py PATH_TO_NEW_ZIP")
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    print(build(Path(__file__).resolve().parent, Path(sys.argv[1])))
