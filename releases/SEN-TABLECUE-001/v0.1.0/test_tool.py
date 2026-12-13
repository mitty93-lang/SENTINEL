# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
A=dict(id="introductions",duration=10,after=[],not_before=0,due_by=None)
B=dict(id="handoff",duration=20,after=["introductions"],not_before=0,due_by=None)
class CLI(unittest.TestCase):
    def run_cli(self,*rows,window=60,raw=None):
        data=dict(schema=1,window_minutes=window,cues=rows)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"agenda.json"; f.write_text(raw if raw is not None else json.dumps(data))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_chain(self):
        rc,r=self.run_cli(B,A); self.assertEqual((rc,r["minimum_elapsed_minutes"],r["cues"][1]["earliest_start"]),(0,30,10))
    def test_fork_not_summed(self):
        rc,r=self.run_cli(A,B,dict(B,id="discussion"))
        self.assertEqual((rc,r["minimum_elapsed_minutes"]),(0,30))
    def test_join_latest_parent(self):
        c=dict(B,id="closing",after=["introductions","handoff"])
        rc,r=self.run_cli(A,B,c)
        self.assertEqual((rc,r["minimum_elapsed_minutes"]),(0,50))
    def test_earliest_release(self):
        rc,r=self.run_cli(A,dict(B,not_before=25))
        self.assertEqual((rc,r["minimum_elapsed_minutes"]),(0,45))
    def test_local_deadline_propagates(self):
        rc,r=self.run_cli(A,dict(B,due_by=29))
        self.assertEqual((rc,r["cues"][0]["slack_minutes"],r["needs_review"]),(1,-1,2))
    def test_window_overrun(self):
        rc,r=self.run_cli(A,B,window=29)
        self.assertEqual((rc,r["needs_review"]),(1,2))
    def test_exact_fit(self):
        rc,r=self.run_cli(A,B,window=30)
        self.assertEqual((rc,r["needs_review"]),(0,0))
    def test_cycle(self):
        self.assertEqual(self.run_cli(dict(A,after=["handoff"]),B),(2,None))
    def test_unknown_edge(self):
        self.assertEqual(self.run_cli(A,dict(B,after=["not-present"])),(2,None))
    def test_duplicate_id(self):
        self.assertEqual(self.run_cli(A,A),(2,None))
    def test_duplicate_json(self):
        self.assertEqual(self.run_cli(raw='{"schema":1,"schema":1}'),(2,None))
    def test_deep_chain(self):
        rows=[dict(A,id=f"cue-{i}",duration=1,after=[f"cue-{i-1}"] if i else []) for i in range(10000)]
        rc,r=self.run_cli(*rows,window=10000)
        self.assertEqual((rc,r["minimum_elapsed_minutes"],r["needs_review"]),(0,10000,0))
