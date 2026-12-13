# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.c,self.e=[json.loads((ROOT/f).read_text()) for f in ("claims.json","example.json")]
        self.claim=self.c["claims"][0];self.ev=self.e["evaluations"][0]
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            c,e=pathlib.Path(d)/"c",pathlib.Path(d)/"e"
            c.write_bytes(json.dumps(self.c).encode() if raw is None else raw);e.write_text(json.dumps(self.e))
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(c),str(e)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]["evidence"]),64);return j
    def issue(self):
        return self.cli(1)["claims"][0]["findings"][0]
    def test_known_accuracy_and_precision(self):
        self.assertEqual([r["observed_value_ppm"] for r in self.cli()["claims"]],[800000,833333])
    def test_different_split(self):
        self.claim["split"]="validation";self.assertEqual(self.issue(),"matching_evaluation_missing")
    def test_different_model(self):
        self.claim["model_sha256"]="6"*64;self.assertEqual(self.issue(),"matching_evaluation_missing")
    def test_different_cohort(self):
        self.claim["cohort"]="other";self.assertEqual(self.issue(),"matching_evaluation_missing")
    def test_sample_size_off_by_one(self):
        self.claim["sample_size"]=9;self.assertEqual(self.issue(),"sample_size_mismatch")
    def test_value_off_by_one(self):
        self.claim["value_ppm"]=799999;self.assertEqual(self.issue(),"claimed_value_mismatch")
    def test_recall_and_f1(self):
        self.c["claims"]=[dict(self.claim,id=k,metric=k,value_ppm=833333) for k in ("recall","f1")]
        self.cli()
    def test_exact_half_up(self):
        self.ev.update(tp=1,tn=0,fp=127,fn=0)
        self.c["claims"]=[dict(self.claim,value_ppm=7813,sample_size=128)]
        self.cli()
    def test_zero_denominator_is_not_reported_zero(self):
        self.ev.update(tp=0,fp=0,tn=10,fn=0);self.claim.update(metric="recall",value_ppm=0)
        self.assertEqual(self.issue(),"metric_undefined")
    def test_duplicates_and_json(self):
        self.e["evaluations"].append(self.ev);self.cli(2);self.cli(2,b'{"schema":1,"schema":1}')
    def test_boolean_and_empty_evaluation(self):
        self.ev["tp"]=True;self.cli(2);self.ev.update(tp=0,tn=0,fp=0,fn=0);self.cli(2)
    def test_scale(self):
        self.c["claims"]=[dict(self.claim,id=f"r-{i}") for i in range(20000)]
        self.assertEqual(len(self.cli()["claims"]),20000)
