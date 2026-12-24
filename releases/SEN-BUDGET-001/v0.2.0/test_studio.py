import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from studio import Studio,init,sha,analyze
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"book.db";init(self.db);self.s=Studio(self.db);self.s.create("classroom-book");self.a=ROOT/"example.json";self.b=ROOT/"revised.json";self.s.ingest("classroom-book",self.a,sha(self.a.read_bytes()),0)
 def add(self):self.s.ingest("classroom-book",self.b,sha(self.b.read_bytes()),1)
 def test_independent_oracle(self):
    for source in (self.a,self.b):
      d=json.loads(source.read_bytes());r=analyze(source.read_bytes())
      for x in r["results"]:
        total=x["budget_tokens"]; expected=set()
        for mask in range(1<<len(d["cells"])):
            if any(c["fixed"] and not(mask>>i&1) for i,c in enumerate(d["cells"])):continue
            selected=[c for i,c in enumerate(d["cells"]) if mask>>i&1];n=sum(c["tokens"] for c in selected)
            if n<=total:expected.add((n,tuple(sorted(c["id"] for c in selected))))
        self.assertEqual({(x["tokens"],tuple(x["cells"])) for x in x["feasible_subsets"]},expected);self.assertEqual(x["subset_count"],len(expected));self.assertEqual(x["status"],"has_subsets" if expected else "no_subsets")
 def test_restrictions(self):
    d=json.loads(self.a.read_bytes())
    for k in ("benefit","minutes","risk"):
        x=json.loads(self.a.read_bytes());x["cells"][0][k]=1
        with self.assertRaises(ValueError):analyze(json.dumps(x).encode())
    d["cells"][0]["id"]="actual-task"
    with self.assertRaises(ValueError):analyze(json.dumps(d).encode())
    d=json.loads(self.a.read_bytes());d["budgets"]=[13]
    with self.assertRaises(ValueError):analyze(json.dumps(d).encode())
 def test_choice_and_stale(self):
    self.s.choose("classroom-book",1,5,"classroom-choice",0)
    for n,b in [(0,3),(1,1),(1,7),(True,3),(1,False)]:
        with self.assertRaises(ValueError):self.s.choose("classroom-book",1,b,"classroom-choice",n)
    self.s.choose("classroom-book",1,3,"classroom-revised",1);self.assertEqual(self.s.show("classroom-book",1)["selected_budget"],3)
 def test_historical(self):
    self.s.choose("classroom-book",1,5,"classroom-choice",0);r=self.s.show("classroom-book",1);p=self.p/"old.zip";self.s.export("classroom-book",1,r["receipt_sha256"],p)
    with zipfile.ZipFile(p) as z:
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ");self.assertEqual(sha(z.read(n)),h)
        self.assertIn(b"no_subsets",z.read("scenarios.csv"))
    self.add();self.assertIsNone(self.s.show("classroom-book",2)["selected_budget"]);self.assertTrue(self.s.verify("classroom-book",1,r["receipt_sha256"],p)["verified"])
    with self.assertRaises(ValueError):self.s.choose("classroom-book",1,3,"classroom-choice",1)
    self.s.export("classroom-book",1,r["receipt_sha256"],self.p/"same.zip");self.assertEqual(p.read_bytes(),(self.p/"same.zip").read_bytes())
    with self.assertRaises(FileExistsError):self.s.export("classroom-book",1,r["receipt_sha256"],p)
    (self.p/"same.zip").write_bytes(b"bad")
    with self.assertRaises(ValueError):self.s.verify("classroom-book",1,r["receipt_sha256"],self.p/"same.zip")
 def test_wrong_pin(self):
    for h,n in [(None,1),("0"*64,1),(sha(self.b.read_bytes()),0),(sha(self.b.read_bytes()),True)]:
        with self.assertRaises(ValueError):self.s.ingest("classroom-book",self.b,h,n)
 def test_duplicate_budget(self):
    d=json.loads(self.a.read_bytes());d["budgets"]=[10,10]
    with self.assertRaises(ValueError):analyze(json.dumps(d).encode())
 def test_deleted_snapshot(self):
    self.add()
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM snapshots WHERE rev=2")
    with self.assertRaises(ValueError):self.s.list()
 def test_deleted_choice(self):
    self.s.choose("classroom-book",1,5,"classroom-choice",0)
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM choices")
    with self.assertRaises(ValueError):self.s.show("classroom-book",1)
 def test_workspace_deletion(self):
    self.s.create("classroom-other")
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM projects WHERE id='classroom-book'")
    with self.assertRaises(ValueError):self.s.list()
    with self.assertRaises(ValueError):self.s.create("classroom-book")
 def test_storage_type(self):
    with sqlite3.connect(self.db) as c:c.execute("UPDATE snapshots SET source='bad'")
    p=self.p/"action.json";p.write_text('{"project":"classroom-book"}')
    r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"summary",str(p)],capture_output=True)
    self.assertEqual(r.returncode,2);self.assertFalse(r.stdout);self.assertNotIn(b"Traceback",r.stderr)
 def test_empty_prior_schema(self):
    p=self.p/"old.db"
    with sqlite3.connect(p) as c:c.execute("CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER,inventory TEXT)")
    with self.assertRaises(ValueError):Studio(p).list()
 def test_duplicate_json(self):
    with self.assertRaises(ValueError):analyze(b'{"schema":"sentinel.classroom-token-worksheet.v1","budgets":[],"budgets":[],"cells":[]}')
if __name__=="__main__":unittest.main()
