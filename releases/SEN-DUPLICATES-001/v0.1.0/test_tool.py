# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy,json,subprocess,sys,unittest
from pathlib import Path

import tool as w

HERE=Path(__file__).resolve().parent
CSV=(HERE/"example-reports.csv").read_bytes()
DEC=(HERE/"example-decisions.json").read_bytes()
R=json.loads(DEC)
HEADER=",".join(w.FIELD)+"\n"

def make(*lines):return (HEADER+"\n".join(lines)+"\n").encode()

class ReportKin(unittest.TestCase):
    def test_exact_example(self):
        self.assertEqual(w.audit(CSV,DEC),json.loads((HERE/"example-result.json").read_bytes()))
    def test_suggestions_never_confirmed_by_default(self):
        r=w.audit(CSV);g=r["clusters"][0]
        self.assertEqual(g["canonical"],"REPORT-001")
        self.assertEqual([m["state"] for m in g["members"]],["suggested"]*2)
        self.assertEqual(r["withdrawn"],1)
    def test_cross_asset_never_combines(self):
        r=w.audit(CSV,DEC);s=json.dumps(r)
        self.assertNotIn("REPORT-004",s)
        self.assertNotIn("missing-heading",s)
    def test_canonical_tie_order(self):
        r=w.audit(make("b,A,c,k,2026-12-01T00:00:00Z,resolved","a,A,c,k,2026-12-01T00:00:00Z,open"))
        self.assertEqual(r["clusters"][0]["canonical"],"a")
    def test_group_requires_case_exact(self):
        r=w.audit(make("a,Docs,c,k,2026-12-01T00:00:00Z,open","b,docs,c,k,2026-12-01T00:00:00Z,open"))
        self.assertFalse(r["clusters"])
    def test_invalid_decision_target_or_canonical(self):
        for report,target in [("REPORT-002","REPORT-004"),("REPORT-001","REPORT-002"),("REPORT-005","REPORT-001")]:
            with self.subTest(report=report),self.assertRaises(ValueError):
                w.audit(CSV,json.dumps([{"report_id":report,"decision":"confirm_duplicate","canonical":target}]).encode())
    def test_duplicate_review_decision_fails_closed(self):
        with self.assertRaises(ValueError):w.audit(CSV,json.dumps(R+R[:1]).encode())
    def test_invalid_row(self):
        for record in ("a,l,c,k,2026-13-01T00:00:00Z,open","=cmd,l,c,k,2026-12-01T00:00:00Z,open","a,l,c,k,2026-12-01T00:00:00Z,bad"):
            with self.subTest(record=record),self.assertRaises(ValueError):w.audit(make(record))
    def test_wrong_header_or_repeated_report_id(self):
        line="a,l,c,k,2026-12-01T00:00:00Z,open"
        for data in (b"a,b,c\nx,y,z\n",make(line,line)):
            with self.assertRaises(ValueError):w.audit(data)
    def test_large_queue(self):
        r=w.audit(make(*(f"R{i:05},DOCS,review,k,2026-12-01T00:00:00Z,open" for i in range(10000))))
        self.assertEqual((r["reports_seen"],len(r["clusters"][0]["members"])),(10000,9999))
    def test_actual_cli(self):
        r=subprocess.run([sys.executable,str(HERE/"tool.py"),str(HERE/"example-reports.csv"),
             "--decisions",str(HERE/"example-decisions.json")],check=True,capture_output=True)
        self.assertEqual(json.loads(r.stdout),w.audit(CSV,DEC))
        self.assertIn(w.ATTR,r.stderr.decode())
