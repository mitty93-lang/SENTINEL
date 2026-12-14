import json, tempfile, subprocess, unittest, sys
from pathlib import Path
T=Path(__file__).resolve().with_name("tool.py")
class CLI(unittest.TestCase):
    def invoke(self,s,code):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"data.json"; f.write_text(s)
            p=subprocess.run([sys.executable,str(T),str(f)],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,code)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            if code<2: self.assertEqual(json.loads(p.stdout)["needs_review"],code)
    def test_approved(self): self.invoke(T.with_name("example.json").read_text(),0)
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","lookback_days":180,"engagements":[{"engagement":"case-a","subject":"service-a","assessor":"assessor-a","contract_owner":"owner-a","reviewed_on":"2026-12-12","scope_version":"rev2"}],"interests":[{"interest":"case-historical","assessor":"assessor-a","subject":"service-a","from_date":"2025-01-01","through_date":"2026-12-12","kind":"employment"}],"attestations":[{"engagement":"case-a","scope_version":"rev1","attested_on":"2026-12-13","reviewer":"assessor-a","decision":"approve"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
