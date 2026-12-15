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
    def test_review(self): self.invoke('{"lockfile":{"lockfileVersion":3,"packages":{"":{"name":"doc-helper"},"node_modules/local-notes":{"version":"1.0.0","resolved":"https://registry.example.invalid/local-notes/-/local-notes-1.0.0.tgz","integrity":"sha512-8V4jBzLJvQ8Eh8QUKxl9t1ZmDcVuSQUG3vozGES3RmqcRFCK87GWUpgB9M3SEOVtVw/iBDEtrOqGAaQlHcT23w=="}}},"allowed_hosts":["different.example.invalid"]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["lockfile"]["lockfileVersion"]=2; self.invoke(json.dumps(d),2)
