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
    def test_review(self): self.invoke('{"before":{"bomFormat":"CycloneDX","specVersion":"1.6","metadata":{"component":{"bom-ref":"old-root"}},"components":[{"bom-ref":"old-lib","purl":"pkg:generic/lib@1.0"},{"bom-ref":"old-helper","purl":"pkg:generic/helper@1.0"},{"bom-ref":"old-unused","purl":"pkg:generic/unused@1.0"}],"dependencies":[{"ref":"old-root","dependsOn":["old-lib"]},{"ref":"old-lib","dependsOn":["old-helper"]},{"ref":"old-helper","dependsOn":[]},{"ref":"old-unused","dependsOn":[]}]},"after":{"bomFormat":"CycloneDX","specVersion":"1.6","metadata":{"component":{"bom-ref":"new-root"}},"components":[{"bom-ref":"new-lib","purl":"pkg:generic/lib@1.0"},{"bom-ref":"new-helper","purl":"pkg:generic/helper@1.0"},{"bom-ref":"new-unused","purl":"pkg:generic/unused@2.0"}],"dependencies":[{"ref":"new-root","dependsOn":["new-lib"]},{"ref":"new-lib","dependsOn":["new-helper"]},{"ref":"new-helper","dependsOn":[]},{"ref":"new-unused","dependsOn":[]}]}}',1)
    def test_invalid(self):
        b=json.loads(T.with_name("example.json").read_text()); b["after"]["dependencies"][0]["dependsOn"]=["unresolved"]; self.invoke(json.dumps(b),2)
