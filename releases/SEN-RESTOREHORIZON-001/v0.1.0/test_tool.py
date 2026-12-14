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
        self.assertEqual(tool.audit(json.loads(blob))["docs"]["critical_path"],["prepare","restore","signoff"])
        self.assertEqual(tool.audit(json.loads(blob))["docs"]["earliest_finish_minutes"],15)
    def test_review(self): self.invoke('{"schema":1,"plans":[{"plan":"docs","deadline_minutes":14,"stages":[{"stage":"prepare","duration_minutes":5,"depends_on":[]},{"stage":"restore","duration_minutes":7,"depends_on":["prepare"]},{"stage":"inspect","duration_minutes":3,"depends_on":["prepare"]},{"stage":"signoff","duration_minutes":3,"depends_on":["inspect","restore"]}]}]}',1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["plans"][0]["stages"][0]["depends_on"]=["signoff"]; self.invoke(json.dumps(d),2)
