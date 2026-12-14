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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","routes":[{"route":"document-assistant","review_within_days":2,"owner":"service-a"}],"cases":[{"case":"case-a","route":"document-assistant","opened_on":"2026-12-12","release":"rev2"},{"case":"case-b","route":"document-assistant","opened_on":"2026-12-13","release":"rev2"}],"handoffs":[{"case":"case-a","release":"rev1","decision_on":"2026-12-14","reviewer":"service-a","decision":"released"},{"case":"case-b","release":"rev2","decision_on":"2026-12-14","reviewer":"desk-b","decision":"withheld"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
