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
    def test_approved(self):
        blob=T.with_name("example.json").read_text(); self.invoke(blob,0)
        import tool
        d=tool.audit(json.loads(blob))["desk"]
        self.assertEqual(d["paired"],2); self.assertEqual(d["downgraded"],["gate"])
    def test_review(self): self.invoke('{"schema":1,"max_downgrade_percent":49,"baseline":[{"control":"gate","group":"desk","status":"closed"},{"control":"log","group":"desk","status":"open"}],"current":[{"control":"gate","group":"desk","status":"partial"},{"control":"log","group":"desk","status":"closed"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
