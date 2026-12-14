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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","supported_bands":[{"band":"legacy","min_api":26,"max_api":32},{"band":"current","min_api":33,"max_api":36}],"releases":[{"build":"notes-r3","prepared_on":"2026-12-12","min_api":28,"latest_supported_api":36,"digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","owner":"builder-a"}],"receipts":[{"build":"notes-r3","band":"legacy","api":30,"observed_on":"2026-12-14","digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","reviewer":"review-a","outcome":"pass"},{"build":"notes-r3","band":"current","api":30,"observed_on":"2026-12-14","digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","reviewer":"builder-a","outcome":"pass"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
