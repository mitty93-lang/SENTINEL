# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import unittest, subprocess, tempfile, sys, json
from pathlib import Path
from controlcheck import evaluate, unique

def fixture(*cases): return {"schema":"sentinel-synthetic-v1","cases":list(cases)}
def case(i="a",e=True,o=True): return {"id":i,"expected":e,"observed":o}
class Tests(unittest.TestCase):
    def test_pass(self): self.assertEqual(evaluate(fixture(case()))["passed"],1)
    def test_mismatch(self): self.assertEqual(evaluate(fixture(case(o=False)))["passed"],0)
    def test_negative_expected(self): self.assertEqual(evaluate(fixture(case(e=False,o=False)))["passed"],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate(fixture(case(),case()))
    def test_empty(self):
        with self.assertRaises(ValueError): evaluate(fixture())
    def test_integer(self):
        with self.assertRaises(ValueError): evaluate(fixture(case(e=1)))
    def test_schema(self):
        with self.assertRaises(ValueError): evaluate({})
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): unique([("a",1),("a",2)])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"case.json"
            for data,expected in [(fixture(case()),0),(fixture(case(o=False)),1),({},2)]:
                p.write_text(json.dumps(data))
                r=subprocess.run([sys.executable,str(Path(__file__).with_name("controlcheck.py")),str(p)],capture_output=True,text=True)
                self.assertEqual(r.returncode,expected)
                self.assertIn("Adam Joseph Rivers",r.stderr)
                if expected!=2: self.assertIn("passed",json.loads(r.stdout))
if __name__=="__main__": unittest.main()
