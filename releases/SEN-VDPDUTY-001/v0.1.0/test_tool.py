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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","freshness_days":30,"programs":[{"program":"example","revision":"rev2","primary":"owner_a","backup":"owner_b","acknowledgment":"ack","fallback":"alt","policy":"policy"}],"roster":[{"owner":"owner_a","from_date":"2026-12-01","through_date":"2026-12-31"},{"owner":"owner_b","from_date":"2026-12-01","through_date":"2026-12-13"}],"receipts":[{"receipt_id":"ack","kind":"acknowledgment","program":"example","revision":"rev2","checked_on":"2026-11-13","outcome":"pass"},{"receipt_id":"alt","kind":"fallback","program":"example","revision":"rev1","checked_on":"2026-11-14","outcome":"pass"},{"receipt_id":"policy","kind":"policy","program":"example","revision":"rev2","checked_on":"2026-11-14","outcome":"pass"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
