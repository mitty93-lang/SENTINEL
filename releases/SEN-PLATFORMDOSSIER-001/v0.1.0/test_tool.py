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
    def test_review(self): self.invoke('{"schema":1,"as_of":"2026-12-14","profiles":[{"id":"standard","boot_protection":true,"encrypted_storage":true,"min_revision":12,"max_age":7}],"classes":[{"id":"research-laptops","owner":"desktop","profile":"standard"}],"observations":[{"id":"receipt-a","class_id":"research-laptops","reviewer":"assurance","on":"2026-12-13","boot_protection":true,"encrypted_storage":true,"revision":10}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
