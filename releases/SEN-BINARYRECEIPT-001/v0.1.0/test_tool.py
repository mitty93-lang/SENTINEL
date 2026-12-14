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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","candidates":[{"candidate":"version-3","artifact":"app-linux","bytes":12480,"sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","release_owner":"release-desk","prepared_on":"2026-12-10"},{"candidate":"version-3","artifact":"app-windows","bytes":12480,"sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","release_owner":"release-desk","prepared_on":"2026-12-10"}],"build_receipts":[{"artifact":"app-linux","candidate":"version-3","sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","bytes":12480,"reviewer":"build-desk","observed_on":"2026-12-11"},{"artifact":"app-windows","candidate":"version-3","sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","bytes":12481,"reviewer":"build-desk","observed_on":"2026-12-11"}],"review_receipts":[{"artifact":"app-linux","candidate":"version-3","sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","bytes":12480,"reviewer":"verification-desk","observed_on":"2026-12-13"},{"artifact":"app-windows","candidate":"version-3","sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","bytes":12480,"reviewer":"build-desk","observed_on":"2026-12-13"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
