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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","waiver_limit_days":7,"services":[{"service":"visitor-a","owner":"facilities","approved_from":"2026-12-01","planned_close":"2026-12-10"}],"receipts":[{"service":"visitor-a","type":"extension","recorded_on":"2026-12-11","effective_to":"2026-12-13","approver":"desk-a"},{"service":"visitor-a","type":"closure","recorded_on":"2026-12-12","effective_to":"2026-12-13","approver":"facilities"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
