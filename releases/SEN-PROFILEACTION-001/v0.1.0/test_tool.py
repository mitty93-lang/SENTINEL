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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","target":[{"outcome":"restore-documentation","owner":"desk-a","priority":"high","evidence_age_days":30},{"outcome":"notice-review","owner":"desk-b","priority":"low","evidence_age_days":90}],"current":[{"outcome":"restore-documentation","evidence_id":"proof-a","observed_on":"2026-11-13","status":"achieved"},{"outcome":"notice-review","evidence_id":"proof-b","observed_on":"2026-12-13","status":"achieved"}],"actions":[{"outcome":"restore-documentation","action":"recheck-a","owner":"desk-b","due_on":"2026-12-13"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
