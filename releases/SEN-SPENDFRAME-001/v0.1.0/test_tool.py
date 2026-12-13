# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.c=self.d["cells"]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_complete_total(self):
        self.assertEqual(self.cli()["period_totals"][0]["complete_total_minor"],105000)
    def test_suppressed_total_not_estimated(self):
        self.assertEqual(self.cli()["period_totals"][1]["suppressed_cells"],1)
        self.assertIsNone(self.cli()["period_totals"][1]["complete_total_minor"])
    def test_missing_distinct_from_suppressed(self):
        self.c.pop()
        self.assertEqual(self.cli()["period_totals"][1]["missing_cells"],1)
    def test_reported_zero_contributes(self):
        self.c[-1].update(status="reported",minor=0)
        self.assertEqual(self.cli()["period_totals"][1]["complete_total_minor"],100000)
    def test_separate_currencies(self):
        self.d["currencies"].append("JPY")
        self.c.append(dict(self.c[0],currency="JPY"))
        r=self.cli()["period_totals"]
        self.assertEqual([x["currency"] for x in r],["JPY","JPY","USD","USD"])
        self.assertIsNone(r[0]["complete_total_minor"])
    def test_change_sign_and_null(self):
        self.c[2]["minor"]=60000
        self.assertEqual([x["change_minor"] for x in self.cli()["category_changes"]],[None,-20000])
    def test_sort_nonconsecutive_declared_periods(self):
        self.d["periods"].reverse()
        self.assertEqual(self.cli()["category_changes"][0]["from"],"2026-Q1")
    def test_suppressed_amount_not_allowed(self):
        self.c[-1]["minor"]=0;self.cli(2)
    def test_duplicate_cell_or_currency(self):
        self.c.append(self.c[0]);self.cli(2);self.c.pop()
        self.d["currencies"].append("USD");self.cli(2)
    def test_invalid_unit_values(self):
        for n in (-1,False,1.1):
            self.c[0]["minor"]=n;self.cli(2)
    def test_outside_dimensions_and_duplicate_json(self):
        self.c[0]["period"]="2026-Q3";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_grid_limit(self):
        self.d.update(periods=["2026-Q1","2026-Q2","2026-Q3","2026-Q4"],categories=[f"row-{i}" for i in range(250)],currencies=["USD","EUR","JPY","CAD"],cells=[])
        self.assertEqual(len(self.cli()["category_changes"]),3000)
        self.d["currencies"]+=["CNY","CHF","CLP","AUD","SGD","LBP","KRW"]
        self.cli(2)
