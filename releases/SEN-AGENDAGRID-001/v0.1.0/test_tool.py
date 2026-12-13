# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
REQ=dict(objective="service-continuity",roles=["operations","support"],min_sessions=1)
BASE=dict(id="discussion-one",minutes=30,roles=["operations","support"],objectives=["service-continuity"])
class CLI(unittest.TestCase):
    def run_rows(self,*rows,required=(REQ,),raw=None):
        packet=dict(schema=1,required=required,sessions=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"agenda.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def test_covered(self):
        rc,r=self.run_rows(BASE)
        self.assertEqual((rc,r["objectives"][0]["status"],r["agenda_minutes"]),(0,"covered",30))
    def test_roles_missing(self):
        rc,r=self.run_rows(dict(BASE,roles=["operations"]))
        self.assertEqual((rc,r["objectives"][0]["partial_sessions"][0]["missing_roles"]),(1,["support"]))
    def test_roles_not_pooled(self):
        rc,r=self.run_rows(dict(BASE,roles=["operations"]),dict(BASE,id="discussion-two",roles=["support"]))
        self.assertEqual((rc,r["objectives"][0]["qualified_sessions"]),(1,[]))
    def test_required_repetition(self):
        rc,r=self.run_rows(BASE,required=(dict(REQ,min_sessions=2),))
        self.assertEqual((rc,r["counts"]),(1,{"partial":1}))
    def test_missing_objective(self):
        rc,r=self.run_rows(BASE,required=(REQ,dict(REQ,objective="staff-handoff")))
        self.assertEqual((rc,r["counts"]),(1,{"covered":1,"missing":1}))
    def test_coverage_multiple_objectives(self):
        second=dict(REQ,objective="staff-handoff")
        rc,r=self.run_rows(dict(BASE,objectives=["service-continuity","staff-handoff"]),required=(REQ,second))
        self.assertEqual((rc,r["counts"],r["agenda_minutes"]),(0,{"covered":2},30))
    def test_unknown_objective(self):
        self.assertEqual(self.run_rows(dict(BASE,objectives=["other"])),(2,None))
    def test_bad_duration(self):
        self.assertEqual(self.run_rows(dict(BASE,minutes=True)),(2,None))
    def test_dupes(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_duplicate_role(self):
        self.assertEqual(self.run_rows(dict(BASE,roles=["support","support"])),(2,None))
    def test_duplicate_json_key(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
    def test_large(self):
        rc,r=self.run_rows(*(dict(BASE,id=f"discussion-{i}") for i in range(10000)))
        self.assertEqual((rc,r["session_count"],r["agenda_minutes"]),(0,10000,300000))
