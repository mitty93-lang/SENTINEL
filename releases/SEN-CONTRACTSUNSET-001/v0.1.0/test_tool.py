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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","minimum_notice_days":33,"changes":[{"change":"release-r2","contract":"invoice-summary","revision":"revision-2","notice_on":"2026-11-12","retirement_on":"2026-12-14"}],"consumers":[{"contract":"invoice-summary","consumer":"partner-a"},{"contract":"invoice-summary","consumer":"partner-b"}],"acknowledgments":[{"change":"release-r2","consumer":"partner-a","revision":"revision-1","recorded_on":"2026-12-14","disposition":"migrated"},{"change":"release-r2","consumer":"partner-b","revision":"revision-2","recorded_on":"2026-12-14","disposition":"blocked"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
