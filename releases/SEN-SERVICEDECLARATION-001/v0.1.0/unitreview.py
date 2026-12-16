# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Offline declaration review of an independently pinned saved systemd service fragment."""
import argparse,hashlib,json,re,sys
from pathlib import Path
CHECK={'NoNewPrivileges':{'yes','true','on','1'},'PrivateTmp':{'yes','true','on','1'},'ProtectSystem':{'strict'},'ProtectHome':{'yes','true','on','1','read-only','tmpfs'}}
def need(x,m):
 if not x:raise ValueError(m)
def read(p,pin):
 need(p.is_file() and not p.is_symlink(),'regular saved file required')
 with p.open('rb') as f:b=f.read(256001)
 need(len(b)<=256000 and hashlib.sha256(b).hexdigest()==pin,'input pin/size mismatch')
 return b.decode('utf-8')
def parse(raw):
 control={};section=None;seen=False
 need('\x00' not in raw,'invalid encoding')
 for line in raw.splitlines():
  l=line.strip()
  if not l or l.startswith(('#',';')):continue
  need(not l.endswith('\\'),'continued logical lines require original collector normalization')
  if l.startswith('['):
   need(re.fullmatch(r'\[[A-Za-z]+\]',l),'invalid section')
   section=l[1:-1]
   if section=='Service':need(not seen,'repeated service section');seen=True
   continue
  need(section is not None and '=' in l,'malformed directive')
  k,v=(x.strip() for x in l.split('=',1))
  if section=='Service' and k in CHECK:
   need(k not in control,'repeated selected directive')
   control[k]=v.lower()
 need(seen,'no Service section')
 return control
def check(state):
 result={}
 for k,allowed in sorted(CHECK.items()):
  x=state.get(k)
  result[k]=dict(state='not_declared' if not x else ('matches' if x in allowed else 'different_or_unresolved'))
 return result
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('before','after','receipt'):p.add_argument('--'+n,type=Path,required=True)
 for n in ('before','after'):p.add_argument('--'+n+'-sha',required=True)
 a=p.parse_args()
 try:
  b=check(parse(read(a.before,a.before_sha)));c=check(parse(read(a.after,a.after_sha)))
  r=dict(before=b,after=c,observed_corrections=[k for k in c if b[k]['state']!='matches' and c[k]['state']=='matches'],before_sha256=a.before_sha,after_sha256=a.after_sha,scope='standalone_saved_fragment_not_effective_unit')
  with a.receipt.open('x',encoding='utf-8') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  return int(any(v['state']!='matches' for v in c.values()))
 except (OSError,UnicodeError,ValueError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
