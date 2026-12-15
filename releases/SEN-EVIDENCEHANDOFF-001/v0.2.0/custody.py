# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import ctypes, argparse,hashlib,json,os,re,shutil,stat,sys,tempfile
from pathlib import Path

def need(ok):
 if not ok:raise ValueError("invalid or inconsistent custody input")
def digest(x):
 need(type(x) is str and re.fullmatch("[a-f0-9]{64}",x));return x
def label(x):
 need(type(x) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,95}",x));return x
def pairs(items):
 x={}
 for k,v in items:
  need(k not in x);x[k]=v
 return x
def open_regular(p):
 fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
 f=os.fdopen(fd,'rb')
 if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
  f.close();raise ValueError("nonregular input")
 return f
def publish(pending,final):
 libc=ctypes.CDLL(None,use_errno=True)
 rename=getattr(libc,"renameat2",None)
 if rename is None:raise OSError("atomic no-replace rename unavailable")
 rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
 rename.restype=ctypes.c_int
 if rename(-100,os.fsencode(pending),-100,os.fsencode(final),1)!=0:
  e=ctypes.get_errno();raise OSError(e,os.strerror(e))
def run(p):
 with open_regular(p.policy) as f:b=f.read(1_000_001)
 need(len(b)<=1_000_000 and hashlib.sha256(b).hexdigest()==digest(p.sha))
 x=json.loads(b,object_pairs_hook=pairs)
 need(set(x)=={"case","artifacts"} and 0<len(x["artifacts"])<=100);label(x["case"])
 need(p.source.is_dir() and not p.source.is_symlink())
 need(p.destination.is_dir() and not p.destination.is_symlink() and p.source.resolve()!=p.destination.resolve())
 records={}
 for a in x["artifacts"]:
  need(set(a)=={"file","sha256","bytes"});name=label(a["file"]);n=a["bytes"]
  need(name!="receipt.json" and name not in records and type(n) is int and 0<n<=32_000_000);records[name]=(n,digest(a["sha256"]))
 need(sum(n for n,h in records.values())<=128_000_000)
 final=p.destination/x["case"];need(not final.exists() and not final.is_symlink())
 # The two explicitly supplied directories are controlled workspaces. The destination must have one writer.
 pending=Path(tempfile.mkdtemp(prefix=".handoff-",dir=p.destination))
 try:
  for name,(size,ha) in sorted(records.items()):
   h=hashlib.sha256();count=0
   with open_regular(p.source/name) as src,(pending/name).open('xb') as dst:
    while chunk:=src.read(65536):
     count+=len(chunk);need(count<=size);h.update(chunk);dst.write(chunk)
    dst.flush();os.fsync(dst.fileno())
   need((count,h.hexdigest())==(size,ha))
  receipt={"case":x["case"],"policy_sha256":p.sha,"verified":len(records),"artifacts":x["artifacts"]}
  with (pending/'receipt.json').open('x',encoding='utf-8') as f:
   json.dump(receipt,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
  publish(pending,final)
  return receipt
 finally:
  if pending.exists():shutil.rmtree(pending)
if __name__=='__main__':
 c=argparse.ArgumentParser(description="Offline evidence handoff | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC")
 for k in ('source','destination','policy'):c.add_argument(k,type=Path)
 c.add_argument('sha');a=c.parse_args()
 try:print(json.dumps(run(a),sort_keys=True))
 except (OSError,ValueError,TypeError,KeyError) as e:
  print("HOLD: custody input, artifact integrity, or destination check failed",file=sys.stderr);sys.exit(1)
