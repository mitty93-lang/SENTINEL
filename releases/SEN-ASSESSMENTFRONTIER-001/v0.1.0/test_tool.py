import json, tempfile, subprocess, unittest, sys
from pathlib import Path
T=Path(__file__).resolve().with_name("tool.py")
class CLI(unittest.TestCase):
    def invoke(self,s,code):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"data.json"; f.write_text(s)
            p=subprocess.run([sys.executable,str(T),str(f)],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,code)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            if code<2: self.assertEqual(json.loads(p.stdout)["needs_review"],code)
    def test_approved(self):
        self.invoke(T.with_name("example.json").read_text(),0)
        import tool
        out=tool.audit(json.loads(T.with_name("example.json").read_text()))["pilot"]
        self.assertEqual(out["frontier"],[{"money_minor":110,"staff_minutes":80,"options":["a1","b1"]},{"money_minor":130,"staff_minutes":55,"options":["a2","b1"]},{"money_minor":150,"staff_minutes":35,"options":["a2","b2"]}])
        self.assertEqual(out["feasible_count_on_frontier"],1)
    def test_review(self): self.invoke('{"schema":1,"plans":[{"plan":"pilot","currency_minor_cap":129,"staff_minutes_cap":55,"groups":[{"group":"prepare","options":[{"option":"a1","money_minor":60,"staff_minutes":50},{"option":"a2","money_minor":80,"staff_minutes":25}]},{"group":"verify","options":[{"option":"b1","money_minor":50,"staff_minutes":30},{"option":"b2","money_minor":70,"staff_minutes":10}]}]}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
