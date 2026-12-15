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
    def test_review(self): self.invoke('{"assets":[{"label":"style","integrity":"sha384-T4xXwE+dmtJw4e3D6TfrbfneTQl6QARNo+TX1d3v6YCpQvhxCX8LrhtkPf+JBFPj","payload_base64":"cCB7IGNvbG9yOiAjMzMzOyB9"}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["assets"][0]["integrity"]="sha384-AAAA"; self.invoke(json.dumps(d),2)
