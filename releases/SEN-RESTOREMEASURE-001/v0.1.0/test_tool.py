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
    def test_review(self): self.invoke('{"schema":1,"drills":[{"drill":"desk","owner":"owner","rto_seconds":900,"rpo_seconds":300}],"evidence":[{"drill":"desk","kind":"interruption","reviewer":"owner","observed_utc":"2026-12-14T10:00:00Z"},{"drill":"desk","kind":"restorable_point","reviewer":"owner","observed_utc":"2026-12-14T09:55:00Z"},{"drill":"desk","kind":"recovery_verified","reviewer":"reader","observed_utc":"2026-12-14T10:15:01Z"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
