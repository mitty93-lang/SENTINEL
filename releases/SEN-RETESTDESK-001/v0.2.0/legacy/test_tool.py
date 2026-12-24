# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"example.json").read_text())
    def cli(self, code, raw=None):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"packet"
            p.write_bytes(json.dumps(self.data).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:
            self.assertEqual(r.stdout,b"")
            return
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]),64)
        return j["plans"][0]
    def test_late_valid_result(self):
        r=self.cli(0)
        self.assertEqual(r["status"],"verified_record")
        self.assertTrue(r["recorded_late"])
        self.assertEqual(r["excluded"],[{"result":"e1","reason":"different_revision"}])
    def test_overdue_only_old_revision(self):
        self.data["results"].pop()
        r=self.cli(1)
        self.assertEqual(r["status"],"overdue")
        self.assertTrue(r["overdue_unverified"])
    def test_exact_due_is_not_overdue(self):
        self.data["as_of"]=self.data["plans"][0]["due_at"]
        self.assertEqual(self.cli(1)["status"],"awaiting")
    def test_not_ready(self):
        self.data["as_of"]="2026-09-11T08:00:00Z"
        self.assertEqual(self.cli(1)["status"],"not_ready")
    def test_equal_change_cutoff_ineligible(self):
        self.data["results"][1]["observed_at"]=self.data["plans"][0]["changed_at"]
        self.assertEqual(self.cli(1)["excluded"][1]["reason"],"not_after_change")
    def test_as_of_exact_is_eligible(self):
        self.data["results"][1]["observed_at"]=self.data["as_of"]
        self.assertEqual(self.cli(0)["latest_records"][0]["id"],"e2")
    def test_later_failure_supersedes_pass(self):
        self.data["results"].append(dict(self.data["results"][1],id="e3",outcome="fail",observed_at="2026-09-20T11:00:00Z"))
        self.assertEqual(self.cli(1)["status"],"failed")
    def test_same_timestamp_conflict_never_picks_arbitrarily(self):
        self.data["results"].append(dict(self.data["results"][1],id="e3",outcome="inconclusive"))
        self.assertEqual(self.cli(1)["status"],"conflicting")
    def test_same_timestamp_consistent_pass_preserves_records(self):
        self.data["results"].append(dict(self.data["results"][1],id="e3"))
        self.assertEqual([r["id"] for r in self.cli(0)["latest_records"]],["e2","e3"])
    def test_wrong_plan_duplicate_and_unknown_state(self):
        r=self.data["results"][1]
        r["plan"]="no-plan"
        self.cli(2)
        r["plan"]=self.data["plans"][0]["id"]
        r["outcome"]="unknown"
        self.cli(2)
        r["outcome"]="pass"
        self.data["results"].append(r)
        self.cli(2)
    def test_bad_date_and_duplicate_json(self):
        self.data["plans"][0]["due_at"]="2026-02-30T08:00:00Z"
        self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_10000_results(self):
        r=self.data["results"][0]
        self.data["results"]=[dict(r,id="x"+str(i)) for i in range(10000)]
        self.assertEqual(len(self.cli(1)["excluded"]),10000)
