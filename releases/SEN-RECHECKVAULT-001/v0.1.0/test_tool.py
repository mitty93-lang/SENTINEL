import json,unittest,tempfile,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
class CLI(unittest.TestCase):
    def test_pipeline(self):
        data=json.loads((HERE/"example.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"input.json"
            def invoke(expected):
                f.write_text(json.dumps(data))
                p=subprocess.run([sys.executable,str(HERE/"tool.py"),str(f)],capture_output=True,text=True,timeout=10)
                self.assertIn("Adam Joseph Rivers",p.stderr)
                self.assertEqual(p.returncode,expected)
                if expected<2:
                    self.assertIn("input_sha256",json.loads(p.stdout))
            invoke(0)
            if "records" in data:
                data["records"][0]["receipt_digest"]=None
                invoke(1)
                data["records"]*=2
            else:
                data["shifts"]=[]
                invoke(1)
                data["ends"]="2026-11-30"
            invoke(2)
