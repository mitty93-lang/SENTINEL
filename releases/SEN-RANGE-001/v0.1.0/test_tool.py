import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from tool import check
ROOT=Path(__file__).resolve().parent
def example():return json.loads((ROOT/"example.json").read_text())
class Tests(unittest.TestCase):
    def test_good(self):
        r=check(example(),ROOT)
        self.assertEqual(r["findings"],[])
        self.assertEqual(r["fixtures"][0]["status"],"match")
    def test_network_findings(self):
        d=example();d["networks"]=["8.8.8.0/24","8.8.8.0/25"];d["external_egress"]=True
        self.assertTrue({"external_egress_declared","overlapping_network","node_outside_declared_network","network_outside_private_range"}<={x["type"] for x in check(d,ROOT)["findings"]})
    def test_fixture_mismatch_or_missing(self):
        d=example();d["fixtures"][0]["sha256"]="a"*64
        self.assertEqual(check(d,ROOT)["fixtures"][0]["status"],"digest_mismatch")
        d["fixtures"][0]["path"]="missing.txt"
        self.assertEqual(check(d,ROOT)["fixtures"][0]["status"],"fixture_missing")
    def test_rejects_escape(self):
        d=example();d["fixtures"][0]["path"]="../fixture.txt"
        with self.assertRaises(ValueError):check(d,ROOT)
    @unittest.skipUnless(os.name=="posix","fixture requires link creation")
    def test_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t,"fixture.txt");p.symlink_to(ROOT/"fixture.txt")
            self.assertEqual(check(example(),Path(t))["fixtures"][0]["status"],"symlink_not_allowed")
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["node_count"],1)
