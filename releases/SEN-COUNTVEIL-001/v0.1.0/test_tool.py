# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
class ToolTest(unittest.TestCase):
    def setUp(self):
        self.t,self.d,self.p=[json.loads((ROOT/name).read_text()) for name in ("template.json","example.json","prior.json")]
    def cli(self,code=0,prior=False,csv_format=False,raw=None):
        with tempfile.TemporaryDirectory() as tmp:
            t,d,p=[Path(tmp)/n for n in ("t","d","p")]
            for file, obj in zip((t,d,p),(self.t,self.d,self.p)):
                file.write_bytes(raw if raw is not None and file==d else json.dumps(obj).encode())
            a=[sys.executable,str(ROOT/"tool.py"),str(t),str(d)]
            if prior: a+=["--prior",str(p)]
            if csv_format: a+=["--format","csv"]
            run=subprocess.run(a,capture_output=True,timeout=10)
        self.assertEqual(run.returncode,code,run.stderr)
        self.assertIn(b"Adam Joseph Rivers",run.stderr)
        self.assertNotIn(b"Traceback",run.stderr)
        if code: self.assertEqual(run.stdout,b"")
        return run.stdout.decode()
    def vals(self,prior=False):
        return [r["count"] for r in json.loads(self.cli(prior=prior))["cells"]]
    def test_below_threshold_and_zero(self):
        self.assertEqual(self.vals(),[18,None,12])
        self.d["counts"]["external-review"]=0
        self.assertEqual(self.vals(),[None,None,12])
    def test_floor_exact(self):
        self.d["counts"]["accessibility-evaluation"]=5
        self.assertEqual(self.vals(),[18,5,12])
    def test_prior_small_delta(self):
        self.assertEqual(self.vals(True),[None,None,12])
    def test_prior_exact_floor_and_zero_delta(self):
        self.p["counts"]["external-review"]=13
        self.p["counts"]["evidence-preparation"]=12
        self.assertEqual(self.vals(True),[18,None,12])
    def test_csv_matches_json_and_blocks_formula(self):
        r=list(csv.DictReader(self.cli(prior=True,csv_format=True).splitlines()))
        self.assertEqual([x["count"] for x in r],["suppressed","suppressed","12"])
        self.t["report"]="=scheme"
        self.cli(code=2,csv_format=True)
    def test_extra_and_missing_cells(self):
        self.d["counts"]["other"]=10
        self.cli(code=2)
        self.d["counts"].pop("other")
        self.d["counts"].pop("external-review")
        self.cli(code=2)
    def test_counts_strictly_nonnegative_integers(self):
        for bad in (True,-1,1.0,10**12+1):
            self.d["counts"]["external-review"]=bad
            self.cli(code=2)
    def test_repeat_template_id_reserved_total_and_wrong_floor(self):
        self.t["minimum"]=2
        self.cli(code=2)
        self.t["minimum"]=5
        self.t["cells"][1]="total"
        self.cli(code=2)
        self.t["cells"][1]="external-review"
        self.cli(code=2)
    def test_future_prior_and_mixed_granularity(self):
        self.p["period"]="2026-Q4"
        self.cli(code=2,prior=True)
        self.p["period"]="2026-04"
        self.cli(code=2,prior=True)
    def test_private_fields_and_duplicate_keys(self):
        self.d["people"]=[]
        self.cli(code=2)
        self.cli(code=2,raw=b'{"schema":1,"schema":1}')
    def test_stable_template_order_and_no_derived_statistics(self):
        r=json.loads(self.cli(prior=True))
        self.assertEqual(set(r),{"schema","report","period","minimum","cells"})
        self.assertEqual([x["cell"] for x in r["cells"]],self.t["cells"])
        self.assertTrue(all(set(row)=={"cell","count"} for row in r["cells"]))
    def test_ten_thousand_cells(self):
        self.t["cells"]=["c"+str(k) for k in range(10000)]
        self.d["counts"]={key:1 for key in self.t["cells"]}
        self.assertEqual(len(self.vals()),10000)
