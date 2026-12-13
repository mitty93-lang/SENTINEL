# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
P=TOOL.with_name("vectors.json"); ALL=json.loads(P.read_text())["vectors"]; BASE=ALL[0]
class CLI(unittest.TestCase):
    def run_rows(self,*rows,raw=None,default=False):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"vectors.json"; f.write_text(raw if raw is not None else json.dumps(dict(schema=1,vectors=rows)))
            p=subprocess.run([sys.executable,"-B",str(TOOL),*([] if default else [str(f)])],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("vector_sha256"),sha256((P if default else f).read_bytes()).hexdigest())
            return p.returncode,r
    def test_bundled(self):
        rc,r=self.run_rows(default=True)
        self.assertEqual((rc,r["passed"],r["unrepresented"]),(0,12,[]))
    def test_shake_two_lengths(self):
        row=ALL[8]; r2=dict(row,id="short",output_bytes=16,expected_hex=row["expected_hex"][:32])
        rc,r=self.run_rows(row,r2)
        self.assertEqual((rc,r["passed"],r["checks"][1]["xof_prefix"]),(0,2,True))
    def test_long_chunk(self):
        rc,r=self.run_rows(ALL[1])
        self.assertGreater(r["checks"][0]["input_bytes"],1024)
        self.assertTrue(all(r["checks"][0]["chunked"].values()))
    def test_tampered_answer(self):
        rc,r=self.run_rows(dict(BASE,expected_hex="0"*56))
        self.assertEqual((rc,r["passed"],r["failed"]),(1,0,1))
    def test_different_message(self):
        rc,r=self.run_rows(dict(BASE,input_hex="00"))
        self.assertEqual((rc,r["checks"][0]["one_shot"]),(1,False))
    def test_duplicate_id(self):
        self.assertEqual(self.run_rows(BASE,BASE),(2,None))
    def test_unknown_algorithm(self):
        self.assertEqual(self.run_rows(dict(BASE,algorithm="md5")),(2,None))
    def test_odd_hex(self):
        self.assertEqual(self.run_rows(dict(BASE,input_hex="f")),(2,None))
    def test_fixed_length(self):
        self.assertEqual(self.run_rows(dict(BASE,output_bytes=32)),(2,None))
    def test_zero_xof(self):
        self.assertEqual(self.run_rows(dict(ALL[8],output_bytes=0)),(2,None))
    def test_bool_length(self):
        self.assertEqual(self.run_rows(dict(BASE,output_bytes=True)),(2,None))
    def test_duplicate_field(self):
        self.assertEqual(self.run_rows(raw='{"schema":1,"schema":1}'),(2,None))
