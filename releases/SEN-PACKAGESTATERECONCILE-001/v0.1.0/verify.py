import hashlib,json,pathlib,subprocess,sys,tempfile
P=pathlib.Path(__file__).resolve().with_name('reconcile.py')
with tempfile.TemporaryDirectory() as temp:
 d=pathlib.Path(temp);b=d/'baseline';o=d/'obs';baseline='demo\tamd64\t1:2.3~rc1-4\n';b.write_text(baseline)
 good='demo:amd64\tamd64\tii \t1:2.3~rc1-4\n'
 def run(name,data,rc):
  o.write_text(data);out=d/name
  r=subprocess.run([sys.executable,str(P),b,o,out,'--expected-sha',hashlib.sha256(b.read_bytes()).hexdigest(),'--observed-sha',hashlib.sha256(o.read_bytes()).hexdigest()],capture_output=True)
  assert r.returncode==rc,r.stderr
  return json.loads(out.read_bytes())['review']['demo:amd64'] if out.exists() else None
 assert run('same',good,0)=='version_matches'
 assert run('hold',good.replace('ii ','hi '),1)=='version_matches_on_hold'
 assert run('pending',good.replace('ii ','ri '),1)=='version_matches_pending_package_action'
 assert run('partial',good.replace('ii ','iHR'),1)=='not_fully_installed'
 assert run('version',good.replace('rc1','rc2'),1)=='version_differs'
 assert run('missing','',1)=='not_observed'
 assert run('duplicate',good+good.replace('demo:amd64','demo'),2) is None
 assert run('same',good,2)=='version_matches'
 print('Eight CLI clean fixture cases: exact including epoch/tilde, hold/pending/partial/missing/drift, canonical duplicate, output protected.')
