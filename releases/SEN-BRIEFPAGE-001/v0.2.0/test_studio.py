import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from studio import Studio,init,sha
from legacy.tool import reconcile,render
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"book.db";init(self.db);self.s=Studio(self.db);self.s.create("book");self.a=ROOT/"draft.json";self.b=ROOT/"revised.json";self.s.ingest("book",self.a,sha(self.a.read_bytes()),0)
 def add(self):self.s.ingest("book",self.b,sha(self.b.read_bytes()),1)
 def test_native_exact(self):
    title,g=reconcile(json.loads(self.a.read_bytes()));r,p=self.s.report("book",1,"summary")
    self.assertEqual(p,render(title,g,sha(self.a.read_bytes()),True).encode());self.assertEqual(r["summary"]["total"],{"pass":1,"follow_up":1,"not_applicable":1,"unassessed":1})
 def test_scope(self):
    a,p=self.s.report("book",1,"summary");b,q=self.s.report("book",1,"detail")
    for x in ("cover-private","fictional-note-a","Cover approved"):
        self.assertNotIn(x.encode(),p);self.assertNotIn(x,json.dumps(a));self.assertIn(x.encode(),q);self.assertIn(x,json.dumps(b))
 def test_deltas(self):
    self.add();r=self.s.show("book",2,"summary",1)
    self.assertEqual(r["delta"]["total"],{"pass":1,"follow_up":0,"not_applicable":0,"unassessed":-1})
 def test_view_bound_and_historical(self):
    r=self.s.show("book",1);p=self.p/"summary.zip";self.s.export("book",1,"summary",None,r["receipt_sha256"],p)
    with zipfile.ZipFile(p) as z:
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ");self.assertEqual(sha(z.read(n)),h)
        for name in ("report.json","summary.csv","briefing.html"):
            for x in (b"cover-private",b"fictional-note-a",b"Cover approved"):self.assertNotIn(x,z.read(name))
    with self.assertRaises(ValueError):self.s.export("book",1,"detail",None,r["receipt_sha256"],self.p/"bad.zip")
    self.add();self.assertTrue(self.s.verify("book",1,"summary",None,r["receipt_sha256"],p)["verified"])
    self.s.export("book",1,"summary",None,r["receipt_sha256"],self.p/"same.zip");self.assertEqual(p.read_bytes(),(self.p/"same.zip").read_bytes())
    with self.assertRaises(FileExistsError):self.s.export("book",1,"summary",None,r["receipt_sha256"],p)
    (self.p/"same.zip").write_bytes(b"tampered")
    with self.assertRaises(ValueError):self.s.verify("book",1,"summary",None,r["receipt_sha256"],self.p/"same.zip")
 def test_invalid_pin(self):
    for h,n in [(None,1),("0"*64,1),(sha(self.b.read_bytes()),0),(sha(self.b.read_bytes()),True)]:
        with self.assertRaises(ValueError):self.s.ingest("book",self.b,h,n)
    with self.assertRaises(ValueError):self.s.ingest("book",self.a,sha(self.a.read_bytes()),1)
 def test_formula_area_rejected(self):
    d=json.loads(self.a.read_bytes());d["checks"][0]["area"]=" =SUM(1,2)";p=self.p/"bad.json";p.write_text(json.dumps(d))
    with self.assertRaises(ValueError):self.s.ingest("book",p,sha(p.read_bytes()),1)
 def test_invalid_outcome(self):
    d=json.loads(self.a.read_bytes());d["outcomes"].append({"check":"unknown","state":"pass","evidence":"none"});p=self.p/"bad.json";p.write_text(json.dumps(d))
    with self.assertRaises(ValueError):self.s.ingest("book",p,sha(p.read_bytes()),1)
 def test_deleted_head(self):
    self.add()
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM snapshots WHERE revision=2")
    for f in (lambda:self.s.list(),lambda:self.s.summary("book"),lambda:self.s.show("book",1),lambda:self.s.ingest("book",self.b,sha(self.b.read_bytes()),1)):
        with self.assertRaises(ValueError):f()
 def test_storage_type_reject(self):
    with sqlite3.connect(self.db) as c:c.execute("UPDATE snapshots SET source='bad'")
    a=self.p/"args.json";a.write_text('{"project":"book"}')
    p=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"summary",str(a)],capture_output=True)
    self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertNotIn(b"Traceback",p.stderr)
 def test_inventory_reject(self):
    with sqlite3.connect(self.db) as c:c.execute("UPDATE projects SET inventory=?",("0"*64,))
    with self.assertRaises(ValueError):self.s.list()
 def test_duplicate_keys(self):
    p=self.p/"bad.json";p.write_text('{"project":"book","project":"bad"}')
    r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"summary",str(p)],capture_output=True);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_workspace_deleted_project_orphan_or_coherent(self):
    self.s.create("other");self.s.ingest("other",self.a,sha(self.a.read_bytes()),0)
    h=self.s.show("other",1)["receipt_sha256"];old=self.p/"old.zip";self.s.export("other",1,"summary",None,h,old);prior=old.read_bytes()
    cases=[("list",{}),("create",{"project":"book"}),("create",{"project":"new"}),("summary",{"project":"other"}),
           ("ingest",{"project":"other","source":str(self.b),"sha256":sha(self.b.read_bytes()),"expected_revision":1}),
           ("show",{"project":"other","revision":1}),
           ("export",{"project":"other","revision":1,"view":"summary","previous":None,"expected_receipt_sha256":h,"output":str(self.p/"wrong.zip")}),
           ("verify",{"project":"other","revision":1,"view":"summary","previous":None,"expected_receipt_sha256":h,"archive":str(old)})]
    for i,whole in enumerate((False,True)):
        path=self.p/f"corrupt-{i}.db"
        with sqlite3.connect(self.db) as c,sqlite3.connect(path) as target:c.backup(target)
        with sqlite3.connect(path) as c:
            if whole:c.execute("DELETE FROM snapshots WHERE project='book'")
            c.execute("DELETE FROM projects WHERE id='book'")
            before={table:c.execute("SELECT * FROM "+table+" ORDER BY 1,2").fetchall() for table in ("projects","snapshots","workspace_seal")}
        for action,payload in cases:
            arg=self.p/"action.json";arg.write_text(json.dumps(payload))
            r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(path),action,str(arg)],capture_output=True)
            self.assertEqual(r.returncode,2,(whole,action,r.stderr));self.assertFalse(r.stdout);self.assertNotIn(b"Traceback",r.stderr)
            self.assertFalse((self.p/"wrong.zip").exists());self.assertEqual(old.read_bytes(),prior)
            with sqlite3.connect(path) as c:
                self.assertEqual({table:c.execute("SELECT * FROM "+table+" ORDER BY 1,2").fetchall() for table in ("projects","snapshots","workspace_seal")},before)
 def test_unpinned_workspace_reject(self):
    path=self.p/"old.db"
    with sqlite3.connect(path) as c:c.execute("CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER,inventory TEXT)")
    with self.assertRaises(ValueError):Studio(path).list()
    with self.assertRaises(ValueError):Studio(path).create("book")
 def test_project_separation(self):
    self.s.create("other");self.assertEqual(self.s.list()["projects"],[{"project":"book","head":1},{"project":"other","head":0}])
if __name__=="__main__":unittest.main()
