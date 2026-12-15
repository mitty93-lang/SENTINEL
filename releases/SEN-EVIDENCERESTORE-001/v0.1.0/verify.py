import json,hashlib,subprocess,pathlib,tempfile
root=pathlib.Path(__file__).resolve().parent
def run(p,b,a):
 with tempfile.TemporaryDirectory() as d:
  args=['node',str(root/'coverage.mjs')]
  for i,obj in enumerate((p,b,a)):
   f=pathlib.Path(d)/str(i);raw=json.dumps(obj).encode();f.write_bytes(raw);args.extend((str(f),hashlib.sha256(raw).hexdigest()))
  return subprocess.run(args,capture_output=True,text=True,check=False)
def get(n):return json.loads((root/(n+'.json')).read_text())
for names,total,recover in [(('pilot-policy','pilot-before','pilot-after','pilot-hold'),62,4),(('policy','before','after','missing'),6,2)]:
 p,b,a,h=map(get,names)
 r=run(p,b,a);x=json.loads(r.stdout);assert r.returncode==0 and x['expected']==total and sum(v['counts'].get('restored',0) for v in x['rows'])==recover
 r=run(p,b,h);assert r.returncode==1 and json.loads(r.stdout)['expected']==total
 r=run({**p,'asOf':p['asOf']+20},b,a);assert r.returncode==1 and all(v['afterEvidence']=='stale' for v in json.loads(r.stdout)['rows'])
 r=run(p,a,b);assert r.returncode==2
 x=json.loads(json.dumps(a));x['sources'][0]['slots'].append(x['sources'][0]['slots'][0]);assert run(p,b,x).returncode==2
 print(f'{total} expected: {recover} restored, disappearance and staleness held, reverse order and duplicate rejected')
