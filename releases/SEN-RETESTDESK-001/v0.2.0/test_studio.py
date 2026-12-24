import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from studio import Studio,init,sha
ROOT=Path(__file__).resolve().parent
CUT="2026-12-06T18:00:00Z"
class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"follow.sqlite";init(self.db);self.s=Studio(self.db);self.s.create("book");self.events=json.loads((ROOT/"example.json").read_bytes())
 def add(self,n): 
    e=self.events[n];getattr(self.s,"plan" if e["kind"]=="plan" else "record")("book",n,e["record"])
 def to(self,n):
    for i in range(n):self.add(i)
 def test_original_pass_loses_current(self):
    self.to(4);r=self.s.report("book",4,CUT)["native_report"];a,b=r["plans"]
    self.assertEqual(a["status"],"overdue");self.assertEqual(a["excluded"],[{"reason":"different_revision","result":"old-pass"}]);self.assertEqual(b["status"],"overdue")
 def test_late_conflict(self):
    self.to(7);a,b=self.s.report("book",7,CUT)["native_report"]["plans"];self.assertEqual(a["status"],"verified_record");self.assertTrue(a["recorded_late"]);self.assertEqual(b["status"],"conflicting")
 def test_later_record_resolves(self):
    self.to(8);self.assertEqual(self.s.report("book",8,"2026-12-07T12:00:00Z")["native_report"]["status"],"pass")
    self.assertEqual(self.s.report("book",8,CUT)["native_report"]["plans"][1]["status"],"conflicting")
 def test_archive(self):
    self.to(7);h=self.s.report("book",7,CUT)["receipt_sha256"];p=self.p/"result.zip";self.s.export("book",7,CUT,h,p)
    with zipfile.ZipFile(p) as z:
        for l in z.read("SHA256SUMS").decode().splitlines():
            k,n=l.split("  ");self.assertEqual(sha(z.read(n)),k)
        self.assertIn(b"conflicting",z.read("summary.csv"))
    self.add(7);self.assertTrue(self.s.verify("book",7,CUT,h,p)["verified"])
    self.s.export("book",7,CUT,h,self.p/"same.zip");self.assertEqual(p.read_bytes(),(self.p/"same.zip").read_bytes())
    with self.assertRaises(FileExistsError):self.s.export("book",7,CUT,h,p)
    (self.p/"same.zip").write_bytes(b"bad")
    with self.assertRaises(ValueError):self.s.verify("book",7,CUT,h,self.p/"same.zip")
 def test_revision_reuse(self):
    self.to(3)
    with self.assertRaises(ValueError):self.s.plan("book",3,self.events[0]["record"])
    with self.assertRaises(ValueError):self.s.record("book",True,self.events[1]["record"])
    self.assertEqual(self.s.journal("book")["head"],3)
 def test_result_unknown(self):
    self.to(1);x=dict(self.events[1]["record"],revision="unseen")
    with self.assertRaises(ValueError):self.s.record("book",1,x)
 def test_corrupt_tail(self):
    self.to(3)
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM events WHERE seq=3")
    for a in (lambda:self.s.list(),lambda:self.s.journal("book"),lambda:self.s.report("book",2,CUT),lambda:self.s.plan("book",2,self.events[2]["record"])):
        with self.assertRaises(ValueError):a()
 def test_corrupt_inventory(self):
    self.to(1)
    with sqlite3.connect(self.db) as c:c.execute("UPDATE projects SET inventory=?",("0"*64,))
    with self.assertRaises(ValueError):self.s.list()
 def test_duplicate_json(self):
    p=self.p/"bad.json";p.write_text('{"project":"book","project":"bad"}')
    r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"journal",str(p)],capture_output=True);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_due_boundary(self):
    self.to(4);r=self.s.report("book",4,"2026-12-05T17:00:00Z")["native_report"];self.assertEqual(r["plans"][0]["status"],"awaiting")
 def test_empty_prior_schema(self):
    p=self.p/"old.db"
    with sqlite3.connect(p) as c:c.execute("CREATE TABLE projects(id TEXT PRIMARY KEY)")
    with self.assertRaises(ValueError):Studio(p).list()
 def test_malformed_storage_cli_all_surfaces(self):
    self.to(3)
    good=self.s.report("book",3,CUT)["receipt_sha256"]
    old=self.p/"good.zip";self.s.export("book",3,CUT,good,old);original=old.read_bytes()
    cases=[("list",{}),("journal",{"project":"book"}),("report",{"project":"book","sequence":3,"as_of":CUT}),
           ("plan",{"project":"book","expected_sequence":3,"record":self.events[3]["record"]}),
           ("record",{"project":"book","expected_sequence":3,"record":self.events[4]["record"]}),
           ("export",{"project":"book","sequence":3,"as_of":CUT,"expected_receipt_sha256":good,"output":str(self.p/"wrong.zip")}),
           ("verify",{"project":"book","sequence":3,"as_of":CUT,"expected_receipt_sha256":good,"archive":str(old)})]
    for i,bad in enumerate(("{}".encode().decode(),b"not-json",b"{ }")):
        dbp=self.p/f"corrupt-{i}.db"
        with sqlite3.connect(self.db) as c,sqlite3.connect(dbp) as out:c.backup(out)
        with sqlite3.connect(dbp) as c:
            c.execute("UPDATE events SET body=? WHERE seq=2",(bad,))
            before=c.execute("SELECT seq,typeof(body),body FROM events ORDER BY seq").fetchall()
            head=c.execute("SELECT head,inventory FROM projects").fetchall()
        for action,payload in cases:
            arg=self.p/"action.json";arg.write_text(json.dumps(payload))
            r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(dbp),action,str(arg)],capture_output=True)
            self.assertEqual(r.returncode,2,(bad,action,r.stderr));self.assertFalse(r.stdout);self.assertNotIn(b"Traceback",r.stderr)
            self.assertFalse((self.p/"wrong.zip").exists());self.assertEqual(old.read_bytes(),original)
            with sqlite3.connect(dbp) as c:
                self.assertEqual(c.execute("SELECT seq,typeof(body),body FROM events ORDER BY seq").fetchall(),before)
                self.assertEqual(c.execute("SELECT head,inventory FROM projects").fetchall(),head)
 def test_project_separation(self):
    self.to(1);self.s.create("another");self.assertEqual(self.s.list()["projects"],[{"project":"another","head":0},{"project":"book","head":1}])
if __name__=="__main__":unittest.main()
