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
    def test_review(self): self.invoke('{"schema":1,"days":["2026-12-13","2026-12-14"],"families":[{"family":"ops-review","minimum_triage":20,"max_benign_percent":40,"minimum_decided_percent":80}],"reports":[{"day":"2026-12-13","family":"ops-review","received":12,"benign":5,"requires_review":5,"undecided":2},{"day":"2026-12-14","family":"ops-review","received":13,"benign":4,"requires_review":5,"undecided":4}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
