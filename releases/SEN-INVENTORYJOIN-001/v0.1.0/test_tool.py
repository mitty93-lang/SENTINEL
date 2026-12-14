import json,tempfile,subprocess,sys,unittest
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
class CLI(unittest.TestCase):
    def run_cli(self,raw):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"packet.json"; f.write_text(raw)
            p=subprocess.run([sys.executable,str(TOOL),str(f)],capture_output=True,text=True,timeout=10)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            return p.returncode,p.stdout
    def test_match(self):
        rc,s=self.run_cli(TOOL.with_name("example.json").read_text())
        self.assertEqual((rc,json.loads(s)["rows"][0]["status"]),(0,"matched"))
    def test_review(self):
        rc,s=self.run_cli('{"schema":1,"baseline":[{"id":"asset-a","fingerprint":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}],"imports":[{"id":"asset-a","fingerprint":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}]}')
        self.assertEqual((rc,json.loads(s)["rows"][0]["status"]),(1,"identity-conflict"))
    def test_bad(self):
        self.assertEqual(self.run_cli('{"schema":1,"schema":1}')[0],2)
