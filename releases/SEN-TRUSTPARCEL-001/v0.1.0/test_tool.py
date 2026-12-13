# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.p,self.b=[json.loads((ROOT/f).read_text()) for f in ("policy.json","example.json")]
        self.e=self.b["evidence"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p,b=Path(d)/"policy",Path(d)/"evidence"
            p.write_text(json.dumps(self.p))
            b.write_bytes(json.dumps(self.b).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p),str(b)],capture_output=True,timeout=10)
        self.assertIn(b"Adam Joseph Rivers",r.stderr)
        self.assertNotIn(b"Traceback",r.stderr)
        self.assertEqual(r.returncode,code,r.stderr)
        if code==2:
            self.assertEqual(r.stdout,b"")
            return
        self.assertNotIn(b"b"*64,r.stdout)
        j=json.loads(r.stdout)
        self.assertEqual(len(j["input_sha256"]["batch"]),64)
        return j
    def issues(self):
        return self.cli(1)["assets"][0]["findings"]
    def test_approved_alternate_at_exact_age(self):
        self.assertEqual(self.cli(0)["status"],"match")
    def test_stale_one_second(self):
        self.e["observed_at"]="2026-11-30T10:59:59Z"
        self.assertEqual(self.issues(),[{"code":"stale"}])
    def test_future_record(self):
        self.e["observed_at"]="2026-11-30T12:00:01Z"
        self.assertEqual(self.issues(),[{"code":"after_cutoff"}])
    def test_unexpected_and_missing_register_order(self):
        self.e["sha256_pcrs"]={"0":"6"*64}
        self.assertEqual(self.issues(),[{"code":"pcr_mismatch","index":0},{"code":"pcr_missing","index":7}])
    def test_combined_failures(self):
        self.e.update(verifier="outsider",outcome="rejected",secure_boot=False)
        self.assertEqual([x["code"] for x in self.issues()],["unapproved_verifier","upstream_not_verified","secure_boot_mismatch"])
    def test_empty_batch_is_missing(self):
        self.b["evidence"]=[]
        self.assertEqual(self.issues(),[{"code":"missing_evidence"}])
    def test_unknown_asset_and_duplicate_receipt(self):
        self.e["asset"]="unknown"
        self.cli(2)
        self.e["asset"]="workstation-01"
        self.p["assets"].append({"asset":"pc2","profile":"desktop-v1"})
        self.b["evidence"].append(dict(self.e,asset="pc2"))
        self.cli(2)
    def test_bad_bank_value_or_index(self):
        self.e["sha256_pcrs"]["24"]="1"*64
        self.cli(2)
        self.e["sha256_pcrs"].pop("24")
        self.e["sha256_pcrs"]["0"]="a"*40
        self.cli(2)
    def test_empty_or_repeat_approved_pcr(self):
        p=self.p["profiles"][0]["approved_sha256_pcrs"]
        p["0"]=["a"*64]*2
        self.cli(2)
        self.p["profiles"][0]["approved_sha256_pcrs"]={}
        self.cli(2)
    def test_invalid_utc_and_duplicate_json_keys(self):
        self.b["as_of"]="2026-02-30T11:12:13Z"
        self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_extra_pcr_does_not_become_approved_by_omission(self):
        self.e["sha256_pcrs"]["23"]="e"*64
        self.assertEqual(self.cli(0)["assets"][0]["findings"],[])
    def test_two_thousand_assets(self):
        self.p["assets"]=[{"asset":"pc-"+str(n),"profile":"desktop-v1"} for n in range(2000)]
        self.b["evidence"]=[dict(self.e,asset="pc-"+str(n),receipt="r-"+str(n)) for n in range(2000)]
        self.assertEqual(len(self.cli(0)["assets"]),2000)
