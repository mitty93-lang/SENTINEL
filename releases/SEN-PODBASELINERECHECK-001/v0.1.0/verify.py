import hashlib,json,pathlib,sys,subprocess,tempfile,copy,yaml
P=pathlib.Path(__file__).resolve().parent
raw=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()=='aeeaebb92d57b45053cd669e2303e40af471924c'
actual=yaml.safe_load(raw)
good=copy.deepcopy(actual);s=good['spec'];s['securityContext'].update(runAsNonRoot=True,seccompProfile={'type':'RuntimeDefault'})
s['containers'][0]['securityContext']['capabilities']={'drop':['ALL']}
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def run(label,a=good,b=actual):
  cmd=[sys.executable,str(P/'pod.py')]
  for k,doc in [('before',b),('after',a)]:
   f=d/k;bb=json.dumps(doc).encode();f.write_bytes(bb);cmd+=['--'+k,str(f),'--'+k+'-sha',hashlib.sha256(bb).hexdigest()]
  r=d/label;v=subprocess.run(cmd+['--receipt',str(r)],capture_output=True)
  return v.returncode,json.loads(r.read_bytes()) if r.exists() else None
 code,r=run('hold',actual);assert code==1 and len(r['after'])==3
 code,r=run('corrected');assert code==0 and len(r['closed'])==3
 x=copy.deepcopy(good);x['spec']['initContainers']=[{'name':'new-init','securityContext':{}}]
 code,r=run('init',x);assert code==1 and r['added_containers']==['new-init']
 x=copy.deepcopy(good);x['spec']['containers']=[{**x['spec']['containers'][0],'name':'renamed'}]
 code,r=run('substitute',x);assert code==1 and not r['closed']
 x=copy.deepcopy(good);x['metadata']['name']='different'
 assert run('identity',x)==(2,None)
 assert run('corrected')[0]==2
 print('Official exact Kubernetes example: three selected omissions held, controlled offline corrections closed three, init addition, container swap, identity mismatch and overwrite held/rejected.')
