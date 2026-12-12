import io,json,subprocess,sys,unittest
from pathlib import Path
from tool import evaluate,CREDIT
ROOT=Path(__file__).parent
HEAD="case_id,detector,expected,observed\n"
class Tests(unittest.TestCase):
    def test_confusion(self):
        with (ROOT/"example.csv").open() as f: r=evaluate(f)
        self.assertEqual([r["detectors"]["backup-monitor"][k] for k in ("tp","tn","fp","fn")],[1,1,1,1])
        self.assertEqual(r["detectors"]["backup-monitor"]["recall"],.5)
    def test_null_denominator(self):
        self.assertIsNone(evaluate(io.StringIO(HEAD+"a,b,0,0\n"))["detectors"]["b"]["precision"])
    def test_rejects_duplicate(self):
        with self.assertRaises(ValueError): evaluate(io.StringIO(HEAD+"a,b,1,1\na,b,0,1\n"))
    def test_rejects_bad_rows(self):
        for s in ("a,b,1\n","a,b,2,0\n","a,b,1,0,x\n",""):
            with self.subTest(s=s),self.assertRaises(ValueError): evaluate(io.StringIO(HEAD+s))
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.csv"),"--fail-on-mismatch"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1)
        self.assertEqual(p.stderr.strip(),CREDIT)
        self.assertEqual(len(json.loads(p.stdout)["mismatches"]),2)
