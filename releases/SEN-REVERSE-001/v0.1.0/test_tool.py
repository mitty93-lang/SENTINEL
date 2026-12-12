import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from tool import record,inventory,CREDIT
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def test_hash_and_metadata(self):
        p=ROOT/"example.txt"; r=record(p)
        self.assertEqual(r["sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(r["size_bytes"],len(p.read_bytes()))
        self.assertEqual(r["modified_unix_ns"],p.stat().st_mtime_ns)
    def test_multiple_files_and_empty(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t,"A"),Path(t,"b")
            a.write_bytes(b"");b.write_bytes(bytes(range(256))*5000)
            rs=inventory([b,a])["files"]
            self.assertEqual([x["name"] for x in rs],["A","b"])
            self.assertEqual(rs[0]["sha256"],hashlib.sha256(b"").hexdigest())
            self.assertEqual(rs[1]["sha256"],hashlib.sha256(b.read_bytes()).hexdigest())
    def test_reject_duplicates(self):
        with self.assertRaises(ValueError):inventory([Path("a/demo"),Path("b/DEMO")])
    def test_reject_directory(self):
        with self.assertRaises(ValueError):record(ROOT)
    @unittest.skipUnless(os.name=="posix","fixture requires link creation")
    def test_reject_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t,"link");p.symlink_to((ROOT/"example.txt").resolve())
            with self.assertRaises(ValueError):record(p)
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.txt")],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stderr.strip(),CREDIT)
        self.assertEqual(json.loads(p.stdout)["files"][0]["name"],"example.txt")
