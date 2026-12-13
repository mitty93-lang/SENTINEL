# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import tool as w

HERE=Path(__file__).resolve().parent
EX=HERE/"example-service.yaml"


class Rules(unittest.TestCase):
    def test_example(self):
        self.assertEqual(w.inspect(EX),json.loads((HERE/"example-result.json").read_text())["rules"][0]|{"file":str(EX)})

    def test_group_and_boolean(self):
        d=w.load(EX.read_bytes())
        d["detection"]["condition"]=["all of selection_* and not filter_maintenance","filter_maintenance or selection_step"]
        self.assertEqual(w.check(d),{"selections":3,"conditions":2,"unused_selections":[]})

    def test_condition_unknown(self):
        d=w.load(EX.read_bytes())
        for condition in ("a_typo","3 of selection_*","1 of absent_*","selection_warning and","(filter_maintenance","(selection_warning))","selection_step | select"):
            d["detection"]["condition"]=condition
            with self.subTest(condition=condition),self.assertRaises(w.RuleError):
                w.check(d)

    def test_plain_keywords(self):
        x=w.load(EX.read_bytes())
        x["detection"]={"keywords":["clock correction"],"condition":"1 of them"}
        self.assertEqual(w.check(x)["selections"],1)

    def test_detect_unused_selection(self):
        d=w.load(EX.read_bytes())
        d["detection"]["condition"]="selection_warning"
        self.assertEqual(w.check(d)["unused_selections"],["filter_maintenance","selection_step"])

    def test_alternative_mapping_list(self):
        d=w.load(EX.read_bytes())
        d["detection"]["selection_warning"]=[{"Message|contains":["one","two"]},{"Name":None}]
        self.assertEqual(w.check(d)["selections"],3)

    def test_reject_duplicate_keys_and_aliases(self):
        for x in (b"title: A\ntitle: B\n", b"x: &a [1,2]\ny: *a", b"x: !!python/object/apply:os.system ['echo x']",b"---\nx: a\n---\ny: b",b"\xff"):
            with self.subTest(x=x),self.assertRaises(w.RuleError):
                w.load(x)

    def test_reject_deep_yaml(self):
        with self.assertRaises(w.RuleError):
            w.load(b"x: "+b"["*40+b"0"+b"]"*40)

    def test_size_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"big.yml");p.write_bytes(b" "*262145)
            self.assertIn("256 KiB",w.inspect(p)["error"])
            if os.name!="nt":
                s=Path(d,"linked.yml");s.symlink_to(EX)
                self.assertFalse(w.inspect(s)["valid"])

    def test_cli_batch_continues(self):
        pair=subprocess.run([sys.executable,str(HERE/"tool.py"),str(EX),"absent.yaml"],capture_output=True)
        self.assertEqual(pair.returncode,1)
        obj=json.loads(pair.stdout)
        self.assertEqual((obj["passed"],obj["failed"]),(1,1))
        self.assertIn(w.ATTR,pair.stderr.decode())

    def test_cli_strict_unused(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d,"unused.yml");f.write_bytes(EX.read_bytes().replace(b"(1 of selection_*) and not filter_maintenance",b"selection_warning"))
            ret=subprocess.run([sys.executable,str(HERE/"tool.py"),"--strict-unused",str(f)],capture_output=True)
            self.assertEqual(ret.returncode,1)
            self.assertTrue(json.loads(ret.stdout)["rules"][0]["valid"])

    def test_invalid_shape(self):
        d=w.load(EX.read_bytes())
        d["detection"]["selection_step"]=[2,{"x":"y"}]
        with self.assertRaises(w.RuleError):
            w.check(d)

if __name__=="__main__":
    unittest.main()
