# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review an isolated staged artifact directory against a pinned policy."""
import argparse,hashlib,json,os,re,stat,sys
from pathlib import Path
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
SHA=re.compile(r'[a-f0-9]{64}\Z')
def need(a,m):
 if not a:raise ValueError(m)
def unique(seq):
 o={}
 for k,v in seq:need(k not in o,'duplicate key');o[k]=v
 return o
def check(fd,key,s):
 try:
  known=os.stat(key,dir_fd=fd,follow_symlinks=False)
 except FileNotFoundError:return ['missing']
 if not stat.S_ISREG(known.st_mode):return ['nonregular']
 if known.st_nlink!=1:return ['linked']
 ff=os.open(key,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=fd)
 try:
  f=os.fstat(ff)
  need((f.st_dev,f.st_ino)==(known.st_dev,known.st_ino) and stat.S_ISREG(f.st_mode) and f.st_nlink==1,'artifact replaced during open')
  h=hashlib.sha256();n=0
  while z:=os.read(ff,65536):
   n+=len(z);need(n<=2_000_000,'artifact exceeds byte cap');h.update(z)
  after=os.fstat(ff)
  need((f.st_mtime_ns,f.st_ctime_ns,f.st_size)==(after.st_mtime_ns,after.st_ctime_ns,after.st_size),'artifact changed during read')
  return (['content_digest_differs'] if h.hexdigest()!=s['sha256'] else [])+(['mode_differs'] if stat.S_IMODE(f.st_mode)!=int(s['mode'],8) else [])
 finally:os.close(ff)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('policy','stage','receipt'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--policy-sha',required=True);a=p.parse_args()
 try:
  need(a.policy.is_file() and not a.policy.is_symlink(),'regular policy required')
  with a.policy.open('rb') as f:b=f.read(100001)
  need(len(b)<=100000 and hashlib.sha256(b).hexdigest()==a.policy_sha,'policy pin mismatch')
  policy=json.loads(b,object_pairs_hook=unique)
  need(type(policy) is dict and 1<=len(policy)<=100,'invalid scope')
  for k,v in policy.items():
   need(ID.fullmatch(k) and type(v) is dict and set(v)=={'sha256','mode'} and type(v['sha256']) is str and SHA.fullmatch(v['sha256']) and v['mode'] in ('0400','0444','0600','0644','0700','0755'),'invalid artifact expectation')
  stage=os.open(a.stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
  try:
   first=set(os.listdir(stage));need(len(first)<=200,'too many entries')
   unexpected=len(first-policy.keys())
   reviewed={k:check(stage,k,v) for k,v in sorted(policy.items())}
   need(set(os.listdir(stage))==first,'stage names changed during review')
  finally:os.close(stage)
  held=any(reviewed.values()) or unexpected
  r=dict(status='hold' if held else 'ready_for_owner_review',findings=reviewed,unexpected_count=unexpected,policy_sha256=a.policy_sha)
  with a.receipt.open('x',encoding='utf-8') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  return int(bool(held))
 except (OSError,ValueError,TypeError,RecursionError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
