# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.o=self.d["observations"]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_weighted_score_and_inclusive_deadline(self):
        self.assertEqual(self.cli()["scores"],{"awarded_points":80,"possible_points":100})
    def test_required_late(self):
        self.o[0]["elapsed_seconds"]+=1
        self.assertEqual(self.cli(1)["milestones"][0]["status"],"late")
    def test_required_missing(self):
        self.o.pop()
        self.assertEqual(self.cli(1)["status"],"required_not_met")
    def test_future_observations_not_accepted(self):
        self.d["as_of_seconds"]=100
        self.assertEqual(self.cli()["status"],"in_progress")
        self.assertTrue(all(r["elapsed_seconds"] is None for r in self.cli()["milestones"]))
    def test_blank_required_on_due_boundary(self):
        self.d["as_of_seconds"]=300;self.o.pop(0)
        self.assertEqual(self.cli(1)["milestones"][0]["status"],"missing")
    def test_failed_separate_from_unverified(self):
        self.o[0]["outcome"]="failed";self.o[1]["outcome"]="unverified"
        r=self.cli(1)
        self.assertEqual([r["milestones"][i]["status"] for i in (0,2)],["failed","unverified"])
    def test_optional_evidence_can_complete_score(self):
        self.o.append(dict(milestone="outcome-logged",elapsed_seconds=1000,outcome="demonstrated",receipt="ex-03"))
        self.assertEqual(self.cli()["scores"]["awarded_points"],100)
    def test_scale(self):
        self.d["milestones"]=[dict(id=f"check-{i}",due_seconds=0,points=1,required=False) for i in range(2000)]
        self.o.clear()
        self.assertEqual(self.cli()["scores"]["possible_points"],2000)
    def test_repeated_results_or_milestones(self):
        self.o.append(self.o[0]);self.cli(2);self.o.pop()
        self.d["milestones"].append(self.d["milestones"][0]);self.cli(2)
    def test_unexpected_fields_and_json_key_duplicates(self):
        self.o[0]["participant"]="not-accepted";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_unknown_milestone_and_bad_outcome(self):
        self.o[0]["outcome"]="inferred";self.cli(2)
        self.o[0]["outcome"]="demonstrated";self.o[0]["milestone"]="unknown";self.cli(2)
    def test_reject_boolean_numeric_input(self):
        self.d["as_of_seconds"]=True;self.cli(2)
