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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","inventories":[{"document":"handoff-guide","edition":"r1","editor":"writer","published_on":"2026-11-15","withdrawn_on":"2026-12-03"},{"document":"handoff-guide","edition":"r2","editor":"writer","published_on":"2026-12-01","withdrawn_on":null}],"reviews":[{"document":"handoff-guide","edition":"r2","checked_on":"2026-12-03","expires_on":"2026-12-13","reviewer":"desk","decision":"approved"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
