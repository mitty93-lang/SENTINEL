import json,subprocess,sys,unittest
from pathlib import Path
from tool import evaluate
ROOT=Path(__file__).parent
def docs():return (json.loads((ROOT/"example.json").read_text()),json.loads((ROOT/"policy.json").read_text()))
class Tests(unittest.TestCase):
    def test_inherited_and_public_override(self):
        self.assertTrue(evaluate(*docs())["passed"])
    def test_optional_anonymous_alternative(self):
        a,b=docs();a["paths"]["/inventory"]["get"]["security"]=[{"token":[]},{}]
        self.assertEqual(evaluate(a,b)["issues"],1)
    def test_missing_expected_and_unlisted_operations(self):
        a,b=docs();b["operations"]={"GET /unlisted":"required"}
        self.assertEqual(evaluate(a,b)["issues"],3)
    def test_bad_schemes(self):
        a,b=docs();a["security"]=[{"absent":[]}]
        with self.assertRaises(ValueError):evaluate(a,b)
        a,b=docs();a["security"]=[{"token":["scope"]}]
        with self.assertRaises(ValueError):evaluate(a,b)
    def test_requires_responses(self):
        a,b=docs();a["paths"]["/inventory"]["get"]["responses"]={}
        with self.assertRaises(ValueError):evaluate(a,b)
    def test_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json"),str(ROOT/"policy.json")],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertTrue(json.loads(r.stdout)["passed"])
