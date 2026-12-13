import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT, audit

RAW=Path("example.json").read_bytes()

class TestReview(unittest.TestCase):
    def check(self,p):
        return audit(json.dumps(p).encode())

    def test_example(self):
        out=audit(RAW)
        self.assertFalse(out["ready"])
        e=out["evidence"][0]
        self.assertEqual((e["approvals"],e["required"]),(1,2))
        self.assertEqual([r["status"] for r in e["review_receipts"]],["self_review","eligible","stale_revision"])
        self.assertEqual(out["input_sha256"],hashlib.sha256(RAW).hexdigest())

    def test_replay_with_current_hash(self):
        d=json.loads(RAW)
        d["reviews"][2]["sha256"]=d["evidence"][0]["sha256"]
        self.assertTrue(self.check(d)["ready"])

    def test_current_rejection_dominates(self):
        d=json.loads(RAW)
        d["evidence"][0]["quorum"]=1
        d["reviews"][2]["sha256"]=d["evidence"][0]["sha256"]
        d["reviews"][2]["decision"]="reject"
        e=self.check(d)["evidence"][0]
        self.assertEqual((e["approvals"],e["current_rejections"],e["ready"]),(1,1,False))

    def test_early_review(self):
        d=json.loads(RAW);d["reviews"][1]["at"]="2026-12-13T07:59:59-05:00"
        self.assertEqual(self.check(d)["evidence"][0]["review_receipts"][1]["status"],"before_ready")

    def test_same_instant_approval(self):
        d=json.loads(RAW);d["reviews"][1]["at"]="2026-12-13T08:00:00-05:00"
        self.assertEqual(self.check(d)["evidence"][0]["review_receipts"][1]["status"],"eligible")

    def test_unlisted_reviewer(self):
        d=json.loads(RAW);d["reviews"][1]["reviewer"]="Not-Listed"
        x=self.check(d)["evidence"][0]
        self.assertEqual(x["approvals"],0)
        self.assertIn("unlisted_reviewer",[r["status"] for r in x["review_receipts"]])

    def test_duplicate_case_insensitive_receipt(self):
        d=json.loads(RAW);d["reviews"].append({**d["reviews"][1],"reviewer":"reviewer-1"})
        with self.assertRaisesRegex(ValueError,"duplicate receipt"):
            self.check(d)

    def test_invalid_dates(self):
        for t in ("2026-12-13T14:00:01Z","2026-12-13T12:00:00","2026-02-30T12:00:00Z"):
            d=json.loads(RAW);d["reviews"][0]["at"]=t
            with self.subTest(t=t),self.assertRaises(ValueError):
                self.check(d)

    def test_invalid_schema(self):
        d=json.loads(RAW);d["evidence"][0]["quorum"]=True
        with self.assertRaises(ValueError):
            self.check(d)
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            audit(RAW.replace(b'"assessment":',b'"assessment":"spoof","assessment":'))

    def test_cli_checks_real_example_revision(self):
        h=hashlib.sha256(Path("example-evidence.txt").read_bytes()).hexdigest()
        self.assertEqual(json.loads(RAW)["evidence"][0]["sha256"],h)
        p=subprocess.run([sys.executable,"tool.py","example.json","--require-ready"],text=True,capture_output=True)
        self.assertEqual(p.returncode,1)
        self.assertIn(CREDIT,p.stderr)
        self.assertFalse(json.loads(p.stdout)["ready"])

    def test_cli_ready_and_invalid(self):
        d=json.loads(RAW);d["reviews"][2]["sha256"]=d["evidence"][0]["sha256"]
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"case.json";f.write_text(json.dumps(d))
            cmd=[sys.executable,"tool.py",str(f),"--require-ready"]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            f.write_text("{}")
            p=subprocess.run(cmd,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
