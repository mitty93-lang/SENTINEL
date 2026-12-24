import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from desk import Desk,init,sha,wire
ROOT=Path(__file__).resolve().parent
class TestDesk(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"review.sqlite";init(self.db);self.d=Desk(self.db)
    self.policy=ROOT/"policy.json";self.draft=ROOT/"draft.json";self.revised=ROOT/"revised.json"
    self.d.create("fictional-book",self.policy,sha(self.policy.read_bytes()));self.s=self.d.submit("fictional-book",self.draft,sha(self.draft.read_bytes()),0)
 def mark(self,rev=1):
    report=self.d.show("fictional-book")["history"][-1]
    for f in report["findings"]["findings"]: self.d.review("fictional-book",rev,f["id"],"confirmed" if f["status"]=="passed" else "recorded_gap","fictional local review note",0)
 def test_native_summary(self):
    self.assertEqual(self.s["findings"]["counts"],{"passed":1,"failed":1,"type_mismatch":1,"missing_evidence":1})
 def test_complete_journey(self):
    self.mark();r=self.d.show("fictional-book");self.assertTrue(r["history"][-1]["review_complete"]);out=self.p/"report.zip"; self.d.export("fictional-book",out,r["receipt_sha256"])
    with zipfile.ZipFile(out) as z:
        self.assertEqual(set(z.namelist()),{"report.json","findings.csv","report.html","SHA256SUMS"})
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ");self.assertEqual(sha(z.read(n)),h)
        self.assertNotIn(b"fictional local review note",z.read("report.json"));self.assertNotIn(b'"expected"',z.read("report.json"));self.assertNotIn(b'"none"',z.read("report.json"))
    self.d.export("fictional-book",self.p/"other.zip",r["receipt_sha256"]);self.assertEqual(out.read_bytes(),(self.p/"other.zip").read_bytes())
    self.assertTrue(self.d.verify("fictional-book",out,r["receipt_sha256"])["verified"])
    (self.p/"other.zip").write_bytes(b"altered")
    with self.assertRaises(ValueError):self.d.verify("fictional-book",self.p/"other.zip",r["receipt_sha256"])
    with self.assertRaises(FileExistsError):self.d.export("fictional-book",out,r["receipt_sha256"])
    self.d.submit("fictional-book",self.revised,sha(self.revised.read_bytes()),1);r2=Desk(self.db).show("fictional-book");self.assertEqual(r2["history"][0],r["history"][0]);self.assertFalse(r2["history"][-1]["review_complete"])
    with self.assertRaises(ValueError):self.d.export("fictional-book",self.p/"stale.zip",r["receipt_sha256"])
    with self.assertRaises(ValueError):self.d.review("fictional-book",1,"DOC-01","confirmed","old",1)
    self.mark(2);self.assertTrue(self.d.show("fictional-book")["history"][-1]["findings"]["passed"])
 def test_wrong_pin_and_stale(self):
    with self.assertRaises(ValueError):self.d.submit("fictional-book",self.revised,"0"*64,1)
    with self.assertRaises(ValueError):self.d.submit("fictional-book",self.revised,None,1)
    with self.assertRaises(ValueError):self.d.create("nullpin",self.policy,None)
    with self.assertRaises(ValueError):self.d.submit("fictional-book",self.revised,sha(self.revised.read_bytes()),0)
    with self.assertRaises(ValueError):self.d.submit("fictional-book",self.draft,sha(self.draft.read_bytes()),1)
    self.assertEqual(self.d.show("fictional-book")["current_revision"],1)
 def test_wrong_disposition_and_cas(self):
    with self.assertRaises(ValueError):self.d.review("fictional-book",1,"DOC-02","confirmed","wrong",0)
    with self.assertRaises(ValueError):self.d.review("fictional-book",True,"DOC-01","confirmed","wrong",0)
    self.d.review("fictional-book",1,"DOC-01","confirmed","first",0)
    with self.assertRaises(ValueError):self.d.review("fictional-book",1,"DOC-01","confirmed","stale",0)
    self.d.review("fictional-book",1,"DOC-01","confirmed","second",1)
    with self.assertRaises(ValueError):self.d.export("fictional-book",self.p/"review.zip",self.d.show("fictional-book")["receipt_sha256"])
 def test_duplicate_json_cli(self):
    x=self.p/"action.json";x.write_text('{"case":"fictional-book","case":"bad"}')
    r=subprocess.run([sys.executable,str(ROOT/"desk.py"),str(self.db),"show",str(x)],capture_output=True);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_corrupt_snapshot(self):
    with sqlite3.connect(self.db) as c:c.execute("UPDATE snapshots SET findings=?",(b"{}",))
    with self.assertRaises(ValueError):self.d.show("fictional-book")
 def test_corrupt_review(self):
    self.mark()
    with sqlite3.connect(self.db) as c:c.execute("UPDATE reviews SET decision='confirmed' WHERE control='DOC-02'")
    with self.assertRaises(ValueError):self.d.show("fictional-book")
 def test_multiple_case(self):
    self.d.create("other",self.policy,sha(self.policy.read_bytes()))
    self.assertEqual(self.d.list(),{"cases":[{"case":"fictional-book","revision":1},{"case":"other","revision":0}]})
    self.assertEqual(self.d.show("other")["history"],[])
 def test_input_bounds(self):
    p=self.p/"extra.json";p.write_bytes(b'{"editorial-approved":true,"editorial-approved":false}')
    with self.assertRaises(ValueError):self.d.submit("fictional-book",p,sha(p.read_bytes()),1)
    self.assertEqual(self.d.show("fictional-book")["current_revision"],1)
if __name__=="__main__":unittest.main()
