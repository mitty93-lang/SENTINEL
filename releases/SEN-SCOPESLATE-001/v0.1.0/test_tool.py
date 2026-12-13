# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.a=self.d["approved"][0];self.p=self.d["proposed"][0]
    def cli(self,n=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,n,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if n==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);self.assertNotIn(b"recovery-files",r.stdout);return j["tasks"]
    def issue(self):
        return self.cli(1)[0]["findings"]
    def test_exact_end_and_retention(self):
        self.assertEqual(self.cli()[0]["findings"],[])
    def test_start_at_boundary(self):
        self.p["starts"]=self.a["starts"];self.cli()
    def test_late(self):
        self.p["ends"]="2026-12-11";self.assertEqual(self.issue(),["outside_review_window"])
    def test_withdrawn(self):
        self.a["status"]="withdrawn";self.assertEqual(self.issue(),["scope_withdrawn"])
    def test_unknown_approval(self):
        self.p["approval"]="another";self.assertEqual(self.issue(),["missing_scope_approval"])
    def test_changed_classification(self):
        self.p["classification"]="restricted";self.assertEqual(self.issue(),["bundle_work_or_classification_mismatch"])
    def test_changed_work_and_retention(self):
        self.p.update(work="policy-review",keep_days=15)
        self.assertEqual(self.issue(),["bundle_work_or_classification_mismatch","retention_above_approval"])
    def test_changed_bundle(self):
        self.p["bundle"]="another";self.assertEqual(self.issue(),["bundle_work_or_classification_mismatch"])
    def test_only_administrative_entries(self):
        self.p["work"]="other";self.cli(2)
    def test_malformed_values(self):
        self.p["keep_days"]=True;self.cli(2)
        self.p["keep_days"]=1;self.p["ends"]="2026-11-31";self.cli(2)
    def test_duplicate_tasks_and_json(self):
        self.d["proposed"].append(self.p);self.cli(2);self.cli(2,b'{"schema":1,"schema":1}')
    def test_scale(self):
        self.d["proposed"]=[dict(self.p,id=f"review-{i}") for i in range(10000)]
        self.assertEqual(len(self.cli()),10000)
