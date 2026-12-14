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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","policies":[{"profile":"service-signing","min_overlap_days":3,"max_retire_days":10}],"rotations":[{"rotation":"r2","profile":"service-signing","previous_generation":"g1","next_generation":"g2"}],"stages":[{"rotation":"r2","stage":"introduced","generation":"g2","observed_on":"2026-12-01","reviewer":"owner-a"},{"rotation":"r2","stage":"switched","generation":"g2","observed_on":"2026-12-03","reviewer":"owner-a"},{"rotation":"r2","stage":"retired","generation":"g1","observed_on":"2026-12-04","reviewer":"owner-a"},{"rotation":"r2","stage":"attested","generation":"g2","observed_on":"2026-12-09","reviewer":"owner-a"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
