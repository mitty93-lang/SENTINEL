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
    def test_approved(self): self.invoke(T.with_name("example.json").read_text(),0)
    def test_review(self): self.invoke('{"schema":1,"rooms":[{"room":"classroom-a","seat_capacity":20,"accessible_capacity":3}],"bookings":[{"booking":"group-one","start_utc":"09:00","end_utc":"10:00","seats":15,"accessible_seats":2,"room":"classroom-a","day":"2026-12-14"},{"booking":"group-two","start_utc":"09:30","end_utc":"10:30","seats":6,"accessible_seats":2,"room":"classroom-a","day":"2026-12-14"},{"booking":"group-three","start_utc":"10:30","end_utc":"11:00","seats":20,"accessible_seats":3,"room":"classroom-a","day":"2026-12-14"}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
