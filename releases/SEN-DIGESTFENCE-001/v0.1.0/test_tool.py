# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
class CLI(unittest.TestCase):
    def run_cli(self,src):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"review.py"; f.write_text(src)
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def status(self,src):
        rc,r=self.run_cli(src)
        return rc,r["calls"][0]["state"]
    def test_safe_direct(self):
        self.assertEqual(self.status("import hashlib\nhashlib.sha256(b'harmless')"),(0,"matches-policy"))
    def test_legacy_default(self):
        self.assertEqual(self.status("import hashlib\nhashlib.sha1(b'harmless')"),(1,"legacy-digest-review"))
    def test_nonsecurity_explicit(self):
        self.assertEqual(self.status("import hashlib\nhashlib.md5(b'harmless',usedforsecurity=False)"),(0,"declared-nonsecurity"))
    def test_dynamic_alg(self):
        self.assertEqual(self.status("import hashlib\nhashlib.new('sha'+label)"),(1,"review-algorithm"))
    def test_aliased_import(self):
        self.assertEqual(self.status("from hashlib import md5 as legacy\nlegacy(b'harmless')"),(1,"legacy-digest-review"))
    def test_file_digest(self):
        self.assertEqual(self.status("import hashlib as h\nh.file_digest(content,'sha256')"),(0,"matches-policy"))
    def test_binding_uncertain(self):
        self.assertEqual(self.status("import hashlib as h\ndef f(h):\n    return h.sha256(b'harmless')"),(1,"review-binding"))
    def test_ambiguous_kwargs(self):
        self.assertEqual(self.status("import hashlib\nhashlib.md5(b'harmless',usedforsecurity=False,**kw)"),(1,"legacy-digest-review"))
    def test_never_executes_input(self):
        self.assertEqual(self.status("import hashlib\nraise RuntimeError('private')\nhashlib.sha256(b'harmless')"),(0,"matches-policy"))
    def test_no_coverage(self):
        rc,r=self.run_cli("print(1)")
        self.assertEqual((rc,r["coverage"]),(1,"no-direct-recognized-calls"))
    def test_parse_error(self):
        self.assertEqual(self.run_cli("def failed("),(2,None))
    def test_scale(self):
        rc,r=self.run_cli("import hashlib\n"+"hashlib.sha256(b'hello')\n"*10000)
        self.assertEqual((rc,r["examined"]),(0,10000))
