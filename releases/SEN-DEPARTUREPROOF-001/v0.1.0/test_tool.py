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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","systems":[{"system":"workbench","close_within_days":0},{"system":"archive","close_within_days":3}],"departures":[{"departure":"case32","departed_on":"2026-12-10","lifecycle_owner":"operator-a","systems":["workbench","archive"]}],"evidence":[{"receipt":"r2","departure":"case32","system":"archive","action":"closed","on":"2026-12-13","reviewer":"operator-b"},{"receipt":"r3","departure":"case32","system":"archive","action":"verified","on":"2026-12-14","reviewer":"operator-b"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
