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
        data=json.loads(T.with_name("example.json").read_text())
        data["cohorts"][0]["completed"][2]["date"]="2026-12-02"
        self.invoke(json.dumps(data),1)
    def test_invalid(self):
        data=json.loads(T.with_name("example.json").read_text())
        data["modules"][0]["requires"]=["evidence-workshop"]
        self.invoke(json.dumps(data),2)
