import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from tool import compare
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.a=Path(t.name,"baseline");self.b=Path(t.name,"candidate")
    def run_bytes(self,a,b):
        self.a.write_bytes(a);self.b.write_bytes(b);return compare(self.a,self.b,256)
    def test_identical(self):
        r=self.run_bytes(b"data",b"data")
        self.assertTrue(r["match"]);self.assertEqual(r["baseline"]["sha256"],hashlib.sha256(b"data").hexdigest())
    def test_two_nonadjacent_changes(self):
        r=self.run_bytes(b"a"*768,b"b"+b"a"*511+b"b"+b"a"*255)
        self.assertEqual(r["different_bytes_by_offset"],2)
        self.assertEqual(r["changed_block_ranges"],[{"start":0,"end_exclusive":256},{"start":512,"end_exclusive":768}])
    def test_size_difference_and_range_coalescing(self):
        r=self.run_bytes(b"a"*256,b"b"*257)
        self.assertEqual(r["different_bytes_by_offset"],257)
        self.assertEqual(r["changed_block_ranges"],[{"start":0,"end_exclusive":257}])
    def test_empty(self):self.assertTrue(self.run_bytes(b"",b"")["match"])
    @unittest.skipUnless(os.name=="posix","fixture requires symlink creation")
    def test_reject_symlink(self):
        self.a.write_text("evidence");self.b.symlink_to(self.a)
        with self.assertRaises(ValueError):compare(self.a,self.b)
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"baseline.txt"),str(ROOT/"candidate.txt")],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(json.loads(p.stdout)["different_bytes_by_offset"],1)
