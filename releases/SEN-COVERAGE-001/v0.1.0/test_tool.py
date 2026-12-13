# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
import tool

ROOT=Path(__file__).parent
A=ROOT/"example-unit.xml"; B=ROOT/"example-integration.xml"

class Tests(unittest.TestCase):
    def setUp(self):self.a=A.read_bytes(); self.b=B.read_bytes()

    def test_declared_union(self):
        r=tool.merge([self.a,self.b])
        self.assertEqual(r["coverage"],{"covered":3,"instrumented":5})
        self.assertEqual([x["filename"] for x in r["files"]],["src/example.py","src/extra.py"])

    def test_no_hit_count_or_method_inflation(self):
        r=tool.merge([self.a,self.b])
        self.assertEqual([x["covered"] for x in r["files"][0]["lines"]],[True,True,False,False])

    def test_repeated_report_is_idempotent(self):
        self.assertEqual(tool.merge([self.a,self.b,self.a]),tool.merge([self.a,self.b]))

    def test_order_and_separator_normalization(self):
        self.assertEqual(tool.merge([self.a,self.b]),tool.merge([self.b,self.a]))
        r=tool.merge([self.a,self.b.replace(b"src/example",b"src"+bytes([92])+b"example")])
        self.assertEqual(r["coverage"],{"covered":3,"instrumented":5})

    def test_reject_nonrelative_labels(self):
        for s in (b"/src/example.py",b"../example.py",b"C:/src/example.py",b"src//example.py"):
            with self.assertRaisesRegex(ValueError,"relative"):tool.merge([self.b.replace(b"src/example.py",s)])

    def test_bounded_and_reject_unknown_doctype(self):
        with self.assertRaisesRegex(ValueError,"2 MiB"):tool.merge([b" "*(tool.LIMIT+1)])
        with self.assertRaisesRegex(ValueError,"declarations"):tool.merge([b"<!DOCTYPE coverage><coverage/>"])

    def test_bad_line_count_rejected(self):
        with self.assertRaisesRegex(ValueError,"hit count"):tool.merge([self.b.replace(b'hits="5"',b'hits="-1"')])

    def test_lcov_checks(self):
        lines=list(tool.lcov(tool.merge([self.a,self.b])))
        self.assertIn("DA:1,1",lines);self.assertIn("DA:3,0",lines)
        self.assertEqual(lines.count("end_of_record"),2)

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"tool.py"),str(A),str(B)]
        r=subprocess.run(cmd,capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertEqual(json.loads(r.stdout)["report_sha256"],sorted(hashlib.sha256(b).hexdigest() for b in (self.a,self.b)))
        self.assertIn(b"SF:src/extra.py",subprocess.check_output(cmd+["--format","lcov"]))
