# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(id="internal-service",owner="service-team",registered="2026-12-01",retired=None)
RECEIPT=dict(id="receipt-a",service_id="internal-service",reviewer="service-team",date="2026-12-15",disposition="active")
class CLI(unittest.TestCase):
    def run_rows(self,*attest,inventory=(BASE,),on="2026-12-31",refresh=16,raw=None):
        packet=dict(schema=1,on=on,refresh_days=refresh,inventory=inventory,attestations=attest)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"register.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_exact_refresh_edge(self):
        rc,r=self.run_rows(RECEIPT)
        self.assertEqual((rc,r["counts"]),(0,{"confirmed-active":1}))
    def test_stale_active(self):
        rc,r=self.run_rows(RECEIPT,refresh=15)
        self.assertEqual((rc,r["records"][0]["issues"]),(1,["stale-active-attestation"]))
    def test_unknown_owner(self):
        rc,r=self.run_rows(dict(RECEIPT,reviewer="other-team"))
        self.assertEqual((rc,r["records"][0]["issues"]),(1,["no-owner-attestation"]))
    def test_confirmed_retired(self):
        rc,r=self.run_rows(dict(RECEIPT,date="2026-12-31",disposition="retired"),inventory=(dict(BASE,retired="2026-12-31"),))
        self.assertEqual((rc,r["counts"]),(0,{"confirmed-retired":1}))
    def test_attestation_before_retirement(self):
        rc,r=self.run_rows(dict(RECEIPT,disposition="retired"),inventory=(dict(BASE,retired="2026-12-31"),))
        self.assertEqual((rc,r["records"][0]["issues"]),(1,["attestation-before-retirement"]))
    def test_conflict_same_day(self):
        rc,r=self.run_rows(RECEIPT,dict(RECEIPT,id="receipt-b",disposition="retired"))
        self.assertEqual((rc,r["records"][0]["issues"]),(1,["contradictory-attestations"]))
    def test_future_attestation_historical(self):
        rc,r=self.run_rows(dict(RECEIPT,date="2027-01-01"))
        self.assertEqual((rc,r["records"][0]["evidence_ids"]),(1,[]))
    def test_unknown_reference(self):
        self.assertEqual(self.run_rows(dict(RECEIPT,service_id="unknown")),(2,None))
    def test_duplicate_evidence(self):
        self.assertEqual(self.run_rows(RECEIPT,RECEIPT),(2,None))
    def test_invalid_retirement(self):
        self.assertEqual(self.run_rows(inventory=(dict(BASE,retired="2026-11-30"),)),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        inv=[dict(BASE,id=f"service-{i}") for i in range(10000)]
        events=[dict(RECEIPT,id=f"receipt-{i}",service_id=v["id"]) for i,v in enumerate(inv)]
        rc,r=self.run_rows(*events,inventory=inv)
        self.assertEqual((rc,r["counts"]),(0,{"confirmed-active":10000}))
