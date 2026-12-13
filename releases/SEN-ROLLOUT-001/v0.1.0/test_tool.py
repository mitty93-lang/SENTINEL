# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tool

ROOT=Path(__file__).parent
EX=ROOT/"example-rollout.json"

class Tests(unittest.TestCase):
    def setUp(self): self.d,self.digest=tool.read(EX)

    def choose(self,name):
        return next(x for x in tool.reconcile(self.d)["targets"] if x["workload"]==name)

    def test_evidence_gap(self):
        row=self.choose("reporting")
        self.assertEqual((row["expected_replicas"],row["observed_replicas"],row["replica_shortfall"]),(4,3,1))
        self.assertEqual([x["replica"] for x in row["matched"]],["r1"])
        self.assertEqual([x["replica"] for x in row["different_digest"]],["r2"])
        self.assertEqual([x["replica"] for x in row["unknown_digest"]],["r3"])

    def test_unplanned_is_distinct(self):
        x=self.choose("unexpected")
        self.assertEqual(x["state"],"unplanned_target")
        self.assertEqual(len(x["unplanned_replicas"]),1)

    def test_zero_is_valid(self):
        self.assertEqual(self.choose("idle")["state"],"matches_declared_export")

    def test_extra_replica(self):
        r=copy.deepcopy(self.d["observed"][0]);r["replica"]="r2";self.d["observed"].append(r)
        x=self.choose("docs");self.assertEqual((x["replica_excess"],x["state"]),(1,"evidence_gap"))

    def test_case_normalization(self):
        x=self.d["observed"][0]["digest"]
        self.d["observed"][0]["digest"]="sha256:"+x[7:].upper()
        self.assertEqual(len(self.choose("docs")["matched"]),1)

    def test_duplicate_replica_rejected(self):
        self.d["observed"].append(self.d["observed"][0])
        with self.assertRaisesRegex(ValueError,"repeated observed"):tool.reconcile(self.d)

    def test_reject_tag(self):
        self.d["expected"][0]["expected_digest"]="latest"
        with self.assertRaisesRegex(ValueError,"digest"):tool.reconcile(self.d)

    def test_order_deterministic(self):
        x=tool.reconcile(self.d);self.d["expected"].reverse();self.d["observed"].reverse()
        self.assertEqual(x,tool.reconcile(self.d))

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"tool.py")]
        x=subprocess.run(cmd+[str(EX)],capture_output=True,check=True)
        self.assertEqual(json.loads(x.stdout)["input_sha256"],self.digest)
        self.assertIn(b"Adam Joseph Rivers",x.stderr)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text('{"expected":[],"expected":[]}')
            result=subprocess.run(cmd+[str(p)],capture_output=True)
            self.assertEqual((result.returncode,result.stdout),(2,b""))
