# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.rows=self.d["topics"]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64)
        return {r["id"]:r for r in j["topics"]}
    def test_reference_interval(self):
        self.assertEqual(self.cli()["account-recovery"]["interval"],[.58398257,.91934234])
    def test_scoring_clear_examples(self):
        r=self.cli()
        self.assertEqual(r["backup-awareness"]["status"],"above_goal")
        self.assertEqual(r["contact-reporting"]["status"],"below_goal")
        self.assertEqual(r["account-recovery"]["status"],"uncertain")
    def test_minimum_and_missing_count_suppression(self):
        r=self.cli()["update-reminders"]
        self.assertEqual(r,dict(id="update-reminders",status="insufficient_answers",interval=None))
    def test_nonresponse(self):
        r=self.cli()["support-contact"]
        self.assertEqual(r,dict(id="support-contact",status="high_skip_rate",interval=None))
    def test_exact_skip_boundary(self):
        self.rows[2]["skipped"]=5
        self.assertEqual(self.cli()["account-recovery"]["status"],"uncertain")
        self.rows[2]["skipped"]=6
        self.assertEqual(self.cli()["account-recovery"]["status"],"high_skip_rate")
    def test_extreme_outcomes_interval_not_degenerate(self):
        self.rows[2].update(correct=0,incorrect=20)
        lo,hi=self.cli()["account-recovery"]["interval"]
        self.assertEqual(lo,0);self.assertGreater(hi,0)
        self.rows[2].update(correct=20,incorrect=0)
        lo,hi=self.cli()["account-recovery"]["interval"]
        self.assertEqual(hi,1);self.assertLess(lo,1)
    def test_no_answers(self):
        self.rows[2].update(correct=0,incorrect=0)
        self.assertEqual(self.cli()["account-recovery"]["status"],"insufficient_answers")
    def test_invalid_integer_and_threshold(self):
        self.rows[0]["correct"]=True;self.cli(2)
        self.rows[0]["correct"]=0;self.d["goal_bp"]=0;self.cli(2)
    def test_duplicate_topic_and_json(self):
        self.rows.append(dict(self.rows[0]));self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_person_record_fields_rejected(self):
        self.rows[0]["person"]="not-accepted";self.cli(2)
    def test_reordered_rows_same_result(self):
        j=self.cli();self.rows.reverse()
        self.assertEqual(self.cli(),j)
    def test_2000_topics(self):
        r=self.rows[0]
        self.rows[:]=[dict(r,id="r"+str(i)) for i in range(2000)]
        self.assertEqual(len(self.cli()),2000)
