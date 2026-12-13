# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text()); self.i=self.d["inventory"]; self.s=self.d["support"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_channel_specific_dates(self):
        self.assertEqual([r["days_remaining"] for r in self.cli(1)["inventory"]],[31,9])
    def test_interval_equal_and_end_today(self):
        self.d["horizon_days"]=31
        self.assertEqual(self.cli(1)["counts"]["ending_soon"],2)
        self.d["as_of"]="2026-12-10";self.d["horizon_days"]=0
        self.assertEqual(self.cli(1)["inventory"][1]["status"],"ending_soon")
    def test_post_support_date(self):
        self.d["as_of"]="2026-12-11"
        self.assertEqual(self.cli(1)["inventory"][1]["status"],"out_of_support")
    def test_version_match_is_exact(self):
        self.i[0]["version"]="2.01"
        self.assertEqual(self.cli(1)["inventory"][0]["status"],"no_support_record")
    def test_confirmed_support(self):
        self.d["horizon_days"]=8
        self.assertEqual(self.cli(0)["counts"],{"supported":2})
    def test_missing_policy_not_assumed_unsupported(self):
        self.s.clear()
        self.assertEqual(self.cli(1)["counts"],{"no_support_record":2})
    def test_ignore_uninstalled_policy(self):
        self.s.append(dict(self.s[0],version="3"))
        self.assertEqual(len(self.cli(1)["inventory"]),2)
    def test_same_support_duplicate_stops(self):
        self.s.append(dict(self.s[0],support_end="2028-01-01"));self.cli(2)
    def test_duplicate_or_empty_inventory_rejected(self):
        self.i.append(self.i[0]);self.cli(2)
        self.i.clear();self.cli(2)
    def test_invalid_date_and_fields(self):
        self.s[0]["support_end"]="2026-02-30";self.cli(2)
        self.s[0]["support_end"]="2026-02-28"
        self.i[0]["extra"]="unsupported";self.cli(2)
    def test_boolean_horizon_and_duplicate_json(self):
        self.d["horizon_days"]=True;self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_twenty_thousand_installations(self):
        self.i[:]=[dict(self.i[0],id="row"+str(k)) for k in range(20000)]
        self.assertEqual(self.cli(0)["counts"]["supported"],20000)
