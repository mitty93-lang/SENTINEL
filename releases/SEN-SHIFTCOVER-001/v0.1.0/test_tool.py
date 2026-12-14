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
    def test_review(self): self.invoke('{"schema":1,"periods":[{"desk":"review-a","day":"2026-12-14","from_utc":"09:00","until_utc":"17:00","minimum_reviewers":2}],"shifts":[{"receipt":"r1","reviewer":"person-a","from_utc":"09:00","until_utc":"15:00","desk":"review-a","day":"2026-12-14"},{"receipt":"r2","reviewer":"person-a","from_utc":"10:00","until_utc":"17:00","desk":"review-a","day":"2026-12-14"},{"receipt":"r3","reviewer":"person-b","from_utc":"09:00","until_utc":"16:00","desk":"review-a","day":"2026-12-14"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
