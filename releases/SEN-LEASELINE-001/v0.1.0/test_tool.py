# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.l=self.d["leases"][0];self.t=self.d["tickets"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        self.assertNotIn(b"operator-a",r.stdout)
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j["leases"]
    def test_approved_lease(self):
        self.assertEqual(self.cli(0)[0]["findings"],[])
    def test_missing_ticket(self):
        self.d["tickets"].clear()
        self.assertEqual(self.cli(1)[0]["findings"],["missing_ticket"])
    def test_revoked(self):
        self.t["status"]="revoked"
        self.assertEqual(self.cli(1)[0]["findings"],["ticket_not_approved"])
    def test_role_scope_or_subject_changes(self):
        for k in ("role","scope","subject"):
            v=self.l[k];self.l[k]="other"
            self.assertEqual(self.cli(1)[0]["findings"],["ticket_scope_role_or_subject_mismatch"])
            self.l[k]=v
    def test_late_and_self_approval(self):
        self.t.update(approver="operator-a",decided="2026-12-02T11:30:01Z")
        self.assertEqual(self.cli(1)[0]["findings"],["self_approval","approval_after_start_or_cutoff"])
    def test_equal_approval_time(self):
        self.t["decided"]=self.l["start"];self.cli(0)
    def test_window_and_duration(self):
        self.l["end"]="2026-12-02T12:30:01Z"
        self.assertEqual(self.cli(1)[0]["findings"],["outside_approved_window","lease_too_long"])
    def test_exact_expiry_and_warning(self):
        self.d["as_of"]="2026-12-02T12:05:00Z"
        self.assertEqual(self.cli(1)[0]["findings"],["expires_soon"])
        self.d["as_of"]=self.l["end"]
        self.assertEqual(self.cli(1)[0]["findings"],["active_after_end"])
    def test_unreconciled_and_early_datetimes(self):
        self.l["state"]="scheduled"
        self.assertEqual(self.cli(1)[0]["findings"],["schedule_not_reconciled"])
        self.l["state"]="active";self.d["as_of"]="2026-12-02T11:29:59Z"
        self.assertEqual(self.cli(1)[0]["findings"],["active_before_start"])
    def test_duplicate_and_bad_datetime(self):
        self.d["leases"].append(self.l);self.cli(2)
        self.d["leases"].pop()
        self.d["as_of"]="2026-11-31T00:00:00Z";self.cli(2)
    def test_unknown_and_duplicate_json(self):
        self.l["private_key"]="not-accepted";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_scale(self):
        self.d["leases"]=[dict(self.l,id="lease-"+str(i)) for i in range(10000)]
        self.assertEqual(len(self.cli(0)),10000)
