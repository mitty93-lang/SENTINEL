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
    def test_review(self): self.invoke('{"contract":{"openapi":"3.1.0","info":{"title":"Local artwork viewer","version":"1"},"components":{"securitySchemes":{"session":{"type":"http","scheme":"bearer"}}},"security":[{"session":[]}],"paths":{"/preview":{"get":{"operationId":"preview","responses":{"200":{"description":"OK"}},"security":[{},{"session":[]}]}}}},"policy":[{"operationId":"preview","anonymous_allowed":false}]}',1)
    def test_invalid(self): self.invoke('{"contract":{},"policy":[]}',2)
