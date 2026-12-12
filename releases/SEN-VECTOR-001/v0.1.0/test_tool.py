import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import reconcile,unique

ROOT=Path(__file__).resolve().parent
A=json.loads((ROOT/"advisories.json").read_text())
R=json.loads((ROOT/"records.json").read_text())

class Tests(unittest.TestCase):
    def test_counts(self):
        x=reconcile(A,R)
        self.assertEqual(x["counts"],{"receipt_recorded":1,"missing_receipt":1,"missing_record":1})
        self.assertFalse(x["complete"])
        self.assertNotIn("fic-rec-001",json.dumps(x))

    def test_receipt_does_not_close_open(self):
        r={"id":"DEMO-001","status":"open","receipt":"fic-rec-001"}
        self.assertEqual(reconcile(A[:1],[r])["counts"],{"open":1})

    def test_unknown_local_record(self):
        self.assertEqual(reconcile(A[:1],R)["out_of_scope_local_ids"],["DEMO-002"])

    def test_complete(self):
        self.assertTrue(reconcile(A[:1],R[:1])["complete"])

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate advisory"):
            reconcile(A+[A[0]],R)
        with self.assertRaisesRegex(ValueError,"duplicate JSON"):
            json.loads('{"id":"a","id":"b"}',object_pairs_hook=unique)

    def test_citation_credentials_rejected(self):
        with self.assertRaisesRegex(ValueError,"HTTPS citation"):
            reconcile([{**A[0],"source":"https://user@example.invalid/doc"}],R)

    def test_cli(self):
        a=[sys.executable,str(ROOT/"tool.py"),str(ROOT/"advisories.json")]
        x=subprocess.run([*a,str(ROOT/"records.json")],capture_output=True,text=True)
        self.assertEqual(x.returncode,1,x.stderr)
        self.assertEqual(json.loads(x.stdout),reconcile(A,R))
        y=subprocess.run([*a,str(ROOT/"missing.json")],capture_output=True,text=True)
        self.assertEqual(y.returncode,2)
        self.assertFalse(y.stdout)
