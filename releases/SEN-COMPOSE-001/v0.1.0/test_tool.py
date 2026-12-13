# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT,assess,source

ROOT=Path(__file__).resolve().parent

class ComposeTests(unittest.TestCase):
    def setUp(self):
        self.p=ROOT/"example-compose.json"
        self.d=json.loads(self.p.read_text())

    def test_sample(self):
        r=assess(self.d)
        self.assertEqual(r["counts"]["priority"],2)
        self.assertEqual(r["services"][0]["findings"],[])
        self.assertEqual(r["services"][1]["writable_bind_count"],1)

    def test_no_raw_evidence_values(self):
        s=json.dumps(assess(self.d))
        for v in ("/demo/", "placeholder-not-a-secret","example.invalid","DEMO"):
            self.assertNotIn(v,s)

    def test_image_default_unknown(self):
        d={"services":{"one":{}}}
        r=assess(d)["services"][0]
        self.assertEqual(r["declared_user_mode"],"image_default")
        self.assertNotIn("root_user",[x["rule"] for x in r["findings"]])

    def test_numeric_root_spellings(self):
        for u in ("root","0:12","000:1"):
            with self.subTest(u=u):
                self.assertEqual(assess({"services":{"s":{"user":u}}})["services"][0]["declared_user_mode"],"root")

    def test_conflicting_security_options_and_profile(self):
        d={"services":{"one":{"security_opt":["no-new-privileges","no-new-privileges:false","seccomp:unconfined"]}}}
        r=assess(d)["services"][0]
        self.assertFalse(r["no_new_privileges"])
        self.assertIn("security_profiles_unconfined",[x["rule"] for x in r["findings"]])

    def test_mount_types(self):
        d={"services":{"one":{"volumes":[{"type":"volume"},{"type":"bind","read_only":True},{"type":"bind"}]}}}
        self.assertEqual(assess(d)["services"][0]["writable_bind_count"],1)

    def test_short_syntax_and_bad_bool(self):
        for row in ({"volumes":["a:b"]},{"read_only":"true"},{"privileged":1}):
            with self.subTest(row=row),self.assertRaises(ValueError):assess({"services":{"one":row}})

    def test_caps_and_namespaces(self):
        r=assess({"services":{"one":{"pid":"host","ipc":"host","cap_add":["DEMO_CAP"]}}})["services"][0]
        f={x["rule"]:x for x in r["findings"]}
        self.assertEqual(f["host_namespace"]["fields"],["pid","ipc"])
        self.assertIn("capabilities_added",f)
        self.assertNotIn("DEMO_CAP",json.dumps(r))

    def test_duplicate_input(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"compose.json";p.write_text('{"services":{},"services":{}}')
            with self.assertRaises(ValueError):source(p)

    def test_project_at_bound(self):
        r=assess({"services":{f"svc{i}":{"user":"1001","read_only":True,"security_opt":["no-new-privileges"]} for i in range(3000)}})
        self.assertEqual(r["services_with_findings"],0)
        self.assertEqual(len(r["services"]),3000)

    def test_cli_gate_and_hash(self):
        cli=[sys.executable,str(ROOT/"tool.py"),str(self.p),"--fail-on-priority"]
        r=subprocess.run(cli,text=True,capture_output=True)
        self.assertEqual(r.returncode,3)
        self.assertIn(CREDIT,r.stderr)
        h=hashlib.sha256(self.p.read_bytes()).hexdigest()
        self.assertEqual(json.loads(r.stdout)["export_sha256"],h)
        csvout=subprocess.run(cli+["--format","csv"],text=True,capture_output=True)
        self.assertTrue(all(x["export_sha256"]==h for x in csv.DictReader(csvout.stdout.splitlines())))

    def test_input_has_no_partial_output(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text('{"services":{"sample":{"volumes":["a:b"]}}}')
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b""))
