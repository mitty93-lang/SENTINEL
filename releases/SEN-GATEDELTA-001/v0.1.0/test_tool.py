# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
CASE=dict(id="sample-one",category="document-policy")
BASE=dict(case="sample-one",decision="retain",record="baseline-a")
CAND=dict(BASE,record="candidate-a")
APP={"case":"sample-one","from":"retain","to":"archive","starts":"2026-12-01","ends":"2026-12-31","receipt":"approved-one"}
class CLI(unittest.TestCase):
    def run_cli(self,b=(BASE,),c=(CAND,),approval=(),cases=(CASE,),on="2026-12-31",raw=None):
        packet=dict(schema=1,on=on,cases=cases,baseline=b,candidate=c,approvals=approval)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"decisions.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_unchanged(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["counts"]),(0,{"unchanged":1}))
    def test_change_unapproved(self):
        rc,r=self.run_cli(c=(dict(CAND,decision="archive"),))
        self.assertEqual((rc,r["counts"]),(1,{"unapproved-change":1}))
    def test_approval_inclusive(self):
        rc,r=self.run_cli(c=(dict(CAND,decision="archive"),),approval=(APP,))
        self.assertEqual((rc,r["decisions"][0]["approval_receipt"]),(0,"approved-one"))
    def test_approval_wrong_direction(self):
        rc,r=self.run_cli(c=(dict(CAND,decision="manual-review"),),approval=(APP,))
        self.assertEqual((rc,r["counts"]),(1,{"unapproved-change":1}))
    def test_expiry(self):
        rc,r=self.run_cli(c=(dict(CAND,decision="archive"),),approval=(APP,),on="2027-01-01")
        self.assertEqual((rc,r["counts"]),(1,{"unapproved-change":1}))
    def test_no_candidate(self):
        rc,r=self.run_cli(c=()); self.assertEqual((rc,r["counts"]),(1,{"no-candidate":1}))
    def test_no_baseline(self):
        rc,r=self.run_cli(b=()); self.assertEqual((rc,r["counts"]),(1,{"no-baseline":1}))
    def test_no_evidence(self):
        rc,r=self.run_cli(b=(),c=()); self.assertEqual((rc,r["counts"]),(1,{"no-evidence":1}))
    def test_same_case_twice(self):
        self.assertEqual(self.run_cli(b=(BASE,BASE)),(2,None))
    def test_unknown_case(self):
        self.assertEqual(self.run_cli(c=(dict(CAND,case="other"),)),(2,None))
    def test_duplicate_member(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        cases=[dict(CASE,id=f"case-{i}") for i in range(10000)]
        b=[dict(BASE,case=x["id"],record=f"base-{i}") for i,x in enumerate(cases)]
        c=[dict(CAND,case=x["id"],record=f"candidate-{i}") for i,x in enumerate(cases)]
        rc,r=self.run_cli(b=tuple(b),c=tuple(c),cases=tuple(cases))
        self.assertEqual((rc,r["counts"]),(0,{"unchanged":10000}))
