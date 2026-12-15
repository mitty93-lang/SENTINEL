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
    def test_review(self): self.invoke('{"begin":"2026-12-15T05:00:00Z","end":"2026-12-15T05:31:00Z","max_gap_seconds":600,"receipts":[{"id":"a","point":"2026-12-15T05:10:00Z","verified_at":"2026-12-15T05:11:00Z"},{"id":"b","point":"2026-12-15T05:20:00Z","verified_at":"2026-12-15T05:21:00Z"}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["receipts"][0]["verified_at"]=d["begin"]; self.invoke(json.dumps(d),2)
