# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
A=dict(sha256="a"*64,bytes=10); B=dict(sha256="b"*64,bytes=20)
F=dict(id="manifest-note",metadata=A); G=dict(F,metadata=B)
R={"id":"manifest-note","from":A,"to":B,"receipt":"approval-a"}
class CLI(unittest.TestCase):
    def run_cli(self,a=(F,),b=(G,),approval=(R,),raw=None):
        data=dict(schema=1,prior_version="v1",next_version="v2",prior=a,next=b,approved=approval)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"manifests.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_approved_change(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["members"][0]["approval_receipt"]),(0,"approval-a"))
    def test_added(self):
        rc,r=self.run_cli(a=(),approval=(dict(R,**{"from":None}),))
        self.assertEqual((rc,r["members"][0]["action"]),(0,"added"))
    def test_removed(self):
        rc,r=self.run_cli(b=(),approval=(dict(R,to=None),))
        self.assertEqual((rc,r["members"][0]["action"]),(0,"removed"))
    def test_no_approval(self):
        rc,r=self.run_cli(approval=()); self.assertEqual((rc,r["counts"]),(1,{"unapproved-change":1}))
    def test_approved_not_landed(self):
        rc,r=self.run_cli(b=(F,)); self.assertEqual((rc,r["counts"]),(1,{"approved-change-not-observed":1}))
    def test_wrong_exact_target(self):
        rc,r=self.run_cli(approval=(dict(R,to=dict(sha256="c"*64,bytes=22)),))
        self.assertEqual((rc,r["counts"]),(1,{"approval-does-not-match":1}))
    def test_unchanged_without_approval(self):
        rc,r=self.run_cli(b=(F,),approval=()); self.assertEqual((rc,r["counts"]),(0,{"unchanged":1}))
    def test_digest_size_conflict(self):
        self.assertEqual(self.run_cli(b=(dict(F,metadata=dict(A,bytes=11)),)),(2,None))
    def test_duplicate_member(self):
        self.assertEqual(self.run_cli(a=(F,F)),(2,None))
    def test_wrong_digest(self):
        self.assertEqual(self.run_cli(a=(dict(F,metadata=dict(A,sha256="g"*64)),)),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_scale(self):
        rows=[dict(F,id=f"member-{i}") for i in range(10000)]
        rc,r=self.run_cli(a=rows,b=rows,approval=())
        self.assertEqual((rc,r["counts"]),(0,{"unchanged":10000}))
