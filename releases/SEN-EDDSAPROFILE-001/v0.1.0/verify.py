import pathlib,sys,re,json,hashlib,subprocess,tempfile,copy
P=pathlib.Path(__file__).resolve().parent
rb=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(rb).hexdigest()=='ed63657ff389301282b169b0abde9b5dd2c7e4d524fdfa5da6ff3094fc93c4c3'
txt=rb.decode('utf-8')
out=[]
for heading,profile,label in [(r'-----TEST 2','ED25519','RFC25519'),(r'-----1 octet\n','ED448','RFC448')]:
 start=re.search(heading,txt);assert start
 text=txt[start.end():].split('-----',1)[0]
 def hx(n):
  m=re.search(n+r':\n((?: +[a-f0-9]+\n)+)',text);assert m
  return ''.join(m[1].split())
 out.append(dict(id=label,profile=profile,public=hx(r'PUBLIC KEY'),message=hx(r'MESSAGE \(length 1 byte\)'),signature=hx('SIGNATURE'),expected=True))
def altered(r):
 x=dict(r);x['signature']=('00' if r['signature'][:2]!='00' else '01')+r['signature'][2:];return x
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def run(n,v,tamper=False):
  p=d/'vectors';b=json.dumps(v).encode();p.write_bytes(b);f=d/n
  r=subprocess.run([sys.executable,str(P/'vectors.py'),str(p),'a'*64 if tamper else hashlib.sha256(b).hexdigest(),str(f)],capture_output=True)
  return r.returncode,json.loads(f.read_bytes()) if f.exists() else None
 neg=[dict(altered(x),id='BAD'+x['id'],expected=False) for x in out]
 rc,r=run('ready',out+neg);assert rc==0 and all(v['matched'] for v in r['cases']),(rc,r)
 rc,r=run('bad',out[:1]+[altered(out[1])]);assert rc==1 and r['cases'][1]['observed']=='invalid'
 rc,r=run('recovered',out);assert rc==0 and r['profiles_with_positive_evidence']==['ED25519','ED448']
 assert run('missing',out[:1])[0]==1
 assert run('tamper',out,True)==(2,None)
 assert run('duplicate',out+out[:1])[0]==2
 assert run('ready',out)[0]==2
 print('Genuine RFC 8032 Ed25519 TEST 2 and Ed448 one octet accepted; both altered controls rejected; missing/modified profile held, recovered, input-pin/duplicate/overwrite rejected.')
