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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","candidate":"build-b","baseline":"build-a","review_max_days":30,"requirements":[{"id":"summary-accuracy","min_total":50,"min_basis_points":8500,"max_regression_basis_points":300}],"observations":[{"id":"pre","metric":"summary-accuracy","version":"build-a","on":"2026-12-10","passed":90,"total":100},{"id":"post","metric":"summary-accuracy","version":"build-b","on":"2026-12-12","passed":86,"total":100}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
