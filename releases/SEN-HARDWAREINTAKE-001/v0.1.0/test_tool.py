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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","profiles":[{"profile":"storage-arrival","minimum_sample":2,"checked_properties":["label","document-match","transport-package"]}],"lots":[{"lot":"receipt12","profile":"storage-arrival","lot_size":22,"received_on":"2026-12-12","custodian":"staff-a"}],"receipts":[{"lot":"receipt12","unit":"sample-a","observed_on":"2026-12-13","examiner":"staff-b","results":{"label":"pass","document-match":"pass","transport-package":"pass"}},{"lot":"receipt12","unit":"sample-b","observed_on":"2026-12-13","examiner":"staff-a","results":{"label":"pass","document-match":"pass","transport-package":"unverified"}}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
