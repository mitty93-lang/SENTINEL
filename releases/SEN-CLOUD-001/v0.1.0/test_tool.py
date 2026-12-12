import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import evaluate, unique
ROOT=Path(__file__).resolve().parent
EX=ROOT/"template.json"


class Tests(unittest.TestCase):
    def test_explicit_controls(self):
        self.assertTrue(evaluate(json.loads(EX.read_text()))["passed"])

    def test_missing_property(self):
        d=json.loads(EX.read_text())
        d["Resources"]["EvidenceBucket"]["Properties"].pop("BucketEncryption")
        checks=evaluate(d)["buckets"][0]["checks"]
        self.assertFalse(checks["explicit_default_encryption"])
        self.assertTrue(checks["explicit_versioning_enabled"])

    def test_reference_is_not_literal_control(self):
        d=json.loads(EX.read_text())
        d["Resources"]["EvidenceBucket"]["Properties"]["PublicAccessBlockConfiguration"]["BlockPublicAcls"]={"Ref":"PublicAcls"}
        self.assertFalse(evaluate(d)["passed"])

    def test_reject_empty_scope(self):
        with self.assertRaisesRegex(ValueError,"does not declare"):
            evaluate({"Resources":{}})

    def test_reject_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            json.loads('{"Resources":{},"Resources":{}}',object_pairs_hook=unique)

    def test_cli_all_outcomes(self):
        args=[sys.executable,str(ROOT/"tool.py")]
        good=subprocess.run([*args,str(EX)],capture_output=True,text=True)
        self.assertEqual(good.returncode,0,good.stderr)
        self.assertTrue(json.loads(good.stdout)["passed"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"candidate.json"
            p.write_text(EX.read_text().replace('"Enabled"','"Suspended"'))
            failed=subprocess.run([*args,str(p)],capture_output=True,text=True)
            self.assertEqual(failed.returncode,1,failed.stderr)
            self.assertFalse(json.loads(failed.stdout)["passed"])
            p.write_text("[]")
            failed=subprocess.run([*args,str(p)],capture_output=True,text=True)
            self.assertEqual(failed.returncode,2)
            self.assertFalse(failed.stdout)
