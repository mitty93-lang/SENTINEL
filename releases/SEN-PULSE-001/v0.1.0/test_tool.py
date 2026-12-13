import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import CREDIT, summarize, parse_plan

P=Path("example-plan.json").read_bytes()
E=Path("example.csv").read_bytes()

class Tests(unittest.TestCase):
    def test_sample(self):
        r=summarize(P,E)
        a=r["feeds"][0]
        self.assertEqual((a["expected_slots"],a["evidenced_slots"]), (5,2))
        self.assertEqual([x["slots"] for x in a["missing_intervals"]],[2,1])
        self.assertEqual((a["duplicate_observations"],a["out_of_window"],a["outside_tolerance"]),(1,1,1))
        self.assertFalse(r["complete"])

    def test_repeated_offsets_are_same_instant(self):
        q=E.replace(b"12:03:05Z\ntest-feed,2026-12-13T12:03:05Z",b"12:03:05Z\ntest-feed,2026-12-13T07:03:05-05:00")
        self.assertEqual(summarize(P,q)["feeds"][0],summarize(P,E)["feeds"][0])

    def test_empty_evidence(self):
        r=summarize(P,b"feed_id,observed_at\n")["feeds"][0]
        self.assertEqual(r["missing_intervals"],[{"first_expected":"2026-12-13T12:00:00Z","end_exclusive":"2026-12-13T12:05:00Z","slots":5}])

    def test_window_and_tolerance_boundaries(self):
        q=b"feed_id,observed_at\ntest-feed,2026-12-13T12:00:10Z\ntest-feed,2026-12-13T11:59:59Z"
        r=summarize(P,q)["feeds"][0]
        self.assertEqual((r["evidenced_slots"],r["out_of_window"]),(1,1))

    def test_same_slot_distinct_observations(self):
        q=b"feed_id,observed_at\ntest-feed,2026-12-13T12:00:05Z\ntest-feed,2026-12-13T12:00:00Z"
        r=summarize(P,q)["feeds"][0]
        self.assertEqual((r["evidenced_slots"],r["duplicate_observations"]),(1,0))

    def test_invalid_inputs(self):
        for q in (b"foo,bar\n",E.replace(b"test-feed",b"other"),E.replace(b"12:03:05Z",b"12:03:05"),E.replace(b"12:03:05Z",b"00:90:05Z")):
            with self.subTest(q=q),self.assertRaises(ValueError):
                summarize(P,q)

    def test_bad_config(self):
        for q in (P.replace(b":60",b":61"),P.replace(b":10",b":60"),P.replace(b":60",b":true"),P.replace(b'"start":',b'"end":"2026-12-13T12:01:00Z","start":')):
            with self.subTest(q=q),self.assertRaises(ValueError):
                parse_plan(q)

    def test_closed_gaps(self):
        q=b"feed_id,observed_at\n"+b"".join(f"test-feed,2026-12-13T12:0{k}:00Z\n".encode() for k in range(5))
        self.assertTrue(summarize(P,q)["complete"])

    def test_actual_entrypoint(self):
        cmd=[sys.executable,"tool.py","example-plan.json","example.csv"]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,0)
        self.assertIn(CREDIT,p.stderr)
        self.assertEqual(json.loads(p.stdout)["evidence_sha256"],hashlib.sha256(E).hexdigest())
        self.assertEqual(subprocess.run(cmd+["--fail-on-gap"],capture_output=True).returncode,1)

    def test_missing_file(self):
        p=subprocess.run([sys.executable,"tool.py","example-plan.json","missing.csv"],capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,b""))

    def test_bulk_evidence(self):
        q=b"feed_id,observed_at\n"+b"test-feed,2026-12-13T12:00:00Z\n"*10000
        self.assertEqual(summarize(P,q)["feeds"][0]["duplicate_observations"],9999)
