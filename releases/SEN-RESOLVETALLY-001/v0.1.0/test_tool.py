# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(day="2026-12-01",cohort="service-a",success=90,name_error=6,server_error=2,refused=1,timeout=1)
POL=dict(min_observations=10,max_failure_bps=400,max_name_error_bps=600)
class CLI(unittest.TestCase):
    def run_rows(self,*rows,policy=POL,start="2026-12-01",raw=None):
        packet=dict(schema=1,from_date=start,through_date="2026-12-31",policy=policy,rows=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"evidence.json"
            f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            report=json.loads(p.stdout) if p.stdout else None
            if report:
                self.assertEqual(report.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,report
    def test_exact_boundary(self):
        rc,r=self.run_rows(BASE)
        self.assertEqual((rc,r["groups"][0]["failure_bps"],r["groups"][0]["state"]),(0,"400","within-policy"))
    def test_name_error_only(self):
        rc,r=self.run_rows(dict(BASE,name_error=7))
        self.assertEqual((rc,r["groups"][0]["reasons"]),(1,["name-error-budget"]))
    def test_failure_only(self):
        rc,r=self.run_rows(dict(BASE,timeout=2))
        self.assertEqual((rc,r["groups"][0]["reasons"]),(1,["failure-budget"]))
    def test_uses_weighted_aggregate(self):
        rc,r=self.run_rows(BASE,dict(BASE,day="2026-12-02",success=1,name_error=0,server_error=0,refused=0,timeout=0))
        self.assertEqual((rc,r["groups"][0]["failure_bps"],r["groups"][0]["observations"]),(0,"40000/101",101))
    def test_insufficient(self):
        rc,r=self.run_rows(BASE,policy=dict(POL,min_observations=101))
        self.assertEqual((rc,r["groups"][0]["state"]),(1,"insufficient"))
    def test_zero(self):
        rc,r=self.run_rows(dict(BASE,success=0,name_error=0,server_error=0,refused=0,timeout=0))
        self.assertEqual((rc,r["groups"][0]["failure_bps"]),(1,None))
    def test_excluded_and_inclusive(self):
        rc,r=self.run_rows(dict(BASE,day="2026-11-30"),dict(BASE,day="2026-12-31"))
        self.assertEqual((rc,r["excluded_rows"],r["period_days"]),(0,1,31))
    def test_no_window_data(self):
        self.assertEqual(self.run_rows(BASE,start="2026-12-02"),(2,None))
    def test_duplicate_dates(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_bad_count(self):
        self.assertEqual(self.run_rows(dict(BASE,success=True)),(2,None))
    def test_duplicate_member(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        rows=[dict(BASE,cohort=f"svc-{i}") for i in range(10000)]
        rc,r=self.run_rows(*rows)
        self.assertEqual((rc,len(r["groups"])),(0,10000))
