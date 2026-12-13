# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
class CLI(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"packet"
        self.data=json.loads((ROOT/"example.json").read_text())
    def cli(self, raw=None, already=False):
        if not already:
            self.path.write_bytes(raw if raw is not None else json.dumps(self.data).encode())
        run=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(self.path)],capture_output=True,text=True,timeout=12)
        self.assertIn("Adam Joseph Rivers",run.stderr)
        return run,json.loads(run.stdout) if run.stdout else None
    def request(self, code):
        run, report=self.cli()
        self.assertEqual(run.returncode,code,run.stderr)
        self.assertEqual(len(report["input_sha256"]),64)
        return report["requests"][0]
    def reject(self,raw=None):
        r,d=self.cli(raw)
        self.assertEqual(r.returncode,2,r.stderr)
        self.assertIsNone(d)
        self.assertNotIn("Traceback",r.stderr)
    def test_exact_threshold_aggregates(self):
        r=self.request(0)
        self.assertTrue(r["escalation_required"])
        self.assertEqual(r["combined_minor"],100000)
        self.assertEqual(r["selected_approvals"],["e1","e2"])
    def test_under_threshold(self):
        self.data["lots"].pop()
        self.data["approvals"].pop()
        self.assertFalse(self.request(0)["escalation_required"])
    def test_missing_independent_approval(self):
        self.data["approvals"][1]["approver"]="staff-b"
        self.assertEqual(self.request(1)["findings"],["roles_not_independent"])
    def test_alternate_approver_selection(self):
        b,o=self.data["approvals"]
        o["approver"]=b["approver"]
        self.data["approvals"].append(dict(b,id="e3",approver="staff-d"))
        self.assertEqual(self.request(0)["selected_approvals"],["e3","e2"])
    def test_self_and_late_approval(self):
        self.data["approvals"][0]["approver"]="staff-a"
        self.data["approvals"][1]["approved_at"]="2026-04-01T09:00:00Z"
        r=self.request(1)
        self.assertEqual([a["reason"] for a in r["excluded_approvals"]],["self_approval","not_before_first_commitment"])
    def test_per_lot_ceiling_insufficient(self):
        self.data["approvals"][1]["ceiling_minor"]=60000
        r=self.request(1)
        self.assertEqual(r["findings"],["missing_oversight_approval"])
        self.assertEqual(r["excluded_approvals"][0]["reason"],"below_combined_amount")
    def test_missing_commitment_evidence(self):
        self.data["lots"]=[]
        self.assertEqual(self.request(1)["findings"],["no_commitment_evidence"])
    def test_reject_duplicate_records_and_keys(self):
        self.data["lots"].append(self.data["lots"][0])
        self.reject()
        self.reject(b'{"schema":1,"schema":1}')
    def test_reject_orphan_and_currency(self):
        lot=self.data["lots"][0]
        lot["request"]="unknown"
        self.reject()
        lot.update(request="r1",currency="EUR")
        self.reject()
    def test_reject_bad_date_bool_amount_and_overlong_packet(self):
        lot=self.data["lots"][0]
        lot["committed_at"]="2026-02-30T09:00:00Z"
        self.reject()
        lot.update(committed_at="2026-01-30T09:00:00Z",minor=True)
        self.reject()
        self.reject(b"x"*(8*1024*1024+1))
    @unittest.skipUnless(hasattr(os,"mkfifo"),"POSIX FIFO")
    def test_fifo_rejected_without_wait(self):
        os.mkfifo(self.path)
        r,j=self.cli(already=True)
        self.assertEqual(r.returncode,2)
        self.assertIsNone(j)
    def test_20_thousand_lots(self):
        sample=self.data["lots"][0]
        self.data["lots"]=[dict(sample,id="l"+str(i),minor=1) for i in range(20000)]
        self.assertEqual(self.request(0)["combined_minor"],20000)

if __name__=="__main__":
    unittest.main()
