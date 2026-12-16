import json,csv,hashlib,tempfile,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent
full=json.loads(Path(sys.argv[1]).read_bytes())['entries']
take=[x for x in full if x.get('state')=='published_verified' and x.get('package_sha256')][-3:]
assert len(take)==3
known=[dict(id=x['id'],release=x['version'],archive_sha256=x['package_sha256'],team='review-desk') for x in take]
# Package rows originate from the public pinned release registry; owners and mutations are fictional.
with tempfile.TemporaryDirectory() as t:
 p=Path(t); e=p/'expected'
 with e.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('asset_id','owner','version','sha256'));w.writerows((r['id'],r['team'],r['release'],r['archive_sha256']) for r in known)
 def run(name,b,c,expected, wrong=False):
  cmd=[sys.executable,str(P/'roster.py')]
  for n,x in [('expected',e.read_bytes()),('baseline',json.dumps({'entries':b}).encode()),('candidate',json.dumps({'entries':c}).encode())]:
   f=p/n;f.write_bytes(x);sha=hashlib.sha256(x).hexdigest()
   cmd+=['--'+n,str(f),'--'+n+'-sha',('9'*64 if wrong and n=='candidate' else sha)]
  o=p/name; r=subprocess.run(cmd+['--receipt',str(o)],capture_output=True)
  assert r.returncode==expected,(r.returncode,r.stderr)
  return json.loads(o.read_bytes()) if o.exists() else None
 assert run('initial',known,known,0)['expected_count']==3
 broken=[dict(known[0],team='unknown',archive_sha256='0'*64),known[1]]
 h=run('hold',known,broken,1); assert len([i for i in h['candidate'] if i['findings']])==2
 assert len(run('closed',broken,known,0)['verified_closures'])==2
 surprise=known+[dict(known[-1],id='unbooked')]
 assert run('unbooked',surprise,known,1)['removed_unbooked_requires_disposition']==['unbooked']
 assert run('duplicate',known,known+known[:1],2) is None
 assert run('bad-pin',known,known,2,True) is None
 old=(p/'closed').read_bytes();run('closed',known,known,2);assert (p/'closed').read_bytes()==old
print('Seven CLI journeys passed; confirmed exact three pinned releases, owner+hash mismatch hold, missing item hold, two independently recovered IDs, disappearance remains unresolved, duplicate/bad pin/existing output rejected.')
