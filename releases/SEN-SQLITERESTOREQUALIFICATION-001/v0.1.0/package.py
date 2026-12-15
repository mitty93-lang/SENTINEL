import sys,zipfile
from pathlib import Path
r=Path(__file__).resolve().parent
files=sorted([r/'SHA256SUMS']+[r/line.split('  ',1)[1] for line in (r/'SHA256SUMS').read_text().splitlines()])
with zipfile.ZipFile(sys.argv[1],'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as out:
 for p in files:
  i=zipfile.ZipInfo(p.name,(2020,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;out.writestr(i,p.read_bytes())
