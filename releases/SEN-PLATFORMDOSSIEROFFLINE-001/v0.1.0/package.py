from pathlib import Path
import zipfile,sys
r=Path(__file__).resolve().parent
names=sorted(['SHA256SUMS']+[line.split('  ',1)[1] for line in (r/'SHA256SUMS').read_text().splitlines()])
with zipfile.ZipFile(sys.argv[1],'w') as z:
 for name in names:
  i=zipfile.ZipInfo(name,(2020,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16
  z.writestr(i,(r/name).read_bytes())
