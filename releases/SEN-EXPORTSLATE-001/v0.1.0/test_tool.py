# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
A=dict(symbol="renderCaption",platform="linux",kind="function",signature_sha256="a"*64)
P=dict(symbol="renderCaption",platform="linux",prior_signature="a"*64,receipt="approval-a",starts="2026-12-01",ends="2026-12-31")
class CLI(unittest.TestCase):
    def run_cli(self,before=(A,),after=(A,),permits=(),as_of="2026-12-31",raw=None):
        data=dict(schema=1,as_of=as_of,before=before,after=after,deprecations=permits)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"exports.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_stable(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["counts"]),(0,{"stable":1}))
    def test_add(self):
        rc,r=self.run_cli(before=())
        self.assertEqual((rc,r["counts"]),(0,{"added":1}))
    def test_unapproved_removal(self):
        rc,r=self.run_cli(after=())
        self.assertEqual((rc,r["counts"]),(1,{"removed":1}))
    def test_exact_expiry(self):
        rc,r=self.run_cli(after=(),permits=(P,))
        self.assertEqual((rc,r["exports"][0]["approval_receipt"]),(0,"approval-a"))
    def test_expired(self):
        rc,r=self.run_cli(after=(),permits=(P,),as_of="2027-01-01")
        self.assertEqual((rc,r["counts"]),(1,{"removed":1}))
    def test_wrong_signature_approval(self):
        rc,r=self.run_cli(after=(),permits=(dict(P,prior_signature="b"*64),))
        self.assertEqual((rc,r["counts"]),(1,{"removed":1}))
    def test_signature_change(self):
        rc,r=self.run_cli(after=(dict(A,signature_sha256="b"*64),),permits=(P,))
        self.assertEqual((rc,r["exports"][0]["issues"]),(1,["signature-declaration-changed"]))
    def test_kind_change(self):
        rc,r=self.run_cli(after=(dict(A,kind="data"),))
        self.assertEqual((rc,r["exports"][0]["issues"]),(1,["kind-changed"]))
    def test_platform_not_interchangeable(self):
        rc,r=self.run_cli(after=(dict(A,platform="windows"),))
        self.assertEqual((rc,r["counts"]),(1,{"added":1,"removed":1}))
    def test_dupe(self):
        self.assertEqual(self.run_cli(after=(A,A)),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_scale(self):
        rows=[dict(A,symbol=f"publicSymbol_{i}") for i in range(10000)]
        rc,r=self.run_cli(before=rows,after=rows)
        self.assertEqual((rc,r["counts"]),(0,{"stable":10000}))
