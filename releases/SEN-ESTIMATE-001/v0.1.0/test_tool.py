import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT, CAP, model

FIXTURE=Path("example.json").read_bytes()

class Tests(unittest.TestCase):
    def test_scenarios(self):
        q=model(FIXTURE)
        self.assertEqual([q["scenarios"][x]["total"] for x in ("low","base","high")],["358.05","653.13","1058.20"])
        self.assertEqual(q["scenarios"]["high"]["budget_delta"],"-258.20")
        self.assertEqual(q["sha256"],hashlib.sha256(FIXTURE).hexdigest())

    def test_rounding_contract(self):
        q=json.loads(FIXTURE)
        q["rates"]=[{"id":"r","hourly_rate":"0.50"}]
        q["activities"]=[{"id":"a","rate":"r","hours":{"low":"0.01","base":"0.01","high":"0.01"}}]
        q["fixed"]=[]
        q["contingency_percent"]="50"
        r=model(json.dumps(q).encode())["scenarios"]["base"]
        self.assertEqual((r["labor"],r["contingency"],r["total"]),("0.01","0.01","0.02"))

    def test_fixed_only(self):
        q=json.loads(FIXTURE);q["activities"]=[];q["rates"]=[]
        r=model(json.dumps(q).encode())["scenarios"]["low"]
        self.assertEqual(r["total"],"44.00")

    def test_malformed_amounts(self):
        for a in (20,"1e3","-0.1","NaN","00","1.234",True):
            q=json.loads(FIXTURE);q["budget"]=a
            with self.subTest(a=a),self.assertRaises(ValueError):
                model(json.dumps(q).encode())

    def test_bad_range(self):
        q=json.loads(FIXTURE);q["activities"][0]["hours"]["low"]="12"
        with self.assertRaisesRegex(ValueError,"low <="):
            model(json.dumps(q).encode())

    def test_bad_rate_and_duplicate_id(self):
        with self.assertRaisesRegex(ValueError,"unknown rate"):
            model(FIXTURE.replace(b'"rate":"lead"',b'"rate":"mystery"'))
        with self.assertRaisesRegex(ValueError,"Duplicate line"):
            model(FIXTURE.replace(b'"id":"archiving"',b'"id":"report-review"'))

    def test_no_budget(self):
        q=json.loads(FIXTURE);q["budget"]=None
        self.assertIsNone(model(json.dumps(q).encode())["scenarios"]["base"]["budget_delta"])

    def test_duplicate_fields(self):
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            model(FIXTURE.replace(b'"budget": "800"',b'"budget":"800","budget":"810"'))

    def test_limits(self):
        with self.assertRaisesRegex(ValueError,"1 MiB"):
            model(b" "*(CAP+1))
        with self.assertRaisesRegex(ValueError,"100 percent"):
            model(FIXTURE.replace(b'"10"',b'"100.01"'))

    def test_cli_actual(self):
        p=subprocess.run([sys.executable,"tool.py","example.json","--fail-base-over-budget"],text=True,capture_output=True,check=True)
        self.assertIn(CREDIT,p.stderr)
        self.assertEqual(json.loads(p.stdout)["scenarios"]["base"]["total"],"653.13")

    def test_cli_budget_exit_codes(self):
        cmd=[sys.executable,"tool.py"]
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"input.json"
            f.write_bytes(FIXTURE.replace(b'"800"',b'"600"'))
            p=subprocess.run(cmd+[str(f),"--fail-base-over-budget"],capture_output=True)
            self.assertEqual(p.returncode,1)
            f.write_bytes(FIXTURE.replace(b'"800"',b'null'))
            p=subprocess.run(cmd+[str(f),"--fail-base-over-budget"],capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
