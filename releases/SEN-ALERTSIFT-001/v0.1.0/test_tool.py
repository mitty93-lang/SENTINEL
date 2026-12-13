# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(id="case-a",queue="general",opened="2026-12-01T00:00:00Z",reviewed="2026-12-01T00:02:00Z",disposition="confirmed",evidence="receipt-a")
START="2026-12-01T00:00:00Z"; END="2026-12-02T00:00:00Z"
class CLI(unittest.TestCase):
    def run_rows(self,*rows,start=START,end=END,raw=None):
        packet=dict(schema=1,start=start,end=end,records=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"evidence.json"
            f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            report=json.loads(p.stdout) if p.stdout else None
            if report:
                self.assertEqual(report.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,report
    def test_single_receipt(self):
        rc,r=self.run_rows(BASE)
        self.assertEqual((rc,r["queues"][0]["confirmed_with_evidence"],r["queues"][0]["p95_review_seconds"]),(0,1,120))
    def test_no_receipt(self):
        rc,r=self.run_rows(dict(BASE,evidence=None))
        self.assertEqual((rc,r["queues"][0]["reviewed_without_evidence"],r["queues"][0]["confirmed_with_evidence"]),(0,1,0))
    def test_end_exclusive(self):
        rc,r=self.run_rows(dict(BASE,reviewed=END))
        self.assertEqual((rc,r["queues"][0]["future_reviews"],r["queues"][0]["p50_review_seconds"]),(0,1,None))
    def test_unreviewed(self):
        rc,r=self.run_rows(dict(BASE,reviewed=None,disposition="unresolved",evidence=None))
        self.assertEqual((rc,r["queues"][0]["dispositions"]),(0,{"not-reviewed-in-window":1}))
    def test_outside(self):
        rc,r=self.run_rows(dict(BASE,opened=END,reviewed=END))
        self.assertEqual((rc,r["included"],r["excluded_opened_outside_window"]),(0,0,1))
    def test_nearest_rank(self):
        rc,r=self.run_rows(*(dict(BASE,id=f"a-{n}",reviewed=f"2026-12-01T00:{n:02d}:00Z") for n in range(1,21)))
        self.assertEqual((rc,r["queues"][0]["p50_review_seconds"],r["queues"][0]["p95_review_seconds"]),(0,600,1140))
    def test_dupes(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_invalid_chronology(self):
        self.assertEqual(self.run_rows(dict(BASE,opened="2026-12-01T00:03:00Z")),(2,None))
    def test_final_without_review(self):
        self.assertEqual(self.run_rows(dict(BASE,reviewed=None)),(2,None))
    def test_reversed_window(self):
        self.assertEqual(self.run_rows(BASE,start=END,end=START),(2,None))
    def test_strict_clock(self):
        self.assertEqual(self.run_rows(dict(BASE,opened="2026-12-01T00:00:00+00:00")),(2,None))
    def test_large(self):
        rc,r=self.run_rows(*(dict(BASE,id=f"case-{i}") for i in range(10000)))
        self.assertEqual((rc,r["included"],r["queues"][0]["reviewed"]),(0,10000,10000))
