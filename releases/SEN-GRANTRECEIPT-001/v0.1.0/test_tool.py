# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.e=self.d["events"][0];self.g=self.d["grants"][0]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        self.assertNotIn(b"clerical-a",r.stdout)
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j["events"]
    def issues(self):
        return self.cli(1)[0]["findings"]
    def test_valid(self):
        self.assertEqual(self.cli()[0]["findings"],[])
    def test_wrong_task_or_agent(self):
        for k in ("task","agent"):
            old=self.e[k];self.e[k]="other";self.assertEqual(self.issues(),["scope_mismatch"]);self.e[k]=old
    def test_wrong_capability(self):
        self.e["capability"]="compute-totals";self.assertEqual(self.issues(),["scope_mismatch"])
    def test_missing_grant(self):
        self.e["grant"]="unknown";self.assertEqual(self.issues(),["receipt_missing"])
    def test_inclusive_start(self):
        self.e["at"]=self.g["issued"];self.cli()
    def test_exclusive_end(self):
        self.e["at"]=self.g["expires"];self.assertEqual(self.issues(),["outside_validity"])
    def test_revocation_at_exact_time(self):
        self.g["revoked"]=self.e["at"];self.assertEqual(self.issues(),["receipt_revoked"])
    def test_single_use_two_equally_timed_events(self):
        self.d["events"].append(dict(self.e,id="event-b"))
        self.assertTrue(all(r["findings"]==["single_use_consumed_multiple_times"] for r in self.cli(1)))
    def test_multi_use(self):
        self.g["single_use"]=False;self.d["events"].append(dict(self.e,id="event-b"));self.cli()
    def test_after_report_cutoff(self):
        self.e["at"]="2026-12-05T14:00:00Z";self.cli(2)
    def test_duplicate_json_and_unsupported_action(self):
        self.cli(2,b'{"schema":1,"schema":1}')
        self.e["capability"]="nonclerical";self.cli(2)
    def test_large_snapshot(self):
        self.g["single_use"]=False;self.d["events"]=[dict(self.e,id=f"event-{i}") for i in range(10000)]
        self.assertEqual(len(self.cli()),10000)
