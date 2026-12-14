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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","months":[{"month":"2026-11","due":"2026-12-13"},{"month":"2026-12","due":"2027-01-13"}],"series":[{"series":"oversight-summary","required_metrics":["requests","reviews"]}],"observations":[{"series":"oversight-summary","month":"2026-11","metric":"requests","status":"reported","count":0,"published_on":"2026-12-14"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
