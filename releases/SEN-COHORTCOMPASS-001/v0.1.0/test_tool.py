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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","cohorts":[{"cohort":"group-a","assigned_on":"2026-12-01","due_on":"2026-12-14","required":["recovery-basics","safe-document-handling"]}],"modules":[{"module":"recovery-basics","revision":"r2","minimum_score":75,"expires_after_days":90},{"module":"safe-document-handling","revision":"r2","minimum_score":75,"expires_after_days":90}],"completion":[{"cohort":"group-a","module":"recovery-basics","revision":"r2","verified_on":"2026-12-14","score":75,"assigned_count":25,"completed_count":24},{"cohort":"group-a","module":"safe-document-handling","revision":"r1","verified_on":"2026-12-14","score":75,"assigned_count":25,"completed_count":25}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
