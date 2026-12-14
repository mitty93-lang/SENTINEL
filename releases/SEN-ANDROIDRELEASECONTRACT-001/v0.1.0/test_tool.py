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
    def test_review(self):
        d=json.loads(T.with_name("example.json").read_text()); d["policy"]["prior_version_code"]=11; self.invoke(json.dumps(d),1)
    def test_invalid(self): self.invoke('{"manifest":"<!DOCTYPE test>","policy":{"package":"org.example.docs","prior_version_code":10,"minimum_sdk":28,"minimum_target_sdk":35}}',2)
