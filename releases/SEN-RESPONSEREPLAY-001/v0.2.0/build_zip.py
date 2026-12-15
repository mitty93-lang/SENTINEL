import hashlib,sys,pathlib,zipfile
root=pathlib.Path(__file__).resolve().parent
names="AUTHORS CITATION.cff LICENSE NOTICE README.md SBOM.spdx.json TEST-RESULTS.txt build_zip.py contract.json release.json review.py sample.json verify.py verify_problem.py".split()
m={n:(root/n).read_bytes() for n in names}
m["SHA256SUMS"]="".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k,v in sorted(m.items())).encode()
with zipfile.ZipFile(sys.argv[1],"x") as z:
 for k,v in sorted(m.items()):z.writestr(zipfile.ZipInfo(k),v)
