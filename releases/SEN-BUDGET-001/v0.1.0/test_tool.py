# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tool

ROOT=Path(__file__).parent
EX=ROOT/"example-budget.json"


class Budget(unittest.TestCase):
    def setUp(self):self.data,self.digest=tool.read(EX)

    def run_plan(self):return tool.select(self.data)

    def test_best_is_not_best_single_item(self):
        r=self.run_plan()
        self.assertEqual([x["id"] for x in r["selected"]],["backup-evidence","identity-evidence","mandatory-intake"])
        self.assertEqual((r["used_minutes"],r["unused_minutes"],r["benefit"]),(100,0,122))

    def test_exhaustive_reference_across_budgets(self):
        opt=[a for a in self.data["tasks"] if not a["required"]]
        for budget in range(20,161):
            self.data["budget_minutes"]=budget
            trials=[(sum(r["benefit"] for r in chosen)+10,-sum(r["minutes"] for r in chosen)-20)
                    for n in range(len(opt)+1) for chosen in itertools.combinations(opt,n)
                    if 20+sum(r["minutes"] for r in chosen)<=budget]
            r=self.run_plan()
            self.assertEqual((r["benefit"],-r["used_minutes"]),max(trials))

    def test_required_infeasible(self):
        self.data["budget_minutes"]=19
        r=self.run_plan();self.assertEqual((r["status"],r["shortfall_minutes"],r["selected"]),("required_over_budget",1,[]))

    def test_permutation_invariant(self):
        before=self.run_plan(); self.data["tasks"].reverse()
        self.assertEqual(before,self.run_plan())

    def test_zero_capacity(self):
        self.data.update(budget_minutes=0,tasks=[])
        self.assertEqual(self.run_plan()["benefit"],0)

    def test_cannot_use_item_twice(self):
        self.data["tasks"]=[dict(id="X",minutes=10,benefit=1,required=False)]
        self.assertEqual(self.run_plan()["benefit"],1)

    def test_ties_choose_less_time(self):
        self.data.update(budget_minutes=5,tasks=[dict(id=k,minutes=t,benefit=1,required=False) for k,t in (("A",4),("B",3))])
        self.assertEqual(self.run_plan()["selected"][0]["id"],"B")

    def test_invalid_integer_field(self):
        self.data["tasks"][0]["minutes"]=True
        with self.assertRaisesRegex(ValueError,"integer"):self.run_plan()

    def test_duplicate_task(self):
        self.data["tasks"].append(self.data["tasks"][0])
        with self.assertRaisesRegex(ValueError,"duplicate task"):self.run_plan()

    def test_cli_exact_digest_and_partial_rejection(self):
        cmd=[sys.executable,str(ROOT/"tool.py")]
        r=subprocess.run(cmd+[str(EX)],capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertEqual(json.loads(r.stdout)["input_sha256"],self.digest)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"; p.write_text('{"tasks":[],"tasks":[]}')
            r=subprocess.run(cmd+[str(p)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b""))
