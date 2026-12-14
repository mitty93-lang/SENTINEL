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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","actions":[{"action":"sort-lesson-notes","owner":"teacher-a","assigned_on":"2026-12-10","due_on":"2026-12-12","prerequisites":[]},{"action":"check-reading-access","owner":"teacher-b","assigned_on":"2026-12-10","due_on":"2026-12-14","prerequisites":["sort-lesson-notes"]}],"receipts":[{"action":"sort-lesson-notes","closed_on":"2026-12-12","reviewer":"reader-a","disposition":"accepted"},{"action":"check-reading-access","closed_on":"2026-12-11","reviewer":"teacher-b","disposition":"accepted"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
