# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,datetime,hashlib,json,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
RELEASE="f4b4a93c24a728dc5222b4817f3a77bf375a6f7efaeb933a54d144d79b73ef64"
def check(x):
 if not x:raise ValueError()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,n):
 if p.is_symlink() or not p.is_file():raise ValueError()
 with p.open('rb') as f:b=f.read(n+1)
 check(len(b)<=n);return b
def parse(raw):
 def pairs(seq):
  out={}
  for k,v in seq:
   check(k not in out);out[k]=v
  return out
 return json.loads(raw,object_pairs_hook=pairs)
def time(s):
 check(isinstance(s,str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",s))
 return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def cli(a):
 release=read(a.release,1000000);check(sha(release)==RELEASE)
 policy_raw=read(a.policy,65536);check(sha(policy_raw)==a.policy_sha)
 p=parse(policy_raw);check(set(p)=={'routing_sha','audit_expected_sha','review_at','snapshot_max_hours','source_max_hours','maximum_gap_hours'})
 for k in ('snapshot_max_hours','source_max_hours','maximum_gap_hours'):check(type(p[k]) is int and 1<=p[k]<=720)
 for k in ('routing_sha','audit_expected_sha'):check(re.fullmatch('[a-f0-9]{64}',p[k]))
 check(sha(read(a.routing,65536))==p['routing_sha'])
 now=time(p['review_at']); snapshots=[]
 with tempfile.TemporaryDirectory() as d:
  base=Path(d)
  import io
  with zipfile.ZipFile(io.BytesIO(release)) as z:
   for name in ('tool.py','platform_ingest.py','platform_review.py'):(base/name).write_bytes(z.read(name))
  for manifest,pin in ((a.before,a.before_sha),(a.after,a.after_sha)):
   raw=read(manifest,262144);check(sha(raw)==pin);m=parse(raw)
   check(sha(json.dumps(m['audit_expected'],sort_keys=True,separators=(',',':')).encode())==p['audit_expected_sha'])
   check(type(m['max_age_hours']) is int and 1<=m['max_age_hours']<=p['source_max_hours'])
   for s in m['sources']:check(time(s['observed_utc'])<=time(m['snapshot_utc']))
   r=subprocess.run([sys.executable,'-I',str(base/'tool.py'),str(manifest.resolve()),str(a.routing.resolve()),'--manifest-sha256',pin,'--routing-sha256',p['routing_sha']],capture_output=True,timeout=15)
   check(r.returncode in (0,1))
   out=parse(r.stdout);at=time(out['snapshot_utc']);check(at<=now)
   snapshots.append((at,out))
 (old,b),(new,aft)=snapshots
 check(b['host']==aft['host'] and old<new and (new-old).total_seconds()<=p['maximum_gap_hours']*3600)
 stale=(now-new).total_seconds()>p['snapshot_max_hours']*3600
 rows=[];held=stale or not aft['ready']
 for k,r in sorted(aft['controls'].items()):
  prior=b['controls'][k]
  # A current snapshot timestamp cannot refresh an unchanged old source observation.
  observed=r.get('observed_utc')
  source_stale=observed is not None and (now-time(observed)).total_seconds()>p['source_max_hours']*3600
  row_stale=stale or source_stale
  held|=source_stale
  current=r['state']
  held|=(current=='enabled' and r.get('hash_verified') is not True)
  old_observed=prior.get('observed_utc')
  not_reobserved=(current=='enabled' and prior['state']!='enabled' and (observed is None or old_observed is not None and time(observed)<=time(old_observed)))
  held|=not_reobserved
  if current=='excluded_by_policy':state='excluded_by_policy'
  elif row_stale:state='unverified_old_evidence'
  elif not_reobserved:state='hold_reobserve'
  elif current=='enabled' and prior['state']!='enabled':state='verified_closure'
  elif current!='enabled' and prior['state']=='enabled':state='regressed'
  elif current=='enabled':state='maintained'
  else:state='review_required'
  rows.append(dict(control=k,owner=r['owner'],prior=prior['state'],current=current,transition=state, observed_utc=observed, prior_observed_utc=old_observed, action={'hold_reobserve':'obtain newer authorized evidence','unverified_old_evidence':'refresh authorized export','regressed':'route regression to control owner','review_required':'reconcile control evidence'}.get(state,'retain decision receipt')))
 return dict(ready=not held,host=aft['host'],before=b['snapshot_utc'],after=aft['snapshot_utc'],policy_sha256=a.policy_sha,controls=rows)
if __name__=='__main__':
 p=argparse.ArgumentParser(description="Offline platform reassessment, Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC")
 for k in ('release','routing','policy','before','after','receipt'):p.add_argument(k,type=Path)
 for k in ('policy_sha','before_sha','after_sha'):p.add_argument(k)
 a=p.parse_args()
 try:
  o=cli(a)
  with a.receipt.open('x') as f:json.dump(o,f,sort_keys=True);f.write('\n')
  sys.exit(int(not o['ready']))
 except (OSError,ValueError,TypeError,KeyError,RecursionError,subprocess.TimeoutExpired):sys.exit(2)
