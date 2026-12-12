import json,subprocess,sys,unittest
from pathlib import Path
from tool import evaluate
ROOT=Path(__file__).parent
def example():return json.loads((ROOT/"example.json").read_text())
class Tests(unittest.TestCase):
    def test_inheritance_precedence_default(self):
        a,b,c=evaluate(example())["decisions"]
        self.assertEqual([r["decision"] for r in (a,b,c)],["allow","deny","deny"])
        self.assertEqual(a["allow_grants"],["g1"]);self.assertEqual(b["deny_grants"],["g2"])
        self.assertEqual(b["allow_grants"],["g3"])
    def test_group_cycle_terminates(self):
        d=example();d["memberships"].append({"member":"department","group":"team"})
        self.assertEqual(evaluate(d)["mismatches"],0)
    def test_unrecognized_member_rejected(self):
        d=example();d["memberships"][0]["member"]="unknown"
        with self.assertRaises(ValueError):evaluate(d)
    def test_bad_grant_rejected(self):
        d=example();d["grants"][0]["effect"]="other"
        with self.assertRaises(ValueError):evaluate(d)
    def test_expected_mismatch(self):
        d=example();d["requests"][0]["expected"]="deny"
        self.assertEqual(evaluate(d)["mismatches"],1)
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(json.loads(p.stdout)["decisions"]),3)
