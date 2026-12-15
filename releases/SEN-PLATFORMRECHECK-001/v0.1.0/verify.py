import sys,hashlib,pathlib,tempfile,zipfile,subprocess,json,shutil
p=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
z=pathlib.Path(sys.argv[1]).resolve()
assert sha(z.read_bytes())=='f4b4a93c24a728dc5222b4817f3a77bf375a6f7efaeb933a54d144d79b73ef64'
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d)
 f=root/'fixture.py'
 with zipfile.ZipFile(z) as arc:f.write_bytes(arc.read('make_review_fixtures.py'))
 subprocess.run([sys.executable,str(f)],cwd=root,check=True)
 old=root/'review-fixture';new=root/'new';shutil.copytree(old,new)
 def edit_manifest(base,fn):
  m=base/'manifest.json';v=json.loads(m.read_bytes());fn(v);m.write_text(json.dumps(v))
 def disable(v):
  raw=b'False\r\n';(old/'boot.txt').write_bytes(raw)
  next(x for x in v['sources'] if x['kind']=='secureboot')['sha256']=sha(raw)
 edit_manifest(old,disable)
 def refresh(v):
  v['snapshot_utc']="2026-12-15T21:00:00Z"
  for s in v['sources']:s['observed_utc']="2026-12-15T20:00:00Z"
 edit_manifest(new,refresh)
 policy=root/'policy.json'
 route=old/'routing.json';before=old/'manifest.json';after=new/'manifest.json'
 m=json.loads(before.read_bytes())
 contract=dict(routing_sha=sha(route.read_bytes()),audit_expected_sha=sha(json.dumps(m['audit_expected'],sort_keys=True,separators=(',',':')).encode()),review_at='2026-12-15T21:30:00Z',snapshot_max_hours=4,source_max_hours=24,maximum_gap_hours=8)
 def CLI(label,c):
  policy.write_text(json.dumps(c));o=root/(label+'.json')
  r=subprocess.run([sys.executable,str(p/'recheck.py'),str(z),str(route),str(policy),str(before),str(after),str(o),sha(policy.read_bytes()),sha(before.read_bytes()),sha(after.read_bytes())],capture_output=True)
  return r.returncode,json.loads(o.read_bytes()) if o.exists() else None
 code,o=CLI('ok',contract)
 assert code==0,(code,o)
 assert sum(x['transition']=='verified_closure' for x in o['controls'])==1 and len(o['controls'])==4
 code,o=CLI('stale',{**contract,'review_at':'2026-12-16T04:00:00Z'})
 assert code==1 and sum(x['transition']=='unverified_old_evidence' for x in o['controls'])==4
 edit_manifest(new,lambda v:next(x for x in v['sources'] if x['kind']=='secureboot').update(observed_utc='2026-12-15T17:00:00Z'))
 code,o=CLI('replayed_timestamp',contract)
 assert code==1 and any(x['transition']=='hold_reobserve' for x in o['controls'])
 edit_manifest(new,lambda v:next(x for x in v['sources'] if x['kind']=='secureboot').update(observed_utc='2026-12-15T20:00:00Z'))
 code,o=CLI('recovery',contract)
 assert code==0 and any(x['transition']=='verified_closure' for x in o['controls'])
 edit_manifest(new,lambda x:x['audit_expected'].clear())
 assert CLI('changed_audit_goal',contract)[0]==2
 print('Original published fixture: four controls, one verified Secure Boot closure; replayed observation held, recovery accepted, stale and drifted audit expectation independently held/rejected.')
