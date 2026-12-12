import io,json,subprocess,sys,unittest
from pathlib import Path
from tool import replay,CREDIT
ROOT=Path(__file__).parent
def rows(*records):return {"schema":"sentinel.synthetic-fixture.v1","events":list(records)}
def ev(k,t):return {"id":k,"offset_ms":t,"event":{"category":"exercise"}}
class Tests(unittest.TestCase):
    def test_order_and_ties(self):
        s=io.StringIO()
        self.assertEqual(replay(rows(ev("z",4),ev("b",0),ev("a",4)),s),3)
        r=[json.loads(x) for x in s.getvalue().splitlines()]
        self.assertEqual([x["fixture_id"] for x in r],["b","z","a"])
        self.assertTrue(all(x["synthetic"] for x in r))
    def test_paced_without_drift(self):
        clock=[0.0];sleeps=[]
        def sleep(dt):sleeps.append(dt);clock[0]+=dt
        replay(rows(ev("a",100),ev("b",300)),io.StringIO(),pace=2,now=lambda:clock[0],sleep=sleep)
        self.assertAlmostEqual(sum(sleeps),.15)
    def test_validates_all_before_emitting(self):
        for invalid in (ev("a",9),ev("b",-1),ev("b",True),{"id":"b","offset_ms":1,"event":[]},ev("b",3600001)):
            s=io.StringIO()
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):replay(rows(ev("a",0),invalid),s)
            self.assertEqual(s.getvalue(),"")
    def test_invalid_speed(self):
        for speed in (0,float("inf"),float("nan"),.001):
            with self.subTest(speed=speed),self.assertRaises(ValueError):replay(rows(ev("a",1000)),io.StringIO(),speed)
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],text=True,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stderr.splitlines()[0],CREDIT)
        self.assertEqual([json.loads(x)["fixture_id"] for x in p.stdout.splitlines()],["event-a","event-c","event-b"])
