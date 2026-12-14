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
        self.assertEqual(tool.audit(json.loads(blob))["forms"]["assignments"]["card-z"]["assigned"],"2026-12-15")
    def test_review(self): self.invoke('{"schema":1,"queues":[{"queue":"forms","days":[{"day":"2026-12-15","review_slots":0},{"day":"2026-12-16","review_slots":1}],"items":[{"case":"card-a","available_from":"2026-12-15","deadline":"2026-12-16"},{"case":"card-z","available_from":"2026-12-15","deadline":"2026-12-15"}]}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["queues"][0]["days"][0]["review_slots"]=-1; self.invoke(json.dumps(d),2)
