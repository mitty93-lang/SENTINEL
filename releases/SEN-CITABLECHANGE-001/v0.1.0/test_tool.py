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
    def test_review(self): self.invoke('{"schema":1,"minimum_count":5,"series":[{"id":"period-a","unit":"review-count","start":"2026-01-01","end":"2026-03-31","definitions":"method-a","count":8,"citation":"public-report-a"},{"id":"period-b","unit":"review-count","start":"2026-04-01","end":"2026-06-30","definitions":"method-a","count":3,"citation":"public-report-b"}],"comparisons":[{"id":"change","baseline":"period-a","later":"period-b"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
