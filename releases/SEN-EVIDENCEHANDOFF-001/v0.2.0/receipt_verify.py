# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,json,os,re,stat,sys
from pathlib import Path
def must(ok):
 if not ok:raise ValueError()
def read(path,cap):
 with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  must(stat.S_ISREG(os.fstat(f.fileno()).st_mode));x=f.read(cap+1)
 must(len(x)<=cap);return x
def loads(data):
 def unique(items):
  d={}
  for k,v in items:
   must(k not in d);d[k]=v
  return d
 return json.loads(data,object_pairs_hook=unique)
def verify(d,policy,pin):
 must(d.is_dir() and not d.is_symlink() and re.fullmatch('[a-f0-9]{64}',pin))
 b=read(policy,1000000);must(hashlib.sha256(b).hexdigest()==pin);p=loads(b)
 must(set(p)=={'case','artifacts'} and d.name==p['case'] and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,95}',p['case']))
 must(isinstance(p['artifacts'],list) and 1<=len(p['artifacts'])<=100)
 r=loads(read(d/'receipt.json',1000000))
 must(r==dict(case=p['case'],policy_sha256=pin,verified=len(p['artifacts']),artifacts=p['artifacts']))
 names={'receipt.json'}
 for a in p['artifacts']:
  must(set(a)=={'file','bytes','sha256'} and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,95}',a['file']) and a['file'] not in names and type(a['bytes']) is int and 0<a['bytes']<=32000000)
  names.add(a['file']);chunk=read(d/a['file'],a['bytes'])
  must(len(chunk)==a['bytes'] and hashlib.sha256(chunk).hexdigest()==a['sha256'])
 must({x.name for x in d.iterdir()}==names)
 return {"case":p['case'],"verified_files":len(names)-1,"policy_sha256":pin}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('recipient',type=Path);a.add_argument('policy',type=Path);a.add_argument('sha256')
 x=a.parse_args()
 try:print(json.dumps(verify(x.recipient,x.policy,x.sha256),sort_keys=True))
 except (OSError,TypeError,ValueError,KeyError,RecursionError):sys.exit("HOLD: recipient verification failed")
