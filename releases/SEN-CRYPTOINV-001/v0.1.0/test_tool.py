# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tool

ROOT = Path(__file__).parent
EX = ROOT / "example-usage.json"
RP = ROOT / "example-rules.json"


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.export, self.digest = tool.read(EX)
        self.rules, _ = tool.read(RP)

    def build(self, *exports):
        return tool.compile_inventory(exports or [(self.export,self.digest)],self.rules)

    def test_normalization_and_evidence(self):
        r=self.build()
        row=next(x for x in r["inventory"] if x["algorithm"]=="RSA-2048")
        self.assertEqual(row["declared_labels"],["RSA 2048","RSA-2048"])
        self.assertEqual(row["evidence"],[{"input_sha256":self.digest,"id":key} for key in ("CHANGE-82","DOC-19")])
        self.assertEqual(r["review_rows"],1)

    def test_distinct_versions(self):
        rec={**self.export["records"][0],"version":"3.3"}
        self.export["records"].append(rec)
        r=self.build()
        self.assertEqual({x["version"] for x in r["inventory"] if x["algorithm"]=="RSA-2048"},{"3.2","3.3"})
        self.assertEqual(r["assets_per_algorithm"]["RSA-2048"],1)

    def test_rule_does_not_infer_status(self):
        r=self.build()
        self.assertEqual(next(x for x in r["inventory"] if x["algorithm"]=="ML-DSA-65")["review_reasons"],[])

    def test_owner_conflict(self):
        other=copy.deepcopy(self.export)
        other["records"][3]["owner"]="other-team"
        r=self.build((self.export,self.digest),(other,"b"*64))
        self.assertEqual(r["review_rows"],2)
        aes=next(x for x in r["inventory"] if x["algorithm"]=="AES-256-GCM")
        self.assertEqual(aes["review_reasons"],["owner_conflict"])
        self.assertEqual(aes["owners"],["archive-team","other-team"])

    def test_repeated_input_does_not_inflate(self):
        a=(self.export,self.digest)
        self.assertEqual(self.build(a,a),self.build(a))

    def test_order_independence(self):
        other=copy.deepcopy(self.export)
        other["records"].reverse()
        a,b=(self.export,self.digest),(other,"b"*64)
        self.assertEqual(self.build(a,b),self.build(b,a))

    def test_reject_unknown_metadata(self):
        self.export["records"][0]["extra"]="unexpected"
        with self.assertRaisesRegex(ValueError,"unexpected"):
            self.build()

    def test_invalid_purpose_type(self):
        self.export["records"][0]["purpose"]=[]
        with self.assertRaisesRegex(ValueError,"identifier"):
            self.build()

    def test_alias_cycle(self):
        self.rules["aliases"]["RSA-2048"]="RSA 2048"
        with self.assertRaisesRegex(ValueError,"chain"):
            self.build()

    def test_read_duplicate_keys_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.json"
            p.write_text('{"schema":0,"schema":1}')
            with self.assertRaisesRegex(ValueError,"duplicate"):
                tool.read(p)
            p.write_bytes(b" "*(tool.LIMIT+1))
            with self.assertRaisesRegex(ValueError,"2 MiB"):
                tool.read(p)

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"tool.py"),"--rules",str(RP)]
        ok=subprocess.run(cmd+[str(EX)],capture_output=True,check=True)
        result=json.loads(ok.stdout)
        self.assertIn("Adam Joseph Rivers",ok.stderr.decode())
        self.assertEqual(len(result["inventory"]),3)
        self.assertEqual(result["rules_sha256"],tool.read(RP)[1])
        bad=subprocess.run(cmd+[str(RP)],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertEqual(bad.stdout,b"")
