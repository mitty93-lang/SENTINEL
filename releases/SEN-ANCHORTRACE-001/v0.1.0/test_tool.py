# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
from hashlib import sha256
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d,self.a=[json.loads((ROOT/f).read_text()) for f in ("example.json","checkpoint.json")];self.e=self.d["entries"]
    def cli(self,code=0,mode="verify",raw=None):
        with tempfile.TemporaryDirectory() as d:
            p,a=pathlib.Path(d)/"p",pathlib.Path(d)/"a"
            p.write_bytes(json.dumps(self.d).encode() if raw is None else raw);a.write_text(json.dumps(self.a))
            argv=[sys.executable,str(ROOT/"tool.py"),mode,str(p)]+([str(a)] if mode=="verify" else [])
            r=subprocess.run(argv,capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout)
        if mode=="verify":self.assertEqual(len(j["input_sha256"]["manifest"]),64)
        return j
    def test_matches_fixture_checkpoint(self):
        self.assertEqual(self.cli()["status"],"match")
    def test_independent_serialization_vector(self):
        h=sha256(b"AnchorTrace v1 collection\0backup-review").digest()
        for i,d in enumerate(self.e,1):
            key=d["id"].encode()
            h=sha256(b"AnchorTrace v1 row\0"+h+bytes(7)+bytes([i,len(key)])+key+bytes.fromhex(d["sha256"])).digest()
        self.assertEqual(self.cli(mode="checkpoint")["head_sha256"],h.hex())
    def test_content_drift(self):
        self.e[1]["sha256"]="f"*64
        self.assertEqual(self.cli(1)["findings"],["chain_digest_mismatch"])
    def test_truncated_tail(self):
        self.e.pop()
        self.assertEqual(self.cli(1)["findings"],["count_mismatch","chain_digest_mismatch"])
    def test_appended_row(self):
        self.e.append(dict(self.e[-1],id="new",position=4))
        self.assertIn("count_mismatch",self.cli(1)["findings"])
    def test_reordering_rejected(self):
        self.e.reverse();self.cli(2)
    def test_renumbered_reordering_detected(self):
        self.e.reverse()
        for i,r in enumerate(self.e,1):r["position"]=i
        self.assertEqual(self.cli(1)["findings"],["chain_digest_mismatch"])
    def test_cross_collection(self):
        self.d["collection"]="elsewhere"
        self.assertIn("collection_mismatch",self.cli(1)["findings"])
    def test_duplicate_evidence_and_fields(self):
        self.e[1]["id"]=self.e[0]["id"];self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_bad_width_and_boolean_position(self):
        self.e[1]["sha256"]="f"*63;self.cli(2)
        self.e[1]["sha256"]="f"*64;self.e[0]["position"]=True;self.cli(2)
    def test_malformed_checkpoint(self):
        self.a["head_sha256"]="F"*64;self.cli(2)
    def test_large_collection(self):
        row=self.e[0]
        self.e[:]=[dict(row,id="row"+str(i),position=i+1) for i in range(50000)]
        self.a=self.cli(mode="checkpoint")
        self.assertEqual(self.cli()["observed_count"],50000)
