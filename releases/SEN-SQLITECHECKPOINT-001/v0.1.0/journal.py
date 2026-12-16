# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check a saved SQLite handoff against a separate checkpoint receipt."""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path
def ok(x,msg):
 if not x:raise ValueError(msg)
def decode(b):
 def uniq(seq):
  o={}
  for k,v in seq:ok(k not in o,'duplicate evidence key');o[k]=v
  return o
 return json.loads(b,object_pairs_hook=uniq)
def metadata(directory):
 d=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);out={}
 try:
  names=set(os.listdir(d));ok(len(names)<=10,'scope must be a dedicated folder')
  ok('snapshot.db' in names,'saved database missing')
  for n in names:
   ok(n in {'snapshot.db','snapshot.db-wal','snapshot.db-shm','snapshot.db-journal'},'unapproved file in saved set')
   f=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
   try:
    base=os.fstat(f);ok(stat.S_ISREG(base.st_mode) and base.st_size<=16_000_000,'oversize/nonregular snapshot')
    h=hashlib.sha256();header=None;nbytes=0
    while chunk:=os.read(f,65536):
     if header is None:header=chunk[:100]
     nbytes+=len(chunk);ok(nbytes<=16_000_000,'snapshot exceeds cap');h.update(chunk)
    after=os.fstat(f)
    ok((base.st_size,base.st_mtime_ns,base.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns),'snapshot changed during review')
    out[n]=(nbytes,h.hexdigest(),header or b'')
   finally:os.close(f)
  ok(names==set(os.listdir(d)),'snapshot topology changed')
 finally:os.close(d)
 return out
def evaluate(o,c):
 length,pin,header=o['snapshot.db']
 ok(len(header)>=100 and header[:16]==b'SQLite format 3\0','not a supported SQLite header')
 page=int.from_bytes(header[16:18],'big');page=65536 if page==1 else page
 ok(512<=page<=65536 and page&(page-1)==0 and length%page==0,'invalid SQLite size/layout')
 modes=tuple(header[18:20]);ok(modes in {(1,1),(2,2)},'unsupported or mixed header mode')
 reasons=[]
 if any(name!='snapshot.db' for name in o):reasons.append('sidecar_present')
 if c is None:reasons.append('checkpoint_evidence_absent')
 else:
  ok(type(c) is dict and set(c)=={'main_sha256','size','checkpoint_outcome'} and type(c['size']) is int and type(c['main_sha256']) is str,'invalid checkpoint receipt')
  if c['main_sha256']!=pin or c['size']!=length:reasons.append('stale_or_unrelated_checkpoint')
  if c['checkpoint_outcome']!='closed_and_checkpointed':reasons.append('checkpoint_not_confirmed')
 return dict(status='hold' if reasons else 'handoff_review_ready',reasons=reasons,page_size=page,main_sha256=pin,main_bytes=length,journal_header='wal' if modes==(2,2) else 'rollback',sidecars=sorted(set(o)-{'snapshot.db'}))
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('snapshot',type=Path);a.add_argument('output',type=Path);a.add_argument('--checkpoint',type=Path);a.add_argument('--checkpoint-sha');p=a.parse_args()
 try:
  ok(bool(p.checkpoint)==bool(p.checkpoint_sha),'receipt and pin must travel together')
  c=None
  if p.checkpoint:
   ok(p.checkpoint.is_file() and not p.checkpoint.is_symlink(),'regular receipt needed')
   with p.checkpoint.open('rb') as f:b=f.read(10001)
   ok(len(b)<=10000 and hashlib.sha256(b).hexdigest()==p.checkpoint_sha,'bad receipt pin')
   c=decode(b)
  r=evaluate(metadata(p.snapshot),c)
  with p.output.open('x',encoding='utf-8') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  return int(r['status']=='hold')
 except (OSError,ValueError,TypeError,RecursionError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
