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
        self.invoke(T.with_name("example.json").read_text(),0)
        import tool
        report=tool.audit(json.loads(T.with_name("example.json").read_text()))["review-a"]
        self.assertEqual(report["agreement_fraction"],"6/7")
        self.assertEqual(report["weighted_kappa_fraction"],{"linear":"143/171","quadratic":"8/9"})
        self.assertEqual(report["distance_counts"],[24,4,0])
    def test_review(self): self.invoke('{"schema":1,"minimum_pairs":20,"minimum_quadratic_percent":80,"labels":["low","medium","high"],"studies":[{"study":"review-a","reviewer_a":"human-a","reviewer_b":"human-a","assigned":28,"matrix":[[20,0,0],[0,0,0],[0,0,0]]}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
