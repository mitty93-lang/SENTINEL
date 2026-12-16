# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Offline review of authorized saved Linux mountinfo evidence."""
import argparse,hashlib,json,re,sys
from pathlib import Path
def need(x,m):
 if not x:raise ValueError(m)
def file(p,h):
 need(p.is_file() and not p.is_symlink(),'regular input required')
 with p.open('rb') as f:b=f.read(2_000_001)
 need(len(b)<=2_000_000 and hashlib.sha256(b).hexdigest()==h,'input byte pin mismatch')
 return b.decode('utf-8')
def decode(s):
 need(re.fullmatch(r'[A-Za-z0-9_./:+-]+(?:\\[0-7]{3}[A-Za-z0-9_./:+-]*)*',s),'unsupported mount point encoding')
 return re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),s)
def read(s):
 seen=set();out={}
 for line in s.splitlines():
  fields=line.split();need('-' in fields,'malformed mountinfo')
  index=fields.index('-');need(index>=6 and len(fields)==index+4,'mountinfo field count')
  i=fields[0];need(i.isdecimal() and i not in seen,'duplicate or invalid mount ID');seen.add(i)
  point=decode(fields[4]);need(point.startswith('/'),'not an absolute mount point')
  mount=set(fields[5].split(','));sup=set(fields[index+3].split(','))
  need(len(mount&{'ro','rw'})==1 and len(sup&{'ro','rw'})==1,'ambiguous write state')
  out.setdefault(point,[]).append((mount,sup))
 return out
def pairs(l):
 d={}
 for k,v in l:need(k not in d,'duplicate policy key');d[k]=v
 return d
def inspect(p,obs):
 need(type(p) is dict and 1<=len(p)<=250,'policy shape')
 out={}
 for k,v in p.items():
  need(re.fullmatch(r'[A-Za-z0-9_-]{1,40}',k) and type(v) is dict and set(v)=={'point','require'} and type(v['point']) is str and v['point'].startswith('/') and type(v['require']) is list,'policy row')
  required=v['require'];need(all(x in ('ro','nodev','noexec','nosuid') for x in required) and len(set(required))==len(required) and required,'invalid requirements')
  candidates=obs.get(v['point'],[])
  if len(candidates)!=1:
   out[k]=dict(state='missing' if not candidates else 'ambiguous');continue
  mount,sup=candidates[0]
  # Superblock ro restricts writes too; only mount-local flags establish other restrictions.
  found=mount|({'ro'} if 'ro' in sup else set())
  missing=sorted(set(required)-found)
  out[k]=dict(state='configuration_differs' if missing else 'matches',required_flags_not_observed=missing)
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('policy','snapshot'):
  p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha',required=True)
 p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 try:
  r=inspect(json.loads(file(a.policy,a.policy_sha),object_pairs_hook=pairs),read(file(a.snapshot,a.snapshot_sha)))
  with a.receipt.open('x',encoding='utf-8') as f:json.dump({'policy_sha256':a.policy_sha,'snapshot_sha256':a.snapshot_sha,'review':r},f,sort_keys=True);f.write('\n')
  return int(any(i['state']!='matches' for i in r.values()))
 except (OSError,ValueError,RecursionError,TypeError,KeyError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
