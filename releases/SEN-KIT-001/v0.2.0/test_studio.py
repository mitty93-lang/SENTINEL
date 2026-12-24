import unittest,tempfile,subprocess,sys,json,zipfile,hashlib,io
from pathlib import Path
import studio as s
class Test(unittest.TestCase):
 def setUp(self):
  self.ctx=tempfile.TemporaryDirectory();self.addCleanup(self.ctx.cleanup);self.d=Path(self.ctx.name);self.w=self.d/'workspace.json';s.initialize(self.w)
  self.a={'worksheets':['capitalization','punctuation','ordering'],'layout':'spacious'}
  self.b={'worksheets':['ordering','spelling'],'layout':'compact'}
 def test_revision_chain_and_multiple_classrooms(self):
  x=s.add(self.w,'classroom-blue',self.a,0);y=s.add(self.w,'classroom-blue',self.b,1)
  s.add(self.w,'classroom-green',self.a,0);state=s.load(self.w)
  self.assertEqual(y['previous'],x['sha256']);self.assertEqual(s.get(state,'classroom-blue',1),x);self.assertEqual(s.get(state,'classroom-green')['revision'],1)
  self.assertEqual(set(state['projects']),{'classroom-blue','classroom-green'})
 def test_stale_or_identical_no_mutation(self):
  s.add(self.w,'classroom-blue',self.a,0);prior=self.w.read_bytes()
  for data,expected in [(self.b,0),(self.a,1)]:
   with self.assertRaises(ValueError):s.add(self.w,'classroom-blue',data,expected)
   self.assertEqual(self.w.read_bytes(),prior)
 def test_reject_invalid_data(self):
  for v in ({'worksheets':['arbitrary'],'layout':'compact'},{'worksheets':['ordering','ordering'],'layout':'compact'},{'worksheets':['ordering'],'layout':'other'},{'worksheets':['ordering'],'layout':'compact','private':'name'},{'worksheets':[['ordering']],'layout':'compact'}):
   with self.assertRaises(ValueError):s.add(self.w,'classroom-blue',v,0)
  with self.assertRaises(ValueError):s.add(self.w,'../../unsafe',self.a,0)
  self.assertEqual(s.load(self.w),{'projects':{}})
 def test_role_separate_packets_and_historical_reproduction(self):
  s.add(self.w,'classroom-blue',self.a,0);learner=self.d/'learner.zip';teacher=self.d/'teacher.zip'
  s.export_packet(self.w,'classroom-blue',1,'learner',learner);s.export_packet(self.w,'classroom-blue',1,'teacher',teacher)
  with zipfile.ZipFile(learner) as z:
   self.assertEqual(set(z.namelist()),{'packet.html','receipt.json','SHA256SUMS'});data=z.read('packet.html');self.assertNotIn(b'Answer:',data);self.assertNotIn(b'The robin sings.',data);self.assertEqual(json.loads(z.read('receipt.json'))['role'],'learner')
  with zipfile.ZipFile(teacher) as z:self.assertIn(b'The robin sings.',z.read('packet.html'))
  s.add(self.w,'classroom-blue',self.b,1);again=self.d/'again.zip';s.export_packet(self.w,'classroom-blue',1,'learner',again);self.assertEqual(learner.read_bytes(),again.read_bytes())
  with self.assertRaises(ValueError):s.verify_packet(self.w,'classroom-blue',1,'teacher',learner)
  with self.assertRaises(ValueError):s.verify_packet(self.w,'classroom-blue',2,'learner',learner)
  self.assertTrue(s.verify_packet(self.w,'classroom-blue',1,'learner',learner)['verified'])
 def test_exact_restore_without_untrusted_extraction(self):
  s.add(self.w,'classroom-blue',self.a,0);z=self.d/'learner.zip';s.export_packet(self.w,'classroom-blue',1,'learner',z);out=self.d/'recipient'
  self.assertTrue(s.restore_packet(self.w,'classroom-blue',1,'learner',z,out)['restored'])
  with zipfile.ZipFile(z) as q:
   for name in q.namelist():self.assertEqual((out/name).read_bytes(),q.read(name))
  with self.assertRaises(ValueError):s.restore_packet(self.w,'classroom-blue',1,'learner',z,out)
  bad=self.d/'bad.zip';bad.write_bytes(z.read_bytes()+b'tampered')
  with self.assertRaises(ValueError):s.restore_packet(self.w,'classroom-blue',1,'learner',bad,self.d/'bad-output')
  self.assertFalse((self.d/'bad-output').exists())
 def test_workspace_inventory_deletion_detected(self):
  s.add(self.w,'classroom-blue',self.a,0);s.add(self.w,'classroom-blue',self.b,1);s.add(self.w,'classroom-green',self.a,0);raw=self.w.read_bytes()
  for mutation in ('revision','classroom','pin'):
   x=json.loads(raw)
   if mutation=='revision':x['state']['projects']['classroom-blue'].pop()
   elif mutation=='classroom':x['state']['projects'].pop('classroom-green')
   else:x.pop('sha256')
   self.w.write_bytes(s.encode(x))
   for fn in (lambda:s.load(self.w),lambda:s.add(self.w,'classroom-blue',self.b,1),lambda:s.export_packet(self.w,'classroom-blue',1,'learner',self.d/'blocked.zip')):
    with self.assertRaises(ValueError):fn()
   self.assertFalse((self.d/'blocked.zip').exists())
  self.w.write_bytes(raw)
 def test_inner_chain_and_noncanonical_reject(self):
  s.add(self.w,'classroom-blue',self.a,0);s.add(self.w,'classroom-blue',self.b,1);raw=self.w.read_bytes()
  x=json.loads(raw);x['state']['projects']['classroom-blue'][1]['previous']='bad';self.w.write_bytes(s.encode(s.pack_state(x['state'])))
  with self.assertRaises(ValueError):s.load(self.w)
  self.w.write_bytes(raw+b'\n')
  with self.assertRaises(ValueError):s.load(self.w)
 def test_no_overwrite_and_lock_rejection(self):
  raw=self.w.read_bytes()
  with self.assertRaises(ValueError):s.initialize(self.w)
  with s.lock(self.w):
   with self.assertRaises(FileExistsError):s.add(self.w,'classroom-blue',self.a,0)
  self.assertEqual(self.w.read_bytes(),raw)
 def test_strict_utf8_duplicate_json_cli(self):
  path=self.d/'edition.json';cmd=[sys.executable,'-B',str(Path(__file__).with_name('studio.py')),'--workspace',str(self.w),'add','classroom-blue','--edition',str(path),'--expected','0'];raw=self.w.read_bytes()
  for data in (b'{"worksheets":["ordering"],"layout":"compact","layout":"spacious"}',json.dumps(self.a).encode('utf-16'),b'\xff'):
   path.write_bytes(data);r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertEqual(r.returncode,2);self.assertEqual(self.w.read_bytes(),raw)
  path.write_bytes(s.encode(self.a));r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['revision'],1)
 def test_optimized_packager_rejects_modified_manifest_and_source(self):
  import shutil
  source=Path(__file__).parent;target=self.d/'package-source';target.mkdir()
  names=['studio.py','test_studio.py','package.py','demo.py','example.json','revised.json','README.md','PROVENANCE.md','CITATION.cff','LICENSE-SYNTHICSOFT-ATTRIBUTION','SHA256SUMS']
  for n in names:shutil.copyfile(source/n,target/n)
  output=self.d/'candidate.zip'
  cmd=[sys.executable,'-O','-B',str(target/'package.py'),str(output)]
  # Original optimized package succeeds, then modified source and each manifest fault must hold.
  r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertEqual(r.returncode,0);output.unlink()
  manifest=target/'SHA256SUMS';raw=manifest.read_bytes();body=(target/'README.md').read_bytes()
  (target/'README.md').write_bytes(body+b'changed')
  r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertNotEqual(r.returncode,0);self.assertFalse(output.exists())
  (target/'README.md').write_bytes(body)
  for mutant in (raw+raw.splitlines()[0]+b'\n',b'0'*64+b'  ../outside\n'+raw,raw.split(b'\n',1)[1],raw.replace(raw[:64],b'X'*64,1)):
   manifest.write_bytes(mutant);r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertNotEqual(r.returncode,0);self.assertFalse(output.exists())
  manifest.write_bytes(raw);(target/'README.md').unlink();(target/'README.md').symlink_to(source/'README.md')
  r=subprocess.run(cmd,capture_output=True,timeout=5);self.assertNotEqual(r.returncode,0);self.assertFalse(output.exists())
 def test_all_fixed_answers_and_order(self):
  row=s.add(self.w,'classroom-blue',{'worksheets':list(reversed(list(s.EXERCISES))),'layout':'compact'},0);t=s.render('classroom-blue',row,'teacher').decode();l=s.render('classroom-blue',row,'learner').decode()
  self.assertEqual(t.count('Answer:'),8);self.assertEqual(l.count('Response:'),8)
  import html
  positions=[t.index(html.escape(s.EXERCISES[k][1])) for k in row['edition']['worksheets']];self.assertEqual(positions,sorted(positions))
if __name__=='__main__':unittest.main()
