import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import evaluate, unique
ROOT = Path(__file__).resolve().parent
TRACE = (ROOT/"flows.csv").read_text()
POLICY = json.loads((ROOT/"policy.json").read_text())


class Tests(unittest.TestCase):
    def test_direction_and_counts(self):
        result = evaluate(POLICY,TRACE)
        self.assertEqual(result["directions"],dict(egress=3,external=1,ingress=1,internal=1))
        self.assertEqual(result["egress_policy_violations"],{"udp":1})
        self.assertEqual(result["records"],6)

    def test_no_address_disclosure(self):
        self.assertNotIn("192.0.2",json.dumps(evaluate(POLICY,TRACE)))

    def test_reject_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            json.loads('{"test":0,"test":1}',object_pairs_hook=unique)

    def test_reject_default_route(self):
        with self.assertRaisesRegex(ValueError,"default route"):
            evaluate({**POLICY,"internal_networks":["0.0.0.0/0"]},TRACE)

    def test_reject_bad_header(self):
        with self.assertRaisesRegex(ValueError,"required CSV"):
            evaluate(POLICY,TRACE.replace("src_ip","protocol"))

    def test_cli_violation(self):
        result = subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"flows.csv"),str(ROOT/"policy.json")],capture_output=True,text=True)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertFalse(json.loads(result.stdout)["passed"])

    def test_cli_success(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"allowed.json"
            p.write_text(json.dumps({**POLICY,"allowed_egress_protocols":["tcp","udp","icmpv6"]}))
            result=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"flows.csv"),str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue(json.loads(result.stdout)["passed"])

    def test_cli_bad_address(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv"
            p.write_text(TRACE.replace("192.0.2.2","invalid"))
            result=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p),str(ROOT/"policy.json")],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("CSV line 2",result.stderr)
            self.assertFalse(result.stdout)
