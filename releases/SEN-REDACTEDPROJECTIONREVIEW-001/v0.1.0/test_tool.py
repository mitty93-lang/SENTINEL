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
    def test_review(self): self.invoke('{"policy":{"identity":"row_id","retained_fields":["activity","pages"]},"original":[{"row_id":"synthetic-one","activity":"review","pages":2,"operator_note":"fictional local text"},{"row_id":"synthetic-two","activity":"index","pages":4,"operator_note":"omit this field"}],"projected":[{"row_id":"synthetic-two","activity":"index","pages":4,"operator_note":"accidental carryover"},{"row_id":"synthetic-one","activity":"review","pages":2}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["projected"].append(d["projected"][0]); self.invoke(json.dumps(d),2)
