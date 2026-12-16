from pathlib import Path
import sys,hashlib,subprocess,tempfile,json,shutil
p=Path(__file__).resolve().parent
pin='55771b21a9250df0b674990d83e6a137843815fddb76ff2a9247891c1dd8d0ba'
s=Path(sys.argv[1]);assert hashlib.sha256(s.read_bytes()).hexdigest()==pin
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);stage=root/'stage';stage.mkdir();a=stage/'release.zip';shutil.copyfile(s,a)
 policy=root/'policy';policy.write_text(json.dumps({'release.zip':dict(mode='0644',sha256=pin)}))
 def check(key,mode,rc):
  a.chmod(mode);o=root/key
  r=subprocess.run([sys.executable,str(p/'gate.py'),'--stage',stage,'--policy',policy,'--policy-sha',hashlib.sha256(policy.read_bytes()).hexdigest(),'--receipt',o],capture_output=True);assert r.returncode==rc,r.stderr
  return json.loads(o.read_bytes())
 assert check('held',0o600,1)['findings']['release.zip']==['mode_differs']
 assert check('ready',0o644,0)['findings']['release.zip']==[]
 print('Two archived release acceptance paths, real mode drift held and exact restoration passed.')
