import hashlib,json,pathlib,runpy,subprocess,sys,tempfile,unittest,sqlite3
P=pathlib.Path(__file__).resolve().parent
class Restore(unittest.TestCase):
 def check(self,source,w,code,expected):
  source=P/source;sha=hashlib.sha256(source.read_bytes()).hexdigest()
  r=subprocess.run([sys.executable,'-I',str(P/'restore_copy.py'),str(source),'--packet-sha256',sha,'--workspace',str(w),'--name','restored.sqlite'],capture_output=True,text=True,timeout=20)
  self.assertEqual(r.returncode,code,r.stderr+r.stdout);d=json.loads(r.stdout);self.assertEqual(d['state'],expected);return d
 def hold(self,path,state):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);self.check(path,p,1,state);self.assertEqual(list(p.iterdir()),[])
 def test_positive_and_no_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);d=self.check('complete.json',p,0,'isolated_copy_verified')
   f=p/'restored.sqlite';wanted=json.loads((P/'complete.json').read_text())['snapshot_sha256']
   self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),wanted)
   self.assertGreater(d['local_copy_verify_ns'],0);self.assertEqual(d['declared_incident_restore_seconds'],720)
   with sqlite3.connect(f.as_uri()+'?mode=ro',uri=True) as db:
    self.assertEqual(db.execute('select record_id from restore_records order by record_id').fetchall(),[('sample-a',),('sample-b',)])
   self.check('complete.json',p,1,'destination_exists')
   self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),wanted)
 def test_incomplete(self):self.hold('incomplete.json','incomplete')
 def test_corrupt(self):self.hold('corrupt.json','corrupted')
 def test_missing(self):self.hold('missing.json','missing')
 def test_interrupt_partial_copy(self):
  execute=runpy.run_path(str(P/'restore_copy.py'))['execute'];source=P/'complete.json'
  def interrupted(f,b):
   f.write(b[:32]); raise InterruptedError()
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);r=execute(source,hashlib.sha256(source.read_bytes()).hexdigest(),p,'restored.sqlite',writer=interrupted)
   self.assertEqual(r['state'],'copy_interrupted');self.assertEqual(list(p.iterdir()),[])
 def test_stage_altered(self):
  execute=runpy.run_path(str(P/'restore_copy.py'))['execute'];source=P/'complete.json'
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);r=execute(source,hashlib.sha256(source.read_bytes()).hexdigest(),p,'restored.sqlite',writer=lambda f,b:f.write(b[:-1]))
   self.assertEqual(r['state'],'integrity_mismatch');self.assertEqual(list(p.iterdir()),[])
