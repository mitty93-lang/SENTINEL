# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text());self.ex=self.d["exceptions"][0]
    def cli(self,code,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def test_expiry_day_is_valid(self):
        self.assertEqual(self.cli(0)["counts"],{"baseline_matched":1,"exception_matched":1,"observed":2})
    def test_next_day_expired(self):
        self.d["as_of"]="2026-12-09"
        self.assertEqual(self.cli(1)["findings"][0]["code"],"exception_expired")
    def test_future_exception(self):
        self.d["as_of"]="2026-11-30"
        self.assertEqual(self.cli(1)["findings"][0]["code"],"exception_not_yet_active")
    def test_unknown_policy_tuple(self):
        self.d["exceptions"]=[]
        self.assertEqual(self.cli(1)["findings"][0]["code"],"not_in_baseline")
    def test_direction_is_not_interchangeable(self):
        self.d["exceptions"]=[]
        r=self.cli(1)["findings"][0]
        self.assertEqual((r["source"],r["destination"]),("review","archive"))
    def test_required_missing(self):
        self.d["exported"].pop(0)
        self.assertEqual(self.cli(1)["findings"][0]["code"],"required_tuple_missing")
    def test_optional_missing_not_failure(self):
        self.d["exported"].pop(1)
        self.assertEqual(self.cli(0)["counts"]["observed"],1)
    def test_unknown_zone_service_and_literal_address(self):
        p=self.d["exported"][0]
        p["source"]="127.0.0.1";self.cli(2)
        p["source"]="desk";p["service"]="other";self.cli(2)
    def test_overlapping_exception_and_baseline_rejected(self):
        self.ex.update(source="desk",destination="archive",service="file-receipt")
        self.cli(2)
    def test_duplicate_tuple_and_receipt_rejected(self):
        ex=self.d["exported"]
        ex.append(dict(ex[0],receipt="new"));self.cli(2)
        ex.pop();ex[1]["receipt"]=ex[0]["receipt"];self.cli(2)
    def test_invalid_date_and_duplicate_json(self):
        self.ex["expires"]="2026-11-31";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_20000_exported_tuples(self):
        zones=["z"+str(k) for k in range(200)]
        self.d.update(zones=zones,services=["health"],exported=[],baseline=[],exceptions=[])
        for a in zones[:100]:
            for b in zones[100:]:
                for x,y in ((a,b),(b,a)):
                    self.d["exported"].append(dict(source=x,destination=y,service="health",receipt=x+"-"+y))
        self.assertEqual(self.cli(1)["counts"]["observed"],20000)
