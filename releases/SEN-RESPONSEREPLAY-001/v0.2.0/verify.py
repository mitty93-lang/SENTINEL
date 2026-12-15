import hashlib,json,pathlib,subprocess,sys,tempfile
P=pathlib.Path(__file__).resolve().parent
base=(P/'sample.json').read_bytes();v=json.loads(base);api=(P/'contract.json').read_bytes()
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def run(n,c,b=base,wrong_pin=False):
  cmd=[sys.executable,str(P/'review.py')]
  for k,raw in [('contract',api),('baseline',b),('candidate',c)]:
   p=d/k;p.write_bytes(raw);cmd+=['--'+k,str(p),'--'+k+'-sha','a'*64 if k=='candidate' and wrong_pin else hashlib.sha256(raw).hexdigest()]
  out=d/('receipt-'+n);r=subprocess.run(cmd+['--receipt',str(out)],capture_output=True)
  return r.returncode,json.loads(out.read_bytes()) if out.exists() else None
 bad=json.dumps({**v,'requested_interval_seconds':'1800','scope':[]}).encode()
 r,o=run('hold',bad);assert r==1 and {tuple(i) for i in o['candidate']}=={('/requested_interval_seconds','wrong_type'),('/scope','too_few_items')}
 r,o=run('recover',base);assert r==0 and o['candidate']==[]
 r,o=run('baseline',base,bad);assert r==1 and o['decision']=='invalid_baseline_contract'
 assert run('tamper',base,wrong_pin=True)==(2,None)
 assert run('duplicate',b'{"a":1,"a":2}')==(2,None)
 assert run('recover',base)[0]==2
 print('Six clean CLI cases passed: type/minimum regression, restored authentic body, invalid baseline, tamper, duplicate keys, and no overwrite.')
