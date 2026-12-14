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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","packets":[{"packet":"bulletin-a","revision":"r4","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","prepared_on":"2026-12-09","embargo_until":"2026-12-15","owner":"author"}],"receipts":[{"packet":"bulletin-a","revision":"r4","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","role":"redaction","decided_on":"2026-12-11","reviewer":"review-0","disposition":"pass"},{"packet":"bulletin-a","revision":"r4","digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","role":"accessible-format","decided_on":"2026-12-12","reviewer":"review-1","disposition":"pass"},{"packet":"bulletin-a","revision":"r4","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","role":"publication","decided_on":"2026-12-13","reviewer":"review-1","disposition":"pass"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
