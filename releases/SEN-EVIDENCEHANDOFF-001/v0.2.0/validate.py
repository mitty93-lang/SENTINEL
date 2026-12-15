import json,hashlib,os,pathlib,subprocess,sys,tempfile,time
P=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d); incoming=p/'in';delivery=p/'out';incoming.mkdir();delivery.mkdir()
 names=('first.zip','second.zip'); records=[];pins=json.loads((P/'pins.json').read_text());real=os.environ.get('HANDOFF_REAL')
 for name in names:
  b=(pathlib.Path(real)/name).read_bytes() if real else ('original inert '+name).encode()
  if real:assert sha(b)==pins[name]['sha256']
  (incoming/name).write_bytes(b)
  records.append(dict(file=name,bytes=len(b),sha256=sha(b)))
 policy=p/'policy';policy.write_text(json.dumps(dict(case='CASE-01',artifacts=records)))
 pin=sha(policy.read_bytes());sender=[str(incoming),str(delivery),str(policy),pin]
 recipient=[sys.executable,str(P/'receipt_verify.py'),str(delivery/'CASE-01'),str(policy),pin]
 marker=p/'marker'
 hook="import runpy,sys,time,pathlib; m=runpy.run_path(sys.argv[1]); args=sys.argv[2:-1]; marker=pathlib.Path(sys.argv[-1]); exec('def halt(a,b):\\n marker.touch()\\n time.sleep(60)',{'marker':marker,'time':time},holder:={}); m['run'].__globals__['publish']=holder['halt']; import argparse; m['run'](argparse.Namespace(source=pathlib.Path(args[0]),destination=pathlib.Path(args[1]),policy=pathlib.Path(args[2]),sha=args[3]))"
 child=subprocess.Popen([sys.executable,'-c',hook,str(P/'custody.py'),*sender,str(marker)])
 try:
  for _ in range(150):
   if marker.exists() or child.poll() is not None:break
   time.sleep(.02)
  assert marker.exists()
 finally:
  child.kill();child.wait(timeout=3)
 assert child.returncode==-9 and not (delivery/'CASE-01').exists()
 assert subprocess.run(recipient,capture_output=True).returncode!=0
 a=[sys.executable,str(P/'custody.py'),*sender]
 assert subprocess.run(a,capture_output=True).returncode==0
 assert subprocess.run(recipient,capture_output=True).returncode==0
 assert subprocess.run(a,capture_output=True).returncode!=0
 (delivery/'CASE-01'/'second.zip').write_bytes(b'tampered')
 assert subprocess.run(recipient,capture_output=True).returncode!=0
 print('Externally SIGKILLed after staging, before atomic exposure; receipt absent. Restart completed exactly two files; independent receiver accepted, overwrite and recipient tamper rejected.')
