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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","class_policies":[{"class":"aggregate","max_days":30,"approved_uses":["monthly-summary"]},{"class":"labels","max_days":0,"approved_uses":["transient-display"]}],"releases":[{"release":"reader","revision":"r2","contact":"team-a","changed_on":"2026-12-11","entries":[{"entry":"usage-totals","class":"aggregate","purpose":"monthly-summary","retention_days":30},{"entry":"selected-label","class":"labels","purpose":"transient-display","retention_days":1}]}],"decisions":[{"release":"reader","revision":"r1","reviewer":"person-b","on":"2026-12-13","decision":"approve"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
