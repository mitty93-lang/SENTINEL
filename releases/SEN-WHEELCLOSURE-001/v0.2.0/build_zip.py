import hashlib,sys,pathlib,zipfile
root=pathlib.Path(__file__).resolve().parent
names="AUTHORS CITATION.cff LICENSE NOTICE README.md SBOM.spdx.json TEST-RESULTS.txt build_zip.py extra-source.json inspect_wheels.py policy.json release.json verify.py verify_extra.py".split()
m={n:(root/n).read_bytes() for n in names}
m["SHA256SUMS"]="".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k,v in sorted(m.items())).encode()
with zipfile.ZipFile(sys.argv[1],"x") as z:
 for k,v in sorted(m.items()):z.writestr(zipfile.ZipInfo(k),v)
