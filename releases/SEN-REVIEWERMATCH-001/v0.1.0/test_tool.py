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
    def test_approved(self):
        blob=T.with_name("example.json").read_text(); self.invoke(blob,0)
        import tool
        self.assertEqual(tool.audit(json.loads(blob))["p"]["assignments"],{"first":"b","second":"a"})
    def test_review(self): self.invoke('{"schema":1,"portfolios":[{"portfolio":"p","reviewers":[{"reviewer":"a","capacity":1,"skills":["forms","notes"]},{"reviewer":"b","capacity":1,"skills":["forms"]}],"engagements":[{"engagement":"first","skill":"forms","excluded":["b"]},{"engagement":"second","skill":"notes","excluded":[]}]}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["portfolios"][0]["engagements"][0]["excluded"]=["missing"]; self.invoke(json.dumps(d),2)
