# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
        self.inv=self.d["inventory"]["entries"]
        self.labels=self.d["label"]["entries"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"packet"
            p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        if code==2: self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]),64)
        return j
    def test_review_remains_open(self):
        self.assertEqual(self.cli(1)["rows"][1]["findings"],["unresolved_owner_review"])
    def test_excepted_only_not_required_in_label(self):
        self.inv[1]["disposition"]="except"
        self.assertEqual(self.cli(0)["rows"][1]["exception_receipts"],["review-202"])
    def test_disclose_missing(self):
        self.inv[1]["disposition"]="disclose"
        self.assertEqual(self.cli(1)["rows"][1]["findings"],["missing_label_entry"])
    def test_label_without_basis(self):
        self.inv.pop(0)
        self.assertEqual(self.cli(1)["rows"][0]["findings"],["no_disclose_inventory_basis"])
    def test_multi_source_unresolved_blocks_matching_label(self):
        self.inv.append(dict(self.inv[0],flow_source="sdk",disposition="review"))
        self.assertEqual(self.cli(1)["rows"][0]["findings"],["unresolved_owner_review"])
    def test_repeat_flow_invalid_but_multiple_receipts_ok(self):
        first=self.inv[0]
        self.inv.append(dict(first,flow_source="extra",receipt="source-2"))
        self.assertEqual(len(self.cli(1)["rows"][0]["disclose_receipts"]),2)
        self.inv[2]["flow_source"]=first["flow_source"]
        self.cli(2)
    def test_no_label_no_inventory_only_if_complete(self):
        self.inv.clear();self.labels.clear()
        self.cli(0)
        self.d["inventory"]["complete"]=False
        self.assertEqual(self.cli(1)["blockers"],["inventory_incomplete"])
    def test_purpose_and_action_are_distinct(self):
        self.labels[0]["action"]="share"
        r=self.cli(1)["rows"]
        self.assertEqual([x["findings"] for x in r[:2]],[["missing_label_entry"],["no_disclose_inventory_basis"]])
    def test_cross_release_refused(self):
        self.d["label"]["release"]="other-release"
        self.cli(2)
    def test_bad_action_and_duplicate_label(self):
        self.labels[0]["action"]="other";self.cli(2)
        self.labels[0]["action"]="collect"
        self.labels.append(self.labels[0]);self.cli(2)
    def test_private_keys_and_json_duplicates(self):
        self.inv[0]["private-data"]="not-needed"
        self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_capacity_twenty_thousand_rows(self):
        self.inv[:]=[dict(self.inv[0],flow_source="s"+str(i),receipt="r"+str(i)) for i in range(20000)]
        self.assertEqual(len(self.cli(0)["rows"][0]["disclose_receipts"]),20000)
