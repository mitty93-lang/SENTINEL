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
    def test_review(self): self.invoke('{"schema":1,"periods":[{"id":"q-one","limit":30},{"id":"q-two","limit":5}],"teams":[{"id":"assurance","limit":30}],"work":[{"id":"documents","period":"q-one","team":"assurance","hours":12,"needs":[]},{"id":"approval","period":"q-two","team":"assurance","hours":10,"needs":["documents"]}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
