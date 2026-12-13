# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p"
            p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code: self.assertEqual(r.stdout,b""); return
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]),64)
        return j
    def test_hand_computed_ties(self):
        j=self.cli()
        self.assertEqual([x["estimated_closed_fraction"] for x in j["horizons"]],[0,.33333333,.55555556,.55555556,None])
        self.assertEqual(j["median_closure_day"],3)
    def test_all_censored(self):
        self.d["durations"]=[dict(day=2,closed=0,censored=20)]
        j=self.cli()
        self.assertEqual(j["median_closure_day"],None)
        self.assertEqual(j["horizons"][1]["estimated_closed_fraction"],0)
    def test_exact_half_threshold(self):
        self.d["durations"]=[dict(day=2,closed=1,censored=1)]
        self.assertEqual(self.cli()["median_closure_day"],2)
    def test_closures_on_day_zero(self):
        self.d["durations"]=[dict(day=0,closed=4,censored=0)]
        j=self.cli()
        self.assertEqual(j["median_closure_day"],0)
        self.assertEqual(j["horizons"][0]["estimated_closed_fraction"],1)
        self.assertIsNone(j["horizons"][1]["estimated_closed_fraction"])
    def test_sort_order_does_not_change_estimates(self):
        j=self.cli()["horizons"]
        self.d["durations"].reverse(); self.d["horizons"].reverse()
        self.assertEqual(self.cli()["horizons"],j)
    def test_duplicate_horizon_and_duration(self):
        self.d["horizons"].append(0); self.cli(2)
        self.d["horizons"].pop()
        self.d["durations"].append(self.d["durations"][0]); self.cli(2)
    def test_empty_bucket(self):
        self.d["durations"].append(dict(day=4,closed=0,censored=0))
        self.cli(2)
    def test_invalid_counts(self):
        for bad in (True,-1,3.5):
            self.d["durations"][0]["closed"]=bad
            self.cli(2)
    def test_no_case_fields(self):
        self.d["durations"][0]["case"]="not-accepted"
        self.cli(2)
    def test_over_max_total(self):
        self.d["durations"][0]["closed"]=100000
        self.cli(2)
    def test_max_duration_and_large_cohort(self):
        self.d["durations"]=[dict(day=i,closed=1,censored=2) for i in range(3661)]
        self.assertEqual(self.cli()["cohort"]["cases"],10983)
    def test_utf8_and_duplicate_json_fail_closed(self):
        self.cli(2,b"\xff")
        self.cli(2,b'{"schema":1,"schema":1}')
