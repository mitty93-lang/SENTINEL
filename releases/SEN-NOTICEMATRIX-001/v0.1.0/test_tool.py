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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","notices":[{"notice":"privacy","locale":"en","revision":"rev3","issued_on":"2026-12-11","owner":"writer"}],"screen_requirements":[{"screen":"welcome","notice":"privacy","locales":["en","fr"]}],"reviewed":[{"screen":"welcome","notice":"privacy","locale":"en","revision":"rev3","reviewer":"writer","reviewed_on":"2026-12-13","disposition":"confirmed"},{"screen":"welcome","notice":"privacy","locale":"fr","revision":"rev3","reviewer":"desk","reviewed_on":"2026-12-13","disposition":"confirmed"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
