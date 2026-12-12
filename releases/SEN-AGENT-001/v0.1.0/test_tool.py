import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import evaluate,unique
ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/"policy.json").read_text())
T=json.loads((ROOT/"trace.json").read_text())

class Tests(unittest.TestCase):
    def test_observed_policy(self):
        r=evaluate(P,T)
        self.assertEqual(r["violations_by_reason"],{"unexpected_execution":1})
        self.assertEqual(r["untested_capabilities"],["report.print"])
        self.assertFalse(r["passed"])

    def test_approved_and_denied(self):
        r=evaluate(P,T[:3])
        self.assertTrue(r["passed"])
        self.assertEqual(r["cases"],3)

    def test_unlisted_denied(self):
        r=evaluate(P,[{**T[0],"capability":"unlisted.capability"}])
        self.assertEqual(r["violations_by_reason"],{"decision_mismatch":1,"unexpected_execution":1})

    def test_type_sensitive(self):
        with self.assertRaisesRegex(ValueError,"invalid decision"):
            evaluate(P,[{**T[0],"approved":1}])

    def test_duplicate_case(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            evaluate(P,[T[0],T[0]])

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            json.loads('{"a":1,"a":2}',object_pairs_hook=unique)

    def test_cli_branches(self):
        a=[sys.executable,str(ROOT/"tool.py"),str(ROOT/"policy.json")]
        c=subprocess.run([*a,str(ROOT/"trace.json")],capture_output=True,text=True)
        self.assertEqual(c.returncode,1,c.stderr)
        self.assertEqual(json.loads(c.stdout),evaluate(P,T))
        bad=subprocess.run([*a,str(ROOT/"absent.json")],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)
        self.assertFalse(bad.stdout)
