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
    def test_review(self): self.invoke('{"schema":1,"prior_date":"2026-12-01","current_date":"2026-12-14","classes":[{"class":"shared-laptop","steward":"team-a"},{"class":"reserve-laptop","steward":"team-b"}],"baseline":[{"class":"shared-laptop","units":10},{"class":"reserve-laptop","units":5}],"current":[{"class":"shared-laptop","units":8},{"class":"reserve-laptop","units":8}],"movements":[{"receipt":"move-a","source":"shared-laptop","destination":"reserve-laptop","units":2,"confirmed_by":"team-b","moved_on":"2026-12-04"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
