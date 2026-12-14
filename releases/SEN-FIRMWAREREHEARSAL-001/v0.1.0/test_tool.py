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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","release":"release-a","max_report_age":7,"stages":[{"id":"trial","previous":null,"minimum_observed":10,"min_success_basis_points":9000},{"id":"broad","previous":"trial","minimum_observed":10,"min_success_basis_points":9000}],"observations":[{"id":"trial-note","release":"release-a","stage":"trial","on":"2026-12-11","observed":10,"succeeded":10,"rollback_verified":true},{"id":"broad-note","release":"release-a","stage":"broad","on":"2026-12-13","observed":20,"succeeded":19,"rollback_verified":false}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
