# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
POL=dict(id="cohort-a",max_age_days=10)
RECEIPT=dict(id="review-a",cohort="cohort-a",reviewer="assurance-team",reviewed="2026-12-20",sha256="b"*64,outcome="verified")
class CLI(unittest.TestCase):
    def run_cli(self,*rows,cohorts=(POL,),on="2026-12-30",raw=None):
        data=dict(schema=1,as_of=on,implemented="2026-12-10",sha256="b"*64,implementer="release-team",cohorts=cohorts,receipts=rows)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"review.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def state(self,*rows,**kw):
        rc,r=self.run_cli(*rows,**kw); return rc,r["cohorts"][0]["status"]
    def test_exact_age(self):
        self.assertEqual(self.state(RECEIPT),(0,"verified"))
    def test_stale(self):
        self.assertEqual(self.state(RECEIPT,on="2026-12-31"),(1,"stale"))
    def test_latest_wrong_release(self):
        self.assertEqual(self.state(RECEIPT,dict(RECEIPT,id="review-b",sha256="c"*64,reviewed="2026-12-22")),(1,"digest-mismatch"))
    def test_independence(self):
        self.assertEqual(self.state(dict(RECEIPT,reviewer="release-team")),(1,"missing-independent-evidence"))
    def test_cutoff(self):
        rc,r=self.run_cli(RECEIPT,dict(RECEIPT,id="later",reviewed="2026-12-31",outcome="failed"))
        self.assertEqual((rc,r["excluded_receipts"]),(0,{"after-snapshot":1}))
    def test_before_fix(self):
        rc,r=self.run_cli(dict(RECEIPT,reviewed="2026-12-09"))
        self.assertEqual((rc,r["excluded_receipts"]),(1,{"before-implementation":1}))
    def test_conflicting(self):
        self.assertEqual(self.state(RECEIPT,dict(RECEIPT,id="review-b",outcome="failed")),(1,"conflicting"))
    def test_latest_override(self):
        self.assertEqual(self.state(dict(RECEIPT,reviewed="2026-12-19",outcome="failed"),dict(RECEIPT,id="review-b")),(0,"verified"))
    def test_unknown_cohort(self):
        self.assertEqual(self.run_cli(dict(RECEIPT,cohort="other")),(2,None))
    def test_duplicate_id(self):
        self.assertEqual(self.run_cli(RECEIPT,RECEIPT),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        c=[dict(POL,id=f"cohort-{i}") for i in range(10000)]
        rows=[dict(RECEIPT,id=f"receipt-{i}",cohort=v["id"]) for i,v in enumerate(c)]
        rc,r=self.run_cli(*rows,cohorts=c)
        self.assertEqual((rc,r["counts"]),(0,{"verified":10000}))
