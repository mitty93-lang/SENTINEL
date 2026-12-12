import io,json,subprocess,sys,unittest
from pathlib import Path
from tool import normalize
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def test_normalize(self):
        with (ROOT/"example.csv").open() as f:a,b=normalize(f)
        self.assertEqual(a["asset_id"],"A-01");self.assertIsNone(a["owner"])
        self.assertEqual(b["ip_address"],"2001:db8::2")
        self.assertEqual(b["hostname"],"demo-2.invalid")
        self.assertEqual(b["tags"],["critical","server"])
    def test_invalid_ip(self):
        with self.assertRaises(ValueError):normalize(io.StringIO("id,host,ip\na,b,xyz\n"))
    def test_duplicate_id(self):
        with self.assertRaises(ValueError):normalize(io.StringIO("id,host\na,b\na,c\n"))
    def test_alias_collision(self):
        with self.assertRaises(ValueError):normalize(io.StringIO("id,asset_id,host\na,b,c\n"))
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.csv")],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(x)["asset_id"] for x in p.stdout.splitlines()],["A-01","A-02"])
