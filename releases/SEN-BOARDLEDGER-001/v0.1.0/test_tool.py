# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
KEY=dict(board="board-a",revision="rev-b",channel="stable")
BASE=dict(KEY,id="publication-a",version="1.10.1",sha256="f"*64,issued="2026-12-01")
RULE=dict(KEY,minimum="1.9.0",maximum="1.10.1",sha256="f"*64,support_until="2026-12-31")
class CLI(unittest.TestCase):
    def run_rows(self,*rows,policy=(RULE,),on="2026-12-31",raw=None):
        packet=dict(schema=1,on=on,policy=policy,metadata=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"register.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_inclusive_max_and_support(self):
        rc,r=self.run_rows(BASE)
        self.assertEqual((rc,r["records"][0]["status"]),(0,"matches-baseline"))
    def test_numerical_versions(self):
        rc,r=self.run_rows(dict(BASE,version="1.10.0"))
        self.assertEqual((rc,r["review"]),(0,0))
    def test_bad_version(self):
        rc,r=self.run_rows(dict(BASE,version="1.8.9"))
        self.assertEqual((rc,r["review_reasons"]),(1,{"version-outside-range":1}))
    def test_bad_hash(self):
        rc,r=self.run_rows(dict(BASE,sha256="b"*64))
        self.assertEqual((rc,r["review_reasons"]),(1,{"digest-mismatch":1}))
    def test_exact_revision_no_fallback(self):
        rc,r=self.run_rows(dict(BASE,revision="rev-a"))
        self.assertEqual((rc,r["review_reasons"]),(1,{"unknown-compatibility":1}))
    def test_expired_support(self):
        rc,r=self.run_rows(BASE,on="2027-01-01")
        self.assertEqual((rc,r["review_reasons"]),(1,{"support-window-ended":1}))
    def test_future_issue(self):
        rc,r=self.run_rows(dict(BASE,issued="2027-01-01"))
        self.assertEqual((rc,r["review_reasons"]),(1,{"release-after-snapshot":1}))
    def test_dupe_ids(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_invalid_rule(self):
        self.assertEqual(self.run_rows(BASE,policy=(dict(RULE,minimum="2.0.0"),)),(2,None))
    def test_invalid_version_format(self):
        self.assertEqual(self.run_rows(dict(BASE,version="01.10.0")),(2,None))
    def test_duplicate_field(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        rc,r=self.run_rows(*(dict(BASE,id=f"publication-{i}") for i in range(10000)))
        self.assertEqual((rc,len(r["records"]),r["review"]),(0,10000,0))
