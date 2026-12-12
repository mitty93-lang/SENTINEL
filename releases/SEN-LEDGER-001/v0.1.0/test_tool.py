import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import ledger,unique

ROOT=Path(__file__).resolve().parent
EX=ROOT/"ic3-complaints.json"
DATA=json.loads(EX.read_text())

class Tests(unittest.TestCase):
    def test_annual_difference(self):
        rows=ledger(DATA)["series"][0]["records"]
        self.assertIsNone(rows[0]["change_from_previous_year"])
        self.assertEqual(rows[1]["change_from_previous_year"],149065)
        self.assertEqual(rows[1]["source"],DATA[1]["source"])

    def test_deterministic_order(self):
        self.assertEqual(ledger(DATA),ledger(DATA[::-1]))

    def test_missing_year_no_comparison(self):
        a,b=DATA
        self.assertIsNone(ledger([a,{**b,"year":2026}])["series"][0]["records"][1]["change_from_previous_year"])

    def test_incompatible_series_not_combined(self):
        a,b=DATA
        rows=ledger([a,{**b,"scope":"subgroup"}])["series"]
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["records"][0]["change_from_previous_year"] is None for r in rows))

    def test_duplicate_year(self):
        with self.assertRaisesRegex(ValueError,"duplicate series"):
            ledger(DATA+[DATA[0]])

    def test_unusable_citation(self):
        with self.assertRaisesRegex(ValueError,"HTTPS"):
            ledger([{**DATA[0],"source":"http://example.invalid"}])
        with self.assertRaisesRegex(ValueError,"duplicate JSON"):
            json.loads('{"source":"a","source":"b"}',object_pairs_hook=unique)

    def test_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(EX)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout),ledger(DATA))
        self.assertIn("Adam Joseph Rivers",r.stderr)
