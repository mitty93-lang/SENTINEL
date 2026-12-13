# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import unittest, json, tempfile, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
    def run_tool(self,code,raw=None):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/"packet"
            p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        if code==2:
            self.assertEqual(r.stdout,b"")
            return
        report=json.loads(r.stdout)
        self.assertEqual(len(report["input_sha256"]),64)
        return {r["work"]:r["findings"] for r in report["work"]}
    def test_exact_boundaries_and_adjacent_availability(self):
        self.assertEqual(self.run_tool(0),{"backup-review":[],"evidence-review":[]})
    def test_gap_in_availability(self):
        self.d["people"][0]["availability"][1][0]="2026-11-30T11:00:01Z"
        self.assertEqual(self.run_tool(1)["evidence-review"],[{"code":"outside_availability"}])
    def test_missing_skills(self):
        self.d["people"][0]["skills"]=["backup"]
        self.assertEqual(self.run_tool(1)["evidence-review"],[{"code":"missing_skills","skills":["evidence"]}])
    def test_conflict_and_unfinished_predecessor(self):
        self.d["agenda"][0]["slot"][1]="2026-11-30T11:00:01Z"
        report=self.run_tool(1)
        self.assertEqual(report["backup-review"],[{"code":"overlapping_assignment"}])
        self.assertEqual([r["code"] for r in report["evidence-review"]],["overlapping_assignment","prerequisite_not_finished"])
    def test_unassigned_prerequisite(self):
        del self.d["agenda"][0]
        self.assertEqual(self.run_tool(1)["evidence-review"],[{"code":"prerequisite_unscheduled","work":"backup-review"}])
    def test_outside_engagement(self):
        self.d["window"][1]="2026-11-30T11:00:00Z"
        self.assertEqual(self.run_tool(1)["evidence-review"],[{"code":"outside_engagement"}])
    def test_distinct_people_allow_parallel(self):
        self.d["work"][1]["prerequisites"]=[]
        self.d["agenda"][1]["slot"][0]="2026-11-30T09:00:00Z"
        self.d["people"].append(dict(self.d["people"][0],id="other"))
        self.d["agenda"][1]["person"]="other"
        self.run_tool(0)
    def test_cycle_and_unknown_dependency(self):
        for dep in ("evidence-review","unknown"):
            self.d["work"][0]["prerequisites"]=[dep]
            self.run_tool(2)
    def test_duplicate_and_zero_length(self):
        self.d["agenda"].append(self.d["agenda"][1])
        self.run_tool(2)
        self.d["agenda"].pop()
        self.d["agenda"][0]["slot"][1]=self.d["agenda"][0]["slot"][0]
        self.run_tool(2)
    def test_chain_of_two_thousand(self):
        self.d["work"]=[dict(id="w"+str(i),skills=[],prerequisites=["w"+str(i-1)] if i else []) for i in range(2000)]
        self.d["agenda"]=[]
        self.assertEqual(len(self.run_tool(1)),2000)
    def test_reject_duplicate_json_and_invalid_date(self):
        self.run_tool(2,b'{"schema":1,"schema":1}')
        self.d["window"][0]="2026-02-30T09:00:00Z"
        self.run_tool(2)
    def test_nested_overlaps(self):
        example=self.d["agenda"]
        example[0]["slot"][1]="2026-11-30T13:00:00Z"
        self.d["work"].append(dict(id="other-review",skills=[],prerequisites=[]))
        example.append(dict(work="other-review",person="reviewer",slot=["2026-11-30T12:00:00Z","2026-11-30T13:00:00Z"]))
        self.assertEqual(sum(any(x["code"]=="overlapping_assignment" for x in fs) for fs in self.run_tool(1).values()),3)
