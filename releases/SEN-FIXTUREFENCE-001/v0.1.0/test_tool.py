# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.rows=self.d["fixtures"]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_known_clean_corpus(self):
        self.assertEqual(self.cli(0)["coverage"][0]["distinct_holdout_source_groups"],2)
    def test_group_leak_without_exact_copy(self):
        self.rows[1]["group"]=self.rows[0]["group"]
        self.assertEqual(self.cli(1)["findings"][0]["code"],"same_source_group_across_splits")
    def test_content_leak_despite_different_groups(self):
        self.rows[1]["sha256"]=self.rows[0]["sha256"]
        self.assertEqual(self.cli(1)["findings"][0]["code"],"same_content_across_splits")
        self.assertEqual(self.cli(1)["coverage"][0]["distinct_holdout_source_groups"],1)
    def test_content_repeated_in_holdout_groups(self):
        self.rows[2]["sha256"]=self.rows[1]["sha256"]
        self.assertEqual(self.cli(1)["findings"][0]["code"],"same_content_in_multiple_holdout_groups")
    def test_same_group_multiple_rows_count_once(self):
        self.rows[2]["group"]=self.rows[1]["group"]
        self.assertEqual(self.cli(1)["findings"][0]["has"],1)
    def test_tainted_group_excluded_across_families(self):
        self.d["required_families"].append("retention")
        self.rows.append(dict(self.rows[1],id="retention-a",family="retention"))
        self.rows[1]["sha256"]=self.rows[0]["sha256"]
        self.assertEqual(self.cli(1)["coverage"][1]["distinct_holdout_source_groups"],0)
    def test_empty_tuning_recognized(self):
        del self.rows[0]
        self.assertEqual(self.cli(1)["findings"][0],{"code":"empty_split","split":"tuning"})
    def test_required_family_absence(self):
        self.d["required_families"].append("retention")
        self.assertEqual(self.cli(1)["coverage"][1]["distinct_holdout_source_groups"],0)
    def test_duplicate_id_and_bad_digest(self):
        self.rows.append(self.rows[1]);self.cli(2);self.rows.pop()
        self.rows[1]["sha256"]="0"*63;self.cli(2)
    def test_payload_fields_and_json_duplicate_rejected(self):
        self.rows[0]["payload"]="not-accepted";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_missing_split_and_bool_floor_rejected(self):
        self.rows[0]["split"]="test";self.cli(2)
        self.rows[0]["split"]="tuning";self.d["minimum_holdout"]=True;self.cli(2)
    def test_fifty_thousand_rows(self):
        r=self.rows[0]
        self.rows.extend(dict(r,id="i"+str(k),sha256=hashlib.sha256(str(k).encode()).hexdigest()) for k in range(49997))
        self.assertEqual(self.cli(0)["splits"]["tuning"],49998)
