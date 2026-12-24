"""Deterministic reviewed source-only archive."""
import hashlib,re,sys,zipfile
from pathlib import Path
APPROVED=('CITATION.cff', 'LICENSE-SYNTHICSOFT-ATTRIBUTION', 'PROVENANCE.md', 'README.md', 'SENTINEL-SEN-AUDIT-001-v0.1.0.zip', 'demo.py', 'desk.py', 'draft.json', 'legacy/AUTHORS', 'legacy/CITATION.cff', 'legacy/LICENSE', 'legacy/NOTICE', 'legacy/PROVENANCE.md', 'legacy/README.md', 'legacy/SHA256SUMS', 'legacy/TEST-RESULTS.txt', 'legacy/observations.json', 'legacy/package.py', 'legacy/release-metadata.json', 'legacy/rules.json', 'legacy/sbom.cdx.json', 'legacy/schema.jsonld', 'legacy/test_tool.py', 'legacy/tool.py', 'package.py', 'policy.json', 'revised.json', 'test_desk.py')
root=Path(__file__).resolve().parent
manifest=(root/"SHA256SUMS").read_bytes(); files={"SHA256SUMS":manifest}
for line in manifest.decode("ascii").splitlines():
    digest,name=line.split("  ",1)
    if name not in APPROVED or name in files or not re.fullmatch(r"[0-9a-f]{64}",digest):raise ValueError("invalid manifest")
    path=root/name
    if any(p.is_symlink() for p in (path,*path.parents) if p!=root and p.is_relative_to(root)) or not path.is_file():raise ValueError("missing regular source")
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest:raise ValueError("source digest mismatch")
    files[name]=b
if set(files)-{"SHA256SUMS"}!=set(APPROVED):raise ValueError("incomplete source manifest")
with zipfile.ZipFile(sys.argv[1],"x") as z:
    for n,b in sorted(files.items()):
        i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
