# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
START="2026-12-01"; END="2026-12-31"
BASE=dict(id="review-a",scope="class-a",method="walkthrough",status="covered",observed=START,evidence="receipt-a")
LATER=dict(BASE,observed=END)
class CLI(unittest.TestCase):
    def run_cli(self,first=(BASE,),last=(LATER,),age=30,end=END,raw=None):
        packet=dict(schema=1,max_evidence_days=age,before=dict(on=START,controls=first),after=dict(on=end,controls=last))
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"review.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_stable(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["counts"],r["coverage_change_fraction"]),(0,{"unchanged":1},"0"))
    def test_lost(self):
        rc,r=self.run_cli(last=(dict(LATER,status="not-covered"),))
        self.assertEqual((rc,r["counts"],r["coverage_change_fraction"]),(0,{"lost":1},"-1"))
    def test_gained(self):
        rc,r=self.run_cli(first=(dict(BASE,status="not-covered"),))
        self.assertEqual((rc,r["counts"],r["coverage_change_fraction"]),(0,{"gained":1},"1"))
    def test_added_and_removed_not_rewards(self):
        rc,r=self.run_cli(last=(dict(LATER,scope="class-b"),))
        self.assertEqual((rc,r["counts"],r["coverage_change_fraction"]),(1,{"added":1,"removed":1},None))
    def test_missing_excluded(self):
        rc,r=self.run_cli(last=(dict(LATER,status="unassessed",observed=None,evidence=None),))
        self.assertEqual((rc,r["matched_evidence_pairs"],r["counts"]),(1,0,{"not-comparable":1}))
    def test_stale(self):
        rc,r=self.run_cli(last=(BASE,),age=29)
        self.assertEqual((rc,r["results"][0]["after"]),(1,"stale"))
    def test_fresh_exact_edge(self):
        rc,r=self.run_cli(last=(BASE,))
        self.assertEqual((rc,r["after_covered"]),(0,1))
    def test_future_evidence(self):
        self.assertEqual(self.run_cli(first=(LATER,)),(2,None))
    def test_duplicate_key(self):
        self.assertEqual(self.run_cli(first=(BASE,BASE)),(2,None))
    def test_reversed(self):
        self.assertEqual(self.run_cli(end=START),(2,None))
    def test_duplicate_json_field(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        before=[dict(BASE,id=f"item-{i}") for i in range(10000)]
        after=[dict(LATER,id=f"item-{i}") for i in range(10000)]
        rc,r=self.run_cli(before,after)
        self.assertEqual((rc,r["matched_evidence_pairs"],r["after_covered"]),(0,10000,10000))
