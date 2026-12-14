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
    def test_review(self): self.invoke('{"schema":1,"windows":[{"stream":"summary","begin":"2026-12-14T09:00:00Z","end":"2026-12-14T10:00:00Z","minimum_sources":2}],"receipts":[{"receipt":"a","source":"site-a","stream":"summary","begin":"2026-12-14T09:00:00Z","end":"2026-12-14T09:40:00Z"},{"receipt":"b","source":"site-a","stream":"summary","begin":"2026-12-14T09:30:00Z","end":"2026-12-14T10:00:00Z"},{"receipt":"c","source":"site-b","stream":"summary","begin":"2026-12-14T09:10:00Z","end":"2026-12-14T10:00:00Z"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
