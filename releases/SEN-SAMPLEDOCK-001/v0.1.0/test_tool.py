# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json, subprocess, sys, tempfile, unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
BASE=dict(id="a",sha256="a"*64,size=10,media="text-plain",partition="reference",source="handbook",license="cc-by-4",approved=True)
class CLI(unittest.TestCase):
    def run_rows(self,*rows,licenses=("cc-by-4",),raw=None):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"register.json"
            f.write_text(raw if raw is not None else json.dumps({"schema":1,"records":rows,"licenses":licenses}))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=14)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            body=json.loads(p.stdout) if p.stdout else None
            if body:
                self.assertEqual(body.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,body
    def test_approved(self):
        rc,o=self.run_rows(BASE)
        self.assertEqual((rc,o["ready"],o["ready_unique_bytes"]),(0,1,10))
    def test_dedupe_lineage(self):
        rc,o=self.run_rows(dict(BASE,id="b",source="archive"),BASE)
        self.assertEqual((rc,o["entries"][0]["canonical_id"],o["entries"][0]["sources"],o["ready_unique_bytes"]),(0,"a",["archive","handbook"],10))
    def test_held_approval(self):
        rc,o=self.run_rows(BASE,dict(BASE,id="b",approved=False))
        self.assertEqual((rc,o["entries"][0]["canonical_id"],o["entries"][0]["reasons"]),(1,None,["approval-required"]))
    def test_partition(self):
        rc,o=self.run_rows(BASE,dict(BASE,id="b",partition="evaluation"))
        self.assertEqual((rc,o["entries"][0]["reasons"]),(1,["partition-conflict"]))
    def test_conflicts(self):
        rc,o=self.run_rows(BASE,dict(BASE,id="b",size=11,media="text-csv",license="other"))
        self.assertEqual((rc,o["entries"][0]["reasons"]),(1,["license-not-allowed","size-conflict","media-conflict","license-conflict"]))
    def test_duplicate_ids(self):
        self.assertEqual(self.run_rows(BASE,dict(BASE,sha256="b"*64)),(2,None))
    def test_duplicate_key(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1,"records":[],"licenses":[]}'),(2,None))
    def test_bad_hash(self):
        self.assertEqual(self.run_rows(dict(BASE,sha256="ab")),(2,None))
    def test_bool_size(self):
        self.assertEqual(self.run_rows(dict(BASE,size=True)),(2,None))
    def test_mixed_groups(self):
        rc,o=self.run_rows(BASE,dict(BASE,id="b",sha256="b"*64,approved=False))
        self.assertEqual((rc,o["ready"],o["held"],o["ready_unique_bytes"]),(1,1,1,10))
    def test_order_invariant(self):
        b=dict(BASE,id="b",source="archive")
        self.assertEqual(self.run_rows(BASE,b),self.run_rows(b,BASE))
    def test_large(self):
        rows=[dict(BASE,id=f"sample-{n}",sha256=f"{n:064x}") for n in range(10000)]
        rc,o=self.run_rows(*rows)
        self.assertEqual((rc,o["ready"],o["ready_unique_bytes"]),(0,10000,100000))
