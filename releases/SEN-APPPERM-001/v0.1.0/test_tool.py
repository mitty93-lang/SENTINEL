# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tool import difference

ROOT = Path(__file__).resolve().parent
NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'
CAM = "android.permission.CAMERA"

def xml(body, package="com.example.app"):
    return f'<manifest {NS} package="{package}">{body}</manifest>'

def perm(name=CAM, cap=None, tag="uses-permission"):
    limit = f' android:maxSdkVersion="{cap}"' if cap is not None else ""
    return f'<{tag} android:name="{name}"{limit}/>'

class ReviewTests(unittest.TestCase):
    def run_case(self, a, b, *args):
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / v for v in ("old.xml", "new.xml")]
            for p, x in zip(paths, (a,b)):
                p.write_text(x, encoding="utf-8")
            return subprocess.run([sys.executable, str(ROOT/"tool.py"), *map(str,paths), *args],
                                  capture_output=True, text=True, timeout=20)

    def test_wider_api_range_gates(self):
        x = self.run_case(xml(perm(cap=32)), xml(perm(cap=34)), "--fail-on-unapproved")
        self.assertEqual(x.returncode,1)
        self.assertEqual(json.loads(x.stdout)["changes"][0]["newly_requested"], [[33,34]])
        self.assertIn("Adam Joseph Rivers",x.stderr)

    def test_removed_range(self):
        x = self.run_case(xml(perm(cap=34)), xml(perm(cap=32)), "--fail-on-unapproved")
        self.assertEqual(x.returncode,0)
        self.assertEqual(json.loads(x.stdout)["changes"][0]["no_longer_requested"], [[33,34]])

    def test_approval(self):
        x = self.run_case(xml(""),xml(perm()),"--allow",CAM,"--fail-on-unapproved")
        self.assertEqual(x.returncode,0)
        self.assertEqual(json.loads(x.stdout)["requires_approval"],0)

    def test_sdk23_and_min(self):
        x = self.run_case(xml(""),xml('<uses-sdk android:minSdkVersion="24"/>'+perm(cap=29,tag="uses-permission-sdk-23")), "--max-api","28")
        self.assertEqual(json.loads(x.stdout)["changes"][0]["newly_requested"],[[24,28]])

    def test_duplicates_union(self):
        x = self.run_case(xml(perm(cap=31)),xml(perm(cap=22)+perm(cap=31,tag="uses-permission-sdk-23")))
        self.assertEqual(json.loads(x.stdout)["changes"],[])

    def test_dtd(self):
        self.assertEqual(self.run_case(xml(""), "<!DOCTYPE manifest>"+xml("")).returncode,2)

    def test_package_mismatch(self):
        self.assertEqual(self.run_case(xml(""),xml("", "example.different")).returncode,2)

    def test_unresolved(self):
        self.assertEqual(self.run_case(xml(""),xml(perm("${placeholder}"))).returncode,2)

    def test_invalid_max(self):
        self.assertEqual(self.run_case(xml(""),xml(perm(cap=0))).returncode,2)

    def test_app_defined_permission_not_request(self):
        self.assertEqual(json.loads(self.run_case(xml(""),xml(perm(tag="permission"))).stdout)["changes"],[])

    def test_disjoint_and_split(self):
        self.assertEqual(difference([(1,5),(8,13)],[(2,4),(9,14)]),[(1,1),(5,5),(8,8)])

    def test_large_manifest(self):
        p = "".join(perm(f"com.example.P{i}") for i in range(10000))
        x = self.run_case(xml(p),xml(p+perm()),"--max-api","36")
        self.assertEqual([r["name"] for r in json.loads(x.stdout)["changes"]],[CAM])

    def test_public_example(self):
        x = self.run_case((ROOT/"example-old.xml").read_text(),(ROOT/"example-new.xml").read_text(),"--max-api","36")
        self.assertEqual(json.loads(x.stdout)["changes"][0]["newly_requested"],[[33,36]])

if __name__ == "__main__":
    unittest.main()
