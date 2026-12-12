import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import render,score,unique
ROOT=Path(__file__).resolve().parent
BANK=json.loads((ROOT/"exercise-bank.json").read_text())

class Tests(unittest.TestCase):
    def test_render_no_solution(self):
        r=render(BANK)
        self.assertEqual(r["label"],"FICTIONAL TRAINING EXERCISE")
        self.assertEqual(len(r["exercises"]),3)
        self.assertFalse(any("answer" in e or "feedback" in e for e in r["exercises"]))

    def test_topic_exact_casefold(self):
        self.assertEqual(len(render(BANK,"recovery")["exercises"]),2)
        with self.assertRaisesRegex(ValueError,"no exercises"):
            render(BANK,"recover")

    def test_score_distinct_outcomes(self):
        r=score(BANK,{"backup-01":"B","evidence-01":"A"})
        self.assertEqual((r["correct"],r["total"]),(1,3))
        self.assertEqual([x["outcome"] for x in r["results"]],["correct","incorrect","unanswered"])

    def test_reject_unlisted_choice(self):
        with self.assertRaisesRegex(ValueError,"known exercise"):
            score(BANK,{"backup-01":"Z"})

    def test_duplicate_fields(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            json.loads('{"a":1,"a":2}',object_pairs_hook=unique)

    def test_cli(self):
        args=[sys.executable,str(ROOT/"tool.py"),str(ROOT/"exercise-bank.json")]
        good=subprocess.run([*args,"--score",str(ROOT/"answers.json")],capture_output=True,text=True)
        self.assertEqual(good.returncode,0,good.stderr)
        self.assertEqual(json.loads(good.stdout)["correct"],1)
        self.assertIn("Adam Joseph Rivers",good.stderr)
        bad=subprocess.run([*args,"--topic","absent"],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)
        self.assertFalse(bad.stdout)
