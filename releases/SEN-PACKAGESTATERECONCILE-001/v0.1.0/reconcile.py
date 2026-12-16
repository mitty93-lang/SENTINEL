# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review an independently pinned saved dpkg-query inventory; no package actions."""
import argparse,hashlib,json,re,sys
from pathlib import Path
NAME=re.compile(r'[a-z0-9][a-z0-9+.-]{0,127}(?::[a-z0-9-]{1,32})?\Z')
ARCH=re.compile(r'[a-z0-9][a-z0-9-]{0,31}\Z')
VER=re.compile(r'[0-9][A-Za-z0-9.+:~_-]{0,159}\Z')
STATUS=re.compile(r'[uihrp][ncHUFWti][ R]\Z')
def need(x,m):
 if not x:raise ValueError(m)
def load(p,pin):
 need(p.is_file() and not p.is_symlink(),'regular input required')
 with p.open('rb') as f:b=f.read(2_000_001)
 need(len(b)<=2_000_000 and hashlib.sha256(b).hexdigest()==pin,'saved input pin or size')
 return b.decode()
def rows(t,want):
 d={}
 for row in t.splitlines():
  f=row.split('\t');need(len(f)==(3 if want else 4),'invalid export columns')
  name,arch=f[:2];v=f[-1]
  need(NAME.fullmatch(name) and ARCH.fullmatch(arch) and (':' not in name or name.rsplit(':',1)[1]==arch),'invalid package or architecture')
  k=name.split(':',1)[0]+':'+arch
  need(k not in d and len(d)<10000,'duplicate canonical package')
  if want:
   need(VER.fullmatch(v),'invalid baseline version');d[k]=v
  else:
   s=f[2];need(STATUS.fullmatch(s) and (VER.fullmatch(v) or (not v and s[1] in 'nc')),'invalid observation status or version');d[k]=(s,v)
 return d
def assess(w,o):
 need(bool(w),'empty baseline')
 out={}
 for k,expect in sorted(w.items()):
  if k not in o:state='not_observed'
  else:
   s,v=o[k]
   if s[1]!='i' or s[2]=='R':state='not_fully_installed'
   elif v!=expect:state='version_differs'
   elif s[0]=='h':state='version_matches_on_hold'
   elif s[0]!='i':state='version_matches_pending_package_action'
   else:state='version_matches'
  out[k]=state
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('expected','observed','out'):p.add_argument(k,type=Path)
 for k in ('expected','observed'):p.add_argument('--'+k+'-sha',required=True)
 a=p.parse_args()
 try:
  w=rows(load(a.expected,a.expected_sha),True);o=rows(load(a.observed,a.observed_sha),False)
  status=assess(w,o);result=dict(review=status,expected_count=len(w),out_of_scope_count=len(o.keys()-w.keys()),expected_sha256=a.expected_sha,observed_sha256=a.observed_sha)
  with a.out.open('x',encoding='utf-8') as f:json.dump(result,f,sort_keys=True);f.write('\n')
  return int(any(v!='version_matches' for v in status.values()))
 except (OSError,ValueError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
