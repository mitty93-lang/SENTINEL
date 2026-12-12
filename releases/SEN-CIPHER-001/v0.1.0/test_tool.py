import json,subprocess,sys,unittest
from pathlib import Path
from tool import check
ROOT=Path(__file__).parent
def data():return json.loads((ROOT/"example.json").read_text())
class Tests(unittest.TestCase):
    def test_rfc_vector(self):self.assertTrue(check(data())["passed"])
    def test_truncated_vector(self):
        d=data();d["tag_bytes"]=16;d["vectors"][0]["expected_tag_hex"]=d["vectors"][0]["expected_tag_hex"][:32]
        self.assertTrue(check(d)["passed"])
    def test_mismatch_without_key_output(self):
        d=data();d["vectors"][0]["expected_tag_hex"]="00"*32
        r=check(d);self.assertFalse(r["passed"]);self.assertEqual(set(r["vectors"][0]),{"id","match"})
    def test_invalid_config(self):
        for k,v in [("algorithm","sha1"),("tag_bytes",15),("tag_bytes",True),("tag_bytes",33)]:
            d=data();d[k]=v
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):check(d)
    def test_duplicate_ids(self):
        d=data();d["vectors"]*=2
        with self.assertRaises(ValueError):check(d)
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue(json.loads(p.stdout)["passed"])
