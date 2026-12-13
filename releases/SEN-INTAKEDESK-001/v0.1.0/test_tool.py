# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(id="case-a",channel="mailbox",received="2026-12-01",acknowledged="2026-12-02",team="response")
POL=dict(id="mailbox",team="response",acknowledgement_days=2)
class CLI(unittest.TestCase):
    def run_rows(self,*rows,as_of="2026-12-05",policy=(POL,),raw=None):
        packet=dict(schema=1,as_of=as_of,channels=policy,cases=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"intake.json"
            f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            report=json.loads(p.stdout) if p.stdout else None
            if report:
                self.assertEqual(report.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,report
    def test_exact_due(self):
        rc,r=self.run_rows(dict(BASE,acknowledged="2026-12-03"))
        self.assertEqual((rc,r["cases"][0]["status"],r["cases"][0]["due"]),(0,"acknowledged-on-time","2026-12-03"))
    def test_awaiting_due(self):
        rc,r=self.run_rows(dict(BASE,acknowledged=None),as_of="2026-12-03")
        self.assertEqual((rc,r["cases"][0]["status"]),(0,"open"))
    def test_future_ack(self):
        rc,r=self.run_rows(dict(BASE,acknowledged="2026-12-10"))
        self.assertEqual((rc,r["cases"][0]["issues"]),(1,["overdue"]))
    def test_late_wrong_team(self):
        rc,r=self.run_rows(dict(BASE,acknowledged="2026-12-04",team="queue"))
        self.assertEqual((rc,r["cases"][0]["issues"]),(1,["routing-mismatch","acknowledged-late"]))
    def test_unassigned(self):
        rc,r=self.run_rows(dict(BASE,team=None))
        self.assertEqual((rc,r["cases"][0]["issues"]),(1,["unassigned"]))
    def test_unmapped(self):
        rc,r=self.run_rows(dict(BASE,channel="old-form"))
        self.assertEqual((rc,r["cases"][0]["due"],r["cases"][0]["issues"]),(1,None,["unmapped-channel"]))
    def test_future_report(self):
        rc,r=self.run_rows(dict(BASE,received="2026-12-08",acknowledged=None))
        self.assertEqual((rc,r["counts"],r["future_receipts"]),(0,{},1))
    def test_pre_receipt_ack(self):
        self.assertEqual(self.run_rows(dict(BASE,acknowledged="2026-11-29")),(2,None))
    def test_dupes(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_duplicate_field(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_bad_deadline(self):
        self.assertEqual(self.run_rows(BASE,policy=(dict(POL,acknowledgement_days=True),)),(2,None))
    def test_large(self):
        rc,r=self.run_rows(*(dict(BASE,id=f"case-{i}") for i in range(10000)))
        self.assertEqual((rc,r["reviewed"],r["action_required"]),(0,10000,0))
