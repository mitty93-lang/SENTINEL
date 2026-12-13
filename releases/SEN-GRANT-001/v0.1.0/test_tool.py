# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tool import CREDIT, read, reconcile

ROOT=Path(__file__).resolve().parent
FILES=("before","after","approvals")


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.docs=[json.loads((ROOT/(x+".json")).read_text()) for x in FILES]

    def test_sample_statuses(self):
        r=reconcile(*self.docs)
        self.assertEqual(r["observed_changes"],3)
        self.assertEqual(r["counts"],dict(matched=1,unexplained_change=1,approved_change_not_observed=1,
                         approval_does_not_cover_window=1,out_of_window_no_change=0))

    def test_permutations(self):
        expected=reconcile(*self.docs)
        for doc,key in zip(self.docs,("grants","grants","approvals")):
            doc[key].reverse()
        self.assertEqual(reconcile(*self.docs),expected)

    def test_scope_and_order(self):
        for key,v in (("scope","another"),("captured_at",self.docs[0]["captured_at"])):
            d=deepcopy(self.docs);d[1][key]=v
            with self.assertRaises(ValueError):
                reconcile(*d)

    def test_exact_action_and_tuple(self):
        self.docs[2]["approvals"][0]["action"]="grant"
        r=reconcile(*self.docs)
        self.assertEqual(r["counts"]["matched"],0)
        self.assertEqual(r["counts"]["unexplained_change"],2)

    def test_ambiguous_approvals(self):
        r=deepcopy(self.docs[2]["approvals"][0]);r["ticket"]="C-8"
        self.docs[2]["approvals"].append(r)
        with self.assertRaises(ValueError):
            reconcile(*self.docs)

    def test_duplicate_grants(self):
        self.docs[0]["grants"]*=2
        with self.assertRaises(ValueError):
            reconcile(*self.docs)

    def test_window_expiry(self):
        self.docs[2]["approvals"][0]["expires_at"]="2026-12-12T10:59:59Z"
        r=reconcile(*self.docs)
        self.assertEqual(r["counts"]["approval_does_not_cover_window"],2)
        self.assertEqual(r["counts"]["matched"],0)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"doc.json";f.write_text('{"scope":"a","scope":"b"}')
            with self.assertRaises(ValueError):
                read(f)

    def test_cli_evidence_and_gate(self):
        files=[ROOT/(x+".json") for x in FILES]
        cmd=[sys.executable,str(ROOT/"tool.py"),*map(str,files)]
        p=subprocess.run(cmd,text=True,capture_output=True,check=True)
        self.assertIn(CREDIT,p.stderr)
        self.assertEqual(json.loads(p.stdout)["input_sha256"],
                         {k:hashlib.sha256(path.read_bytes()).hexdigest() for k,path in zip(FILES,files)})
        self.assertEqual(subprocess.run(cmd+["--require-reconciled"],capture_output=True).returncode,3)

    def test_out_of_window_no_change_ignored_by_gate(self):
        self.docs[2]["approvals"][2]["expires_at"]="2026-12-12T09:30:00Z"
        self.assertEqual(reconcile(*self.docs)["counts"]["out_of_window_no_change"],1)
