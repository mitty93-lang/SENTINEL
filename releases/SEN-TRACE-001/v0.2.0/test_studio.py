import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from studio import Studio,init,sha,states
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"review.sqlite";init(self.db);self.s=Studio(self.db);self.s.create("BOOK")
    self.a=ROOT/"draft.json";self.b=ROOT/"revised.json";self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),0)
 def add(self):return self.s.ingest("BOOK",self.b,sha(self.b.read_bytes()),1)
 def test_states(self):
    self.assertEqual(self.s.show("BOOK",1)["requirement_states"],{"BOOK-CAPTIONS":"no_test","BOOK-INDEX":"has_failure","BOOK-TITLE":"all_recorded_pass"})
    self.add();self.assertEqual(self.s.show("BOOK",2)["requirement_states"]["BOOK-CAPTIONS"],"awaiting_evidence")
 def test_delta(self):
    self.add();r=self.s.compare("BOOK",1,2);d=r["delta"]
    self.assertEqual(d["added_requirements"],["BOOK-CREDITS"]);self.assertEqual(d["removed_tests"],["EXTRA-NOTE"])
    self.assertEqual(d["added_links"],[["BOOK-CAPTIONS","CAPTION-REVIEW"]]);self.assertEqual(d["test_record_changes"][0]["test_id"],"INDEX-REVIEW")
    self.assertEqual(d["requirement_state_changes"],[{"requirement_id":"BOOK-CAPTIONS","before":"no_test","after":"awaiting_evidence"},{"requirement_id":"BOOK-INDEX","before":"has_failure","after":"all_recorded_pass"}])
 def test_archive(self):
    self.add();r=self.s.compare("BOOK",1,2);h=r["receipt_sha256"];p=self.p/"report.zip"
    self.s.export("BOOK",1,2,h,p);self.assertTrue(self.s.verify("BOOK",1,2,h,p)["verified"])
    self.s.export("BOOK",1,2,h,self.p/"second.zip");self.assertEqual(p.read_bytes(),(self.p/"second.zip").read_bytes())
    with zipfile.ZipFile(p) as z:
        for l in z.read("SHA256SUMS").decode().splitlines():
            k,n=l.split("  ");self.assertEqual(sha(z.read(n)),k)
        self.assertIn(b"no_test",z.read("matrix.csv"))
    with self.assertRaises(FileExistsError):self.s.export("BOOK",1,2,h,p)
    (self.p/"second.zip").write_bytes(b"altered")
    with self.assertRaises(ValueError):self.s.verify("BOOK",1,2,h,self.p/"second.zip")
 def test_historical_packet(self):
    self.add();h=self.s.compare("BOOK",1,2)["receipt_sha256"];self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),2)
    self.assertEqual(Studio(self.db).compare("BOOK",1,2)["receipt_sha256"],h)
 def test_revision_reject(self):
    for v,pin in [(False,sha(self.b.read_bytes())),(0,sha(self.b.read_bytes())),(1,None),(1,"0"*64)]:
        with self.assertRaises(ValueError):self.s.ingest("BOOK",self.b,pin,v)
    with self.assertRaises(ValueError):self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),1)
    self.assertEqual(len(self.s.summary("BOOK")["revisions"]),1)
 def test_invalid_links(self):
    d=json.loads(self.b.read_bytes());d["links"].append({"requirement_id":"UNDECLARED","test_id":"TITLE-REVIEW"});p=self.p/"bad.json";p.write_text(json.dumps(d))
    with self.assertRaises(ValueError):self.s.ingest("BOOK",p,sha(p.read_bytes()),1)
 def test_corrupt_parent(self):
    self.add()
    with sqlite3.connect(self.db) as c:c.execute("UPDATE snapshots SET parent_pin='bad' WHERE rev=2")
    with self.assertRaises(ValueError):self.s.compare("BOOK",1,2)
 def test_corrupt_matrix(self):
    with sqlite3.connect(self.db) as c:c.execute("UPDATE snapshots SET result=?",(b"{}",))
    with self.assertRaises(ValueError):self.s.show("BOOK",1)
 def test_duplicate_json(self):
    p=self.p/"bad.json";p.write_text('{"project":"BOOK","project":"OTHER"}')
    r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"summary",str(p)],capture_output=True)
    self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_deleted_head_no_reuse(self):
    self.add();self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),2)
    self.assertEqual(self.s.summary("BOOK")["head_revision"],3)
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM snapshots WHERE rev=3")
    for action in (lambda:self.s.summary("BOOK"),lambda:self.s.list(),lambda:self.s.show("BOOK",1),lambda:self.s.compare("BOOK",1,2),lambda:self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),2),lambda:self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),3)):
        with self.assertRaises(ValueError):action()
    with sqlite3.connect(self.db) as c:
        self.assertEqual(c.execute("SELECT head FROM projects WHERE id='BOOK'").fetchone()[0],3)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0],2)
 def test_wrong_inventory_pin(self):
    self.add()
    with sqlite3.connect(self.db) as c:c.execute("UPDATE projects SET inventory_pin=? WHERE id='BOOK'",("0"*64,))
    for action in (lambda:self.s.list(),lambda:self.s.summary("BOOK"),lambda:self.s.show("BOOK",1),lambda:self.s.compare("BOOK",1,2),lambda:self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),2)):
        with self.assertRaises(ValueError):action()
 def test_unpinned_empty_prior_database(self):
    prior=self.p/"prior.sqlite"
    with sqlite3.connect(prior) as c:c.execute("CREATE TABLE projects(id TEXT PRIMARY KEY)")
    s=Studio(prior)
    for action in (lambda:s.list(),lambda:s.create("BOOK"),lambda:s.summary("BOOK")):
        with self.assertRaises(ValueError):action()
 def test_distinct_project(self):
    self.s.create("OTHER");self.assertEqual(self.s.list()["projects"],[{"project":"BOOK","revisions":1},{"project":"OTHER","revisions":0}])
if __name__=="__main__":unittest.main()
