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
        self.assertEqual(tool.audit(json.loads(blob))["records"]["allocation"],{"guide":5,"catalogue":4,"example":2})
    def test_review(self): self.invoke('{"schema":1,"plans":[{"plan":"records","review_budget":5,"strata":[{"stratum":"guide","population":15,"minimum":2},{"stratum":"catalogue","population":10,"minimum":2},{"stratum":"example","population":5,"minimum":2}]}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["plans"][0]["strata"][0]["minimum"]=40; self.invoke(json.dumps(d),2)
