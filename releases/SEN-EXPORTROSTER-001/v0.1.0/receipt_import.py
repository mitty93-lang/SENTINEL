# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,json,re,sys
from pathlib import Path
from roster import read,unique
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,95}\Z')
H=re.compile(r'[0-9a-f]{64}\Z')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def actual(p):
 need(not p.is_symlink() and p.is_file(),'non-regular archive')
 h=hashlib.sha256();n=0
 with p.open('rb') as f:
  while b:=f.read(65536):
   n+=len(b);need(n<=25000000,'archive too large');h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser()
 for k in ('registry','scope'):
  p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha',required=True)
 p.add_argument('--archives',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 try:
  raw=json.loads(read(a.scope,a.scope_sha),object_pairs_hook=unique)
  need(type(raw) is dict and set(raw)=={'owners'} and type(raw['owners']) is dict,'scope shape')
  owners=raw['owners'];need(1<=len(owners)<=50 and all(type(v) is str and ID.fullmatch(k) and ID.fullmatch(v) for k,v in owners.items()),'invalid scope')
  reg=json.loads(read(a.registry,a.registry_sha),object_pairs_hook=unique);need(reg['schema']=='sentinel-catalogue-v1','schema')
  found={}
  for r in reg['entries']:
   k=r['id']
   if k not in owners:continue
   need(k not in found and r['state']=='published_verified' and ID.fullmatch(r['version']) and H.fullmatch(r['package_sha256']),'invalid registry row');found[k]=r
  need(found.keys()==owners.keys() and a.archives.is_dir() and not a.archives.is_symlink(),'registry scope or directory mismatch')
  files={f.name:f for f in a.archives.iterdir()}
  need(files.keys()<={k+'.zip' for k in owners},'unexpected archive')
  rows=[];out={}
  for k in sorted(owners):
   f=files.get(k+'.zip');r=found[k];h=actual(f) if f else None
   out[k]='missing' if h is None else ('match' if h==r['package_sha256'] else 'digest_differs')
   if h is not None:rows.append(dict(id=k,team=owners[k],release=r['version'],archive_sha256=h))
  with a.out.open('x',encoding='utf-8') as dest:json.dump({'entries':rows},dest,sort_keys=True);dest.write('\n')
  print(json.dumps(dict(decisions=out,registry_sha256=a.registry_sha,scope_sha256=a.scope_sha),sort_keys=True))
  return int(any(v!='match' for v in out.values()))
 except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
