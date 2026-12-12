# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tool import read,render,summarize

BASE=Path(__file__).resolve().parent


class Chart(unittest.TestCase):
    def setUp(self):
        self.d=read(BASE/"example-cohorts.json")

    def test_paired_change(self):
        r=summarize(self.d,10)["cohorts"][2]
        self.assertEqual((r["matched"],r["pre_pass_percent"],r["post_pass_percent"],
                         r["change_percentage_points"]),(20,"50.0","75.0","25.0"))

    def test_suppressed_contains_no_counts(self):
        r=summarize(self.d,10)["cohorts"][1]
        self.assertEqual(r,{"cohort":"Pilot module","suppressed":True})
        self.assertNotIn(b"4 matched",render(summarize(self.d,10)))

    def test_negative_change_preserved(self):
        self.d["cohorts"]=[{"cohort":"Module","fail_fail":0,"fail_pass":0,"pass_fail":3,"pass_pass":7}]
        self.assertEqual(summarize(self.d,10)["cohorts"][0]["change_percentage_points"],"-30.0")

    def test_mismatched_input_shape(self):
        self.d["cohorts"][0]["name"]="person"
        with self.assertRaises(ValueError):summarize(self.d,10)

    def test_boolean_rejected(self):
        self.d["cohorts"][0]["pass_pass"]=True
        with self.assertRaises(ValueError):summarize(self.d,10)

    def test_threshold_cannot_include_single_person(self):
        with self.assertRaises(ValueError):summarize(self.d,1)

    def test_svg_reparse_with_accessible_title(self):
        svg=render(summarize(self.d,10))
        root=ET.fromstring(svg);ns="{http://www.w3.org/2000/svg}"
        self.assertEqual(root.find(ns+"title").text,"Matched training outcome comparison")
        self.assertNotIn(b"<script",svg)
        self.assertIn(b"25.0 pp",svg)

    def test_order_independent_chart(self):
        first=render(summarize(self.d,10));self.d["cohorts"].reverse()
        self.assertEqual(first,render(summarize(self.d,10)))

    def test_cli_json_and_svg(self):
        cmd=[sys.executable,str(BASE/"tool.py"),str(BASE/"example-cohorts.json")]
        svg=subprocess.run(cmd,capture_output=True,check=True)
        self.assertIn(b"Adam Joseph Rivers",svg.stderr)
        self.assertEqual(svg.stdout,render(summarize(self.d,10)))
        r=subprocess.run(cmd+["--format","json"],capture_output=True,check=True)
        self.assertEqual(json.loads(r.stdout),summarize(self.d,10))
