import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import evaluate, reject_constant, unique

ROOT=Path(__file__).resolve().parent
RULES=json.loads((ROOT/"rules.json").read_text())
EX=json.loads((ROOT/"observations.json").read_text())

class Tests(unittest.TestCase):
    def test_findings(self):
        a=evaluate(RULES,EX)
        self.assertEqual(a["counts"],{"failed":1,"missing_evidence":1,"passed":1})
        self.assertNotIn("expected",json.dumps(a))

    def test_boundary_and_valid(self):
        self.assertTrue(evaluate(RULES,{"backup-days":14,"audit-enabled":True,"restore-test-age":90})["passed"])

    def test_type_not_coerced(self):
        self.assertEqual(evaluate(RULES,{**EX,"audit-enabled":1})["counts"]["type_mismatch"],1)

    def test_rule_duplicates(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            evaluate(RULES+[RULES[0]],EX)

    def test_nonfinite_rejected(self):
        with self.assertRaisesRegex(ValueError,"non-finite"):
            json.loads('{"age":NaN}',parse_constant=reject_constant)

    def test_duplicate_observation_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            json.loads('{"age":1,"age":2}',object_pairs_hook=unique)

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"tool.py"),str(ROOT/"rules.json")]
        a=subprocess.run([*cmd,str(ROOT/"observations.json")],capture_output=True,text=True)
        self.assertEqual(a.returncode,1,a.stderr)
        self.assertEqual(json.loads(a.stdout),evaluate(RULES,EX))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"good.json"
            p.write_text('{"backup-days":14,"audit-enabled":true,"restore-test-age":90}')
            a=subprocess.run([*cmd,str(p)],capture_output=True,text=True)
            self.assertEqual(a.returncode,0,a.stderr)
            p.write_text('[]')
            a=subprocess.run([*cmd,str(p)],capture_output=True,text=True)
            self.assertEqual(a.returncode,2,a.stderr)
            self.assertFalse(a.stdout)
