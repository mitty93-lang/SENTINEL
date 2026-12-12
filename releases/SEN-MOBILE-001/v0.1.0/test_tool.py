import json,subprocess,sys,unittest
from pathlib import Path
from tool import evaluate,permissions
ROOT=Path(__file__).parent
RAW=(ROOT/"AndroidManifest.xml").read_bytes()
def policy():return json.loads((ROOT/"policy.json").read_text())
class Tests(unittest.TestCase):
    def test_current_sdk(self):
        r=evaluate(RAW,policy());self.assertTrue(r["passed"])
        self.assertEqual(r["inactive"],["android.permission.BLUETOOTH"])
    def test_older_sdk(self):
        p=policy();p["sdk"]=22
        r=evaluate(RAW,p);self.assertEqual(r["unexpected"],["android.permission.BLUETOOTH"])
        self.assertIn("android.permission.CAMERA",r["inactive"])
    def test_missing_required(self):
        p=policy();p["allowed"].append("example.custom.FOO");p["required"].append("example.custom.FOO")
        self.assertEqual(evaluate(RAW,p)["missing_required"],["example.custom.FOO"])
    def test_dtd_rejected(self):
        with self.assertRaisesRegex(ValueError,"DOCTYPE"):permissions(b"<!DOCTYPE manifest>"+RAW,34)
    def test_invalid_policy(self):
        p=policy();p["sdk"]=True
        with self.assertRaises(ValueError):evaluate(RAW,p)
    def test_cli(self):
        q=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"AndroidManifest.xml"),str(ROOT/"policy.json")],capture_output=True,text=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertTrue(json.loads(q.stdout)["passed"])
