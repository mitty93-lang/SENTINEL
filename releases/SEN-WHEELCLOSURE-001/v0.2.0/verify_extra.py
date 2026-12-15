import os,time,concurrent.futures,hashlib,json,pathlib,subprocess,sys,tempfile,urllib.request,zipfile
P=pathlib.Path(__file__).resolve().parent
cfg=json.loads((P/'policy.json').read_bytes())
def sha(x):return hashlib.sha256(x).hexdigest()
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d);w=d/'w';w.mkdir()
 def dl(row):
  cache=os.environ.get("WHEEL_FIXTURES")
  if cache:
   b=(pathlib.Path(cache)/row['filename']).read_bytes()
  else:
   for attempt in range(3):
    try:
     b=urllib.request.urlopen(row['url'],timeout=20).read()
     break
    except (OSError,urllib.error.HTTPError):
     if attempt==2:raise
     time.sleep(attempt+1)
  assert sha(b)==row['sha256'];(w/row['filename']).write_bytes(b)
 with concurrent.futures.ThreadPoolExecutor() as pool:list(pool.map(dl,cfg['wheelset']))
 req=next(x for x in cfg['wheelset'] if x['name']=='requests')
 with zipfile.ZipFile(w/req['filename']) as z:
  txt=z.read(next(k for k in z.namelist() if k.endswith('/METADATA'))).decode()
 assert 'Provides-Extra: use-chardet-on-py3' in txt
 assert 'Requires-Dist: chardet<6,>=3.0.2; extra == "use-chardet-on-py3"' in txt
 def run(name,plan):
  f=d/'policy';b=json.dumps(plan).encode();f.write_bytes(b);o=d/name
  r=subprocess.run([sys.executable,str(P/'inspect_wheels.py'),str(f),sha(b),str(w),str(o)],capture_output=True)
  return r.returncode,json.loads(o.read_bytes()) if o.exists() else None
 r,out=run('base',cfg);assert r==0 and len(out['edges'])==4
 optional={**cfg,'extras':['use-chardet-on-py3']}
 r,out=run('missing',optional);assert r==1 and ['chardet','missing_wheel'] in out['issues'],(r,out)
 x=json.loads((P/'extra-source.json').read_bytes());dl(x)
 supplied={**optional,'wheelset':cfg['wheelset']+[x]}
 r,out=run('recovered',supplied)
 assert r==0 and any(x[1]=='chardet' and x[3]=='use-chardet-on-py3' for x in out['edges']),(r,out)
 r,out=run('unused',{**supplied,'extras':[]});assert r==0 and out['unused_pinned']==['chardet']
 print('Six genuine PyPI wheels: four base edges, explicit extra triggered missing chardet, exact wheel recovered closure, and unrequested chardet is unused.')
