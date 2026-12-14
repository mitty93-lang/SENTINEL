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
    def test_review(self): self.invoke('{"schema":1,"minimum_sample":20,"published_measurements":[{"record":"source-a","source_edition":"bulletin-1","quarter":"2026-q1","market_segment":"defensive-documentation","definition":"offers-with-public-guide","status":"reported","numerator":6,"denominator":19},{"record":"source-b","source_edition":"bulletin-2","quarter":"2026-q2","market_segment":"defensive-documentation","definition":"offers-with-public-guide","status":"suppressed","numerator":null,"denominator":null}],"comparisons":[{"comparison":"publication-review","baseline":"source-a","followup":"source-b"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
