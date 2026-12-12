import json
from pathlib import Path
import subprocess
import sys
import unittest
from tool import parse,render,run
ROOT=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    def test_full_grammar(self):
        x=run()
        self.assertEqual(x["valid_round_trips"],90)
        self.assertEqual(x["expected_rejections"],9)
        self.assertTrue(x["passed"])

    def test_boundaries(self):
        self.assertEqual(parse("amber:circle:0"),("amber","circle",0))
        self.assertEqual(parse("violet:triangle:9"),("violet","triangle",9))
        with self.assertRaises(ValueError):
            parse("violet:triangle:10")

    def test_reject_nontext_and_bool(self):
        with self.assertRaises(ValueError):
            parse(None)
        with self.assertRaises(ValueError):
            render("cyan","circle",True)

    def test_render_exact(self):
        self.assertEqual(render("cyan","square",1),"cyan:square:1")

    def test_match_entire_literal(self):
        for x in ("cyan:square:1\n"," cyan:square:1","cyan:square:1 "):
            with self.subTest(x=x),self.assertRaises(ValueError):
                parse(x)

    def test_cli(self):
        c=subprocess.run([sys.executable,str(ROOT/"tool.py")],text=True,capture_output=True)
        self.assertEqual(c.returncode,0,c.stderr)
        self.assertEqual(json.loads(c.stdout),run())
        self.assertIn("Adam Joseph Rivers",c.stderr)
