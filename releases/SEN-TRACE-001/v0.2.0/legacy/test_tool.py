# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tool

ROOT=Path(__file__).parent
EX=ROOT/"example-export.json"


class TraceTest(unittest.TestCase):
    def setUp(self):self.x,self.digest=tool.read(EX)

    def test_bidirectional(self):
        r=tool.matrix(self.x)
        self.assertEqual(r["requirements"]["REQ-01"],["TEST-A","TEST-B"])
        self.assertEqual(r["tests"]["TEST-A"]["requirement_ids"],["REQ-01","REQ-02"])
        self.assertEqual(r["link_count"],3)

    def test_unlinked_in_both_directions(self):
        r=tool.matrix(self.x)
        self.assertEqual(r["requirements_without_tests"],["REQ-03"])
        self.assertEqual(r["tests_without_requirements"],["TEST-C"])
        rows=list(tool.csv_rows(r))
        self.assertIn(("REQ-03","","","","no_test"),rows)
        self.assertIn(("","TEST-C","not_run","","no_requirement"),rows)

    def test_preserves_outcomes(self):
        r=tool.matrix(self.x)["tests"]
        self.assertEqual(r["TEST-B"]["outcome"],"fail")
        self.assertEqual(r["TEST-B"]["evidence_id"],"LOG-02")

    def test_sorting_stable(self):
        first=tool.matrix(self.x)
        for key in ("requirements","tests","links"):self.x[key].reverse()
        self.assertEqual(json.dumps(first),json.dumps(tool.matrix(self.x)))

    def test_missing_or_duplicate_links(self):
        self.x["links"].append(self.x["links"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):tool.matrix(self.x)
        self.x["links"][-1]={"requirement_id":"UNLISTED","test_id":"TEST-A"}
        with self.assertRaisesRegex(ValueError,"not declared"):tool.matrix(self.x)

    def test_spreadsheet_formula_rejected(self):
        for v in ("=SUM(1,2)","+X","@X","-X"," X"):
            self.x["requirements"][0]=v
            with self.assertRaisesRegex(ValueError,"opaque"):tool.matrix(self.x)

    def test_requires_evidence_on_recorded_outcome(self):
        self.x["tests"][0]["evidence_id"]=None
        with self.assertRaisesRegex(ValueError,"opaque"):tool.matrix(self.x)

    def test_both_cli_formats_and_hash(self):
        cmd=[sys.executable,str(ROOT/"tool.py"),str(EX)]
        j=subprocess.run(cmd,capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",j.stderr)
        self.assertEqual(json.loads(j.stdout)["input_sha256"],self.digest)
        c=subprocess.check_output(cmd+["--format","csv"],text=True)
        self.assertEqual(len(list(csv.DictReader(c.splitlines()))),5)

    def test_no_partial_cli_on_invalid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.json";p.write_text('{"links":[],"links":[]}')
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b""))
