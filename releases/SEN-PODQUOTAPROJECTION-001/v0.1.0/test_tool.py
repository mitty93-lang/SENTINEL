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
        r=tool.audit(json.loads(blob))["projection"]; self.assertEqual((r["projected_millicores"],r["projected_memory_bytes"]),(2100,855638016))
    def test_review(self):
        d=json.loads(T.with_name("example.json").read_text()); d["budget_millicores"]-=1; self.invoke(json.dumps(d),1)
    def test_invalid(self):
        d=json.loads(T.with_name("example.json").read_text()); d["pod"]["spec"]["initContainers"][0]["restartPolicy"]="Always"; self.invoke(json.dumps(d),2)
