from pathlib import Path
import subprocess,tempfile
from reconcile import rows,assess
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'status').write_text('Package: sample-owned\nStatus: install ok installed\nPriority: optional\nSection: misc\nMaintainer: Sample Fixture\nArchitecture: all\nVersion: 1:2.3~rc1-4\nDescription: original inert record\n\n')
 fmt=chr(36)+'{binary:Package}\t'+chr(36)+'{Architecture}\t'+chr(36)+'{db:Status-Abbrev}\t'+chr(36)+'{Version}\n'
 raw=subprocess.check_output(['dpkg-query','--admindir='+d,'-W','-f='+fmt],text=True)
 assert assess({'sample-owned:all':'1:2.3~rc1-4'},rows(raw,False))=={'sample-owned:all':'version_matches'}
 print('Stock dpkg-query on original fixture: architecture, native status and exact epoch/tilde version matched.')
