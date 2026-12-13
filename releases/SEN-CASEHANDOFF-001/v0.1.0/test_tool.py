# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.e=self.d["events"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        self.assertNotIn(b"assessor-b",r.stdout)
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def item(self,code=1):
        return self.cli(code)["cases"][0]
    def test_clean_review_closes(self):
        self.assertEqual(self.item(0)["state"],"closed")
    def test_no_self_approval(self):
        self.d["cases"][0]["reviewers"].append("assessor-b");self.e[3]["actor"]="assessor-b"
        self.assertEqual(self.item()["findings"],[{"seq":4,"code":"not_independent_reviewer"}])
    def test_missing_sequence_stops_later_events(self):
        self.e.pop(1)
        self.assertEqual(self.item()["last_applied_seq"],1)
    def test_invalid_coordinator(self):
        self.e[1]["actor"]="other"
        self.assertEqual(self.item()["findings"][0]["code"],"not_coordinator")
    def test_timestamp_conflict(self):
        self.e[2]["at"]="2026-12-01T11:00:00Z"
        self.assertEqual(self.item()["findings"][0]["code"],"timestamp_order_conflict")
    def test_cutoff_includes_exact_time(self):
        self.d["as_of"]=self.e[2]["at"]
        r=self.item(0);self.assertEqual(r["state"],"in_review");self.assertEqual(r["future_records"],1)
    def test_reopen(self):
        self.e.append(dict(self.e[3],seq=5,action="reopen",actor="coord-a",receipt="reopen-a"))
        self.assertEqual(self.item(0)["state"],"open")
    def test_review_returns_to_assessor(self):
        self.e[3]["action"]="return"
        self.assertEqual(self.item(0)["state"],"in_progress")
    def test_invalid_state(self):
        self.e.append(dict(self.e[3],seq=5))
        self.assertEqual(self.item()["findings"][0]["code"],"invalid_transition")
    def test_invalid_inputs(self):
        self.e.append(self.e[0]);self.cli(2);self.e.pop()
        self.e[3]["receipt"]=None;self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_sort_by_sequence(self):
        self.e.reverse();self.assertEqual(self.item(0)["state"],"closed")
    def test_scale(self):
        case=self.d["cases"][0]; e=self.e[0]
        self.d["cases"]=[dict(case,id="c"+str(i)) for i in range(2000)]
        self.d["events"]=[dict(e,case="c"+str(i)) for i in range(2000)]
        self.assertEqual(self.cli(0)["queue_counts"],{"open":2000})
