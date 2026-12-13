# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
        self.ev=self.d["evidence"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"packet"
            p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2: self.assertEqual(r.stdout,b""); return
        self.assertNotIn(b"lead-a",r.stdout)
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]),64)
        return j["cases"][0]
    def test_complete_chain(self):
        self.assertEqual(len(self.cli(0)["accepted_evidence"]),5)
    def test_owner_review_excluded(self):
        self.ev[3]["actor"]="lead-a"
        r=self.cli(1)
        self.assertEqual(r["next_gap"]["step"],"verification")
        self.assertEqual(r["excluded"][0]["reason"],"verification_not_independent_of_owner")
    def test_previous_mitigator_cannot_verify(self):
        self.ev.append(dict(self.ev[2],id="record-alt",actor="review-d",date="2026-12-02"))
        self.assertEqual(self.cli(1)["excluded"][0]["reason"],"verification_not_independent_of_mitigator")
    def test_post_due_completion(self):
        self.d["cases"][0]["due"]="2026-12-03"
        self.assertTrue(self.cli(0)["completed_after_due"])
    def test_missing_remedy_after_due(self):
        self.ev.pop();self.d["as_of"]="2026-12-11"
        self.assertTrue(self.cli(1)["overdue"])
    def test_remedy_not_required(self):
        self.ev.pop();self.d["cases"][0]["remedy_required"]=False
        self.assertEqual(len(self.cli(0)["accepted_evidence"]),4)
    def test_tied_unresolved(self):
        self.ev.append(dict(self.ev[2],id="record-alt",outcome="unresolved"))
        self.assertEqual(self.cli(1)["next_gap"],{"step":"mitigation","reason":"unresolved_latest_evidence"})
    def test_out_of_order(self):
        self.ev[3]["date"]="2026-12-02"
        self.assertEqual(self.cli(1)["next_gap"]["reason"],"out_of_order")
    def test_future_evidence_excluded(self):
        self.ev[3]["date"]="2026-12-11"
        self.assertEqual(self.cli(1)["excluded"][0]["reason"],"outside_record_window")
    def test_unknown_case_and_duplicate_id(self):
        self.ev.append(self.ev[1]);self.cli(2)
        self.ev.pop()
        self.ev[1]["case"]="unknown";self.cli(2)
    def test_unknown_fields_and_invalid_cutoff(self):
        self.cli(2,b'{"schema":1,"schema":1}')
        self.d["as_of"]="2026-11-31";self.cli(2)
    def test_large_queue_validated(self):
        c=self.d["cases"][0]
        self.d["cases"]=[dict(c,id="case-"+str(k)) for k in range(2000)]
        self.ev.clear()
        self.assertEqual(self.cli(1)["next_gap"]["step"],"assessment")
