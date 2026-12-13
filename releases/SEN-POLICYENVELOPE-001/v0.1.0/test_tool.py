# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
P=dict(id="records",operations=["summarize-text"],classes=["public","internal"],preview=True,approval=True,max_records=20,retention_days=7)
D=dict(id="summary-a",profile="records",operation="summarize-text",classes=["public"],preview=True,approval=True,max_records=20,retention_days=7)
class CLI(unittest.TestCase):
    def run_cli(self,*decl,profiles=(P,),raw=None):
        data=dict(schema=1,profiles=profiles,declarations=decl)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"policy.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def findings(self,decl):
        rc,r=self.run_cli(decl); self.assertEqual(rc,1); return r["declarations"][0]["issues"]
    def test_exact(self):
        rc,r=self.run_cli(D); self.assertEqual((rc,r["needs_review"]),(0,0))
    def test_missing(self):
        self.assertEqual(self.findings(dict(D,profile="other")),["missing-profile"])
    def test_data_label(self):
        self.assertEqual(self.findings(dict(D,classes=["restricted"])),["data-class-outside-profile"])
    def test_operation(self):
        self.assertEqual(self.findings(dict(D,operation="draft-note")),["operation-not-in-profile"])
    def test_approval(self):
        self.assertEqual(self.findings(dict(D,approval=False)),["manual-approval-required"])
    def test_preview(self):
        self.assertEqual(self.findings(dict(D,preview=False)),["preview-required"])
    def test_bounds(self):
        self.assertEqual(self.findings(dict(D,retention_days=8,max_records=21)),["record-bound-too-high","retention-bound-too-high"])
    def test_unused(self):
        rc,r=self.run_cli(D,profiles=(P,dict(P,id="drafts")))
        self.assertEqual((rc,r["unused_profiles"]),(0,["drafts"]))
    def test_duplicate(self):
        self.assertEqual(self.run_cli(D,D),(2,None))
    def test_bad_boolean(self):
        self.assertEqual(self.run_cli(dict(D,approval=1)),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        rc,r=self.run_cli(*(dict(D,id=f"decl-{i}") for i in range(10000)))
        self.assertEqual((rc,r["declared"],r["needs_review"]),(0,10000,0))
