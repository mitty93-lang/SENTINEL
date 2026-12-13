# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""EvalScribe public CLI regression tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent

class CLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = json.loads((ROOT/"example-baseline.json").read_text())
        self.b = json.loads((ROOT/"example-candidate.json").read_text())
        self.p = json.loads((ROOT/"policy.json").read_text())
    def run_tool(self, baseline=None, candidate=None, policy=None):
        files = []
        for index,value in enumerate((self.a if baseline is None else baseline,self.b if candidate is None else candidate,self.p if policy is None else policy)):
            file = self.root/str(index)
            if isinstance(value,Path):
                file = value
            elif isinstance(value, bytes):
                file.write_bytes(value)
            else:
                file.write_text(json.dumps(value))
            files.append(file)
        result = subprocess.run([sys.executable,str(ROOT/"tool.py"),*map(str,files)],capture_output=True,text=True,timeout=10)
        self.assertIn("Adam Joseph Rivers",result.stderr)
        return result
    def rejected(self,result):
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(result.stdout,"")
        self.assertNotIn("Traceback",result.stderr)
    def test_constant_macro_can_hide_rare_class_loss(self):
        r=self.run_tool()
        self.assertEqual(r.returncode,1)
        j=json.loads(r.stdout)
        self.assertEqual(j["macro_f1"],{"baseline":.73333333,"candidate":.73333333,"change_bp":0.0})
        self.assertEqual(j["paired_correctness"],{"gained":1,"lost":1})
        self.assertEqual(j["findings"],[{"code":"class_recall_regression","class":"pear"}])
        self.assertTrue(all(len(v)==64 for v in j["input_sha256"].values()))
    def test_exact_boundary_and_reordered_rows(self):
        self.p["max_class_recall_drop_bp"]=5000
        self.assertEqual(self.run_tool().returncode,0)
    def test_macro_drop_and_zero_predicted_precision(self):
        for row in self.b["rows"]:
            row[2]="apple"
        j=json.loads(self.run_tool().stdout)
        self.assertEqual(j["findings"][0]["code"],"macro_f1_regression")
        self.assertEqual(j["classes"][1]["candidate"]["precision"],0)
    def test_support_requirement(self):
        self.p.update(min_class_support=3,max_class_recall_drop_bp=10000)
        j=json.loads(self.run_tool().stdout)
        self.assertEqual([f["code"] for f in j["findings"]],["low_class_support"]*2)
    def test_mismatched_holdout(self):
        self.b["holdout"]="0"*64
        self.rejected(self.run_tool())
    def test_truth_change(self):
        self.b["rows"][0][1]="apple"
        self.rejected(self.run_tool())
    def test_id_change(self):
        self.b["rows"][0][0]="new-id"
        self.rejected(self.run_tool())
    def test_duplicate_sample(self):
        self.b["rows"].append(self.b["rows"][0])
        self.rejected(self.run_tool())
    def test_unknown_label_and_same_revision(self):
        self.b["rows"][0][2]="quince"
        self.rejected(self.run_tool())
        self.b["rows"][0][2]="apple"
        self.b["model"]=self.a["model"]
        self.rejected(self.run_tool())
    def test_malformed_duplicate_boolean_not_a_number_and_oversized(self):
        for wrong in (b'{"schema":1,"schema":1}',b'NaN',b'{'*10000,b'x'*16385,{"max_macro_f1_drop_bp":True,"max_class_recall_drop_bp":0,"min_class_support":1}):
            with self.subTest(kind=type(wrong).__name__,length=len(wrong)):
                self.rejected(self.run_tool(policy=wrong))
    @unittest.skipUnless(hasattr(os,"mkfifo"),"POSIX FIFO")
    def test_named_pipe_never_blocks(self):
        fifo=self.root/"pipe"
        os.mkfifo(fifo)
        self.rejected(self.run_tool(baseline=fifo))
    def test_fifty_thousand_rows(self):
        self.a["rows"]=[[str(i),"apple","apple"] for i in range(50000)]
        self.b["rows"]=self.a["rows"][::-1]
        r=self.run_tool()
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["n"],50000)

if __name__ == "__main__":
    unittest.main()
