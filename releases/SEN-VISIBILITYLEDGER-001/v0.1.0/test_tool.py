# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
DOC=dict(id="guide-one",label="published",observed="2026-12-15")
PERMIT=dict(asset="guide-one",id="receipt-a",visibility="published",starts="2026-12-15",ends="2026-12-31")
class CLI(unittest.TestCase):
    def run_cli(self,*items,approvals=(PERMIT,),on="2026-12-31",age=16,raw=None):
        data=dict(schema=1,as_of=on,max_age_days=age,inventory=items,approvals=approvals)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"register.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_exact_date_bounds(self):
        rc,r=self.run_cli(DOC); self.assertEqual((rc,r["records"][0]["approval_receipts"]),(0,["receipt-a"]))
    def test_unlisted_distinct_from_published(self):
        rc,r=self.run_cli(dict(DOC,label="unlisted"))
        self.assertEqual((rc,r["reason_counts"]),(1,{"no-matching-continuous-approval":1}))
    def test_org_only(self):
        rc,r=self.run_cli(dict(DOC,label="organization-only"),approvals=())
        self.assertEqual((rc,r["needs_review"]),(0,0))
    def test_approval_after_observation(self):
        rc,r=self.run_cli(DOC,approvals=(dict(PERMIT,starts="2026-12-16"),))
        self.assertEqual((rc,r["reason_counts"]),(1,{"no-matching-continuous-approval":1}))
    def test_expired(self):
        rc,r=self.run_cli(DOC,approvals=(dict(PERMIT,ends="2026-12-30"),))
        self.assertEqual((rc,r["reason_counts"]),(1,{"no-matching-continuous-approval":1}))
    def test_stale(self):
        rc,r=self.run_cli(DOC,age=15)
        self.assertEqual((rc,r["reason_counts"]),(1,{"stale-visibility":1}))
    def test_future_detection(self):
        rc,r=self.run_cli(dict(DOC,observed="2027-01-01"))
        self.assertEqual((rc,r["reason_counts"]),(1,{"observation-after-snapshot":1}))
    def test_unknown_label(self):
        rc,r=self.run_cli(dict(DOC,label="unknown"),approvals=())
        self.assertEqual((rc,r["reason_counts"]),(1,{"unconfirmed-visibility":1}))
    def test_duplicate(self):
        self.assertEqual(self.run_cli(DOC,DOC),(2,None))
    def test_url_not_accepted(self):
        self.assertEqual(self.run_cli(dict(DOC,id="https://example.invalid"),approvals=()),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_scale(self):
        docs=[dict(DOC,id=f"asset-{i}") for i in range(10000)]
        permits=tuple(dict(PERMIT,asset=x["id"],id=f"permit-{i}") for i,x in enumerate(docs))
        rc,r=self.run_cli(*docs,approvals=permits)
        self.assertEqual((rc,len(r["records"])),(0,10000))
