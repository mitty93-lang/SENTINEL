import argparse,hashlib,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
PARAM={'ED25519':(32,64,bytes.fromhex('302a300506032b6570032100')),'ED448':(57,114,bytes.fromhex('3043300506032b6571033a00'))}
def need(x):
 if not x:raise ValueError()
def decode(t,n):
 need(type(t) is str and len(t)==2*n and re.fullmatch('[a-f0-9]+',t))
 return bytes.fromhex(t)
def load(a):
 with a.vectors.open('rb') as f:b=f.read(200001)
 need(len(b)<=200000 and hashlib.sha256(b).hexdigest()==a.sha256)
 v=json.loads(b);need(type(v) is list and 1<=len(v)<=64)
 return v
def run(a):
 exe=shutil.which('openssl');need(exe is not None)
 vectors=load(a);stats=[];seen=set();included=set()
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);k=p/'public.der';m=p/'message';s=p/'signature'
  for r in vectors:
   need(set(r)=={'id','profile','public','message','signature','expected'})
   label=r['id'];need(type(label) is str and re.fullmatch('[A-Z0-9_-]{2,32}',label) and label not in seen);seen.add(label)
   profile=r['profile'];kl,sl,head=PARAM[profile]
   key=decode(r['public'],kl);ms=r['message'];need(type(ms) is str and 2<=len(ms)<=8192 and len(ms)%2==0)
   expected=r['expected'];need(type(expected) is bool)
   k.write_bytes(head+key);m.write_bytes(decode(ms,len(ms)//2));s.write_bytes(decode(r['signature'],sl))
   result=subprocess.run([exe,'pkeyutl','-verify','-pubin','-inkey',str(k),'-keyform','DER','-rawin','-in',str(m),'-sigfile',str(s)],capture_output=True,timeout=10)
   if result.returncode==0:observed='valid'
   elif result.returncode==1 and b'Signature Verification Failure' in result.stdout+result.stderr:observed='invalid'
   else:observed='tool_error'
   match=observed==('valid' if expected else 'invalid')
   if match and expected:included.add(profile)
   stats.append(dict(id=label,profile=profile,observed=observed,matched=match))
 return dict(decision='qualified' if included==set(PARAM) and all(r['matched'] for r in stats) else 'hold',profiles_with_positive_evidence=sorted(included),cases=stats,vector_sha256=a.sha256)
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Offline EdDSA conformance samples | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC')
 p.add_argument('vectors',type=Path);p.add_argument('sha256');p.add_argument('receipt',type=Path);a=p.parse_args()
 try:
  r=run(a)
  with a.receipt.open('x') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  sys.exit(int(r['decision']=='hold'))
 except (ValueError,TypeError,KeyError,OSError,RecursionError,AttributeError,subprocess.TimeoutExpired):sys.exit(2)
