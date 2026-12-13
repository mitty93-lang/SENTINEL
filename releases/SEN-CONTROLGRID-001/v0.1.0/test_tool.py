# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.packet=json.loads((ROOT/"example.json").read_text())
        self.obs=self.packet["evidence"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/"packet"
            f.write_bytes(json.dumps(self.packet).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(f)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:
            self.assertEqual(r.stdout,b"")
            return
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]),64)
        return j
    def test_exact_age_and_exemption_boundary(self):
        r=self.cli(0)
        self.assertEqual(r["coverage"],{"covered":1,"required":2})
        self.assertEqual(r["counts"],{"covered":1,"exempt":1})
        self.assertEqual(r["controls"][0]["evidence_status"],"missing")
    def test_one_day_late_exemption_and_evidence(self):
        self.packet["as_of"]="2026-12-09"
        self.assertEqual(self.cli(1)["counts"],{"missing":1,"stale":1})
    def test_later_fail_supersedes_pass(self):
        self.packet["evidence"].append(dict(self.obs,id="new",observed="2026-12-02",result="tested-fail"))
        self.assertEqual(self.cli(1)["controls"][1]["latest_evidence"],["new"])
        self.assertEqual(self.cli(1)["counts"]["failed"],1)
    def test_same_day_conflict(self):
        self.packet["evidence"].append(dict(self.obs,id="new",result="unconfirmed"))
        self.assertEqual(self.cli(1)["counts"]["conflicting"],1)
    def test_future_observations_are_not_eligible(self):
        self.obs["observed"]="2026-12-09"
        r=self.cli(1)["controls"][1]
        self.assertEqual(r["future_evidence_count"],1)
        self.assertEqual(r["disposition"],"missing")
    def test_unconfirmed_is_not_covered(self):
        self.obs["result"]="unconfirmed"
        self.assertEqual(self.cli(1)["counts"]["unconfirmed"],1)
    def test_exemption_before_start_is_invalid_for_cutoff(self):
        self.packet["exemptions"][0].update(starts="2026-12-09",ends="2026-12-09")
        self.assertEqual(self.cli(1)["counts"]["missing"],1)
    def test_duplicate_evidence_and_unknown_pair(self):
        self.packet["evidence"].append(self.obs)
        self.cli(2)
        self.packet["evidence"].pop()
        self.obs["system_class"]="wrong"
        self.cli(2)
    def test_duplicate_required_and_bool_age(self):
        self.packet["required"].append(self.packet["required"][0])
        self.cli(2)
        self.packet["required"].pop()
        self.packet["required"][0]["max_age_days"]=True
        self.cli(2)
    def test_bad_date_inverted_interval_duplicate_json(self):
        self.packet["as_of"]="2026-02-31"
        self.cli(2)
        self.packet["as_of"]="2026-12-08"
        self.packet["exemptions"][0]["ends"]="2026-11-01"
        self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_20000_obligations(self):
        self.packet["required"]=[dict(system_class="s"+str(i),control="audit",max_age_days=1) for i in range(20000)]
        self.packet["evidence"]=self.packet["exemptions"]=[]
        self.assertEqual(self.cli(1)["counts"]["missing"],20000)
    def test_duplicate_on_same_day_agreement(self):
        self.packet["evidence"].append(dict(self.obs,id="new"))
        self.assertEqual(self.cli(0)["controls"][1]["latest_evidence"],["new","record-a"])
