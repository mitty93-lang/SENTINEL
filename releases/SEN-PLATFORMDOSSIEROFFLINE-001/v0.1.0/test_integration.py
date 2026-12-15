import hashlib,json,pathlib,sys,subprocess,tempfile,unittest
P=pathlib.Path(__file__).resolve().parent
def pin(f):return hashlib.sha256(f.read_bytes()).hexdigest()
class Integrated(unittest.TestCase):
 def setup(self):
    t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);w=pathlib.Path(t.name)
    subprocess.run([sys.executable,str(P/'make_review_fixtures.py')],cwd=w,check=True);return w/'review-fixture'
 def invoke(self,p,rc,wrong=False):
    a,b=p/'manifest.json',p/'routing.json'
    cmd=[sys.executable,'-I',str(P/'tool.py'),str(a),str(b),'--manifest-sha256','0'*64 if wrong else pin(a),'--routing-sha256',pin(b)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,rc,r.stdout+r.stderr)
    return None if rc==2 else json.loads(r.stdout)
 def test_official_schema_fixture(self):
    out=self.invoke(self.setup(),0);self.assertEqual(out['source_states'],{'enabled':4})
    self.assertFalse(out['review_queue']);self.assertNotIn('synthetic-machine',json.dumps(out))
 def test_failed_source_and_stale(self):
    p=self.setup();m=p/'manifest.json';d=json.loads(m.read_text());v=p/'volume.json'
    payload=json.loads(v.read_bytes());payload['volumes'][1]['ProtectionStatus']='Off';v.write_text(json.dumps(payload))
    for r in d['sources']:
      if r['kind']=='bitlocker':r['sha256']=pin(v)
      if r['kind']=='deviceguard':r['observed_utc']='2026-12-12T17:00:00Z'
    m.write_text(json.dumps(d));out=self.invoke(p,1)
    self.assertEqual([(x['control'],x['owner'],x['state']) for x in out['review_queue']],
                    [('bitlocker','review-bitlocker','disabled'),('deviceguard','review-deviceguard','stale')])
 def test_wrong_pin(self):self.invoke(self.setup(),2,wrong=True)
 def test_corrupt_digest(self):
    p=self.setup();(p/'boot.txt').write_text('False');out=self.invoke(p,1)
    self.assertEqual(out['controls']['secureboot']['reason'],'digest_mismatch')
 def test_audit_conflict(self):
    p=self.setup();f=p/'audit.csv';a=f.read_bytes()
    f.write_bytes(a+a.splitlines(keepends=True)[1].replace(b'synthetic-machine',b'other-private-name'))
    m=p/'manifest.json';d=json.loads(m.read_text());next(r for r in d['sources'] if r['kind']=='audit')['sha256']=pin(f);m.write_text(json.dumps(d))
    out=self.invoke(p,1);self.assertEqual(out['controls']['audit']['state'],'conflicting');self.assertNotIn('other-private-name',json.dumps(out))
