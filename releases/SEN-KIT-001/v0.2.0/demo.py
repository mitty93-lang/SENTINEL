"""End-to-end fictional classroom demo; new output directory only."""
from pathlib import Path
import argparse,json
import studio as s
p=argparse.ArgumentParser();p.add_argument('folder');x=p.parse_args();d=Path(x.folder);d.mkdir(mode=0o700);w=d/'workspace.json';s.initialize(w)
base=Path(__file__).parent
for name,i in [('example.json',0),('revised.json',1)]:s.add(w,'classroom-demo',s.parse(s.read(base/name)),i)
s.add(w,'classroom-other',s.parse(s.read(base/'example.json')),0)
for role in ('learner','teacher'):
 z=d/(role+'.zip');e=s.export_packet(w,'classroom-demo',1,role,z);v=s.verify_packet(w,'classroom-demo',1,role,z);r=s.restore_packet(w,'classroom-demo',1,role,z,d/(role+'-copy'));print(json.dumps({'export':e,'verify':v,'restore':r},sort_keys=True))
print(json.dumps({'classrooms':len(s.load(w)['projects']),'current_revision':s.get(s.load(w),'classroom-demo')['revision']}))
