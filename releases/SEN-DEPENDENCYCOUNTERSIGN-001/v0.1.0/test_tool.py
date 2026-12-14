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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","zones":[{"zone":"office-a","owner":"a-team"},{"zone":"office-b","owner":"b-team"}],"dependences":[{"dependency":"shared-journal","source_zone":"office-a","receiving_zone":"office-b","version":"v5","last_changed":"2026-12-09"}],"reviews":[{"dependency":"shared-journal","role":"source","recorded_on":"2026-12-10","expires_on":"2026-12-13","version":"v5","reviewer":"a-team","outcome":"approve"},{"dependency":"shared-journal","role":"receiving","recorded_on":"2026-12-10","expires_on":"2026-12-14","version":"v4","reviewer":"b-team","outcome":"approve"},{"dependency":"shared-journal","role":"independent","recorded_on":"2026-12-10","expires_on":"2026-12-14","version":"v5","reviewer":"a-team","outcome":"approve"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
