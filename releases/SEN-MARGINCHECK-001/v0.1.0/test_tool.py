# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.e=self.d["evidence"][0];self.p=self.d["controls"][0]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j["controls"]
    def status(self,n=1):
        return self.cli(n)[0]["status"]
    def test_upper_boundary_and_age_inclusive(self):
        self.assertEqual(self.cli()[0]["observed_interval_ms"],[4800,5000])
    def test_small_overlap(self):
        self.e["uncertainty"]=101;self.assertEqual(self.status(),"uncertain_overlap")
    def test_disjoint_upper_bound(self):
        self.e["duration"]=5101;self.assertEqual(self.status(),"outside")
    def test_disjoint_lower_bound(self):
        self.p["min"]=4;self.e["duration"]=3899;self.assertEqual(self.status(),"outside")
    def test_physical_zero(self):
        self.e["duration"]=1;self.assertEqual(self.cli()[0]["observed_interval_ms"],[0,101])
    def test_invalid_units_and_boolean(self):
        self.e["unit"]="m";self.cli(2)
        self.e["unit"]="ms";self.e["uncertainty"]=True;self.cli(2)
    def test_freshness_stale(self):
        self.e["date"]="2026-12-01";self.assertEqual(self.status(),"stale")
    def test_future(self):
        self.e["date"]="2026-12-10";self.assertEqual(self.status(),"future")
    def test_missing(self):
        self.d["evidence"].clear();self.assertEqual(self.status(),"missing")
    def test_duplicates_and_bad_date(self):
        self.d["evidence"].append(self.e);self.cli(2);self.d["evidence"].pop()
        self.e["date"]="2026-11-31";self.cli(2)
    def test_negative_and_duplicate_json(self):
        self.p["min"]=-1;self.cli(2);self.cli(2,b'{"schema":1,"schema":1}')
    def test_scale(self):
        self.d["controls"]=[dict(self.p,id=f"control-{i}") for i in range(10000)]
        self.d["evidence"]=[dict(self.e,control=f"control-{i}",receipt=f"r-{i}") for i in range(10000)]
        self.assertEqual(len(self.cli()),10000)
