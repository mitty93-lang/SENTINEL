# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import subprocess
import sys
import unittest
import tool

BASE=Path(__file__).parent
EX=BASE/"example-lineage.json"

class Tests(unittest.TestCase):
    def setUp(self):
        self.d,self.expected=tool.read(EX)
        self.rows={r["id"]:r for r in self.d["releases"]}

    def check(self,target="rel-3"):return tool.receipt(self.d,target)

    def test_anchor_path(self):
        r=self.check();self.assertEqual(r["state"],"matched_declared_anchor")
        self.assertEqual([x["id"] for x in r["ordered_releases"]],["rel-1","rel-2","rel-3"])
        self.assertEqual(r["anchor_evidence"],"ANCHOR-TICKET")

    def test_missing_predecessor(self):
        r=self.check("rel-4")
        self.assertEqual(r["issue"],{"kind":"missing_predecessor","release_id":"rel-4","predecessor_id":"rel-99"})

    def test_digest_mismatch(self):
        self.rows["rel-3"]["predecessor"]["sha256"]="0"*64
        self.assertEqual(self.check()["issue"]["kind"],"predecessor_digest_mismatch")

    def test_cross_channel(self):
        self.rows["rel-2"]["channel"]="other"
        self.assertEqual(self.check()["issue"]["kind"],"family_or_channel_mismatch")

    def test_cycle_stops(self):
        self.rows["rel-2"]["predecessor"]={"id":"rel-3","sha256":self.rows["rel-3"]["sha256"]}
        self.assertEqual(self.check()["issue"]["kind"],"cycle")

    def test_no_anchor(self):
        self.d["anchors"]=[]
        self.assertEqual(self.check()["issue"]["kind"],"no_declared_anchor")

    def test_conflicting_anchor_rejected(self):
        self.d["anchors"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"anchor record"):self.check()

    def test_stable_order(self):
        first=self.check();self.d["releases"].reverse();self.assertEqual(first,self.check())

    def test_cli(self):
        cmd=[sys.executable,str(BASE/"tool.py"),str(EX),"--target"]
        r=subprocess.run(cmd+["rel-3"],capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertEqual(json.loads(r.stdout)["input_sha256"],self.expected)
        r=subprocess.run(cmd+["missing"],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(2,b""))
