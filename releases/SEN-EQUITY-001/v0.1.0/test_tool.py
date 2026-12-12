import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import compare

ROOT=Path(__file__).resolve().parent
EX=(ROOT/"comparison.csv").read_text()

class Tests(unittest.TestCase):
    def test_exact_costs(self):
        report=compare(EX)
        self.assertEqual(report["control_count"],3)
        a,b=report["options"]
        self.assertEqual(a["not_assessed"],["backup"])
        self.assertEqual(a["cost_minor"],13000)
        self.assertEqual(b["cost_minor"],23000)
        self.assertEqual(b["cost_per_covered_minor"],"11500")

    def test_fractional_minor_units(self):
        self.assertEqual(compare(EX.replace("2000,USD","2001,USD"))["options"][1]["cost_per_covered_minor"],"23001/2")

    def test_no_division_on_zero_coverage(self):
        report=compare(EX.replace(",covered,",",not_covered,"))
        self.assertIsNone(report["options"][0]["cost_per_covered_minor"])

    def test_mixed_currency(self):
        with self.assertRaisesRegex(ValueError,"mixed currencies"):
            compare(EX.replace("2000,USD","2000,EUR"))

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            compare(EX+EX.splitlines()[-1]+"\n")

    def test_disparate_controls(self):
        with self.assertRaisesRegex(ValueError,"same controls"):
            compare(EX.replace("extended,backup","extended,other"))

    def test_cli(self):
        args=[sys.executable,str(ROOT/"tool.py")]
        r=subprocess.run([*args,str(ROOT/"comparison.csv")],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout),compare(EX))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv"
            p.write_text(EX.replace("8000,USD","-8000,USD"))
            bad=subprocess.run([*args,str(p)],capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertEqual(bad.stdout,"")
