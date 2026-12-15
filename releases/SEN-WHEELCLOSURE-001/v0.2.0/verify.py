import hashlib,json,pathlib,subprocess,tempfile,sys
P=pathlib.Path(__file__).resolve().parent
p=P/'policy.json';cfg=json.loads(p.read_bytes());w=pathlib.Path(sys.argv[1]);row=next(x for x in cfg['wheelset'] if x['name']=='urllib3')
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def go(n,p=p):
  o=d/n;r=subprocess.run([sys.executable,str(P/'inspect_wheels.py'),str(p),hashlib.sha256(p.read_bytes()).hexdigest(),str(w),str(o)],capture_output=True)
  return r.returncode,json.loads(o.read_bytes()) if o.exists() else None
 r,o=go('ready');assert r==0 and {(i,j) for i,j,_,_ in o['edges']}=={('requests',n) for n in ('certifi','charset-normalizer','idna','urllib3')}
 f=w/row['filename'];tmp=w/'temporarily-removed';f.rename(tmp)
 try:
  r,o=go('missing');assert r==1 and ['urllib3','missing_wheel'] in o['issues']
  f.write_bytes(b'changed');assert go('modified')[0]==2
 finally:
  if f.exists():f.unlink()
  tmp.rename(f)
 assert go('recovery')[0]==0 and go('ready')[0]==2
 optional=d/'optional';optional.write_text(json.dumps({**cfg,'extras':['never-supplied']}))
 r,o=go('extra',optional);assert r==1 and ['requests','unknown_extra:never-supplied'] in o['issues'],(r,o)
 print('Five real PyPI wheels, four base edges, missing/modified/recovered, unavailable extra and overwrite rejection.')
