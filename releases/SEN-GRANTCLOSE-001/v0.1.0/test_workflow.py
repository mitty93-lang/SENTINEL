# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy, hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path
P={"campaign":"CAM-09","cutoff":"2026-12-15T18:00:00Z","max_age":86400,"scopes":[
{"scope":"SCOPE-A","owner":"OWNER-A","required":[["ID-17","READ"]],"forbidden":[["ID-19","ADMIN"]]},
{"scope":"SCOPE-B","owner":"OWNER-B","required":[],"forbidden":[]}]}
B={"campaign":P["campaign"],"observed":"2026-12-15T12:00:00Z","scopes":[
{"scope":"SCOPE-A","complete":True,"grants":[["ID-19","ADMIN"],["ID-45","READ"]]},
{"scope":"SCOPE-B","complete":True,"grants":[]}]}
A={"campaign":P["campaign"],"observed":"2026-12-15T17:00:00Z","scopes":[
{"scope":"SCOPE-A","complete":True,"grants":[["ID-17","READ"]]},
{"scope":"SCOPE-B","complete":True,"grants":[]}]}
ENTRY=Path(__file__).resolve().with_name("grantclose.py")
class Workflow(unittest.TestCase):
 def run_case(self,p=P,b=B,a=A,tamper=False):
  with tempfile.TemporaryDirectory() as d:
   argv=[sys.executable,str(ENTRY)]
   for key,data in zip(("policy","before","after"),(p,b,a)):
    path=Path(d)/key
    raw=json.dumps(data).encode()
    path.write_bytes(raw+(b" " if tamper and key=="after" else b""))
    argv.extend(("--"+key,str(path),"--"+key+"-sha256",hashlib.sha256(raw).hexdigest()))
   return subprocess.run(argv,cwd=d,capture_output=True,text=True,check=False)
 def test_closure(self):
  r=self.run_case()
  self.assertEqual(r.returncode,0,r.stderr)
  self.assertEqual([(x["issue"],x["disposition"]) for x in json.loads(r.stdout)["scopes"][0]["issues"]],[("forbidden","closed"),("missing_required","closed"),("undeclared","closed")])
 def test_missing_is_not_closed(self):
  a=copy.deepcopy(A); a["scopes"].pop(0)
  r=self.run_case(a=a); d=json.loads(r.stdout)
  self.assertEqual(r.returncode,1)
  self.assertEqual({x["disposition"] for x in d["scopes"][0]["issues"]},{"unverified"})
 def test_partial_is_not_closed(self):
  a=copy.deepcopy(A); a["scopes"][0]["complete"]=False
  self.assertEqual(self.run_case(a=a).returncode,1)
 def test_expanded_access(self):
  a=copy.deepcopy(A); a["scopes"][1]["grants"]=[["ID-79","EDIT"]]
  r=self.run_case(a=a)
  self.assertEqual(r.returncode,1)
  self.assertEqual(json.loads(r.stdout)["scopes"][1]["issues"][0]["disposition"],"new")
 def test_tamper(self):
  self.assertEqual(self.run_case(tamper=True).returncode,2)
 def test_wrong_campaign(self):
  a=copy.deepcopy(A); a["campaign"]="OTHER-00"
  self.assertEqual(self.run_case(a=a).returncode,2)
 def test_stale_baseline(self):
  b=copy.deepcopy(B); b["observed"]="2026-12-13T17:00:00Z"
  r=self.run_case(b=b)
  self.assertEqual(r.returncode,1)
  self.assertEqual(json.loads(r.stdout)["scopes"][0]["before"],"stale")
 def test_duplicate_grant(self):
  a=copy.deepcopy(A); a["scopes"][0]["grants"]*=2
  self.assertEqual(self.run_case(a=a).returncode,2)
if __name__=="__main__": unittest.main()
