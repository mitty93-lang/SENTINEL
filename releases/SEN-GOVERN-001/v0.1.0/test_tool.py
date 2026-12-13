import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import audit, CREDIT

RAW=Path("example.json").read_bytes()

class Tests(unittest.TestCase):
    def check(self,p):
        return audit(json.dumps(p).encode())

    def test_example(self):
        p=audit(RAW)
        self.assertTrue(p["ready"])
        self.assertEqual(p["plan_sha256"],hashlib.sha256(RAW).hexdigest())
        self.assertEqual(p["participants"],4)

    def test_distinct_owners(self):
        d=json.loads(RAW);d["roles"]["observer"]="P-1";d["roles"]["stop_owner"]="outside"
        self.assertEqual([r["code"] for r in self.check(d)["issues"]],["role_overlap","roles_outside_roster"])

    def test_no_real_systems(self):
        d=json.loads(RAW);d["controls"]["no_real_systems"]=False
        self.assertEqual(self.check(d)["issues"],[{"code":"no_real_systems_not_declared","count":1}])

    def test_revoked_and_pending(self):
        d=json.loads(RAW)
        d["participants"][0].update(decision="declined",valid_through=None)
        d["participants"][1].update(decision="pending",recorded_at=None,valid_through=None)
        self.assertEqual([r["code"] for r in self.check(d)["issues"]],["consent_declined","consent_pending"])

    def test_consent_cutoff_normalizes_offsets(self):
        d=json.loads(RAW)
        d["participants"][0].update(recorded_at="2026-12-13T09:00:00-05:00",valid_through="2026-12-13T09:59:59-05:00")
        self.assertEqual([r["code"] for r in self.check(d)["issues"]],
                         ["consent_not_before_start","consent_expires_during_exercise"])

    def test_retention_limit(self):
        d=json.loads(RAW);d["retention_days"]=31
        self.assertEqual(self.check(d)["issues"],[{"code":"retention_exceeds_30_days","count":1}])

    def test_private_ids_not_echoed(self):
        d=json.loads(RAW);d["participants"][-1]["id"]="PRIVATE-ID"
        self.assertNotIn("PRIVATE-ID",json.dumps(self.check(d)))

    def test_duplicates_rejected(self):
        d=json.loads(RAW);d["participants"][-1]["id"]="P-1"
        with self.assertRaisesRegex(ValueError,"Duplicate participant"):
            self.check(d)
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            audit(RAW.replace(b'"id": "continuity-tabletop"',b'"id":"x","id":"y"'))

    def test_invalid_inputs(self):
        for key,value in (("end","2026-12-15T15:00:00Z"),("start","2026-12-13T10:00:00"),("retention_days",True)):
            d=json.loads(RAW);d[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.check(d)

    def test_real_cli(self):
        p=subprocess.run([sys.executable,"tool.py","example.json"],capture_output=True,text=True,check=True)
        self.assertTrue(json.loads(p.stdout)["ready"])
        self.assertIn(CREDIT,p.stderr)

    def test_real_cli_block_and_invalid(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"review.json";d=json.loads(RAW);d["controls"]["stop_available"]=False
            f.write_text(json.dumps(d))
            cmd=[sys.executable,"tool.py",str(f)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            f.write_text("{}")
            p=subprocess.run(cmd,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
