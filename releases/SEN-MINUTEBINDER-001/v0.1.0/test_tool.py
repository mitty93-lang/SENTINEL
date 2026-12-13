# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
DOC=dict(id="notes-a",kind="minutes",recorded="2026-12-05",owner="facilitator",sha256="a"*64)
WIT=dict(id="witness-a",document="notes-a",reviewer="scribe",observed="2026-12-06",sha256="a"*64,outcome="confirm")
POL=dict(kind="minutes",min_witnesses=1)
class CLI(unittest.TestCase):
    def run_cli(self,*w,docs=(DOC,),req=(POL,),raw=None,cutoff="2026-12-10"):
        packet=dict(schema=1,starts="2026-12-02",closes="2026-12-05",cutoff=cutoff,required=req,documents=docs,witnesses=w)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"evidence.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_ok(self):
        rc,r=self.run_cli(WIT); self.assertEqual((rc,r["kinds"][0]["accepted"]),(0,1))
    def test_owner_not_independent(self):
        rc,r=self.run_cli(dict(WIT,reviewer="facilitator"))
        self.assertEqual((rc,r["documents"][0]["issues"]),(1,["insufficient-independent-witnesses"]))
    def test_witness_count_per_reviewer(self):
        rc,r=self.run_cli(WIT,dict(WIT,id="witness-b"),req=(dict(POL,min_witnesses=2),))
        self.assertEqual((rc,r["documents"][0]["matching_independent_witnesses"]),(1,1))
    def test_no_digest_substitution(self):
        rc,r=self.run_cli(WIT,dict(WIT,id="witness-b",sha256="b"*64))
        self.assertEqual((rc,r["documents"][0]["contradictory_witness_records"]),(1,["witness-b"]))
    def test_latest_supersedes_earlier(self):
        rc,r=self.run_cli(dict(WIT,outcome="dispute"),dict(WIT,id="later",observed="2026-12-08"))
        self.assertEqual((rc,r["missing_kinds"]),(0,0))
    def test_outside_window(self):
        rc,r=self.run_cli(WIT,docs=(dict(DOC,recorded="2026-12-06"),))
        self.assertEqual((rc,r["documents"][0]["issues"]),(1,["outside-exercise-window"]))
    def test_future_witness(self):
        rc,r=self.run_cli(dict(WIT,observed="2026-12-11"))
        self.assertEqual((rc,r["missing_kinds"]),(1,1))
    def test_missing_kind(self):
        rc,r=self.run_cli(WIT,req=(POL,dict(POL,kind="decisions")))
        self.assertEqual((rc,r["missing_kinds"]),(1,1))
    def test_witness_predates_doc(self):
        self.assertEqual(self.run_cli(dict(WIT,observed="2026-12-04")),(2,None))
    def test_duplicate_ref(self):
        self.assertEqual(self.run_cli(WIT,WIT),(2,None))
    def test_duplicate_key(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        docs=[dict(DOC,id=f"doc-{i}") for i in range(10000)]
        e=[dict(WIT,id=f"wit-{i}",document=x["id"]) for i,x in enumerate(docs)]
        rc,r=self.run_cli(*e,docs=docs)
        self.assertEqual((rc,r["kinds"][0]["accepted"]),(0,10000))
