# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/"policy.json").read_text());self.x=(ROOT/"example.xml").read_text()
    def cli(self,code):
        with tempfile.TemporaryDirectory() as d:
            p,x=pathlib.Path(d)/"p",pathlib.Path(d)/"x";p.write_text(json.dumps(self.p));x.write_text(self.x)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p),str(x)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]["results"]),64);return j
    def test_skip_only_not_pass(self):
        self.assertEqual(self.cli(1)["results"],{"passed":1,"skipped":1})
    def test_control_pass(self):
        self.x=self.x.replace('<skipped message="not recorded"/>',"")
        self.assertEqual(self.cli(0)["status"],"pass")
    def test_missing(self):
        self.x=self.x.replace("records_restore_time","unrelated")
        self.assertEqual(self.cli(1)["results"],{"missing":1,"passed":1})
    def test_flaky_evidence(self):
        self.x=self.x.replace("<skipped","<flakyFailure")
        self.assertEqual(self.cli(1)["results"]["retry_evidence"],1)
    def test_failure_text_never_copied(self):
        self.x=self.x.replace('<skipped message="not recorded"/>',"<failure>message not for output</failure>")
        r=self.cli(1)
        self.assertEqual(r["results"]["failed"],1)
        self.assertNotIn("message not for output",json.dumps(r))
    def test_duplicates_cannot_choose_pass(self):
        self.x=self.x.replace("</testsuite>",'<testcase classname="backup.archive" name="restores_from_copy"/></testsuite>')
        self.assertEqual(self.cli(1)["results"]["ambiguous_duplicate"],1)
    def test_unrecognized_markers(self):
        self.x=self.x.replace("<skipped","<unsupported")
        self.assertEqual(self.cli(1)["results"]["unknown_evidence"],1)
    def test_bad_mapping_duplicate(self):
        self.p["checks"].append(self.p["checks"][0]);self.cli(2)
    def test_doctype_blocked(self):
        self.x='<!DOCTYPE testsuites><testsuites/>';self.cli(2)
    def test_invalid_xml_and_encoding(self):
        self.x="<testsuite><testcase></testsuite>";self.cli(2)
        self.x='<?xml version="1.0" encoding="latin-1"?><testsuite/>';self.cli(2)
    def test_nesting_bound(self):
        self.x="<testsuite>"*35+"</testsuite>"*35;self.cli(2)
    def test_scale(self):
        self.x=self.x.replace("</testsuite>",'<testcase classname="other" name="ignored"/>'*20000+"</testsuite>")
        self.assertEqual(self.cli(1)["unmapped_testcases"],20000)
