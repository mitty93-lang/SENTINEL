# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(id="finding-a",created="2026-12-01",owner="owner-team")
def ev(n,kind,actor="owner-team",new_owner=None):
    return dict(id=f"event-{n}",finding="finding-a",date="2026-12-05",seq=n,kind=kind,actor=actor,new_owner=new_owner)
READY=ev(1,"ready"); APPROVE=ev(2,"approve","review-team"); CLOSE=ev(3,"close")
class CLI(unittest.TestCase):
    def run_rows(self,*rows,findings=(BASE,),on="2026-12-31",raw=None):
        packet=dict(schema=1,as_of=on,findings=findings,events=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"register.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_valid_out_of_order(self):
        rc,r=self.run_rows(CLOSE,READY,APPROVE)
        self.assertEqual((rc,r["counts"],r["findings"][0]["approval_event"]),(0,{"closed":1},"event-2"))
    def test_self_approval(self):
        rc,r=self.run_rows(READY,dict(APPROVE,actor="owner-team"),CLOSE)
        self.assertEqual((rc,r["findings"][0]["state"],len(r["findings"][0]["issues"])),(1,"ready",2))
    def test_transfer_resets(self):
        rc,r=self.run_rows(READY,APPROVE,ev(3,"transfer",new_owner="other-team"),ev(4,"close","other-team"))
        self.assertEqual((rc,r["findings"][0]["state"],r["findings"][0]["approval_event"]),(1,"open",None))
    def test_reopen_requires_new_approval(self):
        rc,r=self.run_rows(READY,APPROVE,CLOSE,ev(4,"reopen"),ev(5,"ready"))
        self.assertEqual((rc,r["findings"][0]["state"],r["findings"][0]["approval_event"]),(0,"ready",None))
    def test_foreign_transfer(self):
        rc,r=self.run_rows(ev(1,"transfer","other-team","third-team"))
        self.assertEqual((rc,r["findings"][0]["owner"]),(1,"owner-team"))
    def test_future_events_ignored(self):
        rc,r=self.run_rows(READY,APPROVE,CLOSE,on="2026-12-04")
        self.assertEqual((rc,r["counts"]),(0,{"open":1}))
    def test_closed_requires_owner(self):
        rc,r=self.run_rows(READY,APPROVE,dict(CLOSE,actor="review-team"))
        self.assertEqual((rc,r["counts"]),(1,{"approved":1}))
    def test_dupe_sequence(self):
        self.assertEqual(self.run_rows(READY,dict(APPROVE,seq=1)),(2,None))
    def test_wrong_reference(self):
        self.assertEqual(self.run_rows(dict(READY,finding="other")),(2,None))
    def test_invalid_dates(self):
        self.assertEqual(self.run_rows(dict(READY,date="2026-11-30")),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        rows=[dict(BASE,id=f"f-{i}") for i in range(10000)]
        e=[dict(READY,id=f"r-{i}",finding=f"f-{i}") for i in range(10000)]
        rc,r=self.run_rows(*e,findings=rows)
        self.assertEqual((rc,r["counts"]),(0,{"ready":10000}))
